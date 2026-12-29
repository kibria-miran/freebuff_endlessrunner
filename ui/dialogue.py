"""Typewriter dialogue box, parchment note reader and portrait framing."""
from __future__ import annotations

import pygame


class DialogueBox:
    def __init__(self, speaker: str, pages: list[str], parchment: bool = False) -> None:
        self.speaker = speaker
        self.pages = list(pages) or [""]
        self.parchment = parchment
        self.page = 0
        self.chars = 0.0
        self.speed = 52.0
        self.finished = False
        self.blink = 0.0

    @property
    def current(self) -> str:
        return self.pages[self.page]

    @property
    def revealed(self) -> str:
        return self.current[: int(self.chars)]

    @property
    def fully_revealed(self) -> bool:
        return int(self.chars) >= len(self.current)

    def reveal_all(self) -> None:
        self.chars = float(len(self.current))

    def update(self, inp, dt: float) -> None:
        self.blink += dt
        if not self.fully_revealed:
            self.chars = min(float(len(self.current)), self.chars + self.speed * dt)
        advance = inp.just("confirm") or inp.just("interact")
        if inp.just("cancel") and self.parchment:
            self.finished = True
            return
        if advance or (inp.just("cancel") and not self.parchment):
            if not self.fully_revealed:
                self.reveal_all()
            elif self.page + 1 < len(self.pages):
                self.page += 1
                self.chars = 0.0
            else:
                self.finished = True

    def draw(self, fonts, surface: pygame.Surface) -> None:
        if self.parchment:
            self._draw_parchment(fonts, surface)
        else:
            self._draw_box(fonts, surface)

    def _draw_box(self, fonts, surface: pygame.Surface) -> None:
        panel = pygame.Rect(64, 388, 832, 128)
        shadow = panel.move(0, 5)
        sh = pygame.Surface(shadow.size, pygame.SRCALPHA)
        sh.fill((0, 0, 0, 100))
        surface.blit(sh, shadow.topleft)
        pygame.draw.rect(surface, (22, 17, 34), panel, border_radius=12)
        pygame.draw.rect(surface, (196, 154, 84), panel, 2, border_radius=12)
        pygame.draw.rect(surface, (74, 56, 96), panel.inflate(-8, -8), 1, border_radius=9)
        # speaker plate
        plate = fonts.width(self.speaker, "h4") + 34
        plate_rect = pygame.Rect(panel.x + 22, panel.y - 16, plate, 30)
        pygame.draw.rect(surface, (34, 26, 48), plate_rect, border_radius=8)
        pygame.draw.rect(surface, (196, 154, 84), plate_rect, 2, border_radius=8)
        fonts.draw(surface, self.speaker, "h4", (250, 226, 166), center=plate_rect.center)
        # portrait medallion
        cx, cy = panel.x + 64, panel.y + 70
        pygame.draw.circle(surface, (40, 30, 54), (cx, cy), 34)
        pygame.draw.circle(surface, (196, 154, 84), (cx, cy), 34, 2)
        fonts.draw(surface, self.speaker[:1].upper(), "h1", (240, 204, 130), center=(cx, cy - 2))
        x, y, w = panel.x + 114, panel.y + 26, panel.width - 142
        shown = self.revealed
        lines = fonts.wrap(shown, "serif", w)
        for i, line in enumerate(lines[:3]):
            fonts.draw(surface, line, "serif", (238, 230, 214), topleft=(x, y + i * 25))
        if self.fully_revealed and int(self.blink * 2.2) % 2 == 0:
            label = "Enter  Next" if self.page + 1 < len(self.pages) else "Enter  Close"
            fonts.draw(surface, label, "tiny", (240, 200, 120), bottomright=(panel.right - 20, panel.bottom - 12))
        if len(self.pages) > 1:
            fonts.draw(surface, f"{self.page + 1}/{len(self.pages)}", "tiny", (150, 140, 170),
                       bottomleft=(panel.x + 22, panel.bottom - 12))

    def _draw_parchment(self, fonts, surface: pygame.Surface) -> None:
        dim = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        dim.fill((8, 6, 14, 185))
        surface.blit(dim, (0, 0))
        panel = pygame.Rect(150, 86, 660, 368)
        pygame.draw.rect(surface, (24, 18, 22), panel.move(4, 6), border_radius=8)
        pygame.draw.rect(surface, (226, 208, 168), panel, border_radius=6)
        pygame.draw.rect(surface, (188, 160, 112), panel, 3, border_radius=6)
        pygame.draw.rect(surface, (204, 182, 138), panel.inflate(-18, -18), 1, border_radius=4)
        for k in range(3):
            pygame.draw.circle(surface, (176, 146, 100), (panel.x + 12, panel.y + 14 + k * (panel.height - 28) // 2), 4)
            pygame.draw.circle(surface, (176, 146, 100), (panel.right - 12, panel.y + 14 + k * (panel.height - 28) // 2), 4)
        fonts.draw(surface, self.speaker, "h2", (84, 52, 34), center=(panel.centerx, panel.y + 48))
        pygame.draw.line(surface, (150, 116, 76), (panel.x + 140, panel.y + 76), (panel.right - 140, panel.y + 76), 2)
        shown = self.revealed
        lines = fonts.wrap(shown, "quote", panel.width - 128)
        for i, line in enumerate(lines[:9]):
            fonts.draw(surface, line, "quote", (66, 44, 32), topleft=(panel.x + 64, panel.y + 98 + i * 26))
        if self.fully_revealed and int(self.blink * 2.2) % 2 == 0:
            fonts.draw(surface, "Enter  Close parchment", "tiny", (108, 72, 44), bottomcenter=(panel.centerx, panel.bottom - 18))
