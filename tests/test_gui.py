import json
import unittest

from evo8 import profiles
from evo8.gui import snapshot
from evo8.gui.inputs import InputMutes
from evo8.gui.meters import CLIP_HOLD_S, CLIP_PEAK, Reader, clip_lights


def vol(*values):
    return {f"ch{i}": {"value": v} for i, v in enumerate(values)}


SINKS = [
    {"index": 60, "name": "alsa_output.usb-Audient_EVO8-00.pro-output-0", "mute": False,
     "volume": vol(65536, 65536, 32768, 32768, 0, 0), "properties": {"device.nick": "EVO8"}},
    {"index": 46, "name": "Compartido", "mute": False, "volume": vol(65536, 65536), "properties": {}},
]
SOURCES = [{"name": "Mezcla", "mute": True, "volume": vol(52429), "properties": {}},
           {"name": "alsa_input.usb-Audient_EVO8-00.pro-input-0", "mute": False,
            "volume": vol(65536, 32768, 65536, 65536, 65536, 65536), "properties": {}}]
INPUTS = [
    {"index": 7, "sink": 60, "mute": False, "volume": vol(65536, 65536),
     "properties": {"node.name": "mezcla.compartido.escucha", "object.id": "45"}},
    {"index": 9, "sink": 46, "mute": False, "volume": vol(62259, 62259),
     "properties": {"node.name": "Firefox", "application.name": "Firefox", "object.id": "140"}},
    {"index": 10, "sink": 60, "mute": True, "volume": vol(32768, 32768),
     "properties": {"node.name": "evo8.meter.suma", "object.id": "200"}},
]


class Snapshot(unittest.TestCase):
    def setUp(self):
        self.s = snapshot.build(SINKS, SOURCES, INPUTS, SINKS[0]["name"])

    def test_sink(self):
        self.assertEqual(self.s["sink"]["label"], "EVO8")
        self.assertTrue(self.s["sink"]["isPro"])
        self.assertEqual(self.s["sink"]["volumes"], [1.0, 1.0, 0.5, 0.5, 0.0, 0.0])

    def test_interface_inputs_as_the_system_sees_them(self):
        self.assertEqual(self.s["source"]["volumes"][:2], [1.0, 0.5])
        self.assertFalse(self.s["source"]["mute"])

    def test_mezcla_off(self):
        s = snapshot.build(SINKS[:1], SOURCES[1:], INPUTS[1:2], SINKS[0]["name"])
        self.assertIsNone(s["mezcla"])
        self.assertIsNone(s["escucha"])
        self.assertFalse(s["streams"][0]["shared"])
        self.assertIsNotNone(s["source"])

    def test_mezcla_and_listening(self):
        self.assertEqual(self.s["mezcla"], {"volume": 0.8, "mute": True})
        self.assertEqual(self.s["escucha"], {"index": 7, "volume": 1.0, "mute": False})

    def test_apps_hide_plumbing_and_know_sharing(self):
        self.assertEqual([a["label"] for a in self.s["streams"]], ["Firefox"])
        app = self.s["streams"][0]
        self.assertTrue(app["shared"])
        self.assertEqual(app["nodeId"], "140")
        self.assertAlmostEqual(app["volume"], 0.95, places=2)

    def test_raw(self):
        self.assertEqual(snapshot.raw(0.5), "32768")
        self.assertEqual(snapshot.raw(-1), "0")


class InputMuteSolo(unittest.TestCase):
    def test_mute_only_that_input_and_back(self):
        m = InputMutes()
        vols = m.toggle_mute([1.0, 0.7, 1.0, 1.0], False, 1)
        self.assertEqual(vols, [1.0, 0.0, 1.0, 1.0])
        self.assertEqual(m.toggle_mute(vols, False, 1), [1.0, 0.7, 1.0, 1.0])

    def test_unknown_level_comes_back_at_standard(self):
        self.assertEqual(InputMutes().toggle_mute([0.0, 1.0], False, 0), [1.0, 1.0])

    def test_solo_and_back_keeps_manual_mutes_and_the_loopback(self):
        m = InputMutes()
        vols = m.toggle_mute([0.9, 0.7, 0.4, 0.5, 0.8, 0.8], False, 3)
        vols = m.toggle_solo(vols, False, 1)
        self.assertEqual(vols, [0.0, 0.7, 0.0, 0.0, 0.8, 0.8])
        self.assertEqual((m.solo, m.cut), ({1}, {0, 2}))
        self.assertEqual(m.toggle_solo(vols, False, 1), [0.9, 0.7, 0.4, 0.0, 0.8, 0.8])
        self.assertEqual((m.solo, m.cut), (set(), set()))

    def test_several_solos(self):
        m = InputMutes()
        vols = m.toggle_solo([0.9, 0.7, 0.4, 0.5], False, 1)
        vols = m.toggle_solo(vols, False, 0)
        self.assertEqual(vols, [0.9, 0.7, 0.0, 0.0])
        vols = m.toggle_solo(vols, False, 1)
        self.assertEqual(vols, [0.9, 0.0, 0.0, 0.0])
        self.assertEqual(m.toggle_solo(vols, False, 0), [0.9, 0.7, 0.4, 0.5])

    def test_solo_of_a_muted_input_makes_it_sound(self):
        m = InputMutes()
        vols = m.toggle_mute([0.9, 0.7], False, 1)
        self.assertEqual(m.toggle_solo(vols, False, 1), [0.0, 0.7])

    def test_mute_during_a_solo_only_changes_what_comes_back(self):
        m = InputMutes()
        vols = m.toggle_solo([0.9, 0.7, 0.4], False, 1)
        self.assertEqual(m.toggle_mute(vols, False, 0), vols)
        self.assertEqual(m.toggle_solo(vols, False, 1), [0.0, 0.7, 0.4])

    def test_whole_source_muted_brings_back_only_that_input(self):
        for name in ("toggle_mute", "toggle_solo"):
            m = InputMutes()
            vols = getattr(m, name)([1.0, 0.7, 0.4, 0.0, 0.9, 0.9], True, 1)
            self.assertEqual(vols, [0.0, 0.7, 0.0, 0.0, 0.9, 0.9])
            self.assertEqual(m.cut, set())      # ending the solo must not open the others

    def test_a_fader_raised_during_a_solo_joins_it(self):
        m = InputMutes()
        m.toggle_solo([0.9, 0.7, 0.4], False, 1)
        m.settle([0.3, 0.7, 0.0])
        self.assertEqual((m.solo, m.cut), ({0, 1}, {2}))

    def test_survives_closing_the_window(self):
        m = InputMutes()
        vols = m.toggle_solo([0.9, 0.7, 0.4], False, 1)
        again = InputMutes(json.loads(json.dumps(m.saved_form())))
        again.settle(vols)
        self.assertEqual(again.toggle_solo(vols, False, 1), [0.9, 0.7, 0.4])


class ClipLights(unittest.TestCase):
    def test_lit_while_clipping_then_out_by_itself(self):
        until, lit = clip_lights({}, {"mezcla": [0.5]}, now=10)
        self.assertEqual(lit, {"mezcla": [False]})
        until, lit = clip_lights(until, {"mezcla": [1.3]}, now=11)        # past 0 dBFS (float)
        self.assertEqual(lit, {"mezcla": [True]})
        until, lit = clip_lights(until, {"mezcla": [0.1]}, now=11 + CLIP_HOLD_S - 0.1)
        self.assertEqual(lit, {"mezcla": [True]})                          # a peak is still seen
        until, lit = clip_lights(until, {"mezcla": [0.1]}, now=11 + CLIP_HOLD_S + 0.1)
        self.assertEqual(lit, {"mezcla": [False]})                         # and then goes out

    def test_clipping_again_keeps_it_on(self):
        until, _ = clip_lights({}, {"mezcla": [1.0]}, now=0)
        until, _ = clip_lights(until, {"mezcla": [1.0]}, now=1.5)
        _, lit = clip_lights(until, {"mezcla": [0.0]}, now=3)
        self.assertEqual(lit, {"mezcla": [True]})

    def test_per_channel_and_at_the_threshold(self):
        _, lit = clip_lights({}, {"suma": [0.2, CLIP_PEAK, 0.99, 0]}, now=0)
        self.assertEqual(lit["suma"], [False, True, False, False])


def prof(name, desc, sinks, sources):
    return {"name": name, "description": desc, "sinks": sinks, "sources": sources}


class Profiles(unittest.TestCase):
    RAW = [{
        "name": "alsa_card.usb-Audient_EVO8-00", "description": "EVO8",
        "active": "output:analog-surround-21+input:analog-surround-41",
        "profiles": [
            prof("output:analog-surround-21+input:analog-surround-21", "2.1 + 2.1", 1, 1),
            prof("output:analog-surround-21+input:analog-surround-41", "2.1 + 4.1", 1, 1),
            prof("output:analog-surround-21", "2.1 out", 1, 0),
            prof("pro-audio", "Pro Audio", 1, 1),
        ],
    }, {
        "name": "alsa_card.pci-0000_01_00.1", "description": "GP106", "active": "output:hdmi-stereo",
        "profiles": [prof("output:hdmi-stereo", "HDMI", 1, 0), prof("pro-audio", "Pro Audio", 4, 0)],
    }]

    def test_curated_with_warning(self):
        cards = profiles.cards(self.RAW)
        evo = cards[0]
        self.assertEqual([p["label"] for p in evo["profiles"]],
                         ["Pro Audio", "Estándar", "Solo salida", "2.1 + 4.1"])
        self.assertEqual(evo["warning"], "Requiere Pro Audio")
        self.assertEqual([p["hint"] for p in evo["profiles"]][:3],
                         ["cada canal aparte · lo usa la Mezcla",
                          "entrada y salida comunes", "solo sonido, sin entrada"])
        self.assertEqual(cards[1]["label"], "HDMI")
        self.assertEqual(cards[1]["warning"], "")

    def test_bluetooth_hints(self):
        raw = [{"name": "bluez_card.AA", "description": "Parlante", "active": "a2dp-sink",
                "profiles": [prof("headset-head-unit", "Headset", 1, 1), prof("a2dp-sink", "A2DP", 1, 0)]}]
        self.assertEqual([(p["label"], p["hint"]) for p in profiles.cards(raw)[0]["profiles"]],
                         [("Estándar", "con micrófono, menor calidad"),
                          ("Solo salida", "solo sonido, alta calidad")])


class MeterTarget(unittest.TestCase):
    def test_a_meter_never_listens_to_another_microphone(self):
        # Falling back would open the default one: a Bluetooth headset's
        # drops it to call quality. Without linger the stream just ends, and
        # without dont-move it does not find the EVO when it returns.
        for passive in (True, False):
            props = Reader("m", "evo", 4, False, passive)._cmd()[-2]
            self.assertIn("node.dont-fallback = true", props)
            self.assertIn("node.linger = true", props)
            self.assertIn("node.dont-move = true", props)


if __name__ == "__main__":
    unittest.main()
