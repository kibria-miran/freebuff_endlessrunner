"""HP, invulnerability frames and death checks."""
from __future__ import annotations


class HealthSystem:
    def __init__(self, base_hp: int = 10, cap: int = 14) -> None:
        self.max_hp = int(base_hp)
        self.cap = int(cap)
        self.hp = int(base_hp)
        self.iframes = 0

    @property
    def alive(self) -> bool:
        return self.hp > 0

    def tick(self) -> None:
        if self.iframes > 0:
            self.iframes -= 1

    def grant_iframes(self, frames: int) -> None:
        self.iframes = max(self.iframes, int(frames))

    def can_be_hit(self) -> bool:
        return self.hp > 0 and self.iframes <= 0

    def take_damage(self, amount: int) -> bool:
        """Apply damage. Return True when this hit is lethal."""
        amount = int(amount)
        if amount <= 0 or self.hp <= 0:
            return False
        self.hp = max(0, self.hp - amount)
        return self.hp <= 0

    def heal(self, amount: int) -> int:
        if self.hp <= 0:
            return 0
        before = self.hp
        self.hp = min(self.max_hp, self.hp + int(amount))
        return self.hp - before

    def refill(self) -> None:
        if self.hp > 0 or True:
            self.hp = self.max_hp

    def increase_max(self, amount: int = 1) -> bool:
        if self.max_hp >= self.cap:
            return False
        self.max_hp = min(self.cap, self.max_hp + int(amount))
        self.hp = min(self.max_hp, self.hp + int(amount))
        return True
