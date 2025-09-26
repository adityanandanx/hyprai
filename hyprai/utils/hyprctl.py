from __future__ import annotations

import json
import shlex
import subprocess
from dataclasses import dataclass
from typing import Any, List, Union


@dataclass
class HyprctlResult:
    ok: bool
    data: Union[str, Any]
    error: str | None = None


def run(command: str | List[str], json_output: bool = False) -> HyprctlResult:
    """Run a hyprctl command and capture output.

    command: subcommand string like "workspaces" or list of args (excluding hyprctl)
    json_output: if True, adds -j and parses stdout as JSON
    """
    args: List[str]
    if isinstance(command, str):
        args = shlex.split(command)
    else:
        args = list(command)

    cmd = ["hyprctl"]
    if json_output:
        cmd.append("-j")
    cmd.extend(args)

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        if json_output:
            try:
                return HyprctlResult(ok=True, data=json.loads(result.stdout))
            except json.JSONDecodeError:
                return HyprctlResult(
                    ok=False, data="", error="Failed to parse JSON output from hyprctl."
                )
        return HyprctlResult(ok=True, data=result.stdout.strip())
    except FileNotFoundError:
        return HyprctlResult(
            ok=False, data="", error="hyprctl command not found. Is Hyprland running?"
        )
    except subprocess.CalledProcessError as e:
        err = e.stderr.strip() if e.stderr else str(e)
        return HyprctlResult(ok=False, data="", error=f"Error executing hyprctl: {err}")


def dispatch(dispatcher: str, args: str = "") -> HyprctlResult:
    """Convenience for hyprctl dispatch <dispatcher> <args>"""
    cmd = f"dispatch {dispatcher} {args}".strip()
    return run(cmd)
