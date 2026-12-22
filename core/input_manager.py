"""Buffered input state, key bindings and basic gamepad support."""
from __future__ import annotations

from dataclasses import dataclass, field

import pygame

ACTIONS = [
    "left", "right", "up", "down", "jump", "light", "heavy", "parry", "roll",
    "interact", "pause", "confirm", "cancel",
]

ACTION_LABELS = {
    "left": "Move Left", "right": "Move Right", "up": "Up / Ladder", "down": "Crouch / Drop",
    "jump": "Jump", "light": "Light Attack", "heavy": "Heavy / Riposte", "parry": "Parry / Block",
    "roll": "Dodge Roll", "interact": "Interact", "pause": "Pause", "confirm": "Confirm",
    "cancel": "Cancel / Back",
}

DEFAULT_BINDINGS: dict[str, list[int]] = {
    "left": [pygame.K_a, pygame.K_LEFT],
    "right": [pygame.K_d, pygame.K_RIGHT],
    "up": [pygame.K_w, pygame.K_UP],
    "down": [pygame.K_s, pygame.K_DOWN],
    "jump": [pygame.K_SPACE],
    "light": [pygame.K_j, pygame.K_z],
    "heavy": [pygame.K_k, pygame.K_x],
    "parry": [pygame.K_l, pygame.K_c],
    "roll": [pygame.K_LSHIFT],
    "interact": [pygame.K_e],
    "pause": [pygame.K_ESCAPE, pygame.K_p],
    "confirm": [pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE],
    "cancel": [pygame.K_ESCAPE, pygame.K_BACKSPACE],
}

KEY_NAMES = {
    pygame.K_SPACE: "Space", pygame.K_LSHIFT: "L-Shift", pygame.K_RSHIFT: "R-Shift",
    pygame.K_RETURN: "Enter", pygame.K_KP_ENTER: "Num Enter", pygame.K_ESCAPE: "Esc",
    pygame.K_BACKSPACE: "Backspace", pygame.K_LEFT: "Left", pygame.K_RIGHT: "Right",
    pygame.K_UP: "Up", pygame.K_DOWN: "Down", pygame.K_LCTRL: "L-Ctrl", pygame.K_RCTRL: "R-Ctrl",
    pygame.K_LALT: "L-Alt", pygame.K_TAB: "Tab",
}


def key_name(key: int) -> str:
    return KEY_NAMES.get(key, pygame.key.name(key).upper())


def clean_bindings(raw: dict | None) -> dict[str, list[int]]:
    result = {k: list(v) for k, v in DEFAULT_BINDINGS.items()}
    if isinstance(raw, dict):
        for action, keys in raw.items():
            if action in result and isinstance(keys, list):
                valid = [int(k) for k in keys if isinstance(k, int)]
                if valid:
                    result[action] = valid
    return result


@dataclass
class InputState:
    """One logic step of input. Tests can build this directly."""
    held: set[str] = field(default_factory=set)
    pressed: set[str] = field(default_factory=set)
    released: set[str] = field(default_factory=set)
    any_key: bool = False
    key_events: list[tuple[int, int]] = field(default_factory=list)

    def down(self, action: str) -> bool:
        return action in self.held

    def just(self, action: str) -> bool:
        return action in self.pressed

    def axis(self) -> float:
        return (1.0 if "right" in self.held else 0.0) - (1.0 if "left" in self.held else 0.0)

    def without_pressed(self) -> "InputState":
        return InputState(held=set(self.held), pressed=set(), released=set(),
                          any_key=False, key_events=[])


# Gamepad defaults: A jump, B crouch, X light, Y heavy, LB parry, RB roll, Start pause,
# left stick / D-pad move, D-pad Up is Interact for talking.
JOY_BUTTONS = {
    0: "jump", 1: "down", 2: "light", 3: "heavy", 4: "parry", 5: "roll",
    7: "pause", 11: "interact",
}
JOY_HAT_MOVE = {(0, 1): "up", (0, -1): "down", (-1, 0): "left", (1, 0): "right"}


class InputManager:
    def __init__(self, bindings: dict | None = None) -> None:
        self.bindings = clean_bindings(bindings)
        self.held: set[str] = set()
        self.pressed: set[str] = set()
        self.released: set[str] = set()
        self.any_key = False
        self.key_events: list[tuple[int, int]] = []
        self.mouse_buttons: set[int] = set()
        self.joy: pygame.joystick.Joystick | None = None
        self.joy_actions: set[str] = set()
        self.joy_buttons_prev: set[int] = set()
        self.last_device = "keyboard"
        self._init_joystick()

    def _init_joystick(self) -> None:
        try:
            if not pygame.joystick.get_init():
                pygame.joystick.init()
            if pygame.joystick.get_count() > 0:
                self.joy = pygame.joystick.Joystick(0)
                self.joy.init()
        except pygame.error:
            self.joy = None

    def set_bindings(self, bindings: dict) -> None:
        self.bindings = clean_bindings(bindings)

    def rebind(self, action: str, key: int) -> None:
        if action not in self.bindings:
            return
        for other in self.bindings:
            if key in self.bindings[other]:
                self.bindings[other] = [k for k in self.bindings[other] if k != key]
        self.bindings[action] = [key]

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            self.any_key = True
            self.key_events.append((event.key, 1))
            self.last_device = "keyboard"
        elif event.type == pygame.KEYUP:
            self.key_events.append((event.key, 0))
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 3):
            self.mouse_buttons.add(event.button)
            self.any_key = True
        elif event.type == pygame.MOUSEBUTTONUP and event.button in (1, 3):
            self.mouse_buttons.discard(event.button)
        elif event.type == pygame.JOYDEVICEADDED:
            self._init_joystick()

    def _poll_joystick(self, dt: float) -> set[str]:
        actions: set[str] = set()
        if self.joy is None:
            return actions
        try:
            ax = self.joy.get_axis(0)
            if ax > 0.2:
                actions.add("right")
                self.last_device = "gamepad"
            elif ax < -0.2:
                actions.add("left")
                self.last_device = "gamepad"
            if self.joy.get_numhats() > 0:
                hx, hy = self.joy.get_hat(0)
                if hx:
                    actions.add("right" if hx > 0 else "left")
                    self.last_device = "gamepad"
                if hy and (hx, hy) != (0, 1):
                    actions.add("up" if hy > 0 else "down")
                    self.last_device = "gamepad"
            buttons = {b for b in range(self.joy.get_numbuttons()) if self.joy.get_button(b)}
            for b in buttons:
                if b in JOY_BUTTONS:
                    actions.add(JOY_BUTTONS[b])
                    self.last_device = "gamepad"
            new_buttons = buttons - self.joy_buttons_prev
            for b in new_buttons:
                if b in JOY_BUTTONS:
                    self.pressed.add(JOY_BUTTONS[b])
                elif b == 0:
                    self.pressed.add("confirm")
                elif b == 1 and "pause" in actions:
                    self.pressed.add("cancel")
            if 6 in new_buttons:
                self.pressed.add("confirm")
            if 1 in new_buttons:
                self.pressed.add("cancel")
            if 6 in buttons:
                actions.add("confirm")
            self.joy_buttons_prev = buttons
            if any(actions) or new_buttons:
                self.last_device = "gamepad"
        except pygame.error:
            self.joy = None
        return actions

    def update(self, events: list[pygame.event.Event], dt: float = 1.0 / 60.0) -> InputState:
        for event in events:
            if event.type == pygame.JOYDEVICEADDED:
                self._init_joystick()
        old_held = set(self.held)
        key_down = set()
        for code, down in self.key_events:
            if down:
                key_down.add(code)
        # Keys held from a previous frame stay down unless a KEYUP arrived.
        for action, keys in self.bindings.items():
            if any(k in key_down for k in keys):
                pass
        # Rebuild the physical key set from the pygame key state plus event data.
        try:
            pressed_keys = pygame.key.get_pressed()
            physical = {i for i, v in enumerate(pressed_keys) if v}
        except (pygame.error, IndexError):
            physical = set()
        physical |= key_down
        new_held: set[str] = set()
        for action, keys in self.bindings.items():
            if any(k in physical for k in keys):
                new_held.add(action)
        if 1 in self.mouse_buttons:
            new_held.add("light")
        if 3 in self.mouse_buttons:
            new_held.add("parry")
        joy_actions = self._poll_joystick(dt)
        new_held |= joy_actions
        # Keyboard presses that map to no held action still count this frame.
        for code, down in self.key_events:
            if down:
                for action, keys in self.bindings.items():
                    if code in keys:
                        self.pressed.add(action)
        for btn, action in ((1, "light"), (3, "parry")):
            if btn in self.mouse_buttons and not any(btn == b for b in getattr(self, "_prev_mouse", set())):
                self.pressed.add(action)
        self._prev_mouse = set(self.mouse_buttons)
        self.pressed |= (new_held - old_held)
        self.released = old_held - new_held
        self.held = new_held
        state = InputState(held=set(self.held), pressed=set(self.pressed), released=set(self.released),
                           any_key=self.any_key, key_events=list(self.key_events))
        self.pressed = set()
        self.released = set()
        self.any_key = False
        self.key_events = []
        return state

    def rumble(self, ms: int, strength: float = 0.7) -> None:
        if self.joy is not None:
            try:
                self.joy.rumble(strength, strength, ms)
            except (pygame.error, AttributeError):
                pass
