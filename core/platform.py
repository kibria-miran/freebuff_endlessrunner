"""OS paths, save directory and frozen-app (PyInstaller) resource resolution."""
from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "SandglassPrince"


def project_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent


def resource_path(*parts: str) -> Path:
    return project_root().joinpath(*parts)


def save_dir() -> Path:
    env = os.environ.get("SANDGLASS_SAVE_DIR")
    if env:
        p = Path(env)
    elif sys.platform.startswith("win"):
        p = Path(os.environ.get("APPDATA", str(Path.home()))) / APP_NAME
    elif sys.platform == "darwin":
        p = Path.home() / "Library" / "Application Support" / APP_NAME
    else:
        p = Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local" / "share"))) / "sandglass_prince"
    p.mkdir(parents=True, exist_ok=True)
    return p


def log_dir() -> Path:
    p = save_dir() / "logs"
    p.mkdir(parents=True, exist_ok=True)
    return p
