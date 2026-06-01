from __future__ import annotations
import json
from pathlib import Path
import socket
import subprocess
import time
from typing import Any

def run_process(command: list[str], env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str] | None:
    try:
        return subprocess.run(command, text=True, capture_output=True, check=False, env=env)
    except FileNotFoundError:
        return None

def run_command(command: list[str], env: dict[str, str] | None = None) -> str | None:
    process = run_process(command, env=env)
    if not process or process.returncode != 0:
        return None
    return process.stdout

def run_json(command: list[str]) -> dict[str, Any] | None:
    output = run_command(command)
    if not output:
        return None

    try:
        parsed = json.loads(output)
    except json.JSONDecodeError:
        return None

    if isinstance(parsed, dict):
        return parsed

    return None

def read_uptime_seconds() -> float:
    try:
        with Path("/proc/uptime").open("r", encoding="utf-8") as handle:
            parts = handle.read().split()
            if not parts:
                return 0.0
            return float(parts[0])
    except OSError:
        return 0.0

def format_duration(seconds: float) -> str:
    total = int(seconds)
    days, remainder = divmod(total, 86400)
    hours, remainder = divmod(remainder, 3600)
    minutes, secs = divmod(remainder, 60)

    parts: list[str] = []
    if days:
        parts.append(f"{days}d")
    if days or hours:
        parts.append(f"{hours}h")
    if days or hours or minutes:
        parts.append(f"{minutes}m")
    parts.append(f"{secs}s")
    return " ".join(parts)

def format_bytes(value: float) -> str:
    units = ["B", "KB", "MB", "GB", "TB", "PB"]
    amount = float(value)
    for unit in units:
        if amount < 1024 or unit == units[-1]:
            return f"{amount:.1f} {unit}"
        amount /= 1024
    return f"{amount:.1f} PB"

def detect_port_owner(port: int) -> str | None:
    output = run_command(["ss", "-ltnp"])
    if not output:
        return None

    needle = f":{port}"
    for line in output.splitlines():
        if needle in line:
            return line.strip()
    return None

def probe_tcp_port(host: str, port: int, timeout_seconds: float = 0.15) -> dict[str, Any]:
    started = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=timeout_seconds):
            latency_ms = round((time.perf_counter() - started) * 1000, 1)
            return {
                "open": True,
                "status": "open",
                "latencyMs": latency_ms,
                "error": "",
            }
    except OSError as exc:
        error_text = getattr(exc, "strerror", "") or str(exc)
        return {
            "open": False,
            "status": "closed",
            "latencyMs": None,
            "error": error_text,
        }


def notify_alert(summary: str, body: str, urgency: str) -> None:
    run_process(["notify-send", "-u", urgency, summary, body])


def systemctl_show(service_name: str, properties: list[str], scope: str = "system") -> dict[str, str]:
    """Run `systemctl show` and return the requested properties as a dict.

    This is the single authoritative implementation — imported by both
    gpu.py and host.py to avoid duplication.
    """
    command = ["systemctl"]
    if scope == "user":
        command.append("--user")
    command.extend(["show", service_name])
    for prop in properties:
        command.extend(["-p", prop])

    output = run_command(command)
    if not output:
        return {}

    values: dict[str, str] = {}
    for line in output.splitlines():
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key] = value
    return values


def systemctl_user_show(service_name: str, properties: list[str]) -> dict[str, str]:
    """Convenience wrapper for user-scoped systemctl show."""
    return systemctl_show(service_name, properties, scope="user")

