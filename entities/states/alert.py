"""ALERT: investigate the last-known player position, then return to IDLE."""
from __future__ import annotations

from systems.ai.navigation import ground_ahead


def update(enemy, game, dt: float) -> None:
    if enemy.awareness >= 100:
        enemy.enter_attack_mode(game)
        enemy.vx = 0.0
        return
    timeout = float(game.config["stealth"]["alert_timeout"])
    if enemy.timer >= timeout:
        enemy.awareness = min(enemy.awareness, 15.0)
        enemy.memory.forget()
        enemy.state = "idle"
        enemy.timer = 0
        enemy.vx = 0.0
        return
    tx = enemy.memory.x
    dx = tx - enemy.x
    if abs(dx) > 14 and abs(game.player.y - enemy.y) < 110:
        direction = 1 if dx > 0 else -1
        enemy.facing = direction
        if ground_ahead(game.level, enemy.x, enemy.y, direction, enemy.w):
            enemy.vx = direction * enemy.speed * 0.65
        else:
            enemy.vx = 0.0
    else:
        enemy.vx = 0.0
