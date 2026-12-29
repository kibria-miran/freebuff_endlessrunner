"""Stamina drain, regeneration delay and fast-regeneration buffs."""
from __future__ import annotations


class StaminaSystem:
    def __init__(self, maximum: float = 100.0, regen_per_sec: float = 35.0,
                 regen_delay: float = 0.6) -> None:
        self.maximum = float(maximum)
        self.value = float(maximum)
        self.regen_per_sec = float(regen_per_sec)
        self.regen_delay = float(regen_delay)
        self.delay_left = 0.0
        self.fast_timer = 0.0
        self.fast_mult = 2.5

    def can_spend(self, cost: float) -> bool:
        return self.value >= cost

    def spend(self, cost: float) -> bool:
        """Spend stamina (never below zero). Returns True when enough was available."""
        cost = float(cost)
        enough = self.value + 1e-9 >= cost
        self.value = max(0.0, self.value - cost)
        self.delay_left = self.regen_delay
        return enough

    def start_fast_regen(self, seconds: float = 10.0, mult: float = 2.5) -> None:
        self.fast_timer = max(self.fast_timer, float(seconds))
        self.fast_mult = float(mult)

    def update(self, dt: float) -> None:
        if self.fast_timer > 0.0:
            self.fast_timer = max(0.0, self.fast_timer - dt)
        if self.delay_left > 0.0:
            self.delay_left = max(0.0, self.delay_left - dt)
            if self.delay_left > 0.0:
                return
        rate = self.regen_per_sec * (self.fast_mult if self.fast_timer > 0.0 else 1.0)
        self.value = min(self.maximum, self.value + rate * dt)

    def refill(self) -> None:
        self.value = self.maximum
        self.delay_left = 0.0
