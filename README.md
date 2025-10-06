# Hyprai

Hybrid Python/Hugo project. This Python package provides an AI agent that controls the Hyprland window manager via tools.

## Structure

- hyprai/
  - config.py: env and defaults (browser, GOOGLE_API_KEY)
  - utils/: shared helpers (hyprctl wrapper)
  - tools/: LangChain tools split by domain (hyprland core, apps, spotify)
  - agent.py: builds the LLM agent and CLI runner
- main.py: thin entrypoint calling hyprai.agent.run_cli()
- hyprland-wiki/: read-only docs mirror (do not edit)

## Run

Use Python 3.13+. Install deps with your chosen tool (project uses pyproject + uv).

```bash
uv sync
python main.py
```

To launch the QtQuick UI assistant instead of the CLI:

```bash
python -c "from hyprai.ui import run; raise SystemExit(run())"
```

## Config

- .env (optional): set GOOGLE_API_KEY and HYPRAI_BROWSER
- If GOOGLE_API_KEY is missing, you will be prompted at runtime.

## Add a new tool

1. Create a new module in `hyprai/tools/` and define functions decorated with `@tool`.
2. Export them in a `TOOLS = [your_tool1, your_tool2]` list.
3. Add your module path to `MODULES` in `hyprai/tools/__init__.py`.

Example skeleton:

```python
# hyprai/tools/myfeature.py
from langchain.tools import tool

@tool
def do_something(x: str) -> str:
		return f"Did {x}"

TOOLS = [do_something]
```

## Notes

- hyprland-wiki is a reference mirror. Do not modify it here.
- To change the browser, set HYPRAI_BROWSER or edit DEFAULT_BROWSER in `hyprai/config.py`.

### QtQuick UI Notes

- Requires Qt libraries via PySide6 (already listed in `pyproject.toml`).
- Ensure `GOOGLE_API_KEY` is set in your environment or `.env` file; the UI won't prompt.
- On Wayland/Hyprland, the UI is a simple chat window that wires to the same agent tools.

## Bluetooth Controls

Requirements: `bluetoothctl` (BlueZ). On most distros install the bluez/bluez-utils package.

Examples you can ask the agent:

- "bluetooth power on" / "bluetooth power off"
- "enable bluetooth scan" / "disable bluetooth scan"
- "list bluetooth devices" / "list paired bluetooth devices"
- "connect bluetooth to WH-1000XM4" (name substring) or by MAC
- "disconnect bluetooth from WH-1000XM4"
- "pair bluetooth WH-1000XM4" / "trust bluetooth WH-1000XM4" / "remove bluetooth WH-1000XM4"

## Spotify Web API

To enable advanced Spotify tools (search, play by query/device):

1. Create a Spotify app at https://developer.spotify.com/dashboard
2. Add a Redirect URI (e.g., http://localhost:8080/callback) and use the same in your env
3. Set environment variables (via .env):

```bash
SPOTIPY_CLIENT_ID=...
SPOTIPY_CLIENT_SECRET=...
SPOTIPY_REDIRECT_URI=http://localhost:8080/callback
# optional: SPOTIPY_CACHE=/path/to/token.cache
# optional: HYPRAI_SPOTIFY_DEVICE="My Laptop"  # default device name or id
```

Examples you can ask the agent:

- "search spotify for lo-fi tracks"
- "play spotify uri spotify:track:<id> on my laptop"
- "play spotify query never gonna give you up"
- "play the best playlist for lofi coding"
- "pause spotify" / "next track" / "previous track"

## Memory (JSON store)

The agent can remember facts in a JSON store at `~/.config/hyprai/memory.json`.

Examples you can ask the agent:

- "remember: my earpods name is JBL WAVE BEAM" (or just say the sentence)
- "what is my earpods name?"
- "find memory for earpods"
- "set earpods color to black"
- "delete earpods.color" or "delete color of earpods"
