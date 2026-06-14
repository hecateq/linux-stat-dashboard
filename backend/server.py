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
    _persisted_alert_history,
    load_alert_history_from_disk,
    load_automation_history_from_disk,
    sync_phase2_alerts_to_history,
    build_alert_history_payload,
    build_automation_payload_v2,
    build_automation_rule_registry,
    build_audit_search_payload,
    _automation_history_event,
    build_events_payload,
    handle_audit_rotation,
    collect_audit_log_rotation_metadata,
    load_notification_history_from_disk,
    build_notification_payload,
    build_notification_summary,
    dispatch_notification,
    handle_notification_action,
    detect_desktop_notification_provider,
    _send_desktop_notification,
    _generate_notification_id,
    _write_notification_record,
    _notification_history,
)

# Phase 10 — Health timeline state
_HEALTH_TIMELINE: list[dict[str, Any]] = []
_HEALTH_TIMELINE_LOCK = threading.Lock()
_HEALTH_TIMELINE_WRITE_LOCK = threading.Lock()
_LAST_HEALTH_TIMELINE_HASH: str = ""  # dedupe within same refresh cycle

# Phase 10 — Last collector performance snapshot (updated each collect_metrics call)
_LAST_COLLECTOR_PERFORMANCE: dict[str, Any] | None = None
_LAST_COLLECTOR_PERFORMANCE_LOCK = threading.Lock()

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
        "configPath": str(CONFIG_PATH),
        "dataPath": str(DATA_DIR),
        "exists": CONFIG_PATH.exists(),
        "validJson": False,
        "sanitized": True,
        "error": "",
        "storageStatusSummary": None,
        "historyConfigSummary": None,
        "lastChangedSections": None,
        "defaultsNote": "All missing keys are filled with safe defaults by sanitize_config(). Invalid values are clamped to valid ranges.",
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
    sanitized = sanitize_config(raw) if isinstance(raw, dict) else {}
    state["sanitized"] = sanitized == raw if isinstance(raw, dict) else False

    # Storage status summary (lightweight, no raw dump)
    try:
        storage = build_storage_status_payload()
        state["storageStatusSummary"] = {
            "totalStores": storage.get("summary", {}).get("totalStores", 0),
            "totalEntries": storage.get("summary", {}).get("totalEntries", 0),
            "warnings": storage.get("summary", {}).get("warnings", 0),
        }
    except Exception:
        pass

    # History config summary
    history_cfg = sanitized.get("history", {}) if isinstance(sanitized, dict) else {}
    state["historyConfigSummary"] = {
        "maxSamples": history_cfg.get("metrics", {}).get("maxSamples", 720),
        "retentionSeconds": history_cfg.get("metrics", {}).get("retentionSeconds", 3600),
        "sizeWarningBytes": history_cfg.get("metrics", {}).get("sizeWarningBytes", 5242880),
    }

    # Last changed sections (compare with default to detect user changes)
    if isinstance(raw, dict):
        from backend.config import default_config
        defaults = default_config()
        changed: list[str] = []
        for key in raw:
            if isinstance(raw[key], dict) and key in defaults:
                if raw[key] != defaults[key]:
                    changed.append(key)
            elif key not in defaults:
                changed.append(key)
        state["lastChangedSections"] = changed

    return state

def command_status(command: str) -> dict[str, Any]:
    location = shutil.which(command)
    return {
        "command": command,
        "available": bool(location),
        "path": location or "",
    }


def command_status_batch(commands: list[str]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for cmd in commands:
        safe_key = cmd.replace("-", "_").replace(" ", "_")
        result[safe_key] = command_status(cmd)
    return result


def build_doctor_permissions(config: dict[str, Any], port: int, fan_control: dict[str, Any]) -> dict[str, Any]:
    """Check permission and environment constraints for the doctor payload."""
    fan_write_reason = ""
    if fan_control.get("available"):
        if not fan_control.get("writeAllowed"):
            fan_write_reason = fan_control.get("readOnlyReason") or "sudo -n nvidia-settings is not available for fan write operations."
    else:
        fan_write_reason = fan_control.get("reason") or "GPU fan control is not available."
    
    session_type = os.environ.get("XDG_SESSION_TYPE", "")
    session_available = bool(session_type)
    
    sudo_process = run_process(["sudo", "-n", "true"])
    service_action_boundary = "sudo available" if (sudo_process is not None and sudo_process.returncode == 0) else "sudo not available for service actions"
    
    port_conflict = detect_port_owner(port) if port else None
    port_binding_status = "in_use" if port_conflict else "available"
    
    config_writable = os.access(str(CONFIG_DIR), os.W_OK) if CONFIG_DIR.exists() else CONFIG_DIR.parent.exists()
    data_writable = os.access(str(DATA_DIR), os.W_OK) if DATA_DIR.exists() else DATA_DIR.parent.exists()
    
    fan_diag = build_fan_diagnostics(fan_control)
    return {
        "fanWritePermission": {
            "allowed": fan_control.get("writeAllowed", False),
            "reason": fan_write_reason,
        },
        "fanControlDiagnostics": fan_diag,
        "sessionEnvironment": {
            "available": session_available,
            "sessionType": session_type or "unknown",
            "waylandDisplay": bool(os.environ.get("WAYLAND_DISPLAY")),
            "xDisplay": bool(os.environ.get("DISPLAY")),
        },
        "serviceActionBoundary": {
            "boundary": service_action_boundary,
            "sudoAvailable": sudo_process is not None and sudo_process.returncode == 0,
        },
        "portBindingConflict": {
            "status": port_binding_status,
            "port": port,
            "details": port_conflict or "No conflict detected",
        },
        "configPathWritable": config_writable,
        "dataPathWritable": data_writable,
    }


def build_capability_matrix(
    config: dict[str, Any],
    fan_control: dict[str, Any],
    developer_services: list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    commands_available = {
        "nvidia_smi": bool(shutil.which("nvidia-smi")),
        "nvidia_settings": bool(shutil.which("nvidia-settings")),
        "rocm_smi": bool(shutil.which("rocm-smi")),
        "sensors": bool(shutil.which("sensors")),
        "smartctl": bool(shutil.which("smartctl")),
        "docker": bool(shutil.which("docker")),
        "systemctl": bool(shutil.which("systemctl")),
        "ss": bool(shutil.which("ss")),
        "kpackagetool6": bool(shutil.which("kpackagetool6")),
    }
    
    docker_active = any(
        s.get("id") == "docker" and s.get("active")
        for s in developer_services
    )
    
    capabilities: dict[str, dict[str, Any]] = {}
    
    capabilities["nvidiaTelemetry"] = {
        "available": commands_available["nvidia_smi"],
        "status": "available" if commands_available["nvidia_smi"] else "unavailable",
        "reason": "" if commands_available["nvidia_smi"] else "nvidia-smi command not found",
    }
    capabilities["nvidiaFanWrite"] = {
        "available": commands_available["nvidia_settings"] and fan_control.get("writeAllowed", False),
        "status": "available" if (commands_available["nvidia_settings"] and fan_control.get("writeAllowed", False)) else "unavailable",
        "reason": fan_control.get("readOnlyReason", "nvidia-settings not available") if not fan_control.get("writeAllowed") else "",
    }
    capabilities["amdTelemetry"] = {
        "available": commands_available["rocm_smi"],
        "status": "available" if commands_available["rocm_smi"] else "unavailable",
        "reason": "" if commands_available["rocm_smi"] else "rocm-smi command not found (AMD GPU fallback unavailable)",
    }
    capabilities["sensors"] = {
        "available": commands_available["sensors"],
        "status": "available" if commands_available["sensors"] else "unavailable",
        "reason": "" if commands_available["sensors"] else "lm-sensors command not found",
    }
    capabilities["smartHealth"] = {
        "available": commands_available["smartctl"],
        "status": "available" if commands_available["smartctl"] else "unavailable",
        "reason": "" if commands_available["smartctl"] else "smartctl command not found",
    }
    capabilities["docker"] = {
        "available": commands_available["docker"] and docker_active,
        "status": "available" if (commands_available["docker"] and docker_active) else "unavailable",
        "reason": "" if (commands_available["docker"] and docker_active) else ("docker command not found" if not commands_available["docker"] else "docker service is not active"),
    }
    capabilities["systemdUser"] = {
        "available": commands_available["systemctl"],
        "status": "available" if commands_available["systemctl"] else "unavailable",
        "reason": "" if commands_available["systemctl"] else "systemctl command not found",
    }
    capabilities["hostExposure"] = {
        "available": commands_available["ss"],
        "status": "available" if commands_available["ss"] else "unavailable",
        "reason": "" if commands_available["ss"] else "ss command not found",
    }
    capabilities["plasmaWidgetTooling"] = {
        "available": commands_available["kpackagetool6"],
        "status": "available" if commands_available["kpackagetool6"] else "unavailable",
        "reason": "" if commands_available["kpackagetool6"] else "kpackagetool6 command not found (not a KDE Plasma 6 session)",
    }
    capabilities["historyPersistence"] = {
        "available": True,
        "status": "available",
        "reason": "",
    }
    capabilities["auditLog"] = {
        "available": True,
        "status": "available",
        "reason": "",
    }
    
    desktop_info = detect_desktop_notification_provider(config)
    capabilities["desktopNotifications"] = desktop_info
    
    return capabilities


def build_doctor_issues(
    config: dict[str, Any],
    fan_control: dict[str, Any],
    commands: dict[str, dict[str, Any]],
    capabilities: dict[str, dict[str, Any]],
    permissions: dict[str, Any],
) -> list[dict[str, Any]]:
    """Evaluate system state and generate doctor issues."""
    issues: list[dict[str, Any]] = []
    
    if fan_control.get("available") and not fan_control.get("writeAllowed"):
        issues.append({
            "id": "fan_write_unavailable",
            "severity": "warning",
            "title": "GPU fan write is not available",
            "message": fan_control.get("readOnlyReason") or "The current session cannot write GPU fan settings.",
            "evidence": f"writeAllowed={fan_control.get('writeAllowed')}",
            "suggestion": "Ensure sudo -n nvidia-settings works without password. Restart the dashboard service after login.",
            "safeToAutoFix": False,
        })
    
    if not commands.get("smartctl", {}).get("available"):
        issues.append({
            "id": "smart_unavailable",
            "severity": "info",
            "title": "SMART health monitoring is unavailable",
            "message": "smartctl command is not installed. Disk health checks rely on this tool.",
            "evidence": "smartctl command not found",
            "suggestion": "Install smartmontools via your package manager (e.g., dnf install smartmontools).",
            "safeToAutoFix": False,
        })
    
    if not commands.get("sensors", {}).get("available"):
        issues.append({
            "id": "sensors_unavailable",
            "severity": "info",
            "title": "lm-sensors thermal monitoring is unavailable",
            "message": "sensors command is not installed. CPU and system temperatures will be limited.",
            "evidence": "sensors command not found",
            "suggestion": "Install lm-sensors via your package manager (e.g., dnf install lm_sensors).",
            "safeToAutoFix": False,
        })
    
    if not commands.get("nvidia_smi", {}).get("available"):
        issues.append({
            "id": "nvidia_telemetry_unavailable",
            "severity": "info",
            "title": "NVIDIA GPU telemetry is unavailable",
            "message": "nvidia-smi command not found. GPU metrics will not be available.",
            "evidence": "nvidia-smi command not found",
            "suggestion": "Install NVIDIA drivers and nvidia-smi, or ignore if no NVIDIA GPU is present.",
            "safeToAutoFix": False,
        })
    
    if permissions.get("portBindingConflict", {}).get("status") == "in_use":
        issues.append({
            "id": "port_binding_conflict",
            "severity": "warning",
            "title": "Dashboard port may have a conflict",
            "message": f"Port {permissions['portBindingConflict']['port']} is already in use by another process.",
            "evidence": permissions["portBindingConflict"].get("details", ""),
            "suggestion": "Stop the conflicting service or choose a different port with --port.",
            "safeToAutoFix": False,
        })
    
    if not permissions.get("configPathWritable"):
        issues.append({
            "id": "config_path_not_writable",
            "severity": "warning",
            "title": "Configuration directory is not writable",
            "message": f"The config directory {CONFIG_DIR} is not writable. Settings changes will not persist.",
            "evidence": f"Config path: {CONFIG_DIR}",
            "suggestion": "Ensure the directory exists and is writable by the dashboard user.",
            "safeToAutoFix": False,
        })
    
    return issues


def build_phase2_alert_item(
    alert_id: str,
    category: str,
    severity: str,
    title: str,
    message: str,
    value: Any,
    threshold: Any,
    unit: str,
    source: str,
    now: int,
    dedupe_key: str,
    suggestion: str = "",
    dismissible: bool = True,
) -> dict[str, Any]:
    return {
        "id": alert_id,
        "category": category,
        "severity": severity,
        "title": title,
        "message": message,
        "value": value,
        "threshold": threshold,
        "unit": unit,
        "source": source,
        "firstSeenAt": now,
        "lastSeenAt": now,
        "cooldownSeconds": DEFAULT_ALERT_COOLDOWN_SECONDS,
        "dedupeKey": dedupe_key,
        "suggestion": suggestion,
        "dismissible": dismissible,
    }


def build_phase2_alerts(
    cpu: dict[str, Any],
    memory: dict[str, Any],
    disks: list[dict[str, Any]],
    temperatures: list[dict[str, Any]],
    gpu_metrics: list[dict[str, Any]],
    config: dict[str, Any],
    fan_control: dict[str, Any],
    developer_services: dict[str, Any],
    now: int | None = None,
) -> list[dict[str, Any]]:
    """Build phase 2 smart alerts from current metric values."""
    timestamp = int(now if now is not None else time.time())
    alerts_config = config.get("alerts", {})
    alerts_list: list[dict[str, Any]] = []
    
    cpu_total = float(cpu.get("totalPercent") or 0.0)
    cpu_warn = 80.0
    cpu_crit = 95.0
    if cpu_total >= cpu_crit:
        alerts_list.append(build_phase2_alert_item(
            "high_cpu", "system", "critical",
            "CPU usage is critically high",
            f"Total CPU activity is {cpu_total:.1f}%. This may indicate a runaway process or sustained load.",
            round(cpu_total, 1), cpu_crit, "%", "cpu", timestamp,
            f"high_cpu|{alerts_config.get('cooldownSeconds', DEFAULT_ALERT_COOLDOWN_SECONDS)}",
            "Check top processes panel for CPU-intensive tasks or consider lowering process priority.",
        ))
    elif cpu_total >= cpu_warn:
        alerts_list.append(build_phase2_alert_item(
            "high_cpu", "system", "warning",
            "CPU usage is elevated",
            f"Total CPU activity is {cpu_total:.1f}%.",
            round(cpu_total, 1), cpu_warn, "%", "cpu", timestamp,
            f"high_cpu|{alerts_config.get('cooldownSeconds', DEFAULT_ALERT_COOLDOWN_SECONDS)}",
            "Monitor CPU usage; check top processes if sustained.",
        ))
    
    ram_percent = float(memory.get("ram", {}).get("percent") or 0.0)
    mem_warn = float(alerts_config.get("memoryWarning", 90))
    mem_crit = float(alerts_config.get("memoryCritical", 96))
    if ram_percent >= mem_crit:
        alerts_list.append(build_phase2_alert_item(
            "high_ram", "system", "critical",
            "RAM usage is critically high",
            f"RAM usage is {ram_percent:.1f}%. System may start swapping heavily.",
            round(ram_percent, 1), mem_crit, "%", "memory", timestamp,
            f"high_ram|{alerts_config.get('cooldownSeconds', DEFAULT_ALERT_COOLDOWN_SECONDS)}",
            "Review running applications and consider freeing memory or adding more RAM.",
        ))
    elif ram_percent >= mem_warn:
        alerts_list.append(build_phase2_alert_item(
            "high_ram", "system", "warning",
            "RAM usage is elevated",
            f"RAM usage is {ram_percent:.1f}%.",
            round(ram_percent, 1), mem_warn, "%", "memory", timestamp,
            f"high_ram|{alerts_config.get('cooldownSeconds', DEFAULT_ALERT_COOLDOWN_SECONDS)}",
            "Check running applications if memory pressure persists.",
        ))
    
    swap_percent = float(memory.get("swap", {}).get("percent") or 0.0)
    if swap_percent >= 50:
        alerts_list.append(build_phase2_alert_item(
            "high_swap", "system", "warning",
            "Swap usage is high",
            f"Swap usage is {swap_percent:.1f}%. Heavy swapping degrades performance.",
            round(swap_percent, 1), 50, "%", "memory", timestamp,
            f"high_swap|{alerts_config.get('cooldownSeconds', DEFAULT_ALERT_COOLDOWN_SECONDS)}",
            "Consider adding more RAM or reducing memory pressure from running applications.",
        ))
    
    for disk in disks:
        disk_percent = float(disk.get("percent") or 0.0)
        disk_id = disk.get("mountpoint", "unknown")
        disk_warn = float(alerts_config.get("diskWarning", 92))
        disk_crit = float(alerts_config.get("diskCritical", 97))
        if disk_percent >= disk_crit:
            alerts_list.append(build_phase2_alert_item(
                f"high_disk:{disk_id}", "storage", "critical",
                f"Disk {disk_id} is critically full",
                f"Disk {disk_id} is {disk_percent:.1f}% full.",
                round(disk_percent, 1), disk_crit, "%", f"disk:{disk_id}", timestamp,
                f"high_disk:{disk_id}|{alerts_config.get('cooldownSeconds', DEFAULT_ALERT_COOLDOWN_SECONDS)}",
                f"Free up space on {disk_id} or consider expanding the filesystem.",
            ))
        elif disk_percent >= disk_warn:
            alerts_list.append(build_phase2_alert_item(
                f"high_disk:{disk_id}", "storage", "warning",
                f"Disk {disk_id} is getting full",
                f"Disk {disk_id} is {disk_percent:.1f}% full.",
                round(disk_percent, 1), disk_warn, "%", f"disk:{disk_id}", timestamp,
                f"high_disk:{disk_id}|{alerts_config.get('cooldownSeconds', DEFAULT_ALERT_COOLDOWN_SECONDS)}",
                f"Review disk usage on {disk_id} and clean up unnecessary files.",
            ))
    
    if gpu_metrics:
        gpu_temp = max((gpu.get("temperature") or 0) for gpu in gpu_metrics)
        gpu_temp_warn = float(alerts_config.get("gpuTempWarning", 80))
        gpu_temp_crit = float(alerts_config.get("gpuTempCritical", 87))
        if gpu_temp >= gpu_temp_crit:
            alerts_list.append(build_phase2_alert_item(
                "high_gpu_temp", "hardware", "critical",
                "GPU temperature is critically high",
                f"GPU temperature is {gpu_temp}°C.",
                gpu_temp, gpu_temp_crit, "°C", "gpu", timestamp,
                f"high_gpu_temp|{alerts_config.get('cooldownSeconds', DEFAULT_ALERT_COOLDOWN_SECONDS)}",
                "Check GPU fan speed and ambient cooling. Consider reducing GPU load.",
            ))
        elif gpu_temp >= gpu_temp_warn:
            alerts_list.append(build_phase2_alert_item(
                "high_gpu_temp", "hardware", "warning",
                "GPU temperature is elevated",
                f"GPU temperature is {gpu_temp}°C.",
                gpu_temp, gpu_temp_warn, "°C", "gpu", timestamp,
                f"high_gpu_temp|{alerts_config.get('cooldownSeconds', DEFAULT_ALERT_COOLDOWN_SECONDS)}",
                "Monitor GPU cooling and fan speed.",
            ))
    
    if fan_control.get("available") and not fan_control.get("writeAllowed"):
        alerts_list.append(build_phase2_alert_item(
            "fan_write_unavailable", "hardware", "warning",
            "GPU fan write is blocked",
            fan_control.get("readOnlyReason") or "Fan telemetry works but writes are not allowed.",
            None, None, "", "fan", timestamp,
            f"fan_write_unavailable|{alerts_config.get('cooldownSeconds', DEFAULT_ALERT_COOLDOWN_SECONDS)}",
            "Restart the dashboard service after login, or re-run install-widget.sh.",
            dismissible=False,
        ))
    
    services = developer_services.get("services", []) if isinstance(developer_services, dict) else []
    for service in services:
        if not service.get("active") and service.get("detected"):
            sid = service.get("id", "unknown")
            alerts_list.append(build_phase2_alert_item(
                f"service_down:{sid}", "service", "warning",
                f"Service {service.get('label', sid)} is not active",
                f"The {service.get('label', sid)} service ({service.get('unit', 'unknown')}) is not running.",
                service.get("status", "unknown"), "active", "status", f"service:{sid}", timestamp,
                f"service_down:{sid}|{alerts_config.get('cooldownSeconds', DEFAULT_ALERT_COOLDOWN_SECONDS)}",
                f"Consider starting the service from the Developer Status panel.",
                dismissible=True,
            ))
    
    audit_meta = collect_audit_log_metadata()
    if audit_meta.get("exists") and audit_meta.get("totalApproxBytes", 0) > 5 * 1024 * 1024:
        alerts_list.append(build_phase2_alert_item(
            "audit_log_growth", "system", "info",
            "Audit log is growing",
            f"Audit log is approximately {audit_meta['totalApproxBytes'] / 1024 / 1024:.1f} MB with {audit_meta.get('entries', 0)} entries.",
            audit_meta.get("entries", 0), 5000, "entries", "audit", timestamp,
            f"audit_log_growth|{alerts_config.get('cooldownSeconds', DEFAULT_ALERT_COOLDOWN_SECONDS)}",
            "Consider rotating or trimming the audit log at ~/.local/share/linux-status-dashboard/actions.log",
            dismissible=True,
        ))
    
    return alerts_list


def _sanitize_storage_path(path: Path) -> str:
    """Convert absolute path to XDG-relative safe path (~/...)."""
    try:
        home = Path.home()
        relative = path.relative_to(home)
        return f"~/{relative}"
    except (ValueError, RuntimeError):
        # Fallback: just show the filename
        return path.name


def _jsonl_storage_summary(
    path: Path,
    label: str,
    max_entries: int,
    size_warning: int,
    retention_policy: str,
) -> dict[str, Any]:
    """Build a safe summary for a JSONL storage file."""
    result: dict[str, Any] = {
        "id": path.name.replace(".jsonl", "").replace(".log", ""),
        "label": label,
        "path": _sanitize_storage_path(path),
        "exists": False,
        "approxBytes": 0,
        "entries": 0,
        "maxEntries": max_entries,
        "sizeWarning": None,
        "retentionPolicy": retention_policy,
        "oldestEntryAt": None,
        "newestEntryAt": None,
    }

    if not path.exists():
        return result

    try:
        stat = path.stat()
        result["exists"] = True
        result["approxBytes"] = stat.st_size

        if stat.st_size > size_warning:
            result["sizeWarning"] = f"File is {stat.st_size / 1024 / 1024:.1f} MB, exceeds {size_warning / 1024 / 1024:.0f} MB warning threshold"

        # Count valid JSON lines and find timestamps (safe, line-by-line)
        first_ts: int | None = None
        last_ts: int | None = None
        count = 0
        with path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    parsed = json.loads(line)
                    if isinstance(parsed, dict):
                        count += 1
                        ts = parsed.get("ts") or parsed.get("timestamp") or parsed.get("createdAt") or parsed.get("lastSeenAt")
                        if isinstance(ts, (int, float)):
                            ts_int = int(ts)
                            if first_ts is None or ts_int < first_ts:
                                first_ts = ts_int
                            if last_ts is None or ts_int > last_ts:
                                last_ts = ts_int
                except (json.JSONDecodeError, ValueError):
                    pass
        result["entries"] = count
        result["oldestEntryAt"] = first_ts
        result["newestEntryAt"] = last_ts
    except OSError:
        pass

    return result


def build_storage_status_payload() -> dict[str, Any]:
    """Build GET /api/storage-status summary for all JSONL storage files."""
    config = load_config()
    history_cfg = config.get("history", {}).get("metrics", {})
    alerts_cfg = config.get("alerts", {})
    notif_cfg = config.get("notifications", {})
    auto_cfg = config.get("automation", {})

    stores: list[dict[str, Any]] = []

    # Metric history
    stores.append(_jsonl_storage_summary(
        HISTORY_LOG_PATH,
        "Metric History",
        max_entries=history_cfg.get("maxSamples", METRIC_HISTORY_MAX_SAMPLES),
        size_warning=history_cfg.get("sizeWarningBytes", 5242880),
        retention_policy=f"last {history_cfg.get('retentionSeconds', METRIC_HISTORY_RETENTION_SECONDS)}s or {history_cfg.get('maxSamples', METRIC_HISTORY_MAX_SAMPLES)} samples",
    ))

    # Alert history
    stores.append(_jsonl_storage_summary(
        ALERTS_LOG_PATH,
        "Alert History",
        max_entries=alerts_cfg.get("maxRecords", ALERT_HISTORY_MAX_RECORDS),
        size_warning=5 * 1024 * 1024,
        retention_policy=f"max {alerts_cfg.get('maxRecords', ALERT_HISTORY_MAX_RECORDS)} records, resolved kept {alerts_cfg.get('resolvedRetentionDays', 7)} days",
    ))

    # Notification history
    stores.append(_jsonl_storage_summary(
        NOTIFICATIONS_LOG_PATH,
        "Notification History",
        max_entries=notif_cfg.get("maxRecords", NOTIFICATION_MAX_RECORDS),
        size_warning=5 * 1024 * 1024,
        retention_policy=f"max {notif_cfg.get('maxRecords', NOTIFICATION_MAX_RECORDS)} records",
    ))

    # Automation history
    stores.append(_jsonl_storage_summary(
        AUTOMATION_HISTORY_PATH,
        "Automation History",
        max_entries=auto_cfg.get("maxRecords", AUTOMATION_HISTORY_MAX_RECORDS),
        size_warning=5 * 1024 * 1024,
        retention_policy=f"max {auto_cfg.get('maxRecords', AUTOMATION_HISTORY_MAX_RECORDS)} records",
    ))

    # Audit log
    audit_meta = collect_audit_log_rotation_metadata()
    audit_store: dict[str, Any] = {
        "id": "actions",
        "label": "Audit Log",
        "path": _sanitize_storage_path(AUDIT_LOG_PATH),
        "exists": AUDIT_LOG_PATH.exists(),
        "approxBytes": audit_meta.get("totalApproxBytes", 0),
        "entries": audit_meta.get("entries", 0),
        "maxEntries": AUDIT_LOG_ROTATION_MAX_ENTRIES,
        "sizeWarning": None,
        "retentionPolicy": f"max {AUDIT_LOG_ROTATION_MAX_ENTRIES} entries or {AUDIT_LOG_ROTATION_MAX_BYTES / 1024 / 1024:.0f} MB",
        "oldestEntryAt": audit_meta.get("oldestEntryAt"),
        "newestEntryAt": audit_meta.get("newestEntryAt"),
    }
    if audit_meta.get("totalApproxBytes", 0) > AUDIT_LOG_ROTATION_MAX_BYTES:
        audit_store["sizeWarning"] = f"File is {audit_meta.get('totalApproxBytes', 0) / 1024 / 1024:.1f} MB, exceeds {AUDIT_LOG_ROTATION_MAX_BYTES / 1024 / 1024:.0f} MB threshold"
    stores.append(audit_store)

    # Audit archives
    archives = audit_meta.get("archiveCandidates", [])
    archive_count = len(archives)
    audit_archive_store: dict[str, Any] = {
        "id": "audit_archives",
        "label": "Audit Archives",
        "path": _sanitize_storage_path(DATA_DIR),
        "exists": archive_count > 0,
        "approxBytes": sum(a.get("sizeBytes", 0) for a in archives),
        "entries": archive_count,
        "maxEntries": 9999,
        "sizeWarning": None,
        "retentionPolicy": "rotated archives",
        "oldestEntryAt": None,
        "newestEntryAt": None,
    }
    stores.append(audit_archive_store)

    # Compute summary totals
    total_entries = sum(s.get("entries", 0) for s in stores)
    total_warnings = sum(1 for s in stores if s.get("sizeWarning"))
    total_critical = sum(1 for s in stores if s.get("approxBytes", 0) > 50 * 1024 * 1024)

    return {
        "generatedAt": int(time.time()),
        "summary": {
            "totalStores": len(stores),
            "totalEntries": total_entries,
            "warnings": total_warnings,
            "critical": total_critical,
        },
        "items": stores,
    }


def build_history_export_payload(
    export_type: str,
    export_format: str = "json",
    limit: int = 500,
) -> dict[str, Any]:
    """Build GET /api/export/history response."""
    timestamp = int(time.time())
    safe_limit = max(1, min(limit, 5000))

    valid_types = {"metrics", "alerts", "notifications", "automation", "audit", "events"}
    if export_type not in valid_types:
        return {
            "ok": False,
            "message": f"Invalid export type '{export_type}'. Valid: {', '.join(sorted(valid_types))}.",
        }

    valid_formats = {"json"}
    if export_format not in valid_formats:
        return {
            "ok": False,
            "message": f"Invalid export format '{export_format}'. Valid: {', '.join(sorted(valid_formats))}.",
        }

    items: list[dict[str, Any]] = []

    if export_type == "metrics":
        history = build_history_payload(limit=safe_limit)
        items = history.get("samples", [])[:safe_limit]
    elif export_type == "alerts":
        alert_data = build_alert_history_payload(limit=safe_limit)
        items = alert_data.get("items", [])[:safe_limit]
    elif export_type == "notifications":
        config = load_config()
        notif_data = build_notification_payload(config, limit=safe_limit)
        items = notif_data.get("items", [])[:safe_limit]
    elif export_type == "automation":
        config = load_config()
        auto_data = build_automation_payload_v2(config, history_limit=safe_limit)
        items = auto_data.get("recentHistory", [])[:safe_limit]
    elif export_type == "audit":
        audit_entries = read_recent_audit_entries(limit=safe_limit)
        for entry in audit_entries:
            safe_entry = {
                "ts": entry.get("ts", 0),
                "time": entry.get("time", ""),
                "actor": str(entry.get("actor", "")),
                "action": str(entry.get("action", "")),
                "result": str(entry.get("result", "")),
                "message": str(entry.get("message", ""))[:250],
            }
            payload = entry.get("payload")
            if isinstance(payload, dict):
                safe_payload: dict[str, Any] = {}
                for k, v in payload.items():
                    if k.startswith("_"):
                        continue
                    if isinstance(v, str) and len(v) > 200:
                        safe_payload[k] = v[:200] + "..."
                    else:
                        safe_payload[k] = v
                safe_entry["payload"] = safe_payload
            items.append(safe_entry)
    elif export_type == "events":
        events_data = build_events_payload(limit=safe_limit)
        items = events_data.get("items", [])[:safe_limit]

    return {
        "ok": True,
        "generatedAt": timestamp,
        "type": export_type,
        "format": export_format,
        "summary": {
            "total": len(items),
            "limit": safe_limit,
        },
        "items": items,
    }


def build_snapshot_payload(
    cpu: dict[str, Any],
    memory: dict[str, Any],
    disks: list[dict[str, Any]],
    gpu_metrics: list[dict[str, Any]],
    temperatures: list[dict[str, Any]],
    fan_control: dict[str, Any],
    developer_services: dict[str, Any],
    config: dict[str, Any],
    host_overview: dict[str, Any] | None = None,
    now: int | None = None,
    alert_history_summary: dict[str, Any] | None = None,
    audit_log_summary: dict[str, Any] | None = None,
    history_storage_summary: dict[str, Any] | None = None,
    recent_events_summary: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a lightweight read-only snapshot payload."""
    timestamp = int(now if now is not None else time.time())
    
    alert_records = build_alert_records(memory, disks, temperatures, gpu_metrics, config)
    phase2_alerts = build_phase2_alerts(cpu, memory, disks, temperatures, gpu_metrics, config, fan_control, developer_services, now=timestamp)
    
    score_payload = build_system_health(
        {
            "loadAverage": list(os.getloadavg()),
            "cpuCount": os.cpu_count() or 1,
        },
        cpu,
        memory,
        disks,
        build_cpu_thermal_payload(temperatures),
        alert_records,
        fan_control,
        build_ping_payload(config, now=timestamp),
    )
    
    capabilities = build_capability_matrix(config, fan_control, developer_services.get("services", []))
    
    services = developer_services.get("services", []) if isinstance(developer_services, dict) else []
    service_states = {
        s.get("id", "unknown"): {
            "status": s.get("status", "unknown"),
            "active": s.get("active", False),
        }
        for s in services
    }
    
    host_exposure = {}
    if host_overview:
        host_exposure = {
            "risk": host_overview.get("overall", {}).get("risk", "unknown"),
            "summary": host_overview.get("overall", {}).get("summary", ""),
            "networkVisible": host_overview.get("networkExposure", {}).get("counts", {}).get("networkVisible", 0),
        }
    
    snapshot = {
        "generatedAt": timestamp,
        "healthScore": {
            "score": score_payload["score"],
            "status": score_payload["status"],
            "summary": score_payload["summary"],
            "factors": [
                {"key": f["key"], "label": f["label"], "status": f["status"]}
                for f in score_payload.get("factors", [])
            ],
        },
        "activeAlerts": [
            {
                "id": a["id"],
                "category": a["category"],
                "severity": a["severity"],
                "title": a["title"],
                "message": a["message"],
            }
            for a in phase2_alerts
        ],
        "diagnostics": {
            "commands": {
                "nvidiaSmi": command_status("nvidia-smi"),
                "sensors": command_status("sensors"),
                "smartctl": command_status("smartctl"),
                "docker": command_status("docker"),
            },
        },
        "capabilities": capabilities,
        "hostExposure": host_exposure,
        "serviceStatus": service_states,
        "fanControlState": {
            "available": fan_control.get("available", False),
            "mode": fan_control.get("mode", "unavailable"),
            "writeAllowed": fan_control.get("writeAllowed", False),
        },
        "systemSummary": {
            "hostname": socket.gethostname(),
            "cpuPercent": round(float(cpu.get("totalPercent", 0.0)), 1),
            "memoryPercent": round(float(memory.get("ram", {}).get("percent", 0.0)), 1),
            "uptimeHuman": format_duration(read_uptime_seconds()),
        },
    }

    if alert_history_summary is not None:
        snapshot["alertHistorySummary"] = alert_history_summary
    if audit_log_summary is not None:
        snapshot["auditLogSummary"] = audit_log_summary
    if history_storage_summary is not None:
        snapshot["historyStorageSummary"] = history_storage_summary
    if recent_events_summary is not None:
        snapshot["recentEventsSummary"] = recent_events_summary

    # Phase 8 — storageSummary (summary only, no raw dump)
    try:
        storage_data = build_storage_status_payload()
        snapshot["storageSummary"] = {
            "totalStores": storage_data.get("summary", {}).get("totalStores", 0),
            "totalEntries": storage_data.get("summary", {}).get("totalEntries", 0),
            "warnings": storage_data.get("summary", {}).get("warnings", 0),
            "critical": storage_data.get("summary", {}).get("critical", 0),
        }
    except Exception:
        snapshot["storageSummary"] = {"totalStores": 0, "totalEntries": 0, "warnings": 0, "critical": 0}

    # Phase 10 — metricPerformanceSummary (summary only, no raw dumps)
    # Use the module-level snapshot from the most recent collect_metrics() call.
    # If unavailable, report an explicit unavailable shape with zero values
    # to avoid misleading the consumer.
    with _LAST_COLLECTOR_PERFORMANCE_LOCK:
        last_perf = dict(_LAST_COLLECTOR_PERFORMANCE) if _LAST_COLLECTOR_PERFORMANCE else None
    if last_perf:
        snapshot["metricPerformanceSummary"] = {
            "totalDurationMs": last_perf.get("totalDurationMs", 0),
            "slowCollectorCount": len(last_perf.get("slowCollectors", [])),
            "failedCollectorCount": len(last_perf.get("failedCollectors", [])),
        }
    else:
        snapshot["metricPerformanceSummary"] = {
            "totalDurationMs": 0,
            "slowCollectorCount": 0,
            "failedCollectorCount": 0,
        }

    # Phase 10 — healthTimelineSummary (summary only, no raw dump)
    timeline_total = 0
    timeline_critical = 0
    try:
        with _HEALTH_TIMELINE_LOCK:
            timeline_total = len(_HEALTH_TIMELINE)
            timeline_critical = sum(1 for item in _HEALTH_TIMELINE if item.get("status") == "critical")
    except Exception:
        pass
    snapshot["healthTimelineSummary"] = {
        "totalRecords": timeline_total,
        "criticalRecords": timeline_critical,
        "maxRecords": HEALTH_TIMELINE_MAX_RECORDS,
    }

    return snapshot


def build_doctor_payload(
    config: dict[str, Any],
    port: int,
    host: str,
    fan_control: dict[str, Any],
    developer_services: dict[str, Any],
) -> dict[str, Any]:
    """Build the doctor sub-payload for the diagnostics endpoint."""
    commands_data = command_status_batch([
        "nvidia-smi", "nvidia-settings", "sensors", "smartctl",
        "systemctl", "docker", "ss", "kpackagetool6",
    ])
    
    capabilities = build_capability_matrix(config, fan_control, developer_services.get("services", []))
    
    permissions = build_doctor_permissions(config, port, fan_control)
    
    issues = build_doctor_issues(config, fan_control, commands_data, capabilities, permissions)
    
    return {
        "commands": commands_data,
        "capabilities": capabilities,
        "permissions": permissions,
        "issues": issues,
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
    timestamp = int(time.time())
    
    doctor = build_doctor_payload(config, port, host, fan_control, developer_services)

    return {
        "timestamp": timestamp,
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
        "doctor": doctor,
        "capabilities": doctor["capabilities"],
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
        "auditLogMetadata": collect_audit_log_rotation_metadata(),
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

# ──────────────────────────────────────────
# Phase 10 — Safe Collector Wrapper & Performance Tracking
# ──────────────────────────────────────────

def collect_with_timing(
    collector_id: str,
    label: str,
    fn: Any,
    fallback: Any = None,
    slow_threshold_ms: float = 2000.0,
) -> tuple[dict[str, Any], Any]:
    """Wrap a collector function with timing and safe error handling.

    Returns a collector item dict with:
      id, label, durationMs, status (ok|slow|failed|skipped), error, cached.

    Failures produce the fallback value and a short sanitized error string
    (no raw stack traces). Slow collectors are flagged when durationMs
    exceeds slow_threshold_ms.
    """
    start = time.monotonic()
    status: str = "ok"
    error: str = ""
    cached: bool = False
    result: Any = fallback

    try:
        result = fn()
        if isinstance(result, dict) and result.get("_cached"):
            cached = True
    except Exception as exc:
        status = "failed"
        # Sanitize: first 120 chars, no raw stack trace
        error = str(exc)[:120] if str(exc) else type(exc).__name__
        result = fallback

    duration_ms = round((time.monotonic() - start) * 1000, 1)
    if status == "ok" and duration_ms > slow_threshold_ms:
        status = "slow"

    return {
        "id": collector_id,
        "label": label,
        "durationMs": duration_ms,
        "status": status,
        "error": error,
        "cached": cached,
    }, result


def build_collector_performance(
    collector_items: list[dict[str, Any]],
    slow_threshold_ms: float,
    generated_at: float,
) -> dict[str, Any]:
    """Build the collectorPerformance sub-payload from a list of collector items."""
    total_duration = round(sum(item.get("durationMs", 0.0) for item in collector_items), 1)
    slow_collectors = [item for item in collector_items if item["status"] == "slow"]
    failed_collectors = [item for item in collector_items if item["status"] == "failed"]

    return {
        "generatedAt": int(generated_at),
        "totalDurationMs": total_duration,
        "slowCollectorThresholdMs": slow_threshold_ms,
        "collectors": collector_items,
        "slowCollectors": slow_collectors,
        "failedCollectors": failed_collectors,
    }


# ──────────────────────────────────────────
# Phase 10 — Fan Control Diagnostics Enhancement
# ──────────────────────────────────────────

def build_fan_diagnostics(fan_control: dict[str, Any]) -> dict[str, Any]:
    """Build enhanced fan diagnostics for the doctor/capability payload."""
    return {
        "telemetryReadable": fan_control.get("available", False),
        "writeAllowed": fan_control.get("writeAllowed", False),
        "lastError": fan_control.get("readOnlyReason", ""),
        "mode": fan_control.get("mode", "unavailable"),
        "profile": fan_control.get("profile", ""),
        "providerAvailability": {
            "nvidiaSettings": bool(fan_control.get("curveService", {})),
            "nvidiaSmi": bool(fan_control.get("fanIds", [])),
        },
        "permissionSuggestion": (
            ""
            if fan_control.get("writeAllowed", False)
            else "Ensure sudo -n nvidia-settings works without password. Restart the dashboard service after login."
        ),
        "offlineActionDisabledReason": (
            ""
            if fan_control.get("available", False)
            else "GPU fan control is not available on this host."
        ),
    }


# ──────────────────────────────────────────
# Phase 10 — Health Timeline Persistence
# ──────────────────────────────────────────

def _build_health_timeline_record(
    health: dict[str, Any],
    collector_perf: dict[str, Any] | None,
    alerts: list[dict[str, Any]],
    now: int,
) -> dict[str, Any]:
    """Build a single health timeline record."""
    slow_collectors = []
    failed_collectors = []
    if collector_perf:
        slow_collectors = [c["id"] for c in collector_perf.get("slowCollectors", [])]
        failed_collectors = [c["id"] for c in collector_perf.get("failedCollectors", [])]

    critical_alerts = [a for a in alerts if a.get("severity") == "critical"]
    warning_alerts = [a for a in alerts if a.get("severity") == "warning"]

    return {
        "timestamp": now,
        "score": health.get("score", 0),
        "status": health.get("status", "unknown"),
        "activeAlerts": len(alerts),
        "criticalAlerts": len(critical_alerts),
        "warningAlerts": len(warning_alerts),
        "storageWarnings": 0,
        "notificationFailures": 0,
        "slowCollectors": slow_collectors,
        "failedCollectors": failed_collectors,
        "summary": health.get("summary", ""),
    }


def _hash_timeline_record(record: dict[str, Any]) -> str:
    """Create a simple dedup hash from the record's key fields."""
    return json.dumps(
        {
            "score": record.get("score"),
            "status": record.get("status"),
            "activeAlerts": record.get("activeAlerts"),
            "slowCollectors": record.get("slowCollectors"),
            "failedCollectors": record.get("failedCollectors"),
        },
        sort_keys=True,
    )


def _append_health_timeline(record: dict[str, Any]) -> None:
    """Append a health timeline record to in-memory list and JSONL file."""
    global _LAST_HEALTH_TIMELINE_HASH
    record_hash = _hash_timeline_record(record)

    # Dedupe: skip if same as last record in same refresh cycle
    if record_hash == _LAST_HEALTH_TIMELINE_HASH:
        return
    _LAST_HEALTH_TIMELINE_HASH = record_hash

    with _HEALTH_TIMELINE_LOCK:
        _HEALTH_TIMELINE.append(record)
        # Enforce max records in memory
        from backend.constants import HEALTH_TIMELINE_MAX_RECORDS
        while len(_HEALTH_TIMELINE) > HEALTH_TIMELINE_MAX_RECORDS:
            _HEALTH_TIMELINE.pop(0)

    # Write to JSONL file
    try:
        from backend.config import ensure_storage_dirs
        from backend.constants import HEALTH_TIMELINE_PATH, HEALTH_TIMELINE_MAX_RECORDS
        ensure_storage_dirs()
        with _HEALTH_TIMELINE_WRITE_LOCK:
            line = json.dumps(record, separators=(",", ":"), ensure_ascii=True)
            # Check current line count
            current_lines: list[str] = []
            if HEALTH_TIMELINE_PATH.exists():
                try:
                    current_lines = HEALTH_TIMELINE_PATH.read_text(encoding="utf-8").splitlines()
                except OSError:
                    current_lines = []
            if len(current_lines) >= HEALTH_TIMELINE_MAX_RECORDS:
                kept = current_lines[-(HEALTH_TIMELINE_MAX_RECORDS - 1):]
                content = "\n".join(kept) + "\n" + line + "\n"
                HEALTH_TIMELINE_PATH.write_text(content, encoding="utf-8")
            else:
                with HEALTH_TIMELINE_PATH.open("a", encoding="utf-8") as fh:
                    fh.write(line + "\n")
    except Exception:
        pass


def _load_health_timeline_from_disk() -> None:
    """Load health timeline records from JSONL on startup."""
    from backend.constants import HEALTH_TIMELINE_PATH, HEALTH_TIMELINE_MAX_RECORDS
    if not HEALTH_TIMELINE_PATH.exists():
        return
    try:
        loaded: list[dict[str, Any]] = []
        with HEALTH_TIMELINE_PATH.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                    if isinstance(record, dict) and record.get("timestamp"):
                        loaded.append(record)
                except (json.JSONDecodeError, ValueError):
                    continue  # Skip corrupt lines
        with _HEALTH_TIMELINE_LOCK:
            _HEALTH_TIMELINE[:] = loaded[-HEALTH_TIMELINE_MAX_RECORDS:]
    except OSError:
        pass


def build_health_timeline_payload(
    limit: int = 100,
    status_filter: str | None = None,
) -> dict[str, Any]:
    """Build GET /api/health-timeline response."""
    from backend.constants import HEALTH_TIMELINE_PATH, HEALTH_TIMELINE_MAX_RECORDS

    safe_limit = max(1, min(limit, 1000))
    timestamp = int(time.time())

    with _HEALTH_TIMELINE_LOCK:
        items = list(_HEALTH_TIMELINE)

    if status_filter and status_filter in ("good", "warning", "critical"):
        items = [item for item in items if item.get("status") == status_filter]

    total = len(items)
    returned = min(total, safe_limit)
    items = items[-returned:] if returned > 0 else []

    critical_count = sum(1 for item in items if item.get("status") == "critical")
    warning_count = sum(1 for item in items if item.get("status") == "warning")
    good_count = sum(1 for item in items if item.get("status") in ("good", "excellent"))

    return {
        "generatedAt": timestamp,
        "summary": {
            "total": total,
            "returned": returned,
            "critical": critical_count,
            "warning": warning_count,
            "good": good_count,
        },
        "retention": {
            "maxRecords": HEALTH_TIMELINE_MAX_RECORDS,
            "storagePath": _sanitize_storage_path(HEALTH_TIMELINE_PATH),
        },
        "items": items,
    }


def collect_metrics() -> dict[str, Any]:
    config = load_config()
    perf_config = config.get("performance", {})
    slow_threshold = float(perf_config.get("slowCollectorThresholdMs", 2000.0))
    generated_at = time.time()
    timestamp = int(generated_at)

    # Collect with timing
    collector_items: list[dict[str, Any]] = []
    results: dict[str, Any] = {}

    # Define collectors with timing wrapper
    def _run(collector_id: str, label: str, fn: Any, fallback: Any = None) -> Any:
        nonlocal collector_items
        item, result = collect_with_timing(
            collector_id, label, fn,
            fallback=fallback, slow_threshold_ms=slow_threshold,
        )
        collector_items.append(item)
        return result

    # Run all collectors
    watched_ports = _run("host_overview", "Host overview ports", lambda: collect_watched_ports(config),
                         fallback={"watched": [], "summary": {"count": 0, "open": 0, "closed": 0}})
    developer_services = _run("services", "Developer services", lambda: collect_developer_services(watched_ports["watched"]),
                              fallback={"services": [], "summary": {"count": 0, "active": 0, "inactive": 0}})
    heartbeats = _run("heartbeats", "Heartbeats", lambda: build_heartbeat_payload(),
                       fallback={"timestamp": 0, "entries": [], "summary": {"count": 0, "fresh": 0, "stale": 0, "error": 0, "warn": 0}})

    ping = _run("ping", "Ping", lambda: build_ping_payload(config),
                fallback={"available": False, "targets": [], "summary": {"count": 0, "reachable": 0, "unreachable": 0, "status": "unavailable"}, "checkedAt": 0, "nextRefreshAt": 30, "cacheAgeSeconds": 0, "cacheTtlSeconds": 30, "cached": False, "command": ""})
    memory = _run("memory", "Memory", lambda: collect_memory_metrics(),
                  fallback={"ram": {"percent": 0}, "swap": {"percent": 0}})
    temperatures_result = _run("temperatures", "Temperatures", lambda: collect_sensor_metrics(),
                               fallback=([], [], []))
    if isinstance(temperatures_result, tuple):
        temperatures, fans, sensor_notes = temperatures_result
    else:
        temperatures, fans, sensor_notes = [], [], []

    gpu_result = _run("gpu", "GPU", lambda: collect_gpu_metrics(),
                      fallback=([], [], []))
    if isinstance(gpu_result, tuple):
        gpu_metrics, gpu_temperatures, gpu_notes = gpu_result
    else:
        gpu_metrics, gpu_temperatures, gpu_notes = [], [], []

    gpu_process_result = _run("gpu_processes", "GPU processes", lambda: collect_gpu_process_metrics(gpu_metrics),
                              fallback=([], []))
    if isinstance(gpu_process_result, tuple):
        gpu_processes, gpu_process_notes = gpu_process_result
    else:
        gpu_processes, gpu_process_notes = [], []

    temperatures.extend(gpu_temperatures)
    disks = _run("disk", "Disk", lambda: collect_disk_metrics(), fallback=[])
    disks_with_health = [enrich_disk_with_health(disk) for disk in disks] if disks else []
    disk_io = _run("disk_io", "Disk I/O", lambda: collect_disk_io_metrics(), fallback=[])
    all_process_swap = _run("processes", "Processes", lambda: collect_process_swap_metrics(limit=None), fallback=[])
    process_swap = all_process_swap[:TOP_PROCESS_COUNT] if all_process_swap else []
    swap_by_pid = {process["pid"]: process["swap"] for process in all_process_swap} if all_process_swap else {}
    gpu_by_pid = build_gpu_process_summary_by_pid(gpu_processes) if gpu_processes else {}
    top_processes = _run("top_processes", "Top processes", lambda: collect_top_processes(swap_by_pid=swap_by_pid, gpu_by_pid=gpu_by_pid),
                         fallback=[])
    cpu = _run("cpu", "CPU", lambda: collect_cpu_metrics(),
               fallback={"totalPercent": 0, "perCorePercent": [], "frequencyMHz": None, "sampleAgeSeconds": 0})
    network = _run("network", "Network", lambda: collect_network_metrics(), fallback=[])
    power = _run("power", "Power", lambda: collect_power_metrics(),
                 fallback={"available": False, "summary": {}, "sources": []})

    load_avg = os.getloadavg()
    uptime_seconds = read_uptime_seconds()
    fan_control = _run("fans", "Fan control", lambda: query_nvidia_fan_control(config),
                       fallback={"available": False, "supported": False, "reason": "", "fanIds": [], "targets": [], "writeAllowed": False, "readOnly": True, "readOnlyReason": "", "mode": "unavailable", "curveService": {"exists": False, "active": False, "subState": "dead", "unitFileState": "disabled"}, "profile": "balanced", "profileLabel": "Balanced", "availableProfiles": [], "manualSpeed": 60, "safeRange": {"min": 35, "max": 90}, "advancedRange": {"min": 25, "max": 100}, "speedRange": {"min": 35, "max": 90}})

    automation = _run("automation", "Automation", lambda: build_automation_payload(config, now=timestamp),
                      fallback={"summary": {"totalRules": 0, "enabled": 0, "blocked": 0, "suggestions": 0}, "rules": [], "lastUpdatedTs": 0})
    alert_records = _run("alerts", "Alert records", lambda: build_alert_records(memory, disks, temperatures, gpu_metrics, config),
                         fallback=[])
    if alert_records:
        alerts_result = process_alert_records(alert_records)
        if isinstance(alerts_result, tuple):
            alerts, alert_history = alerts_result
        else:
            alerts, alert_history = ["No data"], []
    else:
        alerts, alert_history = ["No data"], []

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
    phase2_alerts = build_phase2_alerts(
        cpu, memory, disks, temperatures, gpu_metrics, config,
        fan_control, developer_services,
        now=timestamp,
    )
    sync_phase2_alerts_to_history(phase2_alerts, now=timestamp)
    cpu["thermal"] = cpu_thermal

    # Build collectorPerformance
    collector_perf = build_collector_performance(collector_items, slow_threshold, generated_at)

    # Save a snapshot for build_snapshot_payload() to consume (summary-only)
    with _LAST_COLLECTOR_PERFORMANCE_LOCK:
        _LAST_COLLECTOR_PERFORMANCE = copy.deepcopy(collector_perf)

    # Build cacheStatus for host overview and ping
    cache_status: dict[str, Any] = {}
    if isinstance(ping, dict):
        ping_cache_info: dict[str, Any] = {
            "cached": ping.get("cached", False),
            "cacheAgeSeconds": ping.get("cacheAgeSeconds", 0),
            "cacheTtlSeconds": ping.get("cacheTtlSeconds", 0),
        }
        cache_status["ping"] = ping_cache_info
    # Host overview cache status: pull actual metadata from build_host_overview_payload()
    try:
        host_overview_payload = build_host_overview_payload()
        host_meta = host_overview_payload.get("meta", {}) if isinstance(host_overview_payload, dict) else {}
        cache_status["hostOverview"] = {
            "cached": host_meta.get("cached", False),
            "cacheAgeSeconds": host_meta.get("cacheAgeSeconds", 0),
            "cacheTtlSeconds": host_meta.get("refreshSeconds", HOST_OVERVIEW_REFRESH_SECONDS),
        }
    except Exception:
        cache_status["hostOverview"] = {
            "cached": False,
            "cacheAgeSeconds": 0,
            "cacheTtlSeconds": HOST_OVERVIEW_REFRESH_SECONDS,
        }

    # Append health timeline record
    try:
        health_timeline_enabled = config.get("healthTimeline", {}).get("enabled", True)
        if health_timeline_enabled:
            record = _build_health_timeline_record(health, collector_perf, phase2_alerts, timestamp)
            _append_health_timeline(record)
    except Exception:
        pass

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
        "phase2Alerts": phase2_alerts,
        "auditLog": read_recent_audit_entries(),
        "notes": sensor_notes + gpu_notes + gpu_process_notes,
        # Phase 10 — New performance & cache fields (backward-compatible)
        "collectorPerformance": collector_perf,
        "cacheStatus": cache_status,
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
            metadata = collect_audit_log_metadata()
            self.respond_with_json({
                "entries": read_recent_audit_entries(),
                "metadata": metadata,
            })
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

        if parsed.path == "/api/alert-history":
            status_filter = (query.get("status") or [None])[0]
            try:
                limit_raw = int((query.get("limit") or ["50"])[0])
                limit = max(1, min(limit_raw, ALERT_HISTORY_MAX_RECORDS))
            except (ValueError, TypeError):
                limit = ALERT_HISTORY_DEFAULT_LIMIT
            if status_filter not in ("active", "resolved", None):
                status_filter = None
            self.respond_with_json(build_alert_history_payload(status_filter=status_filter, limit=limit))
            return

        if parsed.path == "/api/events":
            try:
                limit_raw = int((query.get("limit") or [str(DEFAULT_EVENT_LIMIT)])[0])
                limit = max(1, min(limit_raw, MAX_EVENT_LIMIT))
            except (ValueError, TypeError):
                limit = DEFAULT_EVENT_LIMIT
            self.respond_with_json(build_events_payload(limit=limit))
            return

        if parsed.path == "/api/automation":
            config = load_config()
            try:
                history_limit = max(1, min(int((query.get("historyLimit") or ["20"])[0]), 200))
            except (ValueError, TypeError):
                history_limit = 20
            self.respond_with_json(build_automation_payload_v2(config, history_limit=history_limit))
            return

        if parsed.path == "/api/audit-log/search":
            try:
                limit_raw = int((query.get("limit") or ["50"])[0])
                limit = max(1, min(limit_raw, 200))
            except (ValueError, TypeError):
                limit = 50
            type_filter = (query.get("type") or [None])[0]
            severity_filter = (query.get("severity") or [None])[0]
            q = (query.get("q") or [None])[0]
            try:
                since_raw = int((query.get("since") or ["0"])[0])
                since = max(0, since_raw) if since_raw > 0 else None
            except (ValueError, TypeError):
                since = None
            self.respond_with_json(build_audit_search_payload(
                limit=limit,
                type_filter=type_filter,
                severity_filter=severity_filter,
                q=q,
                since=since,
            ))
            return

        if parsed.path == "/api/notifications":
            config = load_config()
            status_filter = (query.get("status") or [None])[0]
            severity_filter = (query.get("severity") or [None])[0]
            try:
                limit_raw = int((query.get("limit") or [str(NOTIFICATION_DEFAULT_LIMIT)])[0])
                limit = max(1, min(limit_raw, NOTIFICATION_MAX_LIMIT))
            except (ValueError, TypeError):
                limit = NOTIFICATION_DEFAULT_LIMIT
            if status_filter and status_filter not in NOTIFICATION_STATUSES:
                status_filter = None
            if severity_filter and severity_filter not in NOTIFICATION_SEVERITIES:
                severity_filter = None
            self.respond_with_json(build_notification_payload(
                config,
                status_filter=status_filter,
                severity_filter=severity_filter,
                limit=limit,
            ))
            return

        if parsed.path == "/api/storage-status":
            self.respond_with_json(build_storage_status_payload())
            return

        if parsed.path == "/api/export/history":
            export_type = (query.get("type") or [""])[0]
            export_format = (query.get("format") or ["json"])[0]
            try:
                limit_raw = int((query.get("limit") or ["500"])[0])
                limit = max(1, min(limit_raw, 5000))
            except (ValueError, TypeError):
                limit = 500
            result = build_history_export_payload(export_type, export_format, limit=limit)
            if not result.get("ok", True):
                self.respond_with_json(result, status=HTTPStatus.BAD_REQUEST)
            else:
                self.respond_with_json(result)
            return

        if parsed.path == "/api/health-timeline":
            try:
                limit_raw = int((query.get("limit") or [str(HEALTH_TIMELINE_DEFAULT_LIMIT)])[0])
                limit = max(1, min(limit_raw, 1000))
            except (ValueError, TypeError):
                limit = HEALTH_TIMELINE_DEFAULT_LIMIT
            status_filter = (query.get("status") or [None])[0]
            if status_filter and status_filter not in ("good", "warning", "critical"):
                status_filter = None
            self.respond_with_json(build_health_timeline_payload(
                limit=limit, status_filter=status_filter,
            ))
            return

        if parsed.path == "/api/snapshot":
            config = load_config()
            cpu_metrics = collect_cpu_metrics()
            memory_metrics = collect_memory_metrics()
            disk_metrics = collect_disk_metrics()
            temperatures, _, _ = collect_sensor_metrics()
            gpu_metrics, gpu_temps, _ = collect_gpu_metrics()
            temperatures.extend(gpu_temps)
            fan_control = query_nvidia_fan_control(config)
            watched_ports = collect_watched_ports(config)
            dev_services = collect_developer_services(watched_ports["watched"])
            host_overview = build_host_overview_payload()
            alert_history_data = build_alert_history_payload(status_filter="active", limit=5)
            events_data = build_events_payload(limit=5)
            history_data = build_history_payload()
            audit_meta = collect_audit_log_rotation_metadata()
            automation_data = build_automation_payload_v2(config)
            audit_rotation_config = config.get("audit", {}).get("rotation", {})
            snapshot = build_snapshot_payload(
                cpu=cpu_metrics,
                memory=memory_metrics,
                disks=disk_metrics,
                temperatures=temperatures,
                gpu_metrics=gpu_metrics,
                fan_control=fan_control,
                developer_services=dev_services,
                config=config,
                host_overview=host_overview,
                alert_history_summary=alert_history_data.get("summary"),
                audit_log_summary={
                    "exists": audit_meta.get("exists", False),
                    "entries": audit_meta.get("entries", 0),
                    "totalApproxBytes": audit_meta.get("totalApproxBytes", 0),
                    "rotationRecommended": audit_meta.get("rotationRecommended", False),
                    "rotationReason": audit_meta.get("rotationReason"),
                },
                history_storage_summary={
                    "storagePath": str(HISTORY_LOG_PATH),
                    "entryCount": history_data.get("sampleCount", 0),
                    "maxEntries": METRIC_HISTORY_MAX_SAMPLES,
                    "retentionSeconds": METRIC_HISTORY_RETENTION_SECONDS,
                },
                recent_events_summary={
                    "total": events_data.get("summary", {}).get("total", 0),
                    "severity": events_data.get("summary", {}).get("severity", {}),
                },
            )
            snapshot["automationSummary"] = {
                "totalRules": automation_data.get("summary", {}).get("totalRules", 0),
                "enabled": automation_data.get("summary", {}).get("enabled", 0),
                "blocked": automation_data.get("summary", {}).get("blocked", 0),
                "suggestions": automation_data.get("summary", {}).get("suggestions", 0),
            }
            snapshot["auditSearchSummary"] = {
                "available": AUDIT_LOG_PATH.exists(),
                "totalApproxBytes": audit_meta.get("totalApproxBytes", 0),
                "entries": audit_meta.get("entries", 0),
            }
            snapshot["auditRotationPolicySummary"] = {
                "enabled": bool(audit_rotation_config.get("enabled", False)),
                "mode": str(audit_rotation_config.get("mode", "suggested")),
                "maxBytes": audit_rotation_config.get("maxBytes", 10485760),
                "maxEntries": audit_rotation_config.get("maxEntries", 5000),
                "keepArchives": audit_rotation_config.get("keepArchives", 5),
            }
            # Phase 5 — Notification summary in snapshot
            notif_summary = build_notification_summary(config)
            snapshot["notificationSummary"] = notif_summary.get("summary", {})
            snapshot["notificationCapabilitySummary"] = notif_summary.get("capability", {})
            snapshot["quietHoursSummary"] = notif_summary.get("quietHours", {})
            self.respond_with_json(snapshot)
            return

        super().do_GET()

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path not in {"/api/fan-control", "/api/config", "/api/v1/heartbeat", "/api/process-action", "/api/service-action", "/api/audit-log/rotate", "/api/automation/action", "/api/notifications/action", "/api/notifications/test"}:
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
            # Determine which top-level sections changed (backward-compatible)
            changed_sections: list[str] = []
            for key in payload:
                if isinstance(payload[key], dict) and key in current_config:
                    if payload[key] != current_config.get(key):
                        changed_sections.append(key)
                elif key not in current_config:
                    changed_sections.append(key)
            # Truncate large payloads in the audit log to prevent log bloat
            audit_payload = payload if len(json.dumps(payload)) <= 4096 else {"truncated": True, "size": len(json.dumps(payload))}
            append_audit_log("user", "config_update", "success", "Updated dashboard configuration.", audit_payload)
            response: dict[str, Any] = {"ok": True, "message": "Configuration saved.", "config": next_config}
            if changed_sections:
                response["changed"] = changed_sections
            self.respond_with_json(response)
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

        if parsed.path == "/api/audit-log/rotate":
            if not self.is_local_client():
                self.respond_with_json(
                    {"ok": False, "message": "Audit log rotation is restricted to localhost clients."},
                    status=HTTPStatus.FORBIDDEN,
                )
                return
            success, message, details = handle_audit_rotation()
            status = HTTPStatus.OK if success else HTTPStatus.CONFLICT
            self.respond_with_json({"ok": success, "message": message, "details": details}, status=status)
            return

        if parsed.path == "/api/automation/action":
            if not self.is_local_client():
                self.respond_with_json(
                    {"ok": False, "message": "Automation actions are restricted to localhost clients."},
                    status=HTTPStatus.FORBIDDEN,
                )
                return
            rule_id = str(payload.get("ruleId") or "").strip()
            action = str(payload.get("action") or "").strip().lower()
            if not rule_id or not action:
                self.respond_with_json(
                    {"ok": False, "message": "Both ruleId and action are required."},
                    status=HTTPStatus.BAD_REQUEST,
                )
                return
            if rule_id != "audit_log_rotation":
                self.respond_with_json(
                    {"ok": False, "message": f"Unknown rule: {rule_id}. Only 'audit_log_rotation' is supported."},
                    status=HTTPStatus.BAD_REQUEST,
                )
                return
            if action != "run_now":
                self.respond_with_json(
                    {"ok": False, "message": f"Unknown action: {action}. Only 'run_now' is supported."},
                    status=HTTPStatus.BAD_REQUEST,
                )
                return
            # Execute audit log rotation
            success, message, details = handle_audit_rotation()
            status_code = HTTPStatus.OK if success else HTTPStatus.CONFLICT
            # Write automation history event
            _automation_history_event(
                rule_id="audit_log_rotation",
                event_type="manual_run" if success else "failed",
                severity="info" if success else "warning",
                title="Audit log rotation" if success else "Audit log rotation failed",
                message=message,
                result="success" if success else "failed",
                reason=None if success else message,
                metadata=details,
            )
            self.respond_with_json({
                "ok": success,
                "message": message,
                "details": details,
            }, status=status_code)
            return

        if parsed.path == "/api/notifications/action":
            if not self.is_local_client():
                self.respond_with_json(
                    {"ok": False, "message": "Notification actions are restricted to localhost clients."},
                    status=HTTPStatus.FORBIDDEN,
                )
                return
            notification_id = str(payload.get("notificationId") or "").strip()
            action = str(payload.get("action") or "").strip().lower()
            if not notification_id:
                self.respond_with_json({"ok": False, "message": "notificationId is required."}, status=HTTPStatus.BAD_REQUEST)
                return
            try:
                duration_seconds_raw = payload.get("durationSeconds")
                duration_seconds = int(duration_seconds_raw) if duration_seconds_raw is not None else None
            except (ValueError, TypeError):
                duration_seconds = None
            result = handle_notification_action(notification_id, action, duration_seconds=duration_seconds)
            status = HTTPStatus.OK if result.get("ok") else HTTPStatus.BAD_REQUEST
            self.respond_with_json(result, status=status)
            return

        if parsed.path == "/api/notifications/test":
            if not self.is_local_client():
                self.respond_with_json(
                    {"ok": False, "message": "Notification test is restricted to localhost clients."},
                    status=HTTPStatus.FORBIDDEN,
                )
                return
            channel = str(payload.get("channel") or "dashboard").strip().lower()
            if channel not in ("dashboard", "desktop"):
                self.respond_with_json({"ok": False, "message": "Channel must be 'dashboard' or 'desktop'."}, status=HTTPStatus.BAD_REQUEST)
                return
            severity = str(payload.get("severity") or "info").strip().lower()
            if severity not in NOTIFICATION_SEVERITIES:
                severity = "info"
            title = str(payload.get("title") or "Test notification")[:NOTIFICATION_TEST_TITLE_MAX_LENGTH]
            message = str(payload.get("message") or "This is a test notification.")[:NOTIFICATION_TEST_MESSAGE_MAX_LENGTH]

            # Build an alert-like dict for dispatch
            alert = {
                "id": "test_notification",
                "dedupeKey": f"test_{_generate_notification_id()}",
                "category": "system",
                "severity": severity,
                "title": title,
                "message": message,
                "source": "user_test",
                "value": None,
                "threshold": None,
                "unit": "",
            }

            if channel == "desktop":
                config = load_config()
                provider_info = detect_desktop_notification_provider(config)
                if not provider_info["available"]:
                    self.respond_with_json({
                        "ok": False,
                        "message": f"Desktop notification provider is not available: {provider_info.get('reason', 'unknown')}",
                        "capabilities": {"desktopNotifications": provider_info},
                    }, status=HTTPStatus.SERVICE_UNAVAILABLE)
                    return

            record = dispatch_notification(alert, load_config(), channel=channel)
            append_audit_log(
                "user", "notification_test", "success",
                f"Test notification sent via {channel} (severity={severity}).",
                {"channel": channel, "severity": severity, "notificationId": record["id"]},
            )
            self.respond_with_json({
                "ok": True,
                "message": f"Test notification sent via {channel}.",
                "notification": record,
            })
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
    load_alert_history_from_disk()
    load_notification_history_from_disk()
    _load_health_timeline_from_disk()
    threading.Thread(target=automation_loop, name="automation-loop", daemon=True).start()


    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down dashboard...")
    finally:
        server.server_close()

    return 0
