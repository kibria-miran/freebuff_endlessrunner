"""Music crossfade, SFX pooling and silent fallback. Missing asset files use synthesized sounds."""
from __future__ import annotations

import array
import math
import random
from pathlib import Path

import pygame

SFX_FILES = {
    "step": "sfx_step.wav", "slash": "sfx_slash.wav", "parry_perf": "sfx_parry_perf.wav",
    "parry_std": "sfx_parry_std.wav", "hit": "sfx_hit.wav", "arrow": "sfx_arrow.wav",
    "roll": "sfx_roll.wav", "sand_hand": "sfx_sand_hand.wav", "altar": "sfx_altar.wav",
    "ui_click": "sfx_ui_click.wav",
}
BGM_FILES = {
    "bgm_title": "bgm_title.ogg", "bgm_dungeon": "bgm_dungeon.ogg", "bgm_courtyard": "bgm_courtyard.ogg",
    "bgm_cloister": "bgm_cloister.ogg", "bgm_archives": "bgm_archives.ogg", "bgm_vizier": "bgm_vizier.ogg",
    "bgm_victory": "bgm_victory.ogg",
}

# (start_hz, end_hz, seconds, volume, waveform, decay)
SFX_RECIPES = {
    "step": [(110, 70, 0.05, 0.10, "noise", 1.8)],
    "jump": [(330, 760, 0.12, 0.18, "sine", 1.5)],
    "roll": [(180, 70, 0.20, 0.16, "noise", 1.6), (120, 90, 0.10, 0.10, "tri", 1.4)],
    "slash": [(900, 260, 0.11, 0.15, "noise", 2.2), (520, 240, 0.09, 0.08, "tri", 1.8)],
    "hit": [(210, 90, 0.13, 0.22, "square", 1.4), (0, 0, 0.08, 0.14, "noise", 2.0)],
    "riposte": [(520, 1040, 0.10, 0.18, "tri", 1.1), (1400, 700, 0.16, 0.16, "sine", 1.5), (0, 0, 0.08, 0.16, "noise", 2.0)],
    "backstab": [(700, 1400, 0.08, 0.16, "tri", 1.0), (300, 120, 0.16, 0.15, "square", 1.5)],
    "parry_perf": [(1320, 1320, 0.08, 0.20, "tri", 1.0), (1980, 1980, 0.24, 0.20, "sine", 1.6), (660, 660, 0.20, 0.08, "tri", 1.3)],
    "parry_std": [(740, 620, 0.07, 0.14, "tri", 1.4), (1100, 900, 0.10, 0.10, "sine", 1.6)],
    "block": [(150, 95, 0.10, 0.16, "square", 1.5), (0, 0, 0.07, 0.12, "noise", 2.0)],
    "guard_break": [(320, 60, 0.36, 0.24, "square", 1.1), (0, 0, 0.16, 0.18, "noise", 1.8)],
    "arrow": [(760, 420, 0.12, 0.14, "noise", 2.4), (880, 620, 0.07, 0.07, "tri", 1.6)],
    "teleport": [(900, 280, 0.24, 0.13, "sine", 1.3), (0, 0, 0.20, 0.10, "noise", 1.6)],
    "sand_hand": [(90, 60, 0.28, 0.15, "tri", 1.3), (0, 0, 0.20, 0.10, "noise", 2.0)],
    "erupt": [(140, 380, 0.14, 0.20, "square", 1.3), (0, 0, 0.16, 0.16, "noise", 1.8)],
    "crumble": [(0, 0, 0.24, 0.16, "noise", 1.7), (120, 60, 0.20, 0.12, "tri", 1.4)],
    "break": [(0, 0, 0.14, 0.16, "noise", 1.8), (420, 160, 0.10, 0.12, "square", 1.5)],
    "surge": [(160, 640, 0.42, 0.20, "sine", 0.9), (80, 320, 0.42, 0.12, "tri", 0.9), (0, 0, 0.30, 0.08, "noise", 1.2)],
    "slam": [(0, 0, 0.28, 0.24, "noise", 1.4), (95, 40, 0.34, 0.24, "sine", 1.2)],
    "cut": [(1100, 1500, 0.07, 0.12, "noise", 2.0), (1500, 800, 0.10, 0.08, "tri", 1.7)],
    "alert": [(660, 660, 0.08, 0.15, "tri", 1.2), (880, 880, 0.16, 0.16, "tri", 1.4)],
    "altar": [(392, 392, 0.12, 0.15, "sine", 1.1), (523, 523, 0.12, 0.15, "sine", 1.1), (784, 784, 0.32, 0.16, "tri", 1.5)],
    "gate": [(180, 90, 0.34, 0.18, "square", 1.2), (0, 0, 0.18, 0.10, "noise", 1.8), (392, 523, 0.20, 0.10, "tri", 1.2)],
    "deny": [(240, 170, 0.10, 0.12, "square", 1.5)],
    "ui_click": [(660, 880, 0.05, 0.12, "tri", 1.5)],
    "select": [(520, 700, 0.05, 0.10, "tri", 1.5)],
    "chest": [(392, 523, 0.09, 0.13, "tri", 1.2), (659, 784, 0.09, 0.13, "tri", 1.2), (1046, 1046, 0.22, 0.14, "tri", 1.6)],
    "echo": [(392, 784, 0.25, 0.15, "sine", 1.2), (784, 520, 0.25, 0.11, "tri", 1.3)],
    "death": [(330, 70, 0.55, 0.22, "tri", 0.9), (0, 0, 0.22, 0.12, "noise", 1.5)],
}

# Lead and bass note sequences for synthesized music. None is a rest.
BGM_RECIPES = {
    "bgm_title": (0.34, [392, 523, 659, 523, 440, 523, 659, 784, 659, 523, 440, 392, 440, 523, 587, 523],
                  [131, 131, 147, 147, 165, 165, 147, 147, 131, 131, 110, 110, 98, 98, 131, 131]),
    "bgm_dungeon": (0.27, [220, 262, 330, 262, 220, 247, 294, 247, 196, 262, 294, 262, 196, 233, 277, 233],
                    [55, 55, 55, 55, 62, 62, 62, 62, 49, 49, 49, 49, 58, 58, 58, 58]),
    "bgm_courtyard": (0.29, [440, 523, 659, 587, 523, 440, 392, 440, 523, 659, 784, 659, 587, 523, 494, 523],
                      [110, 110, 147, 147, 131, 131, 98, 98, 110, 110, 147, 147, 131, 131, 123, 123]),
    "bgm_cloister": (0.31, [294, 349, 440, 349, 294, 330, 392, 330, 262, 311, 392, 311, 247, 294, 370, 294],
                     [74, 74, 74, 74, 82, 82, 82, 82, 65, 65, 65, 65, 62, 62, 62, 62]),
    "bgm_archives": (0.30, [330, 392, 494, 392, 440, 523, 392, 330, 294, 370, 440, 370, 392, 494, 587, 494],
                     [82, 82, 82, 82, 98, 98, 98, 98, 74, 74, 74, 74, 82, 82, 98, 98]),
    "bgm_vizier": (0.24, [330, 392, 466, 392, 330, 349, 415, 349, 311, 370, 440, 370, 294, 330, 392, 466],
                   [55, 55, 55, 55, 58, 58, 58, 58, 52, 52, 52, 52, 49, 49, 49, 49]),
    "bgm_victory": (0.32, [392, 523, 659, 784, 659, 784, 880, 784, 659, 784, 880, 988, 880, 784, 659, 523],
                    [131, 131, 165, 165, 131, 131, 175, 175, 147, 147, 175, 175, 131, 131, 165, 165]),
}


def _clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


class AudioManager:
    def __init__(self, asset_dir: str | Path | None = None) -> None:
        self.enabled = False
        self.rate = 22050
        self.channels = 1
        self.sfx: dict[str, pygame.mixer.Sound] = {}
        self.music: dict[str, pygame.mixer.Sound] = {}
        self.bgm_channel = None
        self.current_bgm: str | None = None
        self.master = 0.8
        self.music_vol = 0.6
        self.sfx_vol = 0.8
        self.asset_dir = Path(asset_dir) if asset_dir else None
        self._rng = random.Random(3)
        try:
            info = pygame.mixer.get_init()
            if info is None:
                pygame.mixer.init(22050, -16, 1, 512)
                info = pygame.mixer.get_init()
            if info is None:
                return
            self.rate, fmt, self.channels = info
            if fmt != -16:
                return
            try:
                pygame.mixer.set_num_channels(16)
                pygame.mixer.set_reserved(1)
                self.bgm_channel = pygame.mixer.Channel(0)
            except pygame.error:
                self.bgm_channel = None
            self.enabled = True
        except (pygame.error, ValueError, TypeError):
            self.enabled = False

    def set_volumes(self, master: float, music: float, sfx: float) -> None:
        self.master, self.music_vol, self.sfx_vol = float(master), float(music), float(sfx)
        if self.bgm_channel is not None:
            try:
                self.bgm_channel.set_volume(self.master * self.music_vol)
            except pygame.error:
                pass

    def _asset(self, folder: str, name: str):
        if self.asset_dir is None:
            return None
        p = self.asset_dir / folder / name
        return p if p.exists() else None

    # ---- SFX ---------------------------------------------------------------
    def _build_tones(self, notes) -> pygame.mixer.Sound:
        rate = self.rate
        channels = max(1, self.channels)
        samples = array.array("h")
        two_pi = math.tau
        rng = random.Random(sum(int(n[0]) + int(n[2] * 1000) for n in notes) + 5)
        for f0, f1, dur, vol, wave, decay in notes:
            n = max(1, int(rate * dur))
            phase = 0.0
            for i in range(n):
                u = i / max(1, n - 1)
                env = (1.0 - u) ** decay
                if u < 0.05:
                    env *= u / 0.05
                if wave == "noise":
                    s = rng.uniform(-1.0, 1.0)
                else:
                    f = f0 + (f1 - f0) * u
                    phase += two_pi * f / rate
                    if wave == "sine":
                        s = math.sin(phase)
                    elif wave == "tri":
                        s = 2.0 / math.pi * math.asin(math.sin(phase))
                    else:
                        s = 1.0 if math.sin(phase) >= 0.0 else -1.0
                val = int(_clamp(s * vol * env, -1.0, 1.0) * 32767)
                for _ in range(channels):
                    samples.append(val)
        return pygame.mixer.Sound(buffer=samples.tobytes())

    def _get_sfx(self, name: str):
        if name in self.sfx:
            return self.sfx[name]
        snd = None
        path = self._asset("audio", SFX_FILES.get(name, ""))
        if path is not None:
            try:
                snd = pygame.mixer.Sound(str(path))
            except pygame.error:
                snd = None
        if snd is None:
            notes = SFX_RECIPES.get(name, SFX_RECIPES["ui_click"])
            try:
                snd = self._build_tones(notes)
            except (pygame.error, ValueError):
                snd = None
        self.sfx[name] = snd
        return snd

    def play(self, name: str) -> None:
        if not self.enabled:
            return
        snd = self._get_sfx(name)
        if snd is not None:
            try:
                snd.set_volume(_clamp(self.master * self.sfx_vol, 0.0, 1.0))
                snd.play()
            except pygame.error:
                pass

    # ---- Music -------------------------------------------------------------
    def _build_music(self, name: str) -> pygame.mixer.Sound | None:
        beat, lead, bass = BGM_RECIPES.get(name, BGM_RECIPES["bgm_dungeon"])
        rate = self.rate
        channels = max(1, self.channels)
        total_frames = int(rate * beat * len(lead)) + 1
        buf = [0.0] * total_frames
        two_pi = math.tau
        for idx, (note, low) in enumerate(zip(lead, bass)):
            start = int(idx * beat * rate)
            n = int(beat * rate * 1.35)
            for i in range(n):
                t = i / rate
                u = i / n
                env = min(1.0, u / 0.04) * (1.0 - u) ** 0.7
                val = 0.0
                if note:
                    val += 0.10 * math.sin(two_pi * note * t) + 0.035 * math.sin(two_pi * note * 2 * t)
                if low:
                    val += 0.085 * math.sin(two_pi * low * t) + 0.03 * (2 / math.pi) * math.asin(math.sin(two_pi * low * t))
                pos = start + i
                if pos < total_frames:
                    buf[pos] += val * env
        samples = array.array("h")
        for val in buf:
            s = int(_clamp(val, -1.0, 1.0) * 32767)
            for _ in range(channels):
                samples.append(s)
        try:
            return pygame.mixer.Sound(buffer=samples.tobytes())
        except pygame.error:
            return None

    def play_music(self, name: str | None) -> None:
        if name == self.current_bgm:
            return
        self.current_bgm = name
        if self.bgm_channel is not None:
            try:
                self.bgm_channel.stop()
            except pygame.error:
                pass
        if not self.enabled or name is None:
            return
        snd = self.music.get(name)
        if snd is None:
            path = self._asset("music", BGM_FILES.get(name, ""))
            if path is not None:
                try:
                    snd = pygame.mixer.Sound(str(path))
                except pygame.error:
                    snd = None
            if snd is None:
                snd = self._build_music(name)
            self.music[name] = snd
        if snd is not None and self.bgm_channel is not None:
            try:
                self.bgm_channel.set_volume(_clamp(self.master * self.music_vol, 0.0, 1.0))
                self.bgm_channel.play(snd, loops=-1)
            except pygame.error:
                pass

    def stop_music(self) -> None:
        self.current_bgm = None
        if self.bgm_channel is not None:
            try:
                self.bgm_channel.stop()
            except pygame.error:
                pass
