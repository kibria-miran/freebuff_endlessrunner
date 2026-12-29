"""Combat movement choices: approach, retreat and archer spacing."""
from __future__ import annotations

from .navigation import ground_ahead


def pursuit_direction(enemy, game) -> int:
    """Return -1, 0 or 1 for horizontal movement during APPROACH."""
    player = game.player
    dx = player.x - enemy.x
    dist = abs(dx)
    cfg = enemy.cfg
    if enemy.type_id == "archer":
        keep_min = cfg.get("keep_min", 150)
        keep_max = cfg.get("keep_max", 240)
        retreat = cfg.get("retreat", 90)
        if dist < retreat:
            direction = -1 if dx > 0 else 1
        elif dist > keep_max:
            direction = 1 if dx > 0 else -1
        else:
            direction = 0
        if direction != 0 and not ground_ahead(game.level, enemy.x, enemy.y, direction, enemy.w):
            direction = 0
        return direction
    if dist <= enemy.attack_reach + 6:
        return 0
    direction = 1 if dx > 0 else -1
    if not ground_ahead(game.level, enemy.x, enemy.y, direction, enemy.w):
        return 0
    return direction
