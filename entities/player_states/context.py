"""Shared player context helpers (frame data, charms, derived hurtbox)."""
from __future__ import annotations


def perfect_frames(player) -> int:
    base = int(player.game.difficulty["perfect_frames"])
    if "glass" in player.charms:
        base += 2
    return min(base, parry_total(player))


def parry_total(player) -> int:
    return int(player.game.difficulty["parry_frames"])


def current_height(player) -> float:
    if player.state == "roll":
        return float(player.game.config["player"].get("crouch_h", 28))
    if player.crouching:
        return float(player.game.config["player"].get("crouch_h", 28))
    return float(player.body_h)
