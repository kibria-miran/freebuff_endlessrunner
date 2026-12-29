"""Particles, dust puffs, sword sparks, rings and floating combat text."""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

import pygame


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    max_life: float
    size: float
    color: tuple[int, int, int]
    gravity: float = 0.0
    drag: float = 0.0
    kind: str = "dot"


@dataclass
class FloatText:
    x: float
    y: float
    text: str
    color: tuple[int, int, int]
    life: float = 0.9
    max_life: float = 0.9
    vy: float = -38.0


@dataclass
class Ring:
    x: float
    y: float
    radius: float
    color: tuple[int, int, int]
    life: float = 0.45
    max_life: float = 0.45


class VFXManager:
    def __init__(self, max_particles: int = 150, seed: int = 7) -> None:
        self.max_particles = int(max_particles)
        self.particles: list[Particle] = []
        self.floats: list[FloatText] = []
        self.rings: list[Ring] = []
        self.rng = random.Random(seed)
        self.font = None
        self.small_font = None

    def _ensure_fonts(self) -> None:
        if self.font is None:
            try:
                self.font = pygame.font.SysFont("liberationsans,dejavusans,arial", 18, bold=True)
                self.small_font = pygame.font.SysFont("liberationsans,dejavusans,arial", 14, bold=True)
            except pygame.error:
                self.font = pygame.font.Font(None, 22)
                self.small_font = pygame.font.Font(None, 17)

    def clear(self) -> None:
        self.particles.clear()
        self.floats.clear()
        self.rings.clear()

    def burst(self, x: float, y: float, colors, count: int = 10, speed: float = 150.0,
              life: float = 0.5, size: float = 3.0, gravity: float = 380.0,
              kind: str = "dot", spread: float = math.tau, direction: float = 0.0,
              drag: float = 0.0) -> None:
        room = self.max_particles - len(self.particles)
        count = min(count, max(0, room))
        for _ in range(count):
            ang = direction + self.rng.uniform(-spread / 2, spread / 2)
            spd = speed * self.rng.uniform(0.35, 1.0)
            lf = life * self.rng.uniform(0.6, 1.15)
            col = colors[self.rng.randrange(len(colors))]
            self.particles.append(Particle(x, y, math.cos(ang) * spd, math.sin(ang) * spd,
                                           lf, lf, size * self.rng.uniform(0.6, 1.3), col,
                                           gravity, drag, kind))

    def dust(self, x: float, y: float, count: int = 5, color=(160, 140, 110)) -> None:
        self.burst(x, y, [color, (200, 180, 150), (120, 105, 90)], count, speed=55,
                   life=0.45, size=3.5, gravity=30, kind="dust", direction=-math.pi / 2, spread=math.pi * 1.3)

    def sparks(self, x: float, y: float, gold: bool = True, count: int = 12) -> None:
        colors = [(255, 225, 120), (255, 190, 70), (255, 250, 220)] if gold else [(255, 150, 120), (255, 90, 80), (255, 230, 200)]
        self.burst(x, y, colors, count, speed=260, life=0.35, size=2.6, gravity=220, kind="spark")

    def sand(self, x: float, y: float, count: int = 14, color=(214, 180, 112)) -> None:
        self.burst(x, y, [color, (180, 140, 85), (240, 215, 160)], count, speed=130,
                   life=0.7, size=3.0, gravity=300, kind="dust")

    def ring(self, x: float, y: float, radius: float, color) -> None:
        self.rings.append(Ring(x, y, radius, color))
        if len(self.rings) > 12:
            self.rings.pop(0)

    def add_float(self, x: float, y: float, text: str, color=(255, 235, 180), life: float = 0.9) -> None:
        self.floats.append(FloatText(x, y, text, color, life, life))
        if len(self.floats) > 24:
            self.floats.pop(0)

    def update(self, dt: float) -> None:
        alive = []
        for p in self.particles:
            p.life -= dt
            if p.life <= 0:
                continue
            p.vy += p.gravity * dt
            if p.drag:
                factor = max(0.0, 1.0 - p.drag * dt)
                p.vx *= factor
                p.vy *= factor
            p.x += p.vx * dt
            p.y += p.vy * dt
            alive.append(p)
        self.particles = alive
        for f in self.floats:
            f.life -= dt
            f.y += f.vy * dt
            f.vy *= 0.94
        self.floats = [f for f in self.floats if f.life > 0]
        for r in self.rings:
            r.life -= dt
        self.rings = [r for r in self.rings if r.life > 0]

    def draw(self, surface: pygame.Surface, cam_offset: tuple[float, float]) -> None:
        ox, oy = cam_offset
        w, h = surface.get_size()
        for r in self.rings:
            t = 1.0 - r.life / r.max_life
            rad = int(r.radius * (0.15 + 0.85 * min(1.0, t)))
            alpha = int(170 * (1.0 - t))
            if rad > 2:
                try:
                    s = pygame.Surface((rad * 2 + 4, rad * 2 + 4), pygame.SRCALPHA)
                    pygame.draw.circle(s, (*r.color, alpha), (rad + 2, rad + 2), rad, 2)
                    surface.blit(s, (r.x - rad - 2 + ox, r.y - 30 - rad - 2 + oy))
                except pygame.error:
                    pass
        for p in self.particles:
            sx, sy = p.x + ox, p.y + oy
            if sx < -8 or sx > w + 8 or sy < -8 or sy > h + 8:
                continue
            a = max(0.0, min(1.0, p.life / p.max_life))
            size = max(1, int(round(p.size * (0.45 + 0.55 * a))))
            if p.kind == "spark":
                pygame.draw.line(surface, p.color, (sx - p.vx * 0.025, sy - p.vy * 0.025), (sx, sy), max(1, size - 1))
            else:
                pygame.draw.rect(surface, p.color, (int(sx - size / 2), int(sy - size / 2), size, size))
        for f in self.floats:
            if self.font is None:
                self._ensure_fonts()
            t = f.life / f.max_life
            font = self.font if len(f.text) <= 6 else self.small_font
            img = font.render(f.text, True, f.color)
            if abs(t - 0.5) < 0.45:
                img = img.copy()
                img.set_alpha(int(255 * min(1.0, t * 2.2)))
            surface.blit(img, (int(f.x + ox - img.get_width() / 2), int(f.y + oy - img.get_height() / 2)))
