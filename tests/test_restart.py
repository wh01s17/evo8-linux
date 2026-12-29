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
            (hw, "restart", record("restart", (LIVE, AFTER))),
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
            ("restart", {"loopback": "pc34"}), ("output", 1, -23.5), ("output", 2, -127.0),
            ("preamp", {"1": 25.5, "2": 26.0, "3": -8.0, "4": -8.0})])
        self.assertEqual(result, {"hw": AFTER, "phantomOff": [2]})
        self.assertIn("IN 2", restart.summary(result))

    def test_one_that_does_not_answer_asks_for_the_cable(self):
        self.patch(hw, "restart", self.record("restart", OSError("timeout")))
        with self.assertRaisesRegex(usb.UsbError, "cable"):
            restart.restart()

    def test_the_monitor_is_heard_again(self):
        self.patch(monitor, "is_on", lambda: True)
        restart.restart()
        self.assertEqual(self.calls[-1], ("monitor",))

    def test_one_that_does_not_return_asks_for_the_cable(self):
        self.patch(alsa, "preamp", self.record("gone", alsa.AlsaError("no card")))
        self.patch(restart, "RETURN_S", 0)
        with self.assertRaisesRegex(usb.UsbError, "cable"):
            restart.restart()
        self.assertNotIn("output", [c[0] for c in self.calls])

    def test_without_an_evo_nothing_is_touched(self):
        self.patch(usb, "find_device", self.record("find", usb.UsbError("no está")))
        with self.assertRaises(usb.UsbError):
            restart.restart()
        self.assertEqual(self.calls, [("find",)])


class FakeDevice:
    """The USB side: what is asked of the device, in order."""

    def __init__(self, log, reset_error=None):
        self.log, self.reset_error = log, reset_error

    def is_kernel_driver_active(self, i):
        return True

    def detach_kernel_driver(self, i):
        self.log.append(f"detach {i}")

    def attach_kernel_driver(self, i):
        self.log.append(f"attach {i}")

    def reset(self):
        self.log.append("reset")
        if self.reset_error:
            raise self.reset_error


class USBError(OSError):
    def __init__(self, code):
        super().__init__("x")
        self.backend_error_code = code


class CardName(unittest.TestCase):
    """PipeWire must follow the card as it leaves and returns, or it ends up as
    "...EVO8-00.2", without its profile and with its inputs renamed."""

    def setUp(self):
        self.log = []
        self.device = FakeDevice(self.log)
        # PipeWire takes three looks to notice that the card left.
        self.late = 3
        lib = types.SimpleNamespace(core=types.SimpleNamespace(USBError=USBError), util=mock.Mock())
        for target, name, new in ((usb, "_usb", lambda: lib), (usb, "find_device", lambda: self.device),
                                  (usb.time, "sleep", lambda s: None), (pw, "run", self.cards)):
            p = mock.patch.object(target, name, new)
            p.start()
            self.addCleanup(p.stop)

    def cards(self, *args):
        if "detach 2" in self.log:
            self.late -= 1
            if self.late < 0:
                self.log.append("dropped")
                return "51\talsa_card.pci-0000_01_00.1\talsa\n"
        return "60\talsa_card.usb-Audient_EVO8-00\talsa\n"

    def test_it_returns_only_after_pipewire_dropped_it(self):
        with usb.session():
            self.log.append("work")
        self.assertEqual(self.log, ["detach 0", "detach 1", "detach 2", "work", "dropped", "attach 0"])

    def test_a_card_that_just_came_back_is_let_in_first(self):
        # Taken away half created, WirePlumber would keep its name for good.
        looks = []
        def cards(*args):
            looks.append(list(self.log))
            return "60\talsa_card.usb-Audient_EVO8-00\talsa\n" if len(looks) == 3 else "51\tother\talsa\n"
        with mock.patch.object(pw, "run", cards), usb.session():
            pass
        self.assertEqual(looks[:3], [[], [], []])           # nothing detached until it was there

    def test_a_restart_takes_the_card_away_only_once(self):
        with mock.patch.object(hw, "_read", lambda s: LIVE), mock.patch.object(hw, "_write") as write:
            before, _ = hw.restart({})
        self.assertEqual(before, LIVE)
        self.assertEqual(self.log, ["detach 0", "detach 1", "detach 2", "reset", "dropped", "attach 0"])
        self.assertEqual(write.call_args.args[2], "pc12")
        self.assertEqual(write.call_args.kwargs["mute"], {0: False, 1: False, 2: True, 3: False})

    def test_one_that_does_not_answer_gets_what_was_saved(self):
        with (mock.patch.object(hw, "_read", side_effect=OSError("timeout")),
              mock.patch.object(hw, "_write") as write):
            before, _ = hw.restart({"loopback": "pc34"})
        self.assertEqual(before, {"loopback": "pc34"})
        self.assertEqual(write.call_args.args[2], "pc34")

    def test_one_back_as_a_new_device_is_left_to_the_kernel(self):
        for code in usb.GONE:
            self.log.clear()
            self.device.reset_error = USBError(code)
            with (mock.patch.object(hw, "_read", lambda s: LIVE), mock.patch.object(hw, "apply") as apply):
                hw.restart({})
            self.assertNotIn("attach 0", self.log)
            apply.assert_called_once()

    def test_a_failed_reset_still_gives_the_card_back(self):
        self.device.reset_error = USBError(-3)
        with mock.patch.object(hw, "_read", lambda s: LIVE), self.assertRaisesRegex(usb.UsbError, "no se pudo"):
            hw.restart({})
        self.assertEqual(self.log[-1], "attach 0")

    def test_without_pipewire_it_does_not_wait(self):
        with mock.patch.object(pw, "run", lambda *a: ""), usb.session():
            pass
        self.assertEqual(self.log[-1], "attach 0")
