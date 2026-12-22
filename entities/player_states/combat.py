"""Light combo, heavy, jump attack and riposte timeline."""
from __future__ import annotations


class AttackController:
    def __init__(self) -> None:
        self.active = False
        self.kind = ""
        self.defn: dict = {}
        self.frame = 0
        self.chain_step = 0
        self.hit_ids: set = set()
        self.queue_next = False

    def start(self, kind: str, defn: dict, chain_step: int = 0) -> None:
        self.active = True
        self.kind = kind
        self.defn = dict(defn)
        self.frame = 0
        self.chain_step = chain_step
        self.hit_ids = set()
        self.queue_next = False

    def cancel(self) -> None:
        self.active = False
        self.defn = {}
        self.frame = 0
        self.queue_next = False

    @property
    def startup(self) -> int:
        return int(self.defn.get("startup", 0))

    @property
    def active_frames(self) -> int:
        return int(self.defn.get("active", 0))

    @property
    def recovery(self) -> int:
        return int(self.defn.get("recovery", 0))

    @property
    def total(self) -> int:
        return max(1, self.startup + self.active_frames + self.recovery)

    def is_active_frame(self) -> bool:
        return self.active and self.startup < self.frame <= self.startup + self.active_frames

    def is_startup(self) -> bool:
        return self.active and self.frame <= self.startup

    def is_recovery(self) -> bool:
        return self.active and self.frame > self.startup + self.active_frames

    def progress(self) -> float:
        return min(1.0, self.frame / self.total)


def update_attack(player, game, inp, dt: float) -> None:
    """Advance the current attack by one fixed tick."""
    atk = player.attack
    if not atk.active:
        player.set_state("move")
        return
    if atk.kind == "light" and inp.just("light"):
        atk.queue_next = True
    atk.frame += 1
    if atk.is_active_frame():
        game.combat.player_attack_tick(atk)
    if atk.frame >= atk.total:
        if atk.kind == "light" and atk.queue_next and atk.chain_step < 2:
            next_defn = game.config["combat"]["light"][atk.chain_step + 1]
            if player.stamina.spend(next_defn["stamina"]):
                atk.start("light", next_defn, atk.chain_step + 1)
                player.audio_play("slash")
                return
            game.add_float(player.x, player.y - 58, "EXHAUSTED", (185, 190, 210))
        atk.cancel()
        player.set_state("move")
