#!/usr/bin/env python3
"""Prince of the Palace - a small endless runner in pygame, in a Prince of Persia style."""

from __future__ import annotations

import array
import math
import os
import random
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import pygame

# --------------------------------------------------------------------------
# Window and gameplay tuning (pixels and seconds)
# --------------------------------------------------------------------------

W, H = 960, 640
FPS = 60
GROUND_Y = 520
HUD_H = 64
FX_TOP = 140            # particles live below this row

HERO_X = 190.0          # hero screen x during a run
TITLE_HERO_X = 88.0     # hero screen x on the title screen

UNIT = 60.0             # one old "column" in pixels
BASE_SPEED = 720.0      # px per second
MAX_SPEED = 1380.0
SPEED_EASE = 90000.0    # px for the speed curve
ZONE_LENGTH = 22800.0   # px per palace mood
SPAWN_AHEAD = 1800.0    # px past the right edge
TITLE_SCROLL = 58.0

JUMP_V = 1080.0
GRAVITY = 3100.0
SLIDE_TIME = 0.55
HIT_CLEAR = 32.0        # feet must be above this to clear spikes and pits
GATE_GAP = 42.0         # gap under a gate
GATE_SAFE_Y = 6.0       # only a slide at ground level fits under a gate
HERO_HALF_W = 12.0
ALT_PX = 44.0           # one height level
ITEM_BASE = 22.0
INVULN_TIME = 1.4
START_LIVES = 3

BANNER_TIME = 2.2
RESTART_DELAY = 0.55
HEART_REACH = 0.9 * UNIT

TITLE_RECT = pygame.Rect(170, 78, 620, 482)
OVER_RECT = pygame.Rect(200, 112, 560, 408)
PAUSE_RECT = pygame.Rect(250, 214, 460, 204)

DEFAULT_BEST_FILE = Path(__file__).with_name(".prince_palace_best")

FONT_SERIF = "p052,georgia,palatinolinotype,liberationserif,dejavuserif,timesnewroman"
FONT_SANS = "liberationsans,dejavusans,arial,helvetica"
FONT_NUM = "dejavuserif,liberationserif,georgia,timesnewroman"

# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------


def clamp(value: float, low: float, high: float) -> float:
    return low if value < low else high if value > high else value


def mix(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = clamp(t, 0.0, 1.0)
    return (
        int(round(a[0] + (b[0] - a[0]) * t)),
        int(round(a[1] + (b[1] - a[1]) * t)),
        int(round(a[2] + (b[2] - a[2]) * t)),
    )


def tint(c: tuple[int, int, int], factor: float) -> tuple[int, int, int]:
    return (int(clamp(c[0] * factor, 0, 255)), int(clamp(c[1] * factor, 0, 255)), int(clamp(c[2] * factor, 0, 255)))


def hex_rgb(code: str) -> tuple[int, int, int]:
    code = code.lstrip("#")
    return (int(code[0:2], 16), int(code[2:4], 16), int(code[4:6], 16))


def hash01(a: int, b: int, c: int = 0) -> float:
    """Stable hash of three integers, in [0, 1)."""
    n = (a * 374761393 + b * 668265263 + c * 1440662683) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n ^= n >> 16
    return (n & 0xFFFFFFFF) / 4294967296.0


def item_alt(h: int) -> float:
    return ITEM_BASE + ALT_PX * h


def load_best(path: Path) -> int:
    try:
        text = path.read_text(encoding="utf-8").strip()
        return max(0, int(text)) if text else 0
    except (OSError, ValueError):
        return 0


def save_best(path: Path, score: int) -> None:
    try:
        path.write_text(f"{score}\n", encoding="utf-8")
    except OSError:
        pass


# --------------------------------------------------------------------------
# Colours and palace moods
# --------------------------------------------------------------------------

IVORY = (244, 238, 224)
IVORY_DIM = (190, 182, 166)
GOLD = (255, 214, 115)
GOLD_BRIGHT = (255, 235, 168)
GOLD_DIM = (176, 148, 96)
PANEL_BG = (11, 14, 32)
PANEL_BG_OPAQUE = (11, 14, 32)
CRIMSON = (226, 59, 76)
HEART_RED = (240, 66, 88)


@dataclass(frozen=True)
class Theme:
    name: str
    sky: tuple
    stars: float
    star_dim: tuple
    star_bright: tuple
    orb_kind: str
    orb_color: tuple
    orb_glow: tuple
    orb_x: float
    orb_y: float
    orb_radius: float
    far: tuple
    far_window: tuple
    near: tuple
    near_trim: tuple
    cloud: tuple
    cloud_density: float
    cloud_alpha: float
    ground_edge: tuple
    ground_hi: tuple
    ground_mid: tuple
    ground_floor: tuple
    ground_dark: tuple
    torch_outer: tuple
    torch_inner: tuple
    banner: tuple
    banner_hi: tuple
    banner_dark: tuple
    emblem: tuple
    pit_glow: tuple
    pit_core: tuple


ZONES = (
    Theme(
        name="THE MOONLIT PALACE",
        sky=(hex_rgb("#050818"), hex_rgb("#0a1235"), hex_rgb("#132056"), hex_rgb("#27376f"), hex_rgb("#6c4a8a")),
        stars=0.24,
        star_dim=(128, 142, 196),
        star_bright=(247, 242, 221),
        orb_kind="crescent",
        orb_color=(247, 240, 210),
        orb_glow=(150, 160, 255),
        orb_x=0.79,
        orb_y=0.22,
        orb_radius=38.0,
        far=(14, 23, 62),
        far_window=(196, 152, 92),
        near=(6, 10, 30),
        near_trim=(34, 44, 82),
        cloud=(92, 106, 166),
        cloud_density=0.45,
        cloud_alpha=0.55,
        ground_edge=(228, 191, 134),
        ground_hi=(255, 231, 184),
        ground_mid=(123, 98, 76),
        ground_floor=(52, 43, 59),
        ground_dark=(33, 27, 43),
        torch_outer=(255, 157, 60),
        torch_inner=(255, 224, 122),
        banner=(183, 45, 74),
        banner_hi=(232, 86, 104),
        banner_dark=(104, 23, 44),
        emblem=(255, 211, 106),
        pit_glow=(255, 95, 62),
        pit_core=(255, 196, 86),
    ),
    Theme(
        name="THE GOLDEN COURTYARD",
        sky=(hex_rgb("#2b1a53"), hex_rgb("#5b2765"), hex_rgb("#963568"), hex_rgb("#cc5659"), hex_rgb("#f39a58")),
        stars=0.08,
        star_dim=(196, 150, 178),
        star_bright=(255, 242, 204),
        orb_kind="sun",
        orb_color=(255, 230, 166),
        orb_glow=(255, 160, 90),
        orb_x=0.76,
        orb_y=0.56,
        orb_radius=46.0,
        far=(74, 35, 84),
        far_window=(255, 196, 124),
        near=(36, 19, 52),
        near_trim=(84, 50, 100),
        cloud=(248, 180, 130),
        cloud_density=0.85,
        cloud_alpha=0.62,
        ground_edge=(255, 212, 130),
        ground_hi=(255, 240, 196),
        ground_mid=(160, 98, 63),
        ground_floor=(74, 42, 44),
        ground_dark=(44, 25, 37),
        torch_outer=(255, 179, 71),
        torch_inner=(255, 240, 168),
        banner=(157, 38, 70),
        banner_hi=(214, 80, 100),
        banner_dark=(95, 19, 46),
        emblem=(255, 211, 106),
        pit_glow=(255, 150, 70),
        pit_core=(255, 226, 140),
    ),
    Theme(
        name="THE CRIMSON GATES",
        sky=(hex_rgb("#1c0715"), hex_rgb("#3d0c22"), hex_rgb("#6d142c"), hex_rgb("#a42932"), hex_rgb("#df6a32")),
        stars=0.05,
        star_dim=(196, 126, 116),
        star_bright=(255, 224, 176),
        orb_kind="sun",
        orb_color=(255, 190, 95),
        orb_glow=(255, 110, 52),
        orb_x=0.75,
        orb_y=0.62,
        orb_radius=44.0,
        far=(52, 16, 31),
        far_window=(226, 132, 82),
        near=(22, 6, 13),
        near_trim=(74, 28, 44),
        cloud=(240, 139, 80),
        cloud_density=0.8,
        cloud_alpha=0.6,
        ground_edge=(240, 185, 107),
        ground_hi=(255, 224, 166),
        ground_mid=(125, 61, 52),
        ground_floor=(59, 24, 32),
        ground_dark=(36, 14, 22),
        torch_outer=(255, 192, 77),
        torch_inner=(255, 240, 160),
        banner=(210, 53, 63),
        banner_hi=(255, 110, 100),
        banner_dark=(120, 25, 35),
        emblem=(255, 220, 140),
        pit_glow=(255, 155, 60),
        pit_core=(255, 230, 150),
    ),
)


def sky_color(theme: Theme, y: float) -> tuple[int, int, int]:
    t = clamp(y / (GROUND_Y - 1.0), 0.0, 0.9999) * 4.0
    i = int(t)
    return mix(theme.sky[i], theme.sky[i + 1], t - i)


# --------------------------------------------------------------------------
# Procedural textures and glows (cached)
# --------------------------------------------------------------------------

_GLOW_CACHE: dict = {}
_ICON_CACHE: dict = {}
_TEXTURE_CACHE: dict = {}


def radial_glow(radius: int, color: tuple[int, int, int], strength: int = 120) -> pygame.Surface:
    key = (radius, color, strength)
    surf = _GLOW_CACHE.get(key)
    if surf is not None:
        return surf
    n = 64
    small = pygame.Surface((n, n), pygame.SRCALPHA)
    for y in range(n):
        for x in range(n):
            dx = (x + 0.5) / n * 2.0 - 1.0
            dy = (y + 0.5) / n * 2.0 - 1.0
            d = math.sqrt(dx * dx + dy * dy)
            if d < 1.0:
                a = int(strength * (1.0 - d) ** 2.0)
                small.set_at((x, y), (color[0], color[1], color[2], max(0, min(255, a))))
    surf = pygame.transform.smoothscale(small, (radius * 2, radius * 2))
    _GLOW_CACHE[key] = surf
    return surf


def _draw_heart_shape(pts, cx, cy, scale):
    out = []
    for x, y in pts:
        out.append((cx + x * scale, cy + y * scale))
    return out


def _heart_points(n=44):
    pts = []
    for i in range(n):
        t = math.tau * i / n
        x = 16.0 * math.sin(t) ** 3
        y = -(13.0 * math.cos(t) - 5.0 * math.cos(2 * t) - 2.0 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((x / 17.5, y / 17.5))
    return pts


_HEART_PTS = _heart_points()


def get_heart_sprite(size: int, full: bool = True) -> pygame.Surface:
    key = ("heart", size, full)
    spr = _ICON_CACHE.get(key)
    if spr is not None:
        return spr
    ss = 3
    canvas = size * ss
    surf = pygame.Surface((canvas, canvas), pygame.SRCALPHA)
    cx, cy = canvas / 2.0, canvas / 2.0 - size * ss * 0.03
    sc = size * ss * 0.42
    outline = (34, 14, 26) if full else (88, 70, 94)
    outer = _draw_heart_shape(_HEART_PTS, cx, cy, sc)
    pygame.draw.polygon(surf, outline, outer)
    acc = []
    for x, y in _HEART_PTS:
        acc.append((cx + x * sc * 0.80, cy - size * ss * 0.015 + y * sc * 0.80))
    if full:
        pygame.draw.polygon(surf, HEART_RED, acc)
        # lower shade and soft highlight
        shade = [(cx + x * sc * 0.72, cy + size * ss * 0.09 + y * sc * 0.66) for x, y in _HEART_PTS if y > -0.05]
        if len(shade) >= 3:
            pygame.draw.polygon(surf, (196, 40, 66), shade)
        hi = [(cx + x * sc * 0.80, cy - size * ss * 0.015 + y * sc * 0.80) for x, y in _HEART_PTS]
        pygame.draw.polygon(surf, HEART_RED, acc)
        pygame.draw.circle(surf, (255, 168, 178), (int(cx - sc * 0.34), int(cy - sc * 0.30)), max(1, int(sc * 0.13)))
        pygame.draw.circle(surf, (255, 226, 230), (int(cx - sc * 0.38), int(cy - sc * 0.34)), max(1, int(sc * 0.06)))
    else:
        pygame.draw.polygon(surf, (42, 20, 38), acc)
    return _finish_icon(surf, key, size)


def get_gem_sprite(size: int) -> pygame.Surface:
    key = ("gem", size)
    spr = _ICON_CACHE.get(key)
    if spr is not None:
        return spr
    ss = 3
    canvas = size * ss
    surf = pygame.Surface((canvas, canvas), pygame.SRCALPHA)
    cx, cy = canvas / 2.0, canvas / 2.0
    s = size * ss * 0.46

    def P(pts):
        return [(cx + x * s, cy + y * s) for x, y in pts]

    outline = (58, 34, 22)
    outer = P([(-0.28, -0.48), (0.28, -0.48), (0.72, -0.08), (0.0, 0.60), (-0.72, -0.08)])
    pygame.draw.polygon(surf, outline, outer)
    body = P([(-0.25, -0.43), (0.25, -0.43), (0.65, -0.07), (0.0, 0.54), (-0.65, -0.07)])
    pygame.draw.polygon(surf, (255, 208, 100), body)
    # crown facets
    pygame.draw.polygon(surf, (255, 232, 150), P([(-0.25, -0.43), (0.25, -0.43), (0.40, -0.07), (-0.40, -0.07)]))
    pygame.draw.polygon(surf, (255, 246, 206), P([(-0.25, -0.43), (-0.02, -0.43), (0.04, -0.07), (-0.40, -0.07)]))
    # pavilion facets
    pygame.draw.polygon(surf, (232, 158, 66), P([(-0.65, -0.07), (0.0, -0.07), (0.0, 0.54)]))
    pygame.draw.polygon(surf, (255, 190, 86), P([(0.0, -0.07), (0.65, -0.07), (0.0, 0.54)]))
    pygame.draw.line(surf, (255, 240, 190), P([(-0.65, -0.07)])[0], P([(0.65, -0.07)])[0], max(1, ss))
    pygame.draw.line(surf, (160, 98, 44), P([(0.0, -0.07)])[0], P([(0.0, 0.54)])[0], max(1, ss // 2))
    pygame.draw.circle(surf, (255, 250, 230), (int(cx - s * 0.22), int(cy - s * 0.28)), max(1, int(s * 0.09)))
    return _finish_icon(surf, key, size)


def _finish_icon(surf: pygame.Surface, key, size: int) -> pygame.Surface:
    out = pygame.transform.smoothscale(surf, (size, size))
    _ICON_CACHE[key] = out
    return out


def get_spike_icon(size: int = 22) -> pygame.Surface:
    key = ("spikeicon", size)
    spr = _ICON_CACHE.get(key)
    if spr is not None:
        return spr
    ss = 3
    canvas = size * ss
    surf = pygame.Surface((canvas, canvas), pygame.SRCALPHA)
    base_y = canvas * 0.86
    for i, x0 in enumerate((0.04, 0.36, 0.68)):
        w = 0.28
        tip = (canvas * (x0 + w / 2), canvas * 0.10 + (i * 0.04) * canvas)
        poly = [(canvas * x0, base_y), tip, (canvas * (x0 + w), base_y)]
        pygame.draw.polygon(surf, (28, 30, 44), poly)
        inner = [(canvas * (x0 + 0.04), base_y - canvas * 0.04), (tip[0], tip[1] + canvas * 0.06), (canvas * (x0 + w * 0.52), base_y - canvas * 0.04)]
        pygame.draw.polygon(surf, (186, 194, 210), inner)
        pygame.draw.line(surf, (110, 120, 142), (tip[0], tip[1] + canvas * 0.06), (canvas * (x0 + w - 0.02), base_y - canvas * 0.03), max(1, ss))
    return _finish_icon(surf, key, size)


def make_vertical_gradient_sky(theme: Theme) -> pygame.Surface:
    strip = pygame.Surface((1, GROUND_Y))
    for y in range(GROUND_Y):
        strip.set_at((0, y), sky_color(theme, y))
    return pygame.transform.scale(strip, (W, GROUND_Y))


def arch_points(cx: float, halfw: float, spring_y: float, apex_y: float, bottom: float, n: int = 10):
    rise = spring_y - apex_y
    left = []
    p0 = (cx - halfw, spring_y)
    p1 = (cx - halfw * 0.45, apex_y + rise * 0.42)
    p2 = (cx, apex_y)
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
        left.append((x, y))
    right = [(2 * cx - x, y) for x, y in reversed(left[:-1])]
    return left + right + [(cx + halfw, bottom), (cx - halfw, bottom)]


def _make_ground_tile(theme: Theme) -> pygame.Surface:
    key = ("ground", id(theme))
    surf = _TEXTURE_CACHE.get(key)
    if surf is not None:
        return surf
    TW, TH = 360, 120
    tile = pygame.Surface((TW, TH))
    tile.fill(theme.ground_dark)
    # bricks
    hue_shift = id(theme) % 1000
    for r in range(4):
        y = 12 + r * 26
        bh = 24
        for bx in range(6):
            x = bx * 60 + (0 if r % 2 == 0 else 30)
            h = hash01(((x % TW) + TW) % TW, r, hue_shift + 11)
            h2 = hash01(((x % TW) + TW) % TW, r, hue_shift + 13)
            base = mix(theme.ground_floor, theme.ground_mid, 0.45 + 0.28 * h)
            base = tint(base, 0.95 - 0.07 * r)
            col = mix(base, theme.ground_edge, 0.10 * h2)
            for off in (0, -TW):
                rect = pygame.Rect(x + 1 + off, y, 57, bh)
                if rect.right <= 0 or rect.left >= TW:
                    continue
                pygame.draw.rect(tile, col, rect)
                pygame.draw.rect(tile, mix(col, (255, 250, 235), 0.14), (rect.x + 1, rect.y + 1, rect.width - 2, 2))
                pygame.draw.rect(tile, tint(col, 0.62), (rect.x + 1, rect.y + bh - 3, rect.width - 2, 3))
                if h2 > 0.70:
                    cx = rect.x + 12 + int(h * 30)
                    cy = rect.y + 8 + int(h2 * 6)
                    pygame.draw.line(tile, tint(col, 0.55), (cx, cy), (cx + 8, cy + 5), 1)
                    pygame.draw.line(tile, tint(col, 0.55), (cx + 8, cy + 5), (cx + 5, cy + 10), 1)
    # top slab
    pygame.draw.rect(tile, theme.ground_edge, (0, 0, TW, 12))
    pygame.draw.rect(tile, theme.ground_hi, (0, 0, TW, 2))
    pygame.draw.rect(tile, mix(theme.ground_edge, theme.ground_hi, 0.55), (0, 2, TW, 1))
    pygame.draw.rect(tile, mix(theme.ground_mid, theme.ground_edge, 0.45), (0, 3, TW, 4))
    pygame.draw.rect(tile, mix(theme.ground_edge, theme.ground_dark, 0.58), (0, 10, TW, 2))
    for x in range(0, TW, 60):
        h = hash01(x, 1, hue_shift + 17)
        xx = x + int(h * 20)
        pygame.draw.line(tile, mix(theme.ground_edge, theme.ground_mid, 0.55), (xx, 4), (xx, 10), 1)
    # bottom darkening lines
    for i, yy in enumerate(range(TH - 8, TH)):
        pygame.draw.line(tile, mix(theme.ground_dark, (0, 0, 0), 0.35 + 0.04 * i), (0, yy), (TW, yy))
    _TEXTURE_CACHE[key] = tile
    return tile


def _make_near_tile(theme: Theme) -> pygame.Surface:
    key = ("near", id(theme))
    surf = _TEXTURE_CACHE.get(key)
    if surf is not None:
        return surf
    BW, BAY_W, TILE_H = 288, 288, 132
    tile = pygame.Surface((BAY_W, TILE_H), pygame.SRCALPHA)
    near = theme.near
    trim = theme.near_trim
    subtle = mix(near, trim, 0.45)
    # crenellations
    for i in range(8):
        x = i * 36 + 2
        pygame.draw.rect(tile, near, (x, 0, 22, 22))
        pygame.draw.rect(tile, mix(trim, (255, 255, 255), 0.05), (x, 0, 22, 2))
        pygame.draw.rect(tile, mix(near, trim, 0.5), (x + 20, 3, 2, 19))
    # body
    pygame.draw.rect(tile, near, (0, 20, BW, TILE_H - 20))
    pygame.draw.rect(tile, trim, (0, 20, BW, 3))
    # brick courses
    for j, y in enumerate(range(42, TILE_H - 4, 24)):
        pygame.draw.line(tile, subtle, (0, y), (BW, y), 2)
        offset = 0 if j % 2 == 0 else 26
        for x in range(offset, BW, 52):
            pygame.draw.line(tile, subtle, (x, y), (x, y + 24), 2)
    # corner diamonds on the piers
    for cx, cy in ((26, 48), (262, 48)):
        pts = [(cx, cy - 6), (cx + 5, cy), (cx, cy + 6), (cx - 5, cy)]
        pygame.draw.polygon(tile, mix(trim, theme.ground_edge, 0.35), pts)
        pygame.draw.polygon(tile, tuple(subtle), pts, 1)
    # arch frame and opening
    outer = arch_points(144, 80, 82, 34, TILE_H)
    inner = arch_points(144, 66, 86, 46, TILE_H)
    pygame.draw.polygon(tile, trim, outer)
    pygame.draw.polygon(tile, (0, 0, 0, 0), inner)
    # soft inner lintel shading along the top of the opening
    shade = arch_points(144, 66, 86, 46, TILE_H)
    for i in range(len(shade) - 2):
        pygame.draw.line(tile, mix(trim, (0, 0, 0), 0.35), shade[i], shade[i + 1], 2)
    # keystone
    ks = [(144, 25), (152, 36), (144, 47), (136, 36)]
    pygame.draw.polygon(tile, mix(trim, theme.ground_edge, 0.55), ks)
    pygame.draw.polygon(tile, mix(trim, (0, 0, 0), 0.4), ks, 1)
    _TEXTURE_CACHE[key] = tile
    return tile


def _make_hud_bar() -> pygame.Surface:
    surf = pygame.Surface((W, 88), pygame.SRCALPHA)
    for y in range(88):
        if y < 58:
            a = 232
        else:
            a = int(232 * (1.0 - (y - 58) / 30.0) ** 1.6)
        pygame.draw.line(surf, (8, 10, 24, a), (0, y), (W, y))
    # soft top edge
    pygame.draw.line(surf, (26, 32, 62, 150), (0, 0), (W, 0))
    # gold hairline under the bar
    pygame.draw.line(surf, (224, 190, 120, 95), (0, 61), (W, 61))
    pygame.draw.line(surf, (224, 190, 120, 38), (0, 62), (W, 62))
    for x in (196, 356, 684, 850):
        pygame.draw.rect(surf, (224, 190, 120, 62), (x - 1, 17, 2, 30))
    return surf


def _make_dim_overlay(alpha: int = 150) -> pygame.Surface:
    surf = pygame.Surface((W, H), pygame.SRCALPHA)
    surf.fill((4, 5, 14, alpha))
    return surf


def _make_vignette() -> pygame.Surface:
    nw, nh = 160, 100
    small = pygame.Surface((nw, nh), pygame.SRCALPHA)
    for y in range(nh):
        for x in range(nw):
            dx = (x + 0.5) / nw * 2.0 - 1.0
            dy = (y + 0.5) / nh * 2.0 - 1.0
            d = math.sqrt(dx * dx * 0.85 + dy * dy * 0.95)
            a = int(clamp((d - 0.55) / 0.75, 0.0, 1.0) ** 1.5 * 128)
            small.set_at((x, y), (4, 5, 16, a))
    return pygame.transform.smoothscale(small, (W, H))


def _make_vignette_red() -> pygame.Surface:
    nw, nh = 160, 100
    small = pygame.Surface((nw, nh), pygame.SRCALPHA)
    for y in range(nh):
        for x in range(nw):
            dx = (x + 0.5) / nw * 2.0 - 1.0
            dy = (y + 0.5) / nh * 2.0 - 1.0
            d = clamp((math.sqrt(dx * dx + dy * dy) - 0.15) / 1.1, 0.0, 1.0)
            a = int(60 + 150 * d)
            small.set_at((x, y), (232, 36, 44, a))
    return pygame.transform.smoothscale(small, (W, H))


def make_panel_bg(w: int, h: int, radius: int = 18) -> tuple[pygame.Surface, int]:
    """Panel with soft shadow, rounded corners and a double gold border."""
    margin = 26
    surf = pygame.Surface((w + margin * 2, h + margin * 2), pygame.SRCALPHA)
    for spread, alpha, yoff in ((15, 18, 6), (10, 24, 8), (5, 34, 9)):
        rr = pygame.Rect(margin - spread + 3, margin - spread + yoff, w + spread * 2 - 6, h + spread * 2 - 6)
        pygame.draw.rect(surf, (0, 0, 0, alpha), rr, border_radius=radius + spread)
    body = pygame.Rect(margin, margin, w, h)
    pygame.draw.rect(surf, (11, 14, 32, 240), body, border_radius=radius)
    # lighter top half for depth
    sheen = pygame.Surface((w - 24, 120), pygame.SRCALPHA)
    for y in range(120):
        a = int(20 * (1.0 - y / 120.0) ** 1.5)
        pygame.draw.line(sheen, (120, 140, 220, a), (0, y), (w - 24, y))
    surf.blit(sheen, (margin + 12, margin + 10))
    pygame.draw.rect(surf, (255, 214, 115, 255), body, width=2, border_radius=radius)
    inner = body.inflate(-10, -10)
    pygame.draw.rect(surf, (156, 126, 76, 190), inner, width=1, border_radius=max(4, radius - 5))
    # corner diamonds
    for cx, cy in ((inner.left + 2, inner.top + 2), (inner.right - 2, inner.top + 2), (inner.left + 2, inner.bottom - 2), (inner.right - 2, inner.bottom - 2)):
        pts = [(cx, cy - 4), (cx + 4, cy), (cx, cy + 4), (cx - 4, cy)]
        pygame.draw.polygon(surf, (255, 214, 115), pts)
    return surf, margin


def make_window_icon() -> pygame.Surface:
    surf = pygame.Surface((32, 32), pygame.SRCALPHA)
    pygame.draw.rect(surf, (12, 16, 38), (0, 0, 32, 32), border_radius=7)
    pygame.draw.rect(surf, GOLD, (1, 1, 30, 30), width=2, border_radius=6)
    gem = get_gem_sprite(20)
    surf.blit(gem, gem.get_rect(center=(16, 17)))
    return surf


# --------------------------------------------------------------------------
# Sound: tiny synthesised effects, optional when no audio device exists
# --------------------------------------------------------------------------


class SoundBank:
    def __init__(self) -> None:
        self.enabled = False
        self.rate = 44100
        self.channels = 1
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        self._rng = random.Random(7)
        try:
            info = pygame.mixer.get_init()
            if info is None:
                pygame.mixer.init(44100, -16, 1, 512)
                info = pygame.mixer.get_init()
            if info is None:
                return
            self.rate, fmt, self.channels = info
            if fmt != -16:
                return
            self.enabled = True
            for name, notes in self._recipes().items():
                self.sounds[name] = self._build(notes)
                self.sounds[name].set_volume(0.55)
        except (pygame.error, ValueError, TypeError):
            self.enabled = False
            self.sounds = {}

    def _recipes(self):
        return {
            "jump": [(330, 760, 0.13, 0.22, "sine", 1.5)],
            "slide": [(150, 80, 0.17, 0.16, "noise", 2.0)],
            "gem": [(1046, 1046, 0.055, 0.17, "tri", 1.2), (1568, 1568, 0.12, 0.17, "tri", 1.8)],
            "potion": [(784, 784, 0.07, 0.16, "tri", 1.2), (988, 988, 0.07, 0.16, "tri", 1.2), (1319, 1319, 0.16, 0.16, "tri", 1.8)],
            "hurt": [(230, 85, 0.22, 0.24, "square", 1.3), (0, 0, 0.10, 0.16, "noise", 2.0)],
            "fall": [(320, 55, 0.55, 0.24, "tri", 0.9)],
            "zone": [(523, 523, 0.10, 0.13, "tri", 1.4), (659, 659, 0.10, 0.13, "tri", 1.4), (784, 784, 0.10, 0.13, "tri", 1.4), (1046, 1046, 0.26, 0.14, "tri", 1.8)],
            "start": [(392, 523, 0.11, 0.15, "tri", 1.3), (523, 784, 0.17, 0.15, "tri", 1.6)],
            "pause": [(560, 400, 0.09, 0.12, "sine", 1.3)],
        }

    def _build(self, notes) -> pygame.mixer.Sound:
        rate = self.rate
        channels = max(1, self.channels)
        samples = array.array("h")
        two_pi = math.tau
        for f0, f1, dur, vol, wave, decay in notes:
            n = max(1, int(rate * dur))
            phase = 0.0
            for i in range(n):
                u = i / max(1, n - 1)
                env = (1.0 - u) ** decay
                if u < 0.04:
                    env *= u / 0.04
                if wave == "noise":
                    s = self._rng.uniform(-1.0, 1.0)
                else:
                    f = f0 + (f1 - f0) * u
                    phase += two_pi * f / rate
                    if wave == "sine":
                        s = math.sin(phase)
                    elif wave == "tri":
                        s = 2.0 / math.pi * math.asin(math.sin(phase))
                    else:
                        s = 1.0 if math.sin(phase) >= 0.0 else -1.0
                val = int(clamp(s * vol * env, -1.0, 1.0) * 32767)
                for _ in range(channels):
                    samples.append(val)
        return pygame.mixer.Sound(buffer=samples.tobytes())

    def play(self, name: str) -> None:
        if not self.enabled:
            return
        snd = self.sounds.get(name)
        if snd is not None:
            try:
                snd.play()
            except pygame.error:
                pass


# --------------------------------------------------------------------------
# Text
# --------------------------------------------------------------------------

FONT_SPECS = {
    "title": (FONT_SERIF, 39, True),
    "h1": (FONT_SERIF, 35, True),
    "h2": (FONT_SERIF, 31, True),
    "h3": (FONT_SERIF, 22, True),
    "serif": (FONT_SERIF, 19, False),
    "serif_b": (FONT_SERIF, 19, True),
    "zone": (FONT_SERIF, 18, True),
    "zone_big": (FONT_SERIF, 28, True),
    "body": (FONT_SANS, 17, False),
    "body_b": (FONT_SANS, 17, True),
    "small": (FONT_SANS, 15, False),
    "tiny": (FONT_SANS, 12, True),
    "key": (FONT_SANS, 14, True),
    "num": (FONT_NUM, 27, True),
    "sub": (FONT_SANS, 18, True),
    "float": (FONT_SANS, 20, True),
    "hud_tiny": (FONT_SANS, 11, True),
}


class UI:
    def __init__(self) -> None:
        self.fonts = {k: pygame.font.SysFont(fam, size, bold=bold) for k, (fam, size, bold) in FONT_SPECS.items()}
        self.cache: dict = {}
        self.wcache: dict = {}

    def width(self, text: str, key: str, spacing: float = 0.0) -> int:
        ck = (text, key, spacing)
        w = self.wcache.get(ck)
        if w is None:
            font = self.fonts[key]
            if spacing:
                w = sum(font.size(ch)[0] for ch in text) + int(spacing * max(0, len(text) - 1))
            else:
                w = font.size(text)[0]
            self.wcache[ck] = w
        return w

    def _image(self, text: str, key: str, color, spacing: float = 0.0) -> pygame.Surface:
        ck = (text, key, tuple(color), spacing)
        img = self.cache.get(ck)
        if img is not None:
            return img
        font = self.fonts[key]
        if spacing:
            glyphs = [font.render(ch, True, color) for ch in text]
            w = sum(g.get_width() for g in glyphs) + int(spacing * max(0, len(text) - 1))
            h = font.get_height()
            img = pygame.Surface((max(1, w), h), pygame.SRCALPHA)
            x = 0.0
            for ch, g in zip(text, glyphs):
                img.blit(g, (int(round(x)), 0))
                x += g.get_width() + spacing
        else:
            img = font.render(text, True, color)
        if len(self.cache) > 900:
            self.cache.clear()
        self.cache[ck] = img
        return img

    def draw(self, surf, text, key, color, *, center=None, midleft=None, midright=None, topleft=None,
             spacing: float = 0.0, alpha: int = 255, shadow=None, shadow_off=(2, 3)) -> None:
        if not text:
            return
        img = self._image(text, key, color, spacing)

        def pos(rect):
            if center is not None:
                rect.center = (int(round(center[0])), int(round(center[1])))
            elif midleft is not None:
                rect.midleft = (int(round(midleft[0])), int(round(midleft[1])))
            elif midright is not None:
                rect.midright = (int(round(midright[0])), int(round(midright[1])))
            else:
                rect.topleft = (int(round(topleft[0])), int(round(topleft[1])))
            return rect.topleft

        if shadow is not None:
            simg = self._image(text, key, shadow, spacing)
            if alpha < 255:
                simg = simg.copy()
                simg.set_alpha(alpha)
            sx, sy = pos(simg.get_rect())
            surf.blit(simg, (sx + shadow_off[0], sy + shadow_off[1]))
        if alpha < 255:
            img = img.copy()
            img.set_alpha(alpha)
        surf.blit(img, pos(img.get_rect()))


# --------------------------------------------------------------------------
# Hero art: vector drawing, supersampled, cached animation frames
# --------------------------------------------------------------------------

HERO_CANVAS_W, HERO_CANVAS_H = 176, 142
HERO_ORIGIN_X, HERO_ORIGIN_Y = 88, 124   # feet centre inside the design canvas
HERO_SCALE = 0.68
HERO_SS = 2

H_OUT = (28, 18, 36)
H_PAL = {
    "outline": H_OUT,
    "skin": (228, 170, 118),
    "skin_d": (188, 128, 86),
    "skin_hi": (244, 196, 150),
    "turban": (246, 235, 211),
    "turban_d": (202, 183, 150),
    "turban_hi": (255, 250, 238),
    "robe": (248, 243, 232),
    "robe_d": (204, 196, 180),
    "robe_hi": (255, 252, 244),
    "sash": (230, 62, 80),
    "sash_d": (160, 36, 58),
    "sash_hi": (255, 130, 138),
    "gold": (255, 208, 104),
    "pants": (54, 66, 106),
    "pants_d": (36, 46, 80),
    "pants_hi": (84, 100, 150),
    "boot": (100, 58, 36),
    "boot_d": (72, 40, 28),
    "boot_hi": (146, 94, 58),
}


class _HP:
    """Painter in hero design units, scaled by the supersample factor."""

    def __init__(self, surf: pygame.Surface, ss: int) -> None:
        self.s = surf
        self.ss = ss
        self.ox = HERO_ORIGIN_X * ss
        self.oy = HERO_ORIGIN_Y * ss

    def pt(self, p):
        return (self.ox + p[0] * self.ss, self.oy + p[1] * self.ss)

    def W(self, v: float) -> int:
        return max(1, int(round(v * self.ss)))

    def cap(self, color, a, b, width: float) -> None:
        A = self.pt(a)
        B = self.pt(b)
        w = self.W(width)
        pygame.draw.line(self.s, color, A, B, w)
        r = max(1, w // 2)
        for P in (A, B):
            pygame.draw.circle(self.s, color, (int(round(P[0])), int(round(P[1]))), r)

    def chain(self, pts, widths, color, outline=None, extra: float = 4.2) -> None:
        if outline is not None:
            for i, w in enumerate(widths):
                self.cap(outline, pts[i], pts[i + 1], w + extra)
        for i, w in enumerate(widths):
            self.cap(color, pts[i], pts[i + 1], w)

    def circle(self, color, c, r: float) -> None:
        P = self.pt(c)
        pygame.draw.circle(self.s, color, (int(round(P[0])), int(round(P[1]))), self.W(r))

    def ocircle(self, color, c, r: float, outline=None, extra: float = 2.2) -> None:
        if outline is not None:
            self.circle(outline, c, r + extra)
        self.circle(color, c, r)

    def ellipse(self, color, c, rw: float, rh: float) -> None:
        cx, cy = self.pt(c)
        rect = pygame.Rect(int(round(cx - rw * self.ss)), int(round(cy - rh * self.ss)), self.W(2 * rw), self.W(2 * rh))
        pygame.draw.ellipse(self.s, color, rect)

    def oellipse(self, color, c, rw: float, rh: float, outline=None, extra: float = 2.0) -> None:
        if outline is not None:
            self.ellipse(outline, c, rw + extra, rh + extra)
        self.ellipse(color, c, rw, rh)

    def poly(self, color, pts, outline=None, extra: float = 2.2) -> None:
        conv = [self.pt(p) for p in pts]
        if outline is not None:
            w = self.W(extra * 2.0)
            for i in range(len(conv)):
                A = conv[i]
                B = conv[(i + 1) % len(conv)]
                pygame.draw.line(self.s, outline, A, B, w)
                pygame.draw.circle(self.s, outline, (int(round(A[0])), int(round(A[1]))), max(1, w // 2))
        pygame.draw.polygon(self.s, color, conv)


def _leg_from_angles(hip, theta: float, bend: float, l1: float = 18.5, l2: float = 18.5):
    knee = (hip[0] + math.sin(theta) * l1, hip[1] + math.cos(theta) * l1)
    t2 = theta - bend
    ankle = (knee[0] + math.sin(t2) * l2, knee[1] + math.cos(t2) * l2)
    ta = t2 + math.radians(62.0)
    toe = (ankle[0] + math.sin(ta) * 8.5, ankle[1] + math.cos(ta) * 8.5)
    return [hip, knee, ankle], [ankle, toe], ankle


def _arm_from_swing(sh, sw: float):
    theta = sw * math.radians(36.0)
    bend = math.radians(82.0 + 20.0 * max(0.0, -sw))
    elbow = (sh[0] + math.sin(theta) * 12.5, sh[1] + math.cos(theta) * 12.5)
    wtheta = theta + bend
    wrist = (elbow[0] + math.sin(wtheta) * 9.6, elbow[1] + math.cos(wtheta) * 9.6)
    hand = (wrist[0] + math.sin(wtheta) * 3.8, wrist[1] + math.cos(wtheta) * 3.8)
    return [sh, elbow, wrist, hand]


class HeroRenderer:
    def __init__(self) -> None:
        self.out_w = int(round(HERO_CANVAS_W * HERO_SCALE))
        self.out_h = int(round(HERO_CANVAS_H * HERO_SCALE))
        self.origin = (int(round(HERO_ORIGIN_X * HERO_SCALE)), int(round(HERO_ORIGIN_Y * HERO_SCALE)))
        self.cache: dict = {}
        self.pal = H_PAL

    # ----- public ---------------------------------------------------------

    def sprite(self, pose: str, phase: float = 0.0, vy: float = 0.0) -> pygame.Surface:
        if pose == "run":
            n = 36
            k = int(round((phase % math.tau) / (math.tau / n))) % n
            key = ("run", k)
            phase = k * math.tau / n
        elif pose == "jump":
            rising = vy > 0.0
            key = ("jump", rising)
        else:
            key = (pose, 0)
        spr = self.cache.get(key)
        if spr is None:
            spr = self._build(pose, phase, vy)
            self.cache[key] = spr
        return spr

    # ----- building -------------------------------------------------------

    def _build(self, pose: str, phase: float, vy: float) -> pygame.Surface:
        big = pygame.Surface((HERO_CANVAS_W * HERO_SS, HERO_CANVAS_H * HERO_SS), pygame.SRCALPHA)
        hp = _HP(big, HERO_SS)
        if pose == "run":
            self._draw_run(hp, phase)
        elif pose == "jump":
            self._draw_jump(hp, vy)
        elif pose == "slide":
            self._draw_slide(hp)
        else:
            self._draw_fallen(hp)
        return pygame.transform.smoothscale(big, (self.out_w, self.out_h))

    # ----- shared parts ---------------------------------------------------

    def _scarf(self, hp: _HP, base, length: float, wave: float, droop: float, tilt: float, widths=(9.2, 8.0, 6.8, 5.6, 4.6, 3.8)) -> None:
        pts = [base]
        n = len(widths)
        for i in range(1, n + 1):
            t = i / n
            x = base[0] - length * t
            y = base[1] + tilt * t + droop * t * t + math.sin(wave - t * 4.4) * (1.8 + 5.2 * t)
            pts.append((x, y))
        out = self.pal["outline"]
        for i, w in enumerate(widths):
            hp.cap(out, pts[i], pts[i + 1], w + 3.4)
        for i, w in enumerate(widths):
            hp.cap(self.pal["sash"], pts[i], pts[i + 1], w)
        # highlight along the first part of the cloth
        hp.chain(pts[:3], [1.8, 1.6], self.pal["sash_hi"])

    def _draw_arm(self, hp: _HP, pts, back: bool) -> None:
        pal = self.pal
        out = pal["outline"]
        sleeve = pal["robe_d"] if back else pal["robe"]
        skin = pal["skin_d"] if back else pal["skin"]
        hp.chain(pts[:3], [7.6, 7.0], sleeve, outline=out, extra=4.2)
        if not back:
            hp.chain([pts[0], pts[1]], [2.2], pal["robe_hi"])
        ex, ey = pts[1]
        wx, wy = pts[2]
        dx, dy = wx - ex, wy - ey
        L = math.hypot(dx, dy) or 1.0
        ux, uy = dx / L, dy / L
        cx, cy = wx - ux * 1.8, wy - uy * 1.8
        px, py = -uy, ux
        half = 3.6
        hp.chain(
            [(cx - px * half, cy - py * half), (cx + px * half, cy + py * half)],
            [2.8],
            pal["sash_d"] if back else pal["sash"],
            outline=out,
            extra=2.4,
        )
        hand = pts[3]
        hp.ocircle(skin, hand, 3.2, outline=out, extra=2.0)
        hp.circle(pal["skin"] if back else pal["skin_hi"], (hand[0] - 0.6, hand[1] - 0.7), 1.2)

    def _draw_leg(self, hp: _HP, upper, boot, back: bool) -> None:
        pal = self.pal
        out = pal["outline"]
        pants = pal["pants_d"] if back else pal["pants"]
        bootc = pal["boot_d"] if back else pal["boot"]
        hp.chain(upper, [10.0, 8.6], pants, outline=out, extra=4.2)
        if not back:
            mid = ((upper[0][0] + upper[1][0]) / 2 + 1.4, (upper[0][1] + upper[1][1]) / 2 - 1.0)
            hp.circle(pal["pants_hi"], mid, 1.6)
        hp.chain(boot, [7.6], bootc, outline=out, extra=4.0)
        if not back:
            mid = ((boot[0][0] + boot[1][0]) / 2 - 0.6, (boot[0][1] + boot[1][1]) / 2 - 1.0)
            hp.circle(pal["boot_hi"], mid, 1.5)

    def _draw_torso(self, hp: _HP, hip, shoulder, skirt: bool = True) -> None:
        pal = self.pal
        out = pal["outline"]
        if skirt:
            pts = [
                (hip[0] - 10.0, hip[1] - 3.0),
                (hip[0] + 10.0, hip[1] - 4.0),
                (hip[0] + 13.0, hip[1] + 10.0),
                (hip[0] + 3.0, hip[1] + 14.0),
                (hip[0] - 7.0, hip[1] + 9.0),
            ]
            hp.poly(pal["robe"], pts, outline=out, extra=2.2)
        hp.chain([hip, shoulder], [21.0], pal["robe"], outline=out, extra=4.4)
        # back shade and front highlight
        hp.chain([(hip[0] - 6.0, hip[1] - 6.0), (shoulder[0] - 5.0, shoulder[1] + 5.0)], [5.0], pal["robe_d"])
        hp.chain([(hip[0] + 5.0, hip[1] - 8.0), (shoulder[0] + 4.0, shoulder[1] + 7.0)], [2.6], pal["robe_hi"])
        # diagonal sash
        sash_top = (shoulder[0] - 7.0, shoulder[1] + 6.0)
        sash_bot = (hip[0] + 7.0, hip[1] - 3.0)
        hp.chain([sash_top, sash_bot], [6.0], pal["sash"], outline=out, extra=3.4)
        hp.chain([(sash_top[0] - 1.4, sash_top[1] + 2.0), (sash_bot[0] - 2.0, sash_bot[1] - 5.0)], [1.8], pal["sash_hi"])
        # belt and buckle
        belt_l = (hip[0] - 10.0, hip[1] - 1.0)
        belt_r = (hip[0] + 10.0, hip[1] - 2.6)
        hp.chain([belt_l, belt_r], [5.6], pal["sash"], outline=out, extra=3.2)
        hp.ocircle(pal["gold"], (hip[0] + 6.0, hip[1] - 2.0), 3.2, outline=out, extra=1.8)
        hp.circle((255, 246, 205), (hip[0] + 5.2, hip[1] - 2.8), 1.2)

    def _draw_collar(self, hp: _HP, shoulder) -> None:
        pal = self.pal
        hp.chain(
            [(shoulder[0] - 8.5, shoulder[1] - 2.5), (shoulder[0] + 6.0, shoulder[1] - 3.6)],
            [6.0],
            pal["sash"],
            outline=pal["outline"],
            extra=3.2,
        )
        hp.chain([(shoulder[0] - 5.5, shoulder[1] - 3.8), (shoulder[0] + 2.5, shoulder[1] - 4.8)], [1.7], pal["sash_hi"])

    def _draw_head(self, hp: _HP, head, fallen: bool = False) -> None:
        pal = self.pal
        out = pal["outline"]
        hx, hy = head
        # plume behind the turban
        hp.chain([(hx - 4.0, hy - 11.8), (hx - 8.6, hy - 17.6), (hx - 4.8, hy - 23.4)], [3.2, 2.2], pal["turban"], outline=out, extra=2.8)
        hp.ocircle(pal["gold"], (hx - 4.0, hy - 11.6), 2.2, outline=out, extra=1.6)
        # little hair tuft at the nape
        hp.circle(out, (hx - 8.6, hy + 5.2), 4.6)
        hp.circle((52, 34, 36), (hx - 8.6, hy + 5.2), 3.2)
        # ear
        hp.ocircle(pal["skin_d"], (hx - 8.0, hy + 1.4), 2.6, outline=out, extra=1.8)
        # face
        hp.ocircle(pal["skin"], (hx, hy), 10.0, outline=out, extra=2.2)
        # jaw shade
        hp.ellipse(pal["skin_d"], (hx - 3.6, hy + 5.4), 3.6, 2.4)
        # nose
        hp.ocircle(pal["skin"], (hx + 9.2, hy + 2.0), 3.0, outline=out, extra=1.8)
        if fallen:
            hp.chain([(hx + 2.8, hy - 1.8), (hx + 6.6, hy + 1.8)], [1.9], out)
            hp.chain([(hx + 6.6, hy - 1.8), (hx + 2.8, hy + 1.8)], [1.9], out)
        else:
            hp.circle(out, (hx + 4.8, hy + 0.3), 1.9)
            hp.circle((250, 242, 228), (hx + 5.4, hy - 0.3), 0.7)
            hp.chain([(hx + 2.2, hy - 3.1), (hx + 7.6, hy - 3.5)], [1.8], out)
            hp.chain([(hx + 4.0, hy + 5.6), (hx + 8.0, hy + 5.2)], [1.6], (116, 60, 54))
        # turban
        tc = (hx - 2.2, hy - 6.6)
        hp.oellipse(pal["turban"], tc, 13.8, 9.0, outline=out, extra=2.2)
        hp.ellipse(pal["turban_d"], (tc[0] - 3.2, tc[1] + 4.0), 9.0, 3.2)
        hp.chain([(tc[0] - 7.0, tc[1] - 2.6), (tc[0] + 0.5, tc[1] - 3.8), (tc[0] + 7.5, tc[1] - 2.0)], [2.2], pal["turban_hi"])
        # forehead band and jewel
        hp.chain([(hx - 8.0, hy - 1.2), (hx + 7.8, hy - 2.6)], [5.0], pal["sash"], outline=out, extra=3.2)
        hp.ocircle(pal["gold"], (hx + 8.0, hy - 2.6), 2.4, outline=out, extra=1.6)
        hp.circle(pal["sash_hi"], (hx + 8.0, hy - 2.6), 1.0)

    # ----- poses ----------------------------------------------------------

    def _draw_run(self, hp: _HP, phase: float) -> None:
        pal = self.pal
        bob = -2.0 * abs(math.sin(phase))
        hip = (0.0, -40.0 + bob)
        shoulder = (5.0, -71.0 + bob)
        self._scarf(hp, (shoulder[0] - 3.5, shoulder[1] - 3.0), 58.0, phase, 8.0, 4.0)
        # arms swing opposite to the legs
        s = math.sin(phase)
        arms = []
        for sw, off in ((-s, -1.8), (s, 1.8)):
            sh = (shoulder[0] + off, shoulder[1] + 2.0 + (1.2 if off > 0 else 0.0))
            pts = _arm_from_swing(sh, sw)
            arms.append((pts[3][0], pts))
        arms.sort(key=lambda a: a[0])
        self._draw_arm(hp, arms[0][1], back=True)
        # legs
        legs = []
        for ph in (phase, phase + math.pi):
            sw = math.sin(ph)
            theta = sw * math.radians(42.0)
            bend = math.radians(10.0) + math.radians(46.0) * max(0.0, -sw) ** 1.1
            upper, boot, ankle = _leg_from_angles(hip, theta, bend)
            legs.append((ankle[0], upper, boot))
        legs.sort(key=lambda l: l[0])
        self._draw_leg(hp, legs[0][1], legs[0][2], back=True)
        self._draw_leg(hp, legs[1][1], legs[1][2], back=False)
        self._draw_torso(hp, hip, shoulder)
        self._draw_collar(hp, shoulder)
        self._draw_arm(hp, arms[1][1], back=False)
        self._draw_head(hp, (shoulder[0] + 4.8, shoulder[1] - 14.5))

    def _draw_jump(self, hp: _HP, vy: float) -> None:
        rising = vy > 0.0
        hip = (0.0, -42.0)
        shoulder = (5.0, -73.0)
        self._scarf(hp, (shoulder[0] - 3.5, shoulder[1] - 3.0), 60.0, 1.4, 3.0 if rising else 9.0, 6.0 if rising else -4.0)
        if rising:
            back_ang, back_bend = math.radians(-38.0), math.radians(78.0)
            front_ang, front_bend = math.radians(52.0), math.radians(62.0)
            arm_ang_b, arm_bend_b = math.radians(-115.0), math.radians(38.0)
            arm_ang_f, arm_bend_f = math.radians(105.0), math.radians(40.0)
        else:
            back_ang, back_bend = math.radians(-42.0), math.radians(52.0)
            front_ang, front_bend = math.radians(46.0), math.radians(22.0)
            arm_ang_b, arm_bend_b = math.radians(-98.0), math.radians(26.0)
            arm_ang_f, arm_bend_f = math.radians(82.0), math.radians(30.0)

        def arm(sh, ang, bend):
            elbow = (sh[0] + math.sin(ang) * 12.5, sh[1] + math.cos(ang) * 12.5)
            t2 = ang + bend
            wrist = (elbow[0] + math.sin(t2) * 9.6, elbow[1] + math.cos(t2) * 9.6)
            hand = (wrist[0] + math.sin(t2) * 3.8, wrist[1] + math.cos(t2) * 3.8)
            return [sh, elbow, wrist, hand]

        back_arm = arm((shoulder[0] - 2.4, shoulder[1] + 3.0), arm_ang_b, arm_bend_b)
        front_arm = arm((shoulder[0] + 2.4, shoulder[1] + 2.4), arm_ang_f, arm_bend_f)
        self._draw_arm(hp, back_arm, back=True)
        b_up, b_boot, _ = _leg_from_angles(hip, back_ang, back_bend)
        f_up, f_boot, _ = _leg_from_angles((hip[0] + 1.5, hip[1]), front_ang, front_bend)
        self._draw_leg(hp, b_up, b_boot, back=True)
        self._draw_leg(hp, f_up, f_boot, back=False)
        self._draw_torso(hp, hip, shoulder)
        self._draw_collar(hp, shoulder)
        self._draw_arm(hp, front_arm, back=False)
        self._draw_head(hp, (shoulder[0] + 4.8, shoulder[1] - 14.5))

    def _draw_slide(self, hp: _HP) -> None:
        pal = self.pal
        out = pal["outline"]
        hip = (-5.0, -11.5)
        shoulder = (12.0, -19.5)
        head = (28.5, -27.0)
        self._scarf(hp, (shoulder[0] - 3.0, shoulder[1] - 2.5), 60.0, 2.2, 5.0, -1.0)
        # trailing arm behind the torso
        bsh = (shoulder[0] - 2.0, shoulder[1] + 2.5)
        bel = (bsh[0] - 10.0, bsh[1] + 1.0)
        bwr = (bel[0] - 8.6, bel[1] + 3.2)
        bhand = (bwr[0] - 3.4, bwr[1] + 1.2)
        self._draw_arm(hp, [bsh, bel, bwr, bhand], back=True)
        # tucked far leg and reaching near leg
        far_up = [(hip[0] - 1.0, hip[1] + 0.5), (8.5, -5.2), (2.0, -3.0)]
        far_boot = [(2.0, -3.0), (-4.5, -3.6)]
        near_up = [(hip[0] + 0.5, hip[1] - 0.6), (13.0, -8.6), (28.0, -6.6)]
        near_boot = [(28.0, -6.6), (35.0, -4.4)]
        self._draw_leg(hp, far_up, far_boot, back=True)
        self._draw_leg(hp, near_up, near_boot, back=False)
        # tunic tail behind the body
        tail = [(-14.0, -18.5), (2.0, -19.0), (8.0, -3.5), (-10.0, -3.0), (-19.0, -9.5)]
        hp.poly(pal["robe"], tail, outline=out, extra=2.2)
        # torso
        hp.chain([hip, shoulder], [20.0], pal["robe"], outline=out, extra=4.4)
        hp.chain([(hip[0] - 1.0, hip[1] - 6.5), (shoulder[0] - 2.0, shoulder[1] + 5.0)], [4.6], pal["robe_d"])
        hp.chain([(hip[0] + 5.0, hip[1] - 0.5), (shoulder[0] + 4.0, shoulder[1] + 5.5)], [2.5], pal["robe_hi"])
        # sash across the torso and belt at the hip
        top = (shoulder[0] - 6.0, shoulder[1] - 4.0)
        bot = (hip[0] + 3.0, hip[1] + 2.0)
        hp.chain([top, bot], [5.8], pal["sash"], outline=out, extra=3.4)
        hp.chain([(top[0] + 1.5, top[1] + 3.0), (bot[0] + 1.0, bot[1] - 2.0)], [1.7], pal["sash_hi"])
        belt_a = (hip[0] - 7.0, hip[1] - 5.5)
        belt_b = (hip[0] + 9.0, hip[1] + 2.5)
        hp.chain([belt_a, belt_b], [5.4], pal["sash"], outline=out, extra=3.2)
        hp.ocircle(pal["gold"], (hip[0] + 7.0, hip[1] + 1.4), 3.0, outline=out, extra=1.8)
        # collar
        hp.chain([(shoulder[0] + 1.0, shoulder[1] - 3.6), (shoulder[0] + 11.0, shoulder[1] - 4.6)], [5.8], pal["sash"], outline=out, extra=3.2)
        # leading arm reaches forward
        fsh = (shoulder[0] + 2.0, shoulder[1] + 2.0)
        fel = (fsh[0] + 10.0, fsh[1] + 5.6)
        fwr = (fel[0] + 8.6, fel[1] + 1.6)
        fhand = (fwr[0] + 3.4, fwr[1] + 0.4)
        self._draw_arm(hp, [fsh, fel, fwr, fhand], back=False)
        self._draw_head(hp, head)

    def _draw_fallen(self, hp: _HP) -> None:
        pal = self.pal
        out = pal["outline"]
        hip = (8.0, -9.5)
        shoulder = (-21.0, -14.5)
        head = (-34.0, -19.5)
        self._scarf(hp, (shoulder[0] - 2.0, shoulder[1] - 1.0), 44.0, 0.4, -1.0, 8.0)
        # far arm flung back
        bsh = (-19.0, -11.5)
        bel = (-26.0, -4.0)
        bwr = (-34.0, -4.0)
        bhand = (-37.5, -5.5)
        self._draw_arm(hp, [bsh, bel, bwr, bhand], back=True)
        # legs: one bent up, one flat
        far_up = [(hip[0] - 1.0, hip[1] - 1.0), (21.0, -14.0), (28.0, -5.0)]
        far_boot = [(28.0, -5.0), (35.0, -4.0)]
        near_up = [(hip[0] + 0.5, hip[1] + 0.2), (25.0, -7.5), (42.0, -7.2)]
        near_boot = [(42.0, -7.2), (49.0, -5.2)]
        self._draw_leg(hp, far_up, far_boot, back=True)
        self._draw_leg(hp, near_up, near_boot, back=False)
        # tunic tail under the waist
        tail = [(hip[0] + 8.0, hip[1] - 8.0), (hip[0] - 6.0, hip[1] - 8.5), (hip[0] - 9.0, hip[1] + 4.5), (hip[0] + 7.0, hip[1] + 5.5)]
        hp.poly(pal["robe"], tail, outline=out, extra=2.2)
        # torso
        hp.chain([hip, shoulder], [20.0], pal["robe"], outline=out, extra=4.4)
        hp.chain([(hip[0] - 2.0, hip[1] + 4.5), (shoulder[0] + 2.0, shoulder[1] + 6.0)], [4.6], pal["robe_d"])
        # sash and belt
        top = (shoulder[0] + 4.0, shoulder[1] - 6.5)
        bot = (hip[0] - 2.0, hip[1] + 2.0)
        hp.chain([top, bot], [5.8], pal["sash"], outline=out, extra=3.4)
        belt_a = (hip[0] - 3.0, hip[1] - 8.5)
        belt_b = (hip[0] + 3.5, hip[1] + 6.5)
        hp.chain([belt_a, belt_b], [5.4], pal["sash"], outline=out, extra=3.2)
        hp.ocircle(pal["gold"], (hip[0] + 2.4, hip[1] - 2.0), 3.0, outline=out, extra=1.8)
        # collar at the neck
        hp.chain([(shoulder[0] - 1.0, shoulder[1] - 4.5), (shoulder[0] + 7.0, shoulder[1] - 0.5)], [5.8], pal["sash"], outline=out, extra=3.2)
        # near arm resting on the ground
        fsh = (-16.0, -12.0)
        fel = (-11.0, -3.5)
        fwr = (-2.0, -2.0)
        fhand = (3.0, -2.0)
        self._draw_arm(hp, [fsh, fel, fwr, fhand], back=False)
        self._draw_head(hp, head, fallen=True)


# --------------------------------------------------------------------------
# Entities
# --------------------------------------------------------------------------


@dataclass
class Player:
    x: float = 0.0
    y: float = 0.0
    vy: float = 0.0
    lives: int = START_LIVES
    sliding: bool = False
    slide_timer: float = 0.0
    invuln: float = 0.0


@dataclass
class Obstacle:
    kind: str
    x: float
    width: float


@dataclass
class Item:
    kind: str
    x: float
    h: int
    taken: bool = False


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    max_life: float
    size: float
    color: tuple
    grav: float
    kind: str = "dust"


@dataclass
class FloatText:
    x: float
    y: float
    text: str
    color: tuple
    life: float
    max_life: float


def make_orb_sprite(theme: Theme) -> pygame.Surface:
    r = theme.orb_radius
    ss = 2
    size = int(r * 2.8)
    big = pygame.Surface((size * ss, size * ss), pygame.SRCALPHA)
    c = big.get_width() / 2.0
    R = r * ss
    if theme.orb_kind == "crescent":
        pygame.draw.circle(big, theme.orb_color, (int(c), int(c)), int(R))
        for dx, dy, rr in ((-0.28, -0.12, 0.22), (0.0, -0.35, 0.12), (-0.05, 0.3, 0.16), (-0.42, 0.22, 0.1)):
            pygame.draw.circle(big, mix(theme.orb_color, (176, 164, 138), 0.45), (int(c + dx * R), int(c + dy * R)), max(1, int(rr * R)))
        cut = pygame.Surface((size * ss, size * ss), pygame.SRCALPHA)
        pygame.draw.circle(cut, (255, 255, 255, 255), (int(c + R * 0.44), int(c - R * 0.22)), int(R * 0.86))
        big.blit(cut, (0, 0), special_flags=pygame.BLEND_RGBA_SUB)
    else:
        pygame.draw.circle(big, mix(theme.orb_color, theme.orb_glow, 0.35), (int(c), int(c)), int(R))
        pygame.draw.circle(big, theme.orb_color, (int(c), int(c)), int(R * 0.84))
        pygame.draw.circle(big, mix(theme.orb_color, (255, 250, 230), 0.55), (int(c - R * 0.08), int(c - R * 0.08)), int(R * 0.5))
    return pygame.transform.smoothscale(big, (size, size))


class Game:
    def __init__(self, screen: pygame.Surface, best_path=None, rng_seed: Optional[int] = None) -> None:
        self.screen = screen
        self.best_path = Path(best_path) if best_path is not None else DEFAULT_BEST_FILE
        self.best = load_best(self.best_path)
        self.rng_seed = rng_seed
        self.running = True
        self.ui = UI()
        self.hero = HeroRenderer()
        self.sound = SoundBank()
        self.zones = ZONES
        self.sky_surfs = [make_vertical_gradient_sky(z) for z in ZONES]
        self.ground_tiles = [_make_ground_tile(z) for z in ZONES]
        self.near_tiles = [_make_near_tile(z) for z in ZONES]
        self.orb_sprites = [make_orb_sprite(z) for z in ZONES]
        self.hud_bar = _make_hud_bar()
        self.dim = _make_dim_overlay(150)
        self.vignette = _make_vignette()
        self._flash = _make_vignette_red()
        self.title_panel = make_panel_bg(TITLE_RECT.width, TITLE_RECT.height, 20)
        self.over_panel = make_panel_bg(OVER_RECT.width, OVER_RECT.height, 20)
        self.pause_panel = make_panel_bg(PAUSE_RECT.width, PAUSE_RECT.height, 18)
        self.scene = pygame.Surface((W, H))
        self.fx = pygame.Surface((W, H - FX_TOP), pygame.SRCALPHA)
        self.gate_surfs: dict[int, pygame.Surface] = {}
        self.far_cache: dict = {}
        self.star_blocks: dict = {}
        self.pit_cache: dict = {}
        # Build the hero animation frames up front so the first jump is smooth.
        for k in range(36):
            self.hero.sprite("run", k * math.tau / 36.0)
        self.hero.sprite("jump", 0.0, 500.0)
        self.hero.sprite("jump", 0.0, -500.0)
        self.hero.sprite("slide")
        self.hero.sprite("fallen")
        self.t = 0.0
        self.state_time = 0.0
        self.title_cam = 0.0
        self.title_dust_timer = 0.0
        self.reset_run()
        self.state = "title"
        self.theme = ZONES[0]
        self.active_zone_index = 0
        self.active_seed = 0

    # ----- run setup ------------------------------------------------------

    def reset_run(self) -> None:
        self.player = Player()
        self.cam_x = -HERO_X
        self.bonus = 0
        self.obstacles: list[Obstacle] = []
        self.items: list[Item] = []
        self.particles: list[Particle] = []
        self.floats: list[FloatText] = []
        self.rng = random.Random(self.rng_seed)
        self.next_spawn_x = 36.0 * UNIT
        self.last_kind: Optional[str] = None
        self.kind_streak = 0
        self.announce_timer = 0.0
        self.announce_text = ""
        self.hit_timer = 0.0
        self.dust_timer = 0.0
        self.final_score = 0
        self.final_dist = 0
        self.final_zone = ZONES[0].name
        self.final_ratio = 1.0
        self.new_best = False
        self.new_best_sound = False
        self.active_zone_index = 0
        self.active_seed = 0
        self.theme = ZONES[0]
        for x, h in ((9.0, 1), (12.0, 1), (15.0, 1), (18.0, 2), (21.0, 2)):
            self.items.append(Item("gem", x * UNIT, h))

    def start_run(self) -> None:
        self.reset_run()
        self.state = "playing"
        self.state_time = 0.0
        self.announce_text = self.theme.name
        self.announce_timer = 2.0
        self.sound.play("start")

    @property
    def speed(self) -> float:
        x = max(0.0, self.player.x)
        return BASE_SPEED + (MAX_SPEED - BASE_SPEED) * (1.0 - math.exp(-x / SPEED_EASE))

    # ----- input ----------------------------------------------------------

    def handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                return
            if event.type == pygame.KEYDOWN:
                self.on_key(event.key)
                if not self.running:
                    return

    def on_key(self, key: int) -> None:
        start_keys = {pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_UP, pygame.K_w}
        jump_keys = {pygame.K_SPACE, pygame.K_UP, pygame.K_w}
        slide_keys = {pygame.K_DOWN, pygame.K_s}
        pause_keys = {pygame.K_p, pygame.K_ESCAPE}
        if self.state == "title":
            if key in start_keys:
                self.start_run()
            elif key == pygame.K_q or key == pygame.K_ESCAPE:
                self.running = False
        elif self.state == "playing":
            if key in jump_keys:
                self.try_jump()
            elif key in slide_keys:
                self.try_slide()
            elif key in pause_keys:
                self.state = "paused"
                self.state_time = 0.0
                self.sound.play("pause")
            elif key == pygame.K_q:
                self.running = False
        elif self.state == "paused":
            if key in pause_keys or key in start_keys:
                self.state = "playing"
                self.state_time = 0.0
                self.sound.play("pause")
            elif key == pygame.K_q:
                self.running = False
        elif self.state == "gameover":
            if self.state_time >= RESTART_DELAY and (key in start_keys or key == pygame.K_r):
                self.start_run()
            elif key == pygame.K_q or key == pygame.K_ESCAPE:
                self.running = False

    def try_jump(self) -> None:
        p = self.player
        if p.y <= 1e-9:
            p.sliding = False
            p.slide_timer = 0.0
            p.vy = JUMP_V
            self.spawn_dust(3)
            self.sound.play("jump")

    def try_slide(self) -> None:
        p = self.player
        if p.y <= 1e-9 and not p.sliding:
            p.sliding = True
            p.slide_timer = SLIDE_TIME
            self.spawn_dust(2)
            self.sound.play("slide")

    # ----- simulation -----------------------------------------------------

    def update(self, dt: float) -> None:
        self.t += dt
        if self.state == "title":
            self.state_time += dt
            self.title_cam += TITLE_SCROLL * dt
            self.title_dust_timer -= dt
            if self.title_dust_timer <= 0.0:
                self.title_dust_timer = 0.085
                self._add_dust(self.title_cam + TITLE_HERO_X, self.zones[0], TITLE_SCROLL, 1, False)
            self.update_effects(dt, self.title_cam)
        elif self.state == "playing":
            self.state_time += dt
            self.update_play(dt)
        else:
            self.state_time += dt
            if self.state == "gameover":
                self.hit_timer = max(0.0, self.hit_timer - dt * 1.6)
                self.announce_timer = max(0.0, self.announce_timer - dt)

    def update_play(self, dt: float) -> None:
        p = self.player
        self.announce_timer = max(0.0, self.announce_timer - dt)
        self.hit_timer = max(0.0, self.hit_timer - dt)
        p.invuln = max(0.0, p.invuln - dt)

        speed = self.speed
        p.x += speed * dt

        if p.y > 0.0 or p.vy != 0.0:
            p.vy -= GRAVITY * dt
            p.y += p.vy * dt
            if p.y <= 0.0:
                p.y = 0.0
                p.vy = 0.0
                self.spawn_dust(3, landing=True)

        self.cam_x = p.x - HERO_X

        zone_idx = int(p.x // ZONE_LENGTH) % len(ZONES)
        cycle = int(p.x // (ZONE_LENGTH * len(ZONES)))
        seed = cycle * len(ZONES) + zone_idx
        if zone_idx != self.active_zone_index or seed != self.active_seed:
            self.active_zone_index = zone_idx
            self.active_seed = seed
            self.theme = ZONES[zone_idx]
            self.announce_text = self.theme.name
            self.announce_timer = 2.2
            self.sound.play("zone")

        self.generate_ahead()
        self.collect_items()
        self.check_obstacles()
        if self.state != "playing":
            return

        if p.sliding:
            p.slide_timer -= dt
            if p.slide_timer <= 0.0:
                p.sliding = False
                p.slide_timer = 0.0

        self.dust_timer -= dt
        if p.y <= 0.0 and self.dust_timer <= 0.0:
            self.dust_timer = 0.07 if p.sliding else 0.085
            self.spawn_dust(1)

        self.update_effects(dt, self.cam_x)

        cut = self.cam_x - 24.0
        self.obstacles = [o for o in self.obstacles if o.x + o.width > cut]
        self.items = [it for it in self.items if not it.taken and it.x > self.cam_x - 24.0]

    # ----- level generation ----------------------------------------------

    def generate_ahead(self) -> None:
        limit = self.cam_x + W + SPAWN_AHEAD
        guard = 0
        while self.next_spawn_x < limit and guard < 20:
            self.spawn_pattern(self.next_spawn_x)
            guard += 1

    def spawn_pattern(self, x: float) -> None:
        rng = self.rng
        speed = self.speed
        diff = clamp((speed - BASE_SPEED) / (MAX_SPEED - BASE_SPEED), 0.0, 1.0)
        kinds = ["spikes", "gate", "pit"]
        weights = [0.36 + 0.02 * diff, 0.30, 0.34 + 0.02 * diff]
        if self.last_kind in kinds:
            idx = kinds.index(self.last_kind)
            weights[idx] = 0.0 if self.kind_streak >= 2 else weights[idx] * 0.45
        kind = rng.choices(kinds, weights=weights, k=1)[0]

        if kind == "spikes":
            if diff < 0.22:
                cols = rng.choice([1, 1, 2])
            else:
                cols = rng.choices([1, 2, 3], weights=[2, 4, 2], k=1)[0]
            self.obstacles.append(Obstacle("spikes", x, cols * UNIT))
            span_end = x + cols * UNIT
            if rng.random() < 0.80:
                heights = {1: [2], 2: [2, 3], 3: [2, 3, 2]}[cols]
                self.place_gem_arc(x, cols * UNIT, heights)
        elif kind == "gate":
            width = 2.0 * UNIT
            self.obstacles.append(Obstacle("gate", x, width))
            span_end = x + width
            self.items.append(Item("gem", x + 0.45 * UNIT, 0))
            self.items.append(Item("gem", x + 1.35 * UNIT, 0))
        else:
            if diff < 0.28:
                cols = rng.choices([2, 3], weights=[3, 2], k=1)[0]
            else:
                cols = rng.choices([2, 3, 4], weights=[2, 4, 2], k=1)[0]
            self.obstacles.append(Obstacle("pit", x, cols * UNIT))
            span_end = x + cols * UNIT
            if rng.random() < 0.82:
                heights = {2: [2, 2], 3: [2, 3, 2], 4: [2, 3, 3, 2]}[cols]
                self.place_gem_arc(x, cols * UNIT, heights)

        if kind == self.last_kind:
            self.kind_streak += 1
        else:
            self.last_kind = kind
            self.kind_streak = 1

        rest_sec = rng.uniform(0.84, 1.24) - 0.22 * diff
        rest = max(6.0 * UNIT, speed * rest_sec)
        nxt = span_end + rest
        gap = nxt - span_end

        if gap > 7.0 * UNIT and rng.random() < 0.09:
            self.items.append(Item("potion", span_end + gap * 0.45, 1))
        elif gap > 10.5 * UNIT and rng.random() < 0.30:
            h = rng.choice([1, 2])
            start = span_end + 2.0 * UNIT
            for i in range(3):
                gx = start + i * 2.5 * UNIT
                if gx < nxt - 1.6 * UNIT:
                    self.items.append(Item("gem", gx, h))
        self.next_spawn_x = nxt

    def place_gem_arc(self, x: float, width: float, heights: list[int]) -> None:
        n = len(heights)
        for i, h in enumerate(heights):
            self.items.append(Item("gem", x + (i + 0.5) * (width / n), h))

    # ----- collisions and pickups ----------------------------------------

    def collect_items(self) -> None:
        p = self.player
        hero_low = p.y / ALT_PX
        hero_high = hero_low + (1.0 if p.sliding else 2.0)
        for it in self.items:
            if it.taken or abs(p.x - it.x) >= HEART_REACH:
                continue
            if it.h < hero_high and it.h + 1.0 > hero_low:
                it.taken = True
                self.collect_item(it)

    def collect_item(self, it: Item) -> None:
        p = self.player
        if it.kind == "gem":
            self.bonus += 50
            text, color = "+50", (255, 222, 128)
            self.sound.play("gem")
        else:
            if p.lives < START_LIVES:
                p.lives += 1
                text, color = "+1 HEART", (255, 122, 150)
            else:
                self.bonus += 100
                text, color = "+100", (255, 150, 190)
            self.sound.play("potion")
        self.add_float(it.x, item_alt(it.h) + 36.0, text, color)
        self.add_burst(it.x, item_alt(it.h), (color, (255, 246, 216)), 8)

    def check_obstacles(self) -> None:
        p = self.player
        if p.invuln > 0.0:
            return
        for ob in self.obstacles:
            if not (p.x + HERO_HALF_W > ob.x and p.x - HERO_HALF_W < ob.x + ob.width):
                continue
            if ob.kind in ("spikes", "pit"):
                hit = p.y < HIT_CLEAR
            else:
                hit = not (p.sliding and p.y <= GATE_SAFE_Y)
            if hit:
                self.take_hit()
                if self.state != "playing":
                    return

    def take_hit(self) -> None:
        p = self.player
        p.lives = max(0, p.lives - 1)
        p.invuln = INVULN_TIME
        self.hit_timer = 0.5
        self.add_burst(p.x, p.y + 60.0, ((255, 96, 104), (255, 240, 214)), 12)
        self.add_float(p.x, p.y + 108.0, "OUCH!", (255, 112, 112))
        self.sound.play("fall" if p.lives <= 0 else "hurt")
        if p.lives <= 0:
            self.finish_run()

    def finish_run(self) -> None:
        score = int(self.player.x / UNIT) + self.bonus
        self.final_score = score
        self.final_dist = int(self.player.x / (2.0 * UNIT))
        self.final_zone = self.theme.name
        self.final_ratio = self.speed / BASE_SPEED
        self.new_best = score > self.best
        if self.new_best:
            self.best = score
            save_best(self.best_path, score)
        self.state = "gameover"
        self.state_time = 0.0

    # ----- effects --------------------------------------------------------

    def _add_dust(self, x0: float, theme: Theme, speed: float, count: int, landing: bool) -> None:
        for _ in range(count):
            x = x0 - 6.0 - self.rng.random() * 22.0
            y = 2.0 + self.rng.random() * 8.0
            vx = speed - self.rng.uniform(55.0, 210.0)
            vy = self.rng.uniform(50.0, 130.0) if landing else self.rng.uniform(14.0, 60.0)
            life = self.rng.uniform(0.28, 0.5)
            col = theme.ground_edge if self.rng.random() < 0.72 else theme.ground_mid
            size = self.rng.uniform(2.2, 4.6)
            self.particles.append(Particle(x, y, vx, vy, life, life, size, col, 180.0, "dust"))

    def spawn_dust(self, count: int = 1, landing: bool = False) -> None:
        self._add_dust(self.player.x - 30.0, self.theme, self.speed, count, landing)

    def add_burst(self, x: float, y: float, colors, count: int) -> None:
        speed = self.speed if self.state == "playing" else TITLE_SCROLL
        for i in range(count):
            ang = self.rng.uniform(-math.pi, 0.0)
            spd = self.rng.uniform(120.0, 430.0)
            vx = speed + math.cos(ang) * spd * 0.9 - 70.0
            vy = abs(math.sin(ang)) * spd + 55.0
            life = self.rng.uniform(0.35, 0.6)
            color = self.rng.choice(colors)
            if i == 0 and count > 5:
                kind, size = "star", self.rng.uniform(6.0, 8.0)
            else:
                kind = "spark" if self.rng.random() < 0.45 else "dust"
                size = self.rng.uniform(2.2, 4.6)
            self.particles.append(Particle(x + self.rng.uniform(-18.0, 18.0), y + self.rng.uniform(-10.0, 10.0), vx, vy, life, life, size, color, 760.0, kind))

    def add_float(self, x: float, y: float, text: str, color) -> None:
        self.floats.append(FloatText(x, y, text, color, 0.9, 0.9))

    def update_effects(self, dt: float, cam: float) -> None:
        for pt in self.particles:
            pt.x += pt.vx * dt
            pt.y += pt.vy * dt
            pt.vy -= pt.grav * dt
            pt.life -= dt
        self.particles = [pt for pt in self.particles if pt.life > 0.0 and pt.x > cam - 40.0 and pt.y > -20.0]
        for ft in self.floats:
            ft.life -= dt
        self.floats = [ft for ft in self.floats if ft.life > 0.0 and ft.x > cam - 40.0]

    # ----- UI drawing -----------------------------------------------------

    def _diamond(self, scene, cx, cy, rx, ry, color) -> None:
        pygame.draw.polygon(scene, color, [(cx, cy - ry), (cx + rx, cy), (cx, cy + ry), (cx - rx, cy)])

    def _divider(self, scene, cy: float, half: float = 155.0) -> None:
        line_col = (148, 122, 82)
        cy = int(round(cy))
        x0 = int(480 - half)
        x1 = int(480 + half)
        pygame.draw.line(scene, line_col, (x0, cy), (454, cy), 2)
        pygame.draw.line(scene, line_col, (506, cy), (x1, cy), 2)
        self._diamond(scene, 480, cy, 7, 7, GOLD)
        self._diamond(scene, 480, cy, 3, 3, (80, 56, 36))
        self._diamond(scene, 464, cy, 3, 3, GOLD_DIM)
        self._diamond(scene, 496, cy, 3, 3, GOLD_DIM)

    def _draw_keycap(self, scene, label: str, x: float, y: float, h: int = 28) -> int:
        w = max(34, self.ui.width(label, "key") + 22)
        rect = pygame.Rect(int(round(x)), int(round(y)), int(w), h)
        pygame.draw.rect(scene, (58, 44, 30), rect.move(0, 3), border_radius=8)
        pygame.draw.rect(scene, (236, 224, 198), rect, border_radius=8)
        pygame.draw.rect(scene, (255, 250, 236), rect.inflate(-4, -4), width=1, border_radius=6)
        pygame.draw.rect(scene, (122, 102, 76), rect, width=2, border_radius=8)
        self.ui.draw(scene, label, "key", (40, 30, 40), center=(rect.centerx, rect.centery - 1), spacing=0.6)
        return int(w)

    def _control_row_width(self, keys, desc: str) -> int:
        caps = sum(max(34, self.ui.width(k, "key") + 22) for k in keys) + 6 * (len(keys) - 1)
        return caps + 18 + self.ui.width(desc, "body")

    def _draw_control_row(self, scene, x: float, y: float, keys, desc: str, h: int = 28) -> None:
        for k in keys:
            w = self._draw_keycap(scene, k, x, y, h)
            x += w + 6
        self.ui.draw(scene, desc, "body", (228, 220, 203), midleft=(x + 12, y + h / 2.0))

    def _draw_controls_line(self, scene, y: float, groups, gap: float = 28.0, h: int = 28) -> None:
        widths = [self._control_row_width(keys, desc) for keys, desc in groups]
        total = sum(widths) + gap * (len(groups) - 1)
        x = 480.0 - total / 2.0
        for (keys, desc), gw in zip(groups, widths):
            self._draw_control_row(scene, x, y, keys, desc, h)
            x += gw + gap

    def _draw_glow_button(self, scene, rect: pygame.Rect, label: str, pulse: float) -> None:
        panel = PANEL_BG
        pygame.draw.rect(scene, mix(panel, GOLD, 0.08 + 0.12 * pulse), rect.inflate(22, 20), border_radius=24)
        pygame.draw.rect(scene, mix(panel, GOLD, 0.16 + 0.20 * pulse), rect.inflate(12, 10), border_radius=20)
        fill = mix((96, 22, 40), (150, 38, 58), 0.35 + 0.35 * pulse)
        pygame.draw.rect(scene, fill, rect, border_radius=12)
        pygame.draw.rect(scene, mix(GOLD_DIM, GOLD_BRIGHT, 0.25 + 0.75 * pulse), rect, width=2, border_radius=12)
        self.ui.draw(scene, label, "key", (255, 246, 226), center=(rect.centerx, rect.centery), spacing=1.3, shadow=(46, 10, 18), shadow_off=(1, 2))

    def _draw_hud(self, scene) -> None:
        p = self.player
        score = int(p.x / UNIT) + self.bonus
        dist = int(p.x / (2.0 * UNIT))
        ratio = self.speed / BASE_SPEED
        scene.blit(self.hud_bar, (0, 0))
        gem = get_gem_sprite(30)
        scene.blit(gem, gem.get_rect(center=(29, 31)))
        self.ui.draw(scene, str(score), "num", (255, 228, 160), midleft=(50, 31), shadow=(20, 14, 26), shadow_off=(1, 2))
        self.ui.draw(scene, "DIST", "hud_tiny", (188, 162, 112), midleft=(210, 21), spacing=1.6)
        self.ui.draw(scene, f"{dist} m", "sub", IVORY, midleft=(210, 39))
        self.ui.draw(scene, "SPEED", "hud_tiny", (188, 162, 112), midleft=(294, 21), spacing=1.6)
        self.ui.draw(scene, f"{ratio:.2f}x", "sub", IVORY, midleft=(294, 39))
        zname = self.theme.name
        zw = self.ui.width(zname, "zone", 1.2)
        self.ui.draw(scene, zname, "zone", (247, 238, 218), center=(520, 31), spacing=1.2, shadow=(14, 12, 22), shadow_off=(1, 2))
        for dx in (-zw // 2 - 13, zw // 2 + 13):
            self._diamond(scene, 520 + dx, 31, 4, 4, (206, 174, 104))
        low = p.lives == 1
        for i in range(START_LIVES):
            full = i < p.lives
            size = 28
            if full and low and self.state == "playing":
                size = 30 if math.sin(self.t * 9.0) > 0 else 26
            spr = get_heart_sprite(size, full)
            scene.blit(spr, spr.get_rect(center=(744 + i * 34, 31)))
        self.ui.draw(scene, "BEST", "hud_tiny", (188, 162, 112), midright=(930, 21), spacing=1.6)
        self.ui.draw(scene, str(self.best), "sub", (255, 224, 150), midright=(930, 39))

    def _draw_announce(self, scene) -> None:
        if self.announce_timer <= 0.0 or not self.announce_text:
            return
        elapsed = max(0.0, 2.2 - self.announce_timer)
        fade = clamp(min(elapsed / 0.28, self.announce_timer / 0.5), 0.0, 1.0)
        if fade <= 0.0:
            return
        cy = 142
        band = pygame.Surface((W, 72), pygame.SRCALPHA)
        r = pygame.Rect(200, 2, 560, 68)
        pygame.draw.rect(band, (7, 9, 22, int(185 * fade)), r, border_radius=16)
        pygame.draw.rect(band, (232, 198, 122, int(125 * fade)), r, width=1, border_radius=16)
        line_c = (232, 198, 122, int(60 * fade))
        pygame.draw.line(band, line_c, (r.x + 30, r.y + 7), (r.right - 30, r.y + 7))
        pygame.draw.line(band, line_c, (r.x + 30, r.bottom - 8), (r.right - 30, r.bottom - 8))
        for cx in (r.x + 22, r.right - 22):
            self._diamond(band, cx, 36, 5, 5, (236, 204, 128, int(215 * fade)))
        scene.blit(band, (0, cy - 36))
        self.ui.draw(scene, self.announce_text, "zone_big", (255, 232, 170), center=(480, cy - 1), spacing=2.2, alpha=int(255 * fade), shadow=(22, 10, 12), shadow_off=(2, 3))

    def _draw_particles(self, scene, cam: float) -> None:
        if not self.particles:
            return
        fx = self.fx
        fx.fill((0, 0, 0, 0))
        fh = H - FX_TOP
        for pt in self.particles:
            sx = pt.x - cam
            sy = GROUND_Y - pt.y - FX_TOP
            if sx < -30 or sx > W + 30 or sy < -30 or sy > fh + 30:
                continue
            frac = clamp(pt.life / pt.max_life, 0.0, 1.0)
            alpha = int(255 * min(1.0, frac * 1.8))
            col = (pt.color[0], pt.color[1], pt.color[2], alpha)
            if pt.kind == "dust":
                r = max(1, int(round(pt.size * (0.65 + 0.35 * frac))))
                pygame.draw.circle(fx, col, (int(sx), int(sy)), r)
            elif pt.kind == "star":
                s = pt.size * (0.6 + 0.4 * frac)
                pts = [(sx, sy - s), (sx + s * 0.3, sy - s * 0.3), (sx + s, sy), (sx + s * 0.3, sy + s * 0.3), (sx, sy + s), (sx - s * 0.3, sy + s * 0.3), (sx - s, sy), (sx - s * 0.3, sy - s * 0.3)]
                pygame.draw.polygon(fx, col, pts)
                pygame.draw.circle(fx, (255, 255, 255, alpha), (int(sx), int(sy)), max(1, int(s * 0.3)))
            else:
                r = max(1, int(round(pt.size * 0.55 + 1)))
                pygame.draw.circle(fx, col, (int(sx), int(sy)), r)
                pygame.draw.circle(fx, (255, 250, 235, alpha), (int(sx), int(sy)), max(1, r // 2))
        scene.blit(fx, (0, FX_TOP))

    def _draw_floats(self, scene, cam: float) -> None:
        for ft in self.floats:
            prog = 1.0 - ft.life / ft.max_life
            sx = ft.x - cam
            sy = GROUND_Y - (ft.y + 48.0 * prog)
            if sx < -80 or sx > W + 80:
                continue
            alpha = int(255 * clamp(ft.life / 0.28, 0.0, 1.0))
            self.ui.draw(scene, ft.text, "float", ft.color, center=(sx, sy), alpha=alpha, shadow=(24, 12, 22), shadow_off=(2, 3))

    # ----- panels ---------------------------------------------------------

    def _draw_title(self, scene) -> None:
        panel, margin = self.title_panel
        scene.blit(panel, (TITLE_RECT.x - margin, TITLE_RECT.y - margin))
        ui = self.ui
        ui.draw(scene, "AN ENDLESS ESCAPE", "hud_tiny", (200, 170, 112), center=(480, 104), spacing=4.2)
        ui.draw(scene, "PRINCE OF THE PALACE", "title", (255, 226, 150), center=(480, 149), spacing=1.5, shadow=(24, 10, 12), shadow_off=(2, 3))
        self._divider(scene, 186, 155)
        ui.draw(scene, "Outrun the dark. Outsmart the palace.", "serif", (233, 225, 210), center=(480, 212))
        self._draw_control_row(scene, 480 - self._control_row_width(["SPACE", "\u2191", "W"], "Leap over spikes and chasms") / 2.0, 244, ["SPACE", "\u2191", "W"], "Leap over spikes and chasms")
        self._draw_control_row(scene, 480 - self._control_row_width(["\u2193", "S"], "Slide under the iron gates") / 2.0, 284, ["\u2193", "S"], "Slide under the iron gates")
        self._draw_controls_line(scene, 324, [(["P", "ESC"], "Pause"), (["Q"], "Quit")], gap=30)
        # small legend
        t1, t2 = "gems give +50", "hearts heal"
        total = 22 + 7 + ui.width(t1, "small") + 30 + 22 + 7 + ui.width(t2, "small")
        x = 480.0 - total / 2.0
        gem = get_gem_sprite(22)
        scene.blit(gem, gem.get_rect(center=(int(x + 11), 380)))
        ui.draw(scene, t1, "small", (198, 190, 174), midleft=(x + 29, 380))
        x += 22 + 7 + ui.width(t1, "small") + 30
        heart = get_heart_sprite(22, True)
        scene.blit(heart, heart.get_rect(center=(int(x + 11), 380)))
        ui.draw(scene, t2, "small", (198, 190, 174), midleft=(x + 29, 380))
        pulse = 0.5 + 0.5 * math.sin(self.t * 3.2)
        self._draw_glow_button(scene, pygame.Rect(308, 416, 344, 46), "PRESS SPACE OR ENTER TO RUN", pulse)
        best_text = f"BEST RUN  \u00b7  {self.best}" if self.best > 0 else "NO BEST RUN YET"
        ui.draw(scene, best_text, "tiny", (206, 176, 116), center=(480, 508), spacing=2.4)

    def _draw_pause(self, scene) -> None:
        panel, margin = self.pause_panel
        scene.blit(panel, (PAUSE_RECT.x - margin, PAUSE_RECT.y - margin))
        ui = self.ui
        ui.draw(scene, "PAUSED", "h2", GOLD_BRIGHT, center=(480, 252), spacing=4.0, shadow=(20, 10, 12), shadow_off=(2, 3))
        self._divider(scene, 280, 120)
        ui.draw(scene, "The palace holds its breath.", "serif", (228, 220, 205), center=(480, 303))
        self._draw_controls_line(scene, 326, [(["P", "ESC", "SPACE"], "resume"), (["Q"], "quit")], gap=26)

    def _draw_gameover(self, scene) -> None:
        panel, margin = self.over_panel
        scene.blit(panel, (OVER_RECT.x - margin, OVER_RECT.y - margin))
        ui = self.ui
        ui.draw(scene, "THE SANDS CLAIM YOU", "h1", (255, 142, 126), center=(480, 154), spacing=1.5, shadow=(20, 8, 12), shadow_off=(2, 3))
        self._divider(scene, 188, 170)
        rows = (
            ("SCORE", str(self.final_score), "num", (255, 228, 160), 222),
            ("DISTANCE", f"{self.final_dist} m", "h3", IVORY, 258),
            ("ZONE", self.final_zone, "serif_b", (240, 232, 214), 294),
            ("BEST", str(self.best), "h3", (255, 214, 120), 330),
        )
        for label, value, key, col, y in rows:
            ui.draw(scene, label, "hud_tiny", (184, 158, 120), midleft=(268, y + 1), spacing=2.2)
            ui.draw(scene, value, key, col, midright=(692, y), shadow=(18, 12, 24), shadow_off=(1, 2))
        self._divider(scene, 356, 212)
        if self.new_best:
            pulse = 0.5 + 0.5 * math.sin(self.t * 5.0)
            ui.draw(scene, "NEW BEST!", "body_b", mix(GOLD, (255, 250, 220), pulse), center=(480, 379), spacing=3.0, shadow=(40, 18, 10), shadow_off=(1, 2))
            for dx in (-88, 88):
                self._diamond(scene, 480 + dx, 379, 5, 5, mix(GOLD_DIM, GOLD_BRIGHT, pulse))
        else:
            ui.draw(scene, "The palace remembers your name.", "serif", (176, 164, 150), center=(480, 379))
        pulse = 0.5 + 0.5 * math.sin(self.t * 3.2)
        self._draw_glow_button(scene, pygame.Rect(324, 398, 312, 42), "SPACE / ENTER   RUN AGAIN", pulse)
        ui.draw(scene, "R  retry   \u00b7   Q  quit", "small", (180, 168, 152), center=(480, 466), spacing=1.0)

    # ----- backdrop -------------------------------------------------------

    def _star_block(self, theme: Theme, seed: int, bx: int):
        key = (seed, bx)
        block = self.star_blocks.get(key)
        if block is not None:
            return block
        cell = 25
        rows = int((GROUND_Y * 0.66) // cell) + 1
        data = []
        for gy in range(rows):
            frac = gy / max(1, rows - 1)
            lim = theme.stars * (1.0 - 0.72 * frac)
            if lim <= 0.0:
                continue
            for gx in range(bx * 20, (bx + 1) * 20):
                h = hash01(gx, gy, seed * 31 + 7)
                if h >= lim:
                    continue
                h2 = hash01(gx, gy, seed * 31 + 11)
                h3 = hash01(gx, gy, seed * 31 + 13)
                y = gy * cell + h3 * cell * 0.85 + 6.0
                if y > GROUND_Y * 0.62:
                    continue
                bright = h < lim * 0.38 and y < GROUND_Y * 0.40
                data.append((gx, y, h, h2, h3, bright))
        self.star_blocks[key] = data
        if len(self.star_blocks) > 80:
            self.star_blocks = {key: data}
        return data

    def _draw_stars(self, scene, theme: Theme, seed: int, cam: float) -> None:
        cell = 25
        shift = cam * 0.05
        b0 = int(math.floor(shift / (cell * 20))) - 1
        b1 = int(math.floor((shift + W) / (cell * 20))) + 1
        for bx in range(b0, b1 + 1):
            for gx, y, h, h2, h3, bright in self._star_block(theme, seed, bx):
                x = gx * cell + h2 * cell - shift
                if x < -4 or x > W + 4:
                    continue
                tw = 0.5 + 0.5 * math.sin(self.t * (0.9 + h2 * 3.2) + h * 60.0 + h3 * 6.0)
                xi, yi = int(x), int(y)
                if bright:
                    col = mix(theme.star_dim, theme.star_bright, 0.3 + 0.7 * tw)
                    pygame.draw.circle(scene, col, (xi, yi), 2 if tw > 0.5 else 1)
                    if tw > 0.76:
                        ln = 4 if h2 < 0.6 else 6
                        c2 = mix(col, (255, 255, 255), 0.35)
                        pygame.draw.line(scene, c2, (xi - ln, yi), (xi + ln, yi), 1)
                        pygame.draw.line(scene, c2, (xi, yi - ln), (xi, yi + ln), 1)
                else:
                    col = mix(sky_color(theme, y), theme.star_dim, 0.3 + 0.55 * tw)
                    pygame.draw.circle(scene, col, (xi, yi), 1)

    def _draw_clouds(self, scene, theme: Theme, seed: int, cam: float, high: bool) -> None:
        par = 0.055 if high else 0.115
        drift = 2.5 if high else 4.5
        span = W + 460.0
        y0, y1 = (118.0, 236.0) if high else (262.0, 372.0)
        density = theme.cloud_density * (0.9 if high else 0.8)
        for i in range(6):
            h1 = hash01(i, seed * 7 + 1, 3 if high else 9)
            h2 = hash01(i, seed * 7 + 2, 5 if high else 11)
            h3 = hash01(i, seed * 7 + 3, 7)
            if h1 > density:
                continue
            w = 120.0 + h2 * 150.0
            hh = 11.0 + h3 * 10.0
            x = (i * 191.0 + h2 * 83.0 - cam * par + self.t * drift) % span - 230.0
            y = y0 + h3 * (y1 - y0)
            col = mix(sky_color(theme, y), theme.cloud, theme.cloud_alpha * (0.55 + 0.45 * h2))
            for rx, ry, rw, rh in ((x, y + hh * 0.35, w, hh * 0.65), (x + w * 0.16, y - hh * 0.15, w * 0.42, hh * 0.9), (x + w * 0.46, y - hh * 0.35, w * 0.34, hh * 0.8), (x + w * 0.68, y + hh * 0.05, w * 0.34, hh * 0.62)):
                pygame.draw.ellipse(scene, col, pygame.Rect(int(rx), int(ry), max(4, int(rw)), max(4, int(rh))))

    def _draw_orb(self, scene, theme: Theme) -> None:
        idx = self.zones.index(theme)
        r = int(theme.orb_radius)
        if self.state == "title" and theme is self.zones[0]:
            ox, oy = 872.0, 118.0
        else:
            ox, oy = theme.orb_x * W, theme.orb_y * GROUND_Y
        g = radial_glow(int(r * 2.6), theme.orb_glow, 78)
        scene.blit(g, (int(ox - g.get_width() / 2), int(oy - g.get_height() / 2)))
        g2 = radial_glow(int(r * 1.6), theme.orb_glow, 88)
        scene.blit(g2, (int(ox - g2.get_width() / 2), int(oy - g2.get_height() / 2)))
        spr = self.orb_sprites[idx]
        scene.blit(spr, spr.get_rect(center=(int(ox), int(oy))))

    def _get_far_strip(self, theme: Theme, seed: int, seg: int) -> pygame.Surface:
        key = (seed, seg)
        strip = self.far_cache.get(key)
        if strip is not None:
            return strip
        strip = self._build_far_strip(theme, seed, seg)
        self.far_cache[key] = strip
        if len(self.far_cache) > 8:
            for k in list(self.far_cache):
                if abs(k[1] - seg) > 2:
                    del self.far_cache[k]
        return strip

    def _build_far_strip(self, theme: Theme, seed: int, seg: int) -> pygame.Surface:
        horizon = GROUND_Y
        far_p, group, margin, top_y = 420.0, 4, 140, 230
        seg_w = far_p * group
        strip_w = int(seg_w + 2 * margin)
        fx0 = seg * seg_w - margin
        tops = [horizon - (42 + int(hash01(int(math.floor((fx0 + lx) / 26.0)), seed * 13 + 3, 31) * 46)) for lx in range(strip_w + 1)]
        windows: list = []

        def add_range(x0, x1, top):
            if x1 < fx0 or x0 > fx0 + strip_w:
                return
            lo = max(0, int(round(x0 - fx0)))
            hi = min(strip_w, int(round(x1 - fx0)))
            t = int(round(top))
            for lx in range(lo, hi + 1):
                if t < tops[lx]:
                    tops[lx] = t

        def add_dome(cx, r, dh, base_y):
            lo = max(0, int(round(cx - r - fx0)))
            hi = min(strip_w, int(round(cx + r - fx0)))
            for lx in range(lo, hi + 1):
                dx = (fx0 + lx - cx) / max(1.0, r)
                if abs(dx) < 1.0:
                    ti = int(round(base_y - dh * math.sqrt(1.0 - dx * dx)))
                    if ti < tops[lx]:
                        tops[lx] = ti

        def add_spire(cx, top, width, height):
            add_range(cx - width, cx + width + 1, top + height * 0.55)
            add_range(cx - width * 0.5, cx + width * 0.5 + 1, top + height * 0.25)
            add_range(cx - 1, cx + 2, top)

        def add_minaret(cx, height):
            top = horizon - height
            add_range(cx - 4, cx + 5, top + 14)
            add_range(cx - 7, cx + 8, top + 24)
            add_range(cx - 10, cx + 11, top + 29)
            add_range(cx - 8, cx + 9, top + 35)
            add_range(cx - 5, cx + 6, top + 8)
            add_range(cx - 3, cx + 4, top + 2)
            add_range(cx - 1, cx + 2, top - 10)

        def battlements(x0, x1, top):
            dx = 0.0
            while x0 + dx < x1:
                add_range(x0 + dx, x0 + min(x1 - x0, dx + 12), top - 7)
                dx += 24.0

        def add_windows(x0, y0, x1, y1, extra):
            wy = int(y0)
            ymax = min(int(y1), horizon - 16)
            while wy < ymax:
                wx = int(x0)
                while wx < int(x1):
                    lx = wx - int(fx0)
                    if 0 <= lx <= strip_w - 5:
                        hh = hash01(wx, wy, seed * 17 + extra)
                        if hh < 0.30:
                            windows.append((lx, wy, hh))
                    wx += 24
                wy += 24

        for bi in range(seg * group - 1, seg * group + group + 1):
            s = seed * 7919 + bi * 104729 + 17

            def h(k, s=s):
                return hash01(s, k, 29)

            x = bi * far_p + h(1) * 150.0 - 70.0
            roll = h(2)
            if roll < 0.42:
                bw = 240.0 + h(3) * 84.0
                if x > fx0 + strip_w + 20 or x + bw < fx0 - 40:
                    continue
                bh = 62.0 + h(4) * 22.0
                roof = horizon - bh
                add_range(x, x + bw, roof)
                battlements(x, x + bw, roof)
                cx = x + bw / 2.0
                r = 70.0 + h(5) * 18.0
                dh = r + 18.0 + h(6) * 20.0
                add_dome(cx, r, dh, roof)
                add_spire(cx, roof - dh - 16.0, 4, 14)
                add_dome(x + bw * 0.16, 38, 40 + h(8) * 10, roof)
                add_dome(x + bw * 0.84, 38, 40 + h(9) * 10, roof)
                add_minaret(x - 22, 150 + h(7) * 50)
                add_minaret(x + bw + 22, 138 + h(10) * 44)
                add_windows(x + 14, roof + 16, x + bw - 14, horizon - 16, 1)
            elif roll < 0.78:
                bw = 144.0 + h(3) * 66.0
                if x > fx0 + strip_w + 20 or x + bw < fx0 - 40:
                    continue
                bh = 46.0 + h(4) * 18.0
                roof = horizon - bh
                add_range(x, x + bw, roof)
                battlements(x, x + bw, roof)
                cx = x + bw / 2.0
                r = bw * 0.44
                dh = r * 0.85 + 10.0
                add_dome(cx, r, dh, roof)
                add_spire(cx, roof - dh - 12.0, 3, 12)
                if h(11) < 0.7:
                    add_minaret(x - 14, 110 + h(7) * 40)
                if h(12) < 0.75:
                    add_minaret(x + bw + 14, 100 + h(13) * 36)
                add_windows(x + 16, roof + 12, x + bw - 16, horizon - 16, 2)
            else:
                gap = 132.0 + h(3) * 56.0
                if x > fx0 + strip_w + 20 or x + gap < fx0 - 40:
                    continue
                mh = 118 + h(4) * 46
                wall_top = horizon - (44 + h(5) * 16)
                add_range(x + 4, x + gap - 4, wall_top)
                dx = 0.0
                while 4 + dx < gap - 4:
                    add_range(x + 4 + dx, x + 4 + min(gap - 8, dx + 10), wall_top - 6)
                    dx += 20.0
                add_minaret(x, mh)
                add_minaret(x + gap, mh - 14 - h(6) * 22)
                add_dome(x + gap / 2.0, 24, 26, wall_top)
                add_windows(x + 14, wall_top + 12, x + gap - 14, horizon - 16, 3)

        surf = pygame.Surface((strip_w, horizon - top_y + 2), pygame.SRCALPHA)
        base = horizon - top_y
        points = [(0, base)] + [(lx, tops[lx] - top_y) for lx in range(strip_w)] + [(strip_w, base)]
        pygame.draw.polygon(surf, theme.far, points)
        for lx, wy, hh in windows:
            if 0 <= lx <= strip_w - 5:
                col = mix(theme.far, theme.far_window, 0.35 + 0.45 * hh)
                pygame.draw.rect(surf, col, (lx, wy - top_y, 5, 10), border_radius=2)
        return surf

    def _draw_far(self, scene, theme: Theme, seed: int, cam: float) -> None:
        far_cam = cam * 0.34
        seg_w, margin, group, top_y = 1680.0, 140.0, 4, 230
        s0 = int(math.floor(far_cam / seg_w))
        for seg in (s0, s0 + 1):
            sx = int(round(seg * seg_w - margin - far_cam))
            if sx >= W or sx + int(seg_w + 2 * margin) <= 0:
                continue
            strip = self._get_far_strip(theme, seed, seg)
            scene.blit(strip, (sx, top_y))

    def _draw_torch(self, scene, tx: float, ty: float, theme: Theme, n: int) -> None:
        phase = n * 2.17
        fl = 0.86 + 0.14 * math.sin(self.t * 11.0 + phase) + 0.06 * math.sin(self.t * 17.3 + phase * 1.7)
        glow = radial_glow(52, theme.torch_outer, 105)
        scene.blit(glow, (int(tx - glow.get_width() / 2), int(ty - 6 - glow.get_height() / 2)))
        pygame.draw.rect(scene, (24, 20, 30), (int(tx - 12), int(ty + 10), 20, 5), border_radius=2)
        pygame.draw.rect(scene, (96, 78, 54), (int(tx - 12), int(ty + 10), 20, 2), border_radius=1)
        cup = [(tx - 7, ty + 10), (tx + 7, ty + 10), (tx + 5, ty + 2), (tx - 5, ty + 2)]
        pygame.draw.polygon(scene, (44, 34, 34), cup)
        pygame.draw.line(scene, (154, 122, 70), (tx - 7, ty + 10), (tx + 7, ty + 10), 2)
        sway = math.sin(self.t * 7.0 + phase) * 2.2
        h = 20.0 * fl

        def flame(sx, sy):
            return [(tx - 7 * sx, ty + 1), (tx - 8.5 * sx, ty - 6 * sy), (tx - 3.5 * sx + sway * 0.5, ty - h * sy * 0.52), (tx + sway, ty - h * sy), (tx + 3.5 * sx + sway * 0.5, ty - h * sy * 0.52), (tx + 8.5 * sx, ty - 6 * sy), (tx + 7 * sx, ty + 1)]

        pygame.draw.polygon(scene, theme.torch_outer, flame(1.0, 1.0))
        pygame.draw.polygon(scene, mix(theme.torch_outer, theme.torch_inner, 0.6), flame(0.72, 0.78))
        pygame.draw.polygon(scene, mix(theme.torch_inner, (255, 250, 230), 0.5), flame(0.42, 0.55))

    def _draw_banner(self, scene, bx: float, by: float, theme: Theme, n: int) -> None:
        phase = n * 1.63
        sway = math.sin(self.t * 1.5 + phase) * 3.2 + math.sin(self.t * 2.4 + phase * 1.7) * 1.3
        w, h = 25.0, 54.0
        top = by + 4.0
        pygame.draw.rect(scene, (52, 40, 32), (int(bx - 19), int(by - 1), 38, 4), border_radius=2)
        pygame.draw.rect(scene, mix(theme.emblem, theme.banner_dark, 0.25), (int(bx - 19), int(by - 1), 38, 2), border_radius=1)
        for ex in (bx - 21, bx + 21):
            pygame.draw.circle(scene, theme.emblem, (int(ex), int(by + 1)), 3)
        pts = [(bx - w / 2, top), (bx + w / 2, top), (bx + w / 2 + sway * 0.55, top + h - 9), (bx + sway, top + h), (bx - w / 2 + sway * 0.55, top + h - 9)]
        pygame.draw.polygon(scene, theme.banner, pts)
        pygame.draw.lines(scene, theme.banner_dark, False, [pts[0], pts[4], pts[3], pts[2], pts[1]], 2)
        pygame.draw.line(scene, theme.banner_hi, (bx - w / 2 + 3, top + 3), (bx - w / 2 + 3 + sway * 0.5, top + h - 11), 2)
        pygame.draw.line(scene, theme.banner_dark, (bx + 2, top + 3), (bx + 2 + sway, top + h - 3), 2)
        pygame.draw.line(scene, theme.emblem, (bx - w / 2 + 1, top + 4), (bx + w / 2 - 1, top + 4), 2)
        ex, ey = bx + sway * 0.35, top + 23
        pygame.draw.polygon(scene, theme.emblem, [(ex, ey - 7), (ex + 5, ey), (ex, ey + 7), (ex - 5, ey)])
        pygame.draw.polygon(scene, theme.banner_dark, [(ex, ey - 3), (ex + 2.2, ey), (ex, ey + 3), (ex - 2.2, ey)])

    def _draw_near(self, scene, theme: Theme, seed: int, cam: float) -> None:
        idx = self.zones.index(theme)
        tile = self.near_tiles[idx]
        bay, tile_h = 288, 132
        base = -((cam * 0.62) % bay)
        for n in range(-1, 5):
            x0 = base + n * bay
            if x0 > W or x0 + bay < 0:
                continue
            scene.blit(tile, (int(round(x0)), GROUND_Y - tile_h))
            tx = x0 + 31.0
            ty = GROUND_Y - tile_h + 74.0
            if -80 < tx < W + 80:
                self._draw_torch(scene, tx, ty, theme, n)
            bx = x0 + 258.0
            by = GROUND_Y - tile_h + 46.0
            if -60 < bx < W + 60:
                self._draw_banner(scene, bx, by, theme, n)

    def _draw_ground(self, scene, theme: Theme, cam: float, pits) -> None:
        idx = self.zones.index(theme)
        tile = self.ground_tiles[idx]
        tw = 360
        x = -(cam % tw)
        if x > 0:
            x -= tw
        while x < W:
            scene.blit(tile, (int(round(x)), GROUND_Y))
            x += tw
        for ob in pits:
            self._draw_pit(scene, theme, ob, cam)

    def _get_pit_surface(self, theme: Theme, width: float) -> pygame.Surface:
        w = max(2, int(round(width)))
        key = (self.zones.index(theme), w)
        surf = self.pit_cache.get(key)
        if surf is not None:
            return surf
        span = H - (GROUND_Y - 2)
        surf = pygame.Surface((w, span))
        top_col = mix(theme.ground_dark, (3, 3, 9), 0.55)
        bot_col = mix((8, 5, 12), theme.pit_glow, 0.22)
        for y in range(span):
            t = y / max(1, span - 1)
            pygame.draw.line(surf, mix(top_col, bot_col, t ** 1.7), (0, y), (w - 1, y))
        for k in range(1, 7):
            col = mix(top_col, (0, 0, 0), k / 8.0)
            pygame.draw.line(surf, col, (0, k), (min(w - 1, k * 2 + 2), k), 1)
            pygame.draw.line(surf, col, (w - 1, k), (max(0, w - 1 - k * 2 - 2), k), 1)
        self.pit_cache[key] = surf
        return surf

    def _draw_pit(self, scene, theme: Theme, ob: Obstacle, cam: float) -> None:
        x0 = ob.x - cam
        x1 = x0 + ob.width
        if x1 < -10 or x0 > W + 10:
            return
        ix0 = int(math.ceil(max(-20.0, x0)))
        ix1 = int(math.floor(min(W + 20.0, x1)))
        if ix1 - ix0 < 2:
            return
        top_y = GROUND_Y - 2
        top_col = mix(theme.ground_dark, (3, 3, 9), 0.55)
        span = H - top_y
        scene.blit(self._get_pit_surface(theme, ob.width), (int(round(x0)), top_y))
        old_clip = scene.get_clip()
        scene.set_clip(pygame.Rect(ix0, int(top_y), ix1 - ix0, span))
        g = radial_glow(90, theme.pit_glow, 105)
        scene.blit(g, (int((ix0 + ix1) / 2 - g.get_width() / 2), H - int(g.get_height() * 0.55)))
        pts = []
        xx = ix0 + 5
        while xx <= ix1 - 5:
            pts.append((xx, H - 11 + math.sin(xx * 0.085 + self.t * 4.2) * 3.0))
            xx += 14
        if len(pts) >= 2:
            pygame.draw.lines(scene, tint(theme.pit_glow, 0.85), False, pts, 6)
            pygame.draw.lines(scene, theme.pit_core, False, pts, 2)
        for k in range(7):
            h = hash01(k, 5, int(ob.x) % 9973 + 3)
            ph = (self.t * (0.45 + 0.35 * h) + h * 4.2) % 1.0
            ex = ix0 + 6 + (ix1 - ix0 - 12) * hash01(k, 9, int(ob.x) % 7919)
            ey = H - 8 - ph * (span - 16)
            r = 1.2 + 1.8 * hash01(k, 11, int(ob.x) % 6151)
            col = mix(theme.pit_core, theme.pit_glow, ph * 0.8)
            col = mix(top_col, col, (1.0 - ph) * 0.95)
            pygame.draw.circle(scene, col, (int(ex), int(ey)), max(1, int(r + 1.2 * (1.0 - ph))))
        scene.set_clip(old_clip)
        for side_x, sign in ((x0, -1), (x1, 1)):
            if -14 <= side_x <= W + 14:
                sx = int(round(side_x))
                rect = pygame.Rect(sx - 7 if sign < 0 else sx, GROUND_Y - 1, 7, 15)
                pygame.draw.rect(scene, theme.ground_edge, rect)
                pygame.draw.rect(scene, theme.ground_hi if sign > 0 else mix(theme.ground_edge, theme.ground_hi, 0.5), (rect.x, rect.y, rect.width, 2))
                pygame.draw.rect(scene, mix(theme.ground_edge, theme.ground_dark, 0.6), (rect.x, rect.bottom - 3, rect.width, 3))
                pygame.draw.line(scene, mix(theme.ground_edge, theme.ground_dark, 0.65), (sx + sign * 8, GROUND_Y + 2), (sx + sign * 14, GROUND_Y + 8), 1)

    # ----- obstacles, items, hero ----------------------------------------

    def _draw_spikes(self, scene, theme: Theme, ob: Obstacle, cam: float) -> None:
        sx = ob.x - cam
        w = ob.width
        if sx + w < -20 or sx > W + 20:
            return
        n = max(2, int(round(w / 24.0)) + 1)
        sw = w / n
        rail = pygame.Rect(int(round(sx)) - 3, GROUND_Y - 7, int(round(w)) + 6, 11)
        pygame.draw.rect(scene, (26, 22, 32), rail, border_radius=4)
        pygame.draw.rect(scene, (72, 64, 66), rail.inflate(-6, -6), border_radius=2)
        pygame.draw.rect(scene, (146, 134, 116), (rail.x + 3, rail.y + 1, rail.width - 6, 2), border_radius=1)
        for k in range(n + 1):
            pygame.draw.circle(scene, (170, 152, 120), (int(sx + k * sw), GROUND_Y - 1), 2)
        for k in range(n):
            x0 = sx + k * sw + 1.0
            x1 = sx + (k + 1) * sw - 1.0
            tipx = (x0 + x1) / 2.0
            top = GROUND_Y - 8 - 27
            base = GROUND_Y - 5
            pygame.draw.polygon(scene, (22, 24, 38), [(x0, base), (tipx, top), (x1, base)])
            midx = tipx + 0.8
            pygame.draw.polygon(scene, (198, 206, 222), [(x0 + 2.5, base - 3), (tipx, top + 4), (midx, base - 3)])
            pygame.draw.polygon(scene, (104, 114, 138), [(midx, base - 3), (tipx, top + 4), (x1 - 2.5, base - 3)])
            pygame.draw.line(scene, (244, 248, 255), (tipx, top + 5), (midx, base - 7), 1)
            tw = math.sin(self.t * 5.0 + k * 1.7 + ob.x * 0.01)
            if tw > 0.86:
                gx, gy = int(tipx - 1), int(top + 8)
                col = (255, 250, 230)
                pygame.draw.circle(scene, col, (gx, gy), 2)
                pygame.draw.line(scene, col, (gx - 4, gy), (gx + 4, gy), 1)
                pygame.draw.line(scene, col, (gx, gy - 4), (gx, gy + 4), 1)

    def _make_gate(self, width: int) -> pygame.Surface:
        top = 78
        bottom = int(round(GROUND_Y - GATE_GAP))
        gh = bottom - top
        margin = 10
        h = gh
        surf = pygame.Surface((width + margin * 2, gh + 2), pygame.SRCALPHA)
        ox = margin
        pygame.draw.rect(surf, (20, 22, 34), (ox - 8, 0, width + 16, 16), border_radius=4)
        pygame.draw.rect(surf, (84, 92, 112), (ox - 6, 2, width + 12, 3))
        pygame.draw.rect(surf, (48, 50, 66), (ox - 6, 11, width + 12, 3))
        for k in range(6):
            rx = ox - 2 + k * (width + 4) // 5
            pygame.draw.circle(surf, (176, 158, 120), (rx, 8), 3)
        n = 6
        gap = width / n
        for i in range(n):
            bx = ox + gap * (i + 0.5)
            pygame.draw.polygon(surf, (18, 20, 32), [(bx - 6.5, h - 13), (bx, h + 1), (bx + 6.5, h - 13)])
            pygame.draw.line(surf, (22, 24, 38), (bx - 7, 14), (bx - 7, h - 12), 2)
            pygame.draw.line(surf, (22, 24, 38), (bx + 7, 14), (bx + 7, h - 12), 2)
            pygame.draw.rect(surf, (20, 22, 36), (bx - 5, 14, 10, h - 25))
            pygame.draw.rect(surf, (100, 110, 132), (bx - 3, 15, 6, h - 27))
            pygame.draw.rect(surf, (170, 182, 204), (bx - 3, 15, 2, h - 27))
            pygame.draw.rect(surf, (58, 64, 84), (bx + 1, 15, 2, h - 27))
            pygame.draw.polygon(surf, (140, 152, 176), [(bx - 4.5, h - 13), (bx, h - 2), (bx + 4.5, h - 13)])
            pygame.draw.line(surf, (226, 234, 246), (bx - 2, h - 12), (bx, h - 4), 1)
        for band_y in (72, 150, 228, 306):
            rect = pygame.Rect(ox - 3, band_y, width + 6, 16)
            pygame.draw.rect(surf, (20, 22, 36), rect, border_radius=3)
            pygame.draw.rect(surf, (64, 68, 86), rect.inflate(-4, -4), border_radius=2)
            pygame.draw.rect(surf, (196, 158, 88), (rect.x + 2, rect.y + 2, rect.w - 4, 2))
            pygame.draw.rect(surf, (122, 96, 52), (rect.x + 2, rect.bottom - 4, rect.w - 4, 2))
            for k in range(5):
                rx = ox + 8 + k * (width - 16) // 4
                pygame.draw.circle(surf, (255, 220, 140), (rx, band_y + 8), 2)
                pygame.draw.circle(surf, (86, 64, 36), (rx, band_y + 8), 2, 1)
        return surf

    def _draw_gate(self, scene, theme: Theme, ob: Obstacle, cam: float) -> None:
        sx = ob.x - cam
        w = ob.width
        if sx + w < -30 or sx > W + 30:
            return
        x0 = int(round(sx))
        ww = int(round(w))
        gate = self.gate_surfs.get(ww)
        if gate is None:
            gate = self._make_gate(ww)
            self.gate_surfs[ww] = gate
        scene.blit(gate, (x0 - 10, 78))

    def _draw_obstacles(self, scene, theme: Theme, cam: float) -> None:
        for ob in self.obstacles:
            if ob.kind == "spikes":
                self._draw_spikes(scene, theme, ob, cam)
            elif ob.kind == "gate":
                self._draw_gate(scene, theme, ob, cam)

    def _draw_items(self, scene, theme: Theme, cam: float) -> None:
        for it in self.items:
            if it.taken:
                continue
            sx = it.x - cam
            if sx < -40 or sx > W + 40:
                continue
            cy = GROUND_Y - item_alt(it.h) + math.sin(self.t * 3.1 + it.x * 0.013) * 4.0
            if it.kind == "gem":
                glow = radial_glow(26, (255, 196, 96), 95)
                scene.blit(glow, (int(sx - glow.get_width() / 2), int(cy - glow.get_height() / 2)))
                spr = get_gem_sprite(34)
                scene.blit(spr, spr.get_rect(center=(int(sx), int(cy))))
                tw = math.sin(self.t * 4.0 + it.x * 0.021 + it.h)
                if tw > 0.55:
                    k = (tw - 0.55) / 0.45
                    gx, gy = int(sx + 8), int(cy - 9)
                    c = mix((255, 222, 150), (255, 255, 245), k)
                    r = int(2 + 4 * k)
                    pygame.draw.line(scene, c, (gx - r, gy), (gx + r, gy), 2)
                    pygame.draw.line(scene, c, (gx, gy - r), (gx, gy + r), 2)
                    pygame.draw.circle(scene, (255, 255, 250), (gx, gy), 2)
            else:
                glow = radial_glow(30, (255, 86, 120), 110)
                scene.blit(glow, (int(sx - glow.get_width() / 2), int(cy - glow.get_height() / 2)))
                pulse = 1.0 + 0.06 * math.sin(self.t * 5.0 + it.x * 0.01)
                spr = get_heart_sprite(int(round(36 * pulse)), True)
                scene.blit(spr, spr.get_rect(center=(int(sx), int(cy))))
                tw = math.sin(self.t * 4.6 + it.x * 0.02)
                if tw > 0.4:
                    k = (tw - 0.4) / 0.6
                    gx, gy = int(sx + 10), int(cy - 10)
                    c = mix((255, 196, 204), (255, 255, 250), k)
                    ln = int(3 + 4 * k)
                    pygame.draw.line(scene, c, (gx - ln, gy), (gx + ln, gy), 2)
                    pygame.draw.line(scene, c, (gx, gy - ln), (gx, gy + ln), 2)

    def _draw_hero(self, scene, hx: float, feet_y: float, pose: str, phase: float, vy: float, blink: bool = True) -> None:
        p = self.player
        theme = self.theme
        if blink and p.invuln > 0.0 and int(p.invuln * 14) % 2 == 0:
            return
        if pose == "fallen":
            shadow = pygame.Rect(int(hx - 54), GROUND_Y - 4, 108, 9)
        else:
            sw = 1.18 if pose == "slide" else 1.0 - 0.40 * clamp((p.y if pose == "jump" else 0.0) / 210.0, 0.0, 1.0)
            w = int(46 * sw)
            shadow = pygame.Rect(int(hx - w / 2), GROUND_Y - 6, w, 11)
        pygame.draw.ellipse(scene, mix(theme.ground_dark, (6, 5, 10), 0.55), shadow)
        spr = self.hero.sprite(pose, phase, vy)
        ox, oy = self.hero.origin
        scene.blit(spr, (int(round(hx - ox)), int(round(feet_y - oy))))

    def _draw_backdrop(self, scene, theme: Theme, seed: int, cam: float, pits) -> None:
        idx = self.zones.index(theme)
        scene.fill(theme.ground_dark)
        scene.blit(self.sky_surfs[idx], (0, 0))
        self._draw_stars(scene, theme, seed, cam)
        self._draw_clouds(scene, theme, seed, cam, high=True)
        self._draw_orb(scene, theme)
        self._draw_clouds(scene, theme, seed, cam, high=False)
        self._draw_far(scene, theme, seed, cam)
        self._draw_near(scene, theme, seed, cam)
        self._draw_ground(scene, theme, cam, pits)

    # ----- frame ----------------------------------------------------------

    def draw(self) -> None:
        scene = self.scene
        if self.state == "title":
            self.theme = self.zones[0]
            self._draw_backdrop(scene, self.zones[0], 0, self.title_cam, [])
            self._draw_particles(scene, self.title_cam)
            self._draw_hero(scene, TITLE_HERO_X, GROUND_Y, "run", self.t * 8.2, 0.0, blink=False)
            scene.blit(self.vignette, (0, 0))
            self._draw_title(scene)
        else:
            theme = self.theme
            cam = self.cam_x
            p = self.player
            pits = [o for o in self.obstacles if o.kind == "pit"]
            self._draw_backdrop(scene, theme, self.active_seed, cam, pits)
            self._draw_obstacles(scene, theme, cam)
            self._draw_items(scene, theme, cam)
            self._draw_particles(scene, cam)
            if self.state == "gameover":
                self._draw_hero(scene, HERO_X, GROUND_Y, "fallen", 0.0, 0.0, blink=False)
            else:
                if p.y > 0.0:
                    pose, ph, vy = "jump", 0.0, p.vy
                elif p.sliding:
                    pose, ph, vy = "slide", 0.0, 0.0
                else:
                    pose, ph, vy = "run", p.x * 0.028, 0.0
                self._draw_hero(scene, HERO_X, GROUND_Y - p.y, pose, ph, vy, blink=(self.state == "playing"))
            self._draw_floats(scene, cam)
            if self.hit_timer > 0.0:
                a = int(170 * clamp(self.hit_timer / 0.5, 0.0, 1.0))
                if a > 0:
                    self._flash.set_alpha(a)
                    scene.blit(self._flash, (0, 0))
            scene.blit(self.vignette, (0, 0))
            self._draw_hud(scene)
            if self.state in ("playing", "paused"):
                self._draw_announce(scene)
            if self.state == "paused":
                scene.blit(self.dim, (0, 0))
                self._draw_pause(scene)
            elif self.state == "gameover":
                scene.blit(self.dim, (0, 0))
                self._draw_gameover(scene)
        amp = 6.0 * clamp(self.hit_timer / 0.5, 0.0, 1.0) if self.state == "playing" else 0.0
        if amp > 0.05:
            ox = int(round(math.sin(self.t * 93.0) * amp))
            oy = int(round(math.cos(self.t * 77.0) * amp * 0.7))
            self.screen.fill((6, 6, 12))
            self.screen.blit(scene, (ox, oy))
        else:
            self.screen.blit(scene, (0, 0))

    def run(self) -> None:
        clock = pygame.time.Clock()
        while self.running:
            dt = clock.tick(FPS) / 1000.0
            self.handle_events()
            if not self.running:
                break
            self.update(min(dt, 0.05))
            self.draw()
            pygame.display.flip()


def main() -> int:
    os.environ.setdefault("SDL_VIDEO_CENTERED", "1")
    try:
        pygame.mixer.pre_init(44100, -16, 1, 512)
    except pygame.error:
        pass
    pygame.init()
    try:
        if pygame.mixer.get_init() is not None:
            pygame.mixer.quit()
        pygame.mixer.init(44100, -16, 1, 512)
    except pygame.error:
        pass
    try:
        screen = pygame.display.set_mode((W, H))
    except pygame.error as exc:
        print(f"Could not open a game window: {exc}", file=sys.stderr)
        pygame.quit()
        return 1
    pygame.display.set_caption("Prince of the Palace")
    try:
        pygame.display.set_icon(make_window_icon())
    except pygame.error:
        pass
    game = Game(screen)
    game.run()
    pygame.quit()
    return 0


if __name__ == "__main__":
    sys.exit(main())
