"""Tool registry for Hyprai.

Each module in this package should expose:
- a list named TOOLS with LangChain Tool callables

get_all_tools() aggregates them for the agent.
"""

from __future__ import annotations

from importlib import import_module
from typing import List, Any


MODULES = [
    "hyprai.tools.hyprland",
    "hyprai.tools.apps",
    "hyprai.tools.spotify",
    "hyprai.tools.spotify_web",
    "hyprai.tools.bluetooth",
    "hyprai.tools.memory",
]


def get_all_tools() -> List[Any]:
    tools: List[Any] = []
    for mod_name in MODULES:
        mod = import_module(mod_name)
        tools.extend(getattr(mod, "TOOLS", []))
    return tools
