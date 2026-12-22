"""Stage 3 mini-boss: The Iron Warden (HP 14)."""
from __future__ import annotations

from .enemy import Enemy


class IronWarden(Enemy):
    type_id = "iron_warden"
    default_facing = -1
    sprite_scale = 1.28

    def __init__(self, game, cfg, x, y, facing=None, opts=None):
        super().__init__(game, "iron_warden", cfg, x, y, facing, opts)
        self.w = 40.0
        self.h = 56.0
        self.preferred_stop = 74.0
        self.is_boss = True
        self.blocks_frontal = bool(cfg.get("shield", True))

    def choose_attack(self, game):
        p = game.player
        dist = abs(p.x - self.x)
        if abs(p.y - self.y) > 90:
            return None
        attacks = self.cfg["attacks"]
        if dist <= 70:
            if self.rng.random() < 0.58:
                return "ground_slam", attacks["ground_slam"]
            return "shield_sweep", attacks["shield_sweep"]
        if dist <= 250:
            return "warden_charge", attacks["warden_charge"]
        return None

    def attack_cadence(self) -> int:
        return 42
