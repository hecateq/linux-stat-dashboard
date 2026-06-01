from __future__ import annotations
from pathlib import Path
from typing import Any

from backend.constants import PROC_ROOT, TOP_PROCESS_COUNT
from backend.utils import run_command

def read_proc_meminfo() -> dict[str, int]:
    info: dict[str, int] = {}
    with Path("/proc/meminfo").open("r", encoding="utf-8") as handle:
        for line in handle:
            key, value = line.split(":", 1)
            number = value.strip().split()[0]
            info[key] = int(number) * 1024
    return info

def parse_proc_status_text(text: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for line in text.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        fields[key.strip()] = value.strip()
    return fields

def parse_kib_field(value: str | None) -> int:
    if not value:
        return 0
    number = value.split()[0]
    try:
        return int(number) * 1024
    except ValueError:
        return 0

def collect_memory_metrics() -> dict[str, Any]:
    info = read_proc_meminfo()
    total = info.get("MemTotal", 0)
    available = info.get("MemAvailable", 0)
    used = max(total - available, 0)
    cached = info.get("Cached", 0) + info.get("Buffers", 0) + info.get("SReclaimable", 0)
    shared = info.get("Shmem", 0)

    swap_total = info.get("SwapTotal", 0)
    swap_free = info.get("SwapFree", 0)
    swap_used = max(swap_total - swap_free, 0)

    return {
        "ram": {
            "total": total,
            "used": used,
            "available": available,
            "cached": cached,
            "shared": shared,
            "percent": round((used / total) * 100, 1) if total else 0,
        },
        "swap": {
            "total": swap_total,
            "used": swap_used,
            "free": swap_free,
            "percent": round((swap_used / swap_total) * 100, 1) if swap_total else 0,
        },
    }

def collect_process_swap_metrics(proc_root: Path = PROC_ROOT, limit: int | None = TOP_PROCESS_COUNT) -> list[dict[str, Any]]:
    processes: list[dict[str, Any]] = []

    try:
        entries = list(proc_root.iterdir())
    except OSError:
        return []

    for entry in entries:
        if not entry.is_dir() or not entry.name.isdigit():
            continue

        status_path = entry / "status"
        try:
            fields = parse_proc_status_text(status_path.read_text(encoding="utf-8"))
        except OSError:
            continue

        swap_bytes = parse_kib_field(fields.get("VmSwap"))
        if swap_bytes <= 0:
            continue

        processes.append(
            {
                "pid": int(entry.name),
                "command": fields.get("Name") or "unknown",
                "swap": swap_bytes,
                "rss": parse_kib_field(fields.get("VmRSS")),
            }
        )

    processes.sort(key=lambda item: (-item["swap"], -item["rss"], item["pid"]))
    if limit is None:
        return processes
    return processes[:limit]


def collect_top_processes(
    swap_by_pid: dict[int, int] | None = None,
    gpu_by_pid: dict[int, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    output = run_command(["ps", "-eo", "pid,comm,%cpu,%mem,rss", "--sort=-rss"])
    if not output:
        return []

    swap_by_pid = swap_by_pid or {}
    gpu_by_pid = gpu_by_pid or {}
    processes: list[dict[str, Any]] = []
    for line in output.splitlines()[1 : TOP_PROCESS_COUNT + 1]:
        columns = line.split(None, 4)
        if len(columns) != 5:
            continue

        pid, command, cpu_percent, percent, rss_kb = columns
        try:
            pid_value = int(pid)
            gpu_process = gpu_by_pid.get(pid_value, {})
            processes.append(
                {
                    "pid": pid_value,
                    "command": command,
                    "cpuPercent": float(cpu_percent),
                    "percent": float(percent),
                    "rss": int(rss_kb) * 1024,
                    "swap": swap_by_pid.get(pid_value, 0),
                    "gpuMemoryMiB": gpu_process.get("usedMemoryMiB", 0),
                    "gpuName": gpu_process.get("gpuName", ""),
                }
            )
        except ValueError:
            continue

    return processes
