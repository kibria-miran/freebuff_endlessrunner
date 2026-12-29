"""ACTIVE: lunge / strike frames. Hits resolve each frame until one lands or is defended."""
from __future__ import annotations


def update(enemy, game, dt: float) -> None:
    atk = enemy.attack
    if atk is None:
        enemy.state = "recovery"
        enemy.timer = 0
        return
    if not enemy.attack_fired:
        enemy.attack_fired = True
        enemy.on_active_start(game)
        if enemy.state != "active":
            return
    lunge = float(atk.get("lunge", 0.0))
    enemy.vx = enemy.facing * lunge if lunge else 0.0
    has_hitbox = atk.get("range", 0) > 0 or atk.get("aoe_radius", 0) > 0
    if has_hitbox and not enemy.attack_hit_done:
        result = game.combat.enemy_strike(enemy, atk)
        if result in ("hit", "perfect", "standard", "block", "guard_break"):
            enemy.attack_hit_done = True
            if enemy.state != "active":
                return
    if enemy.timer >= int(atk.get("active", 6)):
        if enemy.combo_index + 1 < len(enemy.combo_segs):
            enemy.combo_index += 1
            enemy.attack = enemy.combo_segs[enemy.combo_index]
            enemy.state = "windup"
            enemy.timer = 0
            enemy.attack_fired = False
            enemy.attack_hit_done = False
            enemy.vx = 0.0
            enemy.facing = 1 if game.player.x >= enemy.x else -1
        else:
            enemy.state = "recovery"
            enemy.timer = 0
            enemy.vx = 0.0
