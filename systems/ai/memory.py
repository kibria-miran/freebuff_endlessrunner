"""Last-known player position and search timers for enemies."""
from __future__ import annotations


class Memory:
    def __init__(self) -> None:
        self.x = 0.0
        self.y = 0.0
        self.timer = 0.0
        self.visible = False

    def remember(self, x: float, y: float) -> None:
        self.x = float(x)
        self.y = float(y)
        self.timer = 0.0
        self.visible = True

    def tick(self, dt: float) -> None:
        if not self.visible:
            self.timer += dt

    def forget(self) -> None:
        self.visible = False
        self.timer = 0.0
