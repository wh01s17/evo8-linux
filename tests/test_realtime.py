import tempfile
import unittest
from pathlib import Path
from unittest import mock

from evo8 import mix, monitor, pw, rt


def busctl(portal: str, rtkit: str):
    """A fake pw.run answering busctl for the portal and for rtkit."""
    def run(*args, **kwargs):
        if args[0] != "busctl":
            return ""
        return portal if args[1] == "--user" else rtkit
    return run


class Realtime(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.object(rt.shutil, "which", return_value="/usr/bin/busctl")
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_portal_stuck_at_zero_is_a_problem(self):
        with mock.patch.object(pw, "run", busctl("x 0\n", "x 200000\n")):
            self.assertEqual(rt.limits(), (0, 200000))
            message = rt.problem()
        self.assertIn("200000", message)
        self.assertIn(rt.FIX, message)

    def test_portal_in_step_with_rtkit_is_fine(self):
        with mock.patch.object(pw, "run", busctl("x 200000\n", "x 200000\n")):
            self.assertEqual(rt.problem(), "")

    def test_zero_without_rtkit_kills_nothing(self):
        with mock.patch.object(pw, "run", busctl("x 0\n", "")):
            self.assertEqual(rt.limits(), (0, None))
            self.assertEqual(rt.problem(), "")

    def test_no_busctl_cannot_tell(self):
        with mock.patch.object(rt.shutil, "which", return_value=None):
            self.assertEqual(rt.limits(), (None, None))
            self.assertEqual(rt.problem(), "")


class MonitorQuantum(unittest.TestCase):
    def setUp(self):
        self.forced = 0
        self.sink = "alsa_output.usb-Audient_EVO8-00.pro-output-0"
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for target, attr, value in (
            (pw, "force_quantum", lambda: self.forced),
            (pw, "set_force_quantum", self._set),
            (pw, "default_sink", lambda: self.sink),
            (monitor, "is_on", lambda: True),
            (monitor, "available", lambda: True),
            (monitor, "MARKER", Path(tmp.name) / "marker"),
            (monitor, "INPUTS_FILE", Path(tmp.name) / "inputs"),
            (monitor, "STARTING", Path(tmp.name) / "starting"),
        ):
            patcher = mock.patch.object(target, attr, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def _set(self, value):
        self.forced = value

    def test_wired_output_gets_the_low_quantum(self):
        monitor.update_quantum()
        self.assertEqual(self.forced, monitor.QUANTUM)

    def test_bluetooth_output_is_left_alone(self):
        self.sink = "bluez_output.B8_D5_0B_AF_50_23.1"
        monitor.update_quantum()
        self.assertEqual(self.forced, 0)

    def test_switching_to_bluetooth_while_on_releases_it(self):
        monitor.update_quantum()
        self.sink = "bluez_output.B8_D5_0B_AF_50_23.1"
        self.assertEqual(monitor.status(), "on")
        self.assertEqual(self.forced, 0)

    def test_never_undoes_a_quantum_someone_else_forced(self):
        self.forced = 256
        self.sink = "bluez_output.B8_D5_0B_AF_50_23.1"
        monitor.update_quantum()
        self.assertEqual(self.forced, 256)

    def turn_on(self, mics, fail=False):
        """Turn it on from off; the steps it took, in order."""
        steps, linked = [], []

        def link(port, want):
            if fail:
                raise RuntimeError("no link")
            linked.append(port)
            steps.append(("link", self.forced))

        def sleep(seconds):
            monitor.update_quantum()        # another process looks meanwhile
            steps.append(("wait", self.forced))

        with mock.patch.object(monitor, "is_on", lambda: bool(linked)), \
                mock.patch.object(monitor, "_any_input_linked", return_value=False), \
                mock.patch.object(monitor, "_sync_port", link), \
                mock.patch.object(monitor, "_listen_inputs", return_value=[]), \
                mock.patch.object(monitor, "sync_inputs"), \
                mock.patch.object(pw, "sink_ports", return_value=["out:playback_AUX0"]), \
                mock.patch.object(mix, "mics", return_value=mics), \
                mock.patch.object(mix, "steady_mics"), \
                mock.patch.object(monitor.time, "sleep", sleep):
            try:
                monitor.turn_on()
            except RuntimeError:
                steps.append(("failed", self.forced))
        self.assertFalse(monitor.STARTING.exists())
        return steps

    def test_other_microphones_settle_before_anything_is_heard(self):
        q = monitor.QUANTUM
        self.assertEqual(self.turn_on([{"name": "usb"}, None]), [("wait", q), ("link", q)])
        self.assertEqual(self.forced, q)

    def test_no_wait_with_only_the_evo_or_an_unchanged_quantum(self):
        q = monitor.QUANTUM
        self.assertEqual(self.turn_on([None, None]), [("link", q)])
        self.assertEqual(self.turn_on([{"name": "usb"}]), [("link", q)])

    def test_a_failed_start_gives_the_quantum_back(self):
        self.assertEqual(self.turn_on([{"name": "usb"}], fail=True)[-1], ("failed", 0))


if __name__ == "__main__":
    unittest.main()
