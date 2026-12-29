"""APPROACH: combat spacing, attack selection and windup entry."""
from __future__ import annotations

from systems.ai.pursuit_controller import pursuit_direction


def update(enemy, game, dt: float) -> None:
    player = game.player
    if not player.alive:
        enemy.awareness = 0.0
        enemy.state = "idle"
        enemy.timer = 0
        enemy.vx = 0.0
        return
    enemy.awareness = 100.0
    enemy.facing = 1 if player.x >= enemy.x else -1
    if enemy.pre_approach(game):
        enemy.vx = 0.0
        return
    if enemy.state != "approach":
        return
    if enemy.cooldown <= 0:
        choice = enemy.choose_attack(game)
        if choice is not None:
            key, defn = choice
            enemy.begin_attack(key, defn, game)
            enemy.vx = 0.0
            return
    direction = pursuit_direction(enemy, game)
    enemy.vx = direction * enemy.speed
