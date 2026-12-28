"""Controls the kernel driver (snd-usb-audio) already exposes for the EVO 8.

"Mic Playback Volume" is the analog preamp gain per input (the same one the
interface's knob turns), raw 0..116 = -8..+50 dB in 0.5 dB steps. The EVO does
not keep these across a power cycle (it comes back at -8 dB), so every change
is saved and `restore_preamp()` puts them back.

"EVO8  Playback Volume" is the volume of the two physical outputs, the one the
knob turns after pressing an output's button: channels 1-2 are output 1
(headphones 1 and line outputs 1-2), 3-4 output 2 (headphones 2 and line
outputs 3-4). Raw 0..254 = -127..0 dB. It is not saved nor restored: it has a
knob, and bringing a level back on its own could be loud.
"""

from __future__ import annotations

import os
import re

from . import pw, state

CARD = os.environ.get("EVO8_ALSA_CARD", "EVO8")
PREAMP_CONTROL = "Mic Playback Volume"
OUTPUT_CONTROL = "EVO8  Playback Volume"      # two spaces: the kernel's own name
OUTPUTS = 2                                   # stereo pairs with a volume of their own
UNMUTE_DB = -40.0                             # when the level before muting is unknown


class AlsaError(RuntimeError):
    pass


def _control(name: str) -> dict:
    info = pw.run("amixer", "-c", CARD, "cget", f"name={name}")
    if not info:
        raise AlsaError(f"control '{name}' not found on card {CARD}")
    rng = re.search(r"min=(-?\d+),max=(-?\d+)", info)
    db = re.search(r"dBminmax-min=(-?[\d.]+)dB,max=(-?[\d.]+)dB", info)
    vals = re.search(r": values=([\d,-]+)", info)
    if not (rng and db and vals):
        raise AlsaError(f"could not parse '{name}' on card {CARD}")
    return {
        "raw_min": int(rng[1]), "raw_max": int(rng[2]),
        "db_min": float(db[1]), "db_max": float(db[2]),
        "values": [int(v) for v in vals[1].split(",")],
    }


def preamp() -> dict:
    """{"min", "max", "step", "gains"} in dB."""
    c = _control(PREAMP_CONTROL)
    step = (c["db_max"] - c["db_min"]) / (c["raw_max"] - c["raw_min"])
    gains = [round(c["db_min"] + (v - c["raw_min"]) * step, 2) for v in c["values"]]
    return {"min": c["db_min"], "max": c["db_max"], "step": round(step, 4), "gains": gains}


def set_preamp(n: int, db: float) -> None:
    c = _control(PREAMP_CONTROL)
    if not 1 <= n <= len(c["values"]):
        raise AlsaError(f"input must be 1-{len(c['values'])}")
    db = min(max(db, c["db_min"]), c["db_max"])
    raw = round(c["raw_min"] + (db - c["db_min"]) / (c["db_max"] - c["db_min"]) * (c["raw_max"] - c["raw_min"]))
    values = list(c["values"])
    values[n - 1] = raw
    pw.run("amixer", "-c", CARD, "cset", f"name={PREAMP_CONTROL}", ",".join(map(str, values)), check=True)
    applied = c["db_min"] + (raw - c["raw_min"]) * (c["db_max"] - c["db_min"]) / (c["raw_max"] - c["raw_min"])
    saved = state.load().get("preamp") or {}
    saved[str(n)] = round(applied, 2)
    state.save("preamp", saved)


def restore_preamp(gains: dict[str, float] | None = None) -> None:
    """Put back the saved preamps, or `gains` ({"1": dB, ...}) instead."""
    saved = (state.load().get("preamp") or {}) if gains is None else gains
    try:
        c = _control(PREAMP_CONTROL)
    except AlsaError:
        return
    values = list(c["values"])
    for key, db in saved.items():
        n = int(key)
        if 1 <= n <= len(values) and isinstance(db, (int, float)):
            db = min(max(db, c["db_min"]), c["db_max"])
            values[n - 1] = round(c["raw_min"] + (db - c["db_min"]) / (c["db_max"] - c["db_min"])
                                  * (c["raw_max"] - c["raw_min"]))
    if values != c["values"]:
        pw.run("amixer", "-c", CARD, "cset", f"name={PREAMP_CONTROL}", ",".join(map(str, values)))


# ---- physical outputs ----

def _to_raw(c: dict, db: float) -> int:
    db = min(max(db, c["db_min"]), c["db_max"])
    return round(c["raw_min"] + (db - c["db_min"]) / (c["db_max"] - c["db_min"]) * (c["raw_max"] - c["raw_min"]))


def _pair_raw(c: dict, n: int) -> int:
    if not 1 <= n <= OUTPUTS or len(c["values"]) < 2 * n:
        raise AlsaError(f"la salida debe ser 1-{OUTPUTS}")
    return max(c["values"][2 * n - 2:2 * n])


def _write_pair(c: dict, n: int, raw: int) -> None:
    values = list(c["values"])
    values[2 * n - 2:2 * n] = [raw, raw]
    pw.run("amixer", "-c", CARD, "cset", f"name={OUTPUT_CONTROL}", ",".join(map(str, values)), check=True)


def outputs() -> dict:
    """{"min", "max", "levels", "muted", "back"} per output, in dB; `back` is
    the level unmuting returns to. Muted = at the bottom of its range (the EVO
    has no mute per output)."""
    c = _control(OUTPUT_CONTROL)
    saved = state.load().get("outputMutes") or {}
    step = (c["db_max"] - c["db_min"]) / (c["raw_max"] - c["raw_min"])
    raws = [_pair_raw(c, n) for n in range(1, OUTPUTS + 1)]
    return {
        "min": c["db_min"], "max": c["db_max"],
        "levels": [round(c["db_min"] + (r - c["raw_min"]) * step, 2) for r in raws],
        "muted": [r <= c["raw_min"] for r in raws],
        "back": [float(saved.get(str(n), UNMUTE_DB)) for n in range(1, OUTPUTS + 1)],
    }


def set_output(n: int, db: float) -> None:
    c = _control(OUTPUT_CONTROL)
    _pair_raw(c, n)
    _write_pair(c, n, _to_raw(c, db))


def set_output_mute(n: int, on: bool | None) -> None:
    """Mute an output, or bring back the level it had; None toggles."""
    now = outputs()
    c = _control(OUTPUT_CONTROL)
    _pair_raw(c, n)
    muted = now["muted"][n - 1]
    if on is None:
        on = not muted
    if on == muted:
        return
    if on:
        saved = state.load().get("outputMutes") or {}
        saved[str(n)] = now["levels"][n - 1]
        state.save("outputMutes", saved)
    _write_pair(c, n, c["raw_min"] if on else _to_raw(c, now["back"][n - 1]))
