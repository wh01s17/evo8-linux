"""Restart the EVO 8 without touching its cable.

It is a standard USB port reset: the kernel starts the device over and gives
it back to snd-usb-audio. No class request is involved, so it cannot hit the
selectors that hang the firmware. It does not cut the power either, so an EVO
that is really hung may still need to be unplugged.

What the EVO held is read first and put back afterwards, live levels rather
than the saved ones (its knob changes them without telling us). Phantom power
is the exception, as in hw.restore: it is never turned on by itself, only
reported when it was lost.
"""

from __future__ import annotations

import contextlib
import time

from . import alsa, hw, monitor, pw, state, usb

RETURN_S = 12.0             # how long the card may take to come back
SINK_S = 6.0                # and PipeWire to select it again
REPLUG = "desconecta y vuelve a conectar su cable USB"


def _wait(ready, timeout: float) -> bool:
    end = time.monotonic() + timeout
    while not ready():
        if time.monotonic() >= end:
            return False
        time.sleep(0.1)
    return True


def _card_ready() -> bool:
    try:
        alsa.preamp()
        alsa.outputs()
        return True
    except alsa.AlsaError:
        return False


def _levels() -> tuple[dict | None, dict[str, float] | None]:
    """Output volumes and preamps right now; None when the card is not there."""
    try:
        return alsa.outputs(), {str(n): db for n, db in enumerate(alsa.preamp()["gains"], start=1)}
    except alsa.AlsaError:
        return None, None


def restart() -> dict:
    """Restart it and put its settings back. Returns {"hw": what it holds, as
    hw.read_all() gives it, "phantomOff": inputs (1-4) that lost their 48 V}."""
    usb.find_device()           # nothing to do without it
    sink, listening = pw.default_sink(), monitor.is_on()
    outputs, preamps = _levels()
    try:
        before = hw.read_all()
    except Exception:           # it does not answer: that is what this is for
        before = state.load().get("hw") or {}
    usb.reset()
    if not _wait(_card_ready, RETURN_S):
        raise usb.UsbError(f"la EVO 8 no volvió: {REPLUG}")
    if outputs:                 # first of all: music may already be back
        for n, db in enumerate(outputs["levels"], start=1):
            alsa.set_output(n, db)
    alsa.restore_preamp(preamps)
    mute = before.get("mute")
    try:
        after = hw.restore(before, dict(enumerate(map(bool, mute))) if mute else None)
    except Exception as e:
        raise usb.UsbError(f"la EVO 8 volvió, pero no responde: {REPLUG}") from e
    if listening:
        _wait(lambda: pw.default_sink() == sink and pw.sink_ports(), SINK_S)
        with contextlib.suppress(Exception):    # the monitor can be turned on by hand
            monitor.turn_on()
    lost = [n for n, (was, now) in enumerate(zip(before.get("phantom") or [], after["phantom"]), start=1)
            if was and not now]
    return {"hw": after, "phantomOff": lost}


def summary(result: dict) -> str:
    """What to tell the user."""
    lost = result["phantomOff"]
    if not lost:
        return "EVO 8 reiniciada."
    return "EVO 8 reiniciada. Los 48 V quedaron apagados en " + ", ".join(f"IN {n}" for n in lost) + "."
