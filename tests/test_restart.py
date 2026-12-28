import types
import unittest
from unittest import mock

from evo8 import alsa, hw, monitor, pw, restart, state, usb

LIVE = {"mix": [[0.0] * 4] * 10, "loopback": "pc12", "loopbackRaw": [6, 7],
        "phantom": [False, True, False, False], "mute": [False, False, True, False]}
AFTER = dict(LIVE, phantom=[False] * 4)


class Restart(unittest.TestCase):
    """The order of a restart, with nothing of it reaching a real EVO."""

    def setUp(self):
        self.calls = []
        def record(name, result=None):
            def call(*args):
                self.calls.append((name, *args))
                if isinstance(result, Exception):
                    raise result
                return result
            return call
        self.record = record
        for target, name, new in (
            (usb, "find_device", lambda: object()),
            (usb, "reset", record("reset")),
            (hw, "read_all", record("read", LIVE)),
            (hw, "restore", record("restore", AFTER)),
            (alsa, "outputs", lambda: {"levels": [-23.5, -127.0]}),
            (alsa, "preamp", lambda: {"gains": [25.5, 26.0, -8.0, -8.0]}),
            (alsa, "set_output", record("output")),
            (alsa, "restore_preamp", record("preamp")),
            (pw, "default_sink", lambda: "evo"),
            (pw, "sink_ports", lambda: ["evo:1"]),
            (monitor, "is_on", lambda: False),
            (monitor, "turn_on", record("monitor")),
            (state, "load", lambda: {"hw": {"loopback": "pc34"}}),
        ):
            self.patch(target, name, new)

    def patch(self, target, name, new):
        p = mock.patch.object(target, name, new)
        p.start()
        self.addCleanup(p.stop)

    def test_live_levels_come_back_volumes_first(self):
        result = restart.restart()
        self.assertEqual(self.calls, [
            ("read",), ("reset",), ("output", 1, -23.5), ("output", 2, -127.0),
            ("preamp", {"1": 25.5, "2": 26.0, "3": -8.0, "4": -8.0}),
            ("restore", LIVE, {0: False, 1: False, 2: True, 3: False})])
        self.assertEqual(result, {"hw": AFTER, "phantomOff": [2]})
        self.assertIn("IN 2", restart.summary(result))

    def test_one_that_does_not_answer_gets_what_was_saved(self):
        self.patch(hw, "read_all", self.record("read", OSError("timeout")))
        self.assertEqual(restart.restart()["phantomOff"], [])
        self.assertEqual(self.calls[-1], ("restore", {"loopback": "pc34"}, None))

    def test_the_monitor_is_heard_again(self):
        self.patch(monitor, "is_on", lambda: True)
        restart.restart()
        self.assertEqual(self.calls[-1], ("monitor",))

    def test_one_that_does_not_return_asks_for_the_cable(self):
        self.patch(alsa, "preamp", self.record("gone", alsa.AlsaError("no card")))
        self.patch(restart, "RETURN_S", 0)
        with self.assertRaisesRegex(usb.UsbError, "cable"):
            restart.restart()
        self.assertNotIn("restore", [c[0] for c in self.calls])

    def test_without_an_evo_nothing_is_touched(self):
        self.patch(usb, "find_device", self.record("find", usb.UsbError("no está")))
        with self.assertRaises(usb.UsbError):
            restart.restart()
        self.assertEqual(self.calls, [("find",)])


class PortReset(unittest.TestCase):
    def reset_with(self, error):
        class USBError(OSError):
            backend_error_code = error
        device = mock.Mock()
        device.reset.side_effect = USBError("x") if error else None
        lib = types.SimpleNamespace(core=types.SimpleNamespace(USBError=USBError), util=mock.Mock())
        with (mock.patch.object(usb, "_usb", lambda: lib), mock.patch.object(usb, "find_device", lambda: device),
              mock.patch.object(usb.time, "sleep")):
            usb.reset()
        device.ctrl_transfer.assert_not_called()

    def test_coming_back_as_a_new_device_is_a_success(self):
        for code in (None, -5, -4):
            self.reset_with(code)

    def test_without_permission_it_says_so(self):
        with self.assertRaisesRegex(usb.UsbError, "no se pudo reiniciar"):
            self.reset_with(-3)
