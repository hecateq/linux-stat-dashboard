from __future__ import annotations
import os
import re
import subprocess
import threading
import time
from pathlib import Path
from typing import Any

from backend.constants import (
    FAN_CURVE_SERVICE,
    GPU_FAN_SAFE_MIN_SPEED,
    GPU_FAN_SAFE_MAX_SPEED,
    GPU_FAN_MIN_SPEED,
    GPU_FAN_MAX_SPEED,
)
from backend.config import (
    load_config,
    fan_speed_range,
    normalize_fan_profile,
    available_fan_profiles,
    fan_profile_label,
)
from backend.utils import run_command, run_process, systemctl_show, systemctl_user_show


def local_x11_display_candidates(environment: dict[str, str], x11_socket_dir: Path | None = None) -> list[str]:
    socket_dir = x11_socket_dir or Path("/tmp/.X11-unix")
    candidates: list[str] = []
    seen: set[str] = set()

    def add(value: str) -> None:
        display = str(value or "").strip()
        if not display or display in seen:
            return
        if not re.fullmatch(r":\d+(?:\.\d+)?", display):
            return
        seen.add(display)
        candidates.append(display)

    add(str(environment.get("DISPLAY") or ""))

    try:
        for entry in sorted(socket_dir.glob("X*")):
            suffix = entry.name[1:]
            if suffix.isdigit():
                add(f":{suffix}")
    except OSError:
        pass

    add(":0")
    add(":1")
    return candidates


def xauthority_path_candidates(
    environment: dict[str, str], runtime_dir: Path, home_dir: Path
) -> list[Path]:
    candidates: list[Path] = []
    seen: set[str] = set()

    def add(path: Path) -> None:
        try:
            if not path.exists():
                return
        except OSError:
            return
        normalized = str(path)
        if normalized in seen:
            return
        seen.add(normalized)
        candidates.append(path)

    current_xauthority = str(environment.get("XAUTHORITY") or "").strip()
    if current_xauthority:
        add(Path(current_xauthority))

    try:
        for path in sorted(runtime_dir.glob("xauth_*")):
            add(path)
        for path in sorted(runtime_dir.glob(".mutter-Xwaylandauth.*")):
            add(path)
    except OSError:
        pass

    add(home_dir / ".Xauthority")
    return candidates


def nvidia_environment() -> dict[str, str]:
    environment = os.environ.copy()
    fallback_runtime_dir = Path(f"/run/user/{os.getuid()}")
    runtime_dir = Path(environment.get("XDG_RUNTIME_DIR") or fallback_runtime_dir)
    home_dir = Path.home()

    try:
        if not runtime_dir.exists() and fallback_runtime_dir.exists():
            runtime_dir = fallback_runtime_dir
    except OSError:
        runtime_dir = fallback_runtime_dir

    environment["XDG_RUNTIME_DIR"] = str(runtime_dir)
    display_candidates = local_x11_display_candidates(environment)
    current_display = str(environment.get("DISPLAY") or "").strip()
    if current_display not in display_candidates:
        environment["DISPLAY"] = display_candidates[0] if display_candidates else ":0"

    current_wayland_display = str(environment.get("WAYLAND_DISPLAY") or "").strip()
    if current_wayland_display:
        try:
            if not (runtime_dir / current_wayland_display).exists():
                environment.pop("WAYLAND_DISPLAY", None)
        except OSError:
            environment.pop("WAYLAND_DISPLAY", None)

    if not environment.get("WAYLAND_DISPLAY"):
        try:
            wayland_candidates = sorted(runtime_dir.glob("wayland-*"))
        except OSError:
            wayland_candidates = []
        if wayland_candidates:
            environment["WAYLAND_DISPLAY"] = wayland_candidates[0].name

    current_xauthority = str(environment.get("XAUTHORITY") or "").strip()
    if current_xauthority:
        try:
            if not Path(current_xauthority).exists():
                environment.pop("XAUTHORITY", None)
        except OSError:
            environment.pop("XAUTHORITY", None)

    if not environment.get("XAUTHORITY"):
        xauthority_candidates: list[Path] = []
        try:
            xauthority_candidates.extend(sorted(runtime_dir.glob("xauth_*")))
            xauthority_candidates.extend(sorted(runtime_dir.glob(".mutter-Xwaylandauth.*")))
        except OSError:
            pass
        xauthority_candidates.append(home_dir / ".Xauthority")

        for candidate in xauthority_candidates:
            try:
                if candidate.exists():
                    environment["XAUTHORITY"] = str(candidate)
                    break
            except OSError:
                continue

    current_session_bus = str(environment.get("DBUS_SESSION_BUS_ADDRESS") or "").strip()
    if current_session_bus:
        bus_prefix = "unix:path="
        if current_session_bus.startswith(bus_prefix):
            bus_path = Path(current_session_bus[len(bus_prefix):])
            try:
                if not bus_path.exists():
                    environment.pop("DBUS_SESSION_BUS_ADDRESS", None)
            except OSError:
                environment.pop("DBUS_SESSION_BUS_ADDRESS", None)
        else:
            environment.pop("DBUS_SESSION_BUS_ADDRESS", None)

    if not environment.get("DBUS_SESSION_BUS_ADDRESS"):
        session_bus = runtime_dir / "bus"
        try:
            if session_bus.exists():
                environment["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path={session_bus}"
        except OSError:
            pass

    if environment.get("XDG_SESSION_TYPE") not in {"wayland", "x11"}:
        environment["XDG_SESSION_TYPE"] = "wayland" if environment.get("WAYLAND_DISPLAY") else "x11"

    return environment


def nvidia_environment_variants(
    base_environment: dict[str, str], runtime_dir: Path | None = None, home_dir: Path | None = None
) -> list[dict[str, str]]:
    resolved_runtime_dir = runtime_dir or Path(base_environment.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}")
    resolved_home_dir = home_dir or Path.home()
    display_candidates = local_x11_display_candidates(base_environment)
    xauthority_candidates = xauthority_path_candidates(base_environment, resolved_runtime_dir, resolved_home_dir)

    variants: list[dict[str, str]] = []
    seen: set[tuple[str, str, str]] = set()

    def add_variant(environment: dict[str, str]) -> None:
        key = (
            str(environment.get("DISPLAY") or ""),
            str(environment.get("XAUTHORITY") or ""),
            str(environment.get("DBUS_SESSION_BUS_ADDRESS") or ""),
        )
        if key in seen:
            return
        seen.add(key)
        variants.append(environment)

    add_variant(dict(base_environment))

    for display in display_candidates:
        variant = dict(base_environment)
        variant["DISPLAY"] = display
        add_variant(variant)

    for display in display_candidates:
        for xauthority_path in xauthority_candidates:
            variant = dict(base_environment)
            variant["DISPLAY"] = display
            variant["XAUTHORITY"] = str(xauthority_path)
            add_variant(variant)

    return variants


def run_nvidia_settings(arguments: list[str], use_sudo: bool = False) -> subprocess.CompletedProcess[str] | None:
    command = ["nvidia-settings", *arguments]
    if use_sudo:
        command = ["sudo", "-n", *command]

    base_environment = nvidia_environment()
    last_process: subprocess.CompletedProcess[str] | None = None
    for candidate_environment in nvidia_environment_variants(base_environment):
        process = run_process(command, env=candidate_environment)
        if process is None:
            return None
        if process.returncode == 0:
            return process
        last_process = process
    return last_process


def list_nvidia_fan_ids() -> list[int]:
    process = run_nvidia_settings(["-q", "fans"])
    if not process or process.returncode != 0:
        return []

    fan_ids = {int(match) for match in re.findall(r"\[fan:(\d+)\]", process.stdout)}
    return sorted(fan_ids)





def fan_curve_service_state() -> dict[str, Any]:
    state = systemctl_user_show(FAN_CURVE_SERVICE, ["LoadState", "ActiveState", "SubState", "UnitFileState"])
    return {
        "exists": state.get("LoadState") not in {"", "not-found"},
        "active": state.get("ActiveState") == "active",
        "subState": state.get("SubState", "unknown"),
        "unitFileState": state.get("UnitFileState", "unknown"),
    }


def collect_gpu_metrics() -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[str]]:
    import shutil
    nvidia_smi_path = shutil.which("nvidia-smi")
    output = None
    if nvidia_smi_path:
        output = run_command(
            [
                "nvidia-smi",
                "--query-gpu=index,uuid,name,temperature.gpu,utilization.gpu,memory.used,memory.total",
                "--format=csv,noheader,nounits",
            ]
        )
    if not output:
        try:
            from backend.metrics.amd_gpu import collect_amd_gpu_metrics
            amd_gpus, amd_temps, amd_notes = collect_amd_gpu_metrics()
            if amd_gpus:
                return amd_gpus, amd_temps, amd_notes
        except ImportError:
            pass
        return [], [], ["GPU metrics are unavailable (NVIDIA/AMD not detected)."]

    gpus: list[dict[str, Any]] = []
    temperatures: list[dict[str, Any]] = []

    for line in output.splitlines():
        parts = [part.strip() for part in line.split(",")]
        if len(parts) != 7:
            continue

        index, uuid, name, temp, utilization, memory_used, memory_total = parts
        try:
            parsed = {
                "index": int(index),
                "uuid": uuid,
                "name": name,
                "temperature": int(temp),
                "utilization": int(utilization),
                "memoryUsedMiB": int(memory_used),
                "memoryTotalMiB": int(memory_total),
            }
        except ValueError:
            continue

        gpus.append(parsed)
        temperatures.append(
            {
                "chip": name,
                "label": "GPU Core",
                "category": "GPU",
                "value": float(parsed["temperature"]),
            }
        )

    notes = [] if gpus else ["NVIDIA GPU metrics returned no devices."]
    return gpus, temperatures, notes


def parse_nvidia_process_csv(text: str, gpu_lookup: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    processes: list[dict[str, Any]] = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = [part.strip() for part in line.split(",")]
        if len(parts) != 4:
            continue

        gpu_uuid, pid, process_name, used_memory = parts
        used_memory = used_memory.removesuffix(" MiB").strip()
        try:
            pid_value = int(pid)
            used_mib = int(used_memory)
        except ValueError:
            continue

        gpu = gpu_lookup.get(gpu_uuid, {})
        processes.append(
            {
                "gpuUuid": gpu_uuid,
                "gpuName": gpu.get("name", "Unknown GPU"),
                "gpuIndex": gpu.get("index"),
                "pid": pid_value,
                "processName": process_name,
                "usedMemoryMiB": used_mib,
            }
        )

    return sorted(processes, key=lambda item: (-item["usedMemoryMiB"], item["pid"]))


def collect_gpu_process_metrics(gpus: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    if not gpus:
        return [], []

    output = run_command(
        [
            "nvidia-smi",
            "--query-compute-apps=gpu_uuid,pid,process_name,used_gpu_memory",
            "--format=csv,noheader,nounits",
        ]
    )
    if output is None:
        return [], ["Per-process GPU VRAM metrics are unavailable on this system."]

    gpu_lookup = {gpu["uuid"]: gpu for gpu in gpus if gpu.get("uuid")}
    return parse_nvidia_process_csv(output, gpu_lookup), []


def build_gpu_process_summary_by_pid(processes: list[dict[str, Any]]) -> dict[int, dict[str, Any]]:
    summary: dict[int, dict[str, Any]] = {}

    for process in processes:
        pid = process["pid"]
        current = summary.setdefault(
            pid,
            {
                "usedMemoryMiB": 0,
                "gpuNames": [],
            },
        )
        current["usedMemoryMiB"] += int(process.get("usedMemoryMiB", 0) or 0)
        gpu_name = str(process.get("gpuName") or "").strip()
        if gpu_name and gpu_name not in current["gpuNames"]:
            current["gpuNames"].append(gpu_name)

    return {
        pid: {
            "usedMemoryMiB": item["usedMemoryMiB"],
            "gpuName": ", ".join(item["gpuNames"]),
        }
        for pid, item in summary.items()
    }


def collect_gpu_process_summary() -> dict[int, dict[str, Any]]:
    gpu_metrics, _, _ = collect_gpu_metrics()
    gpu_processes, _ = collect_gpu_process_metrics(gpu_metrics)
    return build_gpu_process_summary_by_pid(gpu_processes)


def query_nvidia_fan_control(config: dict[str, Any] | None = None) -> dict[str, Any]:
    config = config or load_config()
    active_range = fan_speed_range(config)
    fan_config = config.get("fan", {})
    configured_profile = normalize_fan_profile(fan_config.get("profile"), fan_config.get("manualSpeed", 60))
    fan_ids = list_nvidia_fan_ids()
    if not fan_ids:
        return {
            "available": False,
            "supported": False,
            "reason": "No NVIDIA fan targets were detected.",
            "fanIds": [],
            "targets": [],
            "writeAllowed": False,
            "readOnly": True,
            "readOnlyReason": "No NVIDIA fan targets were detected.",
            "mode": "unavailable",
            "curveService": fan_curve_service_state(),
            "profile": configured_profile,
            "profileLabel": fan_profile_label(configured_profile),
            "availableProfiles": available_fan_profiles(),
            "manualSpeed": fan_config.get("manualSpeed", 60),
            "safeRange": {"min": GPU_FAN_SAFE_MIN_SPEED, "max": GPU_FAN_SAFE_MAX_SPEED},
            "advancedRange": {"min": GPU_FAN_MIN_SPEED, "max": GPU_FAN_MAX_SPEED},
            "speedRange": active_range,
        }

    control_state_output = run_nvidia_settings(["-q", "GPUFanControlState", "-t"])
    manual_enabled = False
    if control_state_output and control_state_output.returncode == 0:
        manual_enabled = control_state_output.stdout.strip().splitlines()[0] == "1"

    targets: list[dict[str, int]] = []
    for fan_id in fan_ids:
        target_output = run_nvidia_settings(["-q", f"[fan:{fan_id}]/GPUTargetFanSpeed", "-t"])
        if not target_output or target_output.returncode != 0:
            continue

        try:
            speed = int(target_output.stdout.strip().splitlines()[0])
        except (IndexError, ValueError):
            continue

        targets.append({"id": fan_id, "targetSpeed": speed})

    privileged_probe = run_nvidia_settings(["-q", "GPUFanControlState", "-t"], use_sudo=True)
    write_allowed = bool(privileged_probe and privileged_probe.returncode == 0)
    read_only_reason = ""
    if not write_allowed:
        if privileged_probe:
            read_only_reason = (privileged_probe.stderr or privileged_probe.stdout).strip()
        if not read_only_reason:
            read_only_reason = "sudo -n nvidia-settings is not currently allowed for this session."
    curve_state = fan_curve_service_state()

    if curve_state["active"]:
        mode = "curve"
    elif manual_enabled:
        mode = "manual"
    else:
        mode = "auto"

    summary_target = max((item["targetSpeed"] for item in targets), default=None)
    active_profile = "curve" if mode == "curve" else configured_profile

    return {
        "available": True,
        "supported": True,
        "reason": "",
        "fanIds": fan_ids,
        "targets": targets,
        "summaryTarget": summary_target,
        "manualEnabled": manual_enabled,
        "writeAllowed": write_allowed,
        "readOnly": not write_allowed,
        "readOnlyReason": read_only_reason,
        "mode": mode,
        "curveService": curve_state,
        "profile": active_profile,
        "profileLabel": fan_profile_label(active_profile),
        "availableProfiles": available_fan_profiles(),
        "manualSpeed": fan_config.get("manualSpeed", 60),
        "safeRange": {"min": GPU_FAN_SAFE_MIN_SPEED, "max": GPU_FAN_SAFE_MAX_SPEED},
        "advancedRange": {"min": GPU_FAN_MIN_SPEED, "max": GPU_FAN_MAX_SPEED},
        "speedRange": active_range,
    }
