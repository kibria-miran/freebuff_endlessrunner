"""JSON save slots (1-3), automatic .bak fallback, settings and error notes."""
from __future__ import annotations

import copy
import json
import os
import shutil
import time
from pathlib import Path

from core.logger import get_logger

SEAL_COUNT = 15
NOTE_COUNT = 5

DEFAULT_SETTINGS = {
    "master": 0.8, "music": 0.6, "sfx": 0.8,
    "screen_shake": 1.0, "fullscreen": False, "integer_scale": False,
    "speedrun_timer": False, "bindings": {},
}


def new_slot(difficulty: str = "normal", boss_rush: bool = False, ng_plus: bool = False,
             max_hp: int = 10, charms_owned=None, charms_equipped=None) -> dict:
    return {
        "version": 1,
        "updated": time.time(),
        "created": time.time(),
        "difficulty": difficulty,
        "stage": 1,
        "checkpoint": {"x": None, "y": None, "altar_index": -1},
        "shards": 0,
        "banked_shards": 0,
        "max_hp": int(max_hp),
        "hp": int(max_hp),
        "hp_upgrades": max(0, int(max_hp) - 10),
        "charms_owned": list(charms_owned or []),
        "charms_equipped": list(charms_equipped or []),
        "seals": [False] * SEAL_COUNT,
        "notes": [False] * NOTE_COUNT,
        "completed_stages": [],
        "stage5_done": False,
        "ng_plus": bool(ng_plus),
        "boss_rush": bool(boss_rush),
        "stats": {"deaths": 0, "perfect_parries": 0, "backstabs": 0, "playtime": 0.0, "kills": 0},
    }


def _valid_slot(data) -> bool:
    if not isinstance(data, dict):
        return False
    if data.get("version") != 1:
        return False
    if not isinstance(data.get("seals"), list) or len(data["seals"]) != SEAL_COUNT:
        return False
    for key in ("stage", "shards", "max_hp", "stats"):
        if key not in data:
            return False
    return isinstance(data["stats"], dict)


class SaveManager:
    def __init__(self, directory: str | Path | None = None) -> None:
        if directory is None:
            from core.platform import save_dir
            directory = save_dir()
        self.dir = Path(directory)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.last_error: str | None = None
        self.last_note: str | None = None

    # ---- paths -----------------------------------------------------------
    def slot_path(self, slot: int) -> Path:
        return self.dir / f"save_slot_{slot}.json"

    def bak_path(self, slot: int) -> Path:
        return self.dir / f"save_slot_{slot}.json.bak"

    def settings_path(self) -> Path:
        return self.dir / "settings.json"

    # ---- slots -----------------------------------------------------------
    def save_slot(self, slot: int, data: dict) -> bool:
        data = copy.deepcopy(data)
        data["updated"] = time.time()
        data["version"] = 1
        data["seals"] = [bool(x) for x in data.get("seals", [False] * SEAL_COUNT)]
        data["notes"] = [bool(x) for x in data.get("notes", [False] * NOTE_COUNT)]
        primary = self.slot_path(slot)
        tmp = primary.with_suffix(".json.tmp")
        try:
            with tmp.open("w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            os.replace(tmp, primary)
            try:
                shutil.copyfile(primary, self.bak_path(slot))
            except OSError:
                pass
            return True
        except OSError as exc:
            get_logger().error("Save failed for slot %s: %s", slot, exc)
            self.last_error = f"Could not save slot {slot}: {exc}"
            try:
                if tmp.exists():
                    tmp.unlink()
            except OSError:
                pass
            return False

    def _read(self, path: Path) -> dict:
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if not _valid_slot(data):
            raise ValueError("save data is missing required fields")
        return data

    def load_slot(self, slot: int) -> tuple[dict | None, str | None]:
        """Return (data, error_or_note). Missing files give (None, None)."""
        self.last_note = None
        primary, bak = self.slot_path(slot), self.bak_path(slot)
        if not primary.exists() and not bak.exists():
            return None, None
        primary_error = None
        if primary.exists():
            try:
                return self._read(primary), None
            except (OSError, ValueError) as exc:
                primary_error = exc
                get_logger().error("Corrupt save slot %s (%s): %s", slot, primary, exc)
        if bak.exists():
            try:
                data = self._read(bak)
                note = f"Slot {slot}: the main save was corrupt. The backup was loaded."
                self.last_note = note
                return data, note
            except (OSError, ValueError) as exc:
                get_logger().error("Corrupt backup for slot %s (%s): %s", slot, bak, exc)
        msg = f"Save slot {slot} is corrupt and no usable backup exists."
        if primary_error is not None:
            msg += " Details were written to logs/error.log."
        return None, msg

    def slot_summaries(self) -> list[dict]:
        out = []
        for slot in (1, 2, 3):
            data, msg = self.load_slot(slot)
            out.append({"slot": slot, "exists": data is not None, "data": data, "note": msg})
        return out

    def most_recent(self) -> tuple[int, dict | None]:
        best_slot, best_data, best_time = 0, None, -1.0
        for item in self.slot_summaries():
            if item["data"] and float(item["data"].get("updated", 0)) > best_time:
                best_slot, best_data = item["slot"], item["data"]
                best_time = float(item["data"].get("updated", 0))
        return best_slot, best_data

    def any_completed(self) -> tuple[int, dict | None]:
        for item in self.slot_summaries():
            if item["data"] and item["data"].get("stage5_done"):
                return item["slot"], item["data"]
        return 0, None

    def delete_slot(self, slot: int) -> None:
        for p in (self.slot_path(slot), self.bak_path(slot)):
            try:
                if p.exists():
                    p.unlink()
            except OSError:
                pass

    # ---- settings --------------------------------------------------------
    def load_settings(self) -> dict:
        settings = copy.deepcopy(DEFAULT_SETTINGS)
        path = self.settings_path()
        if path.exists():
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    for key, value in raw.items():
                        if key in settings:
                            settings[key] = value
            except (OSError, ValueError) as exc:
                get_logger().error("Cannot load settings (%s): %s", path, exc)
        return settings

    def save_settings(self, settings: dict) -> bool:
        try:
            tmp = self.settings_path().with_suffix(".json.tmp")
            tmp.write_text(json.dumps(settings, indent=2), encoding="utf-8")
            os.replace(tmp, self.settings_path())
            return True
        except OSError as exc:
            get_logger().error("Cannot save settings: %s", exc)
            return False
