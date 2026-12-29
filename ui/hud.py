"""HUD: HP pips, stamina bar, shards, seals, boss HP bar, speedrun timer and prompts."""
from __future__ import annotations

import math

import pygame

from world.renderer import glow


class HUD:
    def __init__(self, fonts) -> None:
        self.fonts = fonts
        self.bar = self._make_bar()

    def _make_bar(self) -> pygame.Surface:
        s = pygame.Surface((960, 86), pygame.SRCALPHA)
        for y in range(58):
            a = int(168 - y * 1.8)
            pygame.draw.line(s, (10, 8, 18, max(0, a)), (0, y), (960, y))
        for y in range(58, 86):
            t = (y - 58) / 28.0
            pygame.draw.line(s, (10, 8, 18, int(40 * (1.0 - t))), (0, y), (960, y))
        pygame.draw.line(s, (196, 160, 96, 90), (16, 58), (944, 58), 1)
        # separators
        for x in (252, 426, 806, 892):
            pygame.draw.line(s, (196, 160, 96, 70), (x, 12), (x, 48), 1)
        return s

    def _pip(self, surface, cx: int, cy: int, full: bool) -> None:
        r = 6.5
        pts = [(cx, cy - r), (cx + r * 0.82, cy - r * 0.22), (cx + r * 0.55, cy + r * 0.62), (cx, cy + r),
               (cx - r * 0.55, cy + r * 0.62), (cx - r * 0.82, cy - r * 0.22)]
        pygame.draw.polygon(surface, (16, 10, 20), [(x, y) for x, y in pts])
        if full:
            inner = [(cx, cy - r + 2.0), (cx + r * 0.82 - 2.0, cy - r * 0.22), (cx + r * 0.55 - 1.5, cy + r * 0.62),
                     (cx, cy + r - 2.0), (cx - r * 0.55 + 1.5, cy + r * 0.62), (cx - r * 0.82 + 2.0, cy - r * 0.22)]
            pygame.draw.polygon(surface, (210, 58, 68), inner)
            pygame.draw.polygon(surface, (255, 142, 128), [(cx - 2.5, cy - 3.0), (cx + 0.5, cy - 3.4), (cx - 1.5, cy - 0.2)])
        else:
            pygame.draw.polygon(surface, (54, 40, 54), [(cx, cy - r + 2.5), (cx + r * 0.6, cy - r * 0.1), (cx, cy + r - 2.5), (cx - r * 0.6, cy - r * 0.1)])

    def draw(self, game, surface: pygame.Surface, prompt: str | None = None) -> None:
        f = self.fonts
        p = game.player
        surface.blit(self.bar, (0, 0))
        # HP pips
        for i in range(p.health.max_hp):
            self._pip(surface, 26 + i * 15, 24, i < p.health.hp)
        if p.god_mode:
            f.draw(surface, "GOD", "tiny", (255, 230, 140), midleft=(20 + p.health.max_hp * 15 + 6, 24))
        # stamina bar
        bx, by, bw, bh = 20, 39, 190, 8
        pygame.draw.rect(surface, (10, 8, 16), (bx - 2, by - 2, bw + 4, bh + 4), border_radius=4)
        pygame.draw.rect(surface, (34, 30, 46), (bx, by, bw, bh), border_radius=3)
        frac = max(0.0, min(1.0, p.stamina.value / p.stamina.maximum))
        if frac > 0.0:
            col = (86, 200, 172) if frac > 0.3 else (224, 150, 76)
            if p.stamina.fast_timer > 0:
                col = (160, 230, 250)
            pygame.draw.rect(surface, col, (bx, by, max(2, int(bw * frac)), bh), border_radius=3)
            pygame.draw.rect(surface, (208, 246, 228), (bx + 1, by + 1, max(1, int(bw * frac) - 2), 2), border_radius=1)
        f.draw(surface, "STAMINA", "hud", (150, 160, 176), midleft=(bx + bw + 10, by + 4))
        if p.in_shadow():
            f.draw(surface, "IN SHADOW", "hud", (190, 160, 250), midleft=(20, 68))

        # stage title + timer
        title = f"STAGE {game.stage}  ·  {game.level.name.upper()}"
        f.draw(surface, title, "hud", (244, 226, 186), center=(528, 20))
        sub = game.difficulty["label"].upper()
        if game.config.get("_settings", {}).get("speedrun_timer"):
            sub += f"  ·  {self._fmt_time(game.stats.get('playtime', 0.0))}"
        if game.ng_plus:
            sub += "  ·  NG+"
        if game.boss_rush:
            sub = "BOSS RUSH  ·  " + self._fmt_time(game.rush_time)
        f.draw(surface, sub, "tiny", (166, 154, 176), center=(528, 38))

        # shards + seals (top-right)
        sx, sy = 826, 24
        pts = [(sx, sy - 8), (sx + 6, sy), (sx, sy + 8), (sx - 6, sy)]
        pygame.draw.polygon(surface, (30, 22, 18), [(sx, sy - 10), (sx + 8, sy), (sx, sy + 10), (sx - 8, sy)])
        pygame.draw.polygon(surface, (250, 204, 96), pts)
        pygame.draw.line(surface, (255, 248, 220), (sx, sy - 6), (sx, sy + 2), 1)
        f.draw(surface, str(game.slot["shards"]), "body_b", (250, 232, 190), midleft=(sx + 13, sy))
        seals_total = sum(1 for s in game.slot["seals"] if s)
        px, py = 914, 24
        r = 9
        pts = [(px, py - r), (px + r * 0.72, py), (px, py + r), (px - r * 0.72, py)]
        pygame.draw.polygon(surface, (40, 26, 20), [(px, py - r - 2), (px + r * 0.72 + 2, py), (px, py + r + 2), (px - r * 0.72 - 2, py)])
        pygame.draw.polygon(surface, (240, 190, 84), pts)
        pygame.draw.circle(surface, (120, 76, 36), (px, py), 3, 1)
        f.draw(surface, f"{seals_total}/15", "body_b", (250, 232, 190), midleft=(px + 13, py))

        # boss bar
        boss = game.boss
        if boss is not None and game.boss_active and boss.alive:
            bar = pygame.Rect(210, 500, 540, 18)
            f.draw(surface, boss.name.upper(), "h3", (248, 228, 184), center=(480, 482), shadow=True)
            pygame.draw.rect(surface, (14, 10, 20), bar.inflate(8, 8), border_radius=6)
            pygame.draw.rect(surface, (40, 30, 46), bar, border_radius=4)
            frac = max(0.0, boss.hp / max(1, boss.max_hp))
            col = (198, 62, 74) if not boss.final_boss else (168, 76, 208)
            if frac > 0:
                pygame.draw.rect(surface, col, (bar.x, bar.y, max(2, int(bar.w * frac)), bar.h), border_radius=4)
                pygame.draw.rect(surface, (255, 190, 170) if not boss.final_boss else (236, 180, 255),
                                 (bar.x + 2, bar.y + 2, max(1, int(bar.w * frac) - 4), 3), border_radius=2)
            for k in range(1, 6):
                tx = bar.x + int(bar.w * k / 6)
                pygame.draw.line(surface, (20, 14, 26), (tx, bar.y), (tx, bar.bottom), 1)
            if boss.final_boss:
                for cut in (1 / 3, 2 / 3):
                    tx = bar.x + int(bar.w * cut)
                    pygame.draw.line(surface, (250, 220, 150), (tx, bar.y - 3), (tx, bar.bottom + 3), 2)
            pygame.draw.rect(surface, (208, 170, 100), bar.inflate(4, 4), 1, border_radius=5)

        # riposte hint
        if p.riposte_timer > 0 and p.alive:
            pulse = 0.75 + 0.25 * math.sin(game.time * 18)
            f.draw(surface, "[K]  RIPOSTE", "h4", (255, int(214 * pulse) + 20, 120), center=(480, 452), shadow=True)

        # interaction prompt
        if prompt:
            py = 462 if (boss is not None and game.boss_active and boss.alive) else 486
            label = f"E   {prompt}"
            tw = f.width(label, "body_b")
            rect = pygame.Rect(0, 0, tw + 38, 30)
            rect.center = (480, py)
            pill = pygame.Surface(rect.size, pygame.SRCALPHA)
            pygame.draw.rect(pill, (16, 12, 26, 215), pill.get_rect(), border_radius=15)
            pygame.draw.rect(pill, (200, 162, 96, 210), pill.get_rect(), 1, border_radius=15)
            surface.blit(pill, rect.topleft)
            pygame.draw.rect(surface, (238, 214, 160), (rect.x + 9, rect.y + 5, 20, 20), border_radius=4)
            f.draw(surface, "E", "key", (36, 26, 30), center=(rect.x + 19, rect.y + 15))
            f.draw(surface, prompt, "body_b", (246, 236, 214), midleft=(rect.x + 36, rect.y + 15))

    @staticmethod
    def _fmt_time(seconds: float) -> str:
        seconds = max(0.0, float(seconds))
        m = int(seconds // 60)
        s = seconds - m * 60
        return f"{m:02d}:{s:05.2f}"
