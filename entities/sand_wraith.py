"""Sand Wraith: fast ambusher that vanishes for 18 frames and reappears behind the player."""
from __future__ import annotations

from .enemy import Enemy


class SandWraith(Enemy):
    type_id = "sand_wraith"
    default_facing = 1

    def __init__(self, game, cfg, x, y, facing=None, opts=None):
        super().__init__(game, "sand_wraith", cfg, x, y, facing, opts)
        self.w = 24.0
        self.h = 44.0
        self.preferred_stop = 52.0
        self.teleport_cd = 35
        self.pending_tp: tuple[float, float] | None = None

    def choose_attack(self, game):
        dist = abs(game.player.x - self.x)
        if abs(game.player.y - self.y) > 78:
            return None
        if dist <= 92:
            return "shadow_dash_slash", self.cfg["attacks"]["shadow_dash_slash"]
        return None

    def pre_approach(self, game) -> bool:
        if self.teleport_cd > 0:
            return False
        p = game.player
        if abs(p.x - self.x) <= 74:
            return False
        tx = p.x - p.facing * 48.0
        if self.bounds is not None:
            lo, hi = self.bounds
            tx = max(lo + 22, min(hi - 22, tx))
        sy = game.level.surface_below(tx, p.y + 4.0)
        if sy is None or abs(sy - p.y) > 6.0:
            tx = p.x + p.facing * 48.0
            sy = game.level.surface_below(tx, p.y + 4.0)
        if sy is None or abs(sy - p.y) > 6.0:
            self.teleport_cd = 90
            return False
        if game.level.rect_hits_solid(tx - 12, sy - 44, 24, 44):
            self.teleport_cd = 90
            return False
        self.pending_tp = (tx, sy)
        self.vanishing = True
        self.vanish_timer = int(self.cfg.get("teleport_frames", 18))
        self.vx = 0.0
        game.effects.sand(self.x, self.y - 22, 18, (150, 120, 185))
        game.audio.play("teleport")
        return True

    def finish_teleport(self, game) -> None:
        self.vanishing = False
        self.teleport_cd = int(self.cfg.get("teleport_cooldown", 300))
        if self.pending_tp is None:
            return
        tx, sy = self.pending_tp
        self.x, self.y = tx, sy
        self.vy = 0.0
        self.on_ground = True
        self.facing = 1 if game.player.x >= self.x else -1
        game.effects.sand(self.x, self.y - 22, 20, (170, 135, 205))
        game.audio.play("teleport")
        self.begin_attack("shadow_dash_slash", self.cfg["attacks"]["shadow_dash_slash"], game)

    def attack_cadence(self) -> int:
        return 26
