"""RECOVERY: vulnerable cooldown after an attack, then back to APPROACH."""
from __future__ import annotations


def update(enemy, game, dt: float) -> None:
    enemy.vx = 0.0
    atk = enemy.attack
    recovery = int(atk.get("recovery", 20)) if atk else 20
    if enemy.timer >= recovery:
        enemy.cooldown = enemy.attack_cadence()
        enemy.attack = None
        enemy.attack_key = ""
        enemy.state = "approach"
        enemy.timer = 0
        enemy.on_recovery_end(game)
