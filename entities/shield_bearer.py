"""Heavy Shield-Bearer: blocks frontal light attacks and arrows (HP 7, speed 65)."""
from __future__ import annotations

from .enemy import Enemy


class ShieldBearer(Enemy):
    type_id = "shield_bearer"
    default_facing = -1
    sprite_scale = 1.08

    def __init__(self, game, cfg, x, y, facing=None, opts=None):
        super().__init__(game, "shield_bearer", cfg, x, y, facing, opts)
        self.w = 30.0
        self.h = 46.0
        self.preferred_stop = 42.0

    def choose_attack(self, game):
        dist = abs(game.player.x - self.x)
        if abs(game.player.y - self.y) > 74:
            return None
        if dist <= 50:
            return "shield_bash", self.cfg["attacks"]["shield_bash"]
        if dist <= 70:
            return "overhead_cleave", self.cfg["attacks"]["overhead_cleave"]
        return None

    def attack_cadence(self) -> int:
        return 38
