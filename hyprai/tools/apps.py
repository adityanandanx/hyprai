from __future__ import annotations

from typing import Any, List

from langchain.tools import tool

from hyprai.config import get_browser
from hyprai.utils.hyprctl import run, dispatch


def _clients() -> List[dict]:
    res = run("clients", json_output=True)
    return res.data if res.ok and isinstance(res.data, list) else []


def _is_app_running(app_class_or_name: str) -> bool:
    term = app_class_or_name.lower()
    for c in _clients():
        if (
            c.get("class", "").lower() == term
            or c.get("initialTitle", "").lower() == term
        ):
            return True
    return False


APP_MAP = {
    "terminal": "kitty",
    "files": "thunar",
    "browser": lambda: get_browser(),
    "chrome": lambda: get_browser(),
    "spotify": "spotify",
    "discord": "discord",
    "code": "code",
}


def _resolve_app(name: str) -> str:
    key = name.lower()
    val = APP_MAP.get(key, key)
    resolved = val() if callable(val) else val
    return str(resolved)


@tool
def launch_application(app_name: str) -> str:
    """Launch an application by friendly name or executable; focuses if already running."""
    class_or_exec = _resolve_app(app_name)
    if _is_app_running(class_or_exec):
        res = run(f"dispatch focuswindow class:^{class_or_exec}$")
        return (
            f"Application '{app_name}' is already running. Focused it."
            if res.ok
            else f"Error: {res.error}"
        )
    res = dispatch("exec", class_or_exec)
    return res.data if res.ok else f"Error: {res.error}"


@tool
def open_website(url: str) -> str:
    """Open a full URL (http/https) in the configured browser."""
    if not url.startswith(("http://", "https://")):
        return "Error: Invalid URL. Provide one starting with http:// or https://."
    browser = get_browser()
    res = dispatch("exec", f"{browser} {url}")
    return res.data if res.ok else f"Error: {res.error}"


TOOLS = [
    launch_application,
    open_website,
]
