"""The other sound devices: microphones that are not the EVO's inputs, and
where the apps are heard.

REAPER (on JACK, which PipeWire provides) sees every device at once, but on
start it takes the capture ports in the order PipeWire lists them: the EVO's
six channels and then whichever microphone comes first, a webcam included. So
each microphone wanted there is put on an input of its own after the EVO's,
taking the place of any that REAPER grabbed by itself. The links live in
PipeWire: they last while REAPER and the device do, and `sync_reaper` puts back
the missing ones (the window calls it while it is open).
"""

from __future__ import annotations

import re

from . import monitor, pw, state

EVO_CHANNELS = 6                    # REAPER's first inputs, left to the EVO
EVO_INPUTS = 4
REAPER_INPUT = re.compile(r"^reaper[^:]*:in(\d+)$", re.IGNORECASE)
STATE_KEY = "reaperMics"


class DevicesError(RuntimeError):
    pass


# ---- the devices, from pactl's JSON ----

def _is_device(entry: dict) -> bool:
    props = entry.get("properties") or {}
    return props.get("device.api") in ("alsa", "bluez5") and props.get("device.class") != "monitor"


def is_evo(name: str) -> bool:
    return "Audient_EVO8" in name


def label(entry: dict) -> str:
    props = entry.get("properties") or {}
    if "hdmi" in entry["name"]:
        return f"{props.get('node.nick') or 'Pantalla'} (HDMI)"
    if props.get("device.form_factor") == "internal":
        return "Integrado del computador"
    if is_evo(entry["name"]):
        return "EVO 8"
    return str(props.get("device.description") or entry.get("description") or entry["name"])


def _entry(entry: dict) -> dict:
    vols = [ch.get("value", 0) / 65536 for ch in (entry.get("volume") or {}).values() if isinstance(ch, dict)]
    return {"name": entry["name"], "label": label(entry), "volume": round(max(vols, default=0.0), 4),
            "mute": bool(entry.get("mute")),
            "bluetooth": (entry.get("properties") or {}).get("device.api") == "bluez5"}


def mics(sources: list[dict]) -> list[dict]:
    """Every microphone but the EVO's inputs."""
    return sorted((_entry(s) for s in sources if _is_device(s) and not is_evo(s["name"])),
                  key=lambda d: (d["bluetooth"], d["label"]))


def speakers(sinks: list[dict], default: str) -> list[dict]:
    """Every output, the EVO first; `current` is where the apps are heard."""
    def named(s: dict) -> dict:
        d = _entry(s)
        # A microphone's own output is its headphone jack.
        if (s.get("properties") or {}).get("device.form_factor") == "microphone":
            d["label"] = f"Audífonos del {d['label'].removesuffix(' Microphone')}"
        return d

    return sorted((dict(named(s), evo=is_evo(s["name"]), current=s["name"] == default)
                   for s in sinks if _is_device(s)),
                  key=lambda d: (not d["evo"], d["bluetooth"], d["label"]))


def use_speaker(name: str) -> None:
    """Hear the apps, and whatever is monitored, on this output."""
    pw.run("pactl", "set-default-sink", name, check=True)
    monitor.follow()


# ---- REAPER ----

def wanted() -> list[str]:
    saved = state.load().get(STATE_KEY)
    return [n for n in saved if isinstance(n, str)] if isinstance(saved, list) else []


def _capture_port(name: str, ports: list[str]) -> str | None:
    """A microphone's first channel: a stereo one carries the same voice twice."""
    return next((p for p in ports if p.startswith(f"{name}:capture_")), None)


def plan_reaper(ports_out: list[str], ports_in: list[str], links: dict[str, list[str]],
                want: list[str], evo: str) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """(links to remove, links to make) so that each wanted microphone has a
    REAPER input to itself. Pure. The EVO's inputs 1-4 also go to REAPER's 1-4
    when neither end is taken. What does not fit is left out."""
    inputs = {int(m[1]): p for p in ports_in if (m := REAPER_INPUT.match(p))}
    fed: dict[int, list[str]] = {n: [] for n in inputs}
    for src, targets in links.items():
        for t in targets:
            if (m := REAPER_INPUT.match(t)) and int(m[1]) in fed:
                fed[int(m[1])].append(src)
    ours = {name: port for name in want if (port := _capture_port(name, ports_out))}
    cut, make = [], []
    if not inputs or not ours:
        return cut, make
    kept: set[int] = set()
    homeless = []
    for name, port in ours.items():
        n = next((n for n in sorted(fed) if fed[n] == [port]), None)
        if n is None:
            homeless.append(port)
        else:
            kept.add(n)
    for port in homeless:
        # An input REAPER gave to a microphone nobody asked for can be taken.
        def available(n: int) -> bool:
            return n not in kept and all(s.startswith(("alsa_input.", "bluez_input."))
                                         and not s.startswith(evo + ":") and s not in ours.values() or s == port
                                         for s in fed[n])
        n = next((n for n in sorted(inputs) if n > EVO_CHANNELS and available(n)), None)
        if n is None:
            continue
        cut += [(s, inputs[n]) for s in fed[n] if s != port]
        if port not in fed[n]:
            make.append((port, inputs[n]))
        kept.add(n)
    for k in range(1, EVO_INPUTS + 1):
        port = f"{evo}:capture_AUX{k - 1}"
        if port in ports_out and k in inputs and not fed[k] and not any(port in s for s in fed.values()):
            make.append((port, inputs[k]))
    return cut, make


def reaper() -> dict:
    """{"open", "count", "mics": {source: input}, "evo": [input per EVO input]}
    with 0 for what is not connected."""
    links = pw.links()
    count = sum(1 for p in pw.input_ports() if REAPER_INPUT.match(p))

    def where(prefix: str) -> int:
        return next((int(m[1]) for src, targets in links.items() if src.startswith(prefix)
                     for t in targets if (m := REAPER_INPUT.match(t))), 0)

    names = {src.rsplit(":", 1)[0] for src in links}
    return {
        "open": count > 0, "count": count,
        "mics": {n: where(f"{n}:capture_") for n in sorted(names)
                 if not is_evo(n) and where(f"{n}:capture_")},
        "evo": [where(f"{monitor.INPUT_SOURCE}:capture_AUX{k}") for k in range(EVO_INPUTS)],
    }


def sync_reaper() -> dict:
    """Connect to REAPER what is wanted there and missing; the state after it."""
    want = wanted()
    if want:
        pw.steady_usb_mics(want)
        cut, make = plan_reaper(pw.output_ports(), pw.input_ports(), pw.links(), want, monitor.INPUT_SOURCE)
        for src, dst in cut:
            pw.unlink(src, dst)
        for src, dst in make:
            pw.link(src, dst)
    return reaper()


def set_reaper(name: str, on: bool) -> dict:
    want = [n for n in wanted() if n != name] + ([name] if on else [])
    state.save(STATE_KEY, want)
    if not on:
        for src, targets in pw.links().items():
            for t in targets:
                if src.startswith(f"{name}:capture_") and REAPER_INPUT.match(t):
                    pw.unlink(src, t)
    return sync_reaper()


def find(entries: list[dict], text: str) -> dict:
    """The device whose label or name contains `text`."""
    found = [d for d in entries if text.lower() in d["label"].lower() or text.lower() in d["name"].lower()]
    if len(found) != 1:
        options = ", ".join(d["label"] for d in found or entries)
        raise DevicesError(f"{'varios dispositivos' if found else 'ningún dispositivo'} con «{text}»: {options}")
    return found[0]
