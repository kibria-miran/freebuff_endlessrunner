"""Pendulums (120f period, 3 flat damage), falling chandeliers and Sand Hand traps."""
from __future__ import annotations

import math

import pygame


class Pendulum:
    def __init__(self, x: float, bob_y: float, phase_offset: int = 0) -> None:
        self.x = float(x)
        self.bob_y = float(bob_y)
        self.length = 96.0
        self.pivot_y = self.bob_y - self.length
        self.amplitude = 0.62
        self.period = 120
        self.phase_offset = int(phase_offset)
        self.last_hit_cycle = -1

    def angle(self, tick: int) -> float:
        phase = ((tick + self.phase_offset) % self.period) / self.period * math.tau
        return self.amplitude * math.sin(phase)

    def bob_pos(self, tick: int) -> tuple[float, float]:
        a = self.angle(tick)
        return self.x + math.sin(a) * self.length, self.pivot_y + math.cos(a) * self.length

    def is_active(self, tick: int) -> bool:
        threshold = self.amplitude * math.sin(math.pi * 4.0 / self.period)
        return abs(self.angle(tick)) <= threshold + 1e-9

    def update(self, game) -> None:
        p = game.player
        if not p.alive or not p.can_be_hit():
            return
        cycle = game.tick // self.period
        if cycle == self.last_hit_cycle or not self.is_active(game.tick):
            return
        bx, by = self.bob_pos(game.tick)
        if abs(p.x - bx) <= 22.0 and abs(p.center_y - by) <= 36.0:
            self.last_hit_cycle = cycle
            p.take_damage(float(game.config["hazards"]["pendulum_damage"]), source_x=bx, flat=True, knockback=True)
            game.camera.add_trauma(0.25)


class Chandelier:
    def __init__(self, x: float, floor_y: float) -> None:
        self.x = float(x)
        self.floor_y = float(floor_y)
        self.center_y = self.floor_y - 48.0
        self.start_y = self.center_y
        self.vy = 0.0
        self.state = "hanging"
        self.landed_timer = 0

    def rope_rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x - 9), int(self.center_y - 64 - 12), 18, 24)

    def cut(self, game) -> None:
        if self.state != "hanging":
            return
        self.state = "falling"
        self.vy = 0.0
        game.audio.play("cut")
        game.add_float(self.x, self.center_y - 78, "CUT!", (255, 215, 130))
        game.camera.add_trauma(0.12)

    def update(self, game, dt: float) -> None:
        if self.state == "falling":
            self.vy += float(game.config["hazards"]["chandelier_gravity"]) * dt
            self.center_y += self.vy * dt
            if self.center_y >= self.floor_y - 14.0:
                self.center_y = self.floor_y - 14.0
                self.state = "landed"
                self.landed_timer = 0
                self._impact(game)
        elif self.state == "landed":
            self.landed_timer += 1

    def _impact(self, game) -> None:
        cfg = game.config["hazards"]
        half = float(cfg["chandelier_aoe"]) / 2.0
        damage = int(cfg["chandelier_damage"])
        game.camera.add_trauma(0.65)
        game.feel.flash((255, 220, 160), 85)
        game.feel.request_hitstop(4)
        game.effects.burst(self.x, self.floor_y - 10, [(255, 210, 120), (255, 170, 70), (220, 220, 235), (140, 130, 120)],
                           34, speed=300, life=0.65, size=4.0, gravity=700)
        game.effects.ring(self.x, self.floor_y - 20, half + 24, (255, 215, 140))
        game.audio.play("slam")
        p = game.player
        if p.alive and abs(p.x - self.x) <= half and p.y > self.floor_y - 110:
            p.take_damage(float(damage), source_x=self.x, flat=True, knockback=True)
        game.combat.hazard_aoe(self.x, half, damage)


class SandHand:
    """WARNING (24f) -> ERUPT (6f, 2 dmg) -> HOLD (30f) -> COLLAPSE (12f)."""

    def __init__(self, x: float, foot_y: float, summoned: bool = False) -> None:
        self.x = float(x)
        self.foot_y = float(foot_y)
        self.summoned = summoned
        self.state = "idle"
        self.timer = 0
        self.cooldown = 0
        self.hit_player = False
        self.alive = True
        self.remove = False

    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x - 22), int(self.foot_y - 54), 44, 54)

    def update(self, game) -> None:
        if not self.alive:
            return
        hz = game.config["hazards"]
        p = game.player
        if self.state == "idle":
            if self.cooldown > 0:
                self.cooldown -= 1
                if self.cooldown <= 0:
                    self.remove = True
                return
            if p.alive and abs(p.x - self.x) <= 56 and abs(p.y - self.foot_y) <= 84:
                self.state = "warning"
                self.timer = 0
                game.audio.play("sand_hand")
            return
        self.timer += 1
        if self.state == "warning":
            if self.timer % 4 == 0:
                game.effects.dust(self.x + game.rng.uniform(-12, 12), self.foot_y - 2, 2, color=(196, 164, 110))
                game.camera.add_trauma(0.025)
            if self.timer >= int(hz["sand_hand_warning"]):
                self.state = "erupt"
                self.timer = 0
                self.hit_player = False
                game.effects.sand(self.x, self.foot_y - 16, 16, (222, 190, 125))
                game.audio.play("erupt")
                game.camera.add_trauma(0.14)
        elif self.state in ("erupt", "hold"):
            if not self.hit_player and p.alive and p.can_be_hit() and self.rect().colliderect(p.rect()):
                if p.take_damage(float(hz["sand_hand_damage"]), source_x=self.x, flat=True, knockback=False):
                    self.hit_player = True
            limit = int(hz["sand_hand_erupt"]) if self.state == "erupt" else int(hz["sand_hand_hold"])
            if self.timer >= limit:
                self.state = "collapse" if self.state == "hold" else "hold"
                self.timer = 0
        elif self.state == "collapse":
            if self.timer >= int(hz["sand_hand_collapse"]):
                self.state = "idle"
                self.timer = 0
                self.cooldown = 1 if self.summoned else 70
                game.effects.dust(self.x, self.foot_y - 4, 5, color=(160, 130, 95))
