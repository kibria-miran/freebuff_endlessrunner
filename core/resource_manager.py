"""Cached fonts, JSON loading and a small surface cache."""
from __future__ import annotations

import json
from pathlib import Path

import pygame

from .logger import get_logger

SERIF = "p052,georgia,palatinolinotype,liberationserif,dejavuserif,timesnewroman"
SANS = "liberationsans,dejavusans,arial,helvetica"

FONT_SPECS = {
    "title": (SERIF, 44, True),
    "h1": (SERIF, 34, True),
    "h2": (SERIF, 27, True),
    "h3": (SERIF, 21, True),
    "h4": (SERIF, 17, True),
    "serif": (SERIF, 18, False),
    "body": (SANS, 16, False),
    "body_b": (SANS, 16, True),
    "small": (SANS, 14, False),
    "tiny": (SANS, 11, True),
    "num": (SANS, 16, True),
    "big_num": (SERIF, 26, True),
    "key": (SANS, 13, True),
    "hud": (SANS, 12, True),
    "quote": (SERIF, 18, False),
}


class Fonts:
    def __init__(self) -> None:
        self.fonts: dict[str, pygame.font.Font] = {}
        self.cache: dict[tuple, pygame.Surface] = {}
        for key, (name, size, bold) in FONT_SPECS.items():
            try:
                self.fonts[key] = pygame.font.SysFont(name, size, bold=bold)
            except pygame.error:
                self.fonts[key] = pygame.font.Font(None, size + 4)
                self.fonts[key].set_bold(bold)

    def render(self, text: str, key: str, color=(240, 232, 215), alpha: int = 255) -> pygame.Surface:
        ck = (text, key, tuple(color), alpha)
        surf = self.cache.get(ck)
        if surf is None:
            if len(self.cache) > 700:
                self.cache.clear()
            surf = self.fonts[key].render(text, True, color)
            if alpha < 255:
                surf = surf.copy()
                surf.set_alpha(alpha)
            self.cache[ck] = surf
        return surf

    def width(self, text: str, key: str = "body") -> int:
        return self.fonts[key].size(text)[0]

    def height(self, key: str = "body") -> int:
        return self.fonts[key].get_linesize()

    def wrap(self, text: str, key: str, max_width: int) -> list[str]:
        lines: list[str] = []
        for paragraph in text.split("\n"):
            if not paragraph.strip():
                lines.append("")
                continue
            current = ""
            for word in paragraph.split():
                trial = (current + " " + word).strip()
                if self.fonts[key].size(trial)[0] <= max_width or not current:
                    current = trial
                else:
                    lines.append(current)
                    current = word
            if current:
                lines.append(current)
        return lines

    def draw(self, surf: pygame.Surface, text: str, key: str = "body", color=(240, 232, 215), *,
             center=None, midleft=None, midright=None, topleft=None, topcenter=None,
             bottomcenter=None, bottomleft=None, bottomright=None, alpha: int = 255,
             shadow: bool = False) -> pygame.Rect:
        img = self.render(text, key, color, alpha)
        rect = img.get_rect()
        if center is not None:
            rect.center = (int(center[0]), int(center[1]))
        elif midleft is not None:
            rect.midleft = (int(midleft[0]), int(midleft[1]))
        elif midright is not None:
            rect.midright = (int(midright[0]), int(midright[1]))
        elif topleft is not None:
            rect.topleft = (int(topleft[0]), int(topleft[1]))
        elif topcenter is not None:
            rect.midtop = (int(topcenter[0]), int(topcenter[1]))
        elif bottomcenter is not None:
            rect.midbottom = (int(bottomcenter[0]), int(bottomcenter[1]))
        elif bottomleft is not None:
            rect.bottomleft = (int(bottomleft[0]), int(bottomleft[1]))
        elif bottomright is not None:
            rect.bottomright = (int(bottomright[0]), int(bottomright[1]))
        if shadow:
            sh = self.render(text, key, (0, 0, 0), min(255, alpha))
            surf.blit(sh, (rect.x + 2, rect.y + 2))
        surf.blit(img, rect)
        return rect

    def wrap_draw(self, surf: pygame.Surface, text: str, key: str, color, x: int, y: int,
                  max_width: int, line_gap: int = 4, alpha: int = 255, center: bool = False) -> int:
        lines = self.wrap(text, key, max_width)
        lh = self.height(key) + line_gap
        for i, line in enumerate(lines):
            if center:
                self.draw(surf, line, key, color, topcenter=(x, y + i * lh), alpha=alpha)
            else:
                self.draw(surf, line, key, color, topleft=(x, y + i * lh), alpha=alpha)
        return y + len(lines) * lh


class ResourceManager:
    def __init__(self) -> None:
        self.fonts = Fonts()
        self.cache: dict = {}

    def load_json(self, path: str | Path, default=None):
        p = Path(path)
        try:
            with p.open("r", encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError) as exc:
            get_logger().error("Cannot load JSON %s: %s", p, exc)
            return default

    def cached(self, key, builder):
        if key not in self.cache:
            self.cache[key] = builder()
        return self.cache[key]
