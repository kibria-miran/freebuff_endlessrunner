"""Fixed-timestep accumulator (strict 60 Hz logic, clamped frame time)."""
from __future__ import annotations


class FixedTimestep:
    def __init__(self, fps: int = 60, max_frame_time: float = 0.25) -> None:
        self.fps = fps
        self.step = 1.0 / fps
        self.max_frame_time = max_frame_time
        self.accumulator = 0.0

    def advance(self, frame_seconds: float) -> int:
        """Add one frame of real time. Return how many logic steps to run."""
        self.accumulator += min(max(frame_seconds, 0.0), self.max_frame_time)
        steps = 0
        while self.accumulator + 1e-12 >= self.step and steps < 32:
            self.accumulator -= self.step
            steps += 1
        return steps

    def reset(self) -> None:
        self.accumulator = 0.0
