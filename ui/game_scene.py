"""GameScene: stage gameplay, boss fights, altars, merchant, stealth and respawn."""
from __future__ import annotations

import copy
import math
import random

import pygame

from core.camera import Camera
from core.event_bus import EventBus
from entities.iron_warden import IronWarden
from entities.npc import SandEcho, Shard, HealthVial, RoyalSeal, NOTE_TEXTS
from entities.player import Player
from entities.sand_wraith import SandWraith
from entities.vizier import Vizier
from systems import detection, stealth_combat
from systems.combat_resolver import CombatResolver
from systems.game_feel import GameFeel
from systems.vfx_manager import VFXManager
from ui.dialogue import DialogueBox
from ui.hud import HUD
from world.hazards import Chandelier, Pendulum, SandHand
from world.level import TILE, Level
from world.level_loader import load_level_data, populate, player_spawn
from world.renderer import WorldRenderer

STEP = 1.0 / 60.0
FINAL_SEAL_ID = 14


class GameScene:
    opaque = True

    def __init__(self, app, slot: dict, slot_id: int = 0, stage: int | None = None,
                 boss_rush: bool = False, continue_mode: bool = True) -> None:
        self.app = app
        self.config = app.config
        self.slot = slot
        self.slot_id = int(slot_id)
        self.boss_rush = bool(boss_rush)
        self.continue_mode = bool(continue_mode)
        self.ng_plus = bool(slot.get("ng_plus")) and not self.boss_rush
        self.difficulty = dict(self.config["difficulty"][slot.get("difficulty", "normal")])
        if self.ng_plus:
            hard = self.config["difficulty"]["hard"]
            self.difficulty["perfect_frames"] = hard["perfect_frames"]
            self.difficulty["parry_frames"] = hard["parry_frames"]
        if self.boss_rush:
            self.enemy_hp_mult = 1.0
        elif self.ng_plus:
            self.enemy_hp_mult = float(self.config["ng_plus"]["enemy_hp_mult"])
        else:
            self.enemy_hp_mult = 1.0
        self.seed = app.next_seed()
        self.rng = random.Random(self.seed)
        self.dt = STEP
        self.time = 0.0
        self.frame = 0
        self.tick = 0
        self.stats = self.slot.setdefault("stats", {"deaths": 0, "perfect_parries": 0, "backstabs": 0,
                                                     "playtime": 0.0, "kills": 0})
        self.stats.setdefault("playtime", 0.0)
        self.stage = int(stage if stage is not None else (5 if self.boss_rush else slot.get("stage", 1)))
        self.stage = max(1, min(5, self.stage))
        self.effects = VFXManager(int(self.config["vfx"]["max_particles"]), seed=self.seed + 13)
        self.audio = app.audio
        self.bus = EventBus()
        self.camera = Camera(960, 540, self.config["camera"])
        self.camera.shake_scale = float(app.settings.get("screen_shake", 1.0))
        self.feel = GameFeel(self.config.get("vfx", {}))
        self.combat = CombatResolver(self)
        self.hud = HUD(app.fonts)
        self.renderer: WorldRenderer | None = None
        self.charms = set(self.slot.get("charms_equipped", []))
        self.overlay: str | None = None
        self.dialogue: DialogueBox | None = None
        self.altar = None
        self.shop_merchant = None
        self.menu_index = 0
        self.menu_msg = ""
        self.prompt_text: str | None = None
        self.interact_target = None
        self.finished = False
        self.game_over = False
        self.debug = False
        self.has_key = False
        self.awaiting_final_seal = False
        self.vizier_defeated = False
        self.rush_time = 0.0
        self.rush_phase = ""
        self.rush_rest_timer = 0
        self.stage_time = 0.0
        self.last_safe = (0.0, 0.0)
        self.spawn_point = (0.0, 0.0)
        self._init_lists()
        if self.boss_rush:
            self._setup_boss_rush()
        else:
            self._setup_stage(self.stage, use_checkpoint=self.continue_mode)

    # ---- construction helpers ---------------------------------------------
    def _init_lists(self) -> None:
        self.enemies = []
        self.altars = []
        self.merchants = []
        self.chroniclers = []
        self.notes = []
        self.blockers = []
        self.breakables = []
        self.gates = []
        self.pendulums = []
        self.chandeliers = []
        self.sand_hands = []
        self.seals = []
        self.pickups = []
        self.arrows = []
        self.boss = None
        self.boss_active = False
        self.arena_bounds: tuple[float, float] | None = None
        self.arena_center_x: float | None = None

    def _setup_stage(self, stage: int, use_checkpoint: bool = False) -> None:
        self.stage = int(stage)
        self._init_lists()
        self.finished = False
        self.game_over = False
        self.overlay = None
        self.dialogue = None
        self.has_key = False
        self.awaiting_final_seal = False
        self.vizier_defeated = False
        self.stage_time = 0.0
        data = load_level_data(self.stage)
        self.level = Level(data)
        self.level.crumble_cfg = {"shake": self.config["hazards"]["crumbling_shake"],
                                  "respawn": self.config["hazards"]["crumbling_respawn"]}
        if self.level.arena_bounds is not None:
            self.arena_bounds = (float(self.level.arena_bounds[0]), float(self.level.arena_bounds[1]))
            self.arena_center_x = self.level.arena_center_x
        self.effects.clear()
        self.arrows = []
        spawn = player_spawn(self.level)
        px, py = spawn
        cp = self.slot.get("checkpoint") or {}
        if use_checkpoint and cp.get("x") is not None and cp.get("y") is not None:
            cx, cy = float(cp["x"]), float(cp["y"])
            # Only use the checkpoint when it belongs to this stage (default stage start otherwise).
            if self.stage == int(self.slot.get("stage", 1)):
                sy = self.level.surface_below(cx, cy)
                if sy is not None and abs(sy - cy) <= 4:
                    px, py = cx, sy
        self.spawn_point = (px, py)
        self.last_safe = (px, py)
        self.slot["hp"] = self.slot["max_hp"]
        self.player = Player(self, px, py, self.slot)
        populate(self, self.level)
        self.renderer = WorldRenderer(self.stage, self.level, self.config, self.app.fonts)
        for e in self.enemies:
            if e.is_boss:
                self.boss = e
        self.boss_active = False
        self.camera.lock_x = None
        self.camera.snap(px, self.level.pixel_width, self.level.height, self.player.facing)
        self.audio.play_music(self.level.music)

    def _setup_boss_rush(self) -> None:
        self.stage = 5
        self._init_lists()
        self.finished = False
        self.game_over = False
        self.overlay = None
        self.dialogue = None
        self.has_key = False
        self.stage_time = 0.0
        self.rush_time = 0.0
        self.rush_phase = "warden"
        self.rush_rest_timer = 0
        w_bounds = (5 * TILE, 25 * TILE)
        tiles = ["." * 30 for _ in range(15)] + ["#" * 30, "#" * 30]
        data = {"name": "The Shattered Arena", "stage": 5, "theme": "sanctum", "music": "bgm_vizier",
                "width": 30, "height": 17, "tiles": tiles, "shadows": [], "entities": [],
                "arena_bounds": list(w_bounds), "arena_center_x": 15 * TILE, "exit_x": None}
        self.level = Level(data)
        self.arena_bounds = w_bounds
        self.arena_center_x = 15 * TILE
        self.effects.clear()
        spawn_x, spawn_y = 6.5 * TILE, 15 * TILE
        self.spawn_point = (spawn_x, spawn_y)
        self.last_safe = (spawn_x, spawn_y)
        self.slot["hp"] = self.slot["max_hp"]
        self.player = Player(self, spawn_x, spawn_y, self.slot)
        self.renderer = WorldRenderer(5, self.level, self.config, self.app.fonts)
        self.camera.snap(spawn_x, self.level.pixel_width, self.level.height, 1)
        self.camera.lock_x = 0.0
        self.boss_active = True
        self.audio.play_music("bgm_vizier")
        self._spawn_rush_boss("iron_warden")

    def _spawn_rush_boss(self, kind: str) -> None:
        class_map = {"iron_warden": IronWarden, "vizier": Vizier}
        cls = class_map[kind]
        cfg_key = "iron_warden" if kind == "iron_warden" else "vizier"
        bx = 20.5 * TILE if kind == "iron_warden" else 21.0 * TILE
        boss = cls(self, self.config["enemies"][cfg_key], bx, 15 * TILE, -1)
        boss.max_hp = boss.hp = max(1, int(round(boss.max_hp * 0.85))) if kind == "iron_warden" else boss.hp
        boss.bounds = self.arena_bounds
        boss.enter_attack_mode(self)
        self.enemies.append(boss)
        self.boss = boss
        self.boss_active = True
        self.rush_phase = "warden" if kind == "iron_warden" else "vizier"
        self.effects.ring(boss.x, boss.y - 30, 120, (230, 170, 255))
        self.audio.play("alert")
        self.add_float(boss.x, boss.y - 86, boss.name.upper(), (255, 220, 160))

    # ---- convenience API used by systems/entities -------------------------
    def add_float(self, x: float, y: float, text: str, color=(255, 235, 180)) -> None:
        self.effects.add_float(x, y, text, color)

    def rumble(self, ms: int) -> None:
        try:
            self.app.input_manager.rumble(ms)
        except Exception:
            pass

    def on_perfect_parry(self) -> None:
        self.stats["perfect_parries"] = int(self.stats.get("perfect_parries", 0)) + 1

    def on_backstab(self, enemy) -> None:
        self.stats["backstabs"] = int(self.stats.get("backstabs", 0)) + 1
        if "bloodstone" in self.charms:
            self.player.heal(int(self.config["combat"]["backstab_bonus_hp"]))

    def find_riposte_target(self, player):
        best = None
        best_d = 1e9
        for e in self.enemies:
            if not e.alive or e.vanishing or not e.stunned_by_parry:
                continue
            dx = abs(e.x - player.x)
            dy = abs((e.y - e.h / 2) - player.center_y)
            if dx <= 92 and dy <= 75 and dx < best_d:
                best, best_d = e, dx
        return best

    def spawn_shards(self, x: float, y: float, amount: int, spread: bool = False) -> None:
        amount = int(amount)
        if amount <= 0:
            return
        for i in range(amount):
            if spread:
                sx = x + self.rng.uniform(-24, 24)
                sy = y - self.rng.uniform(0, 16)
                sh = Shard(sx, sy, 1, rng=self.rng)
                sh.vy = self.rng.uniform(-300, -140)
            else:
                sh = Shard(x, y, 1, rng=self.rng)
            self.pickups.append(sh)

    def spawn_breakable_drops(self, obj) -> None:
        cfg = self.config["shards"]
        roll = self.rng.random()
        if roll < float(cfg["vial_chance"]):
            self.pickups.append(HealthVial(obj.x, obj.y - 18, value=int(self.config["vial"]["heal"]), rng=self.rng))
        elif roll < float(cfg["vial_chance"]) + float(cfg["crate_chance"]):
            lo, hi = cfg["crate_shards"]
            n = self.rng.randint(int(lo), int(hi))
            for _ in range(n):
                self.pickups.append(Shard(obj.x + self.rng.uniform(-10, 10), obj.y - 20, 1, rng=self.rng))

    def spawn_sand_hand(self, x: float, foot_y: float, summoned: bool = True):
        hand = SandHand(x, foot_y, summoned=summoned)
        self.sand_hands.append(hand)
        return hand

    def count_sand_hands(self) -> int:
        return sum(1 for h in self.sand_hands if h.alive and not h.remove)

    def clear_sand_hands(self) -> None:
        self.sand_hands = [h for h in self.sand_hands if not h.summoned]

    def spawn_boss_sand_hands(self, n: int) -> None:
        if n <= 0 or self.arena_bounds is None:
            return
        lo, hi = self.arena_bounds
        floor_y = self.level.surface_below(self.player.x, 470) or 15 * TILE
        spawned = 0
        for _ in range(n):
            for _try in range(6):
                x = self.player.x + self.rng.uniform(-120, 120)
                if abs(x - self.player.x) < 34:
                    x = self.player.x + self.rng.choice((-1, 1)) * self.rng.uniform(40, 120)
                x = max(lo + 34, min(hi - 34, x))
                if all(abs(h.x - x) > 44 for h in self.sand_hands if h.alive):
                    self.spawn_sand_hand(x, floor_y, summoned=True)
                    self.effects.dust(x, floor_y - 4, 7, color=(206, 170, 110))
                    spawned += 1
                    break
        if spawned:
            self.audio.play("sand_hand")

    def _spawn_echo(self, x: float, y: float, value: int) -> None:
        self.pickups.append(SandEcho(x, y, value))

    # ---- callbacks ---------------------------------------------------------
    def on_player_hurt(self, amount: int, lethal: bool) -> None:
        p = self.player
        self.camera.add_trauma(0.45)
        self.feel.flash((210, 40, 50), 90)
        self.rumble(200)
        if not lethal:
            self.audio.play("hurt")
            fx = p.x + self.rng.uniform(-8, 8)
            self.effects.burst(fx, p.y - 28, [(224, 60, 64), (250, 150, 120), (120, 30, 40)], 14,
                               speed=190, life=0.4, size=3.0, gravity=520)
            self.add_float(p.x, p.y - 66, f"-{amount}", (255, 130, 120))

    def on_player_death(self) -> None:
        p = self.player
        self.stats["deaths"] = int(self.stats.get("deaths", 0)) + 1
        self.audio.play("death")
        self.audio.play("crumble")
        self.camera.add_trauma(0.6)
        self.feel.flash((150, 30, 40), 110)
        # Sand Echo: lose half of unbanked shards, drop a recoverable echo. A new death loses the old echo.
        for pk in self.pickups:
            if pk.kind == "echo":
                pk.alive = False
        unbanked = max(0, int(self.slot["shards"]) - int(self.slot.get("banked_shards", 0)))
        loss = unbanked // 2 if self.difficulty.get("sand_echo", True) else unbanked
        if loss > 0:
            self.slot["shards"] -= loss
            self._spawn_echo(p.x, p.y - 26, loss)
            self.add_float(p.x, p.y - 80, f"SAND ECHO  {loss}", (160, 220, 255))

    def on_enemy_killed(self, enemy, kind: str) -> None:
        self.stats["kills"] = int(self.stats.get("kills", 0)) + 1
        self.effects.sand(enemy.x, enemy.y - enemy.h / 2, 18,
                          (206, 172, 110) if enemy.type_id not in ("sand_wraith", "vizier") else (170, 130, 210))
        self.effects.burst(enemy.x, enemy.y - enemy.h / 2, [(255, 230, 170), (220, 170, 90), (255, 250, 220)],
                           12, speed=200, life=0.5, size=3.0, gravity=420)
        if enemy.is_boss:
            self.camera.add_trauma(0.55)
            self.feel.request_hitstop(10)
            self.feel.flash((255, 236, 190), 95)
            self.audio.play("slam")
            self.boss_active = False
            self.camera.lock_x = None
            self.clear_sand_hands()
        if enemy.type_id == "iron_warden":
            self.has_key = True
            self.player.has_key = True
            self.spawn_shards(enemy.x, enemy.y - 34, 100, spread=False)
            self.add_float(enemy.x, enemy.y - enemy.h - 26, "RELIQUARY KEY  +  100 SHARDS", (255, 226, 150), )
            self.audio.play("chest")
            if self.boss_rush:
                self.rush_phase = "rest"
                self.rush_rest_timer = 45
                self.add_float(self.arena_center_x, 330, "REST AT THE ALTAR", (255, 236, 180))
            elif self.awaiting_final_seal is False:
                self.add_float(enemy.x, enemy.y - enemy.h - 48, "THE WARDEN FALLS", (255, 236, 180))
        elif enemy.type_id == "vizier":
            if self.boss_rush:
                self.boss = None
                self._finish_boss_rush()
                return
            lo, hi = self.arena_bounds or (0, self.level.pixel_width)
            self.vizier_defeated = True
            self.awaiting_final_seal = True
            self.add_float(enemy.x, enemy.y - enemy.h - 30, "THE VIZIER IS UNMADE", (255, 236, 190))
            center = self.arena_center_x or enemy.x
            if not self.slot["seals"][FINAL_SEAL_ID]:
                self.seals.append(RoyalSeal(FINAL_SEAL_ID, center, 13 * TILE + 8))
            self.add_float(center, 330, "THE SECRET VAULT OPENS", (250, 230, 170))
            self.effects.ring(center, 360, 170, (255, 220, 150))
            self.effects.sand(center, 400, 30, (240, 214, 150))
            self.audio.play("chest")
        else:
            sh = enemy.cfg.get("shards", [5, 10])
            if sh and sh[1] > 0:
                n = self.rng.randint(int(sh[0]), int(sh[1]))
                self.spawn_shards(enemy.x, enemy.y - 24, n, spread=True)

    # ---- saving / checkpoint ----------------------------------------------
    def _save_progress(self) -> bool:
        if self.boss_rush or self.slot_id <= 0:
            return False
        self.slot["stage"] = self.stage
        self.slot["hp"] = min(self.slot.get("max_hp", 10), max(1, self.player.health.hp))
        self.slot["charms_equipped"] = sorted(self.charms)
        self.slot["stats"]["playtime"] = float(self.slot["stats"].get("playtime", 0.0))
        ok = self.app.saves.save_slot(self.slot_id, self.slot)
        if not ok:
            self.menu_msg = self.app.saves.last_error or "Could not write the save file."
        return ok

    def rest_at_altar(self, altar) -> None:
        p = self.player
        p.health.refill()
        p.stamina.refill()
        self.slot["checkpoint"] = {"x": altar.x, "y": altar.foot_y, "altar_index": altar.index}
        self.slot["banked_shards"] = int(self.slot["shards"])
        self.slot["hp"] = p.health.max_hp
        self.camera.add_trauma(0.08)
        self.effects.ring(altar.x, altar.foot_y - 50, 80, (255, 224, 150))
        self.effects.burst(altar.x, altar.foot_y - 54, [(255, 230, 160), (255, 200, 100), (255, 250, 225)],
                           18, speed=110, life=0.8, size=2.8, gravity=-40)
        self.audio.play("altar")
        self.add_float(altar.x, altar.foot_y - 96, "RESTED - PROGRESS SAVED", (255, 232, 170))
        if not self.boss_rush:
            self._save_progress()

    def respawn_at_altar(self) -> None:
        self.overlay = None
        self.dialogue = None
        self.game_over = False
        cp = self.slot.get("checkpoint") or {}
        px, py = self.spawn_point
        if cp.get("x") is not None and cp.get("y") is not None:
            cx, cy = float(cp["x"]), float(cp["y"])
            sy = self.level.surface_below(cx, cy)
            if sy is not None and abs(sy - cy) <= 4:
                px, py = cx, sy
        p = self.player
        p.respawn(px, py, full=True)
        p.charms = set(self.charms)
        p.has_key = self.has_key
        self.last_safe = (px, py)
        self.arrows.clear()
        self.clear_sand_hands()
        for pk in self.pickups:
            if pk.kind == "echo":
                pk.alive = False
        # Reset regular enemies (all respawn); reset living bosses to full strength.
        for e in list(self.enemies):
            if e.is_boss:
                if e is self.boss and e.final_boss and not self.vizier_defeated:
                    self._reset_boss(e, reactivate=False)
                elif e is self.boss and not e.final_boss and e.state != "dead":
                    self._reset_boss(e, reactivate=False)
                continue
            e.hp = e.max_hp
            e.x, e.y = e.spawn_x, e.spawn_y
            e.vx = e.vy = 0.0
            e.awareness = 0.0
            e.state = "idle"
            e.timer = 0
            e.cooldown = 0
            e.attack = None
            e.combo_segs = []
            e.vanishing = False
            e.remove = False
            e.guard_broken = False
            e.stunned_by_parry = False
            e.teleport_cd = 35
            e.hurt_flash = 0
            e.memory.remember(e.spawn_x, e.spawn_y)
            e.memory.forget()
            e.idle_wait = e.rng.randint(*self.config["stealth"]["idle_wait"])
        for h in self.sand_hands:
            h.alive = False
        self.sand_hands = []
        self.tick_chandeliers_reset()
        # If the final Seal was not yet claimed from a previous attempt, remove only the unclaimed spawn.
        if self.awaiting_final_seal and not self.vizier_defeated:
            self.awaiting_final_seal = False
        self.boss_active = False
        self.camera.lock_x = None
        self.camera.snap(px, self.level.pixel_width, self.level.height, p.facing)
        self.feel.hitstop_frames = 0
        self.tick = 0
        self.effects.clear()
        self.audio.play_music(self.level.music)

    def _reset_boss(self, boss, reactivate: bool = True) -> None:
        boss.hp = boss.max_hp
        boss.x, boss.y = boss.spawn_x, boss.spawn_y
        boss.vx = boss.vy = 0.0
        boss.state = "idle"
        boss.timer = 0
        boss.cooldown = 0
        boss.attack = None
        boss.combo_segs = []
        boss.immune = False
        boss.stunned_by_parry = False
        boss.awareness = 0.0
        boss.vanishing = False
        boss.hurt_flash = 0
        boss.remove = False
        if hasattr(boss, "phase"):
            boss.phase = 1
            boss.surging = False
            boss.surge_timer = 0
            boss.summon_cd = 0
        if reactivate:
            boss.enter_attack_mode(self)

    def tick_chandeliers_reset(self) -> None:
        for ch in self.chandeliers:
            ch.state = "hanging"
            ch.center_y = ch.start_y
            ch.vy = 0.0
            ch.landed_timer = 0

    # ---- interactions ------------------------------------------------------
    def _nearest_interactable(self):
        p = self.player
        if not p.alive:
            return None, None
        candidates = []
        for a in self.altars:
            candidates.append((a, "Rest at the Altar"))
        for m in self.merchants:
            candidates.append((m, "Trade with the Merchant"))
        for c in self.chroniclers:
            candidates.append((c, "Speak with the Chronicler"))
        for n in self.notes:
            candidates.append((n, "Read the parchment"))
        for g in self.gates:
            if not g.open:
                candidates.append((g, "Unlock the Reliquary Gate" if self.has_key else "Locked: the Warden holds the key"))
        best, best_d, text = None, 1e9, None
        for obj, label in candidates:
            ox, oy = obj.x, getattr(obj, "foot_y", obj.y if hasattr(obj, "y") else p.y)
            dx = abs(ox - p.x)
            dy = abs(oy - p.y)
            if dx <= 50 and dy <= 70 and dx < best_d:
                best, best_d, text = obj, dx, label
        return best, text

    def interact_with(self, obj) -> None:
        name = type(obj).__name__
        if name == "Altar":
            self.rest_at_altar(obj)
            self.overlay = "altar"
            self.altar = obj
            self.menu_index = 0
            self.menu_msg = "The Altar restores you. Progress saved."
        elif name == "Merchant":
            self.overlay = "shop"
            self.shop_merchant = obj
            self.menu_index = 0
            self.menu_msg = "Choose wares. Shards are payment."
            self.audio.play("ui_click")
        elif name == "Chronicler":
            self.overlay = "dialogue"
            self.dialogue = DialogueBox("THE CHRONICLER", obj.lines, parchment=False)
            self.audio.play("ui_click")
        elif name == "LoreNote":
            self.slot["notes"][obj.id] = True
            self.overlay = "dialogue"
            self.dialogue = DialogueBox(obj.title, [obj.text], parchment=True)
            self.audio.play("altar")
        elif name == "LockedGate":
            if self.has_key:
                obj.unlock(self)
                self.has_key = False
                self.player.has_key = False
                self._save_progress()
            else:
                self.audio.play("deny")
                self.add_float(obj.x, obj.y - 82, "LOCKED", (230, 210, 190))

    # ---- altar / shop menus ------------------------------------------------
    def _altar_options(self) -> list[dict]:
        opts: list[dict] = []
        upgrades = int(self.slot.get("hp_upgrades", self.slot.get("max_hp", 10) - 10))
        costs = self.config["altar_costs"]
        if upgrades < len(costs):
            opts.append({"label": f"Upgrade Max HP +1   ({costs[upgrades]} shards)", "action": "upgrade",
                         "enabled": True, "cost": costs[upgrades]})
        else:
            opts.append({"label": "Max HP is at its peak (14)", "action": "none", "enabled": False})
        for key, charm in self.config["charms"].items():
            if key in self.slot.get("charms_owned", []):
                eq = key in self.charms
                opts.append({"label": f"{'Unequip' if eq else 'Equip'}  {charm['name']}", "action": "charm",
                             "key": key, "enabled": True})
        opts.append({"label": "Leave the Altar", "action": "leave", "enabled": True})
        return opts

    def _shop_options(self) -> list[dict]:
        opts = []
        owned = set(self.slot.get("charms_owned", []))
        for item in self.shop_merchant.stock:
            label = f"{item['name']}   ({item['price']} shards)"
            enabled = True
            note = ""
            if item["type"] == "charm" and item["key"] in owned:
                enabled = False
                note = "  [owned]"
            opts.append({"label": label + note, "item": item, "enabled": enabled, "action": "buy"})
        opts.append({"label": "Leave the Merchant", "action": "leave", "enabled": True})
        return opts

    def _menu_update(self, inp) -> None:
        opts = self._altar_options() if self.overlay == "altar" else self._shop_options()
        if not opts:
            self.overlay = None
            return
        if inp.just("up"):
            self.menu_index = (self.menu_index - 1) % len(opts)
            self.audio.play("select")
        elif inp.just("down"):
            self.menu_index = (self.menu_index + 1) % len(opts)
            self.audio.play("select")
        elif inp.just("cancel") or inp.just("pause"):
            self.overlay = None
            self.menu_index = 0
            self.audio.play("ui_click")
            return
        elif inp.just("confirm") or inp.just("interact"):
            self.menu_index = max(0, min(len(opts) - 1, self.menu_index))
            opt = opts[self.menu_index]
            if not opt.get("enabled", True):
                self.audio.play("deny")
                return
            action = opt.get("action")
            if action == "leave":
                self.overlay = None
                self.menu_index = 0
                self.audio.play("ui_click")
            elif action == "upgrade":
                self._buy_hp_upgrade(opt)
            elif action == "charm":
                self._toggle_charm(opt["key"])
            elif action == "buy":
                self._buy_shop_item(opt["item"])

    def _buy_hp_upgrade(self, opt: dict) -> None:
        cost = int(opt["cost"])
        if self.slot["shards"] < cost:
            self.menu_msg = "Not enough Sand Shards."
            self.audio.play("deny")
            return
        self.slot["shards"] -= cost
        self.slot["hp_upgrades"] = int(self.slot.get("hp_upgrades", 0)) + 1
        self.slot["max_hp"] = min(int(self.config["player"]["max_hp_cap"]), 10 + int(self.slot["hp_upgrades"]))
        self.player.health.max_hp = int(self.slot["max_hp"])
        self.player.health.hp = min(self.player.health.max_hp, self.player.health.hp + 1)
        self.menu_msg = "Your Hourglass runs deeper: Max HP increased."
        self.audio.play("altar")
        self.effects.ring(self.altar.x, self.altar.foot_y - 50, 80, (255, 224, 150))
        self._save_progress()

    def _toggle_charm(self, key: str) -> None:
        equipped = self.charms
        if key in equipped:
            equipped.discard(key)
            self.menu_msg = f"Unequipped {self.config['charms'][key]['name']}."
        else:
            if len(equipped) >= 2:
                oldest = sorted(equipped)[0]
                equipped.discard(oldest)
            equipped.add(key)
            self.menu_msg = f"Equipped {self.config['charms'][key]['name']}."
        self.charms = equipped
        self.player.charms = set(equipped)
        self.slot["charms_equipped"] = sorted(equipped)
        self.audio.play("ui_click")
        self._save_progress()

    def _buy_shop_item(self, item: dict) -> None:
        price = int(item["price"])
        if self.slot["shards"] < price:
            self.menu_msg = "Not enough Sand Shards."
            self.audio.play("deny")
            return
        p = self.player
        if item["type"] == "vial":
            if p.health.hp >= p.health.max_hp:
                self.menu_msg = "Your health is already full."
                self.audio.play("deny")
                return
            self.slot["shards"] -= price
            p.heal(int(self.config["vial"]["heal"]))
            self.menu_msg = "The sand vial restores 3 HP."
            self.audio.play("altar")
        elif item["type"] == "elixir":
            self.slot["shards"] -= price
            p.stamina.refill()
            ecfg = self.config["stamina_elixir"]
            p.stamina.start_fast_regen(float(ecfg["fast_regen_seconds"]), float(ecfg["fast_regen_mult"]))
            self.add_float(p.x, p.y - 66, "STAMINA ELIXIR", (160, 232, 255))
            self.menu_msg = "Stamina restored. Fast regeneration for 10 seconds."
            self.audio.play("altar")
        elif item["type"] == "charm":
            key = item["key"]
            if key in self.slot.get("charms_owned", []):
                self.menu_msg = "You already own this charm."
                self.audio.play("deny")
                return
            self.slot["shards"] -= price
            self.slot.setdefault("charms_owned", []).append(key)
            if len(self.charms) < 2:
                self.charms.add(key)
                self.player.charms = set(self.charms)
                self.slot["charms_equipped"] = sorted(self.charms)
                self.menu_msg = f"Bought and equipped {item['name']}."
            else:
                self.menu_msg = f"Bought {item['name']}. Equip it at an Altar."
            self.audio.play("chest")
        self._save_progress()

    # ---- stage flow --------------------------------------------------------
    def _complete_stage(self) -> None:
        from ui.scenes import VictoryScene
        if self.finished:
            return
        self.finished = True
        self.overlay = None
        stage = self.stage
        seals_in_stage = sum(1 for i in range((stage - 1) * 3, min(15, stage * 3)) if self.slot["seals"][i])
        if not self.boss_rush:
            comp = self.slot.setdefault("completed_stages", [])
            if stage not in comp:
                comp.append(stage)
            self.slot["banked_shards"] = int(self.slot["shards"])
            self.slot["stage"] = min(5, stage + 1)
            self.slot["checkpoint"] = {"x": None, "y": None, "altar_index": -1}
            self.slot["hp"] = int(self.slot["max_hp"])
            self._save_progress()
        self.audio.play("chest")
        lines = [
            f"Seals found in this stage:  {seals_in_stage} / 3",
            f"Sands Shards carried:  {self.slot['shards']}",
            f"Perfect Parries:  {self.stats.get('perfect_parries', 0)}",
            f"Backstabs:  {self.stats.get('backstabs', 0)}",
            f"Stage time:  {self.hud._fmt_time(self.stage_time)}",
        ]
        self.app.scenes.push(VictoryScene(self.app, "STAGE CLEAR", self.level.name.upper(), lines,
                                          ["Continue"], self._stage_clear_chosen))

    def _stage_clear_chosen(self, index: int) -> None:
        self.app.scenes.pop()
        if self.stage < 5:
            self.audio.play("select")
            self._setup_stage(self.stage + 1, use_checkpoint=False)
        else:
            self._final_victory()

    def _finish_boss_rush(self) -> None:
        from ui.scenes import VictoryScene
        if self.finished:
            return
        self.finished = True
        self.audio.play("chest")
        lines = [
            "The Iron Warden has fallen. The Grand Vizier is unmade.",
            f"Boss Rush time:  {self.hud._fmt_time(self.rush_time)}",
            f"Deaths:  {self.stats.get('deaths', 0)}",
        ]
        self.app.scenes.push(VictoryScene(self.app, "BOSS RUSH CLEARED", "THE SHATTERED ARENA", lines,
                                          ["Return to Title"], self._rush_clear_chosen))

    def _rush_clear_chosen(self, index: int) -> None:
        from ui.scenes import TitleScene
        self.app.scenes.set(TitleScene(self.app))

    def _final_victory(self) -> None:
        from ui.scenes import VictoryScene
        if self.finished:
            return
        self.finished = True
        self.overlay = None
        self.slot["stage5_done"] = True
        comp = self.slot.setdefault("completed_stages", [])
        if 5 not in comp:
            comp.append(5)
        self.slot["banked_shards"] = int(self.slot["shards"])
        self.slot["hp"] = int(self.slot["max_hp"])
        if not self.boss_rush:
            self._save_progress()
        seals = sum(1 for s in self.slot["seals"] if s)
        self.audio.play("chest")
        lines = [
            f"Royal Seals:  {seals} / 15",
            f"Sands Shards:  {self.slot['shards']}",
            f"Perfect Parries:  {self.stats.get('perfect_parries', 0)}",
            f"Backstabs:  {self.stats.get('backstabs', 0)}",
            f"Deaths:  {self.stats.get('deaths', 0)}",
            f"Playtime:  {self.hud._fmt_time(self.stats.get('playtime', 0.0))}",
        ]
        self.app.scenes.push(VictoryScene(self.app, "THE HOURGLASS IS WHOLE", "THE GRAND VIZIER IS DEFEATED",
                                          lines, ["See the Ending"], self._ending_chosen))

    def _ending_chosen(self, index: int) -> None:
        from ui.scenes import VictoryScene, EndingScene
        self.app.scenes.pop()
        EndingScene.start(self.app, bool(all(self.slot["seals"])))

    def _collect_seal(self, seal) -> None:
        if seal.collected:
            return
        seal.collected = True
        self.slot["seals"][seal.id] = True
        self.audio.play("chest")
        self.effects.ring(seal.x, seal.center_y, 64, (255, 224, 150))
        self.effects.burst(seal.x, seal.center_y, [(255, 232, 150), (255, 196, 90), (255, 250, 230)],
                           22, speed=180, life=0.7, size=3.0, gravity=120)
        self.add_float(seal.x, seal.center_y - 36, "ROYAL SEAL", (255, 232, 150))
        if seal.id == FINAL_SEAL_ID and self.stage == 5 and not self.boss_rush:
            self._final_victory()

    # ---- hazard helpers ----------------------------------------------------
    def _hit_spikes(self) -> None:
        p = self.player
        if not p.alive:
            return
        hard_kill = bool(self.difficulty.get("hard_spikes")) and p.health.hp <= 2
        if hard_kill:
            p.kill()
            self.add_float(p.x, p.y - 64, "SPIKES", (255, 150, 120))
            return
        if p.can_be_hit():
            p.take_damage(float(self.config["hazards"]["spikes_damage"]), source_x=p.x, flat=True, knockback=False)
            self.add_float(p.x, p.y - 64, "SPIKES", (255, 160, 120))
        if p.alive:
            sx, sy = self.last_safe
            self._teleport_player(sx, sy)
            p.health.grant_iframes(int(self.config["player"]["hurt_iframes"]))

    def _hit_pit(self) -> None:
        p = self.player
        if not p.alive:
            return
        p.take_damage(float(self.config["hazards"]["pit_damage"]), source_x=p.x, flat=True, knockback=False)
        self.add_float(p.x, self.level.pixel_height - 110, "THE SANDS TAKE YOU", (255, 170, 130))
        if p.alive:
            sx, sy = self.last_safe
            self._teleport_player(sx, sy)
            p.health.grant_iframes(int(self.config["player"]["hurt_iframes"]))

    def _teleport_player(self, x: float, y: float) -> None:
        p = self.player
        p.x, p.y = float(x), float(y)
        p.vx = p.vy = 0.0
        p.on_ground = False
        p.on_oneway = False
        p.crouching = False
        p.ladder = None
        p.ladder_lock = 0
        p.drop_timer = 0
        p.knock_timer = 0
        p.attack.cancel()
        p.parry.stop()
        p.set_state("move")
        self.camera.snap(p.x, self.level.pixel_width, self.level.height, p.facing)
        if self.boss_active and self.camera.lock_x is not None:
            self.camera.lock_x = self.arena_center_x - 480 if self.arena_center_x is not None else self.camera.lock_x
            self.camera.snap(0, 0, self.level.height)
            self.camera.x = self.camera.lock_x
        self.effects.dust(p.x, p.y, 6)

    # ---- update ------------------------------------------------------------
    def update(self, dt: float, inp) -> None:
        if self.finished:
            return
        self._handle_hotkeys(inp)
        # Dialogue / note overlay pauses the world.
        if self.overlay == "dialogue" and self.dialogue is not None:
            self.dialogue.update(inp, dt)
            self.effects.update(dt)
            self.camera.update(dt)
            if self.dialogue.finished:
                self.dialogue = None
                self.overlay = None
            return
        if self.overlay in ("altar", "shop"):
            self.effects.update(dt)
            self.camera.update(dt)
            self._menu_update(inp)
            return
        if inp.just("pause") and not self.game_over:
            from ui.scenes import PauseScene
            self.audio.play("pause")
            self.app.scenes.push(PauseScene(self.app))
            return

        frozen = self.feel.consume_freeze(dt)
        self.camera.update(dt)
        if frozen:
            self.effects.update(dt)
            return

        self.tick += 1
        self.frame += 1
        self.time += dt
        self.stage_time += dt
        self.stats["playtime"] = float(self.stats.get("playtime", 0.5)) + dt
        if self.boss_rush:
            self.rush_time += dt
        p = self.player
        prev_x, prev_y = p.x, p.y
        p.update(inp, dt)

        # Boss rush rest between the two bosses.
        if self.boss_rush and self.rush_phase == "rest":
            self.rush_rest_timer -= 1
            if self.rush_rest_timer <= 0 and not self.finished:
                p.health.refill()
                p.stamina.refill()
                self.effects.ring(p.x, p.y - 30, 90, (255, 220, 150))
                self.add_float(p.x, p.y - 74, "THE ALTAR RESTORES YOU", (255, 232, 170))
                self.audio.play("altar")
                self._spawn_rush_boss("vizier")

        if p.state == "dead":
            self.camera.follow(p.x, p.facing, self.level.pixel_width)
            self.camera.update(dt)
            self.effects.update(dt)
            if p.death_timer >= 0.6 and not self.game_over:
                self.game_over = True
                from ui.scenes import GameOverScene
                self.app.scenes.push(GameOverScene(self.app, self.retry_after_death, self.quit_to_title))
            return

        # --- player blocked by cracked walls and closed gates --------------
        for obj in self.blockers:
            if not getattr(obj, "alive", True):
                continue
            name = type(obj).__name__
            if name == "LockedGate" and obj.open:
                continue
            if name not in ("CrackedWall", "LockedGate"):
                continue
            rect = obj.hit_rect()
            if rect.colliderect(p.rect()):
                if prev_x + p.body_w / 2 <= rect.left + 1 or p.x < obj.x:
                    p.x = rect.left - p.body_w / 2 - 0.5
                else:
                    p.x = rect.right + p.body_w / 2 + 0.5
                p.vx = 0.0

        # --- arena lock / boss activation ----------------------------------
        boss = self.boss
        if boss is not None and not self.boss_active and boss.alive and self.arena_bounds is not None:
            lo, hi = self.arena_bounds
            trigger = 18
            if lo + trigger <= p.x <= hi:
                self.boss_active = True
                if self.arena_bounds is not None and self.arena_center_x is not None:
                    self.camera.lock_x = max(0.0, min(self.level.pixel_width - 960.0, self.arena_center_x - 480.0))
                boss.enter_attack_mode(self)
                self.add_float(boss.x, boss.y - boss.h - 36, boss.name.upper(), (255, 210, 150))
                self.audio.play("alert")
                self.camera.add_trauma(0.25)
        if self.boss_active and self.arena_bounds is not None:
            lo, hi = self.arena_bounds
            p.x = max(lo + 20.0, min(hi - 20.0, p.x))

        # --- crumbling platforms, level timers -----------------------------
        lvl = self.level
        if p.on_ground and p.on_oneway:
            sup = lvl.support_tile_below(p.x, p.y)
            if sup is not None and lvl.grid[sup[1]][sup[0]] == "~":
                lvl.touch_crumble(sup[0], sup[1], self)
        lvl.update(self, dt)

        # --- hazards on / below the tiles ----------------------------------
        if p.alive and lvl.hazard_rect(p.rect()):
            self._hit_spikes()
        elif p.alive and p.y > lvl.pixel_height + 90:
            self._hit_pit()
        if p.alive and p.on_ground and not lvl.hazard_rect(p.rect()):
            sup = lvl.support_tile_below(p.x, p.y)
            if sup is not None and lvl.grid[sup[1]][sup[0]] == "#" and not lvl.hazard_rect(p.rect().inflate(6, 2)):
                self.last_safe = (p.x, p.y)

        # --- enemies / hazards ---------------------------------------------
        if p.alive:
            for e in list(self.enemies):
                e.update(self, dt)
            self.enemies = [e for e in self.enemies if not e.remove]
            for h in list(self.sand_hands):
                h.update(self)
            self.sand_hands = [h for h in self.sand_hands if not h.remove]
            for pend in self.pendulums:
                pend.update(self)
            for ch in self.chandeliers:
                ch.update(self, dt)
            self._update_arrows(dt)
            self._update_pickups(dt)
            for seal in self.seals:
                if not seal.collected and abs(seal.x - p.x) <= 28 and abs(seal.center_y - p.center_y) <= 40:
                    self._collect_seal(seal)
                    if self.finished:
                        break

        if self.finished:
            return

        # --- exit / interactions -------------------------------------------
        self.interact_target, self.prompt_text = self._nearest_interactable()
        if inp.just("interact") and self.interact_target is not None and p.alive:
            self.interact_with(self.interact_target)

        if (not self.boss_rush and self.stage < 5 and self.level.exit_x is not None
                and p.x >= float(self.level.exit_x) and p.alive and not self.finished):
            self._complete_stage()
            return

        self.camera.follow(p.x, p.facing, self.level.pixel_width)
        self.effects.update(dt)

    def _update_arrows(self, dt: float) -> None:
        lvl = self.level
        for arrow in self.arrows:
            if not arrow.alive:
                continue
            arrow.x += arrow.vx * dt
            arrow.y += arrow.vy * dt
            arrow.life -= dt
            if arrow.life <= 0 or arrow.x < -40 or arrow.x > lvl.pixel_width + 40 or arrow.y < -40 or arrow.y > lvl.pixel_height + 40:
                arrow.alive = False
                continue
            if arrow.friendly:
                for e in self.enemies:
                    if not e.alive or e.vanishing:
                        continue
                    if arrow.rect.colliderect(e.hurt_rect().inflate(2, 2)):
                        direction = 1 if arrow.vx >= 0 else -1
                        self.combat.damage_enemy(e, "arrow", float(arrow.damage), attacker_x=arrow.x - direction * 20,
                                                 attack_dir=direction, allow_backstab=False)
                        arrow.alive = False
                        break
                if not arrow.alive:
                    continue
            else:
                result = self.combat.resolve_arrow(arrow)
                if result in ("reflect",):
                    continue
                if result in ("hit", "block", "guard_break") or not arrow.alive:
                    arrow.alive = False
                    continue
                if result == "miss" and not self.player.can_be_hit() and not self.player.in_roll_iframes():
                    pass
            # arrows stop at solid tiles
            if lvl.solid_tile_at(arrow.x, arrow.y):
                arrow.alive = False
                self.effects.sparks(arrow.x, arrow.y, gold=False, count=4)
        self.arrows = [a for a in self.arrows if a.alive]

    def _update_pickups(self, dt: float) -> None:
        p = self.player
        lvl = self.level
        shard_mult = float(self.difficulty.get("shard_mult", 1.0))
        for pk in self.pickups:
            if not pk.alive:
                continue
            pk.age += dt
            if pk.kind in ("shard", "vial"):
                pk.vy = min(560.0, pk.vy + 1000.0 * dt)
                pk.x += pk.vx * dt
                pk.y += pk.vy * dt
                if pk.x < 6 or pk.x > lvl.pixel_width - 6:
                    pk.vx *= -0.5
                    pk.x = max(6, min(lvl.pixel_width - 6, pk.x))
                sy = lvl.surface_below(pk.x, pk.y - 4.0)
                if sy is not None:
                    rest = sy - 10.0
                    if pk.y >= rest and pk.vy >= 0:
                        pk.y = rest
                        pk.vy = 0.0
                        pk.vx *= 0.55
                        if abs(pk.vx) < 8:
                            pk.vx = 0.0
                if pk.y > lvl.pixel_height + 80:
                    pk.alive = False
                    continue
            # magnet
            dx = p.x - pk.x
            dy = p.center_y - pk.y
            dist = math.hypot(dx, dy)
            can_pull = (pk.kind != "vial" or p.health.hp < p.health.max_hp)
            if can_pull and pk.age > 0.18 and dist <= float(pk.radius) + 14:
                speed = 330.0 if pk.kind != "echo" else 260.0
                step = min(dist, speed * dt)
                if dist > 1e-6:
                    pk.x += dx / dist * step
                    pk.y += dy / dist * step
                    pk.vx = pk.vy = 0.0
                    dist -= step
                # recompute for pick check
                dx = p.x - pk.x
                dy = p.center_y - pk.y
            if can_pull and pk.age > 0.12 and math.hypot(dx, dy) <= 20.0:
                self._collect_pickup(pk, shard_mult)

    def _collect_pickup(self, pk, shard_mult: float) -> None:
        p = self.player
        if pk.kind == "shard":
            value = max(1, int(round(pk.value * shard_mult)))
            self.slot["shards"] += value
            self.add_float(pk.x, pk.y - 10, f"+{value}", (255, 226, 140))
            self.effects.sparks(pk.x, pk.y, gold=True, count=4)
            self.audio.play("shard")
            pk.alive = False
        elif pk.kind == "vial":
            if p.health.hp < p.health.max_hp:
                healed = p.heal(int(pk.value))
                self.audio.play("vial")
                self.effects.burst(pk.x, pk.y, [(255, 150, 140), (255, 220, 200), (200, 60, 80)], 10,
                                   speed=120, life=0.5, size=2.6, gravity=80)
                pk.alive = False
        elif pk.kind == "echo":
            self.slot["shards"] += int(pk.value)
            self.add_float(p.x, p.y - 70, f"SAND ECHO RECOVERED  +{pk.value}", (170, 226, 255))
            self.effects.ring(p.x, p.y - 30, 56, (160, 220, 255))
            self.effects.burst(pk.x, pk.y, [(190, 236, 255), (140, 190, 250), (240, 250, 255)], 16,
                               speed=150, life=0.6, size=2.8, gravity=40)
            self.audio.play("echo")
            pk.alive = False
        # remove dead pickups lazily
        if not pk.alive:
            self.pickups = [x for x in self.pickups if x.alive]

    # ---- debug / reload ----------------------------------------------------
    def _handle_hotkeys(self, inp) -> None:
        for code, down in inp.key_events:
            if not down:
                continue
            if code == pygame.K_F1:
                self.debug = not self.debug
            elif code == pygame.K_F2:
                self.hot_reload()
            elif code == pygame.K_F3:
                self.player.god_mode = not self.player.god_mode
                self.add_float(self.player.x, self.player.y - 66, "GOD MODE " + ("ON" if self.player.god_mode else "OFF"),
                               (255, 232, 150))
            elif code == pygame.K_F4:
                self.debug_skip()

    def hot_reload(self) -> None:
        try:
            self.config = self.app.reload_config()
            self.difficulty = dict(self.config["difficulty"][self.slot.get("difficulty", "normal")])
            if self.ng_plus:
                hard = self.config["difficulty"]["hard"]
                self.difficulty["perfect_frames"] = hard["perfect_frames"]
                self.difficulty["parry_frames"] = hard["parry_frames"]
            if self.boss_rush:
                self.level = self._build_boss_rush_level()
            else:
                data = load_level_data(self.stage)
                new_level = Level(data)
                self.level.grid = new_level.grid
                self.level.shadows = new_level.shadows
                self.level.crumble = new_level.crumble
                self.level.entity_specs = new_level.entity_specs
                self.level.arena_bounds = new_level.arena_bounds
                self.level.arena_center_x = new_level.arena_center_x
                self.level.exit_x = new_level.exit_x
                self.level.name = new_level.name
                self.level.theme = new_level.theme
                self.level.music = new_level.music
            self.renderer = WorldRenderer(5 if self.boss_rush else self.stage, self.level, self.config, self.app.fonts)
            self.add_float(self.player.x, self.player.y - 70, "JSON RELOADED", (170, 235, 200))
            self.audio.play("ui_click")
        except Exception as exc:
            from core.exception_handler import log_exception
            log_exception(exc)
            self.add_float(self.player.x, self.player.y - 70, "RELOAD FAILED - see logs/error.log", (255, 150, 130))

    def _build_boss_rush_level(self) -> Level:
        w_bounds = (5 * TILE, 25 * TILE)
        tiles = ["." * 30 for _ in range(15)] + ["#" * 30, "#" * 30]
        data = {"name": "The Shattered Arena", "stage": 5, "theme": "sanctum", "music": "bgm_vizier",
                "width": 30, "height": 17, "tiles": tiles, "shadows": [], "entities": [],
                "arena_bounds": list(w_bounds), "arena_center_x": 15 * TILE, "exit_x": None}
        return Level(data)

    def debug_skip(self) -> None:
        if self.finished:
            return
        if self.boss_rush:
            if self.boss is not None and self.boss.alive:
                self.boss.die(self, "debug")
            return
        if self.stage < 5:
            self._complete_stage()
            return
        if self.boss is not None and self.boss.alive:
            self.boss.die(self, "debug")
        if not self.slot["seals"][FINAL_SEAL_ID]:
            self.slot["seals"][FINAL_SEAL_ID] = True
        self._final_victory()

    def quit_to_title(self) -> None:
        from ui.scenes import TitleScene
        self.app.scenes.set(TitleScene(self.app))

    def retry_after_death(self) -> None:
        self.respawn_at_altar()

    # ---- draw --------------------------------------------------------------
    def draw(self, surface: pygame.Surface) -> None:
        if self.renderer is not None:
            self.renderer.draw(self, surface)
        self.hud.draw(self, surface, self.prompt_text)
        if self.overlay == "dialogue" and self.dialogue is not None:
            self.dialogue.draw(self.app.fonts, surface)
        elif self.overlay == "altar":
            self._draw_menu(surface, "HOURGLASS ALTAR", self._altar_options(), "Rest, upgrade, and equip up to two Charms.")
        elif self.overlay == "shop":
            self._draw_menu(surface, "THE SAND MERCHANT", self._shop_options(), "Charms stay with you. Equip them at an Altar.")
        # red flash overlay
        if self.feel.flash_alpha > 1.0:
            s = pygame.Surface((960, 540), pygame.SRCALPHA)
            s.fill((*self.feel.flash_color, int(min(160, self.feel.flash_alpha))))
            surface.blit(s, (0, 0))

    def _draw_menu(self, surface, title: str, opts: list[dict], subtitle: str) -> None:
        f = self.app.fonts
        dim = pygame.Surface((960, 540), pygame.SRCALPHA)
        dim.fill((8, 6, 14, 150))
        surface.blit(dim, (0, 0))
        height = 196 + len(opts) * 38
        panel = pygame.Rect(0, 0, 590, min(486, height))
        panel.center = (480, 270)
        shadow = pygame.Surface(panel.size, pygame.SRCALPHA)
        shadow.fill((0, 0, 0, 90))
        surface.blit(shadow, panel.topleft)
        pygame.draw.rect(surface, (24, 18, 34), panel, border_radius=14)
        pygame.draw.rect(surface, (204, 164, 94), panel, 2, border_radius=14)
        pygame.draw.rect(surface, (78, 58, 96), panel.inflate(-10, -10), 1, border_radius=11)
        f.draw(surface, title, "h2", (250, 226, 170), center=(panel.centerx, panel.y + 34))
        f.draw(surface, subtitle, "small", (170, 160, 186), center=(panel.centerx, panel.y + 64))
        # shards line
        sx = panel.centerx - 48
        pygame.draw.polygon(surface, (250, 204, 96), [(sx, panel.y + 78), (sx + 6, panel.y + 86), (sx, panel.y + 94), (sx - 6, panel.y + 86)])
        f.draw(surface, f"{self.slot['shards']} shards", "body_b", (250, 232, 190), midleft=(sx + 12, panel.y + 86))
        y0 = panel.y + 114
        for i, opt in enumerate(opts):
            if i >= 9:
                break
            rect = pygame.Rect(panel.x + 26, y0 + i * 38, panel.width - 52, 32)
            selected = i == self.menu_index
            if selected:
                pygame.draw.rect(surface, (78, 58, 100), rect, border_radius=8)
                pygame.draw.rect(surface, (236, 204, 130), rect, 2, border_radius=8)
                f.draw(surface, ">", "body_b", (255, 232, 170), midleft=(rect.x + 12, rect.centery))
            color = (250, 238, 214) if opt.get("enabled", True) else (124, 114, 134)
            if selected and opt.get("enabled", True):
                color = (255, 244, 216)
            f.draw(surface, opt["label"], "body_b", color, midleft=(rect.x + 32, rect.centery))
            if selected:
                f.draw(surface, "<", "body_b", (255, 232, 170), midright=(rect.right - 12, rect.centery))
        msg_y = y0 + min(9, len(opts)) * 38 + 8
        if self.menu_msg:
            f.draw(surface, self.menu_msg, "small", (222, 208, 180), center=(panel.centerx, min(panel.bottom - 36, msg_y)))
        f.draw(surface, "Up/Down  Choose     Enter  Confirm     Esc  Leave", "tiny", (160, 150, 176),
               center=(panel.centerx, panel.bottom - 16))
