from __future__ import annotations
import copy
import ipaddress
import json
from pathlib import Path
import socket
import threading
from typing import Any

from backend.constants import (
    CONFIG_DIR,
    DATA_DIR,
    CONFIG_PATH,
    DEFAULT_CONFIG,
    DEFAULT_WATCHED_PORTS,
    DEFAULT_PING_TARGETS,
    REFRESH_SECONDS,
    ALERT_THRESHOLD_KEYS,
    DEFAULT_ALERT_COOLDOWN_SECONDS,
    AUTOMATION_MIN_COOLDOWN_SECONDS,
    AUTOMATION_MAX_COOLDOWN_SECONDS,
    GPU_FAN_MIN_SPEED,
    GPU_FAN_MAX_SPEED,
    GPU_FAN_SAFE_MIN_SPEED,
    GPU_FAN_SAFE_MAX_SPEED,
    FAN_PROFILE_SPEEDS,
    FAN_PROFILE_LABELS,
)

CONFIG_LOCK = threading.RLock()

def default_config() -> dict[str, Any]:
    return copy.deepcopy(DEFAULT_CONFIG)

def ensure_storage_dirs() -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

def merge_dict(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = merge_dict(merged[key], value)
        else:
            merged[key] = value
    return merged

def clamp_int(value: Any, minimum: int, maximum: int, fallback: int) -> int:
    try:
        numeric = int(value)
    except (TypeError, ValueError):
        return fallback
    return max(minimum, min(maximum, numeric))

def clamp_float(value: Any, minimum: float, maximum: float, fallback: float) -> float:
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return fallback
    return max(minimum, min(maximum, numeric))

def parse_port_number(value: Any) -> int | None:
    try:
        numeric = int(value)
    except (TypeError, ValueError):
        return None
    if 1 <= numeric <= 65535:
        return numeric
    return None

def normalize_local_host(value: Any) -> str:
    host = str(value or "127.0.0.1").strip().lower()
    if host in {"127.0.0.1", "localhost", "::1"}:
        return "127.0.0.1"
    return "127.0.0.1"

def normalize_watched_ports(value: Any) -> list[dict[str, Any]]:
    entries = value if isinstance(value, list) else []
    normalized: list[dict[str, Any]] = []
    seen: set[tuple[str, int]] = set()

    for item in entries:
        if isinstance(item, int):
            host = "127.0.0.1"
            port = parse_port_number(item)
            label = f"Port {port}" if port else ""
        elif isinstance(item, dict):
            host = normalize_local_host(item.get("host"))
            port = parse_port_number(item.get("port"))
            label = str(item.get("label") or "").strip()
        else:
            continue

        if not port:
            continue

        key = (host, port)
        if key in seen:
            continue
        seen.add(key)

        normalized.append(
            {
                "label": label or f"{host}:{port}",
                "host": host,
                "port": port,
            }
        )

    if normalized:
        return normalized[:16]
    return copy.deepcopy(DEFAULT_WATCHED_PORTS)

def normalize_ping_host(value: Any) -> str | None:
    host = str(value or "").strip()
    if not host:
        return None

    lowered = host.lower()
    try:
        local_hostnames = {
            "localhost",
            socket.gethostname().strip().lower(),
            socket.getfqdn().strip().lower(),
        }
    except Exception:
        local_hostnames = {"localhost"}

    if lowered in local_hostnames or lowered.endswith(".local"):
        return host

    try:
        address = ipaddress.ip_address(lowered)
    except ValueError:
        return None

    if address.is_loopback or address.is_private or address.is_link_local:
        return address.compressed
    return None

def normalize_ping_targets(value: Any) -> list[dict[str, str]]:
    entries = value if isinstance(value, list) else []
    normalized: list[dict[str, str]] = []
    seen: set[str] = set()

    for item in entries:
        if isinstance(item, str):
            host = normalize_ping_host(item)
            label = str(item).strip()
        elif isinstance(item, dict):
            host = normalize_ping_host(item.get("host"))
            label = str(item.get("label") or item.get("host") or "").strip()
        else:
            continue

        if not host:
            continue

        host_key = host.lower()
        if host_key in seen:
            continue
        seen.add(host_key)
        normalized.append({"label": label or host, "host": host})

    if normalized:
        return normalized[:8]
    return copy.deepcopy(DEFAULT_PING_TARGETS)

def normalize_card_list(value: Any, default_cards: list[str]) -> list[str]:
    if not isinstance(value, list):
        return list(default_cards)

    normalized: list[str] = []
    seen: set[str] = set()
    allowed_cards = set(default_cards)
    for item in value:
        card_id = str(item or "").strip().lower()
        if not card_id or card_id not in allowed_cards or card_id in seen:
            continue
        seen.add(card_id)
        normalized.append(card_id)

    if normalized:
        return normalized
    return list(default_cards)

def normalize_dashboard_cards(value: Any) -> list[str]:
    return normalize_card_list(value, DEFAULT_CONFIG["dashboard"]["cards"])

def normalize_widget_cards(value: Any) -> list[str]:
    return normalize_card_list(value, DEFAULT_CONFIG["widget"]["cards"])

def fan_speed_range(config: dict[str, Any]) -> dict[str, int]:
    fan_config = config.get("fan", {})
    if fan_config.get("allowAdvancedRange"):
        return {"min": GPU_FAN_MIN_SPEED, "max": GPU_FAN_MAX_SPEED}
    return {"min": GPU_FAN_SAFE_MIN_SPEED, "max": GPU_FAN_SAFE_MAX_SPEED}

def normalize_fan_profile(profile: Any, manual_speed: int) -> str:
    if isinstance(profile, str) and profile in {"curve", *FAN_PROFILE_SPEEDS.keys(), "custom"}:
        return profile
    for name, speed in FAN_PROFILE_SPEEDS.items():
        if speed == manual_speed:
            return name
    return "custom"

def fan_profile_label(profile: Any) -> str:
    normalized = str(profile or "custom").strip().lower()
    return FAN_PROFILE_LABELS.get(normalized, normalized.title() or "Custom")

def available_fan_profiles() -> list[dict[str, Any]]:
    return [
        {
            "id": profile_id,
            "label": fan_profile_label(profile_id),
            "speed": speed,
        }
        for profile_id, speed in FAN_PROFILE_SPEEDS.items()
    ]

def sanitize_config(candidate: Any) -> dict[str, Any]:
    merged = merge_dict(default_config(), candidate if isinstance(candidate, dict) else {})

    app_config = merged["app"]
    app_config["theme"] = str(app_config.get("theme") or "calm-dark")
    app_config["layout"] = str(app_config.get("layout") or "adaptive")
    app_config["refreshIntervalMs"] = clamp_int(app_config.get("refreshIntervalMs"), 1000, 30000, REFRESH_SECONDS * 1000)

    dashboard_config = merged["dashboard"]
    dashboard_config["layout"] = str(dashboard_config.get("layout") or "normal").strip().lower()
    if dashboard_config["layout"] not in {"normal", "vertical"}:
        dashboard_config["layout"] = "normal"
    dashboard_config["cards"] = normalize_dashboard_cards(dashboard_config.get("cards"))

    fan_config = merged["fan"]
    fan_config["allowAdvancedRange"] = bool(fan_config.get("allowAdvancedRange"))
    active_range = fan_speed_range(merged)
    fan_config["manualSpeed"] = clamp_int(fan_config.get("manualSpeed"), active_range["min"], active_range["max"], 60)
    fan_config["mode"] = str(fan_config.get("mode") or "curve")
    if fan_config["mode"] not in {"curve", "manual", "auto"}:
        fan_config["mode"] = "curve"
    fan_config["profile"] = normalize_fan_profile(fan_config.get("profile"), fan_config["manualSpeed"])

    widget_config = merged["widget"]
    widget_config["expanded"] = bool(widget_config.get("expanded"))
    widget_config["layout"] = str(widget_config.get("layout") or "normal").strip().lower()
    if widget_config["layout"] not in {"normal", "vertical"}:
        widget_config["layout"] = "normal"
    widget_config["cards"] = normalize_widget_cards(widget_config.get("cards"))

    alerts_config = merged["alerts"]
    for key in ALERT_THRESHOLD_KEYS:
        alerts_config[key] = clamp_int(alerts_config.get(key), 1, 100, int(DEFAULT_CONFIG["alerts"][key]))
    alerts_config["cooldownSeconds"] = clamp_int(
        alerts_config.get("cooldownSeconds"), 0, 3600, DEFAULT_ALERT_COOLDOWN_SECONDS
    )

    alerts_config["gpuTempCritical"] = max(alerts_config["gpuTempWarning"] + 1, alerts_config["gpuTempCritical"])
    alerts_config["cpuTempCritical"] = max(alerts_config["cpuTempWarning"] + 1, alerts_config["cpuTempCritical"])
    alerts_config["memoryCritical"] = max(alerts_config["memoryWarning"] + 1, alerts_config["memoryCritical"])
    alerts_config["diskCritical"] = max(alerts_config["diskWarning"] + 1, alerts_config["diskCritical"])

    developer_config = merged["developer"]
    developer_config["watchedPorts"] = normalize_watched_ports(developer_config.get("watchedPorts"))

    ping_config = merged["ping"]
    ping_config["targets"] = normalize_ping_targets(ping_config.get("targets"))
    ping_config["cacheSeconds"] = clamp_int(ping_config.get("cacheSeconds"), 10, 300, 30)
    ping_config["timeoutSeconds"] = clamp_float(ping_config.get("timeoutSeconds"), 0.2, 5.0, 1.0)

    automation_config = merged["automation"] if isinstance(merged.get("automation"), dict) else {}
    fan_self_heal = automation_config.get("fanCurveSelfHeal") if isinstance(automation_config.get("fanCurveSelfHeal"), dict) else {}
    automation_config["fanCurveSelfHeal"] = {
        "enabled": bool(fan_self_heal.get("enabled", DEFAULT_CONFIG["automation"]["fanCurveSelfHeal"]["enabled"])),
        "cooldownSeconds": clamp_int(
            fan_self_heal.get("cooldownSeconds"),
            AUTOMATION_MIN_COOLDOWN_SECONDS,
            AUTOMATION_MAX_COOLDOWN_SECONDS,
            DEFAULT_CONFIG["automation"]["fanCurveSelfHeal"]["cooldownSeconds"],
        ),
    }
    disk_space_alert = automation_config.get("diskSpaceAlert") if isinstance(automation_config.get("diskSpaceAlert"), dict) else {}
    automation_config["diskSpaceAlert"] = {
        "enabled": bool(disk_space_alert.get("enabled", DEFAULT_CONFIG["automation"]["diskSpaceAlert"]["enabled"])),
        "cooldownSeconds": clamp_int(
            disk_space_alert.get("cooldownSeconds"),
            AUTOMATION_MIN_COOLDOWN_SECONDS,
            AUTOMATION_MAX_COOLDOWN_SECONDS,
            DEFAULT_CONFIG["automation"]["diskSpaceAlert"]["cooldownSeconds"],
        ),
    }
    merged["automation"] = automation_config

    return merged

def save_config(config: dict[str, Any]) -> dict[str, Any]:
    sanitized = sanitize_config(config)
    with CONFIG_LOCK:
        ensure_storage_dirs()
        payload = json.dumps(sanitized, indent=2, sort_keys=True)
        temp_path = CONFIG_PATH.with_suffix(".tmp")
        temp_path.write_text(f"{payload}\n", encoding="utf-8")
        temp_path.replace(CONFIG_PATH)
    return sanitized

def load_config() -> dict[str, Any]:
    with CONFIG_LOCK:
        ensure_storage_dirs()
        raw_config: Any = {}
        if CONFIG_PATH.exists():
            try:
                raw_config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                raw_config = {}

        sanitized = sanitize_config(raw_config)
        if not CONFIG_PATH.exists() or sanitized != raw_config:
            try:
                sanitized = save_config(sanitized)
            except OSError:
                return sanitized
        return sanitized
