from __future__ import annotations

import subprocess
from typing import Optional

from langchain.tools import tool

from hyprai.utils.spotify import build_spotify_client, pick_device


def _playerctl_status() -> str:
    try:
        # State
        state_proc = subprocess.run(
            ["playerctl", "-p", "spotify", "status"], capture_output=True, text=True
        )
        if state_proc.returncode != 0 or "No players found" in state_proc.stdout:
            return "Error: Spotify not running or not detected by playerctl. Start Spotify first."

        state = state_proc.stdout.strip()
        # Metadata (best-effort)
        meta_title = subprocess.run(
            [
                "playerctl",
                "-p",
                "spotify",
                "metadata",
                "--format",
                "{{ title }}",
            ],
            capture_output=True,
            text=True,
        ).stdout.strip()
        meta_artist = subprocess.run(
            [
                "playerctl",
                "-p",
                "spotify",
                "metadata",
                "--format",
                "{{ artist }}",
            ],
            capture_output=True,
            text=True,
        ).stdout.strip()
        track = meta_title if meta_title else ""
        artist = meta_artist if meta_artist else ""
        details = f" – {artist}" if artist else ""
        what = f"{track}{details}" if track or details else ""
        return f"Status: {state}{(' | ' + what) if what else ''}"
    except FileNotFoundError:
        return "Error: playerctl not found. Please install it."


def _playerctl(command: str) -> str:
    try:
        status_proc = subprocess.run(
            ["playerctl", "-p", "spotify", "status"], capture_output=True, text=True
        )
        if status_proc.returncode != 0 or "No players found" in status_proc.stdout:
            return "Error: Spotify not running or not detected by playerctl. Start Spotify first."

        if command == "status":
            return _playerctl_status()

        subprocess.run(
            ["playerctl", "-p", "spotify", command],
            capture_output=True,
            text=True,
            check=True,
        )
        labels = {
            "play-pause": "Toggled play/pause",
            "next": "Next track",
            "previous": "Previous track",
            "stop": "Stopped (paused)",
        }
        return labels.get(command, f"Executed '{command}' on Spotify.")
    except FileNotFoundError:
        return "Error: playerctl not found. Please install it."
    except subprocess.CalledProcessError as e:
        return f"Error controlling Spotify: {e.stderr}"


def _control_via_web(action: str) -> str:
    """Primary control path via Spotify Web API. Returns human-friendly status."""
    try:
        sp = build_spotify_client()
        device_id: Optional[str] = None
        # Only resolve a device when it's likely needed
        if action in {"play", "pause", "play-pause", "next", "previous", "stop"}:
            device_id = pick_device(sp)

        if action == "play-pause":
            pb = sp.current_playback() or {}
            is_playing = bool(pb.get("is_playing")) if isinstance(pb, dict) else False
            if is_playing:
                sp.pause_playback(device_id=device_id)
                return "Paused"
            else:
                sp.start_playback(device_id=device_id)
                return "Playing"
        elif action == "play":
            sp.start_playback(device_id=device_id)
            return "Playing"
        elif action == "pause":
            sp.pause_playback(device_id=device_id)
            return "Paused"
        elif action == "next":
            sp.next_track(device_id=device_id)
            return "Next track"
        elif action == "previous":
            sp.previous_track(device_id=device_id)
            return "Previous track"
        elif action == "stop":
            sp.pause_playback(device_id=device_id)
            return "Stopped (paused)"
        elif action == "status":
            pb = sp.current_playback()
            if not pb:
                return "Status: Inactive"
            is_playing = pb.get("is_playing") if isinstance(pb, dict) else False
            item = pb.get("item", {}) if isinstance(pb, dict) else {}
            name = item.get("name", "") if isinstance(item, dict) else ""
            artists = (
                ", ".join(a.get("name", "") for a in item.get("artists", []))
                if isinstance(item, dict)
                else ""
            )
            state = "Playing" if is_playing else "Paused"
            details = f"{name} – {artists}".strip(" –")
            return f"Status: {state}{(' | ' + details) if details else ''}"
        else:
            return f"Error: Unsupported action '{action}'."
    except Exception:
        # Any auth/device/network issue -> let caller fall back to playerctl
        raise


def control_spotify(action: str) -> str:
    """Shared implementation for controlling Spotify with Web API primary and playerctl fallback."""
    valid = {"play", "pause", "play-pause", "next", "previous", "stop", "status"}
    a = action.lower()
    if a not in valid:
        return f"Error: Invalid action '{action}'. Valid: {', '.join(sorted(valid))}"
    try:
        return _control_via_web(a)
    except Exception:
        return _playerctl(a)


@tool
def spotify_control(action: str) -> str:
    """Control Spotify playback via Web API with playerctl fallback.

    Actions: play-pause | next | previous | stop | status
    Notes:
    - Uses Spotify Web API when authenticated; falls back to local playerctl if API fails.
    - "stop" maps to pause.
    """
    # Normalize inputs like "action=status" or quoted values
    try:
        from hyprai.utils.spotify import clean_kv_input, strip_wrapping_quotes

        normalized = strip_wrapping_quotes(
            clean_kv_input(action, expected_key="action")
        ).strip()
    except Exception:
        normalized = action
    return control_spotify(normalized)


TOOLS = [spotify_control]
