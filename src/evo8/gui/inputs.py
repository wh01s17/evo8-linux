"""Mute (M) and solo (S) for each interface input.

The system has a single mute for the whole capture source, so a silent input
is one whose channel volume is 0. This keeps what the volumes alone cannot
tell: the level each silent input goes back to, which inputs are soloed, and
which ones are silent only because of the solo (`cut`), so that ending it
brings back those and not the ones muted by hand.

While there is a solo, only soloed inputs sound. Pure logic (no Qt, no
PipeWire); capture channels past the inputs (the loop-back) are never touched.
"""

from __future__ import annotations

from .. import mix

STANDARD = 1.0


class InputMutes:
    def __init__(self, saved: dict | None = None):
        saved = saved if isinstance(saved, dict) else {}
        self.before: dict[int, float] = {int(c): float(v) for c, v in (saved.get("before") or {}).items()}
        self.solo: set[int] = set(saved.get("solo") or [])
        self.cut: set[int] = set(saved.get("cut") or [])

    def saved_form(self) -> dict:
        return {"before": {str(c): v for c, v in sorted(self.before.items())},
                "solo": sorted(self.solo), "cut": sorted(self.cut)}

    def settle(self, volumes: list[float]) -> None:
        """Take in volumes set elsewhere (a fader, pavucontrol): an input that
        sounds is not muted, and joins the solo if there is one."""
        for c, v in enumerate(volumes[:mix.INPUTS]):
            if v > 0:
                self.before.pop(c, None)
                self.cut.discard(c)
                if self.solo:
                    self.solo.add(c)

    def toggle_mute(self, volumes: list[float], source_muted: bool, channel: int) -> list[float]:
        """New volumes after M. With the whole source muted, only this input
        comes back; the caller lifts the source's mute."""
        vols = list(volumes)
        if source_muted:
            self._only(vols, channel)
        elif vols[channel] > 0:
            self._silence(vols, channel)
        elif self.solo and channel not in self.solo:    # silent either way: only what ending the solo does
            self.cut ^= {channel}
        else:
            self._restore(vols, channel)
        return vols

    def toggle_solo(self, volumes: list[float], source_muted: bool, channel: int) -> list[float]:
        """New volumes after S."""
        vols = list(volumes)
        if source_muted:
            self._only(vols, channel)
            self.solo = {channel}
        elif channel not in self.solo:
            self.solo.add(channel)
            self._restore(vols, channel)
            for c in range(min(mix.INPUTS, len(vols))):
                if c not in self.solo and vols[c] > 0:
                    self._silence(vols, c)
                    self.cut.add(c)
        else:
            self.solo.discard(channel)
            if not self.solo:
                for c in sorted(self.cut):
                    if c < len(vols):
                        self._restore(vols, c)
                self.cut.clear()
            elif vols[channel] > 0:
                self._silence(vols, channel)
                self.cut.add(channel)
        return vols

    def _only(self, vols: list[float], channel: int) -> None:
        self.solo.clear()
        self.cut.clear()
        for c in range(min(mix.INPUTS, len(vols))):
            if c != channel:
                self._silence(vols, c)
        self._restore(vols, channel)

    def _silence(self, vols: list[float], c: int) -> None:
        if vols[c] > 0:
            self.before[c] = vols[c]
            vols[c] = 0.0

    def _restore(self, vols: list[float], c: int) -> None:
        self.cut.discard(c)
        level = self.before.pop(c, STANDARD)
        if vols[c] <= 0:
            vols[c] = level
