"""Hitstop freeze frames, screen flash and camera trauma helpers."""
from __future__ import annotations

from . import __name__ as _pkg  # noqa: F401


class GameFeel:
    def __init__(self, cfg: dict | None = None) -> None:
        cfg = cfg or {}
        self.hitstop_frames = 0
        self.flash_color = (255, 255, 255)
        self.flash_alpha = 0.0
        self.flash_decay = float(cfg.get("flash_decay", 6.0))

    def request_hitstop(self, frames: int) -> None:
        self.hitstop_frames = max(self.hitstop_frames, int(frames))

    def flash(self, color=(255, 255, 255), alpha: float = 90.0) -> None:
        self.flash_color = color
        self.flash_alpha = max(self.flash_alpha, alpha)

    def consume_freeze(self, dt: float) -> bool:
        """Return True if this tick is a hitstop tick (entity logic must not run)."""
        frozen = self.hitstop_frames > 0
        if self.hitstop_frames > 0:
            self.hitstop_frames -= 1
        self.flash_alpha = max(0.0, self.flash_alpha - self.flash_decay * 60.0 * dt)
        return frozen
