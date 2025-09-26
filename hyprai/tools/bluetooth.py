from __future__ import annotations

from typing import Optional

from langchain.tools import tool

from hyprai.utils.bluetooth import (
    get_powered,
    set_power,
    set_scan,
    list_devices,
    list_devices_with_meta,
    list_connected_devices,
    connect as bt_connect,
    disconnect as bt_disconnect,
    pair as bt_pair,
    remove as bt_remove,
    trust as bt_trust,
    untrust as bt_untrust,
)


def _ok(msg: str) -> str:
    return msg


def _err(msg: str) -> str:
    return f"Error: {msg}"


def _bool_from_str(val: str) -> Optional[bool]:
    if val is None:
        return None
    s = str(val).strip().lower()
    if s in {"on", "true", "yes", "1", "enable", "enabled"}:
        return True
    if s in {"off", "false", "no", "0", "disable", "disabled"}:
        return False
    return None


@tool
def bluetooth_power(state: str = "") -> str:
    """Get or set Bluetooth power state.

    - state: on/off (leave empty to query current state)
    """
    if not state:
        powered, err = get_powered()
        if err:
            return _err(err)
        return _ok(f"Bluetooth power: {'on' if powered else 'off'}")
    b = _bool_from_str(state)
    if b is None:
        return _err("Invalid state. Use on/off.")
    res = set_power(b)
    return _ok("Bluetooth powered on") if res.ok else _err(res.error or "Failed")


@tool
def bluetooth_scan(state: str) -> str:
    """Enable or disable Bluetooth scan (on/off)."""
    b = _bool_from_str(state)
    if b is None:
        return _err("Invalid state. Use on/off.")
    res = set_scan(b)
    return (
        _ok("Scan enabled" if b else "Scan disabled")
        if res.ok
        else _err(res.error or "Failed")
    )


@tool
def bluetooth_list(mode: str = "all") -> str:
    """List Bluetooth devices.

    - mode: all | paired | connected
    Returns a Python list repr of maps per device, including: mac, name, connected, paired, trusted (where available).
    """
    m = (mode or "all").strip().lower()
    if m == "connected":
        res = list_connected_devices()
    else:
        only_paired = m == "paired"
        # Prefer enriched info
        res = list_devices_with_meta(only_paired=only_paired)
    return res.data if res.ok else _err(res.error or "Failed to list devices")


@tool
def bluetooth_connected() -> str:
    """List currently connected Bluetooth devices (mac, name)."""
    res = list_connected_devices()
    return res.data if res.ok else _err(res.error or "Failed to list connected devices")


@tool
def bluetooth_connect(target: str) -> str:
    """Connect to a device by MAC or name substring."""
    res = bt_connect(target)
    return (
        _ok("Connected") if res.ok else _err(res.error or res.data or "Connect failed")
    )


@tool
def bluetooth_disconnect(target: str) -> str:
    """Disconnect a device by MAC or name substring."""
    res = bt_disconnect(target)
    return (
        _ok("Disconnected")
        if res.ok
        else _err(res.error or res.data or "Disconnect failed")
    )


@tool
def bluetooth_pair(target: str) -> str:
    """Pair a device by MAC or name substring."""
    res = bt_pair(target)
    return _ok("Paired") if res.ok else _err(res.error or res.data or "Pair failed")


@tool
def bluetooth_remove(target: str) -> str:
    """Remove a paired device by MAC or name substring."""
    res = bt_remove(target)
    return _ok("Removed") if res.ok else _err(res.error or res.data or "Remove failed")


@tool
def bluetooth_trust(target: str) -> str:
    """Trust a device by MAC or name substring."""
    res = bt_trust(target)
    return _ok("Trusted") if res.ok else _err(res.error or res.data or "Trust failed")


@tool
def bluetooth_untrust(target: str) -> str:
    """Untrust a device by MAC or name substring."""
    res = bt_untrust(target)
    return (
        _ok("Untrusted") if res.ok else _err(res.error or res.data or "Untrust failed")
    )


TOOLS = [
    bluetooth_power,
    bluetooth_scan,
    bluetooth_list,
    bluetooth_connected,
    bluetooth_connect,
    bluetooth_disconnect,
    bluetooth_pair,
    bluetooth_remove,
    bluetooth_trust,
    bluetooth_untrust,
]
