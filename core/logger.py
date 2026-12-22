"""Rotating file logger."""
from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from .platform import log_dir

_LOGGER = None


def get_logger() -> logging.Logger:
    global _LOGGER
    if _LOGGER is not None:
        return _LOGGER
    log = logging.getLogger("sandglass")
    log.setLevel(logging.INFO)
    log.propagate = False
    try:
        path: Path = log_dir() / "error.log"
        handler = RotatingFileHandler(path, maxBytes=200_000, backupCount=2, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        log.addHandler(handler)
    except OSError:
        log.addHandler(logging.NullHandler())
    _LOGGER = log
    return log
