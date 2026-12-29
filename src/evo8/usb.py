"""USB Audio Class requests to the EVO 8's control units.

What EVO Control (Windows/macOS) does, recovered from EVO.exe (UacLib): every
setting is a standard UAC2 class request on the audio control interface (0):

    SET: bmRequestType 0x21, GET: 0xA1
    bRequest  CUR (0x01) or RANGE (0x02)
    wValue    (control selector << 8) | channel / mixer control number
    wIndex    (unit id << 8) | 0

Linux only lets a process send class requests to an interface it has claimed,
and snd-usb-audio holds interface 0 while the card exists. So a batch of
requests runs inside `session()`: the audio interfaces are detached from
snd-usb-audio, the requests go out, and the driver is reattached, which brings
the card back. Audio stops for that moment (about a second), so writes are
batched and meant for setup, not for live faders.
"""

from __future__ import annotations

import contextlib
import struct
import time

from . import pw

VENDOR_ID = 0x2708
PRODUCT_ID = 0x0007          # EVO 8
CONTROL_IFACE = 0
AUDIO_IFACES = (0, 1, 2)     # control + playback + capture streaming

REQ_CUR = 0x01
REQ_RANGE = 0x02
TYPE_SET = 0x21              # class | interface, host to device
TYPE_GET = 0xA1              # class | interface, device to host
TIMEOUT_MS = 1000
CARD_NAME = "Audient_EVO8"   # in the name PipeWire gives the card
APPEAR_S = 4.0               # for a card that has just come back to be listed
SETTLE_S = 0.2               # and for WirePlumber to be done with it
VANISH_S = 3.0               # for one we took to be dropped
GONE = (-4, -5)              # libusb's NO_DEVICE and NOT_FOUND


class UsbError(RuntimeError):
    pass


def _usb():
    try:
        import usb.core
        import usb.util
    except ImportError as e:  # pragma: no cover - depends on the host
        raise UsbError("falta pyusb (pacman -S python-pyusb)") from e
    return usb


def find_device():
    usb = _usb()
    dev = usb.core.find(idVendor=VENDOR_ID, idProduct=PRODUCT_ID)
    if dev is None:
        raise UsbError("no se encontró la EVO 8 (2708:0007)")
    return dev


def _wait_card(present: bool, timeout: float) -> bool:
    """Wait until PipeWire shows the EVO's card, or no longer does.

    WirePlumber (0.5.21, monitors/alsa.lua) never frees the name of a card that
    leaves before it finished creating it. From then on, and until WirePlumber
    restarts, the EVO is "...EVO8-00.2": without its saved profile (Pro Audio),
    and its inputs under a name nobody looks for. So a card that has just come
    back must be let in before it is taken away again."""
    end = time.monotonic() + timeout
    while True:
        cards = pw.run("pactl", "list", "short", "cards")
        if not cards or (CARD_NAME in cards) == present:    # no PipeWire: nobody to wait for
            return True
        if time.monotonic() >= end:
            return False
        time.sleep(0.05)


class Session:
    """Requests on a device whose audio interfaces we hold."""

    def __init__(self, dev):
        self.dev = dev
        self.gone = False       # after a reset it came back as a new device

    def reset(self) -> bool:
        """USB port reset: the device starts over, with no class request
        involved. False when it came back as a new device: this session is
        then over, and the kernel has already given it to the driver."""
        usb = _usb()
        try:
            self.dev.reset()
            usb.util.claim_interface(self.dev, CONTROL_IFACE)
        except usb.core.USBError as e:
            if e.backend_error_code not in GONE:
                raise UsbError(f"no se pudo reiniciar la EVO 8: {e}") from e
            self.gone = True
        return not self.gone

    def get(self, unit: int, selector: int, channel: int, length: int, request: int = REQ_CUR) -> bytes:
        data = self.dev.ctrl_transfer(TYPE_GET, request, (selector << 8) | (channel & 0xFF),
                                      (unit << 8) | CONTROL_IFACE, length, TIMEOUT_MS)
        return bytes(data)

    def set(self, unit: int, selector: int, channel: int, data: bytes, request: int = REQ_CUR) -> None:
        n = self.dev.ctrl_transfer(TYPE_SET, request, (selector << 8) | (channel & 0xFF),
                                   (unit << 8) | CONTROL_IFACE, data, TIMEOUT_MS)
        if n != len(data):
            raise UsbError(f"short write to unit {unit} selector {selector}: {n}/{len(data)}")

    # Common payloads: UAC2 volumes are signed 16-bit in 1/256 dB.
    def get_s16(self, unit: int, selector: int, channel: int) -> int:
        return struct.unpack("<h", self.get(unit, selector, channel, 2))[0]

    def set_s16(self, unit: int, selector: int, channel: int, value: int) -> None:
        self.set(unit, selector, channel, struct.pack("<h", value))

    def range_s16(self, unit: int, selector: int, channel: int) -> list[tuple[int, int, int]]:
        """RANGE answer: wNumSubRanges then (min, max, res) triples."""
        head = self.get(unit, selector, channel, 2, REQ_RANGE)
        count = struct.unpack("<H", head)[0]
        raw = self.get(unit, selector, channel, 2 + 6 * count, REQ_RANGE)
        return [struct.unpack_from("<hhh", raw, 2 + 6 * i) for i in range(count)]


@contextlib.contextmanager
def session(settle: float = 0.0):
    """Detach snd-usb-audio, yield a Session, then give the card back.

    All audio interfaces are detached: if only the control interface went, the
    driver would keep the old card half-alive on the streaming ones and refuse
    to create a new one on reattach. Reattaching interface 0 is enough for it
    to claim the streaming interfaces again. PipeWire has to follow
    each step, see _wait_card()."""
    usb = _usb()
    dev = find_device()
    _wait_card(True, APPEAR_S)
    time.sleep(SETTLE_S)
    detached = []
    held = Session(dev)
    try:
        for i in AUDIO_IFACES:
            if dev.is_kernel_driver_active(i):
                dev.detach_kernel_driver(i)
                detached.append(i)
        usb.util.claim_interface(dev, CONTROL_IFACE)
        yield held
    finally:
        with contextlib.suppress(Exception):
            usb.util.release_interface(dev, CONTROL_IFACE)
        with contextlib.suppress(Exception):
            usb.util.dispose_resources(dev)
        if settle:
            time.sleep(settle)
        if detached and not held.gone:
            _wait_card(False, VANISH_S)
            # The driver claims the streaming interfaces itself when it binds
            # the control interface, so only that one is handed back.
            try:
                dev.attach_kernel_driver(CONTROL_IFACE)
            except Exception as e:
                raise UsbError(f"no se pudo devolver la EVO al driver de audio: {e}; "
                               "desconecta y conecta el USB") from e
