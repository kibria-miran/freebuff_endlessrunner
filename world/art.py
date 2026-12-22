"""Procedural 64x64 character sprites (no external image files needed)."""
from __future__ import annotations

import math

import pygame

SS = 2
CANVAS = 64
ANCHOR_X, ANCHOR_Y = 32, 60

PALETTES = {
    "player": dict(kind="player", robe=(228, 218, 194), robe_d=(170, 155, 134), robe_hi=(250, 244, 226),
                   accent=(166, 38, 52), accent_hi=(230, 92, 92), skin=(198, 144, 108), skin_d=(148, 102, 78),
                   metal=(224, 212, 176), metal_d=(136, 110, 62), boot=(72, 48, 40), outline=(24, 18, 26),
                   turban=(28, 92, 116), turban_hi=(82, 160, 178), eye=(32, 24, 28), glow=(255, 214, 130),
                   head="turban", weapon="sword", shield=None, bulk=1.0, robe_long=False),
    "swordsman": dict(kind="swordsman", robe=(156, 118, 84), robe_d=(108, 80, 60), robe_hi=(196, 158, 116),
                      accent=(118, 34, 34), accent_hi=(186, 62, 54), skin=(172, 126, 92), skin_d=(124, 88, 68),
                      metal=(188, 150, 96), metal_d=(108, 82, 48), boot=(60, 44, 36), outline=(22, 16, 20),
                      turban=(104, 42, 38), turban_hi=(170, 78, 62), eye=(255, 205, 110), glow=(255, 196, 96),
                      head="turban", weapon="sword", shield=None, bulk=1.08, robe_long=False),
    "archer": dict(kind="archer", robe=(52, 78, 66), robe_d=(34, 54, 48), robe_hi=(88, 118, 96),
                   accent=(128, 92, 54), accent_hi=(182, 136, 84), skin=(176, 130, 96), skin_d=(126, 90, 70),
                   metal=(150, 136, 110), metal_d=(88, 74, 58), boot=(46, 38, 32), outline=(20, 18, 22),
                   turban=(40, 64, 54), turban_hi=(80, 110, 88), eye=(255, 208, 110), glow=(255, 196, 96),
                   head="hood", weapon="bow", shield=None, bulk=0.92, robe_long=False),
    "shield_bearer": dict(kind="shield_bearer", robe=(102, 104, 116), robe_d=(66, 68, 82), robe_hi=(146, 150, 162),
                          accent=(128, 40, 40), accent_hi=(190, 72, 60), skin=(156, 116, 88), skin_d=(108, 80, 66),
                          metal=(158, 162, 174), metal_d=(82, 86, 100), boot=(48, 46, 54), outline=(20, 18, 24),
                          turban=(90, 94, 108), turban_hi=(142, 146, 160), eye=(255, 198, 100), glow=(255, 190, 90),
                          head="helm", weapon="mace", shield="round", bulk=1.32, robe_long=False),
    "sand_wraith": dict(kind="sand_wraith", robe=(74, 58, 104), robe_d=(46, 36, 70), robe_hi=(112, 92, 150),
                        accent=(176, 142, 84), accent_hi=(232, 198, 124), skin=(58, 46, 82), skin_d=(38, 30, 56),
                        metal=(188, 160, 110), metal_d=(96, 78, 58), boot=(40, 32, 58), outline=(18, 14, 28),
                        turban=(60, 46, 92), turban_hi=(104, 86, 148), eye=(236, 190, 255), glow=(222, 160, 255),
                        head="hood", weapon="sword", shield=None, bulk=0.92, robe_long=True, ghost=True),
    "iron_warden": dict(kind="iron_warden", robe=(72, 72, 88), robe_d=(44, 44, 58), robe_hi=(118, 120, 138),
                        accent=(150, 36, 42), accent_hi=(220, 78, 66), skin=(130, 100, 82), skin_d=(92, 70, 60),
                        metal=(132, 136, 152), metal_d=(66, 68, 84), boot=(40, 40, 50), outline=(16, 14, 22),
                        turban=(64, 66, 82), turban_hi=(120, 124, 144), eye=(255, 140, 90), glow=(255, 120, 80),
                        head="helm_horn", weapon="greatsword", shield="tower", bulk=1.48, robe_long=False),
    "vizier": dict(kind="vizier", robe=(56, 40, 84), robe_d=(34, 24, 56), robe_hi=(92, 70, 130),
                   accent=(196, 156, 76), accent_hi=(252, 222, 136), skin=(188, 150, 122), skin_d=(134, 104, 88),
                   metal=(214, 176, 88), metal_d=(128, 96, 46), boot=(38, 30, 50), outline=(16, 12, 24),
                   turban=(84, 48, 124), turban_hi=(146, 94, 190), eye=(255, 170, 255), glow=(240, 140, 255),
                   head="crown", weapon="staff", shield=None, bulk=1.12, robe_long=True),
    "merchant": dict(kind="merchant", robe=(88, 56, 96), robe_d=(58, 38, 68), robe_hi=(128, 88, 136),
                     accent=(212, 168, 82), accent_hi=(252, 226, 140), skin=(184, 138, 102), skin_d=(134, 98, 76),
                     metal=(220, 188, 110), metal_d=(120, 94, 52), boot=(52, 40, 46), outline=(22, 16, 24),
                     turban=(150, 88, 64), turban_hi=(208, 148, 110), eye=(40, 30, 32), glow=(255, 220, 140),
                     head="turban", weapon="none", shield=None, bulk=1.28, robe_long=True),
    "chronicler": dict(kind="chronicler", robe=(72, 88, 118), robe_d=(46, 58, 86), robe_hi=(110, 128, 160),
                       accent=(208, 190, 140), accent_hi=(250, 238, 200), skin=(186, 142, 110), skin_d=(136, 100, 82),
                       metal=(210, 196, 156), metal_d=(116, 102, 76), boot=(44, 44, 56), outline=(20, 18, 26),
                       turban=(66, 82, 112), turban_hi=(108, 128, 162), eye=(36, 30, 34), glow=(230, 230, 250),
                       head="hood", weapon="scroll", shield=None, bulk=0.98, robe_long=True),
}

PLAYER_ANIMS = {"idle": (4, 8.0), "run": (8, 13.0), "jump": (2, 1.0), "fall": (2, 1.0),
                "crouch": (2, 4.0), "roll": (6, 1.0), "parry": (4, 1.0),
                "attack_1": (5, 1.0), "attack_2": (5, 1.0), "attack_3": (5, 1.0),
                "heavy": (7, 1.0), "hurt": (3, 1.0), "dead": (6, 1.0), "ladder": (4, 10.0)}
ENEMY_ANIMS = {"idle": (4, 7.0), "patrol": (6, 10.0), "windup": (4, 1.0), "active": (3, 1.0),
               "recovery": (4, 1.0), "stunned": (3, 7.0), "hurt": (2, 1.0), "dead": (5, 1.0)}
LOOPING = {"idle", "run", "patrol", "crouch", "ladder", "stunned", "almost"}


class _Pen:
    def __init__(self) -> None:
        self.s = pygame.Surface((CANVAS * SS, CANVAS * SS), pygame.SRCALPHA)
        self.ss = SS

    def P(self, p):
        return (int(round((ANCHOR_X + p[0]) * SS)), int(round((ANCHOR_Y + p[1]) * SS)))

    def W(self, v: float) -> int:
        return max(1, int(round(v * SS)))

    def cap(self, color, a, b, width: float) -> None:
        A, B = self.P(a), self.P(b)
        w = self.W(width)
        pygame.draw.line(self.s, color, A, B, w)
        r = max(1, w // 2)
        pygame.draw.circle(self.s, color, A, r)
        pygame.draw.circle(self.s, color, B, r)

    def chain(self, pts, widths, color, outline=None, extra: float = 4.0) -> None:
        if outline is not None:
            for i, w in enumerate(widths):
                self.cap(outline, pts[i], pts[i + 1], w + extra)
        for i, w in enumerate(widths):
            self.cap(color, pts[i], pts[i + 1], w)

    def circle(self, color, c, r: float) -> None:
        pygame.draw.circle(self.s, color, self.P(c), self.W(r))

    def circle_at(self, color, C, r: float) -> None:
        """C is already in canvas output pixels (anchor-independent)."""
        pygame.draw.circle(self.s, color, (int(C[0] * SS), int(C[1] * SS)), self.W(r))

    def ocircle(self, color, c, r: float, outline=None, extra: float = 2.2) -> None:
        if outline is not None:
            self.circle(outline, c, r + extra)
        self.circle(color, c, r)

    def ellipse(self, color, c, rw: float, rh: float) -> None:
        cx, cy = self.P(c)
        rect = pygame.Rect(int(round(cx - rw * SS)), int(round(cy - rh * SS)), self.W(2 * rw), self.W(2 * rh))
        pygame.draw.ellipse(self.s, color, rect)

    def oellipse(self, color, c, rw: float, rh: float, outline=None, extra: float = 2.0) -> None:
        if outline is not None:
            self.ellipse(outline, c, rw + extra, rh + extra)
        self.ellipse(color, c, rw, rh)

    def poly(self, color, pts, outline=None, extra: float = 2.0) -> None:
        conv = [self.P(p) for p in pts]
        if outline is not None:
            w = self.W(extra * 2.0)
            for i in range(len(conv)):
                A, B = conv[i], conv[(i + 1) % len(conv)]
                pygame.draw.line(self.s, outline, A, B, w)
                pygame.draw.circle(self.s, outline, A, max(1, w // 2))
        pygame.draw.polygon(self.s, color, conv)

    def rrect(self, color, rect_local, radius=2.0, outline=None, extra: float = 2.0) -> None:
        x, y, w, h = rect_local
        if outline is not None:
            r = pygame.Rect(0, 0, self.W(w + 2 * extra), self.W(h + 2 * extra))
            r.center = self.P((x + w / 2, y + h / 2))
            pygame.draw.rect(self.s, outline, r, border_radius=max(1, self.W(radius + extra)))
        r = pygame.Rect(0, 0, self.W(w), self.W(h))
        r.center = self.P((x + w / 2, y + h / 2))
        pygame.draw.rect(self.s, color, r, border_radius=max(1, self.W(radius)))

    def finish(self) -> pygame.Surface:
        return pygame.transform.smoothscale(self.s, (CANVAS, CANVAS))


def _knee(hip, foot, bend: float, side: int):
    mx, my = (hip[0] + foot[0]) / 2.0, (hip[1] + foot[1]) / 2.0
    return (mx + bend * side, my - abs(bend) * 0.25)


def _draw_leg(pen, hip, foot, bend, side, pal, back: bool) -> None:
    out = pal["outline"]
    pants = pal["robe_d"] if back else pal["robe"]
    pants_d = pal["robe_d"]
    boot = pal["boot"]
    knee = _knee(hip, foot, bend, side)
    pen.chain([hip, knee], [6.6, 5.8], pants_d if back else pants, outline=out, extra=3.6)
    pen.chain([knee, foot], [5.4], boot, outline=out, extra=3.4)
    # boot cuff and toe
    toe = (foot[0] + 5.0, foot[1] - 0.6)
    pen.chain([foot, toe], [5.0], boot, outline=out, extra=3.2)
    if not back:
        pen.circle(pal["metal"], (knee[0] + 1.0, knee[1] - 0.5), 1.2)
        pen.chain([(foot[0] + 1.0, foot[1] - 2.2), (toe[0] - 1.0, toe[1] - 2.2)], [1.4], pal["robe_hi"])


def _draw_arm(pen, sh, hand, pal, back: bool, width: float = 6.0) -> None:
    out = pal["outline"]
    col = pal["robe_d"] if back else pal["robe"]
    elbow = ((sh[0] + hand[0]) / 2.0 - 1.5, (sh[1] + hand[1]) / 2.0 + 1.5)
    pen.chain([sh, elbow], [width], col, outline=out, extra=3.6)
    pen.chain([elbow, hand], [width - 1.2], pal["skin_d"] if back else pal["skin"], outline=out, extra=3.2)
    if not back:
        pen.circle(pal["accent"], (hand[0] + 0.5, hand[1] + 2.0), 2.2)
        pen.circle(pal["accent_hi"], (hand[0] + 0.5, hand[1] + 1.4), 0.9)


def _weapon_sword(pen, hand, tip, pal, curved: float = 1.0) -> None:
    out = pal["outline"]
    hx, hy = hand
    tx, ty = tip
    dx, dy = tx - hx, ty - hy
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length, dx / length
    mid = (hx + dx * 0.55 + nx * 3.0 * curved, hy + dy * 0.55 + ny * 3.0 * curved)
    pts = [hand, (hx + dx * 0.35, hy + dy * 0.35), mid, (hx + dx * 0.82, hy + dy * 0.82), tip]
    pen.chain(pts, [4.2, 4.6, 3.6, 2.4], pal["metal"], outline=out, extra=2.8)
    pen.chain(pts[1:4], [1.3, 1.1], pal["robe_hi"], color=None) if False else None
    # edge highlight
    pen.chain([pts[1], pts[2], pts[3]], [1.1, 1.0, 0.9], (250, 246, 232))
    # guard and grip
    guard_a = (hx + nx * 5.0 - dx / length * 1.0, hy + ny * 5.0 - dy / length * 1.0)
    guard_b = (hx - nx * 5.0 - dx / length * 1.0, hy - ny * 5.0 - dy / length * 1.0)
    pen.chain([guard_a, guard_b], [3.0], pal["metal_d"], outline=out, extra=2.4)
    pen.chain([(hx - dx / length * 5.0, hy - dy / length * 5.0), (hx + dx / length * 1.0, hy + dy / length * 1.0)],
              [3.8], pal["accent"], outline=out, extra=2.2)
    pen.circle(pal["accent_hi"], (hx, hy), 1.8)


def _weapon_bow(pen, hand, pal, pose: str, u: float) -> None:
    out = pal["outline"]
    hx, hy = hand
    cx, cy = hx + 1.5, hy
    pts = []
    for i in range(9):
        a = -1.15 + 2.3 * i / 8.0
        pts.append((cx + math.cos(a) * 13.0, cy + math.sin(a) * 13.0))
    pen.chain(pts, [2.6] * 8, pal["accent_hi"], outline=out, extra=2.6)
    top, bot = pts[0], pts[-1]
    pull = 0.0
    if pose == "windup":
        pull = 5.0 + 3.0 * u
    elif pose == "active":
        pull = 0.0
    string_mid = (cx - 2.0 - pull, cy)
    pen.chain([top, string_mid, bot], [1.2, 1.2], (232, 226, 208))
    if pose in ("windup", "active"):
        # arrow on the string
        start = string_mid if pose == "windup" else (cx, cy)
        pen.chain([start, (start[0] + 19.0, cy)], [1.8], (240, 230, 205), outline=out, extra=1.8)
        pen.poly(pal["metal"], [(start[0] + 21.0, cy), (start[0] + 16.0, cy - 2.6), (start[0] + 16.0, cy + 2.6)],
                 outline=out, extra=1.0)


def _weapon_staff(pen, hand, pal) -> None:
    out = pal["outline"]
    hx, hy = hand
    top = (hx + 1.0, hy - 25.0)
    bottom = (hx - 1.0, hy + 20.0)
    pen.chain([bottom, top], [3.4], pal["metal_d"], outline=out, extra=2.6)
    pen.chain([(hx + 0.5, hy - 16.0), (hx + 0.9, hy - 23.0)], [1.5], pal["accent_hi"])
    # hourglass ornament
    c = (hx + 1.0, hy - 28.5)
    pen.poly(pal["glow"], [(c[0] - 4.5, c[1] - 5), (c[0] + 4.5, c[1] - 5), (c[0], c[1])], outline=out, extra=1.8)
    pen.poly(pal["glow"], [(c[0] - 4.5, c[1] + 5), (c[0] + 4.5, c[1] + 5), (c[0], c[1])], outline=out, extra=1.8)
    pen.circle((255, 245, 210), c, 1.6)


def _weapon_mace(pen, hand, tip, pal) -> None:
    out = pal["outline"]
    hx, hy = hand
    tx, ty = tip
    pen.chain([hand, tip], [3.4], pal["metal_d"], outline=out, extra=2.4)
    pen.ocircle(pal["metal"], tip, 5.2, outline=out, extra=2.4)
    for a in range(0, 360, 60):
        px = tip[0] + math.cos(math.radians(a)) * 5.2
        py = tip[1] + math.sin(math.radians(a)) * 5.2
        pen.circle(pal["metal_d"], (px, py), 1.5)
    pen.circle(pal["accent_hi"], (tip[0] - 1.2, tip[1] - 1.4), 1.4)


def _weapon_scroll(pen, hand, pal) -> None:
    out = pal["outline"]
    hx, hy = hand
    pen.rrect(pal["accent_hi"], (hx - 5.0, hy - 3.0, 12.0, 7.0), radius=2.0, outline=out, extra=1.8)
    pen.chain([(hx - 1.0, hy - 1.0), (hx + 5.0, hy - 1.0)], [1.0], pal["metal_d"])
    pen.chain([(hx - 1.0, hy + 1.2), (hx + 4.0, hy + 1.2)], [1.0], pal["metal_d"])


def _draw_head(pen, head, pal, pose: str, tilt: float = 0.0) -> None:
    out = pal["outline"]
    hx, hy = head
    hx += tilt * 2.0
    style = pal["head"]
    skin, skin_d = pal["skin"], pal["skin_d"]
    eye = pal["eye"]
    if style in ("hood",):
        # dark hooded face with glowing eyes
        pen.poly(pal["turban"], [(hx - 9.5, hy + 4.0), (hx - 9.0, hy - 5.0), (hx - 3.5, hy - 10.5),
                                 (hx + 4.5, hy - 9.0), (hx + 8.0, hy - 2.0), (hx + 6.0, hy + 4.0)],
                 outline=out, extra=2.2)
        pen.ocircle(pal["skin_d"], (hx + 2.0, hy + 0.2), 5.2, outline=out, extra=1.4)
        pen.circle(eye, (hx + 1.2, hy - 0.4), 1.25)
        pen.circle(eye, (hx + 4.6, hy - 0.4), 1.25)
        pen.circle(pal["turban_hi"], (hx - 4.5, hy - 4.0), 1.4)
        # hood peak behind
        pen.poly(pal["robe_d"], [(hx - 8.0, hy - 2.0), (hx - 12.5, hy + 5.0), (hx - 6.0, hy + 3.0)], outline=out, extra=1.6)
        return
    # face (profile, looking right)
    pen.ocircle(skin, (hx, hy), 6.7, outline=out, extra=2.0)
    pen.circle(skin_d, (hx - 2.6, hy + 3.2), 2.2)
    pen.ocircle(skin, (hx + 6.0, hy + 0.8), 1.9, outline=out, extra=1.3)  # nose
    pen.circle(eye, (hx + 3.0, hy - 0.4), 1.35)
    pen.chain([(hx + 1.4, hy - 2.8), (hx + 5.0, hy - 3.0)], [1.4], out)
    if style == "turban":
        tc = (hx - 1.2, hy - 4.8)
        # plume behind
        pen.chain([(tc[0] - 5.0, tc[1] - 3.5), (tc[0] - 8.5, tc[1] - 8.5), (tc[0] - 5.0, tc[1] - 12.0)],
                  [2.8, 2.0], pal["turban"], outline=out, extra=2.2)
        pen.oellipse(pal["turban"], tc, 8.5, 5.8, outline=out, extra=2.0)
        pen.ellipse(pal["turban_hi"], (tc[0] - 1.0, tc[1] - 2.6), 5.0, 1.6)
        pen.chain([(hx - 7.0, hy - 2.0), (hx + 3.0, hy - 2.6), (hx + 7.0, hy - 1.6)], [3.0], pal["accent"],
                  outline=out, extra=2.2)
        pen.ocircle(pal["glow"], (hx + 4.6, hy - 2.2), 1.8, outline=out, extra=1.2)
    elif style in ("helm", "helm_horn"):
        pen.oellipse(pal["metal"], (hx - 0.5, hy - 2.2), 8.0, 7.2, outline=out, extra=2.0)
        pen.ellipse(pal["metal_d"], (hx - 3.0, hy - 0.8), 3.6, 1.6)
        pen.chain([(hx + 0.2, hy - 1.0), (hx + 6.6, hy - 1.0)], [3.4], out)
        pen.circle(eye, (hx + 3.0, hy - 1.0), 1.4)
        pen.chain([(hx - 1.0, hy - 8.0), (hx + 2.5, hy - 13.0), (hx + 8.0, hy - 12.0)], [3.0, 2.2], pal["accent_hi"],
                  outline=out, extra=2.2)
        if style == "helm_horn":
            pen.chain([(hx - 5.0, hy - 7.0), (hx - 10.5, hy - 12.0), (hx - 11.0, hy - 17.0)], [3.0, 1.8],
                      pal["metal"], outline=out, extra=2.2)
            pen.chain([(hx + 1.5, hy - 8.5), (hx - 2.0, hy - 14.5), (hx + 1.0, hy - 18.0)], [2.8, 1.6],
                      pal["metal"], outline=out, extra=2.2)
        else:
            pen.circle(pal["metal_d"], (hx - 0.5, hy - 2.8), 1.5)
    elif style == "crown":
        tc = (hx - 1.5, hy - 5.6)
        pen.oellipse(pal["turban"], tc, 10.0, 6.8, outline=out, extra=2.2)
        pen.oellipse(pal["turban_hi"], (tc[0] - 1.5, tc[1] - 3.0), 5.5, 1.8, outline=None)
        # tall crown/feather
        pen.poly(pal["metal"], [(hx - 6.0, hy - 9.5), (hx - 1.0, hy - 21.0), (hx + 5.0, hy - 10.0)], outline=out, extra=2.0)
        pen.circle(pal["glow"], (hx - 0.8, hy - 15.5), 2.0)
        pen.chain([(hx - 8.0, hy - 2.2), (hx + 3.0, hy - 2.8), (hx + 8.0, hy - 1.8)], [3.4], pal["accent"],
                  outline=out, extra=2.2)
        pen.ocircle(pal["glow"], (hx + 5.0, hy - 2.4), 2.2, outline=out, extra=1.2)
        pen.circle((255, 250, 235), (hx + 4.5, hy - 2.8), 0.9)
        # glowing eyes over face
        pen.circle(eye, (hx + 3.0, hy - 0.4), 1.5)
        pen.chain([(hx + 1.2, hy + 3.2), (hx + 5.4, hy + 2.8)], [1.4], out)


def _draw_shield(pen, sh, pal, pose: str, u: float) -> None:
    out = pal["outline"]
    style = pal["shield"]
    sx = sh[0] + 7.0
    sy = sh[1] + 10.0
    if pose in ("active", "windup"):
        sx += 3.0 if pose == "active" else 1.0
    elif pose == "stunned":
        sx += 1.0
        sy += 4.0
    if style == "tower":
        w, h, rad = 18.0, 29.0, 4.0
    elif style == "round":
        w, h, rad = 15.0, 24.0, 5.0
    else:
        w, h, rad = 12.0, 20.0, 5.0
    pen.rrect(pal["metal_d"], (sx - w / 2, sy - h / 2, w, h), radius=rad, outline=out, extra=2.6)
    pen.rrect(pal["metal"], (sx - w / 2 + 2.0, sy - h / 2 + 2.0, w - 4.0, h - 4.0), radius=max(1.0, rad - 1.5))
    pen.chain([(sx, sy - h / 2 + 4.5), (sx, sy + h / 2 - 4.5)], [1.6], pal["metal_d"])
    pen.chain([(sx - w / 2 + 3.5, sy), (sx + w / 2 - 3.5, sy)], [1.6], pal["metal_d"])
    pen.ocircle(pal["accent"], (sx, sy), 3.2, outline=out, extra=1.2)
    pen.circle(pal["accent_hi"], (sx - 0.6, sy - 0.7), 1.2)


def _draw_character(pose: str, phase: float, u: float, pal: dict) -> pygame.Surface:
    pen = _Pen()
    out = pal["outline"]
    bulk = pal["bulk"]
    kind = pal["kind"]
    robe_long = pal.get("robe_long", False)
    ghost = pal.get("ghost", False)
    s, c = math.sin(phase), math.cos(phase)
    bend = 3.0

    # --- rig defaults ------------------------------------------------------
    hip = (0.0, -20.0)
    shoulder = (2.0, -38.0)
    head = (4.0, -48.0)
    feet = [(-6.0, 0.0), (6.0, 0.0)]
    hand_b = (-3.0, -22.0)
    hand_f = (8.0, -23.0)
    tilt = 0.0
    head_tilt = 0.0
    shield_pose = pose
    body_rot = 0.0

    if pose == "idle":
        bob = s * 0.7
        hip = (0.0, -20.0 + bob); shoulder = (2.0, -38.0 + bob); head = (4.0, -48.0 + bob)
        hand_b = (-3.0, -22.0 + bob); hand_f = (8.0, -23.0 + bob)
    elif pose == "walk":
        bob = -1.3 * abs(s)
        hip = (0.0, -20.0 + bob); shoulder = (2.5, -38.0 + bob); head = (4.5, -48.0 + bob)
        feet = [(-9.0 * s, -max(0.0, c) * 4.0), (9.0 * s, -max(0.0, -c) * 4.0)]
        hand_b = (-4.0 - 5.0 * s, -23.0 + bob); hand_f = (8.0 + 5.0 * s, -23.0 + bob + 1.0)
        bend = 4.5
    elif pose in ("jump", "fall"):
        rising = pose == "jump"
        hip = (0.0, -21.0); shoulder = (2.0, -39.0); head = (4.0, -49.0)
        if rising:
            feet = [(-7.0, -4.0), (6.0, -8.0)]; hand_b = (-6.0, -28.0); hand_f = (9.0, -30.0)
        else:
            feet = [(-7.0, -2.0), (8.0, -4.0)]; hand_b = (-6.0, -22.0); hand_f = (10.0, -24.0)
        bend = 6.0
    elif pose == "crouch":
        hip = (0.0, -11.0 + s * 0.4); shoulder = (3.0, -27.0 + s * 0.4); head = (6.0, -36.0 + s * 0.4)
        feet = [(-9.0, 0.0), (9.0, 0.0)]; hand_b = (0.0, -14.0); hand_f = (11.0, -15.0); bend = 8.5
    elif pose == "roll":
        hip = (-1.0, -12.0); shoulder = (3.0, -21.0); head = (7.0, -28.0)
        feet = [(6.0, -5.0 + 1.5 * s), (10.0, -9.0 - 1.5 * s)]
        hand_b = (0.0, -16.0); hand_f = (8.0, -14.0 + 2.0 * s); bend = 8.0; head_tilt = 0.5
    elif pose == "parry":
        hip = (-1.0, -20.0); shoulder = (2.0, -38.0); head = (4.0, -48.0)
        feet = [(-8.0, 0.0), (7.0, 0.0)]; hand_b = (5.0, -30.0); hand_f = (15.0, -34.0); bend = 5.0
    elif pose == "ladder":
        alt = 1.0 if s >= 0 else -1.0
        hip = (0.0, -20.0 + 1.5 * alt); shoulder = (2.0, -38.0 + 1.2 * alt); head = (4.0, -48.0 + 1.0 * alt)
        feet = [(-3.0, -2.0 - (4.0 if alt > 0 else 0.0)), (3.0, -2.0 - (0.0 if alt > 0 else 4.0))]
        hand_b = (-1.0, -43.0 - (4.5 if alt > 0 else 0.0)); hand_f = (6.0, -43.0 - (0.0 if alt > 0 else 4.5))
        bend = 5.0
    elif pose == "windup":
        e = u
        hip = (-1.5 - 1.0 * e, -19.0); shoulder = (-2.0 - 2.0 * e, -36.5); head = (-1.5 - 2.2 * e, -46.5)
        feet = [(-8.0, 0.0), (7.0, 0.0)]
        hand_b = (-1.0, -43.0 - 2.0 * e); hand_f = (-5.0 - 1.5 * e, -46.0 - 2.0 * e); bend = 5.5
    elif pose == "active":
        e = u
        hip = (3.0 + 2.0 * e, -18.5); shoulder = (5.0 + 2.8 * e, -35.5); head = (7.0 + 2.8 * e, -45.5)
        feet = [(-10.0, 0.0), (9.0 + 1.5 * e, 0.0)]
        hand_b = (-6.0, -25.0); hand_f = (14.0 + 4.0 * e, -32.0 + 6.0 * e); bend = 6.5
    elif pose == "recovery":
        e = u
        hip = (2.0 * (1.0 - e), -19.0); shoulder = (2.0 + 2.5 * (1.0 - e), -36.5); head = (4.0 + 2.5 * (1.0 - e), -46.5)
        feet = [(-8.0, 0.0), (8.0, 0.0)]
        hand_b = (-3.0, -23.0); hand_f = (7.0 + 4.0 * (1.0 - e), -23.0 - 3.0 * (1.0 - e)); bend = 4.5
    elif pose in ("attack_1", "attack_2", "attack_3", "heavy"):
        heavy = pose == "heavy"
        if u < 0.45:
            e = u / 0.45
            if heavy:
                hip = (-1.5 - 1.5 * e, -19.0); shoulder = (-2.5 - 2.5 * e, -36.0); head = (-2.0 - 2.5 * e, -46.0)
                hand_b = (-2.0 + 4.0 * e, -40.0 - 4.0 * e); hand_f = (-1.0 - 3.0 * e, -47.0 - 2.0 * e)
            else:
                step = {"attack_1": 0.0, "attack_2": 1.0, "attack_3": 1.8}[pose]
                hip = (-1.0 - 0.8 * e + step * e * 0.6, -19.0); shoulder = (-1.5 - 1.5 * e + step * e, -36.5)
                head = (-1.0 - 1.6 * e + step * e, -46.5)
                hand_b = (0.5, -34.0); hand_f = (-3.0 - 2.0 * e + step, -45.0 - 2.0 * e)
            feet = [(-8.0, 0.0), (7.0 + (1.0 if heavy else 0.0), 0.0)]; bend = 5.5
        elif u < 0.72:
            e = (u - 0.45) / 0.27
            step = 2.0 if heavy else {"attack_1": 0.0, "attack_2": 0.6, "attack_3": 1.2}[pose]
            hip = (2.0 + 2.2 * e + step * 0.4, -18.5); shoulder = (4.0 + 3.0 * e + step * 0.4, -35.5)
            head = (6.0 + 3.0 * e + step * 0.4, -45.5)
            feet = [(-10.0, 0.0), (9.0 + 2.0 * e, 0.0)]
            hand_b = (-6.0, -25.0); hand_f = (11.0 + 6.0 * e + step * 1.5, -36.0 + 10.0 * e + step * 2.0); bend = 6.5
        else:
            e = (u - 0.72) / 0.28
            hip = (2.0 * (1.0 - e), -19.0); shoulder = (4.0 * (1.0 - e) + 2.0, -36.0); head = (6.0 * (1.0 - e) + 4.0, -46.0)
            feet = [(-8.0, 0.0), (9.0 - 1.0 * e, 0.0)]
            hand_b = (-3.0, -23.0); hand_f = (9.0 + 2.0 * (1.0 - e), -24.0 + 3.0 * (1.0 - e)); bend = 5.0
    elif pose == "hurt":
        e = u
        hip = (-2.0 - 1.0 * e, -19.0); shoulder = (-3.0 - 1.5 * e, -36.0); head = (-6.0 - 1.5 * e, -46.0)
        feet = [(-8.0, 0.0), (7.0, 0.0)]
        hand_b = (-8.0, -30.0 - 3.0 * e); hand_f = (8.0, -32.0 - 4.0 * e); bend = 5.0; head_tilt = -0.5
    elif pose == "stunned":
        hip = (0.0, -16.0); shoulder = (1.0 + 1.5 * s, -32.0); head = (3.0 + 2.5 * s, -41.0)
        feet = [(-8.0, 0.0), (7.0, 0.0)]
        hand_b = (-3.0, -18.0); hand_f = (7.0, -18.0); bend = 7.5; head_tilt = 0.6 * s
    elif pose == "dead":
        e = u
        hip = (2.0 + 2.0 * e, -6.0 - 3.0 * e); shoulder = (-10.0 - 5.0 * e, -9.0 - 3.0 * e); head = (-21.0 - 5.0 * e, -10.0 - 2.0 * e)
        feet = [(18.0, -3.0), (27.0 + 3.0 * e, -5.0)]
        hand_b = (-6.0 - 3.0 * e, -3.0); hand_f = (0.0 - 2.0 * e, -3.0); bend = -2.0; head_tilt = -1.0

    # --- ghostly robe back / body underlay ---------------------------------
    if ghost:
        pen.poly(pal["robe_d"], [(shoulder[0] - 9.0, shoulder[1] + 4.0), (hip[0] + 9.0, hip[1]),
                                 (hip[0] + 12.0, -2.0 + 2.0 * s), (hip[0] + 4.0, -1.0 - 2.0 * s),
                                 (hip[0] - 3.0, -2.0 + 2.0 * c), (hip[0] - 10.0, 0.0)], outline=out, extra=2.2)
        # fade lower wisps
        pen.chain([(hip[0] - 6.0, hip[1] + 4.0), (hip[0] - 3.0, -1.0), (hip[0] + 1.0, -5.0)], [5.0, 3.0], pal["robe"])
        pen.chain([(hip[0] + 4.0, hip[1] + 4.0), (hip[0] + 7.0, -1.0), (hip[0] + 9.0, -7.0)], [4.0, 2.5], pal["robe"])

    # back arm
    sh_b = (shoulder[0] - 2.0 * bulk, shoulder[1] + 2.5)
    _draw_arm(pen, sh_b, hand_b, pal, True, width=5.8 * bulk**0.5)

    # legs (skip for long robes and ghosts)
    if not robe_long and not ghost:
        _draw_leg(pen, (hip[0] - 1.5, hip[1] + 1.0), feet[0], bend, -1, pal, True)
        _draw_leg(pen, (hip[0] + 1.0, hip[1]), feet[1], bend, 1, pal, False)

    # --- torso / robe ------------------------------------------------------
    tw = 17.0 * bulk
    if pal["kind"] in ("shield_bearer", "iron_warden"):
        tw = 19.0 * bulk
        pen.chain([hip, shoulder], [tw], pal["robe_d"], outline=out, extra=4.6)
        pen.chain([hip, shoulder], [tw - 4.0], pal["robe"])
        pen.chain([(hip[0] - 5.0, hip[1] - 5.0), (shoulder[0] - 5.0, shoulder[1] + 4.0)], [4.0], pal["robe_hi"])
        # chest plate
        pen.rrect(pal["metal"], (shoulder[0] - 6.0, shoulder[1] + 4.0, 13.0, 9.0), radius=2.5, outline=out, extra=2.0)
        pen.chain([(shoulder[0] - 2.0, shoulder[1] + 6.0), (shoulder[0] + 4.0, shoulder[1] + 11.0)], [1.4], pal["metal_d"])
    else:
        pen.chain([hip, shoulder], [tw], pal["robe"], outline=out, extra=4.4)
        pen.chain([(hip[0] - 5.0, hip[1] - 5.0), (shoulder[0] - 5.0, shoulder[1] + 4.0)], [4.2], pal["robe_d"])
        pen.chain([(hip[0] + 4.0, hip[1] - 7.0), (shoulder[0] + 3.5, shoulder[1] + 6.0)], [2.0], pal["robe_hi"])
    if robe_long:
        # long robe skirt from hip to the ground, flared and tattered for ghosts
        flare = 10.0
        hem = [(-flare - 2.0, -1.0), (-flare * 0.5, -3.0 + 1.5 * s), (0.0, -1.0 - 1.5 * s),
               (flare * 0.5, -3.0 + 1.5 * c), (flare + 1.0, -1.0)]
        pts = [(hip[0] - tw / 2 + 1.0, hip[1] - 2.0), (hip[0] + tw / 2 - 1.0, hip[1] - 2.0)] + [(hip[0] + x, y if not ghost else min(y, hip[1] + 13.0)) for x, y in hem[::-1][:3]]
        if ghost:
            pts = [(hip[0] - tw / 2 + 1.0, hip[1] - 3.0), (hip[0] + tw / 2 - 1.0, hip[1] - 3.0),
                   (hip[0] + 11.0, -2.0 + 2.0 * s), (hip[0] + 4.0, -3.0 - 2.0 * s), (hip[0] - 4.0, -1.0 + 2.0 * c)]
        else:
            pts = [(hip[0] - tw / 2 + 1.0, hip[1] - 3.0), (hip[0] + tw / 2 - 1.0, hip[1] - 3.0),
                   (hip[0] + tw / 2 + 3.0, -1.0), (hip[0] + 3.0, -2.0), (hip[0] - 3.0, -1.0), (hip[0] - tw / 2 - 3.0, -1.0)]
        pen.poly(pal["robe"], pts, outline=out, extra=2.2)
        pen.chain([(hip[0] - tw / 2 + 2.0, hip[1] + 2.0), (hip[0] - tw / 2 - 1.0, -3.0)], [3.4], pal["robe_d"])
        pen.chain([(hip[0] + tw / 2 - 3.0, hip[1] + 2.0), (hip[0] + tw / 2 + 1.0, -3.0)], [2.0], pal["robe_hi"])
        # gold hem trim
        if not ghost:
            pen.chain([(hip[0] - tw / 2 - 2.0, -3.0), (hip[0] - 3.0, -4.0)], [1.8], pal["accent"])
            pen.chain([(hip[0] + 3.0, -4.0), (hip[0] + tw / 2 + 2.0, -3.0)], [1.8], pal["accent"])
        # front of skirt over legs
        pen.chain([hip, (hip[0] + 1.0, hip[1] + 8.0)], [tw - 3.0], pal["robe"])
    # sash + belt
    sash_top = (shoulder[0] - 5.0 * bulk, shoulder[1] + 6.0)
    sash_bot = (hip[0] + 5.0 * bulk, hip[1] - 2.5)
    pen.chain([sash_top, sash_bot], [4.6 * min(1.2, bulk)], pal["accent"], outline=out, extra=3.0)
    pen.chain([(sash_top[0] + 0.5, sash_top[1] + 2.0), (sash_bot[0] + 0.5, sash_bot[1] - 3.0)], [1.5], pal["accent_hi"])
    belt_a = (hip[0] - tw / 2 + 1.0, hip[1] - 1.0)
    belt_b = (hip[0] + tw / 2 - 1.0, hip[1] - 2.2)
    pen.chain([belt_a, belt_b], [4.4], pal["accent"], outline=out, extra=2.8)
    pen.ocircle(pal["metal"], (hip[0] + tw / 2 - 4.0, hip[1] - 1.8), 2.6, outline=out, extra=1.6)
    pen.circle(pal["glow"], (hip[0] + tw / 2 - 4.6, hip[1] - 2.4), 0.9)

    # --- head --------------------------------------------------------------
    _draw_head(pen, head, pal, pose, tilt if tilt else head_tilt)

    # --- front arm, weapon, shield -----------------------------------------
    sh_f = (shoulder[0] + 2.5 * bulk, shoulder[1] + 2.0)
    _draw_arm(pen, sh_f, hand_f, pal, False, width=6.2 * bulk**0.5)

    weapon = pal["weapon"]
    if pose == "dead":
        w_tip = (hand_f[0] + 13.0, hand_f[1] + 1.5)
    elif pose == "stunned":
        w_tip = (hand_f[0] + 8.0, hand_f[1] + 12.0)
    elif pose == "parry":
        w_tip = (hand_f[0] + 3.0, hand_f[1] - 23.0)
    elif pose == "windup":
        w_tip = (hand_f[0] - 8.0, hand_f[1] - 9.0)
    elif pose == "active":
        w_tip = (hand_f[0] + 11.0, hand_f[1] + 2.0)
    elif pose == "recovery":
        w_tip = (hand_f[0] + 9.0, hand_f[1] + 11.0)
    elif pose in ("attack_1", "attack_2", "attack_3", "heavy"):
        if u < 0.45:
            w_tip = (hand_f[0] - 8.0, hand_f[1] - 8.0)
        elif u < 0.72:
            w_tip = (hand_f[0] + 11.0, hand_f[1] + 2.0)
        else:
            w_tip = (hand_f[0] + 9.0, hand_f[1] + 11.0)
    elif pose == "ladder":
        w_tip = (hand_f[0] + 1.0, hand_f[1] + 9.0)
    elif pose in ("jump", "fall"):
        w_tip = (hand_f[0] + 8.0, hand_f[1] + 9.0)
    elif pose == "roll":
        w_tip = (hand_f[0] + 10.0, hand_f[1] + 6.0)
    else:
        w_tip = (hand_f[0] + 9.0, hand_f[1] + 17.0)

    if weapon == "sword":
        _weapon_sword(pen, hand_f, w_tip, pal, curved=1.0 if kind != "iron_warden" else 0.5)
    elif weapon == "greatsword":
        _weapon_sword(pen, hand_f, (hand_f[0] + (w_tip[0] - hand_f[0]) * 1.25, hand_f[1] + (w_tip[1] - hand_f[1]) * 1.25), pal, curved=0.4)
    elif weapon == "bow":
        _weapon_bow(pen, hand_f, pal, pose if pose in ("windup", "active") else "idle", u)
    elif weapon == "staff":
        _weapon_staff(pen, hand_f, pal)
    elif weapon == "mace":
        _weapon_mace(pen, hand_f, w_tip, pal)
    elif weapon == "scroll":
        _weapon_scroll(pen, hand_f, pal)

    if pal.get("shield"):
        _draw_shield(pen, (sh_f[0], sh_f[1]), pal, shield_pose, u)

    # hand over weapon grip
    pen.ocircle(pal["skin"], hand_f, 2.4, outline=out, extra=1.6)

    surf = pen.finish()
    if ghost:
        # soften the lower body for a spectral feel
        fade = pygame.Surface((CANVAS, CANVAS), pygame.SRCALPHA)
        for y in range(CANVAS):
            a = 255 if y < 42 else max(110, int(255 - (y - 42) * 6.0))
            pygame.draw.line(fade, (255, 255, 255, a), (0, y), (CANVAS, y))
        out_surf = surf.copy()
        out_surf.blit(fade, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        surf = out_surf
    if pose == "dead" and u > 0.6:
        surf = surf.copy()
        surf.set_alpha(int(255 - (u - 0.6) / 0.4 * 120))
    return surf


class CharacterArt:
    def __init__(self) -> None:
        self._sheets: dict[str, dict[str, list[pygame.Surface]]] = {}
        self._frames: dict[tuple, pygame.Surface] = {}

    def _build_sheet(self, kind: str) -> dict[str, list[pygame.Surface]]:
        pal = PALETTES[kind]
        anims = PLAYER_ANIMS if kind == "player" else ENEMY_ANIMS
        sheet: dict[str, list[pygame.Surface]] = {}
        for anim, (count, _fps) in anims.items():
            frames = []
            for i in range(count):
                if anim == "run":
                    pose, phase, u = "walk", math.tau * i / count, 0.0
                elif anim == "patrol":
                    pose, phase, u = "walk", math.tau * i / count, 0.0
                elif anim in ("idle", "crouch", "ladder", "stunned"):
                    pose, phase, u = anim, math.tau * i / count, 0.0
                else:
                    pose = anim
                    phase = 0.0
                    u = i / max(1, count - 1)
                frames.append(_draw_character(pose, phase, u, pal))
            sheet[anim] = frames
        return sheet

    def sheet(self, kind: str) -> dict[str, list[pygame.Surface]]:
        if kind not in self._sheets:
            self._sheets[kind] = self._build_sheet(kind)
        return self._sheets[kind]

    def anim_length(self, kind: str, anim: str) -> int:
        return len(self.sheet(kind)[anim])

    def anim_fps(self, kind: str, anim: str) -> float:
        table = PLAYER_ANIMS if kind == "player" else ENEMY_ANIMS
        return table.get(anim, (1, 8.0))[1]

    def frame(self, kind: str, anim: str, index: int, facing: int = 1, scale: float = 1.0) -> pygame.Surface:
        facing = 1 if facing >= 0 else -1
        key = (kind, anim, index, facing, round(scale, 3))
        surf = self._frames.get(key)
        if surf is None:
            frames = self.sheet(kind).get(anim)
            if not frames:
                frames = self.sheet(kind)[next(iter(self.sheet(kind)))]
            base = frames[index % len(frames)]
            surf = base if facing > 0 else pygame.transform.flip(base, True, False)
            if abs(scale - 1.0) > 1e-3:
                size = (max(1, int(round(CANVAS * scale))), max(1, int(round(CANVAS * scale))))
                surf = pygame.transform.smoothscale(surf, size)
            self._frames[key] = surf
        return surf


def radial_glow(radius: int, color, strength: int = 120) -> pygame.Surface:
    """Soft radial glow using normal alpha blending."""
    radius = max(2, int(radius))
    surf = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
    for r in range(radius, 0, -1):
        t = 1.0 - r / radius
        a = int(strength * (t ** 2.2))
        if a <= 0:
            continue
        pygame.draw.circle(surf, (color[0], color[1], color[2], a), (radius, radius), r)
    return surf
