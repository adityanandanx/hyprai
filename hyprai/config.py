"""Configuration and environment utilities for Hyprai.

Centralizes environment loading and user-configurable defaults.
"""

from __future__ import annotations

import os
import getpass
from typing import Optional

from dotenv import load_dotenv


DEFAULT_BROWSER = "google-chrome-stable"


def load_env() -> None:
    """Load environment variables from a .env file if present."""
    load_dotenv()


def get_browser() -> str:
    """Return the configured browser executable name.

    Respects HYPRAI_BROWSER env var; falls back to DEFAULT_BROWSER.
    """
    return os.environ.get("HYPRAI_BROWSER", DEFAULT_BROWSER)


def ensure_google_api_key(prompt: bool = True) -> Optional[str]:
    """Ensure GOOGLE_API_KEY is set in the environment.

    If missing and prompt=True, interactively prompt the user (hidden input) and set it.
    Returns the key if available, else None.
    """
    key = os.environ.get("GOOGLE_API_KEY")
    if key:
        return key
    if prompt:
        entered = getpass.getpass("Enter API key for Google Gemini: ")
        if entered:
            os.environ["GOOGLE_API_KEY"] = entered
            return entered
    return None
