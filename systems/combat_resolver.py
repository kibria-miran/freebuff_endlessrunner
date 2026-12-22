"""Hitbox / hurtbox checks, parry vs block, riposte, backstab and reflected arrows."""
from __future__ import annotations

import pygame

from . import stealth_combat


class CombatResolver:
    def __init__(self, game) -> None:
        self.game = game

    @property
    def cfg(self) -> dict:
        return self.game.config["combat"]

    # ---- enemy melee against the player -----------------------------------
    def enemy_strike(self, enemy, atk: dict) -> str:
        game = self.game
        player = game.player
        hitbox = enemy.attack_hitbox()
        if hitbox is None or not hitbox.colliderect(player.rect()):
            return "miss"
        if not player.alive:
            return "miss"
        if enemy.immune and False:
            return "miss"
        if not player.can_be_hit():
            if player.in_roll_iframes():
                return "evade"
            return "miss"
        phase = player.parry_phase()
        amount = float(atk.get("damage", 1))
        if phase == "perfect":
            self._on_perfect_parry(enemy, atk)
            return "perfect"
        if phase == "standard":
            player.stamina.spend(self.cfg["std_stamina"])
            stun = int(self.cfg["std_stagger"])
            enemy.stun(stun, False, game, guard_break=enemy.blocks_frontal)
            game.feel.request_hitstop(int(self.cfg["parry_hitstop"]))
            game.effects.sparks(enemy.x + enemy.facing * 22, enemy.y - 32, gold=False, count=8)
            game.audio.play("parry_std")
            game.camera.add_trauma(0.10)
            game.add_float(player.x, player.y - 64, "PARRY", (150, 225, 255))
            return "standard"
        if phase == "guard":
            return self._guard_block(enemy.x, amount, arrow=False)
        player.take_damage(amount, source_x=enemy.x, knockback=True)
        return "hit"

    def _on_perfect_parry(self, enemy, atk: dict) -> None:
        game = self.game
        player = game.player
        stun = int(self.cfg["perfect_stun"])
        enemy.stun(stun, True, game)
        player.add_riposte_window(stun)
        game.feel.request_hitstop(int(self.cfg["perfect_hitstop"]))
        game.feel.flash((255, 235, 180), 75)
        game.effects.sparks(enemy.x + enemy.facing * 22, enemy.y - 34, gold=True, count=20)
        game.effects.ring(player.x, player.y - 28, 64, (255, 225, 140))
        game.audio.play("parry_perf")
        game.camera.add_trauma(0.22)
        game.add_float(player.x, player.y - 70, "PERFECT!", (255, 230, 140))
        game.on_perfect_parry()
        game.rumble(120)

    def _guard_block(self, source_x: float, amount: float, arrow: bool) -> str:
        game = self.game
        player = game.player
        enough = player.stamina.spend(self.cfg["guard_stamina"])
        mult = float(self.cfg["block_dmg_mult"])
        scaled = float(game.difficulty["dmg_mult"]) if not arrow else 1.0
        blocked = max(1, int(round(amount * scaled * mult)))
        player.take_damage(blocked, source_x=source_x, flat=True, knockback=False, iframes=10)
        game.feel.request_hitstop(int(self.cfg["guard_hitstop"]))
        game.audio.play("block")
        game.effects.sparks(player.x + player.facing * 16, player.y - 30, gold=False, count=6)
        game.camera.add_trauma(0.08)
        if not enough or player.stamina.value <= 1e-6:
            self._guard_break()
            return "guard_break"
        game.add_float(player.x, player.y - 62, "BLOCK", (160, 200, 240))
        return "block"

    def _guard_break(self) -> None:
        from entities.player_states import locomotion
        game = self.game
        player = game.player
        if player.state == "dead":
            return
        locomotion.start_stun(player, int(game.config["player"]["guard_break_frames"]), "guard_break")
        game.audio.play("guard_break")
        game.add_float(player.x, player.y - 66, "GUARD BROKEN", (255, 160, 110))
        game.camera.add_trauma(0.25)

    # ---- arrows ------------------------------------------------------------
    def resolve_arrow(self, arrow) -> str:
        game = self.game
        player = game.player
        if arrow.friendly or not arrow.alive:
            return "miss"
        if not arrow.rect.colliderect(player.rect()):
            return "miss"
        if not player.can_be_hit():
            if player.in_roll_iframes():
                return "evade"
            return "miss"
        phase = player.parry_phase()
        if phase in ("perfect", "standard"):
            arrow.friendly = True
            arrow.vx *= -1.0
            arrow.vy *= -1.0
            arrow.damage = 3
            arrow.life = 1.8
            arrow.x += arrow.vx * 0.05
            perfect = phase == "perfect"
            if perfect:
                game.feel.request_hitstop(int(self.cfg["perfect_hitstop"]))
                game.feel.flash((255, 235, 180), 55)
                game.on_perfect_parry()
                game.add_float(player.x, player.y - 68, "PERFECT!", (255, 230, 140))
                game.audio.play("parry_perf")
                game.rumble(120)
                game.camera.add_trauma(0.16)
            else:
                player.stamina.spend(self.cfg["std_stamina"])
                game.feel.request_hitstop(int(self.cfg["parry_hitstop"]))
                game.add_float(player.x, player.y - 64, "REFLECT", (160, 225, 255))
                game.audio.play("parry_std")
            game.effects.sparks(arrow.x, arrow.y, gold=perfect, count=14)
            return "reflect"
        if phase == "guard":
            arrow.alive = False
            return self._guard_block(arrow.x, arrow.damage, arrow=True)
        arrow.alive = False
        player.take_damage(arrow.damage, source_x=arrow.x - arrow.facing * 24, knockback=True)
        return "hit"

    # ---- player attack against enemies / objects --------------------------
    def _player_hitbox(self, atk):
        p = self.game.player
        reach = float(atk.defn.get("range", 50))
        if p.facing > 0:
            left = p.x - 4
        else:
            left = p.x - reach - 4
        top = p.y - 56
        return pygame.Rect(int(left), int(top), int(reach + 8), 60)

    def player_attack_tick(self, atk) -> None:
        game = self.game
        p = game.player
        rect = self._player_hitbox(atk)
        kind = atk.kind
        for enemy in game.enemies:
            if not enemy.alive or enemy.vanishing:
                continue
            if id(enemy) in atk.hit_ids:
                continue
            if rect.colliderect(enemy.hurt_rect().inflate(4, 4)):
                atk.hit_ids.add(id(enemy))
                self.damage_enemy(enemy, kind, float(atk.defn.get("damage", 1)), atk_name=atk.defn.get("name", kind))
        for obj in list(game.blockers):
            if id(obj) in atk.hit_ids or not getattr(obj, "alive", True):
                continue
            if rect.colliderect(obj.hit_rect()):
                atk.hit_ids.add(id(obj))
                obj.on_player_attack(kind, game)
        for ch in game.chandeliers:
            if id(ch) in atk.hit_ids or ch.state != "hanging":
                continue
            if rect.colliderect(ch.rope_rect()):
                atk.hit_ids.add(id(ch))
                ch.cut(game)

    def damage_enemy(self, enemy, kind: str, base_damage: float, attacker_x: float | None = None,
                     attack_dir: int | None = None, allow_backstab: bool = True,
                     atk_name: str = "", atk: dict | None = None) -> str:
        game = self.game
        p = game.player
        if not enemy.alive:
            return "dead"
        if enemy.immune:
            game.add_float(enemy.x, enemy.y - 62, "IMMUNE", (190, 180, 220))
            return "immune"
        if attacker_x is None:
            attacker_x = p.x
        if attack_dir is None:
            attack_dir = 1 if enemy.x >= attacker_x else -1
        if atk is None:
            atk = p.attack.defn if p.attack.active else {}
        front = enemy.facing == -attack_dir

        # Stealth backstab: crouched or in shadow, behind an IDLE/PATROL enemy.
        backstab = False
        if allow_backstab and kind in ("light", "heavy") and stealth_combat.can_backstab(enemy, p, game):
            backstab = True

        # Shield-bearers (and the Warden) block frontal light attacks and arrows.
        if not backstab and enemy.blocks_frontal and not enemy.guard_broken and front and kind in ("light", "arrow"):
            self._shield_block(enemy, kind)
            return "blocked"

        damage = int(round(base_damage))
        if backstab:
            damage = stealth_combat.backstab_damage(game, int(self.cfg["backstab_damage"]))
        enemy.hp = max(0, enemy.hp - damage)
        enemy.hurt_flash = 8
        hit_x, hit_y = enemy.x, enemy.y - enemy.h - 24 if enemy.h > 44 else enemy.y - 30
        if kind == "riposte":
            game.feel.request_hitstop(int(atk.get("hitstop", 8)))
            game.effects.sparks(hit_x, hit_y, gold=True, count=22)
            game.audio.play("riposte")
            game.add_float(enemy.x, enemy.y - enemy.h - 18, f"-{damage}", (255, 232, 150))
        elif backstab:
            game.feel.request_hitstop(6)
            game.effects.sparks(hit_x, hit_y, gold=True, count=16)
            game.audio.play("backstab")
            game.add_float(enemy.x, enemy.y - enemy.h - 18, f"BACKSTAB -{damage}", (255, 220, 120))
        else:
            stop = int(atk.get("hitstop", self.cfg["heavy_hitstop"] if kind == "heavy" else self.cfg["normal_hitstop"])) if atk else 4
            game.feel.request_hitstop(stop)
            game.effects.sparks(hit_x, hit_y, gold=False, count=10 if kind != "heavy" else 15)
            game.audio.play("hit")
            color = (255, 235, 180) if kind != "arrow" else (190, 235, 255)
            game.add_float(enemy.x, enemy.y - enemy.h - 14, f"-{damage}", color)
        game.camera.add_trauma(0.10 if kind in ("light", "arrow") else 0.18)

        if backstab:
            game.on_backstab(enemy)
        if enemy.hp <= 0:
            enemy.die(game, kind)
            return "killed"

        if enemy.is_boss:
            if enemy.blocks_frontal and kind == "heavy" and front:
                enemy.stun(int(self.cfg["heavy_guard_stagger"]), False, game, guard_break=True)
                game.add_float(enemy.x, enemy.y - enemy.h - 26, "GUARD BROKEN", (255, 170, 110))
                return "guard_break"
            return "hit"
        if enemy.blocks_frontal and kind == "heavy" and front:
            enemy.stun(int(self.cfg["heavy_guard_stagger"]), False, game, guard_break=True)
            game.add_float(enemy.x, enemy.y - enemy.h - 24, "GUARD BROKEN", (255, 170, 110))
            return "guard_break"
        stagger = {"light": 10, "heavy": 18, "jump": 12, "riposte": 16, "arrow": 12}.get(kind, 10)
        enemy.take_hurt(stagger, game)
        return "hit"

    def _shield_block(self, enemy, kind: str) -> None:
        game = self.game
        fx = enemy.x + enemy.facing * 20
        game.effects.sparks(fx, enemy.y - 30, gold=False, count=7)
        game.audio.play("block")
        game.camera.add_trauma(0.06)
        game.add_float(fx, enemy.y - enemy.h - 12, "BLOCKED", (190, 195, 210))

    # ---- hazard area damage ------------------------------------------------
    def hazard_aoe(self, x: float, half_width: float, damage: int) -> None:
        game = self.game
        for enemy in list(game.enemies):
            if not enemy.alive or enemy.vanishing:
                continue
            if abs(enemy.x - x) <= half_width:
                self.damage_enemy(enemy, "hazard", damage, attacker_x=x, allow_backstab=False)
