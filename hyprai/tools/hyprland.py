from __future__ import annotations

from typing import Any

from langchain.tools import tool

from hyprai.utils.hyprctl import run, dispatch


@tool
def list_workspaces() -> str:
    """List active workspaces (JSON)."""
    res = run("workspaces", json_output=True)
    return res.data if res.ok else f"Error: {res.error}"


@tool
def list_clients() -> str:
    """List open clients (JSON)."""
    res = run("clients", json_output=True)
    return res.data if res.ok else f"Error: {res.error}"


@tool
def get_active_window() -> str:
    """Get the active window details (JSON)."""
    res = run("activewindow", json_output=True)
    return res.data if res.ok else f"Error: {res.error}"


@tool
def list_monitors() -> str:
    """List active monitors (JSON)."""
    res = run("monitors", json_output=True)
    return res.data if res.ok else f"Error: {res.error}"


@tool
def execute_dispatch(dispatcher: str, args: str = "") -> str:
    """Execute a hyprctl dispatch command."""
    res = dispatch(dispatcher, args)
    return res.data if res.ok else f"Error: {res.error}"


TOOLS = [
    list_workspaces,
    list_clients,
    get_active_window,
    list_monitors,
    execute_dispatch,
]
