import importlib.util
import os
import subprocess
import sys
import textwrap
import unittest

# The real window with no polling, no meters and no saved state.
SETUP = """\
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle

from evo8.gui.app import QML_DIR
from evo8.gui.backend import Backend, Meters

QQuickStyle.setStyle("Basic")
app = QGuiApplication([])
with (
    patch.object(Backend, "_poll"),
    patch.object(Meters, "start"),
    patch("evo8.gui.backend.state.load", return_value={}),
):
    mixer = Backend()
engine = QQmlApplicationEngine()
engine.rootContext().setContextProperty("mixer", mixer)
engine.load(str(QML_DIR / "Main.qml"))
if not engine.rootObjects():
    raise SystemExit("No se pudo cargar la ventana")
window = engine.rootObjects()[0]
"""


@unittest.skipUnless(importlib.util.find_spec("PySide6"), "PySide6 not installed")
class MixerWindow(unittest.TestCase):
    def run_window(self, body: str) -> None:
        # A Qt layout loop can block the GUI thread before a Qt timer fires.
        # Run in a subprocess so the test runner can enforce the timeout.
        env = dict(os.environ, QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software")
        env.pop("QT_QPA_PLATFORMTHEME", None)
        result = subprocess.run(
            [sys.executable, "-c", SETUP + textwrap.dedent(body)],
            env=env, capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_every_tab_renders_without_blocking_the_event_loop(self):
        self.run_window("""
            def next_frame():
                if window.property("page") < 3:
                    window.setProperty("page", window.property("page") + 1)
                else:
                    app.quit()

            window.frameSwapped.connect(next_frame, Qt.ConnectionType.QueuedConnection)
            raise SystemExit(app.exec())
            """)

    def test_hover_reaches_the_current_tab(self):
        # The other tabs are stacked in the same place, only transparent: one
        # above the current tab swallows hover, and no tooltip shows.
        self.run_window("""
            from PySide6.QtCore import QPoint, QPointF
            from PySide6.QtTest import QTest

            def items(item):
                yield item
                for child in item.childItems():
                    yield from items(child)

            window.resize(1100, 700)
            for page in (0, 2):
                window.setProperty("page", page)
                QTest.qWait(200)
                icon = next(i for i in items(window.contentItem())
                            if i.metaObject().className().startswith("InputIcon")
                            and i.isVisible() and i.isEnabled())
                area = next(i for i in items(icon) if i.inherits("QQuickMouseArea"))
                at = icon.mapToItem(window.contentItem(), QPointF(icon.width() / 2, icon.height() / 2)).toPoint()
                QTest.mouseMove(window, QPoint(5, 5))
                QTest.qWait(50)
                QTest.mouseMove(window, at)
                QTest.qWait(100)
                if not area.property("containsMouse"):
                    raise SystemExit(f"El mouse no llega a la pestaña {page}")
            """)

    def test_each_output_fader_moves_only_its_output(self):
        self.run_window("""
            from PySide6.QtCore import QPoint, QPointF
            from PySide6.QtTest import QTest

            def items(item):
                yield item
                for child in item.childItems():
                    yield from items(child)

            mixer._flush_timer.setInterval(10**6)       # nothing reaches the system
            mixer._update({"outputs": {"min": -127.0, "max": 0.0, "levels": [-30.0, -30.0],
                                       "muted": [False, False], "back": [-40.0, -40.0]}})
            window.resize(1640, 640)
            window.setProperty("page", 2)
            QTest.qWait(200)
            strips = [i for i in items(window.contentItem()) if i.objectName() == "evoOutput"]
            assert len(strips) == 2, strips
            fader = next(i for i in items(strips[1]) if i.metaObject().className().startswith("PixelSlider")
                         and i.isVisible())
            at = fader.mapToItem(window.contentItem(), QPointF(fader.width() * 0.9, fader.height() / 2)).toPoint()
            QTest.mouseClick(window, Qt.LeftButton, Qt.NoModifier, at)
            QTest.qWait(50)
            levels = mixer.model["outputs"]["levels"]
            assert levels[0] == -30.0 and -15 < levels[1] < 0, levels
            assert list(mixer._writes) == ["output1"], mixer._writes

            strips[1].muteToggled.emit()
            assert mixer.model["outputs"]["muted"] == [False, True]
            strips[1].muteToggled.emit()
            assert mixer.model["outputs"]["levels"] == levels
            """)
