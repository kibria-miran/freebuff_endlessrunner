"""Stack-based scene manager (Title, Gameplay, Pause and overlays)."""
from __future__ import annotations

from typing import Optional

import pygame


class Scene:
    opaque = True

    def __init__(self, app) -> None:
        self.app = app

    def on_enter(self) -> None:
        pass

    def on_exit(self) -> None:
        pass

    def handle_input(self, inp) -> None:
        pass

    def update(self, dt: float, inp) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        pass


class SceneManager:
    def __init__(self) -> None:
        self.stack: list[Scene] = []

    @property
    def top(self) -> Optional[Scene]:
        return self.stack[-1] if self.stack else None

    def clear(self) -> None:
        while self.stack:
            self.stack.pop().on_exit()

    def set(self, scene: Scene) -> None:
        self.clear()
        self.push(scene)

    def replace(self, scene: Scene) -> None:
        if self.stack:
            self.stack.pop().on_exit()
        self.push(scene)

    def push(self, scene: Scene) -> None:
        self.stack.append(scene)
        scene.on_enter()

    def pop(self) -> None:
        if self.stack:
            self.stack.pop().on_exit()

    def update(self, dt: float, inp) -> None:
        if not self.stack:
            return
        self.stack[-1].update(dt, inp)

    def draw(self, surface: pygame.Surface) -> None:
        if not self.stack:
            return
        idx = len(self.stack) - 1
        while idx > 0 and not self.stack[idx].opaque:
            idx -= 1
        for scene in self.stack[idx:]:
            scene.draw(surface)
