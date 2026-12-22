"""Hybrid Parry / Block controller (perfect -> standard -> guard)."""
from __future__ import annotations


class ParryController:
    def __init__(self) -> None:
        self.frame = 0
        self.guarding = False

    @property
    def active(self) -> bool:
        return self.frame > 0

    def start(self) -> bool:
        if self.active:
            return False
        self.frame = 1
        self.guarding = False
        return True

    def stop(self) -> None:
        self.frame = 0
        self.guarding = False

    def advance(self, player, held: bool) -> None:
        """Advance one fixed tick while parry is held (not called on the press tick)."""
        if not self.active:
            return
        if not held:
            self.stop()
            return
        self.frame += 1
        total = player.parry_total
        if self.frame > total:
            self.guarding = True

    def phase(self, player):
        if not self.active:
            return None
        if self.frame <= player.perfect_frames:
            return "perfect"
        if self.frame <= player.parry_total:
            return "standard"
        if self.guarding:
            return "guard"
        return None

    def perfect(self, player) -> bool:
        return self.phase(player) == "perfect"

    def on_guard_break(self) -> None:
        self.stop()
