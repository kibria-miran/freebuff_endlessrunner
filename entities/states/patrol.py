"""PATROL: walk a short route at 45% speed, turning at edges, walls and bounds."""
from __future__ import annotations

from systems.ai.navigation import ground_ahead


def update(enemy, game, dt: float) -> None:
    stealth = game.config["stealth"]
    if enemy.awareness >= 100:
        enemy.enter_attack_mode(game)
        enemy.vx = 0.0
        return
    if enemy.awareness >= stealth["alert_threshold"]:
        enemy.enter_alert(enemy.memory.x, enemy.memory.y, game)
        enemy.vx = 0.0
        return
    if enemy.timer >= 260:
        enemy.state = "idle"
        enemy.timer = 0
        enemy.vx = 0.0
        return
    if enemy.patrol_radius <= 0:
        enemy.state = "idle"
        enemy.timer = 0
        return
    if enemy.facing > 0 and enemy.x >= enemy.patrol_right:
        enemy.facing = -1
    elif enemy.facing < 0 and enemy.x <= enemy.patrol_left:
        enemy.facing = 1
    if not ground_ahead(game.level, enemy.x, enemy.y, enemy.facing, enemy.w):
        enemy.facing = -enemy.facing
        enemy.vx = 0.0
        return
    enemy.vx = enemy.facing * enemy.speed * 0.45
