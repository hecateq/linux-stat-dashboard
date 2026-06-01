from __future__ import annotations
import json
import re
import shutil
import threading
import time
from pathlib import Path
from typing import Any

from backend.constants import PROC_ROOT, DISK_SECTOR_BYTES
from backend.utils import run_command, run_json, run_process

DISK_IO_LOCK = threading.Lock()
_disk_io_snapshot: dict[str, Any] | None = None

# Storage health cache for expensive health probes
_storage_health_cache: dict[str, dict[str, Any]] = {}
_storage_health_cache_time: int = 0
STORAGE_HEALTH_CACHE_TTL_SECONDS = 300  # 5 minutes


def load_mount_models() -> dict[str, dict[str, str]]:
    lsblk = run_json(["lsblk", "-J", "-b", "-o", "NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS,MODEL"])
    if not lsblk:
        return {}

    mapping: dict[str, dict[str, str]] = {}

    def visit(device: dict[str, Any], parent_model: str | None = None) -> None:
        current_model = (device.get("model") or parent_model or "").strip()
        name = device.get("name", "")
        mountpoints = device.get("mountpoints") or []
        for mountpoint in mountpoints:
            if mountpoint:
                mapping[mountpoint] = {
                    "device": f"/dev/{name}" if name else "",
                    "model": current_model,
                    "fstype": str(device.get("fstype") or ""),
                }

        for child in device.get("children") or []:
            if isinstance(child, dict):
                visit(child, current_model)

    for device in lsblk.get("blockdevices", []):
        if isinstance(device, dict):
            visit(device)

    return mapping


def load_disk_device_models() -> dict[str, dict[str, str]]:
    lsblk = run_json(["lsblk", "-J", "-b", "-o", "NAME,TYPE,MODEL"])
    if not lsblk:
        return {}

    devices: dict[str, dict[str, str]] = {}
    for device in lsblk.get("blockdevices", []):
        if not isinstance(device, dict):
            continue
        if device.get("type") != "disk":
            continue
        name = str(device.get("name") or "").strip()
        if not name:
            continue
        devices[name] = {
            "model": str(device.get("model") or "").strip(),
        }
    return devices


def should_show_mount(filesystem: str, mountpoint: str) -> bool:
    if not filesystem.startswith("/dev/"):
        return False

    if mountpoint in {"/", "/boot/efi"}:
        return True

    if mountpoint.startswith("/run/media/"):
        return True

    return False


def collect_disk_metrics() -> list[dict[str, Any]]:
    output = run_command(["df", "-P", "-B1"])
    if not output:
        return []

    mount_models = load_mount_models()
    disks: list[dict[str, Any]] = []

    for line in output.splitlines()[1:]:
        columns = line.split(None, 5)
        if len(columns) != 6:
            continue

        filesystem, size, used, available, percent, mountpoint = columns
        if not should_show_mount(filesystem, mountpoint):
            continue

        details = mount_models.get(mountpoint, {})
        disks.append(
            {
                "filesystem": filesystem,
                "mountpoint": mountpoint,
                "size": int(size),
                "used": int(used),
                "available": int(available),
                "percent": int(percent.rstrip("%")),
                "model": details.get("model", ""),
                "fstype": details.get("fstype", ""),
                "device": details.get("device", ""),
            }
        )

    return disks


def is_whole_disk_device(name: str) -> bool:
    if name.startswith(("loop", "ram", "zram", "dm-", "md")):
        return False
    return bool(
        re.fullmatch(r"sd[a-z]+", name)
        or re.fullmatch(r"hd[a-z]+", name)
        or re.fullmatch(r"vd[a-z]+", name)
        or re.fullmatch(r"xvd[a-z]+", name)
        or re.fullmatch(r"nvme\d+n\d+", name)
        or re.fullmatch(r"mmcblk\d+", name)
    )


def normalize_partition_to_whole_disk(device_name: str) -> str:
    """
    Normalize a partition device name to its parent whole-disk device.

    Examples:
        nvme1n1p2 -> nvme1n1
        sda2 -> sda
        mmcblk0p1 -> mmcblk0

    Returns the normalized whole-disk device name, or the original if not a partition.
    """
    if not device_name:
        return device_name

    # Strip /dev/ prefix if present
    name = device_name.lstrip("/dev/")

    # NVMe partitions: nvmeXn1pY -> nvmeXn1
    nvme_match = re.match(r"^(nvme\d+n\d+)p\d+$", name)
    if nvme_match:
        return nvme_match.group(1)

    # SATA/SAS/virtblk: sdXY, vdXY, xvdXY -> sdX, vdX, xvdX
    # Pattern: sda2 -> sda, sdb1 -> sdb
    sd_match = re.match(r"^(sd[a-z]+)\d+$", name)
    if sd_match:
        return sd_match.group(1)

    # MMC partitions: mmcblkXpY -> mmcblkX
    mmc_match = re.match(r"^(mmcblk\d+)p\d+$", name)
    if mmc_match:
        return mmc_match.group(1)

    # Already a whole disk or unknown - return as-is
    return name


def parse_diskstats_text(text: str) -> dict[str, dict[str, int]]:
    devices: dict[str, dict[str, int]] = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) < 14:
            continue

        name = parts[2]
        if not is_whole_disk_device(name):
            continue

        try:
            devices[name] = {
                "readsCompleted": int(parts[3]),
                "readSectors": int(parts[5]),
                "writesCompleted": int(parts[7]),
                "writtenSectors": int(parts[9]),
                "ioTimeMs": int(parts[12]),
            }
        except ValueError:
            continue
    return devices


def read_diskstats(proc_root: Path = PROC_ROOT) -> dict[str, dict[str, int]]:
    path = proc_root / "diskstats"
    if not path.exists():
        return {}
    try:
        return parse_diskstats_text(path.read_text(encoding="utf-8"))
    except OSError:
        return {}


def build_disk_io_metrics(
    current: dict[str, dict[str, int]],
    previous: dict[str, dict[str, int]] | None,
    elapsed: float,
    device_models: dict[str, dict[str, str]] | None = None,
) -> list[dict[str, Any]]:
    device_models = device_models or {}
    rows: list[dict[str, Any]] = []

    for name, counters in sorted(current.items()):
        prior = previous.get(name) if previous else None
        if prior and elapsed > 0:
            read_rate = max(0.0, ((counters["readSectors"] - prior["readSectors"]) * DISK_SECTOR_BYTES) / elapsed)
            write_rate = max(0.0, ((counters["writtenSectors"] - prior["writtenSectors"]) * DISK_SECTOR_BYTES) / elapsed)
            busy_percent = max(0.0, min(100.0, (counters["ioTimeMs"] - prior["ioTimeMs"]) / (elapsed * 10)))
        else:
            read_rate = 0.0
            write_rate = 0.0
            busy_percent = 0.0

        rows.append(
            {
                "name": name,
                "model": device_models.get(name, {}).get("model", ""),
                "readBytesPerSecond": round(read_rate, 1),
                "writeBytesPerSecond": round(write_rate, 1),
                "readsCompleted": counters["readsCompleted"],
                "writesCompleted": counters["writesCompleted"],
                "busyPercent": round(busy_percent, 1),
                "active": read_rate > 1 or write_rate > 1,
            }
        )

    return rows


def collect_disk_io_metrics() -> list[dict[str, Any]]:
    global _disk_io_snapshot

    snapshot = read_diskstats()
    now = time.time()
    with DISK_IO_LOCK:
        previous = _disk_io_snapshot
        _disk_io_snapshot = {
            "timestamp": now,
            "devices": snapshot,
        }

    previous_map = previous["devices"] if previous else None
    elapsed = max(now - previous["timestamp"], 0.001) if previous else 0.0
    return build_disk_io_metrics(snapshot, previous_map, elapsed, load_disk_device_models())


def read_storage_health(device_name: str) -> dict[str, Any]:
    """Read SMART/health information for any disk type using JSON smartctl.

    Parses JSON output even when smartctl returns non-zero exit code (e.g., permission denied).
    Includes a 'reason' field to surface meaningful context for both available and unavailable cases.
    """
    result = {
        "available": False,
        "health": "unknown",
        "temperature": None,
        "percentageUsed": None,
        "criticalWarning": 0,
        "reason": "",
    }

    device_path = Path(f"/dev/{device_name}")
    if not device_path.exists():
        result["reason"] = "Device not found"
        return result

    smartctl_path = shutil.which("smartctl")
    if not smartctl_path:
        result["reason"] = "smartctl tool unavailable"
        return result

    process = run_process([smartctl_path, "-j", "-H", "-l", "health", f"/dev/{device_name}"])
    if not process:
        result["reason"] = "Failed to execute smartctl"
        return result

    # Parse JSON output even if exit code is non-zero (e.g., permission denied but JSON is returned)
    stdout = process.stdout or ""
    if not stdout.strip():
        result["reason"] = "No output from smartctl"
        return result

    try:
        data = json.loads(stdout)
    except (json.JSONDecodeError, ValueError):
        result["reason"] = "Failed to parse smartctl JSON output"
        return result

    if not isinstance(data, dict):
        result["reason"] = "Invalid smartctl JSON structure"
        return result

    # Check for permission denied or access errors in the JSON response
    error_msg = data.get("error", {})
    if isinstance(error_msg, dict):
        error_string = str(error_msg.get("string", "")).lower()
        if "permission" in error_string or "denied" in error_string:
            result["reason"] = "Permission denied - root access required for SMART data"
            return result
        if "failed" in error_string or "error" in error_string:
            result["reason"] = f"SMART access error: {error_msg.get('string', 'Unknown error')}"
            return result

    smart_cap = data.get("smart_capability", {})
    if smart_cap == "Unkown":
        result["reason"] = "SMART capability unknown for this device"
        return result

    power_on_hours = data.get("power_on_hours", {})
    if isinstance(power_on_hours, dict):
        power_on_hours = power_on_hours.get("value")

    nvme_smart = data.get("nvme_smart_health", {})
    if isinstance(nvme_smart, dict):
        result["available"] = True
        result["reason"] = "NVMe SMART data available"

        critical_warning = nvme_smart.get("critical_warning")
        if isinstance(critical_warning, (int, float)):
            result["criticalWarning"] = int(critical_warning)

        temperature = nvme_smart.get("temperature")
        if isinstance(temperature, (int, float)):
            result["temperature"] = int(temperature)

        percentage_used = nvme_smart.get("percentage_used")
        if isinstance(percentage_used, (int, float)):
            result["percentageUsed"] = int(percentage_used)

        power_on_hours_val = nvme_smart.get("power_on_hours")
        if isinstance(power_on_hours_val, (int, float)):
            result["powerOnHours"] = int(power_on_hours_val)

    else:
        ata_smart = data.get("ata_smart_data", {})
        if isinstance(ata_smart, dict):
            result["available"] = True
            result["reason"] = "ATA SMART data available"

    overall = data.get("smart_status", {})
    if isinstance(overall, dict):
        passed = overall.get("passed")
        if passed is True:
            result["health"] = "healthy"
        elif passed is False:
            result["health"] = "failed"

    if not result["available"]:
        health_str = data.get("health_status") or data.get("smart_status", {}).get("string", "")
        if "OK" in health_str or "PASSED" in health_str:
            result["available"] = True
            result["health"] = "healthy"
            result["reason"] = "Device health OK"
        elif "FAILED" in health_str:
            result["available"] = True
            result["health"] = "failed"
            result["reason"] = "Device health check failed"

    # If still unavailable but we got JSON, provide a generic reason
    if not result["available"]:
        result["reason"] = "SMART data not available for this device"

    return result


def enrich_disk_with_health(disk: dict[str, Any]) -> dict[str, Any]:
    """Add health information to a disk entry."""
    enriched = dict(disk)

    device = disk.get("device", "")
    if not device:
        enriched["health"] = {"available": False, "status": "unknown", "reason": "No device specified"}
        return enriched

    device_name = device.lstrip("/dev/")

    whole_disk_name = normalize_partition_to_whole_disk(device_name)

    global _storage_health_cache, _storage_health_cache_time
    now = int(time.time())

    if whole_disk_name in _storage_health_cache:
        cached = _storage_health_cache[whole_disk_name]
        cached_time = cached.get("_cachedAt", 0)
        if now - cached_time < STORAGE_HEALTH_CACHE_TTL_SECONDS:
            enriched["health"] = cached
            return enriched

    health = read_storage_health(whole_disk_name)

    if not health.get("available"):
        health = {"available": False, "status": "unavailable", "reason": health.get("reason", "SMART data unavailable")}

    health["_cachedAt"] = now
    _storage_health_cache[whole_disk_name] = health

    enriched["health"] = health
    return enriched
