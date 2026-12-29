"""Smooth-follow camera with lookahead and trauma-based shake."""
from __future__ import annotations

import random


class Camera:
    def __init__(self, view_w: int = 960, view_h: int = 540, config: dict | None = None) -> None:
        cfg = config or {}
        self.view_w = view_w
        self.view_h = view_h
        self.lerp = float(cfg.get("lerp", 0.12))
        self.lookahead = float(cfg.get("lookahead", 60))
        self.trauma_decay = float(cfg.get("trauma_decay", 2.5))
        self.max_shake = float(cfg.get("max_shake", 10))
        self.x = 0.0
        self.y = 0.0
        self.trauma = 0.0
        self.shake_x = 0.0
        self.shake_y = 0.0
        self.shake_scale = 1.0
        self._rng = random.Random(11)
        self.lock_x: float | None = None

    def snap(self, target_x: float, level_w: float, level_h: int, facing: int = 1) -> None:
        self.x = self._clamp(target_x + facing * self.lookahead - self.view_w / 2, level_w)
        self.y = max(0.0, level_h - self.view_h)
        self.lock_x = None
        self.trauma = 0.0
        self.shake_x = 0.0
        self.shake_y = 0.0

    def _clamp(self, x: float, level_w: float) -> float:
        return max(0.0, min(max(0.0, level_w - self.view_w), x))

    def follow(self, target_x: float, facing: int, level_w: float) -> None:
        if self.lock_x is not None:
            desired = self.lock_x
        else:
            desired = target_x + facing * self.lookahead - self.view_w / 2
        desired = self._clamp(desired, level_w)
        self.x += (desired - self.x) * self.lerp

    def add_trauma(self, amount: float) -> None:
        self.trauma = max(0.0, min(1.0, self.trauma + amount))

    def update(self, dt: float) -> None:
        self.trauma = max(0.0, self.trauma - self.trauma_decay * dt)
        power = self.trauma * self.trauma * self.max_shake * self.shake_scale
        self.shake_x = self._rng.uniform(-1.0, 1.0) * power
        self.shake_y = self._rng.uniform(-1.0, 1.0) * power

    def screen(self, wx: float, wy: float) -> tuple[float, float]:
        return wx - self.x + self.shake_x, wy - self.y + self.shake_y

    @property
    def offset(self) -> tuple[float, float]:
        return -self.x + self.shake_x, -self.y + self.shake_y
