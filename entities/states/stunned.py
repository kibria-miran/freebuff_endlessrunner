"""STUNNED: parry stagger, riposte stun or guard break."""
from __future__ import annotations


def update(enemy, game, dt: float) -> None:
    enemy.vx = 0.0
    if enemy.timer >= enemy.stun_time:
        enemy.stunned_by_parry = False
        enemy.guard_broken = False
        enemy.state = "approach"
        enemy.timer = 0
        enemy.cooldown = min(enemy.cooldown, 18)
