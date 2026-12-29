"""Title, Pause, Settings, Game Over, Victory, Cutscene, Ending and Credits scenes."""
from __future__ import annotations

import copy
import math
import pygame

from core.input_manager import ACTION_LABELS, ACTIONS, key_name
from core.resource_manager import SANS, SERIF
from systems.save_manager import new_slot
from ui.game_scene import GameScene
from world.level_loader import LEVEL_NAMES
from world.renderer import _ART, glow

W, H = 960, 540
GOLD = (232, 196, 128)
CREAM = (246, 236, 214)
MUTED = (166, 154, 178)
DIM = (124, 114, 134)


def big_font(size: int, bold: bool = True):
    try:
        return pygame.font.SysFont(SERIF, size, bold=bold)
    except pygame.error:
        f = pygame.font.Font(None, size + 8)
        f.set_bold(bold)
        return f


def draw_dim(surface, alpha=160, color=(8, 6, 14)):
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    s.fill((*color, alpha))
    surface.blit(s, (0, 0))


def draw_panel(surface, rect: pygame.Rect, radius: int = 14, fill=(24, 18, 34), border=GOLD, alpha: int = 255):
    s = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(s, (*fill, alpha), s.get_rect(), border_radius=radius)
    surface.blit(s, rect.topleft)
    if border is not None:
        pygame.draw.rect(surface, border, rect, 2, border_radius=radius)
        pygame.draw.rect(surface, (78, 58, 96), rect.inflate(-10, -10), 1, border_radius=max(2, radius - 3))


def draw_option(surface, fonts, rect: pygame.Rect, label: str, selected: bool, enabled: bool = True,
                center_text: bool = False) -> None:
    if selected and enabled:
        pygame.draw.rect(surface, (78, 58, 100), rect, border_radius=8)
        pygame.draw.rect(surface, (238, 206, 132), rect, 2, border_radius=8)
    elif selected:
        pygame.draw.rect(surface, (46, 38, 58), rect, border_radius=8)
        pygame.draw.rect(surface, (130, 116, 138), rect, 1, border_radius=8)
    color = (255, 244, 216) if (selected and enabled) else (CREAM if enabled else DIM)
    if center_text:
        fonts.draw(surface, label, "h4", color, center=rect.center)
    else:
        fonts.draw(surface, label, "body_b", color, midleft=(rect.x + 32, rect.centery))
        if selected:
            fonts.draw(surface, ">", "body_b", (255, 232, 170), midleft=(rect.x + 12, rect.centery))


def footer(surface, fonts, text: str) -> None:
    fonts.draw(surface, text, "tiny", (176, 164, 190), center=(480, 516))


def fmt_time(seconds: float) -> str:
    seconds = max(0.0, float(seconds))
    m = int(seconds // 60)
    return f"{m:02d}:{seconds - m * 60:05.2f}"


# ---------------------------------------------------------------------------
# Title
# ---------------------------------------------------------------------------

_TITLE_BG = None


def _build_title_bg() -> pygame.Surface:
    global _TITLE_BG
    if _TITLE_BG is not None:
        return _TITLE_BG
    import random
    rng = random.Random(1207)
    s = pygame.Surface((W, H))
    top, bot = (12, 10, 34), (112, 56, 76)
    for y in range(H):
        t = y / (H - 1)
        pygame.draw.line(s, (int(top[0] + (bot[0] - top[0]) * t), int(top[1] + (bot[1] - top[1]) * t),
                           int(top[2] + (bot[2] - top[2]) * t)), (0, y), (W, y))
    for _ in range(140):
        x, y = rng.randint(0, W), rng.randint(0, 300)
        b = rng.randint(110, 230)
        pygame.draw.circle(s, (b, b, min(255, b + 20)), (x, y), 1 if rng.random() < 0.8 else 2)
    # moon
    moon = (712, 104)
    for radius, strength in ((170, 26), (120, 34), (84, 44)):
        g = glow(radius, (255, 200, 150), strength)
        s.blit(g, (moon[0] - radius, moon[1] - radius))
    pygame.draw.circle(s, (246, 226, 204), moon, 46)
    pygame.draw.circle(s, (226, 198, 182), (moon[0] - 14, moon[1] - 10), 12)
    pygame.draw.circle(s, (226, 198, 182), (moon[0] + 16, moon[1] + 12), 8)
    # clouds
    for i in range(6):
        cx, cy = 80 + i * 170 + rng.randint(-30, 30), 190 + rng.randint(-20, 40)
        for k in range(4):
            pygame.draw.ellipse(s, (70, 46, 86), (cx - 80 + k * 24, cy - 14 + (k % 2) * 6, 96, 28))
        pygame.draw.rect(s, (70, 46, 86), (cx - 60, cy, 130, 16), border_radius=8)
    # distant palace skyline
    for x, w, h in ((0, 90, 140), (110, 70, 100), (210, 110, 170), (350, 80, 120), (460, 130, 190),
                    (620, 70, 150), (720, 100, 130), (850, 90, 150), (930, 60, 90)):
        base = 480
        pygame.draw.rect(s, (38, 28, 62), (x, base - h, w, h + 30))
        pygame.draw.circle(s, (46, 34, 72), (x + w // 2, base - h), w * 0.55)
        pygame.draw.polygon(s, (38, 28, 62), [(x + w // 2 - 4, base - h - int(w * 0.55)), (x + w // 2, base - h - int(w * 0.55) - 46),
                                              (x + w // 2 + 4, base - h - int(w * 0.55))])
        for wy in range(3):
            wx = x + w // 2 - 5 + (wy % 2) * 16 - 8
            wyy = base - h + 34 + wy * 42
            if wyy < base:
                pygame.draw.rect(s, (210, 156, 92), (wx, wyy, 7, 15), border_radius=3)
    # floor terrace
    pygame.draw.rect(s, (18, 14, 30), (0, 478, W, 62))
    pygame.draw.line(s, (200, 162, 96), (0, 478), (W, 478), 2)
    for x in range(0, W, 60):
        pygame.draw.line(s, (44, 34, 56), (x, 480), (x - 28, H), 1)
    # framing pillars
    for px in (26, 904):
        pygame.draw.rect(s, (28, 22, 44), (px, 0, 42, H))
        pygame.draw.rect(s, (60, 46, 76), (px + 6, 0, 8, H))
        pygame.draw.rect(s, (200, 160, 94), (px - 8, 0, 58, 18), border_radius=4)
        pygame.draw.rect(s, (200, 160, 94), (px - 8, 470, 58, 18), border_radius=4)
        # banner
        top_b = 40
        pts = [(px + 10, top_b), (px + 34, top_b), (px + 34, top_b + 130), (px + 22, top_b + 112), (px + 10, top_b + 130)]
        pygame.draw.polygon(s, (128, 34, 50), pts)
        pygame.draw.line(s, (226, 190, 124), (px + 22, top_b + 8), (px + 22, top_b + 100), 2)
        pygame.draw.circle(s, (238, 202, 134), (px + 22, top_b + 26), 5)
    _TITLE_BG = s
    return s


class TitleScene:
    opaque = True

    def __init__(self, app) -> None:
        self.app = app
        self.fonts = app.fonts
        self.mode = "main"
        self.index = 0
        self.purpose = "new"
        self.pending_slot = 1
        self.t = 0.0
        self.alert_mode = False
        self.alerts: list[str] = []
        self.messages: list[str] = []
        self._refresh()

    def on_enter(self) -> None:
        self._refresh()
        self.audio = self.app.audio
        self.audio.play_music("bgm_title")

    def _refresh(self) -> None:
        self.summaries = self.app.saves.slot_summaries()
        self.completed = any(item["data"] and item["data"].get("stage5_done") for item in self.summaries)
        self.main_items: list[tuple[str, str, bool]] = [("new", "New Game", True)]
        has_any = any(item["data"] for item in self.summaries)
        self.main_items.append(("continue", "Continue", has_any))
        self.main_items.append(("boss", "Boss Rush", True))
        if self.completed:
            self.main_items.append(("ngplus", "New Game+", True))
        self.main_items.append(("settings", "Settings", True))
        self.main_items.append(("quit", "Quit", True))
        self.alerts = []
        for item in self.summaries:
            if item["note"]:
                self.alerts.append(item["note"])
        if self.alerts:
            self.alert_mode = True

    # ---- helpers -----------------------------------------------------------
    def _move(self, delta: int, items: list[tuple]) -> None:
        n = len(items)
        for _ in range(n):
            self.index = (self.index + delta) % n
            enabled = items[self.index][1] if len(items[self.index]) > 2 else items[self.index][2]
            if enabled:
                return

    def _current_items(self) -> list[tuple]:
        if self.mode == "main":
            return [(key, label, enabled) for key, label, enabled in self.main_items]
        if self.mode in ("slots", "boss"):
            out = []
            for item in self.summaries:
                data = item["data"]
                if self.mode == "boss":
                    enabled = data is not None
                elif self.purpose == "ngplus":
                    enabled = bool(data and data.get("stage5_done"))
                else:
                    enabled = True
                out.append((f"slot{item['slot']}", f"Slot {item['slot']}", enabled))
            if self.mode == "boss":
                out.append(("noupgrade", "No upgrades (base HP and Charms)", True))
            return out
        if self.mode == "overwrite":
            return [("no", "No, go back", True), ("yes", "Yes, overwrite", True)]
        if self.mode == "difficulty":
            return [("easy", "Easy", True), ("normal", "Normal", True), ("hard", "Hard", True)]
        return []

    # ---- update ------------------------------------------------------------
    def update(self, dt: float, inp) -> None:
        self.t += dt
        audio = self.app.audio
        if self.alert_mode:
            if inp.just("confirm") or inp.just("cancel") or inp.just("interact"):
                self.alert_mode = False
                self.index = 0
                audio.play("ui_click")
            return
        items = self._current_items()
        if not items:
            self.mode = "main"
            items = self._current_items()
        if inp.just("up"):
            self.index = (max(0, self.index) - 1) % len(items)
            audio.play("select")
        elif inp.just("down"):
            self.index = (max(0, self.index) + 1) % len(items)
            audio.play("select")
        elif inp.just("cancel"):
            if self.mode == "main":
                audio.play("ui_click")
            elif self.mode == "difficulty":
                self.mode = "slots"
                self.purpose = "new"
                self.index = max(0, self.pending_slot - 1)
                audio.play("ui_click")
            else:
                self.mode = "main"
                self.index = 0
                audio.play("ui_click")
            return
        elif inp.just("confirm") or (inp.just("interact") and self.mode != "main"):
            key, label = items[self.index % len(items)][0], items[self.index % len(items)][1]
            enabled = items[self.index % len(items)][2]
            if not enabled:
                audio.play("deny")
                return
            self._activate(key)
        elif inp.just("interact") and self.mode == "main":
            self._activate(items[self.index][0])

    def _activate(self, key: str) -> None:
        audio = self.app.audio
        audio.play("ui_click")
        mode = self.mode
        if mode == "main":
            if key == "new":
                self.mode = "slots"
                self.purpose = "new"
                self.index = 0
            elif key == "ngplus":
                self.mode = "slots"
                self.purpose = "ngplus"
                self.index = 0
            elif key == "continue":
                slot_id, data = self.app.saves.most_recent()
                if data is None:
                    self.alerts = ["No saved game was found."]
                    self.alert_mode = True
                elif data.get("stage5_done"):
                    self.alerts = ["This tale is complete. Start a New Game+ or a new game."]
                    self.alert_mode = True
                else:
                    self._continue(slot_id, data)
            elif key == "boss":
                self.mode = "boss"
                self.index = 0
            elif key == "settings":
                self.app.scenes.push(SettingsScene(self.app))
            elif key == "quit":
                self.app.quit_requested = True
        elif mode in ("slots", "boss"):
            item = self.summaries[self.index] if self.index < len(self.summaries) else None
            if mode == "boss" and key == "noupgrade":
                self._start_boss_rush(None)
                return
            slot_id = item["slot"]
            data = item["data"]
            if mode == "boss":
                self._start_boss_rush(data)
            elif self.purpose == "ngplus":
                if data and data.get("stage5_done"):
                    self._start_ngplus(slot_id, data)
            else:
                self.pending_slot = slot_id
                if data is not None:
                    self.mode = "overwrite"
                    self.index = 0
                else:
                    self.mode = "difficulty"
                    self.index = 1
        elif mode == "overwrite":
            if key == "yes":
                self.mode = "difficulty"
                self.index = 1
            else:
                self.mode = "slots"
                self.purpose = "new"
                self.index = max(0, self.pending_slot - 1)
        elif mode == "difficulty":
            self._start_new_game(self.pending_slot, key)

    # ---- start actions -----------------------------------------------------
    def _intro_scene(self, on_done) -> CutsceneScene:
        return CutsceneScene(self.app, INTRO_PAGES, on_done=on_done, tag="PROLOGUE")

    def _start_new_game(self, slot_id: int, difficulty: str) -> None:
        data = new_slot(difficulty)
        self.app.saves.save_slot(slot_id, data)

        def begin():
            self.app.scenes.replace(GameScene(self.app, data, slot_id, continue_mode=False))

        self.app.scenes.replace(self._intro_scene(begin))

    def _continue(self, slot_id: int, data: dict) -> None:
        data = copy.deepcopy(data)
        data["hp"] = data.get("max_hp", 10)
        data["stage"] = max(1, min(5, int(data.get("stage", 1))))
        self.app.scenes.replace(GameScene(self.app, data, slot_id, continue_mode=True))

    def _start_ngplus(self, slot_id: int, old: dict) -> None:
        data = new_slot(old.get("difficulty", "normal"), ng_plus=True, max_hp=int(old.get("max_hp", 10)),
                        charms_owned=list(old.get("charms_owned", [])),
                        charms_equipped=list(old.get("charms_equipped", [])))
        data["ng_plus"] = True
        self.app.saves.save_slot(slot_id, data)
        self.app.scenes.replace(GameScene(self.app, data, slot_id, continue_mode=False))

    def _start_boss_rush(self, slot_data: dict | None) -> None:
        if slot_data is None:
            data = new_slot("normal", boss_rush=True)
        else:
            data = copy.deepcopy(slot_data)
            data["boss_rush"] = True
            data["hp"] = data.get("max_hp", 10)
            data["shards"] = 0
            data["banked_shards"] = 0
            data["seals"] = [False] * 15
            data["notes"] = [False] * 5
            data["completed_stages"] = []
            data["stage5_done"] = False
            data["stage"] = 5
            data["checkpoint"] = {"x": None, "y": None, "altar_index": -1}
            data["stats"] = {"deaths": 0, "perfect_parries": 0, "backstabs": 0, "playtime": 0.0, "kills": 0}
        self.app.scenes.replace(GameScene(self.app, data, 0, boss_rush=True))

    # ---- drawing -----------------------------------------------------------
    def draw(self, surface: pygame.Surface) -> None:
        f = self.fonts
        surface.blit(_build_title_bg(), (0, 0))
        # pulsing palace glow behind the prince
        g = glow(150, (255, 190, 120), 34)
        surface.blit(g, (712 - 150, 340 - 150))
        # logo
        title_font = big_font(54)
        logo = title_font.render("SANDGLASS PRINCE", True, (250, 226, 170))
        shadow = title_font.render("SANDGLASS PRINCE", True, (18, 10, 24))
        surface.blit(shadow, (480 - logo.get_width() // 2 + 3, 36 + 4))
        surface.blit(logo, (480 - logo.get_width() // 2, 36))
        f.draw(surface, "A  TALE  OF  SAND,  SHADOW  AND  STEEL", "tiny", (226, 206, 190), center=(480, 104))
        # thin gold flourish
        for side in (-1, 1):
            pygame.draw.line(surface, (214, 176, 108), (480 + side * 150, 120), (480 + side * 235, 120), 1)
            pygame.draw.polygon(surface, (238, 202, 130), [(480 + side * 142, 120), (480 + side * 146, 116), (480 + side * 150, 120), (480 + side * 146, 124)])
        # prince
        idx = int(self.t * 8) % 4
        spr = _ART.frame("player", "idle", idx, 1, 2.75)
        px = 724 - spr.get_width() // 2
        py = 474 - int(spr.get_height() * 60 / 64)
        sh = pygame.Surface((150, 24), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0, 0, 0, 110), (0, 0, 130, 22))
        surface.blit(sh, (724 - 65, 466))
        surface.blit(spr, (px, py))
        # floating motes around prince
        for k in range(9):
            mx = 630 + (k * 53 + self.t * (18 + k * 3)) % 190
            my = 250 + (k * 71 - self.t * (24 + k * 2)) % 210
            pygame.draw.circle(surface, (255, 214, 150), (int(mx), int(my)), 2 if k % 3 else 3)

        if self.mode == "main":
            self._draw_main(surface)
        else:
            self._draw_sub(surface)
        if self.alert_mode:
            self._draw_alert(surface)

    def _draw_main(self, surface) -> None:
        f = self.fonts
        panel = pygame.Rect(86, 144, 420, 344 if len(self.main_items) > 5 else 306)
        draw_panel(surface, panel, 16, alpha=232)
        f.draw(surface, "THE CITADEL AWAITS", "tiny", (188, 166, 146), center=(panel.centerx, panel.y + 26))
        start_y = panel.y + 48
        for i, (key, label, enabled) in enumerate(self.main_items):
            rect = pygame.Rect(panel.x + 26, start_y + i * 42, panel.width - 52, 36)
            draw_option(surface, f, rect, label, i == self.index, enabled)
            if i == self.index and enabled:
                pygame.draw.circle(surface, (255, 226, 150), (rect.right - 22, rect.centery), 3)
        # active slot summary under panel
        recent_slot, recent = self.app.saves.most_recent()
        if recent:
            line = f"Last journey: Slot {recent_slot}  ·  {LEVEL_NAMES.get(int(recent.get('stage', 1)), '')}  ·  {str(recent.get('difficulty', 'normal')).title()}"
            f.draw(surface, line, "tiny", (216, 204, 208), center=(296, panel.bottom + 16))
        f.draw(surface, "Up / Down  Move     Enter  Select", "tiny", (176, 164, 190), center=(480, 520))
        f.draw(surface, "v3.1  ·  Fixed 60 Hz  ·  Single-player stealth action", "tiny", (120, 108, 136), center=(480, 536))

    def _draw_sub(self, surface) -> None:
        f = self.fonts
        panel = pygame.Rect(230, 128, 620, 372)
        draw_panel(surface, panel, 16, alpha=244)
        if self.mode in ("slots", "boss"):
            heading = "BOSS RUSH  ·  CHOOSE A SLOT" if self.mode == "boss" else ("NEW GAME+  ·  CHOOSE A COMPLETED SLOT" if self.purpose == "ngplus" else "NEW GAME  ·  CHOOSE A SLOT")
            f.draw(surface, heading, "h3", (250, 226, 170), center=(panel.centerx, panel.y + 32))
            sub = {"boss": "Bosses use the HP, Charms and difficulty of the chosen slot.",
                   "ngplus": "Keep Charms and Max HP. Enemies gain +40% HP. Parry windows use Hard timing.",
                   "new": "An occupied slot asks before it is overwritten."}[self.mode if self.mode == "boss" else self.purpose]
            f.draw(surface, sub, "small", MUTED, center=(panel.centerx, panel.y + 58))
            y = panel.y + 82
            items = self._current_items()
            for i, item in enumerate(self.summaries):
                data = item["data"]
                rect = pygame.Rect(panel.x + 30, y + i * 86, panel.width - 60, 74)
                enabled = items[i][2]
                selected = i == self.index
                if selected:
                    pygame.draw.rect(surface, (70, 52, 94) if enabled else (46, 38, 58), rect, border_radius=10)
                    pygame.draw.rect(surface, (238, 206, 132) if enabled else (130, 116, 138), rect, 2, border_radius=10)
                else:
                    pygame.draw.rect(surface, (32, 25, 46), rect, border_radius=10)
                    pygame.draw.rect(surface, (66, 52, 84), rect, 1, border_radius=10)
                col = CREAM if enabled else DIM
                f.draw(surface, f"SLOT {item['slot']}", "body_b", (250, 224, 160) if enabled else DIM, topleft=(rect.x + 18, rect.y + 10))
                if data is None:
                    f.draw(surface, "Empty", "body", DIM, topleft=(rect.x + 96, rect.y + 10))
                    f.draw(surface, "No journey recorded.", "small", (110, 100, 122), topleft=(rect.x + 18, rect.y + 40))
                else:
                    stage = int(data.get("stage", 1))
                    diff = str(data.get("difficulty", "normal")).title()
                    done = "  ·  STORY COMPLETE" if data.get("stage5_done") else ""
                    ng = "  ·  NG+" if data.get("ng_plus") else ""
                    f.draw(surface, f"Stage {stage}: {LEVEL_NAMES.get(stage, '')}", "body", col, topleft=(rect.x + 96, rect.y + 10))
                    seals = sum(1 for s in data.get("seals", []) if s)
                    info = f"{diff}{ng}{done}  ·  Shards {data.get('shards', 0)}  ·  Seals {seals}/15  ·  Deaths {data.get('stats', {}).get('deaths', 0)}"
                    f.draw(surface, info, "small", (196, 182, 196) if enabled else (116, 106, 128), topleft=(rect.x + 18, rect.y + 40))
                if selected:
                    pygame.draw.circle(surface, (255, 226, 150), (rect.right - 22, rect.y + 36), 4)
            if self.mode == "boss":
                i = len(self.summaries)
                rect = pygame.Rect(panel.x + 30, y + i * 86, panel.width - 60, 52)
                selected = i == self.index
                if selected:
                    pygame.draw.rect(surface, (70, 52, 94), rect, border_radius=10)
                    pygame.draw.rect(surface, (238, 206, 132), rect, 2, border_radius=10)
                else:
                    pygame.draw.rect(surface, (32, 25, 46), rect, border_radius=10)
                    pygame.draw.rect(surface, (66, 52, 84), rect, 1, border_radius=10)
                f.draw(surface, "No upgrades  (base HP and no Charms)", "body_b", CREAM, midleft=(rect.x + 20, rect.centery))
            footer(surface, f, "Up / Down  Choose     Enter  Confirm     Esc  Back")
        elif self.mode == "overwrite":
            slot = next((s for s in self.summaries if s["slot"] == self.pending_slot), None)
            heading = f"OVERWRITE SLOT {self.pending_slot}?"
            f.draw(surface, heading, "h2", (250, 226, 170), center=(panel.centerx, panel.y + 62))
            text = "This slot already holds a journey. Starting a new game erases it."
            f.draw(surface, text, "body", CREAM, center=(panel.centerx, panel.y + 122))
            if slot and slot["data"]:
                d = slot["data"]
                f.draw(surface, f"Stage {d.get('stage', 1)}  ·  {str(d.get('difficulty', 'normal')).title()}  ·  {sum(1 for s in d.get('seals', []) if s)} seals  ·  {d.get('shards', 0)} shards",
                       "small", MUTED, center=(panel.centerx, panel.y + 152))
            items = self._current_items()
            for i, (key, label, enabled) in enumerate(items):
                rect = pygame.Rect(panel.x + 130, panel.y + 208 + i * 52, panel.width - 260, 40)
                draw_option(surface, f, rect, label, i == self.index, enabled, center_text=True)
            footer(surface, f, "Up / Down  Choose     Enter  Confirm     Esc  Back")
        elif self.mode == "difficulty":
            f.draw(surface, "CHOOSE YOUR DIFFICULTY", "h2", (250, 226, 170), center=(panel.centerx, panel.y + 38))
            f.draw(surface, f"Slot {self.pending_slot}  ·  you can change difficulty only by starting a new game",
                   "small", MUTED, center=(panel.centerx, panel.y + 68))
            descs = {
                "easy": "Parry window 18f (8f Perfect / 10f Standard). Enemy damage x0.75. +25% Sand Shards.",
                "normal": "Parry window 12f (5f Perfect / 7f Standard). Enemy damage x1.0. The intended tale.",
                "hard": "Parry window 9f (4f Perfect / 5f Standard). Enemy damage x1.5. Spikes kill at 2 HP or less. No Sand Echo.",
            }
            keys = ["easy", "normal", "hard"]
            for i, key in enumerate(keys):
                rect = pygame.Rect(panel.x + 36, panel.y + 96 + i * 76, panel.width - 72, 64)
                draw_option(surface, f, rect, key.title(), i == self.index, True, center_text=False)
                f.wrap_draw(surface, descs[key], "small", (212, 200, 216) if i != self.index else (246, 236, 222),
                            rect.x + 130, rect.y + 10, rect.width - 156, line_gap=3)
            footer(surface, f, "Up / Down  Choose     Enter  Begin     Esc  Back")

    def _draw_alert(self, surface) -> None:
        f = self.fonts
        draw_dim(surface, 170)
        panel = pygame.Rect(220, 170, 520, 220)
        draw_panel(surface, panel, 14)
        f.draw(surface, "A SAVE FILE NEEDS ATTENTION", "h3", (250, 226, 170), center=(panel.centerx, panel.y + 38))
        y = panel.y + 74
        for msg in self.alerts[:4]:
            y = f.wrap_draw(surface, msg, "small", CREAM, panel.x + 36, y, panel.width - 72, line_gap=4) + 6
        f.draw(surface, "Enter  Close", "tiny", (240, 200, 120), center=(panel.centerx, panel.bottom - 22))


# ---------------------------------------------------------------------------
# Pause / Game Over / Victory overlays
# ---------------------------------------------------------------------------


class PauseScene:
    opaque = False

    def __init__(self, app) -> None:
        self.app = app
        self.fonts = app.fonts
        self.options = ["Resume", "Settings", "Restart from Altar", "Quit to Title"]
        self.index = 0

    def update(self, dt: float, inp) -> None:
        audio = self.app.audio
        if inp.just("up"):
            self.index = (self.index - 1) % len(self.options)
            audio.play("select")
        elif inp.just("down"):
            self.index = (self.index + 1) % len(self.options)
            audio.play("select")
        elif inp.just("pause") or inp.just("cancel"):
            audio.play("ui_click")
            self.app.scenes.pop()
        elif inp.just("confirm") or inp.just("interact"):
            audio.play("ui_click")
            opt = self.options[self.index]
            if opt == "Resume":
                self.app.scenes.pop()
            elif opt == "Settings":
                self.app.scenes.push(SettingsScene(self.app))
            elif opt == "Restart from Altar":
                self.app.scenes.pop()
                game = self.app.scenes.top
                if isinstance(game, GameScene):
                    game.respawn_at_altar()
            elif opt == "Quit to Title":
                self.app.scenes.set(TitleScene(self.app))

    def draw(self, surface: pygame.Surface) -> None:
        f = self.fonts
        draw_dim(surface, 155)
        panel = pygame.Rect(250, 140, 460, 300)
        draw_panel(surface, panel, 16)
        f.draw(surface, "PAUSED", "h1", (250, 226, 170), center=(panel.centerx, panel.y + 44))
        f.draw(surface, "The palace holds its breath.", "serif", (206, 194, 210), center=(panel.centerx, panel.y + 80))
        pygame.draw.line(surface, (140, 112, 74), (panel.x + 70, panel.y + 102), (panel.right - 70, panel.y + 102), 1)
        for i, opt in enumerate(self.options):
            rect = pygame.Rect(panel.x + 46, panel.y + 122 + i * 40, panel.width - 92, 34)
            draw_option(surface, f, rect, opt, i == self.index, True, center_text=True)
        f.draw(surface, "Up / Down  Choose     Enter  Confirm     Esc  Resume", "tiny", (170, 158, 184),
               center=(panel.centerx, panel.bottom - 16))


class GameOverScene:
    opaque = False

    def __init__(self, app, on_retry, on_title) -> None:
        self.app = app
        self.fonts = app.fonts
        self.on_retry = on_retry
        self.on_title = on_title
        self.options = ["Retry at Altar", "Return to Title"]
        self.index = 0
        self.t = 0.0

    def update(self, dt: float, inp) -> None:
        self.t += dt
        audio = self.app.audio
        if inp.just("up") or inp.just("down"):
            self.index = (self.index + 1) % len(self.options)
            audio.play("select")
        elif inp.just("confirm") or inp.just("interact"):
            audio.play("ui_click")
            choice = self.index
            game = self.app.scenes.stack[-2] if len(self.app.scenes.stack) >= 2 else None
            if choice == 0:
                self.app.scenes.pop()
                if self.on_retry:
                    self.on_retry()
            else:
                self.app.scenes.pop()
                if self.on_title:
                    self.on_title()
        elif inp.just("cancel"):
            self.app.scenes.pop()
            if self.on_retry:
                self.on_retry()

    def draw(self, surface: pygame.Surface) -> None:
        f = self.fonts
        draw_dim(surface, 170, (20, 6, 10))
        panel = pygame.Rect(230, 108, 500, 342)
        draw_panel(surface, panel, 16, fill=(28, 14, 22), border=(188, 112, 90))
        f.draw(surface, "THE SANDS CLAIM YOU", "h1", (238, 196, 150), center=(panel.centerx, panel.y + 48))
        f.draw(surface, "The Hourglass turns. The Altar calls you back.", "serif", (214, 192, 190),
               center=(panel.centerx, panel.y + 86))
        game = self.app.scenes.stack[-2] if len(self.app.scenes.stack) >= 2 else None
        if isinstance(game, GameScene):
            lines = [f"Deaths: {game.stats.get('deaths', 0)}     Shards: {game.slot['shards']}",
                     f"Seals: {sum(1 for s in game.slot['seals'] if s)} / 15     Best checkpoint: stage {game.stage}"]
            for i, line in enumerate(lines):
                f.draw(surface, line, "small", (206, 190, 196), center=(panel.centerx, panel.y + 124 + i * 22))
        for i, opt in enumerate(self.options):
            rect = pygame.Rect(panel.x + 80, panel.y + 190 + i * 48, panel.width - 160, 38)
            draw_option(surface, f, rect, opt, i == self.index, True, center_text=True)
        f.draw(surface, "Retry restores full HP and Stamina at your last Altar.", "tiny", (160, 146, 164),
               center=(panel.centerx, panel.bottom - 18))


class VictoryScene:
    opaque = False

    def __init__(self, app, heading: str, sub: str, lines: list[str], options: list[str], on_choose) -> None:
        self.app = app
        self.fonts = app.fonts
        self.heading = heading
        self.sub = sub
        self.lines = lines
        self.options = options
        self.on_choose = on_choose
        self.index = 0
        self.t = 0.0

    def update(self, dt: float, inp) -> None:
        self.t += dt
        audio = self.app.audio
        if inp.just("up") or inp.just("down"):
            self.index = (self.index + 1) % len(self.options)
            audio.play("select")
        elif inp.just("confirm") or inp.just("interact") or inp.just("cancel"):
            audio.play("ui_click")
            self.on_choose(self.index)

    def draw(self, surface: pygame.Surface) -> None:
        f = self.fonts
        draw_dim(surface, 165)
        panel_h = 300 + len(self.lines) * 24 + len(self.options) * 46
        panel = pygame.Rect(0, 0, 620, min(500, panel_h))
        panel.center = (480, 270)
        draw_panel(surface, panel, 16)
        for k in range(3):
            g = glow(70 - k * 14, (255, 210, 130), 50)
            surface.blit(g, (panel.centerx - g.get_width() // 2, panel.y + 44 - g.get_height() // 2))
        f.draw(surface, self.heading, "h1", (252, 230, 176), center=(panel.centerx, panel.y + 44))
        f.draw(surface, self.sub, "tiny", (188, 168, 190), center=(panel.centerx, panel.y + 76))
        pygame.draw.line(surface, (156, 126, 82), (panel.x + 70, panel.y + 96), (panel.right - 70, panel.y + 96), 1)
        y = panel.y + 112
        for line in self.lines:
            f.draw(surface, line, "body", (236, 226, 214), center=(panel.centerx, y))
            y += 24
        y += 12
        for i, opt in enumerate(self.options):
            rect = pygame.Rect(panel.x + 140, y + i * 44, panel.width - 280, 36)
            draw_option(surface, f, rect, opt, i == self.index, True, center_text=True)
        f.draw(surface, "Enter  Confirm", "tiny", (168, 156, 180), center=(panel.centerx, panel.bottom - 18))


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------


class SettingsScene:
    opaque = True

    def __init__(self, app) -> None:
        self.app = app
        self.fonts = app.fonts
        self.settings = app.settings
        self.rows = [
            ("master", "Master Volume", "slider", "Overall loudness of music and effects."),
            ("music", "Music Volume", "slider", "Loudness of the background music."),
            ("sfx", "SFX Volume", "slider", "Loudness of combat and interface sounds."),
            ("screen_shake", "Screen Shake", "slider", "Strength of camera shake. Set to 0 to turn it off."),
            ("fullscreen", "Fullscreen", "toggle", "Borderless full desktop display (Windows, Linux, macOS)."),
            ("integer_scale", "Integer Scaling", "toggle", "Use a crisp 2x window when the desktop allows it."),
            ("speedrun_timer", "Speedrun Timer", "toggle", "Show a playtime clock in the HUD."),
            ("rebind", "Rebind Keys", "button", "Change the keyboard mapping for every action."),
            ("back", "Back", "button", "Save settings and return."),
        ]
        self.index = 0
        self.rebind_mode = False
        self.rebind_index = 0
        self.listening = False
        self.msg = ""

    def _apply(self) -> None:
        self.msg = "Settings applied." if self.app.apply_settings() else "Settings saved (display change was not possible)."
        self.app.saves.save_settings(self.settings)

    def update(self, dt: float, inp) -> None:
        audio = self.app.audio
        if self.listening:
            for code, down in inp.key_events:
                if not down:
                    continue
                if code == pygame.K_ESCAPE:
                    self.listening = False
                    self.msg = "Rebind cancelled."
                    audio.play("ui_click")
                    return
                action = ACTIONS[self.rebind_index]
                self.app.input_manager.rebind(action, code)
                self.settings["bindings"] = {k: list(v) for k, v in self.app.input_manager.bindings.items()}
                self.listening = False
                self.msg = f"{ACTION_LABELS[action]} is now bound to {key_name(code)}."
                self.app.saves.save_settings(self.settings)
                audio.play("ui_click")
                return
            return
        if self.rebind_mode:
            if inp.just("up"):
                self.rebind_index = (self.rebind_index - 1) % len(ACTIONS)
                audio.play("select")
            elif inp.just("down"):
                self.rebind_index = (self.rebind_index + 1) % len(ACTIONS)
                audio.play("select")
            elif inp.just("confirm") or inp.just("interact"):
                self.listening = True
                self.msg = "Press a key. Esc cancels."
                audio.play("ui_click")
            elif inp.just("cancel") or inp.just("pause"):
                self.rebind_mode = False
                audio.play("ui_click")
            return
        n = len(self.rows)
        if inp.just("up"):
            self.index = (self.index - 1) % n
            audio.play("select")
        elif inp.just("down"):
            self.index = (self.index + 1) % n
            audio.play("select")
        elif inp.just("cancel") or inp.just("pause"):
            self.app.scenes.pop()
            audio.play("ui_click")
        else:
            key, label, kind, _desc = self.rows[self.index]
            if kind == "slider":
                if inp.just("left") or inp.just("right"):
                    step = 0.1 if key != "screen_shake" else 0.1
                    hi = 1.0 if key != "screen_shake" else 1.5
                    val = float(self.settings.get(key, 0.8)) + (step if inp.just("right") else -step)
                    self.settings[key] = round(max(0.0, min(hi, val)), 2)
                    self._apply()
                    audio.play("select")
            elif kind == "toggle":
                if inp.just("confirm") or inp.just("interact") or inp.just("left") or inp.just("right"):
                    self.settings[key] = not bool(self.settings.get(key, False))
                    self._apply()
                    audio.play("ui_click")
            elif kind == "button" and (inp.just("confirm") or inp.just("interact")):
                if key == "back":
                    self.app.saves.save_settings(self.settings)
                    audio.play("ui_click")
                    self.app.scenes.pop()
                elif key == "rebind":
                    self.rebind_mode = True
                    self.rebind_index = 0
                    self.msg = ""
                    audio.play("ui_click")

    def draw(self, surface: pygame.Surface) -> None:
        f = self.fonts
        # soft background gradient
        top, bot = (16, 12, 32), (58, 36, 72)
        for y in range(H):
            t = y / (H - 1)
            pygame.draw.line(surface, (int(top[0] + (bot[0] - top[0]) * t), int(top[1] + (bot[1] - top[1]) * t),
                               int(top[2] + (bot[2] - top[2]) * t)), (0, y), (W, y))
        for i in range(40):
            x = (i * 197) % W
            y = (i * 83) % H
            pygame.draw.circle(surface, (110, 96, 140), (x, y), 1)
        panel = pygame.Rect(96, 28, 768, 486)
        draw_panel(surface, panel, 16, fill=(18, 14, 30), alpha=240)
        f.draw(surface, "SETTINGS", "h1", (250, 226, 170), center=(panel.centerx, panel.y + 36))
        if self.rebind_mode:
            self._draw_rebind(surface, panel)
            return
        y = panel.y + 76
        for i, (key, label, kind, desc) in enumerate(self.rows):
            rect = pygame.Rect(panel.x + 34, y + i * 40, panel.width - 68, 34)
            selected = i == self.index
            if selected:
                pygame.draw.rect(surface, (70, 52, 94), rect, border_radius=8)
                pygame.draw.rect(surface, (238, 206, 132), rect, 2, border_radius=8)
            f.draw(surface, label, "body_b", (255, 244, 216) if selected else CREAM, midleft=(rect.x + 22, rect.centery))
            if kind == "slider":
                val = float(self.settings.get(key, 0.0))
                hi = 1.0 if key != "screen_shake" else 1.5
                bar = pygame.Rect(rect.x + 250, rect.centery - 5, 320, 10)
                pygame.draw.rect(surface, (42, 34, 56), bar, border_radius=5)
                w = int(bar.width * max(0.0, min(1.0, val / hi)))
                if w > 0:
                    pygame.draw.rect(surface, (222, 180, 100), (bar.x, bar.y, w, bar.height), border_radius=5)
                    pygame.draw.circle(surface, (255, 238, 196), (bar.x + w, bar.centery), 7)
                f.draw(surface, f"{int(round(val / hi * 100))}%", "body_b", (246, 230, 196), midleft=(bar.right + 16, rect.centery))
            elif kind == "toggle":
                on = bool(self.settings.get(key, False))
                pill = pygame.Rect(rect.right - 130, rect.centery - 12, 56, 24)
                pygame.draw.rect(surface, (84, 64, 104) if on else (44, 36, 58), pill, border_radius=12)
                pygame.draw.rect(surface, (222, 180, 100) if on else (120, 108, 134), pill, 2, border_radius=12)
                pygame.draw.circle(surface, (255, 238, 196) if on else (156, 146, 168),
                                   (pill.right - 12 if on else pill.x + 12, pill.centery), 8)
                f.draw(surface, "ON" if on else "OFF", "tiny", (246, 230, 196), midright=(pill.x - 12, rect.centery))
            elif kind == "button":
                f.draw(surface, ">", "body_b", (250, 224, 150), midright=(rect.right - 20, rect.centery))
        # description + message
        desc = self.rows[self.index][3]
        f.draw(surface, desc, "small", (200, 188, 210), center=(panel.centerx, panel.bottom - 52))
        if self.msg:
            f.draw(surface, self.msg, "tiny", (240, 206, 150), center=(panel.centerx, panel.bottom - 32))
        f.draw(surface, "Up / Down  Choose     Left / Right  Adjust     Enter  Toggle / Open     Esc  Back", "tiny",
               (168, 156, 182), center=(panel.centerx, panel.bottom - 14))

    def _draw_rebind(self, surface, panel: pygame.Rect) -> None:
        f = self.fonts
        f.draw(surface, "REBIND KEYS", "h3", (236, 208, 156), center=(panel.centerx, panel.y + 74))
        cols = 2
        start_y = panel.y + 100
        for i, action in enumerate(ACTIONS):
            col = i % cols
            row = i // cols
            rect = pygame.Rect(panel.x + 44 + col * 344, start_y + row * 38, 330, 32)
            selected = i == self.rebind_index
            if selected:
                pygame.draw.rect(surface, (70, 52, 94), rect, border_radius=8)
                pygame.draw.rect(surface, (238, 206, 132), rect, 2, border_radius=8)
            f.draw(surface, ACTION_LABELS[action], "body", (252, 240, 216) if selected else CREAM, midleft=(rect.x + 16, rect.centery))
            keys = self.app.input_manager.bindings.get(action, [])
            label = " / ".join(key_name(k) for k in keys[:3]) if keys else "-"
            f.draw(surface, label, "body_b", (250, 224, 150) if selected else (210, 198, 190), midright=(rect.right - 16, rect.centery))
        msg = "Press any key to bind it. Esc cancels." if self.listening else "Up / Down  Choose     Enter  Rebind     Esc  Back"
        f.draw(surface, msg, "small" if self.listening else "tiny", (248, 208, 140) if self.listening else (176, 164, 190),
               center=(panel.centerx, panel.bottom - 30))
        if self.msg:
            f.draw(surface, self.msg, "tiny", (200, 188, 210), center=(panel.centerx, panel.bottom - 54))


# ---------------------------------------------------------------------------
# Cutscenes / endings / credits
# ---------------------------------------------------------------------------

INTRO_PAGES = [
    {"tag": "I", "title": "The Shattered Hourglass",
     "text": "The Royal Hourglass is broken. The Grand Vizier spoke a name no scribe dares write, and time inside the Citadel stopped. Sand moves where people once stood.",
     "art": "hourglass"},
    {"tag": "II", "title": "The Exile Returns",
     "text": "You are the exiled Prince of the desert kingdom. You carry a curved shamshir and one shard of the Sandglass. Tonight you come back through the Sunken Dungeons.",
     "art": "exile"},
    {"tag": "III", "title": "The Fractured Citadel",
     "text": "Master the parry. Walk in shadow. Claim the fifteen Royal Seals from the Citadel's five stages, reach the Hourglass Sanctum, and end the Vizier's pact.",
     "art": "citadel"},
]

ENDING_STANDARD_PAGES = [
    {"tag": "ENDING", "title": "The Hourglass Closes",
     "text": "The Vizier falls. The sand begins to move again. You close the Royal Hourglass with the seals you carry. The Citadel breathes, though some chambers stay frozen in time.",
     "art": "ending_standard"},
    {"tag": "ENDING", "title": "The Doors That Stay Shut",
     "text": "At dawn you leave the palace. The desert remembers an exiled prince who came home. But sealed doors remain closed, and the true dawn is still waiting for every Royal Seal.",
     "art": "ending_standard"},
]

ENDING_TRUE_PAGES = [
    {"tag": "TRUE ENDING", "title": "Fifteen Seals Like Small Suns",
     "text": "Every Royal Seal is set. The Royal Hourglass closes. Stolen grains return to their hours. The Vizier is only a man again, and time passes through him.",
     "art": "ending_true"},
    {"tag": "TRUE ENDING", "title": "The Citadel Wakes",
     "text": "Bells ring in the Sunken Cloister. Lamps light the Royal Archives. In the Courtyard the fountains run. The Prince takes back the hours that were taken from him.",
     "art": "ending_true"},
]

CREDITS_LINES = [
    ("SANDGLASS PRINCE", 30, GOLD),
    ("", 16, CREAM),
    ("A stealth-action platformer built from the production design document v3.1", 16, MUTED),
    ("", 20, CREAM),
    ("DESIGN  ·  PRODUCTION  ·  CODE", 13, GOLD),
    ("Built with Python and Pygame-CE", 16, CREAM),
    ("", 20, CREAM),
    ("THE PRINCE'S TOOLS", 13, GOLD),
    ("Deliberate Parry & Riposte Combat", 16, CREAM),
    ("Shadow Stealth & Backstabs", 16, CREAM),
    ("Hourglass Altars and Sand Echoes", 16, CREAM),
    ("", 20, CREAM),
    ("THE FIVE STAGES", 13, GOLD),
    ("I  The Sunken Dungeons", 16, CREAM),
    ("II  The Palace Courtyard", 16, CREAM),
    ("III  The Sunken Cloister  ·  The Iron Warden", 16, CREAM),
    ("IV  The Royal Archives", 16, CREAM),
    ("V  The Hourglass Sanctum  ·  The Grand Vizier", 16, CREAM),
    ("", 20, CREAM),
    ("THE ENEMIES", 13, GOLD),
    ("Palace Swordsman  ·  Citadel Archer  ·  Heavy Shield-Bearer", 16, CREAM),
    ("Sand Wraith  ·  Sand Hand  ·  Iron Warden  ·  Grand Vizier", 16, CREAM),
    ("", 20, CREAM),
    ("For every player who waited for time to move again.", 17, CREAM),
    ("", 30, CREAM),
    ("Thank you for playing.", 22, GOLD),
]


def _gradient_bg(top, bot) -> pygame.Surface:
    s = pygame.Surface((W, H))
    for y in range(H):
        t = y / (H - 1)
        pygame.draw.line(s, (int(top[0] + (bot[0] - top[0]) * t), int(top[1] + (bot[1] - top[1]) * t),
                           int(top[2] + (bot[2] - top[2]) * t)), (0, y), (W, y))
    return s


_CUT_BG: dict[str, pygame.Surface] = {}


def _cutscene_art(art: str, t: float) -> pygame.Surface:
    if art in _CUT_BG:
        return _CUT_BG[art]
    import random
    rng = random.Random(sum(ord(c) for c in art) + 51)
    if art == "exile":
        s = _gradient_bg((8, 12, 30), (58, 46, 76))
        for _ in range(80):
            x, y = rng.randint(0, W), rng.randint(0, 260)
            b = rng.randint(120, 220)
            pygame.draw.circle(s, (b, b, min(255, b + 20)), (x, y), 1)
        moon = (700, 110)
        for radius, st in ((150, 28), (95, 40)):
            s.blit(glow(radius, (220, 226, 244), st), (moon[0] - radius, moon[1] - radius))
        pygame.draw.circle(s, (228, 232, 242), moon, 38)
        # massive gate tower
        for x, w, h in ((300, 150, 380), (470, 130, 310), (610, 150, 360)):
            pygame.draw.rect(s, (22, 22, 40), (x, 470 - h, w, h + 30))
            pygame.draw.rect(s, (38, 36, 58), (x + 10, 470 - h + 16, 10, h))
        pygame.draw.circle(s, (22, 22, 40), (375, 96), 90)
        pygame.draw.circle(s, (22, 22, 40), (535, 166), 74)
        pygame.draw.circle(s, (22, 22, 40), (685, 116), 86)
        for gx in (380, 530, 680):
            pygame.draw.rect(s, (70, 46, 52), (gx, 280, 26, 60), border_radius=13)
            pygame.draw.rect(s, (232, 168, 90), (gx + 7, 288, 12, 34), border_radius=6)
        # arch gate
        pygame.draw.rect(s, (12, 12, 24), (490, 300, 150, 200), border_radius=72)
        pygame.draw.rect(s, (6, 6, 14), (508, 324, 114, 190), border_radius=56)
        pygame.draw.circle(s, (226, 176, 96), (566, 312), 8)
        # floor
        pygame.draw.rect(s, (16, 16, 30), (0, 470, W, 70))
        pygame.draw.line(s, (196, 160, 96), (0, 470), (W, 470), 2)
        spr = _ART.frame("player", "idle", 0, 1, 3.0)
        s.blit(spr, (566 - spr.get_width() // 2, 472 - int(spr.get_height() * 60 / 64)))
        for radius, st in ((120, 26),):
            s.blit(glow(radius, (255, 200, 120), st), (566 - radius, 400 - radius))
    elif art == "citadel":
        s = _gradient_bg((14, 8, 34), (70, 34, 88))
        for _ in range(100):
            x, y = rng.randint(0, W), rng.randint(0, 270)
            b = rng.randint(120, 230)
            pygame.draw.circle(s, (b, b, min(255, b + 20)), (x, y), 1)
        cx, cy = 480, 250
        for radius, st in ((200, 30), (130, 44)):
            s.blit(glow(radius, (226, 150, 255), st), (cx - radius, cy - radius))
        # hourglass halo
        pygame.draw.polygon(s, (22, 12, 40), [(cx - 60, cy - 110), (cx + 60, cy - 110), (cx + 6, cy), (cx - 6, cy)])
        pygame.draw.polygon(s, (22, 12, 40), [(cx - 60, cy + 110), (cx + 60, cy + 110), (cx + 6, cy), (cx - 6, cy)])
        pygame.draw.polygon(s, (246, 190, 255), [(cx - 44, cy - 96), (cx + 44, cy - 96), (cx + 3, cy - 8), (cx - 3, cy - 8)])
        pygame.draw.polygon(s, (240, 170, 240), [(cx - 44, cy + 96), (cx + 44, cy + 96), (cx + 3, cy + 8), (cx - 3, cy + 8)])
        pygame.draw.line(s, (255, 236, 200), (cx, cy - 8), (cx, cy + 12), 3)
        pygame.draw.rect(s, (232, 190, 110), (cx - 70, cy - 124, 140, 14), border_radius=5)
        pygame.draw.rect(s, (232, 190, 110), (cx - 70, cy + 110, 140, 14), border_radius=5)
        for x, w, h in ((40, 90, 250), (130, 70, 330), (720, 100, 300), (830, 80, 230), (250, 70, 200), (640, 70, 220)):
            pygame.draw.rect(s, (20, 12, 38), (x, 470 - h, w, h + 30))
            pygame.draw.circle(s, (20, 12, 38), (x + w // 2, 470 - h), w * 0.55)
            pygame.draw.polygon(s, (20, 12, 38), [(x + w // 2 - 4, 470 - h - int(w * 0.55)), (x + w // 2, 470 - h - int(w * 0.55) - 44), (x + w // 2 + 4, 470 - h - int(w * 0.55))])
            pygame.draw.rect(s, (236, 190, 110), (x + w // 2 - 5, 470 - h + 30, 8, 16), border_radius=3)
        pygame.draw.rect(s, (14, 10, 28), (0, 470, W, 70))
        pygame.draw.line(s, (200, 160, 96), (0, 470), (W, 470), 2)
    elif art in ("ending_true", "ending_standard"):
        true = art == "ending_true"
        s = _gradient_bg((36, 24, 70) if true else (26, 20, 46), (248, 178, 120) if true else (170, 112, 104))
        sun = (480, 330)
        for radius, st in ((260, 38), (170, 52), (100, 70)):
            s.blit(glow(radius, (255, 214, 150), st), (sun[0] - radius, sun[1] - radius))
        pygame.draw.circle(s, (255, 232, 180), sun, 78)
        # skyline
        for x, w, h in ((0, 90, 130), (100, 70, 90), (190, 100, 160), (300, 80, 115), (560, 80, 120), (640, 110, 170),
                        (760, 70, 100), (840, 100, 140), (920, 60, 80)):
            base = 470
            pygame.draw.rect(s, (44, 32, 62), (x, base - h, w, h + 30))
            pygame.draw.circle(s, (52, 38, 72), (x + w // 2, base - h), w * 0.55)
            pygame.draw.polygon(s, (44, 32, 62), [(x + w // 2 - 4, base - h - int(w * 0.55)), (x + w // 2, base - h - int(w * 0.55) - 42),
                                                  (x + w // 2 + 4, base - h - int(w * 0.55))])
            for wy in range(3):
                wx = x + w // 2 - 5 + (wy % 2) * 16 - 8
                wyy = base - h + 34 + wy * 42
                if wyy < base:
                    pygame.draw.rect(s, (255, 208, 130) if true else (86, 66, 86), (wx, wyy, 7, 15), border_radius=3)
        # hourglass in the sky
        hx, hy = 480, 178
        s.blit(glow(110, (255, 222, 160), 55), (hx - 110, hy - 110))
        col = (232, 190, 110)
        pygame.draw.rect(s, col, (hx - 38, hy - 56, 76, 10), border_radius=4)
        pygame.draw.rect(s, col, (hx - 38, hy + 46, 76, 10), border_radius=4)
        pygame.draw.polygon(s, (180, 226, 236), [(hx - 28, hy - 46), (hx + 28, hy - 46), (hx + 3, hy), (hx - 3, hy)])
        pygame.draw.polygon(s, (250, 212, 130), [(hx - 28, hy + 46), (hx + 28, hy + 46), (hx + 3, hy), (hx - 3, hy)])
        if true:
            for k in range(15):
                a = k * math.tau / 15
                px, py = hx + math.cos(a) * 78, hy + math.sin(a) * 62
                pygame.draw.polygon(s, (255, 232, 150), [(px, py - 7), (px + 5, py), (px, py + 7), (px - 5, py)])
        else:
            crack = [(hx - 2, hy - 46), (hx + 5, hy - 26), (hx - 4, hy - 10), (hx + 4, hy + 8), (hx - 3, hy + 30), (hx + 2, hy + 46)]
            pygame.draw.lines(s, (70, 44, 56), False, crack, 3)
        pygame.draw.rect(s, (22, 16, 32), (0, 470, W, 70))
        pygame.draw.line(s, (206, 168, 100), (0, 470), (W, 470), 2)
        spr = _ART.frame("player", "idle", 0, 1, 2.6)
        s.blit(spr, (728 - spr.get_width() // 2, 472 - int(spr.get_height() * 60 / 64)))
        s.blit(glow(110, (255, 210, 140), 24), (728 - 110, 380 - 110))
    else:  # hourglass (intro page 1)
        s = _gradient_bg((10, 8, 28), (56, 26, 70))
        for _ in range(110):
            x, y = rng.randint(0, W), rng.randint(0, H)
            b = rng.randint(100, 210)
            pygame.draw.circle(s, (b, b, min(255, b + 15)), (x, y), 1)
        cx, cy = 480, 230
        for radius, st in ((240, 32), (150, 48)):
            s.blit(glow(radius, (240, 150, 255), st), (cx - radius, cy - radius))
        # floor ring
        pygame.draw.ellipse(s, (32, 22, 52), (250, 390, 460, 100))
        pygame.draw.ellipse(s, (220, 176, 96), (300, 408, 360, 60), 3)
        pygame.draw.ellipse(s, (140, 104, 70), (340, 424, 280, 34), 2)
        for k in range(12):
            a = k * math.tau / 12
            px, py = cx + math.cos(a) * 180, 438 + math.sin(a) * 30
            pygame.draw.circle(s, (240, 200, 120), (int(px), int(py)), 4)
        # giant broken hourglass
        frame = (26, 14, 36)
        gold = (236, 196, 118)
        glass = (96, 62, 124)
        top, mid, bot = cy - 150, cy, cy + 130
        pygame.draw.rect(s, gold, (cx - 110, top - 18, 220, 22), border_radius=8)
        pygame.draw.rect(s, frame, (cx - 118, top - 24, 236, 12), border_radius=5)
        pygame.draw.rect(s, gold, (cx - 110, bot + 6, 220, 22), border_radius=8)
        pygame.draw.rect(s, frame, (cx - 118, bot + 2, 236, 12), border_radius=5)
        for side in (-1, 1):
            pygame.draw.line(s, frame, (cx + side * 88, top + 4), (cx + side * 26, mid), 10)
            pygame.draw.line(s, frame, (cx + side * 26, mid), (cx + side * 88, bot + 6), 10)
        pygame.draw.polygon(s, glass, [(cx - 76, top + 6), (cx + 76, top + 6), (cx + 22, mid - 6), (cx - 22, mid - 6)])
        pygame.draw.polygon(s, glass, [(cx - 76, bot + 4), (cx + 76, bot + 4), (cx + 22, mid + 6), (cx - 22, mid + 6)])
        pygame.draw.polygon(s, (250, 210, 130), [(cx - 70, top + 30), (cx + 70, top + 30), (cx + 14, mid - 6), (cx - 14, mid - 6)])
        pygame.draw.polygon(s, (250, 190, 110), [(cx - 70, bot + 2), (cx + 70, bot + 2), (cx + 14, mid + 6), (cx - 14, mid + 6)])
        # cracks
        for crack in ([(cx + 8, top + 4), (cx - 6, top + 44), (cx + 12, top + 76), (cx - 2, mid - 8)],
                      [(cx - 10, mid + 8), (cx + 10, mid + 42), (cx - 6, mid + 76), (cx + 8, bot + 2)]):
            pygame.draw.lines(s, (250, 244, 255), False, crack, 3)
            pygame.draw.lines(s, (34, 18, 44), False, [(px + 2, py + 2) for px, py in crack], 2)
        # flying shards + sand stream
        for k in range(14):
            a = k * 0.8 + 0.3
            sx = cx + math.cos(a) * (110 + (k % 4) * 24)
            sy = cy - 20 + math.sin(a) * (86 + (k % 3) * 22)
            pts = [(sx, sy - 12), (sx + 8, sy), (sx + 2, sy + 12), (sx - 8, sy + 4)]
            pygame.draw.polygon(s, (160, 214, 228), pts)
            pygame.draw.polygon(s, (232, 246, 250), [(sx, sy - 12), (sx + 4, sy), (sx - 4, sy)])
        for k in range(30):
            px = cx + math.sin(k * 1.7) * (18 + k * 2.2) + (k % 5) * 16
            py = mid + 10 + (k * 19) % 170
            pygame.draw.circle(s, (250, 212, 130), (int(px), int(py)), 2 + k % 2)
        # tiny distant vizier silhouette
        vx, vy = 720, 420
        s.blit(glow(70, (230, 140, 255), 35), (vx - 70, vy - 170))
        pygame.draw.polygon(s, (16, 10, 28), [(vx - 30, vy), (vx - 18, vy - 100), (vx, vy - 120), (vx + 18, vy - 100), (vx + 30, vy)])
        pygame.draw.circle(s, (16, 10, 28), (vx, vy - 128), 14)
        pygame.draw.polygon(s, (16, 10, 28), [(vx - 14, vy - 136), (vx, vy - 168), (vx + 14, vy - 136)])
        pygame.draw.circle(s, (255, 170, 255), (vx, vy - 142), 3)
    _CUT_BG[art] = s
    return s


class CutsceneScene:
    opaque = True

    def __init__(self, app, pages: list[dict], on_done=None, tag: str = "PROLOGUE") -> None:
        self.app = app
        self.fonts = app.fonts
        self.pages = pages
        self.on_done = on_done
        self.tag = tag
        self.page = 0
        self.chars = 0.0
        self.speed = 40.0
        self.t = 0.0
        self.done = False

    @property
    def current(self) -> dict:
        return self.pages[self.page]

    @property
    def fully(self) -> bool:
        return int(self.chars) >= len(self.current["text"])

    def _finish(self) -> None:
        if self.done:
            return
        self.done = True
        if self.on_done is not None:
            self.on_done()
        else:
            self.app.scenes.set(TitleScene(self.app))

    def update(self, dt: float, inp) -> None:
        self.t += dt
        audio = self.app.audio
        n = len(self.current["text"])
        if self.chars < n:
            self.chars = min(float(n), self.chars + self.speed * dt)
        if inp.just("cancel"):
            audio.play("ui_click")
            self._finish()
            return
        if inp.just("confirm") or inp.just("interact"):
            audio.play("ui_click")
            if not self.fully:
                self.chars = float(n)
            elif self.page + 1 < len(self.pages):
                self.page += 1
                self.chars = 0.0
            else:
                self._finish()

    def draw(self, surface: pygame.Surface) -> None:
        f = self.fonts
        page = self.current
        surface.blit(_cutscene_art(page.get("art", "hourglass"), self.t), (0, 0))
        # dark caption band
        band = pygame.Surface((W, 196), pygame.SRCALPHA)
        for y in range(196):
            a = int(min(232, 60 + y * 1.15))
            pygame.draw.line(band, (8, 6, 18, a), (0, y), (W, y))
        surface.blit(band, (0, H - 196))
        pygame.draw.line(surface, (196, 160, 96), (70, H - 196), (W - 70, H - 196), 1)
        # page marker
        f.draw(surface, f"{self.tag}  {page.get('tag', '')}  ·  {self.page + 1} / {len(self.pages)}", "tiny",
               (200, 176, 150), center=(480, H - 178))
        f.draw(surface, page["title"], "h2", (252, 230, 176), center=(480, H - 150), shadow=True)
        text = page["text"][: int(self.chars)]
        lines = f.wrap(text, "serif", 720)
        for i, line in enumerate(lines[:4]):
            f.draw(surface, line, "serif", (240, 232, 218), center=(480, H - 112 + i * 25))
        if self.fully and int(self.t * 2.2) % 2 == 0:
            label = "Enter  Next" if self.page + 1 < len(self.pages) else "Enter  Continue"
            f.draw(surface, label, "tiny", (240, 200, 120), bottomright=(W - 70, H - 16))
        f.draw(surface, "Esc  Skip", "tiny", (150, 140, 166), bottomleft=(70, H - 16))


class EndingScene:
    @staticmethod
    def start(app, true_ending: bool) -> None:
        seals = 15
        pages = copy.deepcopy(ENDING_TRUE_PAGES if true_ending else ENDING_STANDARD_PAGES)
        app.audio.play_music("bgm_victory" if true_ending else "bgm_dungeon")
        tag = "TRUE ENDING" if true_ending else "STANDARD ENDING"
        app.scenes.replace(CutsceneScene(app, pages, on_done=lambda: app.scenes.replace(CreditsScene(app)), tag=tag))


class CreditsScene:
    opaque = True

    def __init__(self, app) -> None:
        self.app = app
        self.fonts = app.fonts
        self.t = 0.0
        self.pos = 0.0
        self.total = sum(34 + size for _text, size, _col in CREDITS_LINES)
        self.done = False

    def on_enter(self) -> None:
        self.app.audio.play_music("bgm_title")

    def _finish(self) -> None:
        if self.done:
            return
        self.done = True
        self.app.scenes.set(TitleScene(self.app))

    def update(self, dt: float, inp) -> None:
        self.t += dt
        self.pos += 44.0 * dt
        if inp.just("confirm") or inp.just("cancel") or inp.just("interact") or inp.just("pause"):
            self._finish()
            return
        if self.pos > H + self.total + 80:
            self._finish()

    def draw(self, surface: pygame.Surface) -> None:
        f = self.fonts
        surface.blit(_cutscene_art("ending_true", self.t), (0, 0))
        band = pygame.Surface((W, H), pygame.SRCALPHA)
        band.fill((8, 6, 18, 176))
        surface.blit(band, (0, 0))
        y = H - self.pos
        for text, size, col in CREDITS_LINES:
            if -40 < y < H + 40:
                if text:
                    font = big_font(size) if size >= 22 else f.fonts.get("body_b" if size >= 15 else "tiny")
                    img = font.render(text, True, col)
                    surface.blit(img, (480 - img.get_width() // 2, int(y)))
            y += 34 + size
        # fade edges
        top = pygame.Surface((W, 70), pygame.SRCALPHA)
        for i in range(70):
            pygame.draw.line(top, (8, 6, 18, int(255 * (1 - i / 70))), (0, i), (W, i))
        surface.blit(top, (0, 0))
        f.draw(surface, "Enter  Return to Title", "tiny", (200, 186, 206), center=(480, H - 14))
