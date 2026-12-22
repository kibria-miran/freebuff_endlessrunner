"""IDLE: stand guard, then start a patrol loop if the enemy has a patrol radius."""
from __future__ import annotations


def update(enemy, game, dt: float) -> None:
    enemy.vx = 0.0
    if enemy.awareness >= 100:
        enemy.enter_attack_mode(game)
        return
    if enemy.awareness >= game.config["stealth"]["alert_threshold"]:
        enemy.enter_alert(enemy.memory.x, enemy.memory.y, game)
        return
    if enemy.patrol_radius > 0 and enemy.timer >= enemy.idle_wait:
        enemy.state = "patrol"
        enemy.timer = 0
        enemy.idle_wait = enemy.rng.randint(*game.config["stealth"]["idle_wait"])
