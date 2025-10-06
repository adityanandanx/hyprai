from __future__ import annotations

from typing import Any, Dict, List, Optional
import json

from langchain.tools import tool

from hyprai.utils.spotify import (
    build_spotify_client,
    normalize_uri,
    pick_device,
    clean_kv_input,
    strip_wrapping_quotes,
)
from hyprai.tools.spotify import control_spotify
from hyprai.utils.logging import get_logger

log = get_logger(__name__)


def _ok(msg: str) -> str:
    log.debug("OK: %s", msg)
    return msg


def _err(msg: str) -> str:
    log.error("%s", msg)
    return f"Error: {msg}"


def _parse_args_map(raw: Optional[str]) -> Dict[str, Any]:
    """Parse a raw agent input into a dict. Supports JSON ("{}") or CSV key=value pairs.

    Examples:
      "{}" -> {}
      "{\"limit\": 25}" -> {"limit": 25}
      "limit=25, offset=10" -> {"limit": "25", "offset": "10"}
    """
    if not raw:
        log.debug("_parse_args_map: empty input")
        return {}
    s = str(raw).strip()
    # Try JSON first
    if s.startswith("{") and s.endswith("}"):
        try:
            data = json.loads(s)
            return data if isinstance(data, dict) else {}
        except Exception:
            log.debug("_parse_args_map: JSON parse failed, falling back to CSV k=v")
    # Fallback: parse key=value pairs separated by commas
    out: Dict[str, Any] = {}
    for part in [p.strip() for p in s.split(",") if p.strip()]:
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip()] = strip_wrapping_quotes(v.strip())
        else:
            log.debug("_parse_args_map: skipping non k=v segment: %s", part)
    return out


def _normalize_optional_arg(value: Optional[Any], expected_key: str) -> Optional[str]:
    """Normalize optional agent-provided parameters that may be key=value or quoted values."""
    if value is None:
        return None
    cleaned = clean_kv_input(value, expected_key=expected_key)
    cleaned = strip_wrapping_quotes(cleaned).strip()
    return cleaned or None


def _parse_shuffle_arg(value: Optional[Any]) -> Optional[bool]:
    """Parse shuffle arguments supporting on/off, true/false, yes/no, 1/0."""
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    normalized = _normalize_optional_arg(value, expected_key="shuffle")
    if normalized is None:
        return None
    return _parse_bool(normalized)


def _parse_repeat_arg(value: Optional[Any]) -> Optional[str]:
    """Parse repeat arguments supporting off/track/context."""
    if value is None:
        return None
    normalized = _normalize_optional_arg(value, expected_key="repeat")
    if not normalized:
        return None
    mode = normalized.lower()
    if mode in {"off", "track", "context"}:
        return mode
    return None


@tool
def spotify_search(query: str, type: str = "track", limit: int = 5) -> str:
    """Search Spotify for tracks, artists, albums, or playlists and return summarized results.

    type: one of track|artist|album|playlist
    limit: number of results (1-25)
    """
    t = type.lower()
    if t not in {"track", "artist", "album", "playlist"}:
        return _err("Invalid type. Use track|artist|album|playlist.")
    limit = max(1, min(int(limit), 25))
    log.debug("spotify_search: type=%s limit=%s", t, limit)
    sp = build_spotify_client()
    # Sanitize query to avoid quoted key=value patterns from the agent
    q = strip_wrapping_quotes(clean_kv_input(query, expected_key="query"))
    log.debug("spotify_search: query=%s", q)
    res = sp.search(q=q, type=t, limit=limit) or {}
    container = res.get(f"{t}s", {}) if isinstance(res, dict) else {}
    items = container.get("items", []) if isinstance(container, dict) else []
    simplified = []
    for it in items:
        if t == "track":
            simplified.append(
                {
                    "name": it.get("name"),
                    "uri": it.get("uri"),
                    "artists": ", ".join(
                        a.get("name", "") for a in it.get("artists", [])
                    ),
                    "album": it.get("album", {}).get("name"),
                    "duration_ms": it.get("duration_ms"),
                }
            )
        elif t == "artist":
            simplified.append({"name": it.get("name"), "uri": it.get("uri")})
        elif t == "album":
            simplified.append(
                {
                    "name": it.get("name"),
                    "uri": it.get("uri"),
                    "artists": ", ".join(
                        a.get("name", "") for a in it.get("artists", [])
                    ),
                }
            )
        else:  # playlist
            simplified.append(
                {
                    "name": it.get("name"),
                    "uri": it.get("uri"),
                    "owner": (it.get("owner", {}) or {}).get("display_name"),
                    "tracks_total": (it.get("tracks", {}) or {}).get("total"),
                }
            )
    log.debug("spotify_search: returned %d items", len(simplified))
    return str(simplified)


@tool
def spotify_play_uri(
    uri_or_url: str,
    device: Optional[str] = None,
    shuffle: Optional[str] = None,
    repeat: Optional[str] = None,
) -> str:
    """Start playback for a Spotify URI/URL (track/album/playlist). Optionally target a device by name/id.

    - shuffle: optional bool-like (on/off, true/false, yes/no, 1/0) to set shuffle before starting
    - repeat: optional repeat mode ('off', 'track', 'context') to set before starting
    """
    # Sanitize inputs like uri_or_url="spotify:track:..." from agent
    uri = normalize_uri(clean_kv_input(uri_or_url, expected_key="uri_or_url"))
    sp = build_spotify_client()
    device_id = pick_device(sp, preferred=device)
    if not device_id:
        return _err("No active Spotify devices available. Open Spotify on a device.")
    log.debug("spotify_play_uri: device_id=%s uri=%s", device_id, uri)

    # Handle shuffle setting if provided
    shuffle_choice = _parse_shuffle_arg(shuffle)
    if shuffle is not None and shuffle_choice is None:
        return _err("Invalid shuffle value. Use on/off, true/false, yes/no, or 1/0.")
    if shuffle_choice is not None:
        try:
            sp.shuffle(shuffle_choice, device_id=device_id)
        except Exception as e:
            log.exception("spotify_play_uri: shuffle failed")
            return _err(str(e))

    # Handle repeat setting if provided
    repeat_mode = _parse_repeat_arg(repeat)
    if repeat and repeat_mode is None:
        return _err("Invalid repeat value. Use 'off', 'track', or 'context'.")
    if repeat_mode:
        try:
            sp.repeat(repeat_mode, device_id=device_id)
        except Exception as e:
            log.exception("spotify_play_uri: repeat failed")
            return _err(str(e))

    try:
        if ":track:" in uri:
            sp.start_playback(device_id=device_id, uris=[uri])
        else:
            sp.start_playback(device_id=device_id, context_uri=uri)
        return _ok(f"Playing: {uri}")
    except Exception as e:  # spotipy.SpotifyException or HTTP errors
        log.exception("spotify_play_uri: start_playback failed")
        return _err(str(e))


@tool
def spotify_play_query(
    query: str,
    device: Optional[str] = None,
    shuffle: Optional[str] = None,
    repeat: Optional[str] = None,
) -> str:
    """Search the best matching track for a query and start playback on the chosen device.

    - shuffle: optional bool-like (on/off, true/false, yes/no, 1/0) to set shuffle before starting
    - repeat: optional repeat mode ('off', 'track', 'context') to set before starting
    """
    sp = build_spotify_client()
    device_id = pick_device(sp, preferred=device)
    if not device_id:
        return _err("No active Spotify devices available. Open Spotify on a device.")
    log.debug("spotify_play_query: device_id=%s", device_id)

    # Handle shuffle setting if provided
    shuffle_choice = _parse_shuffle_arg(shuffle)
    if shuffle is not None and shuffle_choice is None:
        return _err("Invalid shuffle value. Use on/off, true/false, yes/no, or 1/0.")
    if shuffle_choice is not None:
        try:
            sp.shuffle(shuffle_choice, device_id=device_id)
        except Exception as e:
            log.exception("spotify_play_query: shuffle failed")
            return _err(str(e))

    # Handle repeat setting if provided
    repeat_mode = _parse_repeat_arg(repeat)
    if repeat and repeat_mode is None:
        return _err("Invalid repeat value. Use 'off', 'track', or 'context'.")
    if repeat_mode:
        try:
            sp.repeat(repeat_mode, device_id=device_id)
        except Exception as e:
            log.exception("spotify_play_query: repeat failed")
            return _err(str(e))

    # Sanitize query like query="blinding lights"
    q = strip_wrapping_quotes(clean_kv_input(query, expected_key="query"))
    res = sp.search(q=q, type="track", limit=1) or {}
    tracks = res.get("tracks", {}) if isinstance(res, dict) else {}
    items = tracks.get("items", []) if isinstance(tracks, dict) else []
    if not items:
        return _err("No results for query.")
    first = items[0] if isinstance(items[0], dict) else None
    if not first:
        return _err("Unexpected search result format.")
    uri = first.get("uri")
    if not uri:
        return _err("Missing track URI in search result.")
    try:
        sp.start_playback(device_id=device_id, uris=[uri])
        return _ok(
            f"Playing: {first.get('name')} – {', '.join(a.get('name') for a in first.get('artists', []))}"
        )
    except Exception as e:
        log.exception("spotify_play_query: start_playback failed")
        return _err(str(e))


@tool
def spotify_pause() -> str:
    """Pause Spotify playback (delegates to shared control)."""
    return control_spotify("pause")


@tool
def spotify_resume() -> str:
    """Resume Spotify playback (delegates to shared control)."""
    return control_spotify("play")


@tool
def spotify_next() -> str:
    """Skip to the next Spotify track (delegates to shared control)."""
    return control_spotify("next")


@tool
def spotify_previous() -> str:
    """Go back to the previous Spotify track (delegates to shared control)."""
    return control_spotify("previous")


@tool
def spotify_list_devices() -> str:
    """List available Spotify devices with id, name, type and active status."""
    sp = build_spotify_client()
    resp = sp.devices() or {}
    devices = resp.get("devices", []) if isinstance(resp, dict) else []
    simple = [
        {
            "id": d.get("id"),
            "name": d.get("name"),
            "type": d.get("type"),
            "active": d.get("is_active"),
        }
        for d in devices
    ]
    log.debug("spotify_list_devices: %d devices", len(simple))
    return str(simple)


@tool
def spotify_transfer(device: str) -> str:
    """Transfer Spotify playback to a device matched by name substring or id."""
    sp = build_spotify_client()
    device_id = pick_device(sp, preferred=device)
    if not device_id:
        return _err("No matching device found.")
    sp.transfer_playback(device_id=device_id, force_play=True)
    return _ok(f"Transferred playback to {device_id}")


@tool
def spotify_shuffle(state: str, device: Optional[str] = None) -> str:
    """Enable or disable shuffle playback.

    - state: 'on' or 'off' to enable/disable shuffle
    - device: optional device name/id preference
    """
    sp = build_spotify_client()
    device_id = pick_device(sp, preferred=device)
    if not device_id:
        return _err("No active Spotify devices available. Open Spotify on a device.")

    # Be tolerant to inputs like "state=on" or quoted variants
    cleaned = clean_kv_input(state, expected_key="state")
    cleaned = strip_wrapping_quotes(cleaned).strip()
    # Accept common bool synonyms via existing helper
    from_value = _parse_bool(cleaned)
    if from_value is None:
        s = cleaned.lower()
        if s not in {"on", "off"}:
            return _err("Invalid state. Use 'on' or 'off'.")
        shuffle_enabled = s == "on"
    else:
        shuffle_enabled = bool(from_value)
    try:
        sp.shuffle(shuffle_enabled, device_id=device_id)
        return _ok(f"Shuffle {'enabled' if shuffle_enabled else 'disabled'}")
    except Exception as e:
        log.exception("spotify_shuffle failed")
        return _err(str(e))


@tool
def spotify_repeat(state: str, device: Optional[str] = None) -> str:
    """Set repeat mode for playback.

    - state: 'off' (no repeat), 'track' (repeat current track), 'context' (repeat current playlist/album/artist)
    - device: optional device name/id preference
    """
    sp = build_spotify_client()
    device_id = pick_device(sp, preferred=device)
    if not device_id:
        return _err("No active Spotify devices available. Open Spotify on a device.")

    # Tolerate inputs like "state=track" and normalize
    cleaned = clean_kv_input(state, expected_key="state")
    cleaned = strip_wrapping_quotes(cleaned).strip()
    mode = _parse_repeat_arg(cleaned)
    if mode is None:
        return _err("Invalid state. Use 'off', 'track', or 'context'.")

    try:
        sp.repeat(mode, device_id=device_id)
        return _ok(f"Repeat set to {mode}")
    except Exception as e:
        log.exception("spotify_repeat failed")
        return _err(str(e))


# New tool: play the best playlist for a query
@tool
def spotify_play_best_playlist(
    query: str,
    device: Optional[str] = None,
    shuffle: Optional[str] = None,
    repeat: Optional[str] = None,
) -> str:
    """Search for playlists by query and start the top result on the chosen device.

    - shuffle: optional bool-like (on/off, true/false, yes/no, 1/0) to set shuffle before starting
    - repeat: optional repeat mode ('off', 'track', 'context') to set before starting
    """
    sp = build_spotify_client()
    device_id = pick_device(sp, preferred=device)
    if not device_id:
        return _err("No active Spotify devices available. Open Spotify on a device.")
    log.debug("spotify_play_best_playlist: device_id=%s", device_id)

    # Handle shuffle setting if provided
    shuffle_choice = _parse_shuffle_arg(shuffle)
    if shuffle is not None and shuffle_choice is None:
        return _err("Invalid shuffle value. Use on/off, true/false, yes/no, or 1/0.")
    if shuffle_choice is not None:
        try:
            sp.shuffle(shuffle_choice, device_id=device_id)
        except Exception as e:
            log.exception("spotify_play_best_playlist: shuffle failed")
            return _err(str(e))

    # Handle repeat setting if provided
    repeat_mode = _parse_repeat_arg(repeat)
    if repeat and repeat_mode is None:
        return _err("Invalid repeat value. Use 'off', 'track', or 'context'.")
    if repeat_mode:
        try:
            sp.repeat(repeat_mode, device_id=device_id)
        except Exception as e:
            log.exception("spotify_play_best_playlist: repeat failed")
            return _err(str(e))

    q = strip_wrapping_quotes(clean_kv_input(query, expected_key="query"))
    try:
        res = sp.search(q=q, type="playlist", limit=1) or {}
    except Exception as e:
        log.exception("spotify_play_best_playlist: search failed")
        return _err(str(e))
    playlists = res.get("playlists", {}) if isinstance(res, dict) else {}
    items = playlists.get("items", []) if isinstance(playlists, dict) else []
    if not items:
        return _err("No playlists found for query.")
    pl = next((i for i in items if isinstance(i, dict)), None)
    if not pl:
        return _err("Unexpected playlist result format.")
    uri = pl.get("uri")
    if not uri:
        # Fallback: try external URL -> URI
        url = (pl.get("external_urls", {}) or {}).get("spotify")
        if url:
            uri = normalize_uri(url)
    if not uri:
        return _err("Playlist URI missing.")
    try:
        sp.start_playback(device_id=device_id, context_uri=uri)
        return _ok(f"Playing playlist: {pl.get('name')}")
    except Exception as e:
        log.exception("spotify_play_best_playlist: start_playback failed")
        return _err(str(e))


# Append to registry
TOOLS = [
    spotify_search,
    spotify_play_uri,
    spotify_play_query,
    spotify_pause,
    spotify_resume,
    spotify_next,
    spotify_previous,
    spotify_list_devices,
    spotify_transfer,
    spotify_shuffle,
    spotify_repeat,
]
TOOLS.append(spotify_play_best_playlist)


# New: list and play personal playlists
@tool
def spotify_list_my_playlists(params: str = "") -> str:
    """List your playlists (name, uri, tracks) using the Spotify Web API.

    Input can be blank, JSON, or key=value pairs:
      - "" (defaults limit=20, offset=0)
      - "{}" (defaults)
      - '{"limit": 25, "offset": 0}'
      - 'limit=25, offset=0'
    """
    sp = build_spotify_client()
    args = _parse_args_map(params)
    try:
        limit = max(1, min(int(args.get("limit", 20)), 50))
    except Exception:
        limit = 20
    try:
        offset = max(0, int(args.get("offset", 0)))
    except Exception:
        offset = 0
    try:
        res = sp.current_user_playlists(limit=limit, offset=offset) or {}
    except Exception as e:
        log.exception("spotify_list_my_playlists failed")
        return _err(str(e))
    items = res.get("items", []) if isinstance(res, dict) else []
    simplified = []
    for i, pl in enumerate(items):
        if not isinstance(pl, dict):
            continue
        simplified.append(
            {
                "index": offset + i,
                "name": pl.get("name"),
                "uri": pl.get("uri"),
                "tracks_total": (pl.get("tracks", {}) or {}).get("total"),
                "owner": (pl.get("owner", {}) or {}).get("display_name"),
            }
        )
    log.debug(
        "spotify_list_my_playlists: limit=%d offset=%d returned=%d",
        limit,
        offset,
        len(simplified),
    )
    return str(simplified)


@tool
def spotify_play_my_playlist(
    name_or_index: str,
    device: Optional[str] = None,
    shuffle: Optional[str] = None,
    repeat: Optional[str] = None,
) -> str:
    """Play one of your playlists by name substring or numeric index from spotify_list_my_playlists.

    - name_or_index: string to match in playlist name (case-insensitive) or integer index as returned by spotify_list_my_playlists
    - device: optional device name/id preference
    - shuffle: optional bool-like (on/off, true/false, yes/no, 1/0) to set shuffle before starting
    - repeat: optional repeat mode ('off', 'track', 'context') to set before starting
    """
    sp = build_spotify_client()
    device_id = pick_device(sp, preferred=device)
    if not device_id:
        return _err("No active Spotify devices available. Open Spotify on a device.")

    # Handle shuffle setting if provided
    shuffle_choice = _parse_shuffle_arg(shuffle)
    if shuffle is not None and shuffle_choice is None:
        return _err("Invalid shuffle value. Use on/off, true/false, yes/no, or 1/0.")
    if shuffle_choice is not None:
        try:
            sp.shuffle(shuffle_choice, device_id=device_id)
        except Exception as e:
            return _err(str(e))

    # Handle repeat setting if provided
    repeat_mode = _parse_repeat_arg(repeat)
    if repeat and repeat_mode is None:
        return _err("Invalid repeat value. Use 'off', 'track', or 'context'.")
    if repeat_mode:
        try:
            sp.repeat(repeat_mode, device_id=device_id)
        except Exception as e:
            return _err(str(e))

    # Try parse index
    idx: Optional[int] = None
    try:
        idx = int(
            strip_wrapping_quotes(
                clean_kv_input(name_or_index, expected_key="name_or_index")
            )
        )
    except Exception:
        idx = None

    try:
        # Pull a reasonable window of playlists if index is given; else fetch up to 50 and filter
        if idx is not None:
            # Find the page that contains this index
            page = max(0, idx // 50)
            offset = page * 50
            res = sp.current_user_playlists(limit=50, offset=offset) or {}
            items = res.get("items", []) if isinstance(res, dict) else []
            local_index = idx - offset
            if 0 <= local_index < len(items):
                pl = items[local_index]
            else:
                return _err("Playlist index out of range.")
        else:
            # Name substring match over first 50
            res = sp.current_user_playlists(limit=50, offset=0) or {}
            items = res.get("items", []) if isinstance(res, dict) else []
            needle = strip_wrapping_quotes(
                clean_kv_input(name_or_index, expected_key="name_or_index")
            ).lower()
            pl = next(
                (
                    p
                    for p in items
                    if isinstance(p, dict) and needle in (p.get("name", "").lower())
                ),
                None,
            )
            if not pl:
                return _err(
                    "No matching playlist found in first 50. Try a more specific name or use an index."
                )

        uri = (pl or {}).get("uri")
        if not uri:
            return _err("Playlist URI missing.")
        sp.start_playback(device_id=device_id, context_uri=uri)
        return _ok(f"Playing playlist: {(pl or {}).get('name')}")
    except Exception as e:
        log.exception("spotify_play_my_playlist failed")
        return _err(str(e))


# Register new tools
TOOLS.extend([spotify_list_my_playlists, spotify_play_my_playlist])


def _parse_bool(val: Optional[str]) -> Optional[bool]:
    if val is None:
        return None
    if isinstance(val, bool):
        return val
    s = str(val).strip().lower()
    if s in {"1", "true", "yes", "on"}:
        return True
    if s in {"0", "false", "no", "off"}:
        return False
    return None


@tool
def spotify_play_artist(
    query: str,
    mode: str = "context",
    device: Optional[str] = None,
    shuffle: Optional[str] = None,
    repeat: Optional[str] = None,
) -> str:
    """Play an artist's music continuously.

    - query: artist name (e.g., "Kishore Kumar")
    - mode: 'context' (default, continuous artist context) or 'top' (artist's top tracks)
    - device: optional device name/id preference
    - shuffle: optional bool-like (on/off, true/false, yes/no, 1/0) to set shuffle before starting
    - repeat: optional repeat mode ('off', 'track', 'context') to set before starting
    """
    sp = build_spotify_client()
    device_id = pick_device(sp, preferred=device)
    if not device_id:
        return _err("No active Spotify devices available. Open Spotify on a device.")
    q = strip_wrapping_quotes(clean_kv_input(query, expected_key="query"))
    try:
        res = sp.search(q=q, type="artist", limit=1) or {}
    except Exception as e:
        log.exception("spotify_play_artist: search failed")
        return _err(str(e))
    artists = res.get("artists", {}) if isinstance(res, dict) else {}
    items = artists.get("items", []) if isinstance(artists, dict) else []
    if not items:
        return _err("No artist found for query.")
    artist = items[0] if isinstance(items[0], dict) else None
    if not artist:
        return _err("Unexpected artist result format.")
    artist_id = artist.get("id")
    artist_uri = artist.get("uri")
    if not artist_id or not artist_uri:
        return _err("Missing artist id/uri.")

    # Handle shuffle setting if provided
    shuffle_choice = _parse_shuffle_arg(shuffle)
    if shuffle is not None and shuffle_choice is None:
        return _err("Invalid shuffle value. Use on/off, true/false, yes/no, or 1/0.")
    if shuffle_choice is not None:
        try:
            sp.shuffle(shuffle_choice, device_id=device_id)
        except Exception as e:
            return _err(str(e))

    # Handle repeat setting if provided
    repeat_mode = _parse_repeat_arg(repeat)
    if repeat and repeat_mode is None:
        return _err("Invalid repeat value. Use 'off', 'track', or 'context'.")
    if repeat_mode:
        try:
            sp.repeat(repeat_mode, device_id=device_id)
        except Exception as e:
            return _err(str(e))

    m = (mode or "context").lower()
    try:
        if m == "top":
            top = sp.artist_top_tracks(artist_id, country="US") or {}
            tracks = top.get("tracks", []) if isinstance(top, dict) else []
            uris = [
                t.get("uri") for t in tracks if isinstance(t, dict) and t.get("uri")
            ]
            if not uris:
                return _err("No top tracks available for this artist.")
            sp.start_playback(device_id=device_id, uris=uris)
        else:  # context mode
            sp.start_playback(device_id=device_id, context_uri=artist_uri)
        return _ok(f"Playing artist: {artist.get('name')} ({m})")
    except Exception as e:
        log.exception("spotify_play_artist: start_playback failed")
        return _err(str(e))


# Register artist playback tool
TOOLS.append(spotify_play_artist)
