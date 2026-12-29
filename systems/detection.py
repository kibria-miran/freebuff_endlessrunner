"""Vision cones, line-of-sight raycasts, hearing and shadow-zone awareness."""
from __future__ import annotations

import math

TILE_BLOCK = {"#", "L", "X"}  # solid and full walls block sight


def in_shadow(level, x: float, y: float) -> bool:
    for rect in level.shadows:
        if rect[0] <= x <= rect[0] + rect[2] and rect[1] <= y <= rect[1] + rect[3]:
            return True
    return False


def has_los(level, x1: float, y1: float, x2: float, y2: float) -> bool:
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy)
    steps = max(1, int(dist / (level.tile * 0.45)))
    for i in range(1, steps):
        t = i / steps
        px, py = x1 + dx * t, y1 + dy * t
        if level.solid_tile_at(px, py):
            return False
    return True


def effective_vision_range(enemy, game) -> float:
    rng = float(enemy.cfg.get("vision", 180))
    if "shadow_cloak" in game.charms:
        rng *= 0.70
    return rng


def can_see(enemy, player, game) -> bool:
    if not player.alive:
        return False
    dx = player.x - enemy.x
    dy = player.center_y - (enemy.y - enemy.h / 2 + 6)
    dist = math.hypot(dx, dy)
    if dist > effective_vision_range(enemy, game):
        return False
    facing = enemy.facing if enemy.facing else 1
    vx, vy = dx, dy
    if dist > 1e-6:
        dot = (vx / dist) * facing
        half_angle = math.radians(float(enemy.cfg.get("angle", 60)) / 2.0)
        if dot < math.cos(half_angle) - 1e-9:
            return False
    return has_los(game.level, enemy.x, enemy.y - enemy.h * 0.7, player.x, player.center_y)


def update_enemy_awareness(enemy, game) -> None:
    cfg = game.config["stealth"]
    player = game.player
    dt = game.dt
    if not player.alive:
        enemy.awareness = max(0.0, enemy.awareness - cfg["decay_rate"] * dt)
        return
    seen = can_see(enemy, player, game)
    heard = False
    dist = math.hypot(player.x - enemy.x, player.y - enemy.y)
    if player.noise_radius > 0 and dist <= player.noise_radius + 8:
        heard = True
    old = enemy.awareness
    if seen:
        enemy.memory.remember(player.x, player.y)
        rate = float(cfg["detect_rate"])
        if in_shadow(game.level, player.x, player.center_y):
            rate *= float(cfg["shadow_mult"])
        enemy.awareness = min(100.0, enemy.awareness + rate * dt)
    elif heard:
        enemy.memory.remember(player.x, player.y)
        enemy.awareness = min(100.0, enemy.awareness + float(cfg["hearing_rate"]) * dt)
    else:
        if enemy.state not in ("approach", "windup", "active", "recovery"):
            enemy.awareness = max(0.0, enemy.awareness - float(cfg["decay_rate"]) * dt)
    enemy.was_seen = seen
    if enemy.state in ("idle", "patrol", "alert"):
        if enemy.awareness >= cfg["detect_threshold"]:
            enemy.enter_attack_mode(game)
        elif enemy.awareness >= cfg["alert_threshold"] and old < cfg["alert_threshold"]:
            enemy.enter_alert(enemy.memory.x, enemy.memory.y, game)
