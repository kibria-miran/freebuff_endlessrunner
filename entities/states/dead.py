"""DEAD: collapse animation; the scene removes regular enemies after the fade."""
from __future__ import annotations


def update(enemy, game, dt: float) -> None:
    enemy.vx = 0.0
    if not enemy.is_boss and not enemy.vanish_on_death and enemy.timer > 70:
        enemy.remove = True
