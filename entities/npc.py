"""Interactables, pickups, breakables, cracked walls and locked gates."""
from __future__ import annotations

import math

import pygame

MERCHANT_STOCK = {
    2: [
        {"key": "vial", "type": "vial", "name": "Health Sand Vial", "price": 30, "desc": "Restores 3 HP now."},
        {"key": "glass", "type": "charm", "name": "Charm of Glass", "price": 120, "desc": "+2 frames of Perfect Parry window."},
        {"key": "shadow_cloak", "type": "charm", "name": "Shadow Cloak", "price": 150, "desc": "Enemy vision range is 30% shorter."},
    ],
    4: [
        {"key": "vial", "type": "vial", "name": "Health Sand Vial", "price": 30, "desc": "Restores 3 HP now."},
        {"key": "elixir", "type": "elixir", "name": "Stamina Elixir", "price": 45, "desc": "Full stamina and 10 s of fast regeneration."},
        {"key": "sandsteppers", "type": "charm", "name": "Sandsteppers", "price": 180, "desc": "Dodge Roll costs 20% less stamina."},
        {"key": "bloodstone", "type": "charm", "name": "Bloodstone", "price": 200, "desc": "A Stealth Backstab restores 1 HP."},
    ],
}

CHRONICLER_LINES = {
    1: [
        "So the exile returns. These cells once held musicians. Now they hold only sand and watchful ghosts.",
        "The Vizier's guards no longer sleep. They patrol their own graves. Stay in shadow, Prince. Shadows remember their friends.",
    ],
    5: [
        "The Hourglass was never broken, Prince. It was opened.",
        "Walk softly. Every grain of sand in this sanctum is watching, and the Vizier is counting them.",
    ],
}

NOTE_TEXTS = {
    1: {"title": "Parchment I - The First Crack", "text": "The Vizier knelt before the Royal Hourglass and spoke a name no scribe dares write. The glass answered. A hairline crack ran from rim to rim, and the sand inside stopped falling."},
    2: {"title": "Parchment II - The Sleeping Guard", "text": "His guards do not sleep now. Sand moves under their armor, slow as a sigh. Cut the sand and it only remembers your shape."},
    3: {"title": "Parchment III - The Iron Oath", "text": "The Iron Warden swore to keep the Reliquary until the last grain fell. He keeps his oath still, though time itself has stopped for him."},
    4: {"title": "Parchment IV - What the Hands Obey", "text": "The living sand obeys the Hourglass, not the man. He has taught it to wear his voice. When the hands rise, do not answer them."},
    5: {"title": "Parchment V - The Last Grain", "text": "When all fifteen Seals are set in the Sanctum, the Hourglass will close. The Vizier will be only a man again. That is what he fears. That is what he has always feared."},
}


class Altar:
    def __init__(self, index: int, x: float, foot_y: float) -> None:
        self.index = index
        self.x = x
        self.foot_y = foot_y
        self.name = "Hourglass Altar"

    def hit_rect(self):
        return pygame.Rect(int(self.x - 34), int(self.foot_y - 78), 68, 78)


class Merchant:
    def __init__(self, x: float, foot_y: float, stage: int) -> None:
        self.x = x
        self.foot_y = foot_y
        self.stage = stage
        self.stock = MERCHANT_STOCK.get(stage, MERCHANT_STOCK[2])
        self.name = "Sand Merchant"


class Chronicler:
    def __init__(self, x: float, foot_y: float, stage: int) -> None:
        self.x = x
        self.foot_y = foot_y
        self.stage = stage
        self.lines = CHRONICLER_LINES.get(stage, CHRONICLER_LINES[1])
        self.name = "The Chronicler"


class LoreNote:
    def __init__(self, note_id: int, x: float, foot_y: float) -> None:
        self.id = note_id
        self.x = x
        self.foot_y = foot_y
        self.name = "Parchment"
        self.title = NOTE_TEXTS.get(note_id, NOTE_TEXTS[1])["title"]
        self.text = NOTE_TEXTS.get(note_id, NOTE_TEXTS[1])["text"]


class RoyalSeal:
    def __init__(self, seal_id: int, x: float, center_y: float) -> None:
        self.id = seal_id
        self.x = float(x)
        self.center_y = float(center_y)
        self.collected = False
        self.t = 0.0

    def rect(self):
        return pygame.Rect(int(self.x - 16), int(self.center_y - 16), 32, 32)


class Pickup:
    """Base for magnetized pickups (shards, vials, echoes)."""
    radius = 42.0

    def __init__(self, x: float, y: float, value: int = 1) -> None:
        self.x = float(x)
        self.y = float(y)
        self.vx = 0.0
        self.vy = 0.0
        self.value = int(value)
        self.alive = True
        self.age = 0.0
        self.kind = "shard"


class Shard(Pickup):
    kind = "shard"

    def __init__(self, x, y, value=1, vx=None, vy=None, rng=None) -> None:
        super().__init__(x, y, value)
        if rng is not None:
            self.vx = vx if vx is not None else rng.uniform(-110, 110)
            self.vy = vy if vy is not None else rng.uniform(-260, -120)


class HealthVial(Pickup):
    kind = "vial"
    radius = 38.0

    def __init__(self, x, y, value=3, rng=None) -> None:
        super().__init__(x, y, value)
        if rng is not None:
            self.vx = rng.uniform(-70, 70)
            self.vy = rng.uniform(-220, -120)


class SandEcho(Pickup):
    kind = "echo"
    radius = 46.0


class Breakable:
    def __init__(self, x: float, foot_y: float) -> None:
        self.x = float(x)
        self.y = float(foot_y)
        self.alive = True
        self.hp = 1
        self.t = 0.0

    def hit_rect(self):
        return pygame.Rect(int(self.x - 15), int(self.y - 30), 30, 30)

    def on_player_attack(self, kind: str, game) -> None:
        if not self.alive:
            return
        self.alive = False
        game.effects.burst(self.x, self.y - 14, [(190, 120, 80), (150, 90, 60), (230, 190, 130), (120, 90, 70)],
                           14, speed=170, life=0.55, size=4.0, gravity=700)
        game.audio.play("break")
        game.spawn_breakable_drops(self)


class CrackedWall:
    def __init__(self, x: float, foot_y: float, bonus: int = 15) -> None:
        self.x = float(x)
        self.y = float(foot_y)
        self.bonus = int(bonus)
        self.alive = True
        self.hp = 1
        self.t = 0.0

    def hit_rect(self):
        return pygame.Rect(int(self.x - 16), int(self.y - 64), 32, 64)

    def on_player_attack(self, kind: str, game) -> None:
        if not self.alive:
            return
        if kind != "heavy":
            game.audio.play("block")
            game.add_float(self.x, self.y - 74, "USE HEAVY (K)", (220, 210, 190))
            return
        self.alive = False
        game.feel.request_hitstop(5)
        game.camera.add_trauma(0.3)
        game.effects.burst(self.x, self.y - 34, [(150, 140, 130), (120, 110, 100), (210, 195, 170), (245, 225, 180)],
                           26, speed=230, life=0.7, size=5.0, gravity=800)
        game.audio.play("crumble")
        game.add_float(self.x, self.y - 82, "CRACKED!", (255, 225, 165))
        if self.bonus > 0:
            game.spawn_shards(self.x, self.y - 40, self.bonus, spread=True)


class LockedGate:
    def __init__(self, x: float, foot_y: float) -> None:
        self.x = float(x)
        self.y = float(foot_y)
        self.open = False
        self.alive = True
        self.t = 0.0
        self.name = "Reliquary Gate"

    def hit_rect(self):
        return pygame.Rect(int(self.x - 16), int(self.y - 64), 32, 64)

    def on_player_attack(self, kind: str, game) -> None:
        if self.open:
            return
        game.audio.play("block")
        game.effects.sparks(self.x - 14, self.y - 34, gold=False, count=5)

    def unlock(self, game) -> bool:
        if self.open:
            return True
        self.open = True
        game.audio.play("gate")
        game.camera.add_trauma(0.25)
        game.effects.sparks(self.x, self.y - 36, gold=True, count=18)
        game.add_float(self.x, self.y - 82, "UNLOCKED", (255, 225, 150))
        return True


def drop_offset(kind: str, rng):
    if kind == "shard":
        return rng.uniform(-110, 110), rng.uniform(-260, -120)
    return rng.uniform(-70, 70), rng.uniform(-220, -120)


def normalize(dx: float, dy: float) -> tuple[float, float]:
    d = math.hypot(dx, dy)
    if d < 1e-6:
        return 0.0, 0.0
    return dx / d, dy / d
