from __future__ import annotations
import copy
import ipaddress
import re
import shutil
import threading
import time
from pathlib import Path
from typing import Any

from backend.config import clamp_int, clamp_float, normalize_ping_targets
from backend.utils import run_process

NETWORK_LOCK = threading.Lock()
_network_snapshot: dict[str, Any] | None = None

PING_LOCK = threading.Lock()
_ping_cache: dict[str, Any] = {}


def classify_interface(name: str) -> str:
    if name.startswith(("wg", "tun")):
        return "vpn"
    if name.startswith(("docker", "br-", "veth")):
        return "container"
    if name.startswith(("virbr", "vmnet")):
        return "virtual"
    if name.startswith(("wl", "wlan")):
        return "wireless"
    return "physical"


def read_network_interfaces() -> dict[str, dict[str, int]]:
    path = Path("/proc/net/dev")
    if not path.exists():
        return {}

    interfaces: dict[str, dict[str, int]] = {}
    with path.open("r", encoding="utf-8") as handle:
        for line in handle.readlines()[2:]:
            if ":" not in line:
                continue
            name, payload = line.split(":", 1)
            interface = name.strip()
            if interface == "lo":
                continue

            values = payload.split()
            if len(values) < 16:
                continue

            interfaces[interface] = {
                "rxBytes": int(values[0]),
                "txBytes": int(values[8]),
            }

    return interfaces


def collect_network_metrics() -> list[dict[str, Any]]:
    global _network_snapshot

    snapshot = read_network_interfaces()
    now = time.time()
    with NETWORK_LOCK:
        previous = _network_snapshot
        _network_snapshot = {
            "timestamp": now,
            "interfaces": snapshot,
        }

    interfaces: list[dict[str, Any]] = []
    previous_map = previous["interfaces"] if previous else {}
    elapsed = max(now - previous["timestamp"], 0.001) if previous else 0.0

    for name, counters in sorted(snapshot.items()):
        previous_counters = previous_map.get(name)
        if previous_counters and elapsed > 0:
            rx_rate = max(0.0, (counters["rxBytes"] - previous_counters["rxBytes"]) / elapsed)
            tx_rate = max(0.0, (counters["txBytes"] - previous_counters["txBytes"]) / elapsed)
        else:
            rx_rate = 0.0
            tx_rate = 0.0

        interfaces.append(
            {
                "name": name,
                "type": classify_interface(name),
                "rxBytes": counters["rxBytes"],
                "txBytes": counters["txBytes"],
                "rxBytesPerSecond": round(rx_rate, 1),
                "txBytesPerSecond": round(tx_rate, 1),
                "active": rx_rate > 1 or tx_rate > 1,
            }
        )

    return interfaces


def parse_ping_latency_ms(text: str) -> float | None:
    match = re.search(r"time[=<]([0-9]+(?:\.[0-9]+)?)\s*ms", text, flags=re.IGNORECASE)
    if not match:
        return None
    try:
        return round(float(match.group(1)), 2)
    except ValueError:
        return None


def probe_ping_target(host: str, timeout_seconds: float = 1.0) -> dict[str, Any]:
    command = ["ping", "-n", "-c", "1", "-W", f"{timeout_seconds:.1f}"]

    try:
        if ipaddress.ip_address(host).version == 6:
            command.append("-6")
    except ValueError:
        pass

    command.append(host)
    started = time.perf_counter()
    process = run_process(command)
    elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
    if process is None:
        return {
            "reachable": False,
            "status": "unavailable",
            "latencyMs": None,
            "error": "ping command is unavailable.",
        }

    output = f"{process.stdout}\n{process.stderr}".strip()
    latency_ms = parse_ping_latency_ms(output)
    if process.returncode == 0:
        return {
            "reachable": True,
            "status": "reachable",
            "latencyMs": latency_ms if latency_ms is not None else elapsed_ms,
            "error": "",
        }

    error_text = next((line.strip() for line in output.splitlines() if line.strip()), "Ping failed.")
    return {
        "reachable": False,
        "status": "unreachable",
        "latencyMs": latency_ms,
        "error": error_text,
    }


def ping_targets_cache_key(targets: list[dict[str, str]]) -> tuple[tuple[str, str], ...]:
    return tuple((str(item.get("label") or ""), str(item.get("host") or "")) for item in targets)


def build_ping_payload(config: dict[str, Any], now: int | None = None) -> dict[str, Any]:
    global _ping_cache

    timestamp = int(now if now is not None else time.time())
    ping_config = config.get("ping", {}) if isinstance(config, dict) else {}
    targets = normalize_ping_targets(ping_config.get("targets"))
    cache_seconds = clamp_int(ping_config.get("cacheSeconds"), 10, 300, 30)
    cache_key = ping_targets_cache_key(targets)

    with PING_LOCK:
        cached = dict(_ping_cache) if isinstance(_ping_cache, dict) else None
        if (
            cached
            and cached.get("cacheKey") == cache_key
            and timestamp < int(cached.get("nextRefreshAt") or 0)
        ):
            payload = copy.deepcopy(cached["payload"])
            payload["cached"] = True
            payload["cacheAgeSeconds"] = max(0, timestamp - int(payload.get("checkedAt") or timestamp))
            return payload

    ping_path = shutil.which("ping")
    if not ping_path:
        payload = {
            "available": False,
            "command": "",
            "cached": False,
            "checkedAt": timestamp,
            "nextRefreshAt": timestamp + cache_seconds,
            "cacheAgeSeconds": 0,
            "cacheTtlSeconds": cache_seconds,
            "targets": [
                {
                    "label": item["label"],
                    "host": item["host"],
                    "reachable": False,
                    "status": "unavailable",
                    "latencyMs": None,
                    "detail": "ping command is unavailable.",
                }
                for item in targets
            ],
            "summary": {
                "count": len(targets),
                "reachable": 0,
                "unreachable": 0,
                "unknown": len(targets),
                "status": "unavailable",
            },
        }
    else:
        rows: list[dict[str, Any]] = []
        reachable_count = 0
        unreachable_count = 0

        timeout_seconds = clamp_float(ping_config.get("timeoutSeconds"), 0.2, 5.0, 1.0)

        for item in targets:
            probe = probe_ping_target(item["host"], timeout_seconds)
            if probe["reachable"]:
                reachable_count += 1
            elif probe["status"] == "unreachable":
                unreachable_count += 1

            rows.append(
                {
                    "label": item["label"],
                    "host": item["host"],
                    "reachable": probe["reachable"],
                    "status": probe["status"],
                    "latencyMs": probe["latencyMs"],
                    "detail": probe["error"] or (
                        f"Reply in {probe['latencyMs']} ms" if probe["latencyMs"] is not None else "Reply received"
                    ),
                }
            )

        unknown_count = max(0, len(rows) - reachable_count - unreachable_count)
        status = "ok"
        if reachable_count == 0 and rows:
            status = "critical"
        elif unreachable_count > 0:
            status = "warning"

        payload = {
            "available": True,
            "command": ping_path,
            "cached": False,
            "checkedAt": timestamp,
            "nextRefreshAt": timestamp + cache_seconds,
            "cacheAgeSeconds": 0,
            "cacheTtlSeconds": cache_seconds,
            "targets": rows,
            "summary": {
                "count": len(rows),
                "reachable": reachable_count,
                "unreachable": unreachable_count,
                "unknown": unknown_count,
                "status": status,
            },
        }

    with PING_LOCK:
        _ping_cache = {
            "cacheKey": cache_key,
            "nextRefreshAt": payload["nextRefreshAt"],
            "payload": copy.deepcopy(payload),
        }

    return payload
