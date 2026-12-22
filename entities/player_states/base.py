"""Base helpers for player states."""
from __future__ import annotations


class StateMachine:
    """Minimal named state holder with elapsed time."""

    def __init__(self, initial: str = "move") -> None:
        self.name = initial
        self.time = 0.0

    def set(self, name: str) -> None:
        self.name = name
        self.time = 0.0

    def tick(self, dt: float) -> None:
        self.time += dt
