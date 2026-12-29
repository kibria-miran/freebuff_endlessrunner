"""Final boss: The Grand Vizier (HP 18, three phases, Sand Surge transitions)."""
from __future__ import annotations

from .enemy import Enemy

SURGE_FRAMES = 45


class Vizier(Enemy):
    type_id = "vizier"
    default_facing = -1
    sprite_scale = 1.34

    def __init__(self, game, cfg, x, y, facing=None, opts=None):
        super().__init__(game, "vizier", cfg, x, y, facing, opts)
        self.w = 34.0
        self.h = 54.0
        self.preferred_stop = 50.0
        self.is_boss = True
        self.final_boss = True
        self.blocks_frontal = False
        self.phase = 1
        self.surging = False
        self.surge_timer = 0
        self.summon_cd = 0
        self.immune = False

    def tick_status(self, game, dt: float) -> None:
        if self.summon_cd > 0:
            self.summon_cd -= 1

    def update(self, game, dt: float) -> None:
        if self.alive:
            target = 3 if self.hp <= 6 else (2 if self.hp <= 12 else 1)
            if target > self.phase and not self.surging:
                self.phase = target
                self.begin_surge(game)
            if self.surging:
                self._update_surge(game)
                return
        super().update(game, dt)

    def begin_surge(self, game) -> None:
        self.surging = True
        self.immune = True
        self.surge_timer = 0
        self.attack = None
        self.combo_segs = []
        self.state = "approach"
        self.timer = 0
        self.vx = 0.0
        self.stunned_by_parry = False
        game.clear_sand_hands()
        game.add_float(self.x, self.y - 76, "SAND SURGE!", (235, 175, 255))
        game.effects.ring(self.x, self.y - 30, 190, (215, 150, 255))
        game.effects.sand(self.x, self.y - 30, 24, (200, 160, 225))
        game.audio.play("surge")
        game.camera.add_trauma(0.4)

    def _update_surge(self, game) -> None:
        self.surge_timer += 1
        self.vx = 0.0
        self.vy = 0.0
        center = game.arena_center_x or self.spawn_x
        p = game.player
        if p.alive and abs(p.x - center) > 2.0:
            delta = max(-1.1, min(1.1, (center - p.x) * 0.035))
            p.x += delta
        if self.surge_timer % 4 == 0:
            game.effects.sand(self.x + self.rng.uniform(-36, 36), self.y - self.rng.uniform(0, 60),
                              3, (205, 165, 235))
        if self.surge_timer >= SURGE_FRAMES:
            self.surging = False
            self.immune = False
            self.state = "approach"
            self.timer = 0
            self.cooldown = 22

    def choose_attack(self, game):
        p = game.player
        dist = abs(p.x - self.x)
        if abs(p.y - self.y) > 100:
            return None
        attacks = self.cfg["attacks"]
        max_hands = 4 if self.phase >= 3 else 3
        if self.phase >= 2 and self.summon_cd <= 0 and game.count_sand_hands() < max_hands:
            self.summon_cd = 250
            return "summon_sand_hands", attacks["summon_sand_hands"]
        if dist > 98:
            return None
        options: list[tuple[str, dict]] = []
        if dist <= 66:
            options.append(("royal_slash", attacks["royal_slash"]))
            options.append(("double_slash", attacks["double_slash"]))
        if dist <= 96:
            options.append(("royal_thrust", attacks["royal_thrust"]))
        if self.phase >= 3 and dist <= 82:
            options.append(("finisher_combo", attacks["finisher_combo"]))
            options.append(("finisher_combo", attacks["finisher_combo"]))
        if not options:
            return None
        return self.rng.choice(options)

    def on_active_start(self, game) -> None:
        if self.attack_key == "summon_sand_hands":
            max_hands = 4 if self.phase >= 3 else 3
            room = max(0, max_hands - game.count_sand_hands())
            n = min(room, self.rng.randint(2, 3))
            game.spawn_boss_sand_hands(n)
            game.camera.add_trauma(0.3)
            game.audio.play("sand_hand")

    def attack_cadence(self) -> int:
        if self.phase >= 3:
            return 22
        if self.phase == 2:
            return 36
        return 48
