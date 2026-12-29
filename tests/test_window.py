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
            env=env, capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_every_tab_renders_without_blocking_the_event_loop(self):
        self.run_window("""
            def next_frame():
                if window.property("page") < 4:
                    window.setProperty("page", window.property("page") + 1)
                else:
                    app.quit()

            window.frameSwapped.connect(next_frame, Qt.ConnectionType.QueuedConnection)
            raise SystemExit(app.exec())
            """)

    # What every tab holds on a busy computer, and helpers to look at it.
    BUSY = """
        from PySide6.QtCore import QPoint, QPointF
        from PySide6.QtGui import QWheelEvent
        from PySide6.QtTest import QTest

        def items(item):
            yield item
            for child in item.childItems():
                yield from items(child)

        def named(name):
            return next(i for i in items(window.contentItem()) if i.objectName() == name and i.isVisible())

        def wheel_down(item, x, y):
            local = item.mapToItem(window.contentItem(), QPointF(x, y))
            app.sendEvent(window, QWheelEvent(local, item.mapToGlobal(QPointF(x, y)), QPoint(0, 0), QPoint(0, -120),
                                              Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
                                              Qt.ScrollPhase.NoScrollPhase, False))
            QTest.qWait(60)

        jobs = []
        mixer._worker.submit = lambda *job: jobs.append(job)
        mixer._flush_timer.setInterval(10**6)       # nothing reaches the system
        mixer._meters.add = lambda spec: None       # nor opens a microphone
        mixer._meters.remove = lambda name: None
        profile = {"name": "pro-audio", "label": "Pro Audio", "hint": ""}
        card = {"name": "c", "label": "EVO8", "active": "pro-audio", "warning": "", "profiles": [profile]}
        device = {"label": "FIFINE K690 Microphone", "volume": 1.0, "mute": False, "bluetooth": False,
                  "evo": False, "current": False}
        def apps_(n):
            return [{"index": i, "nodeId": i, "label": "Firefox", "volume": 1.0, "mute": False, "shared": False}
                    for i in range(n)]
        mixer._update({
            "streams": apps_(10), "cards": [card] * 40,
            "sink": {"name": "alsa_output.usb-Audient_EVO8", "label": "EVO8", "volumes": [1.0] * 6,
                     "mute": False, "isPro": True},
            "mezclaService": "on", "gains": [1.0] * 10, "mezclaInputs": [1, 2],
            "mezclaMics": [{"name": "m0", "label": "FIFINE K690"}, None, None, None],
            "mics": [dict(device, name=f"m{i}") for i in range(6)],
            "speakers": [dict(device, name=f"s{i}") for i in range(8)]})
        pages = {i.metaObject().className().split("_QML")[0]: i for i in items(window.contentItem())
                 if "Page" in i.metaObject().className()}
        """

    def run_busy(self, body: str) -> None:
        self.run_window(textwrap.dedent(self.BUSY) + textwrap.dedent(body))

    def test_no_tab_scrolls_sideways(self):
        self.run_busy("""
            assert len(pages) == 5, pages
            wrong = []
            for width, height in ((720, 520), (960, 1000), (1640, 640)):
                window.resize(width, height)
                QTest.qWait(80)
                for name, page in pages.items():
                    need, room = page.property("contentWidth"), page.property("availableWidth")
                    tall, high = page.property("contentHeight"), page.property("availableHeight")
                    # At its usual size a tab fits whole: only its lists scroll.
                    if need > room + 0.5 or (width == 1640 and tall > high + 0.5):
                        wrong.append((name, width, need, room, tall, high))
            assert not wrong, wrong
            tabs = [i for i in items(window.contentItem()) if i.property("text") == "ACERCA DE"]
            window.resize(720, 520)
            QTest.qWait(80)
            assert tabs[0].mapToScene(QPointF(tabs[0].width(), 0)).x() <= 720
            """)

    def test_the_strips_share_the_width_whatever_plays(self):
        self.run_busy("""
            page, wrong = pages["SystemPage"], []
            for cards in ([], [card]):
                for apps, width in ((0, 1000), (3, 1000), (8, 1640), (9, 1640)):
                    mixer._update({"streams": apps_(apps), "cards": cards})
                    window.resize(width, 700)
                    QTest.qWait(30)
                    if page.property("contentWidth") > page.property("availableWidth") + 0.5:
                        wrong.append((apps, len(cards), width))
            assert not wrong, wrong
            """)

    def test_restarting_the_evo_asks_first(self):
        self.run_busy("""
            from evo8 import restart
            mixer._about = dict(mixer._about, device={"connected": True, "firmware": "1.0", "tested": True})
            mixer.refreshAbout = lambda: None
            mixer.aboutChanged.emit()
            window.resize(1640, 640)
            window.setProperty("page", 4)
            QTest.qWait(100)
            restarts = lambda: [j for j in jobs if j[0] == "hw-restart"]
            def click(name):
                item = named(name)
                QTest.mouseClick(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                                 item.mapToScene(QPointF(item.width() / 2, item.height() / 2)).toPoint())
                QTest.qWait(50)
            says = lambda text: any(text in str(i.property("text")) and i.isVisible()
                                    for i in items(pages["AboutPage"]))
            click("restartEvo")
            assert says("Corta el audio de la EVO") and not restarts()
            click("restartNo")
            assert not says("Corta el audio de la EVO") and not restarts()
            click("restartEvo")
            click("restartYes")
            assert restarts() == [("hw-restart", restart.restart)]
            assert not named("restartEvo").property("enabled")
            mixer.hwRestart()                       # already on its way
            assert len(restarts()) == 1
            mixer._hw_set(pendingLoopback="pc34")
            held = {"mix": [[0.0] * 4] * 10, "loopback": "pc12", "phantom": [False] * 4, "mute": [False] * 4}
            from unittest.mock import patch
            with patch("evo8.gui.backend.state.save"):
                mixer._on_done("hw-restart", {"hw": held, "phantomOff": [2]}, None)
            QTest.qWait(50)
            assert says("apagados en IN 2") and named("restartEvo").property("enabled")
            assert mixer.hardware["pendingLoopback"] == "pc34" and not mixer.hardware["busy"]
            """)

    def test_a_long_list_scrolls_by_itself(self):
        self.run_busy("""
            window.resize(1640, 640)
            for tab, page, name in ((0, "SystemPage", "profilesScroll"), (3, "DevicesPage", "micsScroll"),
                                    (3, "DevicesPage", "speakersScroll")):
                window.setProperty("page", tab)
                QTest.qWait(100)
                scroll = named(name)
                assert scroll.property("scrolls"), name
                # Over a volume too: going down never changes it.
                slider = next((i for i in items(scroll) if i.metaObject().className().startswith("PixelSlider")), None)
                mixer._writes.clear()
                if slider:
                    wheel_down(slider, slider.width() / 2, slider.height() / 2)
                else:
                    wheel_down(scroll, scroll.width() / 2, scroll.height() / 2)
                QTest.qWait(150)
                assert scroll.property("contentY") > 0, name
                assert not mixer._writes, mixer._writes
                assert pages[page].property("contentItem").property("contentY") == 0, name

            # Where nothing scrolls, the wheel still moves a fader.
            window.setProperty("page", 0)
            QTest.qWait(100)
            fader = next(i for i in items(pages["SystemPage"])
                         if i.metaObject().className().startswith("PixelSlider") and i.isVisible())
            mixer._update({"source": {"name": "evo", "volumes": [1.0] * 6, "mute": False}})
            QTest.qWait(50)
            wheel_down(fader, fader.width() / 2, fader.height() / 2)
            assert mixer._writes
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
            outputs = [i for i in items(window.contentItem()) if i.objectName() == "evoOutput"]
            assert len(outputs) == 2, outputs
            fader = next(i for i in items(outputs[1]) if i.metaObject().className().startswith("PixelSlider"))
            at = fader.mapToItem(window.contentItem(), QPointF(fader.width() * 0.9, fader.height() / 2)).toPoint()
            QTest.mouseClick(window, Qt.LeftButton, Qt.NoModifier, at)
            QTest.qWait(50)
            levels = mixer.model["outputs"]["levels"]
            assert levels[0] == -30.0 and -15 < levels[1] < 0, levels
            assert list(mixer._writes) == ["output1"], mixer._writes

            field = next(i for i in items(outputs[1]) if i.objectName() == "typedValue")
            value = field.parentItem()
            at = value.mapToItem(window.contentItem(), QPointF(value.width() / 2, value.height() / 2)).toPoint()
            window.requestActivate()
            QTest.mouseClick(window, Qt.LeftButton, Qt.NoModifier, at)
            assert field.isVisible()
            field.setProperty("text", "-20,5")
            QTest.keyClick(window, Qt.Key_Return)
            levels = mixer.model["outputs"]["levels"]
            assert levels == [-30.0, -20.5] and not field.isVisible(), levels

            mute = next(i for i in items(outputs[1]) if i.objectName() == "outputMute")
            mute.clicked.emit()
            assert mixer.model["outputs"]["muted"] == [False, True]
            mute.clicked.emit()
            assert mixer.model["outputs"]["levels"] == levels
            """)

    def test_the_diagram_routes_a_source_to_one_output(self):
        # Inputs are mono (both sides); the PC is stereo (left/left,
        # right/right). Only staged: the EVO gets it with "Aplicar".
        self.run_window("""
            from PySide6.QtTest import QTest

            def items(item):
                yield item
                for child in item.childItems():
                    yield from items(child)

            def named(root, name):
                return [i for i in items(root) if i.objectName() == name]

            mix = [[0.0] * 4 for _ in range(4)] + [[0.0, -128.0] * 2, [-128.0, 0.0] * 2] * 3
            mixer._hw_set(mix=mix, phantom=[False] * 4, mute=[False] * 4)
            window.setProperty("page", 2)
            QTest.qWait(100)
            outputs = named(window.contentItem(), "evoOutput")
            routes = named(outputs[1], "route")
            assert len(routes) == 5 and all(r.property("on") for r in routes)

            routes[1].clicked.emit()
            assert mixer.hardware["pending"] == {"1,2": -128, "1,3": -128}, mixer.hardware["pending"]
            assert not routes[1].property("on") and named(outputs[0], "route")[1].property("on")
            routes[1].clicked.emit()
            assert mixer.hardware["pending"] == {}
            routes[4].clicked.emit()
            assert mixer.hardware["pending"] == {"4,2": -128, "5,3": -128}, mixer.hardware["pending"]
            """)

    def test_each_source_has_its_own_level_in_each_output(self):
        self.run_window("""
            from PySide6.QtCore import QPointF
            from PySide6.QtTest import QTest

            def items(item):
                yield item
                for child in item.childItems():
                    yield from items(child)

            def named(root, name):
                return [i for i in items(root) if i.objectName() == name]

            mix = [[0.0] * 4 for _ in range(4)] + [[0.0, -128.0] * 2, [-128.0, 0.0] * 2] * 3
            mixer._hw_set(mix=mix, phantom=[False] * 4, mute=[False] * 4)
            window.setProperty("page", 2)
            QTest.qWait(100)
            pending = lambda: mixer.hardware["pending"]
            outputs = named(window.contentItem(), "evoOutput")
            first, second = (named(o, "routeLevel") for o in outputs)
            assert len(first) == len(second) == 5

            # Each output opens its own levels; closed, it only has its buttons.
            assert not any(i.isVisible() for i in first + second)
            named(outputs[1], "outputAdvanced")[0].clicked.emit()
            assert all(i.isVisible() for i in second) and not any(i.isVisible() for i in first)
            assert not any(i.isVisible() for i in named(outputs[1], "route"))

            second[0].moved.emit(-12)
            assert pending() == {"0,2": -12, "0,3": -12}, pending()
            assert [s.property("value") for s in second] == [-12, 0, 0, 0, 0]
            assert all(s.property("value") == 0 for s in first)
            second[4].moved.emit(-6)                    # stereo: each side on its own
            assert pending() == {"0,2": -12, "0,3": -12, "4,2": -6, "5,3": -6}, pending()

            named(outputs[1], "levelRoute")[0].clicked.emit()        # off, and back where it was
            assert second[0].property("value") == second[0].property("minimum")
            named(outputs[1], "levelRoute")[0].clicked.emit()
            assert second[0].property("value") == -12
            second[0].moved.emit(second[0].property("minimum"))         # all the way down is off
            assert pending()["0,2"] == pending()["0,3"] == -128
            assert not named(outputs[1], "levelRoute")[0].property("on")

            for width, height in ((720, 520), (1000, 640), (1640, 640)):
                window.resize(width, height)
                QTest.qWait(80)
                for card in outputs:                    # nothing sticks out of its card
                    for name in ("outputMute", "outputLevel", "outputAdvanced", "route", "levelRoute", "routeLevel"):
                        for i in (i for i in named(card, name) if i.isVisible()):
                            a, b = (i.mapToItem(card, QPointF(*c)) for c in ((0, 0), (i.width(), i.height())))
                            assert a.x() >= 0 and a.y() >= 0, (width, name, a)
                            assert b.x() <= card.width() and b.y() <= card.height(), (width, name, b)
            """)

    def test_the_pc_tab_shows_one_overall_volume_for_the_evo(self):
        # Its six channels are what the PC sends, not the physical outputs.
        self.run_window("""
            from PySide6.QtTest import QTest

            mixer._flush_timer.setInterval(10**6)       # nothing reaches the system
            name = "alsa_output.usb-Audient_EVO8-00.pro-output-0"
            mixer._update({"sink": {"name": name, "label": "EVO8", "isPro": True,
                                    "volumes": [1.0] * 6, "mute": False}})
            QTest.qWait(100)

            def items(item):
                yield item
                for child in item.childItems():
                    yield from items(child)

            page = next(i for i in items(window.contentItem())
                        if i.metaObject().className().startswith("SystemPage"))
            strips = [i for i in items(page) if i.metaObject().className().startswith("Strip_")]
            titles = [s.property("title") for s in strips]
            assert titles == ["IN 1", "IN 2", "IN 3", "IN 4", "VOLUMEN"], titles
            strips[-1].moved.emit(0.5)
            assert mixer.model["sink"]["volumes"] == [0.5] * 6, mixer.model["sink"]
            """)

    def test_a_usb_microphone_goes_to_reaper_with_one_switch(self):
        self.run_window("""
            from PySide6.QtTest import QTest

            def named(root, name):
                found = [root] if root.objectName() == name else []
                for child in root.childItems():
                    found += named(child, name)
                return found

            jobs = []
            mixer._worker.submit = lambda *job: jobs.append(job)
            mixer._flush_timer.setInterval(10**6)       # nothing reaches the system
            mixer._meters.add = lambda spec: None       # nor opens a microphone
            mixer._meters.remove = lambda name: None
            usb = {"name": "alsa_input.usb-K690", "label": "FIFINE K690", "volume": 1.0,
                   "mute": False, "bluetooth": False}
            evo = {"name": "alsa_output.evo", "label": "EVO 8", "volume": 1.0, "mute": False,
                   "bluetooth": False, "evo": True, "current": True}
            tv = dict(evo, name="alsa_output.hdmi", label="TV (HDMI)", evo=False, current=False)
            headset = dict(usb, name="bluez_input.x", label="Casco", bluetooth=True)
            mixer._update({"mics": [usb, headset], "speakers": [evo, tv]})
            assert mixer._mic_meters == {}              # only listens with its tab in front
            window.setProperty("page", 3)
            QTest.qWait(200)
            assert list(mixer._mic_meters) == [usb["name"]], mixer._mic_meters      # never Bluetooth

            root = window.contentItem()
            cards = named(root, "mic") + named(root, "speaker")
            assert len(cards) == 4 and all(c.width() > 200 and c.height() > 40 for c in cards), cards
            status = lambda: named(root, "micStatus")[0].property("text")
            assert status() == ""
            named(root, "micReaper")[0].toggled.emit()
            assert jobs[-1][0] == "reaper" and jobs[-1][2:] == (usb["name"], True), jobs
            assert "al abrir REAPER" in status(), status()
            mixer._on_done("reaper", {"open": True, "count": 2, "mics": {}, "evo": [1, 2, 0, 0]}, None)
            assert "pon 8 en REAPER" in status(), status()
            mixer._on_done("reaper", {"open": True, "count": 8, "mics": {usb["name"]: 7}, "evo": [1, 2, 3, 4]}, None)
            assert "entrada 7" in status(), status()

            named(root, "useSpeaker")[1].clicked.emit()
            assert [s["current"] for s in mixer.model["speakers"]] == [False, True]
            window.setProperty("page", 0)
            assert mixer._mic_meters == {}
            """)

    def test_other_microphones_can_be_added_to_the_mezcla(self):
        self.run_window("""
            from PySide6.QtCore import QObject
            from PySide6.QtTest import QTest

            def named(root, name):
                found = [root] if root.objectName() == name else []
                for child in root.childItems():
                    found += named(child, name)
                return found

            jobs = []
            mixer._worker.submit = lambda *job: jobs.append(job)
            mixer._flush_timer.setInterval(10**6)       # nothing reaches the system
            usb = {"name": "alsa_input.usb-K690", "label": "FIFINE K690", "volume": 1.0,
                   "mute": False, "bluetooth": False}
            old = {"mics": [usb], "mezclaService": "on", "mezclaInputs": [1, 2], "mezclaMics": [None] * 4,
                   "gains": [1.0, 1.0, .5, .5, 0.0, 0.0]}
            mixer._hold.clear()
            mixer._update(old)
            window.setProperty("page", 1)
            QTest.qWait(200)
            menu = window.findChild(QObject, "addMenu")
            menu.open()
            QTest.qWait(200)
            offered = lambda: [i.property("modelData")["label"] for i in named(menu.property("contentItem"), "addable")]
            note = lambda: named(menu.property("contentItem"), "addNote")[0].property("text")
            assert offered() == ["IN 3", "IN 4"] and "apaga y enciende" in note(), (offered(), note())

            mixer._update({"gains": old["gains"] + [0.0] * 4})
            QTest.qWait(50)
            assert offered() == ["IN 3", "IN 4", "FIFINE K690"] and note() == "", (offered(), note())
            named(menu.property("contentItem"), "addable")[2].chosen.emit()
            assert jobs[-1][0] == "mezcla-mic" and jobs[-1][2:] == (usb["name"], usb["label"], True), jobs
            QTest.qWait(50)
            strip, = named(window.contentItem(), "mezclaMic")
            assert strip.width() > 80 and strip.property("title") == "FIFINE K690"
            assert offered() == ["IN 3", "IN 4"], offered()
            strip.moved.emit(0.5)
            assert mixer.model["gains"][6] == 0.5, mixer.model["gains"]
            mixer._update({"mics": []})                 # unplugged: still there, and says so
            QTest.qWait(50)
            strip, = named(window.contentItem(), "mezclaMic")
            assert strip.property("subtitle") == "desconectado"
            strip.removeClicked.emit()
            assert mixer.model["mezclaMics"] == [None] * 4
            """)
