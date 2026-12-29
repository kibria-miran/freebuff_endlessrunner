"""Layered parallax backgrounds, tile rendering, characters, hazards, VFX and debug overlays."""
from __future__ import annotations

import math
import random

import pygame

from .art import CharacterArt, PALETTES, radial_glow
from .hazards import Chandelier, Pendulum, SandHand

TILE = 32
VIEW_W, VIEW_H = 960, 540

THEMES = {
    "dungeon": dict(top=(8, 12, 28), bottom=(22, 52, 62), far=(18, 38, 54), mid=(26, 52, 64), near=(20, 42, 54),
                    solid=(62, 84, 90), solid_d=(38, 56, 64), solid_hi=(108, 138, 140), trim=(64, 100, 104),
                    plank=(112, 88, 68), accent=(255, 176, 96), glow=(255, 166, 86), kind="dungeon",
                    orb=(220, 232, 236), motes=(170, 220, 220)),
    "courtyard": dict(top=(22, 22, 58), bottom=(168, 96, 86), far=(54, 40, 84), mid=(80, 54, 96), near=(70, 48, 82),
                      solid=(164, 132, 102), solid_d=(106, 84, 70), solid_hi=(212, 180, 140), trim=(126, 100, 80),
                      plank=(142, 102, 68), accent=(255, 206, 124), glow=(255, 186, 110), kind="courtyard",
                      orb=(255, 214, 150), motes=(255, 220, 170)),
    "cloister": dict(top=(10, 14, 36), bottom=(48, 62, 92), far=(28, 40, 64), mid=(40, 56, 82), near=(34, 48, 72),
                     solid=(88, 100, 114), solid_d=(54, 66, 82), solid_hi=(138, 150, 164), trim=(74, 90, 108),
                     plank=(118, 100, 82), accent=(154, 202, 255), glow=(140, 190, 255), kind="cloister",
                     orb=(214, 226, 244), motes=(190, 215, 250)),
    "archives": dict(top=(26, 16, 20), bottom=(92, 56, 42), far=(56, 36, 34), mid=(82, 52, 40), near=(72, 46, 38),
                     solid=(124, 90, 66), solid_d=(82, 58, 46), solid_hi=(180, 138, 98), trim=(152, 106, 64),
                     plank=(156, 112, 72), accent=(255, 202, 112), glow=(255, 178, 88), kind="archives",
                     orb=(255, 210, 140), motes=(255, 212, 150)),
    "sanctum": dict(top=(12, 8, 32), bottom=(62, 28, 84), far=(40, 22, 70), mid=(64, 36, 98), near=(52, 30, 84),
                    solid=(104, 86, 134), solid_d=(70, 56, 100), solid_hi=(168, 146, 200), trim=(218, 172, 92),
                    plank=(190, 148, 88), accent=(246, 164, 255), glow=(226, 146, 255), kind="sanctum",
                    orb=(250, 200, 255), motes=(236, 190, 255)),
}

_ART = CharacterArt()
_BG_CACHE: dict[str, dict] = {}
_TILE_CACHE: dict[str, dict] = {}
_VIGNETTE = None
_GLOW_CACHE: dict[tuple, pygame.Surface] = {}


def glow(radius: int, color, strength: int = 120) -> pygame.Surface:
    key = (int(radius), tuple(color), int(strength))
    surf = _GLOW_CACHE.get(key)
    if surf is None:
        surf = radial_glow(radius, color, strength)
        _GLOW_CACHE[key] = surf
    return surf


def _lerp(a, b, t):
    return int(round(a + (b - a) * t))


def _make_vignette() -> pygame.Surface:
    global _VIGNETTE
    if _VIGNETTE is not None:
        return _VIGNETTE
    small = pygame.Surface((48, 27), pygame.SRCALPHA)
    for y in range(27):
        for x in range(48):
            nx = (x - 23.5) / 24.0
            ny = (y - 13.0) / 13.5
            d = math.sqrt(nx * nx * 0.85 + ny * ny)
            a = max(0.0, (d - 0.55) / 0.75)
            small.set_at((x, y), (4, 3, 10, int(min(1.0, a * a) * 165)))
    _VIGNETTE = pygame.transform.smoothscale(small, (VIEW_W, VIEW_H))
    return _VIGNETTE


def _build_strip(width: int, kind: str, rng: random.Random, palette: tuple, layer: str) -> pygame.Surface:
    surf = pygame.Surface((width, VIEW_H), pygame.SRCALPHA)
    c_dark = tuple(max(0, v - 10) for v in palette)
    c_light = tuple(min(255, v + 12) for v in palette)
    if layer == "far":
        base_y = 400
        if kind == "dungeon":
            for x in range(-120, width + 240, 240):
                pygame.draw.rect(surf, palette, (x, 300, 150, VIEW_H), border_radius=10)
                pygame.draw.polygon(surf, c_dark, [(x + 10, 330), (x + 75, 262 + rng.randint(-14, 12)), (x + 140, 330)])
                pygame.draw.rect(surf, c_dark, (x + 58, 360, 36, 130), border_radius=16)
                pygame.draw.rect(surf, palette, (x + 180, 380, 60, VIEW_H))
                pygame.draw.circle(surf, c_dark, (x + 120, 392), 9)
        elif kind == "courtyard":
            for x in range(-100, width + 300, 360):
                tw = 74 if rng.random() < 0.6 else 96
                th = 160 + rng.randint(0, 90)
                pygame.draw.rect(surf, palette, (x, VIEW_H - 90 - th, tw, th + 90))
                pygame.draw.circle(surf, c_dark, (x + tw / 2, VIEW_H - 90 - th), tw * 0.52)
                pygame.draw.polygon(surf, palette, [(x + tw / 2 - 5, VIEW_H - 100 - th), (x + tw / 2, VIEW_H - 160 - th), (x + tw / 2 + 5, VIEW_H - 100 - th)])
                pygame.draw.rect(surf, palette, (x + tw + 30, VIEW_H - 150 - th * 0.5, 26, th * 0.5 + 150))
                pygame.draw.circle(surf, c_dark, (x + tw + 43, VIEW_H - 150 - th * 0.5), 17)
                for wy in range(3):
                    wx = x + tw / 2 - 6 + (wy % 2) * 14 - 7
                    wyy = VIEW_H - 92 - th + 38 + wy * 46
                    if 0 < wyy < VIEW_H:
                        pygame.draw.rect(surf, c_light, (wx, wyy, 7, 16), border_radius=3)
        elif kind == "cloister":
            for x in range(-140, width + 300, 320):
                th = 230 + rng.randint(0, 90)
                top = VIEW_H - th
                pygame.draw.rect(surf, palette, (x, top + 40, 96, th))
                pygame.draw.polygon(surf, palette, [(x - 6, top + 44), (x + 48, top - 50 - rng.randint(0, 30)), (x + 102, top + 44)])
                for wx in (x + 20, x + 58):
                    pygame.draw.rect(surf, c_dark, (wx, top + 86, 18, 56), border_radius=9)
                for x2 in range(x + 130, x + 300, 90):
                    pygame.draw.rect(surf, palette, (x2, VIEW_H - 190 - rng.randint(0, 40), 54, 240), border_radius=26)
        elif kind == "archives":
            for x in range(-80, width + 240, 280):
                h = 250 + rng.randint(0, 50)
                top = VIEW_H - h
                pygame.draw.rect(surf, palette, (x, top, 230, h + 20), border_radius=8)
                for shelf in range(5):
                    sy = top + 40 + shelf * 40
                    pygame.draw.rect(surf, c_dark, (x + 18, sy, 194, 6))
                    for b in range(12):
                        bh = rng.randint(14, 28)
                        pygame.draw.rect(surf, c_light if (b + shelf) % 3 == 0 else c_dark,
                                         (x + 22 + b * 15, sy - bh, 10, bh), border_radius=2)
                pygame.draw.rect(surf, c_dark, (x + 88, top - 70, 54, 74), border_radius=27)
                pygame.draw.rect(surf, c_light, (x + 98, top - 56, 34, 48), border_radius=17)
        else:  # sanctum
            cx = width // 2
            pygame.draw.circle(surf, palette, (cx, 300), 190)
            pygame.draw.circle(surf, c_dark, (cx, 300), 168)
            pygame.draw.circle(surf, c_light, (cx, 300), 146, width=4)
            for k in range(12):
                a = k * math.tau / 12
                px, py = cx + math.cos(a) * 200, 300 + math.sin(a) * 200
                pygame.draw.circle(surf, palette, (int(px), int(py)), 14)
            for x in range(-100, width + 300, 420):
                pygame.draw.rect(surf, palette, (x, 190, 70, VIEW_H))
                pygame.draw.polygon(surf, c_dark, [(x + 8, 200), (x + 35, 120), (x + 62, 200)])
                pygame.draw.rect(surf, palette, (x + 120, 250, 56, VIEW_H), border_radius=26)
            for hsx in (cx - 320, cx + 300):
                pygame.draw.polygon(surf, c_dark, [(hsx, 300), (hsx + 90, 300), (hsx + 45, 380)])
                pygame.draw.polygon(surf, c_dark, [(hsx, 460), (hsx + 90, 460), (hsx + 45, 380)])
                pygame.draw.rect(surf, palette, (hsx - 12, 286, 114, 14), border_radius=6)
                pygame.draw.rect(surf, palette, (hsx - 12, 460, 114, 14), border_radius=6)
        pygame.draw.rect(surf, palette, (0, VIEW_H - 70, width, 70))
    elif layer == "mid":
        for x in range(-120, width + 320, 300):
            wcol = 56 + rng.randint(0, 18)
            top = 150 + rng.randint(0, 60)
            pygame.draw.rect(surf, palette, (x, top, wcol, VIEW_H - top + 20))
            pygame.draw.rect(surf, c_dark, (x + wcol, top, 12, VIEW_H - top + 20))
            pygame.draw.rect(surf, c_light, (x - 12, top, wcol + 24, 16), border_radius=4)
            pygame.draw.rect(surf, c_dark, (x - 6, VIEW_H - 36, wcol + 12, 36), border_radius=5)
            # arch / chain detail
            ax = x + wcol + 60
            pygame.draw.arc(surf, c_dark, (ax, top + 40, 170, 210), math.pi, math.tau, 14)
            if rng.random() < 0.7:
                gx, gy = x + wcol // 2, top + 70
                pygame.draw.circle(surf, c_light, (gx, gy), 16)
                pygame.draw.circle(surf, palette, (gx, gy), 11)
            if rng.random() < 0.55:
                bx = x + wcol + 96
                pygame.draw.rect(surf, c_dark, (bx, top + 26, 34, 110), border_radius=4)
                pygame.draw.polygon(surf, c_light, [(bx, top + 136), (bx + 17, top + 152), (bx + 34, top + 136)])
    else:  # near (1.0x)
        for x in range(-160, width + 420, 420):
            top = 60 + rng.randint(0, 40)
            pygame.draw.rect(surf, palette, (x, top, 84, VIEW_H - top + 20), border_radius=8)
            pygame.draw.rect(surf, c_dark, (x + 70, top, 14, VIEW_H - top + 20))
            pygame.draw.rect(surf, c_light, (x - 10, top, 104, 16), border_radius=6)
            pygame.draw.arc(surf, c_dark, (x + 90, top + 120, 250, 280), math.pi, math.tau, 16)
            for k in range(3):
                cx = x + 22 + rng.randint(0, 36)
                cy = top + 90 + k * 90
                pygame.draw.circle(surf, c_light, (cx, cy), 5)
    return surf


def build_backgrounds(theme_key: str) -> dict:
    if theme_key in _BG_CACHE:
        return _BG_CACHE[theme_key]
    th = THEMES.get(theme_key, THEMES["dungeon"])
    kind = th["kind"]
    rng = random.Random(500 + sum(ord(c) for c in theme_key))
    sky = pygame.Surface((VIEW_W, VIEW_H))
    top, bot = th["top"], th["bottom"]
    for y in range(VIEW_H):
        t = y / (VIEW_H - 1)
        col = (_lerp(top[0], bot[0], t), _lerp(top[1], bot[1], t), _lerp(top[2], bot[2], t))
        pygame.draw.line(sky, col, (0, y), (VIEW_W, y))
    # stars
    for _ in range(90):
        x, y = rng.randint(0, VIEW_W - 1), rng.randint(0, 250)
        b = rng.randint(110, 220)
        r = 1 if rng.random() < 0.8 else 2
        pygame.draw.circle(sky, (b, b, min(255, b + 20)), (x, y), r)
    # moon / sun / orb
    if kind == "courtyard":
        orb_pos, orb_r = (716, 148), 44
    elif kind == "cloister":
        orb_pos, orb_r = (214, 92), 36
    elif kind == "archives":
        orb_pos, orb_r = (480, 96), 30
    elif kind == "sanctum":
        orb_pos, orb_r = (480, 110), 38
    else:
        orb_pos, orb_r = (764, 96), 34
    for i in range(4):
        g = glow(orb_r + 54 - i * 8, th["glow"], 28)
        sky.blit(g, (orb_pos[0] - g.get_width() // 2, orb_pos[1] - g.get_height() // 2))
    pygame.draw.circle(sky, th["orb"], orb_pos, orb_r)
    pygame.draw.circle(sky, tuple(min(255, c + 24) for c in th["orb"]), (orb_pos[0] - orb_r // 4, orb_pos[1] - orb_r // 4), orb_r // 3)
    if kind == "courtyard":
        for i in range(5):
            cx, cy = 120 + i * 190 + rng.randint(-30, 30), 210 + rng.randint(-26, 30)
            col = tuple(min(255, c + 44) for c in bot)
            for k in range(4):
                pygame.draw.ellipse(sky, col, (cx - 78 + k * 24, cy - 16 + (k % 2) * 6, 96, 28))
            pygame.draw.rect(sky, col, (cx - 60, cy, 130, 16), border_radius=8)
    if kind == "archives":
        for lx, ly in ((180, 150), (780, 176)):
            pygame.draw.line(sky, (30, 20, 22), (lx, 0), (lx, ly - 18), 3)
            pygame.draw.circle(sky, th["glow"], (lx, ly), 10)
            g = glow(40, th["glow"], 70)
            sky.blit(g, (lx - g.get_width() // 2, ly - g.get_height() // 2))
    far = _build_strip(1920, kind, rng, th["far"], "far")
    mid = _build_strip(1600, kind, rng, th["mid"], "mid")
    near = _build_strip(1440, kind, rng, th["near"], "near")
    near.set_alpha(150)
    bg = {"sky": sky, "far": far, "mid": mid, "near": near, "theme": th}
    _BG_CACHE[theme_key] = bg
    return bg


def build_tiles(theme_key: str) -> dict:
    if theme_key in _TILE_CACHE:
        return _TILE_CACHE[theme_key]
    th = THEMES.get(theme_key, THEMES["dungeon"])
    rng = random.Random(99 + len(theme_key))
    solid, solid_d, hi, trim = th["solid"], th["solid_d"], th["solid_hi"], th["trim"]

    def bricks(base, top=False):
        s = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
        s.fill(base)
        for y in (10, 21):
            pygame.draw.line(s, solid_d, (0, y), (TILE, y), 1)
        off = 16
        for y in (0, 11, 22):
            pygame.draw.line(s, solid_d, (off, y), (off, y + 10), 1)
            off = 0 if off else 16
        for _ in range(7):
            x, y = rng.randint(2, 29), rng.randint(3, 29)
            pygame.draw.rect(s, solid_d, (x, y, rng.randint(1, 3), 1))
        for _ in range(3):
            x, y = rng.randint(2, 27), rng.randint(4, 28)
            pygame.draw.rect(s, tuple(min(255, c + 14) for c in base), (x, y, 2, 1))
        if top:
            pygame.draw.rect(s, hi, (0, 0, TILE, 3))
            pygame.draw.rect(s, trim, (0, 3, TILE, 3))
            pygame.draw.rect(s, tuple(min(255, c + 26) for c in hi), (2, 0, 8, 1))
        return s

    t_solid_top = bricks(solid, True)
    t_solid_fill = bricks(solid_d, False)

    def beam(crumble=False):
        s = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
        plank = th["plank"]
        pygame.draw.rect(s, (0, 0, 0, 60), (0, 7, TILE, 5))
        pygame.draw.rect(s, plank, (0, 0, TILE, 9))
        pygame.draw.line(s, tuple(min(255, c + 34) for c in plank), (0, 1), (TILE, 1), 2)
        pygame.draw.line(s, tuple(max(0, c - 46) for c in plank), (0, 8), (TILE, 8), 2)
        pygame.draw.line(s, tuple(max(0, c - 30) for c in plank), (11, 2), (11, 8), 1)
        pygame.draw.line(s, tuple(max(0, c - 30) for c in plank), (22, 2), (22, 8), 1)
        pygame.draw.rect(s, trim, (2, 9, 5, 5), border_radius=1)
        pygame.draw.rect(s, trim, (25, 9, 5, 5), border_radius=1)
        if crumble:
            dc = (30, 22, 26)
            pygame.draw.lines(s, dc, False, [(6, 1), (10, 4), (8, 7), (13, 8)], 1)
            pygame.draw.lines(s, dc, False, [(19, 0), (17, 3), (22, 5), (20, 8)], 1)
        return s

    t_oneway = beam(False)
    t_crumble = beam(True)

    s = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
    rail = (150, 124, 92)
    dark = (74, 56, 44)
    for x in (8, 22):
        pygame.draw.rect(s, dark, (x - 2, 0, 6, TILE), border_radius=2)
        pygame.draw.rect(s, rail, (x - 1, 0, 3, TILE), border_radius=1)
    for y in (4, 14, 24):
        pygame.draw.rect(s, dark, (5, y - 1, 22, 5), border_radius=2)
        pygame.draw.rect(s, rail, (6, y, 20, 2), border_radius=1)
    t_ladder = s

    def spikes(dark_bg: bool):
        s = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
        if dark_bg:
            s.fill((10, 10, 22, 235))
            pygame.draw.rect(s, (24, 22, 42), (0, 0, TILE, 5))
        else:
            pygame.draw.rect(s, (18, 14, 24, 150), (0, TILE - 5, TILE, 5))
        for i in range(3):
            x = 1 + i * 10.5
            base_y = TILE - (5 if dark_bg else 1)
            tip = (x + 5, 8 if dark_bg else 10)
            pts = [(x, base_y), tip, (x + 10, base_y)]
            pygame.draw.polygon(s, (96, 104, 122), pts)
            pygame.draw.polygon(s, (196, 204, 220), [(x + 3, base_y), tip, (x + 6, base_y)])
            pygame.draw.lines(s, (22, 20, 30), True, pts, 1)
        if not dark_bg:
            pygame.draw.rect(s, (54, 44, 50), (0, TILE - 5, TILE, 5))
        return s

    t_spikes_ground = spikes(False)
    t_spikes_trench = spikes(True)
    cache = {"theme": th, "solid_top": t_solid_top, "solid_fill": t_solid_fill, "oneway": t_oneway,
             "crumble": t_crumble, "ladder": t_ladder, "spikes_ground": t_spikes_ground,
             "spikes_trench": t_spikes_trench}
    _TILE_CACHE[theme_key] = cache
    return cache


class WorldRenderer:
    def __init__(self, stage: int, level, config: dict, fonts) -> None:
        self.stage = stage
        self.level = level
        self.config = config
        self.fonts = fonts
        self.theme_key = level.theme if level.theme in THEMES else "dungeon"
        self.bg = build_backgrounds(self.theme_key)
        self.theme = self.bg["theme"]
        self.tiles = build_tiles(self.theme_key)
        self.vignette = _make_vignette()
        self.shadow_surfs: list[tuple[pygame.Surface, tuple]] = []
        for (sx, sy, sw, sh) in level.shadows:
            s = pygame.Surface((int(sw), int(sh)), pygame.SRCALPHA)
            s.fill((18, 12, 38, 96))
            pygame.draw.rect(s, (86, 60, 140, 110), (0, 0, int(sw), 3))
            pygame.draw.rect(s, (86, 60, 140, 80), (0, int(sh) - 3, int(sw), 3))
            for i in range(int(sw // 22)):
                gx = 10 + i * 22
                pygame.draw.circle(s, (150, 120, 210, 80), (gx, int(sh * 0.45)), 2)
            self.shadow_surfs.append((s, (sx, sy)))
        self._font_tiny = fonts

    # ---- background --------------------------------------------------------
    def _draw_background(self, surface: pygame.Surface, cam_x: float) -> None:
        bg = self.bg
        surface.blit(bg["sky"], (0, 0))
        for key, factor, yoff in (("far", 0.15, 0), ("mid", 0.40, 0), ("near", 1.0, 0)):
            strip = bg[key]
            sw = strip.get_width()
            off = int(-(cam_x * factor)) % sw
            x = -off
            while x < VIEW_W:
                surface.blit(strip, (x, yoff))
                x += sw
        # ambient motes
        th = self.theme
        for i in range(26):
            px = (i * 173.0 + cam_x * (0.35 + (i % 5) * 0.06)) % (VIEW_W + 40) - 20
            py = (i * 97.0 + math.sin((cam_x + i * 31) * 0.004) * 38 + 60) % (VIEW_H - 30) + 10
            a = 3 + (i % 3)
            r = 1 + (i % 3 == 0)
            pygame.draw.circle(surface, tuple(c // 2 for c in th["motes"]), (int(px), int(py)), r, 0)

    # ---- helpers -----------------------------------------------------------
    def _draw_glow(self, surface, cx: float, cy: float, radius: int, color, strength: int = 90) -> None:
        g = glow(radius, color, strength)
        surface.blit(g, (int(cx - radius), int(cy - radius)))

    # ---- tiles + shadows ---------------------------------------------------
    def _draw_tiles(self, surface: pygame.Surface, ox: float, oy: float, game) -> None:
        level = self.level
        cam_x = game.camera.x
        c0 = max(0, int((cam_x - 40) // TILE))
        c1 = min(level.width - 1, int((cam_x + VIEW_W + 40) // TILE))
        tiles = self.tiles
        t_spikes_g = tiles["spikes_ground"]
        t_spikes_t = tiles["spikes_trench"]
        cr_state = level.crumble
        for c in range(c0, c1 + 1):
            sx = c * TILE + ox
            for r in range(level.height):
                ch = level.grid[r][c]
                if ch == "." or ch == "S" or ch == "L":
                    continue
                sy = r * TILE + oy
                if sy > VIEW_H + 40 or sy < -40:
                    continue
                if ch == "#":
                    # fallback tiles under a row of '#' are fill, otherwise top when air above
                    above = level.grid[r - 1][c] if r > 0 else "."
                    if above in (".", "S", "-", "~", "H", "L", "^"):
                        surface.blit(tiles["solid_top"], (sx, sy))
                    else:
                        surface.blit(tiles["solid_fill"], (sx, sy))
                elif ch == "-":
                    surface.blit(tiles["oneway"], (sx, sy))
                elif ch == "~":
                    st = cr_state.get((c, r))
                    if st is not None and st["active"]:
                        shake = 0
                        if st["shake"]:
                            shake = int(math.sin(game.frame * 2.2 + c * 1.7 + r) * 2.4)
                        surface.blit(tiles["crumble"], (sx + shake, sy))
                elif ch == "H":
                    surface.blit(tiles["ladder"], (sx, sy))
                elif ch == "^":
                    below = level.tile_char(c, r + 1)
                    trench = below != "#" and r >= level.height - 3
                    if trench:
                        surface.blit(t_spikes_t, (sx, sy))
                        surface.blit(t_spikes_t, (sx, sy))
                    else:
                        surface.blit(t_spikes_g, (sx, sy))

    def _draw_shadows(self, surface, ox: float, oy: float) -> None:
        for s, (x, y) in self.shadow_surfs:
            if x + s.get_width() + ox < 0 or x + ox > VIEW_W:
                continue
            surface.blit(s, (x + ox, y + oy))

    # ---- player sprite selection ------------------------------------------
    def _player_frame(self, game) -> tuple[str, int, pygame.Surface]:
        p = game.player
        t = p.anim_clock
        if p.state == "dead":
            anim, idx = "dead", min(5, int(p.death_timer / 0.6 * 6))
        elif p.state == "stunned":
            anim, idx = "stunned", int(t * 8) % 3
        elif p.state == "roll":
            anim, idx = "roll", min(5, int(p.roll_frame / max(1, self.config["player"]["roll_frames"]) * 6))
        elif p.state == "attack" and p.attack.active:
            atk = p.attack
            prog = max(0.0, min(0.999, (atk.frame - 1) / max(1, atk.total)))
            if atk.kind == "light":
                anim, n = f"attack_{atk.chain_step + 1}", 5
            elif atk.kind in ("heavy", "riposte"):
                anim, n = "heavy", 7
            else:
                anim, n = "attack_2", 5
            idx = min(n - 1, int(prog * n))
        elif p.ladder is not None:
            anim, idx = "ladder", int(t * 10) % 4
        elif not p.on_ground:
            if p.vy < 0:
                anim, idx = "jump", int(abs(p.vy) / 420.0) % 2
            else:
                anim, idx = "fall", int(abs(p.vy) / 520.0) % 2
        elif p.parry.active:
            phase = p.parry.phase(p)
            anim = "parry"
            idx = 0 if phase == "perfect" else (1 + int(t * 12) % 2 if phase == "standard" else 3)
        elif p.crouching:
            anim, idx = "crouch", int(t * 4) % 2
        elif abs(p.vx) > 20:
            anim, idx = "run", int(t * 13) % 8
        else:
            anim, idx = "idle", int(t * 8) % 4
        surf = _ART.frame("player", anim, idx, p.facing, 1.0)
        return anim, idx, surf

    def _draw_slash(self, surface, game, ox, oy) -> None:
        p = game.player
        if p.state != "attack" or not p.attack.active or not p.attack.is_active_frame():
            return
        atk = p.attack
        prog = (atk.frame - atk.startup) / max(1, atk.active_frames)
        kind = atk.kind
        if kind in ("heavy", "riposte"):
            colors = [(255, 226, 140), (255, 178, 80)]
            radius, span, width = 40, 175, 5
        elif kind == "jump":
            colors = [(170, 235, 255), (235, 250, 255)]
            radius, span, width = 32, 160, 4
        else:
            colors = [(236, 246, 255), (160, 214, 255)]
            radius, span, width = 33 + atk.chain_step * 3, 150, 4
        cx, cy = p.x + ox + p.facing * 6, p.y - 28 + oy
        if p.facing > 0:
            a0 = -70 + prog * 30
            a1 = a0 + span
        else:
            a0 = 180 + 70 - (prog * 30 + span)
            a1 = a0 + span
        rect = pygame.Rect(int(cx - radius), int(cy - radius), radius * 2, radius * 2)
        try:
            pygame.draw.arc(surface, colors[1], rect, math.radians(a0), math.radians(a1), width + 3)
            pygame.draw.arc(surface, colors[0], rect, math.radians(a0 + 4), math.radians(a1 - 4), max(1, width - 1))
        except ValueError:
            pass
        # glint at the leading edge
        ex = cx + math.cos(math.radians(a1 if p.facing > 0 else a0)) * radius
        ey = cy + math.sin(math.radians(a1 if p.facing > 0 else a0)) * radius
        self._draw_glow(surface, ex, ey, 18, colors[0], 110)
        pygame.draw.circle(surface, (255, 252, 240), (int(ex), int(ey)), 3)

    def _draw_parry_glow(self, surface, game, ox, oy) -> None:
        p = game.player
        if p.state != "move":
            return
        phase = p.parry.phase(p)
        if phase is None:
            return
        cx = p.x + ox + p.facing * 16
        cy = p.y - 30 + oy
        if phase == "perfect":
            col, rad, w = (255, 232, 150), 28, 5
        elif phase == "standard":
            col, rad, w = (150, 224, 255), 25, 4
        else:
            col, rad, w = (110, 160, 240), 23, 3
        self._draw_glow(surface, cx, cy, rad + 14, col, 80)
        rect = pygame.Rect(int(cx - rad), int(cy - rad), rad * 2, rad * 2)
        if p.facing > 0:
            a0, a1 = -62, 62
        else:
            a0, a1 = 118, 242
        try:
            pygame.draw.arc(surface, col, rect, math.radians(a0), math.radians(a1), w)
            pygame.draw.arc(surface, (255, 255, 255) if phase == "perfect" else col, rect.inflate(-6, -6),
                            math.radians(a0 + 10), math.radians(a1 - 10), max(1, w - 2))
        except ValueError:
            pass
        if phase == "perfect":
            for k in range(4):
                a = game.frame * 0.2 + k * math.pi / 2
                px, py = cx + math.cos(a) * (rad + 6), cy + math.sin(a) * (rad + 6)
                pygame.draw.circle(surface, (255, 250, 225), (int(px), int(py)), 2)

    def _draw_player(self, surface, game, ox, oy) -> None:
        p = game.player
        if not p.alive and p.state == "dead":
            pass
        elif p.health.iframes > 0 and not p.in_roll_iframes() and (game.frame // 3) % 2 == 0:
            self._draw_parry_glow(surface, game, ox, oy)
            return
        anim, idx, spr = self._player_frame(game)
        sx = int(round(p.x - 32 + ox))
        sy = int(round(p.y - 60 + oy))
        # soft contact shadow
        shadow = pygame.Surface((34, 10), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 80), (0, 0, 34, 10))
        if p.on_ground:
            surface.blit(shadow, (int(p.x - 17 + ox), int(p.y - 6 + oy)))
        surface.blit(spr, (sx, sy))
        self._draw_slash(surface, game, ox, oy)
        self._draw_parry_glow(surface, game, ox, oy)

    # ---- enemies -----------------------------------------------------------
    def _enemy_frame(self, game, e) -> tuple[str, int]:
        seed = int(e.spawn_x * 0.37 + e.spawn_y * 0.11)
        if e.state == "idle":
            return "idle", int(game.frame * 0.11 + seed) % 4
        if e.state == "patrol":
            return "patrol", int(game.frame * 0.16 + seed) % 6
        if e.state == "alert":
            return "idle", int(game.frame * 0.14 + seed) % 4
        if e.state == "approach":
            if abs(e.vx) > 6:
                return "patrol", int(game.frame * 0.16 + seed) % 6
            return "idle", int(game.frame * 0.11 + seed) % 4
        if e.state == "windup" and e.attack:
            return "windup", min(3, int(e.timer / max(1, e.attack.get("windup", 16)) * 4))
        if e.state == "active" and e.attack:
            return "active", min(2, int(e.timer / max(1, e.attack.get("active", 6)) * 3))
        if e.state == "recovery":
            rec = e.attack.get("recovery", 20) if e.attack else 20
            return "recovery", min(3, int(e.timer / max(1, rec) * 4))
        if e.state == "stunned":
            return "stunned", int(game.frame * 0.13 + seed) % 3
        if e.state == "hurt":
            return "hurt", min(1, int(e.timer / max(1, e.hurt_time) * 2))
        if e.state == "dead":
            return "dead", min(4, int(e.timer / 50.0 * 5))
        return "idle", 0

    def _draw_enemy(self, surface, game, e, ox, oy) -> None:
        if e.vanishing:
            # drifting sand wisp where the wraith vanished
            self._draw_glow(surface, e.x + ox, e.y - 24 + oy, 26, (190, 150, 235), 80)
            for k in range(4):
                px = e.x + ox + math.sin(game.frame * 0.2 + k * 1.7) * 14
                py = e.y - 20 + oy - k * 8 - (e.vanish_timer * 0.6 % 8)
                pygame.draw.circle(surface, (186, 156, 222), (int(px), int(py)), 3)
            return
        anim, idx = self._enemy_frame(game, e)
        scale = e.sprite_scale
        spr = _ART.frame(e.type_id, anim, idx, e.facing, scale)
        sx = int(round(e.x - 32 * scale + ox))
        sy = int(round(e.y - 60 * scale + oy))
        shadow = pygame.Surface((int(30 * scale), 9), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 75), (0, 0, shadow.get_width(), 9))
        if e.state != "dead" and e.on_ground:
            surface.blit(shadow, (int(e.x - 15 * scale + ox), int(e.y - 5 + oy)))
        if e.hurt_flash > 0 and e.hurt_flash % 2 == 0:
            # quick white flash silhouette
            flash = spr.copy()
            flash.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_ADD)
            surface.blit(flash, (sx, sy))
        else:
            surface.blit(spr, (sx, sy))
        if e.state == "dead":
            return
        # awareness marker
        if e.state == "alert" and not e.is_boss:
            self.fonts.draw(surface, "?", "h3", (255, 214, 110), center=(e.x + ox, e.y - 76 * scale + oy), shadow=True)
        elif e.state in ("approach", "windup", "active", "recovery") and not e.is_boss:
            self.fonts.draw(surface, "!", "h3", (255, 120, 96), center=(e.x + ox, e.y - 76 * scale + oy), shadow=True)
        # windup telegraph star at the weapon
        if e.state == "windup" and e.attack:
            prog = min(1.0, e.timer / max(1, e.attack.get("windup", 16)))
            gx = e.x + ox + e.facing * (18 + prog * 16)
            gy = e.y + oy - 42 - prog * 8
            pulse = 0.7 + 0.3 * math.sin(game.frame * 0.9)
            self._draw_glow(surface, gx, gy, int(16 + prog * 12), (255, 206, 100), int(120 * pulse))
            r = 4 + prog * 6
            col = (255, 246, 210)
            pygame.draw.line(surface, col, (gx - r, gy), (gx + r, gy), 2)
            pygame.draw.line(surface, col, (gx, gy - r), (gx, gy + r), 2)
            if prog > 0.6:
                pygame.draw.circle(surface, (255, 150, 90), (int(gx), int(gy)), max(2, int(3 + prog * 3)), 1)
        if e.state == "stunned":
            for k in range(3):
                a = game.frame * 0.14 + k * math.tau / 3
                px = e.x + ox + math.cos(a) * 15
                py = e.y + oy - e.h - 14 + math.sin(a) * 4
                pygame.draw.circle(surface, (255, 224, 130), (int(px), int(py)), 2)
        # health bar
        if e.hp < e.max_hp or e.state in ("alert", "approach", "windup", "active", "recovery", "stunned", "hurt"):
            bw = 34 if not e.is_boss else 48
            bx = int(e.x - bw / 2 + ox)
            by = int(e.y - e.h - (30 if not e.is_boss else 44) + oy)
            pygame.draw.rect(surface, (16, 12, 20), (bx - 1, by - 1, bw + 2, 6), border_radius=2)
            frac = max(0.0, e.hp / max(1, e.max_hp))
            col = (214, 74, 68) if not e.blocks_frontal else (198, 130, 72)
            pygame.draw.rect(surface, col, (bx, by, int(bw * frac), 4), border_radius=1)

    # ---- world objects -----------------------------------------------------
    def _draw_altar(self, surface, a, ox, oy, game) -> None:
        x, y = a.x + ox, a.foot_y + oy
        pulse = 0.8 + 0.2 * math.sin(game.time * 3.0 + a.x * 0.01)
        self._draw_glow(surface, x, y - 46, 66, (255, 206, 120), int(85 * pulse))
        stone, stone_d, hi = (112, 104, 122), (70, 64, 82), (168, 158, 178)
        pygame.draw.rect(surface, stone_d, (x - 30, y - 12, 60, 12), border_radius=3)
        pygame.draw.rect(surface, stone, (x - 24, y - 17, 48, 7), border_radius=3)
        pygame.draw.rect(surface, stone_d, (x - 18, y - 27, 36, 12), border_radius=3)
        pygame.draw.rect(surface, stone, (x - 14, y - 32, 28, 6))
        pygame.draw.rect(surface, hi, (x - 22, y - 17, 44, 2))
        # hourglass
        gold, gold_hi, sand = (226, 176, 86), (255, 228, 150), (248, 214, 132)
        top, bot, mid = y - 76, y - 32, y - 54
        frame = (26, 20, 28)
        pygame.draw.rect(surface, frame, (x - 15, top - 5, 30, 6), border_radius=2)
        pygame.draw.rect(surface, frame, (x - 15, bot - 1, 30, 6), border_radius=2)
        pygame.draw.rect(surface, gold, (x - 13, top - 4, 26, 3), border_radius=1)
        pygame.draw.rect(surface, gold, (x - 13, bot, 26, 3), border_radius=1)
        for side in (-1, 1):
            pygame.draw.line(surface, frame, (x + side * 12, top), (x + side * 3, mid), 3)
            pygame.draw.line(surface, frame, (x + side * 3, mid), (x + side * 12, bot), 3)
        pygame.draw.polygon(surface, (180, 220, 232), [(x - 10, top + 2), (x + 10, top + 2), (x + 1, mid - 1), (x - 1, mid - 1)])
        pygame.draw.polygon(surface, sand, [(x - 9, bot - 2), (x + 9, bot - 2), (x + 1, mid + 6), (x - 1, mid + 6)])
        pygame.draw.line(surface, gold_hi, (x, mid - 2), (x, mid + 8), 2)
        self._draw_glow(surface, x, mid, 22, gold_hi, 120)
        pygame.draw.circle(surface, (255, 248, 220), (x, mid), 3)

    def _draw_npc(self, surface, kind, x, foot_y, ox, oy, game, seed=0) -> None:
        idx = int(game.frame * 0.11 + seed) % 4
        spr = _ART.frame(kind, "idle", idx, -1, 1.0)
        shadow = pygame.Surface((32, 9), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 75), (0, 0, 32, 9))
        surface.blit(shadow, (int(x - 16 + ox), int(foot_y - 5 + oy)))
        surface.blit(spr, (int(round(x - 32 + ox)), int(round(foot_y - 60 + oy))))

    def _draw_note(self, surface, note, x, foot_y, ox, oy, game) -> None:
        bob = math.sin(game.time * 2.4 + x * 0.01) * 2.0
        px, py = x + ox, foot_y - 18 + oy + bob
        self._draw_glow(surface, px, py, 26, (255, 224, 160), 70)
        rect = pygame.Rect(int(px - 10), int(py - 8), 20, 15)
        pygame.draw.rect(surface, (80, 56, 40), rect.inflate(4, 4), border_radius=3)
        pygame.draw.rect(surface, (236, 218, 178), rect, border_radius=2)
        pygame.draw.rect(surface, (206, 178, 132), (rect.x + 2, rect.y + 1, rect.width - 4, 2))
        for i in range(2):
            pygame.draw.line(surface, (132, 102, 76), (rect.x + 4, rect.y + 6 + i * 4), (rect.right - 4, rect.y + 6 + i * 4), 1)

    def _draw_seal(self, surface, seal, ox, oy, game) -> None:
        if seal.collected:
            return
        bob = math.sin(game.time * 2.2 + seal.id) * 3.5
        cx, cy = seal.x + ox, seal.center_y + oy + bob
        pulse = 0.78 + 0.22 * math.sin(game.time * 3.0 + seal.id)
        self._draw_glow(surface, cx, cy, 34, (255, 214, 120), int(105 * pulse))
        r = 14
        pts = [(cx, cy - r), (cx + r * 0.72, cy), (cx, cy + r), (cx - r * 0.72, cy)]
        pygame.draw.polygon(surface, (40, 26, 20), [(cx, cy - r - 3), (cx + r * 0.72 + 3, cy), (cx, cy + r + 3), (cx - r * 0.72 - 3, cy)])
        pygame.draw.polygon(surface, (240, 190, 84), pts)
        pygame.draw.polygon(surface, (255, 232, 150), [(cx, cy - r + 3), (cx + r * 0.42, cy - 1), (cx, cy + 2), (cx - r * 0.42, cy - 1)])
        pygame.draw.circle(surface, (140, 84, 36), (int(cx), int(cy)), 4, 1)
        pygame.draw.line(surface, (140, 84, 36), (cx, cy - 4), (cx, cy + 4), 1)
        pygame.draw.line(surface, (140, 84, 36), (cx - 3, cy - 1), (cx + 3, cy - 1), 1)
        for k in range(3):
            a = game.time * 1.6 + k * math.tau / 3 + seal.id
            px, py = cx + math.cos(a) * 20, cy + math.sin(a) * 12
            pygame.draw.circle(surface, (255, 244, 200), (int(px), int(py)), 2)

    def _draw_pickup(self, surface, pk, ox, oy, game) -> None:
        if not pk.alive:
            return
        x, y = pk.x + ox, pk.y + oy
        if pk.kind == "shard":
            self._draw_glow(surface, x, y, 12, (255, 214, 120), 70)
            w = max(2, int(abs(math.cos(pk.age * 5.0 + pk.x * 0.05)) * 5 - 1))
            pts = [(x, y - 6), (x + w, y), (x, y + 6), (x - w, y)]
            pygame.draw.polygon(surface, (255, 226, 140), pts)
            pygame.draw.line(surface, (255, 250, 225), (x, y - 5), (x, y + 3), 1)
        elif pk.kind == "vial":
            self._draw_glow(surface, x, y, 20, (255, 110, 110), 85)
            pygame.draw.rect(surface, (230, 222, 210), (int(x - 3), int(y - 11), 6, 4), border_radius=1)
            pygame.draw.ellipse(surface, (36, 20, 28), (int(x - 8), int(y - 8), 16, 20))
            pygame.draw.ellipse(surface, (224, 64, 74), (int(x - 6), int(y - 6), 12, 16))
            pygame.draw.ellipse(surface, (255, 168, 150), (int(x - 4), int(y - 4), 4, 6))
            pygame.draw.rect(surface, (240, 214, 170), (int(x - 3), int(y - 9), 6, 3))
        elif pk.kind == "echo":
            pulse = 0.7 + 0.3 * math.sin(game.time * 4.0)
            self._draw_glow(surface, x, y, 42, (150, 210, 255), int(110 * pulse))
            pygame.draw.polygon(surface, (180, 232, 255), [(x - 7, y - 12), (x + 7, y - 12), (x, y)], outline=None)
            pygame.draw.polygon(surface, (220, 245, 255), [(x - 7, y + 12), (x + 7, y + 12), (x, y)])
            pygame.draw.line(surface, (86, 140, 190), (x - 9, y - 12), (x + 9, y - 12), 2)
            pygame.draw.line(surface, (86, 140, 190), (x - 9, y + 12), (x + 9, y + 12), 2)
            for k in range(4):
                a = game.time * 1.8 + k * math.tau / 4
                pygame.draw.circle(surface, (220, 245, 255), (int(x + math.cos(a) * 18), int(y + math.sin(a) * 14)), 2)

    def _draw_gate(self, surface, gate, ox, oy, game) -> None:
        x, y = gate.x + ox, gate.y + oy
        if gate.open:
            for side in (-1, 1):
                pygame.draw.rect(surface, (44, 38, 46), (x + side * 17 - 3, y - 68, 6, 68), border_radius=2)
                pygame.draw.rect(surface, (128, 116, 112), (x + side * 17 - 1, y - 66, 2, 64))
            return
        rect = pygame.Rect(int(x - 16), int(y - 64), 32, 64)
        pygame.draw.rect(surface, (26, 22, 30), rect.inflate(4, 4), border_radius=3)
        pygame.draw.rect(surface, (74, 62, 72), rect, border_radius=2)
        for i in range(5):
            bx = int(x - 13 + i * 6.5)
            pygame.draw.rect(surface, (44, 38, 48), (bx, int(y - 64), 3, 64))
            pygame.draw.rect(surface, (166, 154, 160), (bx, int(y - 64), 1, 64))
        for gy in (y - 48, y - 28):
            pygame.draw.rect(surface, (130, 116, 124), (int(x - 16), int(gy), 32, 4))
        self._draw_glow(surface, x, y - 34, 24, (255, 170, 90), 75)
        pygame.draw.circle(surface, (36, 28, 36), (int(x), int(y - 36)), 7)
        pygame.draw.circle(surface, (255, 206, 108), (int(x), int(y - 36)), 4)
        pygame.draw.rect(surface, (36, 28, 36), (int(x - 2), int(y - 36), 4, 7))

    def _draw_cracked_wall(self, surface, wall, ox, oy, game) -> None:
        if not wall.alive:
            return
        x, y = wall.x + ox, wall.y + oy
        rect = pygame.Rect(int(x - 16), int(y - 64), 32, 64)
        pygame.draw.rect(surface, (28, 24, 30), rect.inflate(4, 4), border_radius=3)
        pygame.draw.rect(surface, (110, 98, 92), rect, border_radius=2)
        rng = random.Random(77)
        for _ in range(9):
            bx = int(x - 14 + rng.randint(0, 26))
            by = int(y - 62 + rng.randint(0, 58))
            pygame.draw.rect(surface, (78, 68, 64), (bx, by, 8, 4))
        crack = [(x - 2, y - 64), (x + 2, y - 50), (x - 5, y - 38), (x + 3, y - 24), (x - 2, y - 10), (x + 2, y)]
        pygame.draw.lines(surface, (24, 18, 22), False, crack, 3)
        pygame.draw.lines(surface, (250, 226, 170), False, [(px + 2, py) for px, py in crack], 1)
        self._draw_glow(surface, x, y - 34, 20, (255, 200, 120), 45)

    def _draw_breakable(self, surface, obj, ox, oy, game) -> None:
        if not obj.alive:
            return
        x, y = obj.x + ox, obj.y + oy
        pygame.draw.ellipse(surface, (30, 20, 22), (int(x - 15), int(y - 4), 30, 7))
        body = [(x - 12, y - 3), (x - 15, y - 16), (x - 9, y - 27), (x + 9, y - 27), (x + 15, y - 16), (x + 12, y - 3)]
        pygame.draw.polygon(surface, (34, 22, 24), [(px + (2 if px > x else -2), py + (2 if py > y - 15 else -2)) for px, py in body])
        pygame.draw.polygon(surface, (172, 112, 74), body)
        pygame.draw.ellipse(surface, (208, 150, 100), (int(x - 8), int(y - 24), 8, 12))
        pygame.draw.rect(surface, (88, 58, 48), (int(x - 10), int(y - 29), 20, 5), border_radius=2)
        pygame.draw.rect(surface, (204, 150, 100), (int(x - 8), int(y - 29), 16, 2), border_radius=1)
        pygame.draw.line(surface, (60, 38, 36), (x - 9, y - 19), (x - 2, y - 13), 2)
        pygame.draw.line(surface, (60, 38, 36), (x - 2, y - 13), (x - 6, y - 7), 2)

    def _draw_pendulum(self, surface, pend: Pendulum, ox, oy, game) -> None:
        bx, by = pend.bob_pos(game.tick)
        px, py = pend.x + ox, pend.pivot_y + oy
        bx += ox
        by += oy
        pygame.draw.line(surface, (58, 48, 44), (px, py - 120), (px, py), 4)
        pygame.draw.line(surface, (168, 158, 150), (px, py - 120), (px, py), 1)
        pygame.draw.line(surface, (50, 42, 42), (px, py), (bx, by), 5)
        pygame.draw.line(surface, (180, 172, 162), (px, py), (bx, by), 2)
        pygame.draw.circle(surface, (34, 28, 34), (int(px), int(py)), 6)
        pygame.draw.circle(surface, (128, 120, 124), (int(px), int(py)), 3)
        active = pend.is_active(game.tick)
        if active:
            self._draw_glow(surface, bx, by, 30, (255, 150, 100), 90)
        strike_col = (214, 100, 92) if active else (168, 170, 184)
        blade = [(bx, by - 16), (bx + 22, by + 4), (bx + 6, by + 18), (bx - 12, by + 10)]
        pygame.draw.polygon(surface, (22, 18, 26), [(bx, by - 19), (bx + 26, by + 4), (bx + 7, by + 22), (bx - 15, by + 12)])
        pygame.draw.polygon(surface, strike_col, blade)
        pygame.draw.polygon(surface, (226, 228, 240), [(bx, by - 12), (bx + 16, by + 3), (bx + 1, by + 3)])
        pygame.draw.circle(surface, (255, 206, 120) if active else (110, 100, 108), (int(bx), int(by + 2)), 5)

    def _draw_chandelier(self, surface, ch: Chandelier, ox, oy, game) -> None:
        cx, cy = ch.x + ox, ch.center_y + oy
        metal, hi = (176, 146, 86), (244, 214, 140)
        if ch.state == "hanging":
            pygame.draw.line(surface, (52, 44, 46), (cx, -5), (cx, cy - 20), 3)
            pygame.draw.line(surface, (154, 132, 92), (cx, -5), (cx, cy - 20), 1)
            pygame.draw.circle(surface, metal, (int(cx), int(cy - 18)), 5)
            self._draw_glow(surface, cx, cy, 56, (255, 190, 100), 70)
            pygame.draw.ellipse(surface, (40, 30, 28), (int(cx - 26), int(cy), 52, 10))
            pygame.draw.ellipse(surface, metal, (int(cx - 24), int(cy - 4), 48, 8))
            pygame.draw.arc(surface, hi, (int(cx - 28), int(cy - 18), 56, 32), 0, math.pi, 4)
            for k in range(4):
                px = cx - 18 + k * 12
                pygame.draw.rect(surface, (238, 228, 206), (int(px - 2), int(cy - 12), 4, 10), border_radius=1)
                self._draw_glow(surface, px, cy - 18, 14, (255, 196, 100), 110)
                pygame.draw.polygon(surface, (255, 212, 120), [(px - 3, cy - 16), (px, cy - 24 - 2 * math.sin(game.time * 8 + k)), (px + 3, cy - 16)])
                pygame.draw.circle(surface, (255, 252, 220), (int(px), int(cy - 16)), 2)
            pygame.draw.circle(surface, (255, 214, 120), (int(cx), int(cy + 8)), 4)
            # rope hit zone marker (subtle)
            rr = ch.rope_rect()
            self._draw_glow(surface, cx, cy - 64, 10, (255, 220, 150), 55)
            pygame.draw.line(surface, (220, 196, 140), (cx - 3, cy - 74), (cx + 3, cy - 54), 2)
        else:
            if ch.state == "falling":
                pygame.draw.line(surface, (52, 44, 46), (cx, cy - 80), (cx, cy - 18), 3)
            self._draw_glow(surface, cx, cy, 42, (255, 180, 90), 55 if ch.state == "falling" else 30)
            pygame.draw.ellipse(surface, (40, 30, 28), (int(cx - 26), int(cy), 52, 10))
            pygame.draw.ellipse(surface, metal, (int(cx - 24), int(cy - 4), 48, 8))
            if ch.state == "landed":
                pygame.draw.line(surface, (160, 140, 96), (cx - 18, cy), (cx - 30, cy - 10), 3)
                pygame.draw.line(surface, (160, 140, 96), (cx + 16, cy), (cx + 30, cy - 8), 3)
                for k in range(3):
                    px = cx - 14 + k * 14
                    pygame.draw.polygon(surface, (255, 212, 120), [(px - 3, cy - 6), (px, cy - 14), (px + 3, cy - 6)])

    def _draw_sand_hand(self, surface, hand: SandHand, ox, oy, game) -> None:
        x, y = hand.x + ox, hand.foot_y + oy
        out = (54, 38, 28)
        sand, sand_hi, sand_d = (206, 172, 110), (244, 218, 160), (146, 112, 72)
        if hand.state == "idle":
            for k in range(3):
                lx = int(x - 16 + k * 14)
                pygame.draw.line(surface, (40, 30, 38), (lx, y - 2), (lx + 5, y - 7), 2)
            return
        if hand.state == "warning":
            jitter = math.sin(game.frame * 2.0 + hand.x) * 2.0
            for k in range(4):
                lx = int(x - 20 + k * 12 + jitter)
                pygame.draw.lines(surface, sand_hi, False, [(lx, y - 2), (lx + 4, y - 9), (lx, y - 16 - (k % 2) * 5)], 2)
            for k in range(3):
                if (game.frame + k * 7) % 14 < 6:
                    pygame.draw.circle(surface, sand, (int(x - 14 + k * 14), int(y - 10 - (game.frame + k * 7) % 10)), 2)
            return
        if hand.state == "erupt":
            rise = min(1.0, (hand.timer + 1) / max(1, game.config["hazards"]["sand_hand_erupt"]))
            height, alpha_drop = 40 * rise + 8, 0.0
        elif hand.state == "hold":
            height = 48 + 2 * math.sin(game.frame * 0.8)
        else:
            rise = max(0.0, 1.0 - (hand.timer + 1) / max(1, game.config["hazards"]["sand_hand_collapse"]))
            height = 48 * rise
        top = y - height
        self._draw_glow(surface, x, top, 34, (255, 180, 100), 55)
        # emerging sand burst at base
        pygame.draw.ellipse(surface, sand_d, (int(x - 24), int(y - 8), 48, 14))
        pygame.draw.ellipse(surface, sand, (int(x - 20), int(y - 9), 40, 10))
        # palm + fingers
        palm = [(x - 12, y), (x - 16, top + 14), (x - 12, top + 4), (x + 12, top + 4), (x + 16, top + 14), (x + 12, y)]
        pygame.draw.polygon(surface, out, [(px + (2 if px > x else -2), py + (2 if py > top + 8 else -2)) for px, py in palm])
        pygame.draw.polygon(surface, sand, palm)
        pygame.draw.polygon(surface, sand_hi, [(x - 8, top + 8), (x + 2, top + 8), (x - 1, top + 26), (x - 7, top + 26)])
        for k, (fx, fh, ang) in enumerate(((-13, 22, -0.28), (-5, 27, -0.1), (4, 25, 0.08), (12, 19, 0.26))):
            bx = x + fx * 0.9
            tx = bx + math.sin(ang) * fh
            ty = top + 6 - math.cos(ang) * fh
            pygame.draw.line(surface, out, (bx, top + 8), (tx, ty), 8)
            pygame.draw.circle(surface, out, (int(tx), int(ty)), 4)
            pygame.draw.line(surface, sand, (bx, top + 8), (tx, ty), 5)
            pygame.draw.circle(surface, sand_hi, (int(tx) - 1, int(ty) - 1), 2)
        # glowing eyes on the palm
        pygame.draw.circle(surface, (255, 236, 170), (int(x - 4), int(top + 18)), 2)
        pygame.draw.circle(surface, (255, 236, 170), (int(x + 4), int(top + 18)), 2)

    # ---- debug -------------------------------------------------------------
    def _draw_debug(self, surface, game, ox, oy) -> None:
        if not game.debug:
            return
        overlay = pygame.Surface((VIEW_W, VIEW_H), pygame.SRCALPHA)
        for e in game.enemies:
            if not e.alive or e.vanishing:
                continue
            ex, ey = e.x + ox, e.y - e.h * 0.7 + oy
            half = math.radians(float(e.cfg.get("angle", 60)) / 2.0)
            rng = float(e.cfg.get("vision", 180))
            if e.facing > 0:
                a0, a1 = -half, half
            else:
                a0, a1 = math.pi - half, math.pi + half
            pts = [(ex, ey), (ex + math.cos(a0) * rng, ey + math.sin(a0) * rng),
                   (ex + math.cos((a0 + a1) / 2) * rng, ey + math.sin((a0 + a1) / 2) * rng),
                   (ex + math.cos(a1) * rng, ey + math.sin(a1) * rng)]
            col = (255, 220, 80, 42) if e.state not in ("approach", "windup", "active", "recovery") else (255, 90, 70, 52)
            pygame.draw.polygon(overlay, col, pts)
            rect = e.rect()
            pygame.draw.rect(overlay, (110, 255, 140, 220), (rect.x + ox, rect.y + oy, rect.w, rect.h), 1)
            hb = e.attack_hitbox() if e.state == "active" else None
            if hb is not None:
                pygame.draw.rect(overlay, (255, 70, 70, 240), (hb.x + ox, hb.y + oy, hb.w, hb.h), 2)
            ix, iy = e.x + ox - 26, e.y + oy - e.h - 46
            pygame.draw.rect(overlay, (20, 16, 24, 200), (ix, iy, 52, 6))
            pygame.draw.rect(overlay, (255, 196, 90, 255), (ix, iy, int(52 * e.awareness / 100.0), 6))
        p = game.player
        pr = p.rect()
        pygame.draw.rect(overlay, (110, 230, 255, 230), (pr.x + ox, pr.y + oy, pr.w, pr.h), 1)
        if p.attack.active and p.attack.is_active_frame():
            hr = game.combat._player_hitbox(p.attack)
            pygame.draw.rect(overlay, (255, 240, 150, 220), (hr.x + ox, hr.y + oy, hr.w, hr.h), 1)
        for ch in game.chandeliers:
            if ch.state == "hanging":
                rr = ch.rope_rect()
                pygame.draw.rect(overlay, (255, 180, 90, 220), (rr.x + ox, rr.y + oy, rr.w, rr.h), 1)
        for pend in game.pendulums:
            bx, by = pend.bob_pos(game.tick)
            pygame.draw.circle(overlay, (255, 140, 100, 200), (int(bx + ox), int(by + oy)), 22, 1)
        for hand in game.sand_hands:
            if hand.alive and hand.state in ("warning", "erupt", "hold", "collapse"):
                rr = hand.rect()
                pygame.draw.rect(overlay, (255, 160, 110, 200), (rr.x + ox, rr.y + oy, rr.w, rr.h), 1)
        surface.blit(overlay, (0, 0))
        self.fonts.draw(surface, "DEBUG  F1 hitboxes/vision  F2 reload  F3 god  F4 skip", "tiny", (255, 236, 170), topleft=(10, VIEW_H - 20))

    # ---- main draw ---------------------------------------------------------
    def draw(self, game, surface: pygame.Surface) -> None:
        cam = game.camera
        self._draw_background(surface, cam.x)
        ox, oy = cam.offset
        level = self.level
        self._draw_tiles(surface, ox, oy, game)
        self._draw_shadows(surface, ox, oy)
        # objects behind characters
        for a in game.altars:
            if -80 < a.x + ox < VIEW_W + 80:
                self._draw_altar(surface, a, ox, oy, game)
        for m in game.merchants:
            if -80 < m.x + ox < VIEW_W + 80:
                self._draw_npc(surface, "merchant", m.x, m.foot_y, ox, oy, game, seed=3)
        for c in game.chroniclers:
            if -80 < c.x + ox < VIEW_W + 80:
                self._draw_npc(surface, "chronicler", c.x, c.foot_y, ox, oy, game, seed=5)
        for n in game.notes:
            if -60 < n.x + ox < VIEW_W + 60:
                self._draw_note(surface, n, n.x, n.foot_y, ox, oy, game)
        for obj in game.blockers:
            if not getattr(obj, "alive", True):
                continue
            if not (-60 < obj.x + ox < VIEW_W + 60):
                continue
            name = type(obj).__name__
            if name == "CrackedWall":
                self._draw_cracked_wall(surface, obj, ox, oy, game)
            elif name == "LockedGate":
                self._draw_gate(surface, obj, ox, oy, game)
            elif name == "Breakable":
                self._draw_breakable(surface, obj, ox, oy, game)
        for pend in game.pendulums:
            if -80 < pend.x + ox < VIEW_W + 80:
                self._draw_pendulum(surface, pend, ox, oy, game)
        for ch in game.chandeliers:
            if -80 < ch.x + ox < VIEW_W + 80:
                self._draw_chandelier(surface, ch, ox, oy, game)
        for hand in game.sand_hands:
            if hand.alive and -70 < hand.x + ox < VIEW_W + 70:
                self._draw_sand_hand(surface, hand, ox, oy, game)
        for seal in game.seals:
            if -50 < seal.x + ox < VIEW_W + 50:
                self._draw_seal(surface, seal, ox, oy, game)
        for pk in game.pickups:
            if pk.alive and -40 < pk.x + ox < VIEW_W + 40:
                self._draw_pickup(surface, pk, ox, oy, game)
        # characters
        for e in game.enemies:
            if e.remove:
                continue
            if -100 < e.x + ox < VIEW_W + 100:
                self._draw_enemy(surface, game, e, ox, oy)
        self._draw_player(surface, game, ox, oy)
        # particles + combat text
        game.effects.draw(surface, (ox, oy))
        # foreground vignette
        surface.blit(self.vignette, (0, 0))
        self._draw_debug(surface, game, ox, oy)
        # arena pillars for the final boss room
        if level.arena_bounds is not None and game.stage == 5 and game.boss_active:
            for px in level.arena_bounds:
                sx = px + ox
                if -40 < sx < VIEW_W + 40:
                    pygame.draw.rect(surface, (38, 26, 58), (sx - 18, -10, 36, VIEW_H + 20))
                    pygame.draw.rect(surface, (86, 64, 122), (sx - 12, -10, 8, VIEW_H + 20))
                    pygame.draw.rect(surface, (214, 170, 90), (sx - 24, 40, 48, 12), border_radius=3)
                    pygame.draw.rect(surface, (214, 170, 90), (sx - 24, VIEW_H - 30, 48, 12), border_radius=3)
                    self._draw_glow(surface, sx, 100, 36, (240, 150, 255), 80)
