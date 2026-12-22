"""Citadel Archer and the parry-reflectable arrow projectile."""
from __future__ import annotations

import math
from dataclasses import dataclass

import pygame

from systems.detection import has_los

from .enemy import Enemy


@dataclass
class Arrow:
    x: float
    y: float
    vx: float
    vy: float
    damage: int = 2
    life: float = 1.8
    friendly: bool = False
    alive: bool = True
    stuck: bool = False

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x - 7), int(self.y - 3), 14, 6)

    @property
    def facing(self) -> int:
        return 1 if self.vx >= 0 else -1


class Archer(Enemy):
    type_id = "archer"
    default_facing = -1

    def __init__(self, game, cfg, x, y, facing=None, opts=None):
        super().__init__(game, "archer", cfg, x, y, facing, opts)
        self.preferred_stop = 200.0

    def choose_attack(self, game):
        if self.cooldown > 0:
            return None
        p = game.player
        dist = math.hypot(p.x - self.x, p.center_y - (self.y - 30))
        if dist > 380 or abs(p.y - self.y) > 160:
            return None
        if not has_los(game.level, self.x + self.facing * 14, self.y - 34, p.x, p.center_y):
            return None
        return "aimed_arrow", self.cfg["attacks"]["aimed_arrow"]

    def on_active_start(self, game) -> None:
        """Fire an arrow toward the player's current position."""
        p = game.player
        sx, sy = self.x + self.facing * 22, self.y - 34
        dx, dy = p.x - sx, p.center_y - sy
        dist = math.hypot(dx, dy) or 1.0
        speed = 340.0
        arrow = Arrow(sx, sy, dx / dist * speed, dy / dist * speed, damage=2, life=1.8, friendly=False)
        game.arrows.append(arrow)
        game.audio.play("arrow")
        game.effects.sparks(sx, sy, gold=False, count=4)

    def attack_cadence(self) -> int:
        return 55
