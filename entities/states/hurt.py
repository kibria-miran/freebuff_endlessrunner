"""HURT: short stagger after taking a hit."""
from __future__ import annotations


def update(enemy, game, dt: float) -> None:
    enemy.vx = 0.0
    if enemy.timer >= enemy.hurt_time:
        enemy.state = "approach"
        enemy.timer = 0
        enemy.awareness = 100.0
