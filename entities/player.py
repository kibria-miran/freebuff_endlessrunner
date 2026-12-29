"""Player controller and stats."""
from __future__ import annotations

from systems.health_system import HealthSystem
from systems.stamina_system import StaminaSystem
from systems.stealth_combat import roll_cost

from .player_states import combat, context, defense, locomotion


class Player:
    def __init__(self, game, x: float, y: float, slot: dict) -> None:
        self.game = game
        cfg = game.config["player"]
        self.body_w = float(cfg["body_w"])
        self.body_h = float(cfg["body_h"])
        self.ladder_speed = float(cfg["ladder_speed"])
        self.run_speed = float(cfg["run_speed"])
        self.x = float(x)
        self.y = float(y)
        self.spawn_x, self.spawn_y = self.x, self.y
        self.vx = 0.0
        self.vy = 0.0
        self.facing = 1
        self.on_ground = False
        self.on_oneway = False
        self.hit_wall = False
        self.crouching = False
        self.ladder: dict | None = None
        self.ladder_lock = 0
        self.drop_timer = 0
        self.coyote = 0
        self.jump_buffer = 0
        self.jump_cut_done = False
        self.knock_timer = 0
        self.state = "move"
        self.state_time = 0.0
        self.anim_clock = 0.0
        self.roll_frame = 0
        self.roll_dir = 1
        self.stun_frames = 0
        self.stun_kind = ""
        self.death_timer = 0.0
        self.hurt_flash = 0
        self.riposte_timer = 0
        self.noise_radius = 0
        self.has_key = False
        self.god_mode = False
        self.charms = set(slot.get("charms_equipped", []))
        self.health = HealthSystem(slot.get("max_hp", cfg["base_hp"]), cfg["max_hp_cap"])
        hp = slot.get("hp", self.health.max_hp)
        self.health.hp = max(1, min(self.health.max_hp, int(hp if hp else self.health.max_hp)))
        self.stamina = StaminaSystem(cfg["stamina_max"], cfg["stamina_regen"], cfg["stamina_delay"])
        self.parry = defense.ParryController()
        self.attack = combat.AttackController()

    # ---- derived properties ------------------------------------------------
    @property
    def alive(self) -> bool:
        return self.state != "dead" and self.health.hp > 0

    @property
    def center_x(self) -> float:
        return self.x

    @property
    def center_y(self) -> float:
        return self.y - context.current_height(self) / 2.0

    @property
    def perfect_frames(self) -> int:
        return context.perfect_frames(self)

    @property
    def parry_total(self) -> int:
        return context.parry_total(self)

    @property
    def roll_cost(self) -> int:
        return roll_cost(self.game, int(self.game.config["player"]["roll_stamina"]))

    @property
    def h(self) -> float:
        return context.current_height(self)

    def rect(self):
        import pygame
        height = context.current_height(self)
        return pygame.Rect(int(round(self.x - self.body_w / 2)), int(round(self.y - height)),
                           int(self.body_w), int(height))

    hurt_rect = rect

    def set_state(self, name: str) -> None:
        self.state = name
        self.state_time = 0.0

    def parry_phase(self):
        if self.state != "move":
            return None
        return self.parry.phase(self)

    def in_roll_iframes(self) -> bool:
        cfg = self.game.config["player"]
        return (self.state == "roll" and int(cfg["roll_iframe_start"]) <= self.roll_frame
                <= int(cfg["roll_iframe_end"]))

    def can_be_hit(self) -> bool:
        return (not self.god_mode and self.alive and self.health.can_be_hit()
                and not self.in_roll_iframes())

    def in_shadow(self) -> bool:
        from systems.detection import in_shadow
        return in_shadow(self.game.level, self.center_x, self.center_y)

    def audio_play(self, name: str) -> None:
        self.game.audio.play(name)

    def add_riposte_window(self, frames: int) -> None:
        self.riposte_timer = max(self.riposte_timer, int(frames))

    # ---- main update -------------------------------------------------------
    def update(self, inp, dt: float) -> None:
        self.state_time += dt
        self.anim_clock += dt
        if self.state == "dead":
            self.death_timer += dt
            return
        self.health.tick()
        self.stamina.update(dt)
        if self.hurt_flash > 0:
            self.hurt_flash -= 1
        if self.riposte_timer > 0:
            self.riposte_timer -= 1
        if self.god_mode:
            self.health.hp = self.health.max_hp
            self.stamina.value = self.stamina.maximum

        if self.state == "move":
            if inp.just("roll") and locomotion.start_roll(self, self.game):
                pass
            elif inp.just("light"):
                self.try_start_attack(inp, "light")
            elif inp.just("heavy"):
                self.try_start_attack(inp, "heavy")

        if self.state == "move":
            locomotion.update_move(self, self.game, inp, dt)
        elif self.state == "roll":
            locomotion.update_roll(self, self.game, inp, dt)
        elif self.state == "attack":
            combat.update_attack(self, self.game, inp, dt)
        elif self.state == "stunned":
            locomotion.update_stunned(self, self.game, inp, dt)

        # Movement noise for enemy hearing: crouching is silent.
        cfg = self.game.config["stealth"]
        if self.state == "roll":
            self.noise_radius = int(cfg["hearing_roll"])
        elif self.on_ground and abs(self.vx) > 20 and not self.crouching:
            self.noise_radius = int(cfg["hearing_run"])
        else:
            self.noise_radius = 0

    def try_start_attack(self, inp, kind: str) -> bool:
        if self.ladder is not None:
            return False
        cmb = self.game.config["combat"]
        if kind == "heavy":
            if self.riposte_timer > 0:
                target = self.game.find_riposte_target(self)
                if target is not None:
                    self.parry.stop()
                    self.attack.start("riposte", cmb["riposte"], 0)
                    self.riposte_timer = 0
                    self.set_state("attack")
                    self.audio_play("slash")
                    self.game.add_float(self.x, self.y - 64, "RIPOSTE!", (255, 225, 130))
                    return True
            if not self.on_ground:
                return False
            defn = cmb["heavy"]
            if not self.stamina.spend(defn["stamina"]):
                self.game.add_float(self.x, self.y - 58, "EXHAUSTED", (185, 190, 210))
                self.audio_play("deny")
                return False
            self.parry.stop()
            self.attack.start("heavy", defn, 0)
            self.set_state("attack")
            self.audio_play("slash")
            return True
        # Light attack, or jump attack while airborne.
        if not self.on_ground:
            defn = cmb["jump_attack"]
            if not self.stamina.spend(defn["stamina"]):
                self.game.add_float(self.x, self.y - 58, "EXHAUSTED", (185, 190, 210))
                self.audio_play("deny")
                return False
            self.parry.stop()
            self.attack.start("jump", defn, 0)
            self.set_state("attack")
            self.audio_play("slash")
            return True
        defn = cmb["light"][0]
        if not self.stamina.spend(defn["stamina"]):
            self.game.add_float(self.x, self.y - 58, "EXHAUSTED", (185, 190, 210))
            self.audio_play("deny")
            return False
        self.parry.stop()
        self.attack.start("light", defn, 0)
        self.set_state("attack")
        self.audio_play("slash")
        return True

    # ---- damage / death ----------------------------------------------------
    def take_damage(self, amount: float, source_x: float | None = None, *, flat: bool = False,
                    knockback: bool = True, iframes: int | None = None,
                    ignore_iframes: bool = False) -> bool:
        """Take damage. Returns True when the hit landed."""
        if self.state == "dead" or self.god_mode:
            return False
        if not ignore_iframes and not self.can_be_hit():
            return False
        if amount >= 900:
            scaled = self.health.hp
        elif flat:
            scaled = int(round(amount))
        else:
            scaled = max(1, int(round(amount * float(self.game.difficulty["dmg_mult"]))))
        lethal = self.health.take_damage(scaled)
        cfg = self.game.config["player"]
        self.health.grant_iframes(int(cfg["hurt_iframes"]) if iframes is None else int(iframes))
        self.hurt_flash = 10
        if lethal:
            self.die()
            self.game.on_player_hurt(scaled, True)
            return True
        if knockback:
            if source_x is None:
                direction = -self.facing
            else:
                direction = 1 if self.x >= source_x else -1
            self.vx = direction * float(cfg["knockback_x"])
            self.vy = float(cfg["knockback_y"])
            self.on_ground = False
            self.knock_timer = 12
        if self.state in ("attack", "roll"):
            self.attack.cancel()
            self.parry.stop()
            self.set_state("move")
        self.crouching = False
        if self.ladder is not None:
            self.ladder = None
            self.ladder_lock = 6
        self.game.on_player_hurt(scaled, False)
        return True

    def kill(self) -> None:
        if self.state != "dead":
            self.health.hp = 0
            self.die()
            self.game.on_player_hurt(0, True)

    def die(self) -> None:
        self.health.hp = 0
        self.state = "dead"
        self.state_time = 0.0
        self.death_timer = 0.0
        self.vx = 0.0
        self.vy = 0.0
        self.attack.cancel()
        self.parry.stop()
        self.crouching = False
        self.ladder = None
        self.knock_timer = 0
        self.game.on_player_death()

    def heal(self, amount: int) -> int:
        healed = self.health.heal(amount)
        if healed > 0:
            self.game.add_float(self.x, self.y - 62, f"+{healed} HP", (140, 240, 160))
        return healed

    def respawn(self, x: float, y: float, full: bool = True) -> None:
        self.x, self.y = float(x), float(y)
        self.vx = self.vy = 0.0
        self.on_ground = False
        self.on_oneway = False
        self.crouching = False
        self.ladder = None
        self.ladder_lock = 0
        self.drop_timer = 0
        self.knock_timer = 0
        self.coyote = 0
        self.jump_buffer = 0
        self.attack.cancel()
        self.parry.stop()
        self.set_state("move")
        self.death_timer = 0.0
        self.riposte_timer = 0
        self.hurt_flash = 0
        self.noise_radius = 0
        if full:
            self.health.refill()
            self.stamina.refill()
        self.health.grant_iframes(int(self.game.config["player"]["hurt_iframes"]))
