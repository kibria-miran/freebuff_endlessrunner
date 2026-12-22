"""WINDUP: telegraph frames before an attack becomes ACTIVE."""
from __future__ import annotations


def update(enemy, game, dt: float) -> None:
    enemy.vx = 0.0
    if enemy.attack is None:
        enemy.state = "recovery"
        enemy.timer = 0
        enemy.vx = 0.0
        return
    if enemy.timer >= int(enemy.attack.get("windup", 16)):
        enemy.state = "active"
        enemy.timer = 0
        enemy.attack_hit_done = False
        enemy.attack_fired = False
