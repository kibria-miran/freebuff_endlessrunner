"""Backstab triggers, shadow checks and stealth multipliers."""
from __future__ import annotations

from .detection import in_shadow

BACKSTAB_KILL_TYPES = {"swordsman", "archer", "sand_wraith"}


def is_behind(enemy, attacker_x: float) -> bool:
    facing = enemy.facing if enemy.facing else 1
    return (attacker_x < enemy.x) if facing > 0 else (attacker_x > enemy.x)


def can_backstab(enemy, player, game) -> bool:
    if enemy.is_boss or not enemy.alive:
        return False
    if enemy.state not in ("idle", "patrol"):
        return False
    if not is_behind(enemy, player.x):
        return False
    quiet = player.crouching or in_shadow(game.level, player.center_x, player.center_y)
    return quiet


def backstab_damage(game, base: int = 6) -> int:
    return base + (1 if "bloodstone" in game.charms else 0)


def backstab_kills(enemy) -> bool:
    return enemy.type_id in BACKSTAB_KILL_TYPES


def roll_cost(game, base: int = 25) -> int:
    return int(round(base * (0.8 if "sandsteppers" in game.charms else 1.0)))
