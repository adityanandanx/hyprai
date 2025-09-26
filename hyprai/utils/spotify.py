from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import spotipy
from spotipy.oauth2 import SpotifyOAuth


SCOPES = [
    "user-read-playback-state",
    "user-modify-playback-state",
    "user-read-currently-playing",
    # For personal playlists access
    "playlist-read-private",
    "playlist-read-collaborative",
]


def build_spotify_client(cache_path: Optional[str] = None) -> spotipy.Spotify:
    """Create an authenticated Spotipy client using environment variables.

    Required env:
      - SPOTIPY_CLIENT_ID
      - SPOTIPY_CLIENT_SECRET
      - SPOTIPY_REDIRECT_URI
    Optional:
      - SPOTIPY_CACHE (path). If not provided, Spotipy defaults apply.
    """
    auth_mgr = SpotifyOAuth(
        scope=SCOPES, cache_path=cache_path or os.environ.get("SPOTIPY_CACHE")
    )
    return spotipy.Spotify(auth_manager=auth_mgr)


def normalize_uri(uri_or_url: str) -> str:
    """Normalize a Spotify URI or URL to a URI (spotify:track:..., etc.)."""
    s = clean_kv_input(uri_or_url, expected_key="uri_or_url")
    s = strip_wrapping_quotes(s)
    s = strip_edge_quotes(s).strip()
    if s.startswith("spotify:"):
        return s
    if "open.spotify.com" in s:
        # Convert https://open.spotify.com/track/<id>?si=... -> spotify:track:<id>
        try:
            path = s.split("open.spotify.com/")[1]
            kind, rest = path.split("/", 1)
            item_id = rest.split("?")[0]
            return f"spotify:{kind}:{item_id}"
        except Exception:
            return s
    return s


def pick_device(sp: spotipy.Spotify, preferred: Optional[str] = None) -> Optional[str]:
    """Pick a device id to control.

    If `preferred` is provided, try to match by name substring (case-insensitive) or id.
    Otherwise prefer an active device, else the first available device.
    Returns device_id or None if none are available.
    """
    # If not provided, read default from env
    if not preferred:
        preferred = os.environ.get("HYPRAI_SPOTIFY_DEVICE")
    resp = sp.devices() or {}
    devices = resp.get("devices", []) if isinstance(resp, dict) else []
    if not devices:
        return None
    if preferred:
        target = preferred.lower()
        for d in devices:
            if d.get("id") == preferred or target in d.get("name", "").lower():
                return d.get("id")
    for d in devices:
        if d.get("is_active"):
            return d.get("id")
    return devices[0].get("id")


def strip_wrapping_quotes(value: str) -> str:
    """Remove a single pair of matching wrapping quotes (" or ')."""
    if len(value) >= 2 and ((value[0] == value[-1]) and value[0] in ('"', "'")):
        return value[1:-1]
    return value


def clean_kv_input(value: str, expected_key: Optional[str] = None) -> str:
    """Clean inputs that may come in as key="value" or key='value'.

    If expected_key is provided and input starts with that key=, extract the RHS.
    Otherwise, if the input looks like somekey=..., extract RHS anyway.
    Always strips surrounding quotes on the extracted value.
    """
    if value is None:
        return ""
    s = str(value).strip()
    # If in form key=value
    if "=" in s:
        k, rhs = s.split("=", 1)
        k = k.strip().lower()
        if (expected_key and k == expected_key.lower()) or (
            not expected_key and k.isidentifier()
        ):
            return strip_edge_quotes(strip_wrapping_quotes(rhs.strip()))
    return s


def strip_edge_quotes(value: str) -> str:
    """Remove stray leading/trailing quote characters even if not paired."""
    if not value:
        return value
    i, j = 0, len(value) - 1
    while i <= j and value[i] in ('"', "'"):
        i += 1
    while j >= i and value[j] in ('"', "'"):
        j -= 1
    return value[i : j + 1]
