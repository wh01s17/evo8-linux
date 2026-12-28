import unittest
from unittest import mock

from evo8 import devices, pw

EVO = "alsa_input.usb-Audient_EVO8-00.pro-input-0"
CAM, K690 = "alsa_input.usb-cam", "alsa_input.usb-K690"
OUT = [f"{EVO}:capture_AUX{i}" for i in range(6)] + [f"{m}:capture_{c}" for m in (CAM, K690) for c in ("FL", "FR")]


def reaper_in(count):
    return ["alsa_output.x:playback_FL"] + [f"REAPER:in{n}" for n in range(1, count + 1)]


def autoconnected(count):
    """What REAPER links by itself: every capture port in order."""
    return {src: [f"REAPER:in{n}"] for n, src in enumerate(OUT[:count], start=1)}


def plan(count, links, want):
    return devices.plan_reaper(OUT, reaper_in(count), links, want, EVO)


class Reaper(unittest.TestCase):
    def test_takes_the_input_reaper_gave_to_the_webcam(self):
        self.assertEqual(plan(8, autoconnected(8), [K690]),
                         ([(f"{CAM}:capture_FL", "REAPER:in7")], [(f"{K690}:capture_FL", "REAPER:in7")]))

    def test_already_alone_on_an_input_is_left_alone(self):
        self.assertEqual(plan(10, autoconnected(10), [K690]), ([], []))

    def test_nothing_connected_also_brings_the_evo(self):
        cut, make = plan(8, {}, [K690])
        self.assertEqual(cut, [])
        self.assertEqual(make, [(f"{K690}:capture_FL", "REAPER:in7")]
                         + [(f"{EVO}:capture_AUX{k}", f"REAPER:in{k + 1}") for k in range(4)])

    def test_two_microphones_never_share_an_input(self):
        _, make = plan(8, autoconnected(6), [K690, CAM])
        self.assertEqual(make, [(f"{K690}:capture_FL", "REAPER:in7"), (f"{CAM}:capture_FL", "REAPER:in8")])

    def test_no_room_touches_nothing(self):
        self.assertEqual(plan(2, autoconnected(2), [K690]), ([], []))

    def test_what_someone_else_connected_is_respected(self):
        links = dict(autoconnected(6), **{"synth:out": ["REAPER:in7"]})
        self.assertEqual(plan(8, links, [K690])[1], [(f"{K690}:capture_FL", "REAPER:in8")])

    def test_unplugged_or_closed(self):
        self.assertEqual(plan(8, autoconnected(6), ["alsa_input.gone"]), ([], []))
        self.assertEqual(devices.plan_reaper(OUT, ["x:playback_FL"], {}, [K690], EVO), ([], []))

    def test_links_are_read_by_output_port(self):
        text = f"{K690}:capture_FL\n  |-> REAPER:in7\nREAPER:in7\n  |<- {K690}:capture_FL\n"
        with mock.patch.object(pw, "run", return_value=text):
            self.assertEqual(pw.links(), {f"{K690}:capture_FL": ["REAPER:in7"]})


class Listing(unittest.TestCase):
    @staticmethod
    def entry(name, **props):
        return {"name": name, "mute": False, "volume": {"l": {"value": 32768}, "r": {"value": 65536}},
                "properties": {"device.api": "alsa", "device.class": "sound",
                               **{k.replace("_", ".", 1): v for k, v in props.items()}}}

    def test_microphones_without_the_evo_monitors_or_virtual_ones(self):
        virtual = {"name": "Mezcla", "properties": {}}
        monitor = self.entry("alsa_output.x.monitor")
        monitor["properties"]["device.class"] = "monitor"
        mic = self.entry(K690, device_description="FIFINE K690")
        found = devices.mics([self.entry(EVO), virtual, monitor, mic])
        self.assertEqual([(d["label"], d["volume"]) for d in found], [("FIFINE K690", 1.0)])

    def test_speakers_name_the_screen_and_mark_the_selected_one(self):
        hdmi = self.entry("alsa_output.pci.hdmi-stereo", node_nick="SAMSUNG")
        evo = self.entry("alsa_output.usb-Audient_EVO8-00.pro-output-0")
        jack = self.entry("alsa_output.usb-K690", device_form_factor="microphone",
                          device_description="FIFINE K690 Microphone")
        found = devices.speakers([hdmi, evo, jack], hdmi["name"])
        self.assertEqual([(d["label"], d["current"]) for d in found],
                         [("EVO 8", False), ("Audífonos del FIFINE K690", False), ("SAMSUNG (HDMI)", True)])

    def test_find_needs_one_match(self):
        found = devices.mics([self.entry(K690, device_description="FIFINE K690"),
                              self.entry(CAM, device_description="Webcam")])
        self.assertEqual(devices.find(found, "fifine")["name"], K690)
        for text in ("usb", "nada"):
            with self.assertRaises(devices.DevicesError):
                devices.find(found, text)


if __name__ == "__main__":
    unittest.main()
