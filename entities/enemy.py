"""Base Enemy: shared FSM, awareness bookkeeping, parry/stun and physics."""
from __future__ import annotations

import random

from systems import detection
from systems.ai.memory import Memory
from systems.ai.navigation import ground_ahead

from .states import HANDLERS

TILE = 32


class Enemy:
    type_id = "enemy"
    default_facing = 1
    sprite_scale = 1.0

    def __init__(self, game, type_id: str, cfg: dict, x: float, foot_y: float,
                 facing: int | None = None, opts: dict | None = None) -> None:
        self.game = game
        self.type_id = type_id
        self.cfg = cfg
        self.name = cfg.get("name", type_id)
        self.x = float(x)
        self.y = float(foot_y)
        self.spawn_x, self.spawn_y = self.x, self.y
        self.vx = 0.0
        self.vy = 0.0
        self.facing = int(facing if facing is not None else self.default_facing)
        self.w = 26.0
        self.h = 44.0
        self.on_ground = False
        self.speed = float(cfg.get("speed", 90))
        self.max_hp = max(1, int(round(cfg.get("hp", 4) * getattr(game, "enemy_hp_mult", 1.0))))
        self.hp = self.max_hp
        self.awareness = 0.0
        self.state = "idle"
        self.timer = 0
        self.idle_wait = 70
        self.cooldown = 0
        self.attack_key = ""
        self.attack: dict | None = None
        self.combo_segs: list[dict] = []
        self.combo_index = 0
        self.attack_hit_done = False
        self.attack_fired = False
        self.patrol_radius = float(cfg.get("patrol_tiles", 0)) * TILE
        self.patrol_left = self.spawn_x - self.patrol_radius
        self.patrol_right = self.spawn_x + self.patrol_radius
        self.is_boss = bool(cfg.get("boss", False))
        self.final_boss = bool(cfg.get("final_boss", False))
        self.blocks_frontal = bool(cfg.get("shield", False))
        self.backstab_kill = bool(cfg.get("backstab_kill", False))
        self.guard_broken = False
        self.stunned_by_parry = False
        self.stun_time = 20
        self.hurt_time = 10
        self.hurt_flash = 0
        self.immune = False
        self.vanishing = False
        self.vanish_timer = 0
        self.vanish_on_death = False
        self.teleport_cd = 0
        self.remove = False
        self.hit_wall = False
        self.memory = Memory()
        self.memory.x = self.x
        self.memory.y = self.y
        self.bounds: tuple[float, float] | None = None
        self.preferred_stop = 44.0
        self.rng = random.Random((game.seed if hasattr(game, "seed") else 0) + int(self.x) * 31 + int(self.y) * 7 + game.stage * 101)
        self.idle_wait = self.rng.randint(*game.config["stealth"]["idle_wait"])
        self.opts = opts or {}
        self.dead_since = 0

    # ---- geometry ----------------------------------------------------------
    @property
    def alive(self) -> bool:
        return self.state != "dead" and self.hp > 0

    def rect(self):
        import pygame
        return pygame.Rect(int(round(self.x - self.w / 2)), int(round(self.y - self.h)),
                           int(self.w), int(self.h))

    hurt_rect = rect

    @property
    def center_y(self) -> float:
        return self.y - self.h / 2.0

    # ---- transitions -------------------------------------------------------
    def go_idle(self) -> None:
        self.state = "idle"
        self.timer = 0
        self.idle_wait = self.rng.randint(*self.game.config["stealth"]["idle_wait"])
        self.attack = None
        self.vx = 0.0

    def enter_alert(self, lx: float, ly: float, game, from_ripple: bool = False) -> None:
        if self.state in ("dead", "stunned", "hurt", "approach", "windup", "active", "recovery"):
            return
        self.state = "alert"
        self.timer = 0
        self.memory.x, self.memory.y = float(lx), float(ly)
        self.facing = 1 if lx >= self.x else -1
        self.vx = 0.0
        if not from_ripple:
            from systems.ai.communication import emit_alert_ripple
            emit_alert_ripple(self, game)

    def enter_attack_mode(self, game) -> None:
        if self.state in ("dead", "stunned", "hurt"):
            return
        self.awareness = 100.0
        if self.state in ("windup", "active", "recovery", "approach"):
            return
        self.state = "approach"
        self.timer = 0
        self.cooldown = 0
        self.memory.remember(game.player.x, game.player.y)

    def begin_attack(self, key: str, defn: dict, game) -> None:
        self.attack_key = key
        segs = defn.get("combo") or [defn]
        self.combo_segs = segs
        self.combo_index = 0
        self.attack = segs[0]
        self.state = "windup"
        self.timer = 0
        self.attack_hit_done = False
        self.attack_fired = False
        self.vx = 0.0
        self.facing = 1 if game.player.x >= self.x else -1

    def take_hurt(self, frames: int, game) -> None:
        if not self.alive or self.immune:
            return
        if self.is_boss:
            return
        self.state = "hurt"
        self.timer = 0
        self.hurt_time = int(frames)
        self.attack = None
        self.vx = 0.0
        self.stunned_by_parry = False

    def stun(self, frames: int, parry: bool, game, guard_break: bool = False) -> None:
        if not self.alive:
            return
        self.state = "stunned"
        self.timer = 0
        self.stun_time = int(frames)
        self.stunned_by_parry = bool(parry)
        self.guard_broken = bool(guard_break or (self.blocks_frontal and parry))
        self.attack = None
        self.vx = 0.0
        self.vy = 0.0
        self.combo_segs = []
        self.combo_index = 0

    def die(self, game, kind: str = "hit") -> None:
        if self.state == "dead":
            return
        self.hp = 0
        self.state = "dead"
        self.timer = 0
        self.dead_since = 0
        self.attack = None
        self.combo_segs = []
        self.vx = 0.0
        self.vy = 0.0
        self.vanishing = False
        self.stunned_by_parry = False
        self.immune = False
        game.on_enemy_killed(self, kind)

    # ---- attack helpers ----------------------------------------------------
    def attack_cadence(self) -> int:
        return 34

    def choose_attack(self, game):
        return None

    def on_active_start(self, game) -> None:
        pass

    def on_recovery_end(self, game) -> None:
        pass

    def pre_approach(self, game) -> bool:
        return False

    def tick_status(self, game, dt: float) -> None:
        pass

    # ---- main update -------------------------------------------------------
    def update(self, game, dt: float) -> None:
        if self.vanishing:
            self.vanish_timer -= 1
            if self.vanish_timer <= 0:
                self.finish_teleport(game)
            return
        self.timer += 1
        if self.state == "dead":
            HANDLERS["dead"](self, game, dt)
            return
        if self.hurt_flash > 0:
            self.hurt_flash -= 1
        if self.cooldown > 0:
            self.cooldown -= 1
        self.tick_status(game, dt)
        if self.state in ("idle", "patrol", "alert", "approach") and not self.immune:
            detection.update_enemy_awareness(self, game)
        handler = HANDLERS.get(self.state, HANDLERS["idle"])
        handler(self, game, dt)
        if self.state == "dead":
            return
        self._integrate(game, dt)

    def _integrate(self, game, dt: float) -> None:
        cfg = game.config["player"]
        self.vy = min(float(cfg["max_fall"]), self.vy + float(cfg["gravity"]) * dt)
        x, y, on_ground, hit_wall, hit_ceiling, _ = game.level.move_body(
            self.x, self.y, self.w, self.h, self.vx * dt, self.vy * dt)
        if self.bounds is not None:
            lo, hi = self.bounds
            x = max(lo + self.w / 2, min(hi - self.w / 2, x))
        self.x, self.y = x, y
        self.on_ground = on_ground
        self.hit_wall = hit_wall
        if hit_wall:
            self.vx = 0.0
        if on_ground:
            self.vy = 0.0
        if hit_ceiling and self.vy < 0:
            self.vy = 0.0
        if self.y > game.level.pixel_height + 140 and self.alive:
            self.die(game, "fall")

    # ---- teleport hooks (Sand Wraith) -------------------------------------
    def finish_teleport(self, game) -> None:
        self.vanishing = False

    # ---- debug -------------------------------------------------------------
    def attack_hitbox(self):
        import pygame
        atk = self.attack
        if not atk:
            return None
        if atk.get("aoe_radius"):
            r = float(atk["aoe_radius"])
            return pygame.Rect(int(self.x - r), int(self.y - 44), int(r * 2), 44)
        reach = float(atk.get("range", 0))
        if reach <= 0:
            return None
        if self.facing > 0:
            return pygame.Rect(int(self.x), int(self.y - 56), int(reach), 56)
        return pygame.Rect(int(self.x - reach), int(self.y - 56), int(reach), 56)
