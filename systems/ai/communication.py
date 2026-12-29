"""Squad alert ripples and callouts."""
from __future__ import annotations

import math

from . import __name__ as _pkg  # noqa: F401


def emit_alert_ripple(source, game) -> int:
    """Raise nearby allies' awareness when an enemy enters ALERT. Returns count reached."""
    cfg = game.config["stealth"]
    radius = float(cfg.get("ripple_radius", 220))
    alert_level = float(cfg.get("alert_threshold", 40))
    reached = 0
    for other in game.enemies:
        if other is source or not other.alive:
            continue
        if math.hypot(other.x - source.x, other.y - source.y) > radius:
            continue
        if other.state in ("idle", "patrol", "alert"):
            other.awareness = max(other.awareness, alert_level + 5)
            if other.state != "alert":
                other.enter_alert(source.memory.x, source.memory.y, game, from_ripple=True)
            reached += 1
    game.effects.ring(source.x, source.y - 30, radius, (255, 205, 120))
    game.add_float(source.x, source.y - 62, "ALERT!", (255, 190, 100))
    game.audio.play("alert")
    return reached
