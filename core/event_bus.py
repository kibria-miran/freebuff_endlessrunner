"""Small publish/subscribe event bus for decoupled game events."""
from __future__ import annotations

from collections import defaultdict
from typing import Any, Callable


class EventBus:
    def __init__(self) -> None:
        self._listeners: dict[str, list[Callable[[Any], None]]] = defaultdict(list)
        self.history: list[tuple[str, Any]] = []

    def subscribe(self, name: str, callback: Callable[[Any], None]) -> None:
        self._listeners[name].append(callback)

    def unsubscribe(self, name: str, callback: Callable[[Any], None]) -> None:
        if callback in self._listeners.get(name, []):
            self._listeners[name].remove(callback)

    def emit(self, name: str, payload: Any = None) -> None:
        self.history.append((name, payload))
        if len(self.history) > 200:
            self.history = self.history[-200:]
        for cb in list(self._listeners.get(name, [])):
            cb(payload)

    def clear(self) -> None:
        self.history.clear()
