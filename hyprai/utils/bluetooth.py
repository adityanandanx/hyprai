from __future__ import annotations

import re
import shlex
import subprocess
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class BluetoothctlResult:
    ok: bool
    data: str
    error: Optional[str] = None


def _run_cmd(args: List[str]) -> BluetoothctlResult:
    try:
        proc = subprocess.run(args, capture_output=True, text=True, check=True)
        return BluetoothctlResult(ok=True, data=proc.stdout.strip())
    except FileNotFoundError:
        return BluetoothctlResult(
            ok=False, data="", error="bluetoothctl not found. Install bluez-utils"
        )
    except subprocess.CalledProcessError as e:
        err = (e.stderr or str(e)).strip()
        return BluetoothctlResult(ok=False, data=e.stdout.strip(), error=err)


def run_bt(command: str | List[str]) -> BluetoothctlResult:
    """Run bluetoothctl with a single command."""
    args = ["bluetoothctl"]
    if isinstance(command, str):
        args.extend(shlex.split(command))
    else:
        args.extend(command)
    return _run_cmd(args)


def get_powered() -> Tuple[bool, Optional[str]]:
    """Return (powered, error)."""
    res = run_bt(["show"])
    if not res.ok:
        return (False, res.error)
    m = re.search(r"Powered:\s*(yes|no)", res.data, re.IGNORECASE)
    return ((m.group(1).lower() == "yes") if m else False, None)


def set_power(state: bool) -> BluetoothctlResult:
    return run_bt(["power", "on" if state else "off"])


def set_scan(state: bool) -> BluetoothctlResult:
    return run_bt(["scan", "on" if state else "off"])


def parse_devices(output: str) -> List[Dict[str, str]]:
    """Parse `bluetoothctl devices` output -> list of {mac, name}."""
    devices: List[Dict[str, str]] = []
    for line in output.splitlines():
        line = line.strip()
        # Format: Device AA:BB:CC:DD:EE:FF Device Name
        if not line.startswith("Device "):
            continue
        parts = line.split(maxsplit=2)
        if len(parts) >= 3:
            devices.append({"mac": parts[1], "name": parts[2]})
    return devices


def list_devices(only_paired: bool = False) -> BluetoothctlResult:
    cmd = ["paired-devices" if only_paired else "devices"]
    res = run_bt(cmd)
    if not res.ok:
        return res
    parsed = parse_devices(res.data)
    return BluetoothctlResult(ok=True, data=str(parsed))


def resolve_target(target: str) -> Optional[str]:
    """Resolve user input to a MAC address by exact MAC or name substring.

    - If target looks like MAC, return as-is
    - Else search all devices for name containing substring (case-insensitive)
    """
    s = (target or "").strip()
    if re.fullmatch(r"[0-9A-Fa-f]{2}(:[0-9A-Fa-f]{2}){5}", s):
        return s
    res = run_bt(["devices"])  # search among known devices
    if not res.ok:
        return None
    needle = s.lower()
    for d in parse_devices(res.data):
        name = d.get("name", "").lower()
        if needle in name:
            return d.get("mac")
    return None


def connect(mac_or_name: str) -> BluetoothctlResult:
    mac = resolve_target(mac_or_name) or mac_or_name
    return run_bt(["connect", mac])


def disconnect(mac_or_name: str) -> BluetoothctlResult:
    mac = resolve_target(mac_or_name) or mac_or_name
    return run_bt(["disconnect", mac])


def pair(mac_or_name: str) -> BluetoothctlResult:
    mac = resolve_target(mac_or_name) or mac_or_name
    return run_bt(["pair", mac])


def remove(mac_or_name: str) -> BluetoothctlResult:
    mac = resolve_target(mac_or_name) or mac_or_name
    return run_bt(["remove", mac])


def trust(mac_or_name: str) -> BluetoothctlResult:
    mac = resolve_target(mac_or_name) or mac_or_name
    return run_bt(["trust", mac])


def untrust(mac_or_name: str) -> BluetoothctlResult:
    mac = resolve_target(mac_or_name) or mac_or_name
    return run_bt(["untrust", mac])


# --- Connected status helpers ---


def parse_info(output: str) -> Dict[str, Any]:
    info: Dict[str, Any] = {}
    # First line often: "Device AA:BB:.."
    m_dev = re.search(r"^Device\s+([0-9A-Fa-f:]{17})", output, re.MULTILINE)
    if m_dev:
        info["mac"] = m_dev.group(1)
    m_name = re.search(r"^\s*Name:\s*(.*)$", output, re.MULTILINE)
    if m_name:
        info["name"] = m_name.group(1).strip()
    m_conn = re.search(
        r"^\s*Connected:\s*(yes|no)$", output, re.MULTILINE | re.IGNORECASE
    )
    if m_conn:
        info["connected"] = m_conn.group(1).lower() == "yes"
    m_pair = re.search(r"^\s*Paired:\s*(yes|no)$", output, re.MULTILINE | re.IGNORECASE)
    if m_pair:
        info["paired"] = m_pair.group(1).lower() == "yes"
    m_trust = re.search(
        r"^\s*Trusted:\s*(yes|no)$", output, re.MULTILINE | re.IGNORECASE
    )
    if m_trust:
        info["trusted"] = m_trust.group(1).lower() == "yes"
    return info


def device_info(mac_or_name: str) -> BluetoothctlResult:
    mac = resolve_target(mac_or_name) or mac_or_name
    res = run_bt(["info", mac])
    if not res.ok:
        return res
    try:
        info = parse_info(res.data)
        return BluetoothctlResult(ok=True, data=str(info))
    except Exception:
        return BluetoothctlResult(ok=True, data=res.data)


def list_connected_devices() -> BluetoothctlResult:
    """List devices that are currently connected (by checking `info` for each known device)."""
    # Start from all known devices to catch unpaired-but-known edge cases
    base = run_bt(["devices"])
    if not base.ok:
        return base
    devices = parse_devices(base.data)
    connected: List[Dict[str, Any]] = []
    for d in devices:
        mac = d.get("mac")
        if not mac:
            continue
        inf = run_bt(["info", mac])
        if not inf.ok:
            continue
        meta = parse_info(inf.data)
        if meta.get("connected"):
            connected.append(
                {
                    "mac": mac,
                    "name": meta.get("name") or d.get("name", ""),
                    "connected": True,
                    "paired": bool(meta.get("paired")) if "paired" in meta else None,
                    "trusted": bool(meta.get("trusted")) if "trusted" in meta else None,
                }
            )
    return BluetoothctlResult(ok=True, data=str(connected))


def list_devices_with_meta(only_paired: bool = False) -> BluetoothctlResult:
    """List devices with connection metadata (connected, paired, trusted)."""
    base = run_bt(["paired-devices" if only_paired else "devices"])
    if not base.ok:
        return base
    devices = parse_devices(base.data)
    enriched: List[Dict[str, Any]] = []
    for d in devices:
        mac = d.get("mac")
        if not mac:
            continue
        inf = run_bt(["info", mac])
        if not inf.ok:
            # Still include the basic entry
            enriched.append({"mac": mac, "name": d.get("name", "")})
            continue
        meta = parse_info(inf.data)
        enriched.append(
            {
                "mac": mac,
                "name": meta.get("name") or d.get("name", ""),
                "connected": (
                    bool(meta.get("connected")) if "connected" in meta else None
                ),
                "paired": bool(meta.get("paired")) if "paired" in meta else None,
                "trusted": bool(meta.get("trusted")) if "trusted" in meta else None,
            }
        )
    return BluetoothctlResult(ok=True, data=str(enriched))
