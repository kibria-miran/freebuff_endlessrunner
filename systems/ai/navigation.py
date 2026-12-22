"""Platform edge checks and safe ground navigation for enemies."""
from __future__ import annotations

from . import __name__ as _pkg  # noqa: F401


def ground_ahead(level, x: float, y: float, direction: int, w: float = 24.0) -> bool:
    """True when a body standing at feet (x, y) can step one probe ahead."""
    probe_x = x + direction * (w / 2 + 6)
    # A wall directly ahead is also blocked.
    if level.rect_hits_solid(probe_x - 4, y - 20, 8, 18):
        return False
    col = int(probe_x // level.tile)
    row = int((y + 4) // level.tile)
    for r in range(row, min(level.height, row + 2)):
        if level.support_at(col, r):
            return True
    return False


def move_enemy(level, x: float, y: float, w: float, h: float, vx: float, vy: float,
               dt: float, bounds: tuple[float, float] | None = None):
    nx, ny, on_ground, hit_wall, hit_ceiling = level.move_body(x, y, w, h, vx * dt, vy * dt)
    if bounds is not None:
        lo, hi = bounds
        nx = max(lo + w / 2, min(hi - w / 2, nx))
    return nx, ny, on_ground, hit_wall, hit_ceiling
