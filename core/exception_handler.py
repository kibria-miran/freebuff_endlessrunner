"""Crash logging and an in-game error modal."""
from __future__ import annotations

import sys
import traceback

import pygame

from .logger import get_logger

LOG_TAIL = "Details were written to logs/error.log."


def log_exception(exc: BaseException) -> str:
    text = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
    get_logger().error("Unhandled exception:\n%s", text)
    return text


def install_excepthook() -> None:
    def hook(exc_type, exc, tb):
        get_logger().error("Unhandled exception:\n%s", "".join(traceback.format_exception(exc_type, exc, tb)))

    sys.excepthook = hook


def show_error_modal(surface: pygame.Surface, exc: BaseException, wait_ms: int = 4000) -> None:
    """Draw a simple error panel on the current display and wait for a key or timeout."""
    try:
        width, height = surface.get_size()
        dim = pygame.Surface((width, height), pygame.SRCALPHA)
        dim.fill((8, 6, 14, 215))
        surface.blit(dim, (0, 0))
        font = pygame.font.SysFont("liberationsans,dejavusans,arial", max(14, width // 55))
        small = pygame.font.SysFont("liberationsans,dejavusans,arial", max(12, width // 72))
        panel = pygame.Rect(0, 0, min(width - 60, 720), min(height - 60, 280))
        panel.center = (width // 2, height // 2)
        pygame.draw.rect(surface, (28, 22, 38), panel, border_radius=14)
        pygame.draw.rect(surface, (190, 150, 80), panel, 2, border_radius=14)
        surface.blit(font.render("The palace trembles: an error occurred", True, (245, 225, 180)), (panel.x + 24, panel.y + 20))
        msg = f"{type(exc).__name__}: {exc}"
        for i, line in enumerate(_wrap(msg, 74)[:3]):
            surface.blit(small.render(line, True, (225, 220, 230)), (panel.x + 24, panel.y + 64 + i * 22))
        surface.blit(small.render(LOG_TAIL, True, (180, 175, 190)), (panel.x + 24, panel.y + 140))
        surface.blit(small.render("Press any key to close.", True, (240, 200, 120)), (panel.x + 24, panel.y + 170))
        pygame.display.flip()
        clock = pygame.time.Clock()
        waited = 0
        while waited < wait_ms:
            for event in pygame.event.get():
                if event.type in (pygame.QUIT, pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                    return
            waited += clock.tick(30)
    except Exception:
        pass


def _wrap(text: str, size: int) -> list[str]:
    words = text.split()
    lines, current = [], ""
    for w in words:
        if len(current) + len(w) + 1 > size:
            lines.append(current)
            current = w
        else:
            current = (current + " " + w).strip()
    if current:
        lines.append(current)
    return lines
