"""Project-wide logging utilities.

Provides a single setup entrypoint and convenience accessors so modules can
get a namespaced logger without configuring handlers themselves.
"""

from __future__ import annotations

import logging
import os
import sys
from typing import Optional


DEFAULT_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def _coerce_level(level: Optional[str]) -> int:
    if isinstance(level, int):
        return level
    if not level:
        return logging.INFO
    lookup = {
        "CRITICAL": logging.CRITICAL,
        "ERROR": logging.ERROR,
        "WARNING": logging.WARNING,
        "INFO": logging.INFO,
        "DEBUG": logging.DEBUG,
        "NOTSET": logging.NOTSET,
    }
    return lookup.get(str(level).upper(), logging.INFO)


def setup_logging(level: Optional[str | int] = None, fmt: Optional[str] = None) -> None:
    """Initialize root logging once.

    - Level from param or env HYPRAI_LOG_LEVEL (default: INFO)
    - Format from param or env HYPRAI_LOG_FORMAT (default: DEFAULT_FORMAT)
    - Writes to stdout to play nice with CLIs and GUI consoles
    - No-op if handlers are already configured (prevents duplicates)
    """
    if logging.getLogger().handlers:
        # Assume logging already configured by host (e.g., GUI/CLI runner)
        return

    env_level = os.environ.get("HYPRAI_LOG_LEVEL")
    env_format = os.environ.get("HYPRAI_LOG_FORMAT")

    # Normalize param which can be int or str into the helper which expects str
    normalized_level: Optional[str]
    if isinstance(level, int):
        normalized_level = str(level)
    else:
        normalized_level = level if level is not None else env_level
    resolved_level = _coerce_level(normalized_level)
    resolved_format = fmt or env_format or DEFAULT_FORMAT

    logging.basicConfig(
        level=resolved_level,
        format=resolved_format,
        stream=sys.stdout,
    )


def get_logger(name: str) -> logging.Logger:
    """Return a module-scoped logger."""
    return logging.getLogger(name)
