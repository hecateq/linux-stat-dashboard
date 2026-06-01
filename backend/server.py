from __future__ import annotations
import argparse
import copy
import errno
import functools
import http
import ipaddress
import json
import os
import pwd
import socket
import sys
import threading
import time
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from backend.constants import *
from backend.utils import *
from backend.config import *
from backend.metrics.cpu import *
from backend.metrics.memory import *
from backend.metrics.disk import *
from backend.metrics.network import *
from backend.metrics.network import _ping_cache
from backend.metrics.gpu import *
from backend.metrics.host import *
from backend.metrics.host import _host_overview_cache
from backend.automation import *
from backend.automation import (
    _alert_history,
    _alert_state,
    _alert_emission_state,
    _runtime_alerts,
    _metric_history_samples,
    _heartbeat_state,
    _automation_rules_state,
)

def parse_proc_uid(value: str | None) -> int | None:
    if not value:
        return None
    token = str(value).split()[0]
    try:
        return int(token)
    except ValueError:
        return None

def username_for_uid(uid: int | None) -> str:
    if uid is None:
        return "unknown"
    try:
        return pwd.getpwuid(uid).pw_name
    except KeyError:
        return str(uid)

def read_proc_link(path: Path) -> str:
    try:
        return os.readlink(path)
    except OSError:
        return ""

def read_process_cmdline(process_dir: Path, fallback: str) -> str:
    try:
        raw = (process_dir / "cmdline").read_bytes()
    except OSError:
        return fallback

    parts = [part for part in raw.decode("utf-8", errors="replace").split("\x00") if part]
    return " ".join(parts) if parts else fallback

def build_process_safety_record(pid: int, process_name: str, owner_uid: int | None, current_uid: int | None = None) -> dict[str, Any]:
    current_uid = os.getuid() if current_uid is None else int(current_uid)
    normalized_name = normalize_process_name(process_name)
    reasons: list[str] = []

    if pid <= 1:
        reasons.append("core system PID is protected")
    if owner_uid is None:
        reasons.append("process owner could not be verified")
    elif owner_uid == 0:
        reasons.append("root-owned system process is protected")
    elif owner_uid != current_uid:
        reasons.append("process is not owned by the current dashboard user")

    if normalized_name in PROTECTED_PROCESS_NAMES:
        reasons.append(f"protected process name: {process_name}")

    return {
        "allowed": not reasons,
        "currentUid": current_uid,
        "ownerUid": owner_uid,
        "ownerMatchesCurrentUser": owner_uid == current_uid if owner_uid is not None else False,
        "protectedName": normalized_name in PROTECTED_PROCESS_NAMES,
        "reasons": reasons,
        "summary": "Eligible for a local priority decrease only." if not reasons else "; ".join(reasons),
    }

def collect_gpu_process_summary() -> dict[int, dict[str, Any]]:
    gpu_metrics, _, _ = collect_gpu_metrics()
    gpu_processes, _ = collect_gpu_process_metrics(gpu_metrics)
    return build_gpu_process_summary_by_pid(gpu_processes)

def collect_process_detail(
    pid: int,
    gpu_by_pid: dict[int, dict[str, Any]] | None = None,
    proc_root: Path = PROC_ROOT,
    current_uid: int | None = None,
) -> dict[str, Any]:
    try:
        pid_value = int(pid)
    except (TypeError, ValueError) as exc:
        raise ValueError("PID must be a positive integer.") from exc

    if pid_value <= 0:
        raise ValueError("PID must be a positive integer.")

    process_dir = proc_root / str(pid_value)
    if not process_dir.is_dir():
        raise ValueError(f"Process {pid_value} is no longer available.")

    try:
        fields = parse_proc_status_text((process_dir / "status").read_text(encoding="utf-8"))
    except OSError as exc:
        raise ValueError(f"Process {pid_value} could not be inspected: {exc.strerror or exc}.") from exc

    if not fields:
        raise ValueError(f"Process {pid_value} did not expose a readable status block.")

    owner_uid = parse_proc_uid(fields.get("Uid"))
    command = fields.get("Name") or "unknown"
    command_line = read_process_cmdline(process_dir, command)
    gpu_process = (gpu_by_pid or {}).get(pid_value, {})
    try:
        nice_value = os.getpriority(os.PRIO_PROCESS, pid_value)
    except OSError:
        nice_value = None

    safety = build_process_safety_record(pid_value, command, owner_uid, current_uid=current_uid)
    next_nice = min(19, (nice_value if isinstance(nice_value, int) else 19) + DEFAULT_NICE_INCREASE)

    return {
        "pid": pid_value,
        "command": command,
        "commandLine": command_line,
        "state": fields.get("State", "unknown"),
        "owner": username_for_uid(owner_uid),
        "ownerUid": owner_uid,
        "parentPid": clamp_int(fields.get("PPid"), 0, 2**31 - 1, 0),
        "threads": clamp_int(fields.get("Threads"), 0, 2**31 - 1, 0),
        "rss": parse_kib_field(fields.get("VmRSS")),
        "swap": parse_kib_field(fields.get("VmSwap")),
        "virtualMemory": parse_kib_field(fields.get("VmSize")),
        "nice": nice_value,
        "cwd": read_proc_link(process_dir / "cwd"),
        "exe": read_proc_link(process_dir / "exe"),
        "gpuMemoryMiB": int(gpu_process.get("usedMemoryMiB", 0) or 0),
        "gpuName": str(gpu_process.get("gpuName") or ""),
        "safety": safety,
        "safeAction": {
            "action": SAFE_PROCESS_ACTION,
            "label": f"Lower priority (+{DEFAULT_NICE_INCREASE} nice)",
            "allowed": safety["allowed"] and isinstance(nice_value, int) and nice_value < 19,
            "increaseBy": DEFAULT_NICE_INCREASE,
            "currentNice": nice_value,
            "nextNice": next_nice,
            "maxNice": 19,
            "summary": "Only lowers scheduling priority by increasing nice. Never raises priority, never kills the process."
            if safety["allowed"]
            else safety["summary"],
        },
    }

def validate_process_priority_action(payload: dict[str, Any]) -> tuple[int, int]:
    action = str(payload.get("action") or "").strip().lower()
    if action != SAFE_PROCESS_ACTION:
        raise ValueError(f"Only the safe '{SAFE_PROCESS_ACTION}' action is available in this wave.")

    try:
        pid = int(payload.get("pid"))
    except (TypeError, ValueError) as exc:
        raise ValueError("Process action requires a valid numeric PID.") from exc

    if pid <= 0:
        raise ValueError("Process action requires a valid numeric PID.")

    try:
        increase_by = int(payload.get("increaseBy", DEFAULT_NICE_INCREASE))
    except (TypeError, ValueError) as exc:
        raise ValueError("Priority decrease amount must be a whole number.") from exc

    if increase_by < 1 or increase_by > MAX_NICE_INCREASE:
        raise ValueError(f"Priority decrease amount must be between 1 and {MAX_NICE_INCREASE} nice levels.")

    return pid, increase_by

def handle_process_priority_action(
    payload: dict[str, Any],
    proc_root: Path = PROC_ROOT,
    current_uid: int | None = None,
) -> tuple[bool, HTTPStatus, dict[str, Any]]:
    try:
        pid, increase_by = validate_process_priority_action(payload)
    except ValueError as exc:
        return False, HTTPStatus.BAD_REQUEST, {"ok": False, "message": str(exc)}

    gpu_by_pid = collect_gpu_process_summary()
    try:
        process = collect_process_detail(pid, gpu_by_pid=gpu_by_pid, proc_root=proc_root, current_uid=current_uid)
    except ValueError as exc:
        return False, HTTPStatus.NOT_FOUND, {"ok": False, "message": str(exc)}

    safety = process["safety"]
    if not safety["allowed"]:
        message = f"Safe intervention blocked for PID {pid}: {safety['summary']}."
        append_audit_log(
            "user",
            "process_priority_adjust",
            "blocked",
            message,
            {"pid": pid, "action": SAFE_PROCESS_ACTION, "reasons": safety["reasons"]},
        )
        return False, HTTPStatus.FORBIDDEN, {"ok": False, "message": message, "process": process}

    current_nice = process.get("nice")
    if not isinstance(current_nice, int):
        message = f"Process {pid} does not expose a writable nice value."
        append_audit_log("user", "process_priority_adjust", "failure", message, {"pid": pid, "action": SAFE_PROCESS_ACTION})
        return False, HTTPStatus.CONFLICT, {"ok": False, "message": message, "process": process}

    target_nice = min(19, current_nice + increase_by)
    if target_nice <= current_nice:
        message = f"Process {pid} is already at the lowest supported priority (nice {current_nice})."
        append_audit_log(
            "user",
            "process_priority_adjust",
            "noop",
            message,
            {"pid": pid, "action": SAFE_PROCESS_ACTION, "nice": current_nice},
        )
        return False, HTTPStatus.CONFLICT, {"ok": False, "message": message, "process": process}

    try:
        os.setpriority(os.PRIO_PROCESS, pid, target_nice)
    except ProcessLookupError:
        message = f"Process {pid} exited before the safe priority change could be applied."
        append_audit_log("user", "process_priority_adjust", "failure", message, {"pid": pid, "action": SAFE_PROCESS_ACTION})
        record_runtime_alert(
            "process_safe_action_failure",
            "warning",
            message,
            recovery_message="Safe process intervention path recovered.",
        )
        return False, HTTPStatus.NOT_FOUND, {"ok": False, "message": message}
    except PermissionError:
        message = f"Permission denied while lowering priority for PID {pid}."
        append_audit_log("user", "process_priority_adjust", "failure", message, {"pid": pid, "action": SAFE_PROCESS_ACTION})
        record_runtime_alert(
            "process_safe_action_failure",
            "warning",
            message,
            recovery_message="Safe process intervention path recovered.",
        )
        return False, HTTPStatus.FORBIDDEN, {"ok": False, "message": message, "process": process}
    except OSError as exc:
        message = f"Unable to lower priority for PID {pid}: {exc.strerror or exc}."
        append_audit_log("user", "process_priority_adjust", "failure", message, {"pid": pid, "action": SAFE_PROCESS_ACTION})
        record_runtime_alert(
            "process_safe_action_failure",
            "warning",
            message,
            recovery_message="Safe process intervention path recovered.",
        )
        return False, HTTPStatus.BAD_REQUEST, {"ok": False, "message": message, "process": process}

    clear_runtime_alert("process_safe_action_failure", "Safe process intervention path recovered.")
    updated_process = collect_process_detail(pid, gpu_by_pid=gpu_by_pid, proc_root=proc_root, current_uid=current_uid)
    message = (
        f"Lowered scheduling priority for {updated_process['command']} (PID {pid}) from nice {current_nice} "
        f"to {updated_process.get('nice', target_nice)}. This is a local-only safe intervention."
    )
    append_audit_log(
        "user",
        "process_priority_adjust",
        "success",
        message,
        {"pid": pid, "action": SAFE_PROCESS_ACTION, "fromNice": current_nice, "toNice": updated_process.get("nice", target_nice)},
    )
    return True, HTTPStatus.OK, {"ok": True, "message": message, "process": updated_process}

def health_status_from_score(score: int) -> str:
    if score >= 85:
        return "excellent"
    if score >= 75:
        return "good"
    if score >= 55:
        return "warning"
    return "critical"

def build_system_health(
    overview: dict[str, Any],
    cpu: dict[str, Any],
    memory: dict[str, Any],
    disks: list[dict[str, Any]],
    cpu_thermal: dict[str, Any],
    alert_records: list[dict[str, Any]],
    fan_control: dict[str, Any],
    ping: dict[str, Any],
) -> dict[str, Any]:
    score = 100
    factors: list[dict[str, Any]] = []

    def apply_factor(key: str, label: str, impact: int, status: str, detail: str) -> None:
        nonlocal score
        if impact < 0:
            score = max(0, score + impact)
        factors.append(
            {
                "key": key,
                "label": label,
                "impact": impact,
                "status": status,
                "detail": detail,
            }
        )

    critical_alerts = [record for record in alert_records if record.get("severity") == "critical"]
    warning_alerts = [record for record in alert_records if record.get("severity") == "warning"]
    if critical_alerts:
        impact = -min(45, 18 * len(critical_alerts))
        apply_factor("critical_alerts", "Critical alerts", impact, "critical", critical_alerts[0]["message"])
    elif warning_alerts:
        impact = -min(24, 8 * len(warning_alerts))
        apply_factor("warning_alerts", "Warnings", impact, "warning", warning_alerts[0]["message"])
    else:
        apply_factor("alerts_clear", "Alerts", 0, "ok", "No active warning or critical alerts.")

    cpu_total = float(cpu.get("totalPercent") or 0.0)
    if cpu_total >= 95:
        apply_factor("cpu_load", "CPU load", -10, "warning", f"CPU activity is {cpu_total:.1f}%.")
    else:
        apply_factor("cpu_load", "CPU load", 0, "ok", f"CPU activity is {cpu_total:.1f}%.")

    ram_percent = float(memory.get("ram", {}).get("percent") or 0.0)
    if ram_percent >= 92:
        apply_factor("ram_pressure", "RAM pressure", -8, "warning", f"RAM usage is {ram_percent:.1f}%.")
    else:
        apply_factor("ram_pressure", "RAM pressure", 0, "ok", f"RAM usage is {ram_percent:.1f}%.")

    hottest_disk = max(disks, key=lambda item: float(item.get("percent") or 0.0), default=None)
    if hottest_disk and float(hottest_disk.get("percent") or 0.0) >= 95:
        apply_factor(
            "disk_pressure",
            "Disk pressure",
            -10,
            "critical",
            f"Disk {hottest_disk['mountpoint']} is {hottest_disk['percent']}% full.",
        )
    elif hottest_disk and float(hottest_disk.get("percent") or 0.0) >= 85:
        apply_factor(
            "disk_pressure",
            "Disk pressure",
            -5,
            "warning",
            f"Disk {hottest_disk['mountpoint']} is {hottest_disk['percent']}% full.",
        )
    else:
        apply_factor("disk_pressure", "Disk pressure", 0, "ok", "Disk usage is within the configured comfort range.")

    package_sensor = cpu_thermal.get("package") if isinstance(cpu_thermal, dict) else None
    if package_sensor and float(package_sensor.get("value") or 0.0) >= 90:
        apply_factor(
            "cpu_thermal",
            "CPU thermal",
            -12,
            "critical",
            f"{package_sensor['label']} is {float(package_sensor['value']):.1f}°C.",
        )
    elif package_sensor and float(package_sensor.get("value") or 0.0) >= 80:
        apply_factor(
            "cpu_thermal",
            "CPU thermal",
            -6,
            "warning",
            f"{package_sensor['label']} is {float(package_sensor['value']):.1f}°C.",
        )
    elif package_sensor:
        apply_factor(
            "cpu_thermal",
            "CPU thermal",
            0,
            "ok",
            f"{package_sensor['label']} is {float(package_sensor['value']):.1f}°C.",
        )
    else:
        apply_factor("cpu_thermal", "CPU thermal", 0, "unknown", "No CPU thermal detail is currently available.")

    curve_service = fan_control.get("curveService") if isinstance(fan_control, dict) else {}
    if fan_control.get("available") and fan_control.get("mode") == "curve" and curve_service.get("exists") and not curve_service.get("active"):
        apply_factor("fan_state", "Fan state", -8, "warning", "Curve mode is selected but the curve service is not active.")
    elif fan_control.get("available") and fan_control.get("readOnly"):
        apply_factor("fan_state", "Fan state", 0, "ok", "Fan telemetry is available in read-only mode.")
    elif fan_control.get("available"):
        apply_factor("fan_state", "Fan state", 0, "ok", "Fan control telemetry is healthy.")
    else:
        apply_factor("fan_state", "Fan state", 0, "unknown", fan_control.get("reason") or "GPU fan control is unavailable on this host.")

    ping_summary = ping.get("summary", {}) if isinstance(ping, dict) else {}
    if not ping.get("available"):
        apply_factor("ping", "Ping monitor", 0, "unknown", "ping command is unavailable, so reachability probes are skipped.")
    elif int(ping_summary.get("unreachable") or 0) > 0:
        impact = -12 if int(ping_summary.get("reachable") or 0) == 0 else -6
        apply_factor(
            "ping",
            "Ping monitor",
            impact,
            "warning" if impact == -6 else "critical",
            f"{ping_summary.get('reachable', 0)}/{ping_summary.get('count', 0)} ping targets are responding.",
        )
    else:
        apply_factor(
            "ping",
            "Ping monitor",
            0,
            "ok",
            f"{ping_summary.get('reachable', 0)}/{ping_summary.get('count', 0)} ping targets are responding.",
        )

    load_average = overview.get("loadAverage") if isinstance(overview.get("loadAverage"), list) else [0.0, 0.0, 0.0]
    cpu_count = max(1, int(overview.get("cpuCount") or 1))
    if load_average and float(load_average[0]) > cpu_count * 1.2:
        apply_factor(
            "load_average",
            "Load average",
            -6,
            "warning",
            f"1-minute load is {float(load_average[0]):.2f} across {cpu_count} CPUs.",
        )
    else:
        apply_factor(
            "load_average",
            "Load average",
            0,
            "ok",
            f"1-minute load is {float(load_average[0]):.2f} across {cpu_count} CPUs.",
        )

    score = max(0, min(100, int(round(score))))
    return {
        "score": score,
        "status": health_status_from_score(score),
        "summary": next((item["detail"] for item in factors if item["impact"] < 0), "System metrics are within normal local bounds."),
        "factors": factors,
    }

def inspect_config_state() -> dict[str, Any]:
    state = {
        "path": str(CONFIG_PATH),
        "exists": CONFIG_PATH.exists(),
        "validJson": False,
        "sanitized": True,
        "error": "",
    }

    if not state["exists"]:
        return state

    try:
        raw = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except OSError as exc:
        state["error"] = str(exc)
        return state
    except json.JSONDecodeError as exc:
        state["error"] = str(exc)
        return state

    state["validJson"] = True
    state["sanitized"] = sanitize_config(raw) == raw if isinstance(raw, dict) else False
    return state

def command_status(command: str) -> dict[str, Any]:
    location = shutil.which(command)
    return {
        "command": command,
        "available": bool(location),
        "path": location or "",
    }

def read_service_log_excerpt(unit: str, scope: str, limit: int = SERVICE_LOG_LINE_LIMIT) -> dict[str, Any]:
    command = ["journalctl"]
    if scope == "user":
        command.append("--user")
    command.extend(["-u", unit, "-n", str(max(1, limit)), "--no-pager", "--output=short-iso"])
    process = run_process(command)
    if not process:
        return {"available": False, "lines": [], "error": "journalctl is unavailable."}
    if process.returncode != 0:
        error_text = (process.stderr or process.stdout).strip()
        return {"available": False, "lines": [], "error": error_text or "Unable to read service logs."}
    lines = [line.strip() for line in process.stdout.splitlines() if line.strip()]
    return {"available": True, "lines": lines[-limit:], "error": ""}

def collect_recent_service_logs(
    service_rows: list[dict[str, Any]], limit: int = SERVICE_LOG_LINE_LIMIT
) -> list[dict[str, Any]]:
    snippets: list[dict[str, Any]] = []
    for row in service_rows:
        unit = str(row.get("unit") or "")
        scope = str(row.get("scope") or "")
        if unit in {"", "-"} or scope in {"", "-", "port"}:
            continue
        excerpt = read_service_log_excerpt(unit, scope, limit=limit)
        snippets.append(
            {
                "serviceId": row.get("id", ""),
                "label": row.get("label", unit),
                "unit": unit,
                "scope": scope,
                "available": excerpt["available"],
                "error": excerpt["error"],
                "lines": excerpt["lines"],
            }
        )
    return snippets[:4]

def collect_diagnostics(port: int = DEFAULT_PORT, host: str = DEFAULT_HOST) -> dict[str, Any]:
    config = load_config()
    watched_ports = collect_watched_ports(config)
    developer_services = collect_developer_services(watched_ports["watched"])
    fan_control = query_nvidia_fan_control(config)
    port_probe = probe_tcp_port("127.0.0.1", int(port))

    return {
        "timestamp": int(time.time()),
        "health": {
            "status": "ok",
            "host": str(host),
            "port": int(port),
            "loopbackOnly": str(host).startswith("127.") or str(host) == "localhost" or str(host) == "::1",
            "portProbe": port_probe,
            "listener": detect_port_owner(int(port)) or "",
        },
        "commands": {
            "nvidiaSmi": command_status("nvidia-smi"),
            "nvidiaSettings": command_status("nvidia-settings"),
            "sensors": command_status("sensors"),
            "claude": command_status("claude"),
            "git": command_status("git"),
            "npm": command_status("npm"),
            "node": command_status("node"),
            "python3": command_status("python3"),
        },
        "config": inspect_config_state(),
        "fanControl": {
            "available": fan_control.get("available", False),
            "writeAllowed": fan_control.get("writeAllowed", False),
            "readOnlyReason": fan_control.get("readOnlyReason", ""),
            "mode": fan_control.get("mode", "unknown"),
            "curveService": fan_control.get("curveService", {}),
            "fanIds": fan_control.get("fanIds", []),
        },
        "developer": {
            "watchedPorts": watched_ports,
            "services": developer_services,
        },
        "recentState": {
            "alertHistory": list(reversed(_alert_history[-8:])),
            "runtimeAlerts": collect_runtime_alert_records(),
            "fanEvents": read_recent_fan_events(6),
            "auditLog": read_recent_audit_entries(8),
        },
        "serviceLogs": collect_recent_service_logs(developer_services["services"]),
    }

def set_curve_mode() -> tuple[bool, str]:
    process = run_process(["systemctl", "--user", "start", FAN_CURVE_SERVICE])
    if not process or process.returncode != 0:
        error_text = (process.stderr or process.stdout).strip() if process else "systemctl is unavailable"
        return False, error_text or "Unable to start fan curve service."
    config = load_config()
    config["fan"]["mode"] = "curve"
    config["fan"]["profile"] = "curve"
    save_config(config)
    append_audit_log("user", "fan_mode_change", "success", "Switched fan control to curve mode.", {"mode": "curve"})
    return True, "Curve mode enabled."

def set_manual_fan_speed(speed: int, profile_name: str | None = None) -> tuple[bool, str]:
    config = load_config()
    active_range = fan_speed_range(config)
    if not active_range["min"] <= speed <= active_range["max"]:
        return False, f"Manual fan speed must be between {active_range['min']} and {active_range['max']}%."

    fan_ids = list_nvidia_fan_ids()
    if not fan_ids:
        return False, "No NVIDIA fans were detected for manual control."

    curve_was_active = fan_curve_service_state()["active"]
    if curve_was_active:
        stop_process = run_process(["systemctl", "--user", "stop", FAN_CURVE_SERVICE])
        if not stop_process or stop_process.returncode != 0:
            error_text = (stop_process.stderr or stop_process.stdout).strip() if stop_process else "systemctl is unavailable"
            return False, error_text or "Unable to stop curve service before manual control."

    assignments = ["-a", "[gpu:0]/GPUFanControlState=1"]
    for fan_id in fan_ids:
        assignments.extend(["-a", f"[fan:{fan_id}]/GPUTargetFanSpeed={speed}"])

    process = run_nvidia_settings(assignments, use_sudo=True)
    if not process or process.returncode != 0:
        if curve_was_active:
            run_process(["systemctl", "--user", "start", FAN_CURVE_SERVICE])
        error_text = (process.stderr or process.stdout).strip() if process else "nvidia-settings is unavailable"
        return False, error_text or "Unable to apply manual fan speed."

    config["fan"]["mode"] = "manual"
    config["fan"]["manualSpeed"] = speed
    active_profile = normalize_fan_profile(profile_name, speed)
    config["fan"]["profile"] = active_profile
    save_config(config)

    if profile_name:
        message = f"Applied {fan_profile_label(active_profile)} fan profile at {speed}%."
    else:
        message = f"Manual GPU fan speed set to {speed}%."

    append_audit_log(
        "user",
        "fan_mode_change",
        "success",
        message,
        {"mode": "manual", "speed": speed, "profile": active_profile},
    )
    return True, message

def handle_fan_control_action(action: str, payload: dict[str, Any]) -> tuple[bool, str]:
    normalized = action.lower().strip()
    if normalized == "curve":
        return set_curve_mode()

    if normalized == "profile":
        profile_name = str(payload.get("profile", "")).strip().lower()
        speed = FAN_PROFILE_SPEEDS.get(profile_name)
        if speed is None:
            return False, f"Unsupported fan profile: {profile_name or 'unknown'}."
        return set_manual_fan_speed(speed, profile_name)

    if normalized == "manual":
        speed_value = payload.get("speed")
        try:
            speed = int(speed_value)
        except (TypeError, ValueError):
            return False, "Manual fan speed is missing or invalid."
        return set_manual_fan_speed(speed)

    return False, f"Unsupported fan control action: {action}."

def collect_metrics() -> dict[str, Any]:
    config = load_config()
    watched_ports = collect_watched_ports(config)
    developer_services = collect_developer_services(watched_ports["watched"])
    heartbeats = build_heartbeat_payload()
    ping = build_ping_payload(config)
    memory = collect_memory_metrics()
    temperatures, fans, sensor_notes = collect_sensor_metrics()
    gpu_metrics, gpu_temperatures, gpu_notes = collect_gpu_metrics()
    gpu_processes, gpu_process_notes = collect_gpu_process_metrics(gpu_metrics)
    temperatures.extend(gpu_temperatures)
    disks = collect_disk_metrics()
    disks_with_health = [enrich_disk_with_health(disk) for disk in disks]
    disk_io = collect_disk_io_metrics()
    all_process_swap = collect_process_swap_metrics(limit=None)
    process_swap = all_process_swap[:TOP_PROCESS_COUNT]
    swap_by_pid = {process["pid"]: process["swap"] for process in all_process_swap}
    gpu_by_pid = build_gpu_process_summary_by_pid(gpu_processes)
    top_processes = collect_top_processes(swap_by_pid=swap_by_pid, gpu_by_pid=gpu_by_pid)
    cpu = collect_cpu_metrics()
    network = collect_network_metrics()
    power = collect_power_metrics()
    load_avg = os.getloadavg()
    uptime_seconds = read_uptime_seconds()
    timestamp = int(time.time())
    fan_control = query_nvidia_fan_control(config)
    automation = build_automation_payload(config, now=timestamp)
    alert_records = build_alert_records(memory, disks, temperatures, gpu_metrics, config)
    alerts, alert_history = process_alert_records(alert_records)
    cpu_thermal = build_cpu_thermal_payload(temperatures)
    health = build_system_health(
        {
            "loadAverage": [round(load_avg[0], 2), round(load_avg[1], 2), round(load_avg[2], 2)],
            "cpuCount": os.cpu_count() or 0,
        },
        cpu,
        memory,
        disks,
        cpu_thermal,
        alert_records,
        fan_control,
        ping,
    )
    cpu["thermal"] = cpu_thermal

    payload = {
        "meta": {
            "hostname": socket.gethostname(),
            "timestamp": timestamp,
            "refreshSeconds": round(config["app"]["refreshIntervalMs"] / 1000, 1),
            "python": sys.version.split()[0],
            "configPath": str(CONFIG_PATH),
            "auditLogPath": str(AUDIT_LOG_PATH),
        },
        "overview": {
            "uptimeSeconds": uptime_seconds,
            "uptimeHuman": format_duration(uptime_seconds),
            "cpuCount": os.cpu_count() or 0,
            "loadAverage": [round(load_avg[0], 2), round(load_avg[1], 2), round(load_avg[2], 2)],
            "healthScore": health["score"],
        },
        "config": config,
        "health": health,
        "cpu": cpu,
        "memory": memory,
        "network": network,
        "ping": ping,
        "power": power,
        "diskIo": disk_io,
        "gpus": gpu_metrics,
        "gpuProcesses": gpu_processes,
        "temperatures": sorted(temperatures, key=lambda item: (item["category"], -item["value"], item["label"])),
        "fans": sorted(fans, key=lambda item: item["label"]),
        "fanControl": fan_control,
        "disks": disks_with_health,
        "automation": automation,
        "processSwap": process_swap,
        "topProcesses": top_processes,
        "developer": {
            "watchedPorts": watched_ports,
            "services": developer_services,
            "heartbeats": heartbeats,
        },
        "alerts": alerts,
        "alertHistory": alert_history,
        "auditLog": read_recent_audit_entries(),
        "notes": sensor_notes + gpu_notes + gpu_process_notes,
    }

    append_metric_history_sample(
        build_metric_history_sample(timestamp, cpu, memory, network, disk_io, gpu_metrics, fans, fan_control)
    )

    return payload

class SafeThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

class DashboardHandler(SimpleHTTPRequestHandler):
    def is_local_client(self) -> bool:
        try:
            return ipaddress.ip_address(self.client_address[0]).is_loopback
        except ValueError:
            return False

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)
        if parsed.path == "/favicon.ico":
            self.send_response(HTTPStatus.NO_CONTENT)
            self.end_headers()
            return

        if parsed.path == "/api/metrics":
            self.respond_with_json(collect_metrics())
            return

        if parsed.path == "/api/health":
            self.respond_with_json({"status": "ok", "port": self.server.server_port})
            return

        if parsed.path == "/api/diagnostics":
            self.respond_with_json(collect_diagnostics(port=self.server.server_port, host=self.server.server_address[0]))
            return

        if parsed.path == "/api/host-overview":
            self.respond_with_json(build_host_overview_payload())
            return

        if parsed.path == "/api/config":
            self.respond_with_json(load_config())
            return

        if parsed.path == "/api/audit-log":
            self.respond_with_json({"entries": read_recent_audit_entries()})
            return

        if parsed.path == "/api/history":
            self.respond_with_json(build_history_payload())
            return

        if parsed.path == "/api/fan-control":
            self.respond_with_json(query_nvidia_fan_control(load_config()))
            return

        if parsed.path == "/api/process-detail":
            pid_value = (query.get("pid") or [""])[0]
            try:
                process = collect_process_detail(int(pid_value), gpu_by_pid=collect_gpu_process_summary())
            except ValueError as exc:
                self.respond_with_json({"ok": False, "message": str(exc)}, status=HTTPStatus.BAD_REQUEST)
                return
            self.respond_with_json({"ok": True, "process": process})
            return

        if parsed.path == "/api/v1/heartbeat":
            self.respond_with_json(build_heartbeat_payload())
            return

        super().do_GET()

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path not in {"/api/fan-control", "/api/config", "/api/v1/heartbeat", "/api/process-action", "/api/service-action"}:
            self.respond_with_json({"ok": False, "message": "Route not found."}, status=HTTPStatus.NOT_FOUND)
            return

        content_length = int(self.headers.get("Content-Length", "0"))
        try:
            body = self.rfile.read(content_length) if content_length else b"{}"
            payload = json.loads(body.decode("utf-8")) if body else {}
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.respond_with_json({"ok": False, "message": "Invalid JSON body."}, status=HTTPStatus.BAD_REQUEST)
            return

        if not isinstance(payload, dict):
            self.respond_with_json({"ok": False, "message": "JSON body must be an object."}, status=HTTPStatus.BAD_REQUEST)
            return

        if parsed.path == "/api/config":
            if not self.is_local_client():
                self.respond_with_json(
                    {"ok": False, "message": "Configuration writes are restricted to localhost clients."},
                    status=HTTPStatus.FORBIDDEN,
                )
                return
            current_config = load_config()
            next_config = save_config(merge_dict(current_config, payload))
            # Truncate large payloads in the audit log to prevent log bloat
            audit_payload = payload if len(json.dumps(payload)) <= 4096 else {"truncated": True, "size": len(json.dumps(payload))}
            append_audit_log("user", "config_update", "success", "Updated dashboard configuration.", audit_payload)
            self.respond_with_json({"ok": True, "message": "Configuration saved.", "config": next_config})
            return

        if parsed.path == "/api/v1/heartbeat":
            if not self.is_local_client():
                self.respond_with_json({"ok": False, "message": "Heartbeat writes are restricted to localhost clients."}, status=HTTPStatus.FORBIDDEN)
                return
            try:
                entry = upsert_heartbeat(payload)
            except ValueError as exc:
                self.respond_with_json({"ok": False, "message": str(exc)}, status=HTTPStatus.BAD_REQUEST)
                return

            self.respond_with_json(
                {
                    "ok": True,
                    "message": "Heartbeat accepted.",
                    "entry": entry,
                    "heartbeats": build_heartbeat_payload(),
                },
                status=HTTPStatus.ACCEPTED,
            )
            return

        if parsed.path == "/api/process-action":
            if not self.is_local_client():
                self.respond_with_json(
                    {"ok": False, "message": "Safe process actions are restricted to localhost clients."},
                    status=HTTPStatus.FORBIDDEN,
                )
                return
            _, status, response = handle_process_priority_action(payload)
            self.respond_with_json(response, status=status)
            return

        if parsed.path == "/api/service-action":
            if not self.is_local_client():
                self.respond_with_json(
                    {"ok": False, "message": "Service actions are restricted to localhost clients."},
                    status=HTTPStatus.FORBIDDEN,
                )
                return
            _, status, response = handle_service_action(payload)
            self.respond_with_json(response, status=status)
            return

        if not self.is_local_client():
            self.respond_with_json(
                {"ok": False, "message": "Fan control writes are restricted to localhost clients."},
                status=HTTPStatus.FORBIDDEN,
            )
            return

        fan_state = query_nvidia_fan_control(load_config())
        if not fan_state["available"]:
            self.respond_with_json({"ok": False, "message": fan_state["reason"], "fanControl": fan_state}, status=HTTPStatus.SERVICE_UNAVAILABLE)
            return

        if not fan_state["writeAllowed"]:
            append_audit_log("user", "fan_write_rejected", "blocked", "Fan control write rejected: session not allowed to write fan settings.", {})
            self.respond_with_json(
                {
                    "ok": False,
                    "message": "This session can read GPU fan telemetry but is not allowed to write fan settings.",
                    "fanControl": fan_state,
                },
                status=HTTPStatus.FORBIDDEN,
            )
            return

        action = str(payload.get("action", ""))
        success, message = handle_fan_control_action(action, payload)
        if not success:
            append_audit_log("user", "fan_action_rejected", "failure", f"Fan control action '{action}' rejected: {message}", {"action": action})
        latest_state = query_nvidia_fan_control(load_config())
        self.respond_with_json(
            {
                "ok": success,
                "message": message,
                "fanControl": latest_state,
            },
            status=HTTPStatus.OK if success else HTTPStatus.BAD_REQUEST,
        )

    def respond_with_json(self, payload: dict[str, Any], status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt: str, *args: object) -> None:
        message = fmt % args
        sys.stdout.write(f"[{self.log_date_time_string()}] {message}\n")

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Local system metrics dashboard")
    parser.add_argument("--host", default=os.environ.get("DASHBOARD_HOST", DEFAULT_HOST))
    parser.add_argument("--port", type=int, default=int(os.environ.get("DASHBOARD_PORT", DEFAULT_PORT)))
    return parser.parse_args()

def main() -> int:
    args = parse_args()
    handler = functools.partial(DashboardHandler, directory=str(STATIC_DIR))

    try:
        server = SafeThreadingHTTPServer((args.host, args.port), handler)
    except OSError as exc:
        if exc.errno == errno.EADDRINUSE:
            owner = detect_port_owner(args.port)
            print(
                f"Port {args.port} is already in use. Stop the conflicting service or choose a different port.",
                file=sys.stderr,
            )
            if owner:
                print(owner, file=sys.stderr)
            return 1
        raise

    print(f"Dashboard is running at http://{args.host}:{args.port}")

    load_history_from_disk()
    threading.Thread(target=automation_loop, name="automation-loop", daemon=True).start()


    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down dashboard...")
    finally:
        server.server_close()

    return 0
