"""Palace Swordsman: standard melee guard (HP 4, speed 95, vision 180 / 60 deg)."""
from __future__ import annotations

from .enemy import Enemy


class Swordsman(Enemy):
    type_id = "swordsman"
    default_facing = 1

    def __init__(self, game, cfg, x, y, facing=None, opts=None):
        super().__init__(game, "swordsman", cfg, x, y, facing, opts)
        self.preferred_stop = 44.0

    def choose_attack(self, game):
        dist = abs(game.player.x - self.x)
        if abs(game.player.y - self.y) > 74:
            return None
        if dist <= 56:
            return "quick_slash", self.cfg["attacks"]["quick_slash"]
        if dist <= 94 and self.rng.random() < 0.75:
            return "lunge_thrust", self.cfg["attacks"]["lunge_thrust"]
        return None

    def attack_cadence(self) -> int:
        return 32
