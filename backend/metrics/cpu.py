from __future__ import annotations
from pathlib import Path
import re
import threading
import time
from typing import Any

from backend.constants import TEMPERATURE_TOKENS
from backend.utils import run_json

CPU_LOCK = threading.Lock()
_cpu_snapshot: dict[str, Any] | None = None

def read_proc_stat() -> tuple[dict[str, int], list[dict[str, int]]]:
    totals: dict[str, int] = {}
    per_core: list[dict[str, int]] = []

    try:
        with Path("/proc/stat").open("r", encoding="utf-8") as handle:
            for line in handle:
                if not line.startswith("cpu"):
                    break

                parts = line.split()
                if len(parts) < 8:
                    continue

                values = [int(item) for item in parts[1:]]
                sample = {
                    "idle": values[3] + (values[4] if len(values) > 4 else 0),
                    "total": sum(values),
                }

                if parts[0] == "cpu":
                    totals = sample
                else:
                    per_core.append(sample)
    except OSError:
        pass

    return totals, per_core


def cpu_percent(current: dict[str, int], previous: dict[str, int]) -> float:
    delta_total = current["total"] - previous["total"]
    delta_idle = current["idle"] - previous["idle"]
    if delta_total <= 0:
        return 0.0
    busy = delta_total - delta_idle
    return round(max(0.0, min(100.0, (busy / delta_total) * 100)), 1)

def average_cpu_frequency_mhz() -> float | None:
    cpuinfo_path = Path("/proc/cpuinfo")
    if not cpuinfo_path.exists():
        return None

    frequencies: list[float] = []
    with cpuinfo_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.lower().startswith("cpu mhz"):
                continue
            _, value = line.split(":", 1)
            try:
                frequencies.append(float(value.strip()))
            except ValueError:
                continue

    if not frequencies:
        return None
    return round(sum(frequencies) / len(frequencies), 1)

def read_cpu_governor() -> dict[str, Any]:
    """Read CPU governor information from sysfs."""
    result = {
        "current": None,
        "available": [],
    }
    sys_cpu_path = Path("/sys/devices/system/cpu")
    if not sys_cpu_path.exists():
        return result

    governor_path = sys_cpu_path / "cpu0" / "cpufreq" / "scaling_governor"
    if governor_path.exists():
        try:
            result["current"] = governor_path.read_text(encoding="utf-8").strip()
        except OSError:
            pass

    available_path = sys_cpu_path / "cpu0" / "cpufreq" / "scaling_available_governors"
    if available_path.exists():
        try:
            available_text = available_path.read_text(encoding="utf-8").strip()
            if available_text:
                result["available"] = available_text.split()
        except OSError:
            pass

    return result

def read_cpu_frequency_range() -> dict[str, Any]:
    """Read CPU frequency range (min/max) from sysfs."""
    result = {
        "minMHz": None,
        "maxMHz": None,
    }
    sys_cpu_path = Path("/sys/devices/system/cpu")
    if not sys_cpu_path.exists():
        return result

    min_path = sys_cpu_path / "cpu0" / "cpufreq" / "scaling_min_freq"
    if min_path.exists():
        try:
            min_khz = int(min_path.read_text(encoding="utf-8").strip())
            result["minMHz"] = round(min_khz / 1000, 1)
        except (OSError, ValueError):
            pass

    max_path = sys_cpu_path / "cpu0" / "cpufreq" / "scaling_max_freq"
    if max_path.exists():
        try:
            max_khz = int(max_path.read_text(encoding="utf-8").strip())
            result["maxMHz"] = round(max_khz / 1000, 1)
        except (OSError, ValueError):
            pass

    return result

def collect_cpu_metrics() -> dict[str, Any]:
    global _cpu_snapshot

    overall, per_core = read_proc_stat()
    now = time.time()
    with CPU_LOCK:
        previous = _cpu_snapshot
        _cpu_snapshot = {
            "timestamp": now,
            "overall": overall,
            "perCore": per_core,
        }

    if not previous:
        total_percent = 0.0
        per_core_percent = [0.0 for _ in per_core]
    else:
        total_percent = cpu_percent(overall, previous["overall"])
        per_core_percent = [
            cpu_percent(current, prior)
            for current, prior in zip(per_core, previous["perCore"])
        ]

    avg_freq = average_cpu_frequency_mhz()
    governor = read_cpu_governor()
    freq_range = read_cpu_frequency_range()

    return {
        "totalPercent": total_percent,
        "perCorePercent": per_core_percent,
        "frequencyMHz": avg_freq,
        "sampleAgeSeconds": round(max(0.0, time.time() - now), 3),
        "governor": governor.get("current"),
        "availableGovernors": governor.get("available", []),
        "frequencyRange": freq_range,
    }

def cpu_package_priority(sensor: dict[str, Any]) -> tuple[int, float, str]:
    label = str(sensor.get("label") or "").lower()
    if "package" in label:
        priority = 0
    elif "tdie" in label:
        priority = 1
    elif "tctl" in label:
        priority = 2
    elif "physical id" in label or label.startswith("cpu"):
        priority = 3
    else:
        priority = 9
    return (priority, -float(sensor.get("value") or 0.0), label)

def parse_cpu_core_index(label: str) -> int | None:
    match = re.search(r"\bcore\s*(\d+)\b", label, flags=re.IGNORECASE)
    if not match:
        return None
    try:
        return int(match.group(1))
    except ValueError:
        return None

def build_cpu_thermal_payload(temperatures: list[dict[str, Any]]) -> dict[str, Any]:
    cpu_sensors = [dict(sensor) for sensor in temperatures if sensor.get("category") == "CPU"]
    cpu_sensors.sort(key=lambda item: (-float(item.get("value") or 0.0), str(item.get("label") or "")))
    if not cpu_sensors:
        return {
            "available": False,
            "package": None,
            "cores": [],
            "sensors": [],
            "maxCelsius": None,
            "averageCoreCelsius": None,
        }

    package_sensor = min(cpu_sensors, key=cpu_package_priority)
    core_rows: list[dict[str, Any]] = []
    seen_cores: set[int] = set()
    for sensor in cpu_sensors:
        core_index = parse_cpu_core_index(str(sensor.get("label") or ""))
        if core_index is None or core_index in seen_cores:
            continue
        seen_cores.add(core_index)
        core_rows.append({**sensor, "core": core_index})

    core_rows.sort(key=lambda item: item["core"])
    average_core = None
    if core_rows:
        average_core = round(sum(float(item["value"]) for item in core_rows) / len(core_rows), 1)

    return {
        "available": True,
        "package": package_sensor,
        "cores": core_rows,
        "sensors": cpu_sensors,
        "maxCelsius": round(max(float(sensor["value"]) for sensor in cpu_sensors), 1),
        "averageCoreCelsius": average_core,
    }

def is_temperature_label(chip_name: str, label: str, input_key: str) -> bool:
    lower = f"{chip_name} {label} {input_key}".lower()
    return any(token in lower for token in TEMPERATURE_TOKENS)

def categorize_temperature(chip_name: str, label: str) -> str:
    key = f"{chip_name} {label}".lower()
    if "k10temp" in key or "cpu" in key or "tctl" in key or "tccd" in key:
        return "CPU"
    if "nvme" in key or "composite" in key:
        return "Storage"
    if "nvidia" in key or "gpu" in key:
        return "GPU"
    if "iwlwifi" in key:
        return "Wi-Fi"
    if "jc42" in key or "dimm" in key:
        return "Memory"
    return "Motherboard"

def collect_sensor_metrics() -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[str]]:
    raw = run_json(["sensors", "-j"])
    if not raw:
        return [], [], ["lm-sensors JSON output is unavailable."]

    temperatures: list[dict[str, Any]] = []
    fans: list[dict[str, Any]] = []
    notes: list[str] = []

    for chip_name, sections in raw.items():
        if not isinstance(sections, dict):
            continue

        for label, payload in sections.items():
            if label == "Adapter" or not isinstance(payload, dict):
                continue

            first_input_key = next((key for key in payload if key.endswith("_input")), None)
            if not first_input_key:
                continue

            value = payload.get(first_input_key)
            if not isinstance(value, (float, int)):
                continue

            if label.lower().startswith("fan"):
                if value > 0:
                    fans.append(
                        {
                            "chip": chip_name,
                            "label": label,
                            "rpm": int(value),
                        }
                    )
                continue

            if not is_temperature_label(chip_name, label, first_input_key):
                continue

            numeric_value = float(value)
            if not 0.5 <= numeric_value <= 120:
                continue

            temperatures.append(
                {
                    "chip": chip_name,
                    "label": label,
                    "category": categorize_temperature(chip_name, label),
                    "value": round(numeric_value, 1),
                }
            )

    if not temperatures:
        notes.append("No valid temperature sensors were found.")

    return temperatures, fans, notes
