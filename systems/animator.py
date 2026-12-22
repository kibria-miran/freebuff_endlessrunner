"""Frame-driven sprite animation helpers."""
from __future__ import annotations


class Animator:
    """Maps an animation name and elapsed time to an integer frame."""

    def __init__(self, frame_counts: dict[str, int], fps: float = 10.0) -> None:
        self.frame_counts = dict(frame_counts)
        self.fps = float(fps)
        self.name = ""
        self.time = 0.0

    def play(self, name: str, reset: bool = False) -> None:
        if name not in self.frame_counts:
            name = next(iter(self.frame_counts))
        if name != self.name or reset:
            self.name = name
            self.time = 0.0

    def update(self, dt: float) -> int:
        self.time += dt
        return self.frame_index()

    def frame_index(self) -> int:
        count = max(1, self.frame_counts.get(self.name, 1))
        return int(self.time * self.fps) % count

    def progress(self) -> float:
        """0..1 progress through one loop (useful for non-looping attack poses)."""
        count = max(1, self.frame_counts.get(self.name, 1))
        return min(0.999, (self.time * self.fps) / count)

    @staticmethod
    def index_from_progress(progress: float, count: int) -> int:
        return min(count - 1, max(0, int(progress * count)))
