from __future__ import annotations
import copy
from http import HTTPStatus
import json
import os
import threading
import time
from typing import Any

from backend.constants import *
from backend.utils import *
from backend.config import load_config, ensure_storage_dirs, clamp_int
import shutil

from backend.metrics.gpu import query_nvidia_fan_control, collect_gpu_metrics
from backend.metrics.host import collect_watched_ports, collect_developer_services

ALERT_LOCK = threading.Lock()
ALERT_HISTORY_LOCK = threading.Lock()
ALERT_HISTORY_FILE_LOCK = threading.Lock()
AUDIT_WRITE_LOCK = threading.Lock()
HISTORY_LOCK = threading.Lock()
HISTORY_WRITE_LOCK = threading.Lock()  # separate lock for disk writes to avoid blocking reads
HEARTBEAT_LOCK = threading.Lock()
AUTOMATION_LOCK = threading.Lock()


_alert_state: dict[str, str] = {}
_alert_history: list[dict[str, Any]] = []
_alert_emission_state: dict[str, int] = {}
_runtime_alerts: dict[str, dict[str, Any]] = {}
_metric_history_samples: list[dict[str, Any]] = []
_heartbeat_state: dict[str, dict[str, Any]] = {}
_automation_rules_state: dict[str, dict[str, Any]] = {}
_automation_thread_started = False

# Persistent alert history state
_persisted_alert_history: list[dict[str, Any]] = []


def load_alert_history_from_disk() -> None:
    """Load persisted alert history from alerts.jsonl on startup."""
    from backend.constants import ALERTS_LOG_PATH, ALERT_HISTORY_MAX_RECORDS
    if not ALERTS_LOG_PATH.exists():
        return
    try:
        loaded: list[dict[str, Any]] = []
        with ALERTS_LOG_PATH.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                    if isinstance(record, dict) and record.get("dedupeKey"):
                        loaded.append(record)
                except (json.JSONDecodeError, ValueError):
                    continue
        with ALERT_HISTORY_LOCK:
            _persisted_alert_history[:] = loaded[-ALERT_HISTORY_MAX_RECORDS:]
    except OSError:
        pass


def _write_persisted_alert(record: dict[str, Any]) -> None:
    """Append a single alert record to the JSONL file, enforcing max records."""
    from backend.constants import ALERTS_LOG_PATH, ALERT_HISTORY_MAX_RECORDS
    try:
        ensure_storage_dirs()
        with ALERT_HISTORY_FILE_LOCK:
            try:
                current_lines = ALERTS_LOG_PATH.read_text(encoding="utf-8").splitlines() if ALERTS_LOG_PATH.exists() else []
            except OSError:
                current_lines = []
            new_line = json.dumps(record, separators=(",", ":"), ensure_ascii=True)
            if len(current_lines) >= ALERT_HISTORY_MAX_RECORDS:
                kept = current_lines[-(ALERT_HISTORY_MAX_RECORDS - 1):]
                content = "\n".join(kept) + "\n" + new_line + "\n"
                ALERTS_LOG_PATH.write_text(content, encoding="utf-8")
            else:
                with ALERTS_LOG_PATH.open("a", encoding="utf-8") as fh:
                    fh.write(new_line + "\n")
    except Exception:
        pass


def sync_phase2_alerts_to_history(phase2_alerts: list[dict[str, Any]], now: int | None = None) -> list[dict[str, Any]]:
    """Synchronize current phase2 alerts with persistent alert history.

    Creates new records, updates existing (same dedupeKey), and resolves
    alerts that have disappeared. Returns the updated in-memory list.
    """
    timestamp = int(now if now is not None else time.time())
    current_keys: set[str] = set()

    with ALERT_HISTORY_LOCK:
        history = list(_persisted_alert_history)

        for alert in phase2_alerts:
            dedupe_key = alert.get("dedupeKey", alert.get("id", "")) or alert.get("id", "")
            if not dedupe_key:
                continue
            current_keys.add(dedupe_key)

            existing = next((r for r in history if r.get("dedupeKey") == dedupe_key), None)
            if existing:
                existing["lastSeenAt"] = timestamp
                existing["lastValue"] = alert.get("value")
                existing["occurrences"] = int(existing.get("occurrences", 1)) + 1
                existing["status"] = "active"
                existing["severity"] = alert.get("severity", "warning")
                existing["title"] = alert.get("title", existing["title"])
                existing["message"] = alert.get("message", existing["message"])
                existing["threshold"] = alert.get("threshold", existing.get("threshold"))
                existing["unit"] = alert.get("unit", existing.get("unit", ""))
                existing["suggestion"] = alert.get("suggestion", existing.get("suggestion", ""))
            else:
                record = {
                    "id": alert.get("id", dedupe_key),
                    "dedupeKey": dedupe_key,
                    "category": alert.get("category", "system"),
                    "severity": alert.get("severity", "warning"),
                    "title": alert.get("title", ""),
                    "message": alert.get("message", ""),
                    "firstSeenAt": alert.get("firstSeenAt", timestamp),
                    "lastSeenAt": timestamp,
                    "lastValue": alert.get("value"),
                    "threshold": alert.get("threshold"),
                    "unit": alert.get("unit", ""),
                    "occurrences": 1,
                    "status": "active",
                    "resolvedAt": None,
                    "suggestion": alert.get("suggestion", ""),
                }
                history.append(record)

        # Resolve alerts that are no longer present
        for record in history:
            if record.get("status") == "active" and record.get("dedupeKey") not in current_keys:
                record["status"] = "resolved"
                record["resolvedAt"] = timestamp

        # Remove stale resolved entries older than 7 days
        cutoff = timestamp - 604800
        history = [r for r in history if not (r.get("status") == "resolved" and (r.get("resolvedAt") or 0) < cutoff)]

        _persisted_alert_history[:] = history[-ALERT_HISTORY_MAX_RECORDS:]

    # Rewrite the entire file with the updated state
    try:
        ensure_storage_dirs()
        with ALERT_HISTORY_FILE_LOCK:
            content = "\n".join(
                json.dumps(r, separators=(",", ":"), ensure_ascii=True) for r in _persisted_alert_history
            ) + "\n"
            ALERTS_LOG_PATH.write_text(content, encoding="utf-8")
    except Exception:
        pass

    return list(_persisted_alert_history)


def build_alert_history_payload(
    status_filter: str | None = None,
    limit: int = ALERT_HISTORY_DEFAULT_LIMIT,
) -> dict[str, Any]:
    """Build the GET /api/alert-history response payload."""
    from backend.constants import ALERT_HISTORY_MAX_RECORDS
    with ALERT_HISTORY_LOCK:
        items = list(_persisted_alert_history)

    if status_filter == "active":
        items = [r for r in items if r.get("status") == "active"]
    elif status_filter == "resolved":
        items = [r for r in items if r.get("status") == "resolved"]

    # Sort by lastSeenAt descending
    items.sort(key=lambda r: r.get("lastSeenAt", 0), reverse=True)

    safe_limit = max(1, min(limit, ALERT_HISTORY_MAX_RECORDS))
    total = len(items)
    active_count = sum(1 for r in items if r.get("status") == "active")
    resolved_count = sum(1 for r in items if r.get("status") == "resolved")

    return {
        "generatedAt": int(time.time()),
        "summary": {
            "total": total,
            "active": active_count,
            "resolved": resolved_count,
        },
        "retention": {
            "maxRecords": ALERT_HISTORY_MAX_RECORDS,
        },
        "items": items[:safe_limit],
    }


def build_events_payload(limit: int = DEFAULT_EVENT_LIMIT) -> dict[str, Any]:
    """Build a combined events timeline from alerts, audit log, and diagnostics.

    Event model: id, type (alert|audit|diagnostic|system), severity, title,
    message, timestamp, source, metadata.

    Phase 8: Adds sources returned/scanLimited performance metadata.
    """
    timestamp = int(time.time())
    safe_limit = max(1, min(limit, MAX_EVENT_LIMIT))
    events: list[dict[str, Any]] = []

    # Track sources
    sources_found: dict[str, int] = {}
    scan_limited = False

    # Add alert history events (active and recently resolved)
    with ALERT_HISTORY_LOCK:
        alert_records = list(_persisted_alert_history)
    sources_found["alert_history"] = len(alert_records)
    for record in alert_records:
        events.append({
            "id": f"alert:{record.get('dedupeKey', record.get('id', 'unknown'))}",
            "type": "alert",
            "severity": record.get("severity", "info"),
            "title": record.get("title", "Alert"),
            "message": record.get("message", ""),
            "timestamp": record.get("lastSeenAt", 0),
            "source": record.get("category", "system"),
            "metadata": {
                "status": record.get("status", "active"),
                "occurrences": record.get("occurrences", 1),
                "unit": record.get("unit", ""),
            },
        })

    # Add audit log events (summarized, no full bodies)
    audit_entries = read_recent_audit_entries(limit=limit)
    sources_found["audit_log"] = len(audit_entries)
    for entry in audit_entries:
        events.append({
            "id": f"audit:{entry.get('ts', 0)}:{entry.get('action', 'unknown')}",
            "type": "audit",
            "severity": "info" if entry.get("result") in ("success",) else "warning",
            "title": entry.get("action", "Audit action"),
            "message": entry.get("message", ""),
            "timestamp": entry.get("ts", 0),
            "source": entry.get("actor", "system"),
            "metadata": {
                "action": entry.get("action", ""),
                "result": entry.get("result", ""),
            },
        })

    # Add diagnostic runtime alerts
    runtime_records = collect_runtime_alert_records()
    sources_found["runtime_alerts"] = len(runtime_records)
    for record in runtime_records:
        if record.get("severity") == "normal":
            continue
        events.append({
            "id": f"diagnostic:{record.get('source', 'unknown')}",
            "type": "diagnostic",
            "severity": "critical" if record.get("severity") == "critical" else "warning",
            "title": f"Runtime: {record.get('source', 'unknown')}",
            "message": record.get("message", ""),
            "timestamp": timestamp,
            "source": record.get("source", "system"),
            "metadata": {},
        })

    # Sort by timestamp descending
    events.sort(key=lambda e: e.get("timestamp", 0), reverse=True)

    # Check if scan was limited
    total_sources = sum(sources_found.values())
    if total_sources > limit * 3:
        scan_limited = True

    severity_counts: dict[str, int] = {}
    type_counts: dict[str, int] = {}
    for e in events:
        sev = e.get("severity", "info")
        severity_counts[sev] = severity_counts.get(sev, 0) + 1
        typ = e.get("type", "unknown")
        type_counts[typ] = type_counts.get(typ, 0) + 1

    return {
        "generatedAt": timestamp,
        "summary": {
            "total": len(events),
            "severity": severity_counts,
            "types": type_counts,
        },
        "performance": {
            "sourcesReturned": sources_found,
            "scanLimited": scan_limited,
        },
        "items": events[:safe_limit],
    }


def handle_audit_rotation() -> tuple[bool, str, dict[str, Any]]:
    """Handle audit log rotation: archive current log, create new empty log."""
    from backend.constants import AUDIT_LOG_PATH
    if not AUDIT_LOG_PATH.exists():
        return False, "Audit log does not exist; nothing to rotate.", {}

    try:
        # Read current log
        current_content = AUDIT_LOG_PATH.read_text(encoding="utf-8")
        if not current_content.strip():
            return False, "Audit log is empty; nothing to rotate.", {}

        # Create archive with timestamp
        archive_name = f"actions-{int(time.time())}.log"
        archive_path = AUDIT_LOG_PATH.with_name(archive_name)

        # Write archive (no data loss)
        archive_path.write_text(current_content, encoding="utf-8")

        # Create new empty log
        AUDIT_LOG_PATH.write_text("", encoding="utf-8")

        archive_size = archive_path.stat().st_size

        # Write rotation audit entry to the new log
        try:
            append_audit_log(
                "system",
                "audit_log_rotation",
                "success",
                f"Audit log rotated: {archive_name} created ({archive_size} bytes).",
                {"archiveName": archive_name, "archiveSizeBytes": archive_size},
            )
        except Exception:
            pass

        return True, f"Audit log rotated successfully. Archive: {archive_name} ({archive_size} bytes).", {
            "archiveName": archive_name,
            "archiveSizeBytes": archive_size,
        }
    except OSError as exc:
        return False, f"Audit log rotation failed: {exc.strerror or exc}.", {}


def collect_audit_log_metadata() -> dict[str, Any]:
    """Collect safe metadata about the audit log without exposing contents."""
    from backend.constants import AUDIT_LOG_PATH
    if not AUDIT_LOG_PATH.exists():
        return {
            "exists": False,
            "totalApproxBytes": 0,
            "entries": 0,
            "rotationRecommended": False,
            "oldestEntryAt": None,
            "newestEntryAt": None,
        }

    try:
        stat_info = AUDIT_LOG_PATH.stat()
        total_bytes = stat_info.st_size
        entries: list[dict[str, Any]] = []
        first_ts: int | None = None
        last_ts: int | None = None
        with AUDIT_LOG_PATH.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    parsed = json.loads(line)
                    if isinstance(parsed, dict):
                        entries.append(parsed)
                        ts = parsed.get("ts")
                        if isinstance(ts, (int, float)):
                            if first_ts is None or ts < first_ts:
                                first_ts = int(ts)
                            if last_ts is None or ts > last_ts:
                                last_ts = int(ts)
                except (json.JSONDecodeError, ValueError):
                    continue
        entry_count = len(entries)
        from backend.constants import AUDIT_LOG_ROTATION_MAX_ENTRIES, AUDIT_LOG_ROTATION_MAX_BYTES
        rotation_recommended = entry_count > AUDIT_LOG_ROTATION_MAX_ENTRIES or total_bytes > AUDIT_LOG_ROTATION_MAX_BYTES
        return {
            "exists": True,
            "totalApproxBytes": total_bytes,
            "entries": entry_count,
            "rotationRecommended": rotation_recommended,
            "oldestEntryAt": first_ts,
            "newestEntryAt": last_ts,
        }
    except OSError:
        return {
            "exists": True,
            "totalApproxBytes": 0,
            "entries": 0,
            "rotationRecommended": False,
            "oldestEntryAt": None,
            "newestEntryAt": None,
        }


def collect_audit_log_rotation_metadata() -> dict[str, Any]:
    """Extended audit log metadata with rotation readiness info."""
    from backend.constants import AUDIT_LOG_PATH, AUDIT_LOG_ROTATION_MAX_BYTES, AUDIT_LOG_ROTATION_MAX_ENTRIES, DATA_DIR
    base = collect_audit_log_metadata()
    if not base.get("exists"):
        base["rotationReason"] = None
        base["maxRecommendedBytes"] = AUDIT_LOG_ROTATION_MAX_BYTES
        base["archiveCandidates"] = []
        return base

    total_bytes = base.get("totalApproxBytes", 0)
    entry_count = base.get("entries", 0)

    reasons: list[str] = []
    if total_bytes > AUDIT_LOG_ROTATION_MAX_BYTES:
        reasons.append(f"file size ({total_bytes} bytes) exceeds {AUDIT_LOG_ROTATION_MAX_BYTES} bytes")
    if entry_count > AUDIT_LOG_ROTATION_MAX_ENTRIES:
        reasons.append(f"entry count ({entry_count}) exceeds {AUDIT_LOG_ROTATION_MAX_ENTRIES}")

    rotation_reason = "; ".join(reasons) if reasons else None

    # Discover archives
    archive_candidates: list[dict[str, Any]] = []
    try:
        for p in DATA_DIR.iterdir():
            if p.name.startswith("actions-") and p.name.endswith(".log") and p != AUDIT_LOG_PATH:
                archive_candidates.append({
                    "name": p.name,
                    "sizeBytes": p.stat().st_size,
                })
    except OSError:
        pass
    archive_candidates.sort(key=lambda a: a["name"], reverse=True)

    base["rotationReason"] = rotation_reason
    base["maxRecommendedBytes"] = AUDIT_LOG_ROTATION_MAX_BYTES
    base["archiveCandidates"] = archive_candidates[:10]
    return base


def normalize_heartbeat_payload(payload: dict[str, Any], now: int | None = None) -> dict[str, Any]:
    timestamp = int(now if now is not None else time.time())
    source = str(payload.get("source") or payload.get("agent") or payload.get("name") or "").strip()[:80]
    status = str(payload.get("status") or "ok").strip().lower()
    if status not in {"ok", "warn", "error", "idle", "running"}:
        status = "ok"
    message = str(payload.get("message") or "").strip()[:240]
    ttl_seconds = clamp_int(payload.get("ttlSeconds"), 5, MAX_HEARTBEAT_TTL_SECONDS, DEFAULT_HEARTBEAT_TTL_SECONDS)
    details = payload.get("details") if isinstance(payload.get("details"), dict) else {}
    return {
        "source": source,
        "status": status,
        "message": message,
        "ttlSeconds": ttl_seconds,
        "details": details,
        "lastSeenTs": timestamp,
    }


def purge_stale_heartbeats(now: int | None = None) -> None:
    timestamp = int(now if now is not None else time.time())
    stale_sources = [
        source
        for source, record in _heartbeat_state.items()
        if build_heartbeat_entry(record, now=timestamp)["stale"]
    ]
    for source in stale_sources:
        _heartbeat_state.pop(source, None)


def build_heartbeat_entry(record: dict[str, Any], now: int | None = None) -> dict[str, Any]:
    timestamp = int(now if now is not None else time.time())
    ttl_seconds = clamp_int(record.get("ttlSeconds"), 5, MAX_HEARTBEAT_TTL_SECONDS, DEFAULT_HEARTBEAT_TTL_SECONDS)
    last_seen_ts = clamp_int(record.get("lastSeenTs"), 0, 2**31 - 1, timestamp)
    stale_after_ts = last_seen_ts + ttl_seconds
    age_seconds = max(0, timestamp - last_seen_ts)
    is_stale = timestamp > stale_after_ts
    return {
        "source": str(record.get("source") or "unknown"),
        "status": str(record.get("status") or "ok"),
        "message": str(record.get("message") or ""),
        "ttlSeconds": ttl_seconds,
        "lastSeenTs": last_seen_ts,
        "staleAfterTs": stale_after_ts,
        "ageSeconds": age_seconds,
        "stale": is_stale,
        "state": "stale" if is_stale else "fresh",
        "details": record.get("details") if isinstance(record.get("details"), dict) else {},
    }


def upsert_heartbeat(payload: dict[str, Any], now: int | None = None) -> dict[str, Any]:
    normalized = normalize_heartbeat_payload(payload, now=now)
    if not normalized["source"]:
        raise ValueError("Heartbeat requires a non-empty 'source'.")

    with HEARTBEAT_LOCK:
        purge_stale_heartbeats(now=now)
        if normalized["source"] not in _heartbeat_state and len(_heartbeat_state) >= MAX_HEARTBEAT_ENTRIES:
            raise ValueError("Heartbeat registry is full. Remove stale entries or reuse an existing source.")
        _heartbeat_state[normalized["source"]] = normalized
        record = dict(_heartbeat_state[normalized["source"]])
    return build_heartbeat_entry(record, now=now)


def build_heartbeat_payload(now: int | None = None) -> dict[str, Any]:
    timestamp = int(now if now is not None else time.time())
    with HEARTBEAT_LOCK:
        purge_stale_heartbeats(now=timestamp)
        entries = [build_heartbeat_entry(dict(record), now=timestamp) for record in _heartbeat_state.values()]

    entries.sort(key=lambda item: (item["stale"], item["source"].lower()))
    return {
        "timestamp": timestamp,
        "entries": entries,
        "summary": {
            "count": len(entries),
            "fresh": sum(1 for item in entries if not item["stale"]),
            "stale": sum(1 for item in entries if item["stale"]),
            "error": sum(1 for item in entries if item["status"] == "error"),
            "warn": sum(1 for item in entries if item["status"] == "warn"),
        },
    }


def audit_entry(actor: str, action: str, result: str, message: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    timestamp = int(time.time())
    return {
        "ts": timestamp,
        "time": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(timestamp)),
        "actor": actor,
        "action": action,
        "result": result,
        "message": message,
        "payload": payload or {},
    }


def append_audit_log(actor: str, action: str, result: str, message: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    entry = audit_entry(actor, action, result, message, payload)
    try:
        ensure_storage_dirs()
        with AUDIT_WRITE_LOCK:
            with AUDIT_LOG_PATH.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry, ensure_ascii=True) + "\n")
    except OSError:
        entry["persistenceError"] = True
    return entry


def read_recent_audit_entries(limit: int = 12) -> list[dict[str, Any]]:
    if not AUDIT_LOG_PATH.exists():
        return []

    entries: list[dict[str, Any]] = []
    try:
        with AUDIT_LOG_PATH.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    parsed = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(parsed, dict):
                    entries.append(parsed)
    except OSError:
        return []

    return list(reversed(entries[-limit:]))


def normalize_alert_text(message: Any) -> str:
    return " ".join(str(message or "").strip().lower().split())


def build_alert_fingerprint(source: str, severity: str, message: str) -> str:
    return f"{source}|{severity}|{normalize_alert_text(message)}"


def record_runtime_alert(
    source: str,
    severity: str,
    message: str,
    value: Any = None,
    ttl_seconds: int = RUNTIME_ALERT_TTL_SECONDS,
    recovery_message: str | None = None,
    now: int | None = None,
) -> None:
    timestamp = int(now if now is not None else time.time())
    with ALERT_LOCK:
        _runtime_alerts[source] = {
            "source": source,
            "severity": severity,
            "message": str(message or "").strip(),
            "recoveryMessage": str(recovery_message or message or "").strip(),
            "value": value,
            "updatedTs": timestamp,
            "expiresAt": timestamp + max(0, int(ttl_seconds)),
        }


def clear_runtime_alert(source: str, recovery_message: str | None = None, now: int | None = None) -> None:
    timestamp = int(now if now is not None else time.time())
    with ALERT_LOCK:
        existing = _runtime_alerts.get(source)
        if not existing:
            return
        existing["severity"] = "normal"
        existing["updatedTs"] = timestamp
        existing["expiresAt"] = timestamp + RUNTIME_ALERT_RECOVERY_RETENTION_SECONDS
        if recovery_message:
            existing["recoveryMessage"] = str(recovery_message).strip()


def collect_runtime_alert_records(now: int | None = None) -> list[dict[str, Any]]:
    timestamp = int(now if now is not None else time.time())
    records: list[dict[str, Any]] = []
    stale_sources: list[str] = []

    with ALERT_LOCK:
        for source, entry in list(_runtime_alerts.items()):
            severity = str(entry.get("severity") or "normal")
            expires_at = clamp_int(entry.get("expiresAt"), 0, 2**31 - 1, timestamp)
            updated_ts = clamp_int(entry.get("updatedTs"), 0, 2**31 - 1, timestamp)

            if severity != "normal" and expires_at and timestamp >= expires_at:
                entry["severity"] = "normal"
                entry["updatedTs"] = timestamp
                entry["expiresAt"] = timestamp + RUNTIME_ALERT_RECOVERY_RETENTION_SECONDS
                severity = "normal"
                updated_ts = timestamp

            message = entry.get("message") if severity != "normal" else entry.get("recoveryMessage")
            records.append(
                {
                    "source": source,
                    "severity": severity,
                    "value": entry.get("value"),
                    "message": str(message or entry.get("message") or source),
                }
            )

            if severity == "normal" and timestamp - updated_ts >= RUNTIME_ALERT_RECOVERY_RETENTION_SECONDS:
                stale_sources.append(source)

        for source in stale_sources:
            _runtime_alerts.pop(source, None)

    return records


def build_alert_records(
    memory: dict[str, Any],
    disks: list[dict[str, Any]],
    temperatures: list[dict[str, Any]],
    gpus: list[dict[str, Any]],
    config: dict[str, Any],
) -> list[dict[str, Any]]:
    alerts_config = config["alerts"]
    records = collect_runtime_alert_records()

    gpu_temp = max((gpu["temperature"] for gpu in gpus), default=None)
    if gpu_temp is not None:
        severity = "normal"
        if gpu_temp >= alerts_config["gpuTempCritical"]:
            severity = "critical"
        elif gpu_temp >= alerts_config["gpuTempWarning"]:
            severity = "warning"
        records.append(
            {
                "source": "gpu_temp",
                "severity": severity,
                "value": gpu_temp,
                "message": f"GPU temperature is {gpu_temp}°C.",
            }
        )

    cpu_temps = [sensor["value"] for sensor in temperatures if sensor["category"] == "CPU"]
    if cpu_temps:
        cpu_temp = max(cpu_temps)
        severity = "normal"
        if cpu_temp >= alerts_config["cpuTempCritical"]:
            severity = "critical"
        elif cpu_temp >= alerts_config["cpuTempWarning"]:
            severity = "warning"
        records.append(
            {
                "source": "cpu_temp",
                "severity": severity,
                "value": cpu_temp,
                "message": f"CPU temperature is {cpu_temp:.1f}°C.",
            }
        )

    ram_percent = memory["ram"]["percent"]
    ram_severity = "normal"
    if ram_percent >= alerts_config["memoryCritical"]:
        ram_severity = "critical"
    elif ram_percent >= alerts_config["memoryWarning"]:
        ram_severity = "warning"
    records.append(
        {
            "source": "memory",
            "severity": ram_severity,
            "value": ram_percent,
            "message": f"RAM usage is {ram_percent:.1f}%.",
        }
    )

    for disk in disks:
        severity = "normal"
        if disk["percent"] >= alerts_config["diskCritical"]:
            severity = "critical"
        elif disk["percent"] >= alerts_config["diskWarning"]:
            severity = "warning"
        records.append(
            {
                "source": f"disk:{disk['mountpoint']}",
                "severity": severity,
                "value": disk["percent"],
                "message": f"Disk {disk['mountpoint']} is {disk['percent']}% full.",
            }
        )

    return records


def process_alert_records(records: list[dict[str, Any]]) -> tuple[list[str], list[dict[str, Any]]]:
    active_messages = [record["message"] for record in records if record["severity"] != "normal"]
    if not active_messages:
        active_messages = ["No immediate pressure detected. Metrics are within a normal range."]

    transitions: list[dict[str, Any]] = []
    cooldown_seconds = clamp_int(
        load_config().get("alerts", {}).get("cooldownSeconds"),
        0,
        3600,
        DEFAULT_ALERT_COOLDOWN_SECONDS,
    )
    timestamp = int(time.time())
    with ALERT_LOCK:
        if cooldown_seconds > 0:
            cutoff = timestamp - cooldown_seconds
            for fingerprint, recorded_ts in list(_alert_emission_state.items()):
                if recorded_ts < cutoff:
                    _alert_emission_state.pop(fingerprint, None)

        for record in records:
            source = record["source"]
            previous = _alert_state.get(source, "normal")
            current = record["severity"]
            _alert_state[source] = current
            if current == previous:
                continue

            fingerprint = build_alert_fingerprint(source, current, record["message"])
            previous_emission_ts = _alert_emission_state.get(fingerprint)
            if previous_emission_ts is not None and cooldown_seconds > 0 and timestamp - previous_emission_ts < cooldown_seconds:
                continue

            transition = {
                "ts": timestamp,
                "source": source,
                "previous": previous,
                "severity": current,
                "message": record["message"],
                "value": record.get("value"),
            }
            transitions.append(transition)
            _alert_emission_state[fingerprint] = timestamp
            _alert_history.append(transition)
            del _alert_history[:-ALERT_HISTORY_LIMIT]

    for transition in transitions:
        result = "recovery" if transition["severity"] == "normal" else transition["severity"]
        append_audit_log("system", "alert_transition", result, transition["message"], transition)
        if transition["severity"] == "critical":
            notify_alert("Linux Status Dashboard", transition["message"], "critical")
        elif transition["severity"] == "warning":
            notify_alert("Linux Status Dashboard", transition["message"], "normal")
        elif transition["previous"] != "normal":
            notify_alert("Linux Status Dashboard", f"Recovered: {transition['message']}", "low")

    return active_messages, list(reversed(_alert_history))


def build_metric_history_sample(
    timestamp: int,
    cpu: dict[str, Any],
    memory: dict[str, Any],
    network: list[dict[str, Any]],
    disk_io: list[dict[str, Any]],
    gpus: list[dict[str, Any]],
    fans: list[dict[str, Any]],
    fan_control: dict[str, Any],
) -> dict[str, Any]:
    return {
        "ts": timestamp,
        "cpuTotalPercent": round(float(cpu.get("totalPercent", 0.0)), 1),
        "memoryPercent": round(float(memory.get("ram", {}).get("percent", 0.0)), 1),
        "gpuTemp": gpus[0]["temperature"] if gpus else None,
        "networkRxBytesPerSecond": round(sum(float(item.get("rxBytesPerSecond", 0.0)) for item in network), 1),
        "networkTxBytesPerSecond": round(sum(float(item.get("txBytesPerSecond", 0.0)) for item in network), 1),
        "diskReadBytesPerSecond": round(sum(float(item.get("readBytesPerSecond", 0.0)) for item in disk_io), 1),
        "diskWriteBytesPerSecond": round(sum(float(item.get("writeBytesPerSecond", 0.0)) for item in disk_io), 1),
        "fanMaxRpm": max((int(item.get("rpm", 0)) for item in fans), default=0),
        "fanTargetPercent": fan_control.get("summaryTarget"),
        "fanMode": fan_control.get("mode", "unknown"),
        "fanProfile": fan_control.get("profile", ""),
    }


def _write_history_sample_to_disk(sample: dict[str, Any]) -> None:
    """Append a single history sample to the persistent JSONL file.

    Rotates the file if it grows beyond METRIC_HISTORY_MAX_SAMPLES lines.
    Failures are silently ignored to prevent disk I/O from impacting the main loop.
    """
    try:
        ensure_storage_dirs()
        with HISTORY_WRITE_LOCK:
            # Check current line count before appending
            try:
                current_lines = HISTORY_LOG_PATH.read_text(encoding="utf-8").splitlines() if HISTORY_LOG_PATH.exists() else []
            except OSError:
                current_lines = []

            new_line = json.dumps(sample, separators=(",", ":"))

            if len(current_lines) >= METRIC_HISTORY_MAX_SAMPLES:
                # Keep the most recent (MAX_SAMPLES - 1) and append new one
                kept = current_lines[-(METRIC_HISTORY_MAX_SAMPLES - 1):]
                content = "\n".join(kept) + "\n" + new_line + "\n"
                HISTORY_LOG_PATH.write_text(content, encoding="utf-8")
            else:
                with HISTORY_LOG_PATH.open("a", encoding="utf-8") as fh:
                    fh.write(new_line + "\n")
    except Exception:  # noqa: BLE001
        pass  # disk I/O failures must never propagate to the caller


def load_history_from_disk() -> None:
    """Load persisted metric history samples from disk into memory on startup.

    This prevents the history panel from being empty after a service restart.
    """
    if not HISTORY_LOG_PATH.exists():
        return
    try:
        lines = HISTORY_LOG_PATH.read_text(encoding="utf-8").splitlines()
        loaded: list[dict[str, Any]] = []
        cutoff = int(time.time()) - METRIC_HISTORY_RETENTION_SECONDS
        for line in lines:
            line = line.strip()
            if not line:
                continue
            try:
                sample = json.loads(line)
                if isinstance(sample, dict) and sample.get("ts", 0) >= cutoff:
                    loaded.append(sample)
            except json.JSONDecodeError:
                continue
        with HISTORY_LOCK:
            _metric_history_samples[:] = loaded[-METRIC_HISTORY_MAX_SAMPLES:]
    except OSError:
        pass


def append_metric_history_sample(sample: dict[str, Any]) -> None:
    cutoff = sample["ts"] - METRIC_HISTORY_RETENTION_SECONDS

    with HISTORY_LOCK:
        while _metric_history_samples and _metric_history_samples[0]["ts"] < cutoff:
            _metric_history_samples.pop(0)

        if _metric_history_samples and sample["ts"] - _metric_history_samples[-1]["ts"] < METRIC_HISTORY_MIN_INTERVAL_SECONDS:
            _metric_history_samples[-1] = sample
        else:
            _metric_history_samples.append(sample)
            # Persist to disk only when a new sample is truly appended
            _write_history_sample_to_disk(sample)

        if len(_metric_history_samples) > METRIC_HISTORY_MAX_SAMPLES:
            del _metric_history_samples[: len(_metric_history_samples) - METRIC_HISTORY_MAX_SAMPLES]



def get_metric_history_samples(limit: int = METRIC_HISTORY_MAX_SAMPLES) -> list[dict[str, Any]]:
    with HISTORY_LOCK:
        if limit <= 0:
            return []
        return [dict(item) for item in _metric_history_samples[-limit:]]


def read_recent_fan_events(limit: int = 12) -> list[dict[str, Any]]:
    return [
        entry
        for entry in read_recent_audit_entries(limit * 4)
        if entry.get("action") == "fan_mode_change"
    ][:limit]


def build_history_payload(limit: int = METRIC_HISTORY_MAX_SAMPLES) -> dict[str, Any]:
    from backend.constants import HISTORY_LOG_PATH, METRIC_HISTORY_MAX_SAMPLES, METRIC_HISTORY_RETENTION_SECONDS, DATA_DIR
    samples = get_metric_history_samples(limit)
    metadata: dict[str, Any] = {
        "storagePath": str(HISTORY_LOG_PATH),
        "entryCount": len(samples),
        "maxEntries": METRIC_HISTORY_MAX_SAMPLES,
        "retentionPolicy": f"last {METRIC_HISTORY_RETENTION_SECONDS}s or {METRIC_HISTORY_MAX_SAMPLES} samples",
        "retentionSeconds": METRIC_HISTORY_RETENTION_SECONDS,
    }

    # Find oldest and newest timestamps
    timestamps = [s.get("ts", 0) for s in samples if s.get("ts")]
    if timestamps:
        metadata["oldestEntryAt"] = min(timestamps)
        metadata["newestEntryAt"] = max(timestamps)
    else:
        metadata["oldestEntryAt"] = None
        metadata["newestEntryAt"] = None

    # Check file size warning
    try:
        if HISTORY_LOG_PATH.exists():
            file_size = HISTORY_LOG_PATH.stat().st_size
            if file_size > 5 * 1024 * 1024:  # 5MB warning threshold
                metadata["sizeWarning"] = f"File is {file_size / 1024 / 1024:.1f} MB"
            else:
                metadata["sizeWarning"] = None
        else:
            metadata["sizeWarning"] = None
    except OSError:
        metadata["sizeWarning"] = None

    return {
        "metadata": metadata,
        "retentionSeconds": METRIC_HISTORY_RETENTION_SECONDS,
        "sampleCount": len(samples),
        "samples": samples,
        "fanEvents": read_recent_fan_events(),
    }


def validate_service_action_payload(payload: dict[str, Any]) -> tuple[str, str]:
    """Validate service action payload against allowlist."""
    service_id = str(payload.get("serviceId") or "").strip()
    if not service_id:
        raise ValueError("Service action requires a serviceId.")

    if service_id not in SERVICE_ACTION_ALLOWLIST:
        raise ValueError(f"Service {service_id} is not in the allowlist.")

    action = str(payload.get("action") or "").strip().lower()
    if not action:
        raise ValueError("Service action requires an action.")

    service_config = SERVICE_ACTION_ALLOWLIST[service_id]
    allowed_actions = service_config.get("actions", [])
    if action not in allowed_actions:
        raise ValueError(f"Action {action} is not allowed for service {service_id}. Allowed: {allowed_actions}")

    return service_id, action


def handle_service_action(
    payload: dict[str, Any],
) -> tuple[bool, HTTPStatus, dict[str, Any]]:
    """Handle safe service action (start/stop/restart user or allowed system services)."""
    try:
        service_id, action = validate_service_action_payload(payload)
    except ValueError as exc:
        return False, HTTPStatus.BAD_REQUEST, {"ok": False, "message": str(exc)}

    service_config = SERVICE_ACTION_ALLOWLIST[service_id]
    scope = service_config.get("scope", "user")
    unit_name = service_config.get("unit", "")
    audit_payload = {"serviceId": service_id, "action": action, "unit": unit_name, "scope": scope}

    if scope == "user":
        state = systemctl_user_show(unit_name, ["LoadState", "ActiveState", "SubState", "UnitFileState"])
    else:
        state = systemctl_show(unit_name, ["LoadState", "ActiveState", "SubState", "UnitFileState"], scope="system")

    if state.get("LoadState") in {"", "not-found"}:
        message = f"Service action blocked: {unit_name} is not installed for this {scope} session."
        append_audit_log("user", "service_action", "blocked", message, audit_payload)
        return False, HTTPStatus.CONFLICT, {"ok": False, "message": message}

    if scope == "user":
        command = ["systemctl", "--user", action, unit_name]
    else:
        command = ["sudo", "-n", "systemctl", action, unit_name]

    process = run_process(command)

    if not process or process.returncode != 0:
        error_text = (process.stderr or process.stdout).strip() if process else "systemctl is unavailable"
        message = f"Service action failed for {service_id}: {error_text or f'Unable to {action} {unit_name}.'}"
        append_audit_log("user", "service_action", "failure", message, audit_payload)
        return False, HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "message": message}

    message = f"Successfully executed {action} on {unit_name}."
    append_audit_log("user", "service_action", "success", message, audit_payload)

    config = load_config()
    port_rows = collect_watched_ports(config)["watched"]
    updated_services = collect_developer_services(port_rows)
    updated_service = next((s for s in updated_services["services"] if s["id"] == service_id), None)

    return True, HTTPStatus.OK, {
        "ok": True,
        "message": message,
        "service": updated_service,
        "developer": {"services": updated_services},
    }


def automation_rule_state_defaults() -> dict[str, Any]:
    return {
        "consecutiveHits": 0,
        "lastTriggeredTs": 0,
        "lastEvaluatedTs": 0,
        "lastResult": "idle",
        "lastMessage": "Automation is standing by.",
        "lastGpuTemp": None,
    }


def evaluate_automation_rules(
    config: dict[str, Any],
    fan_control: dict[str, Any],
    gpus: list[dict[str, Any]],
    now: int | None = None,
    disks: list[dict[str, Any]] | None = None,
) -> bool:
    timestamp = int(now if now is not None else time.time())
    automation_config = config.get("automation", {}) if isinstance(config.get("automation"), dict) else {}
    
    # 1. Fan Curve Config
    fan_rule_config = automation_config.get("fanCurveSelfHeal", {}) if isinstance(automation_config.get("fanCurveSelfHeal"), dict) else {}
    fan_enabled = bool(fan_rule_config.get("enabled", True))
    fan_cooldown = clamp_int(
        fan_rule_config.get("cooldownSeconds"),
        AUTOMATION_MIN_COOLDOWN_SECONDS,
        AUTOMATION_MAX_COOLDOWN_SECONDS,
        DEFAULT_CONFIG["automation"]["fanCurveSelfHeal"]["cooldownSeconds"],
    )
    gpu_warning_gate = clamp_int(
        config.get("alerts", {}).get("gpuTempWarning"),
        1,
        100,
        DEFAULT_CONFIG["alerts"]["gpuTempWarning"],
    )
    primary_gpu_temp = max(
        (int(gpu.get("temperature")) for gpu in gpus if isinstance(gpu.get("temperature"), (int, float))),
        default=None,
    )
    curve_service = fan_control.get("curveService") if isinstance(fan_control.get("curveService"), dict) else {}
    curve_mode = fan_control.get("mode") == "curve"
    service_exists = bool(curve_service.get("exists"))
    service_active = bool(curve_service.get("active"))
    unhealthy_fan = curve_mode and service_exists and not service_active and primary_gpu_temp is not None and primary_gpu_temp >= gpu_warning_gate

    # 2. Disk Space Config
    disk_rule_config = automation_config.get("diskSpaceAlert", {}) if isinstance(automation_config.get("diskSpaceAlert"), dict) else {}
    disk_enabled = bool(disk_rule_config.get("enabled", True))
    disk_cooldown = clamp_int(
        disk_rule_config.get("cooldownSeconds"),
        AUTOMATION_MIN_COOLDOWN_SECONDS,
        AUTOMATION_MAX_COOLDOWN_SECONDS,
        DEFAULT_CONFIG["automation"]["diskSpaceAlert"]["cooldownSeconds"],
    )
    disk_critical_gate = clamp_int(
        config.get("alerts", {}).get("diskCritical"),
        1,
        100,
        DEFAULT_CONFIG["alerts"]["diskCritical"],
    )
    
    if disks is None:
        try:
            from backend.metrics.disk import collect_disk_metrics
            disks = collect_disk_metrics()
        except ImportError:
            disks = []
            
    unhealthy_disks = [d for d in (disks or []) if d.get("percent", 0) >= disk_critical_gate]
    is_disk_unhealthy = len(unhealthy_disks) > 0

    rules_definition = [
        {
            "id": "fanCurveSelfHeal",
            "label": "Fan-curve self-heal",
            "enabled": fan_enabled,
            "cooldown": fan_cooldown,
            "unhealthy": unhealthy_fan,
            "idle_check": not curve_mode,
            "idle_message": "Curve mode is not selected; automation is standing by.",
            "unsupported_check": not service_exists,
            "unsupported_message": "Curve helper service is unavailable on this host.",
            "healthy_check": service_active,
            "healthy_message": "Curve helper is running normally.",
            "watching_check": primary_gpu_temp is None or primary_gpu_temp < gpu_warning_gate,
            "watching_message": "Curve helper is inactive, but GPU temperature is unavailable." if primary_gpu_temp is None else f"Curve helper is inactive, but GPU temperature {primary_gpu_temp}°C is below the {gpu_warning_gate}°C self-heal gate.",
            "trigger_action": lambda: handle_service_action({"serviceId": "nvidia-fan-curve", "action": "restart"}),
            "success_message": "Fan-curve self-heal attempted a restart.",
            "alert_key": "automation_fan_curve_self_heal",
            "audit_action": "fan_curve_self_heal",
            "audit_payload": lambda: {"action": "restart_service", "serviceId": "nvidia-fan-curve"}
        },
        {
            "id": "diskSpaceAlert",
            "label": "Disk space alert",
            "enabled": disk_enabled,
            "cooldown": disk_cooldown,
            "unhealthy": is_disk_unhealthy,
            "idle_check": False,
            "idle_message": "",
            "unsupported_check": disks is None or len(disks) == 0,
            "unsupported_message": "Disk metrics are unavailable on this host.",
            "healthy_check": not is_disk_unhealthy,
            "healthy_message": "Disk space usage is within safe limits.",
            "watching_check": False,
            "watching_message": "",
            "trigger_action": lambda: (True, HTTPStatus.OK, {"message": f"Disk space alert triggered for critical thresholds (mountpoints: {', '.join([d.get('mountpoint', '') for d in unhealthy_disks])})"}) if unhealthy_disks else (False, HTTPStatus.INTERNAL_SERVER_ERROR, {}),
            "success_message": f"Critical disk space usage detected! Mountpoints: {', '.join([d.get('mountpoint', '') for d in unhealthy_disks])}",
            "alert_key": "automation_disk_space_alert",
            "audit_action": "disk_space_alert",
            "audit_payload": lambda: {"event": "critical_disk_space", "threshold": disk_critical_gate, "mountpoints": [d.get("mountpoint", "") for d in unhealthy_disks]}
        }
    ]

    action_triggered = False
    
    with AUTOMATION_LOCK:
        for r in rules_definition:
            rule_id = r["id"]
            r_enabled = r["enabled"]
            r_cooldown = r["cooldown"]
            
            state = _automation_rules_state.setdefault(rule_id, automation_rule_state_defaults())
            state["lastEvaluatedTs"] = timestamp
            if rule_id == "fanCurveSelfHeal":
                state["lastGpuTemp"] = primary_gpu_temp
                
            cooldown_remaining = 0
            if state.get("lastTriggeredTs"):
                cooldown_remaining = max(0, r_cooldown - (timestamp - int(state["lastTriggeredTs"])))
                
            if not r_enabled:
                state["consecutiveHits"] = 0
                state["lastResult"] = "disabled"
                state["lastMessage"] = f"{r['label']} is disabled."
                clear_runtime_alert(r["alert_key"], f"{r['label']} is disabled.")
            elif r.get("idle_check"):
                state["consecutiveHits"] = 0
                state["lastResult"] = "idle"
                state["lastMessage"] = r["idle_message"]
                clear_runtime_alert(r["alert_key"], f"{r['label']} path is standing by.")
            elif r.get("unsupported_check"):
                state["consecutiveHits"] = 0
                state["lastResult"] = "unavailable"
                state["lastMessage"] = r["unsupported_message"]
                record_runtime_alert(
                    r["alert_key"],
                    "warning",
                    state["lastMessage"],
                    ttl_seconds=r_cooldown,
                    recovery_message=f"{r['label']} path recovered.",
                    now=timestamp,
                )
            elif r.get("healthy_check"):
                state["consecutiveHits"] = 0
                state["lastResult"] = "healthy"
                state["lastMessage"] = r["healthy_message"]
                clear_runtime_alert(r["alert_key"], f"{r['label']} path recovered.")
            elif r.get("watching_check"):
                state["consecutiveHits"] = 0
                state["lastResult"] = "watching"
                state["lastMessage"] = r["watching_message"]
                clear_runtime_alert(r["alert_key"], f"{r['label']} path recovered.")
            else:
                state["consecutiveHits"] = int(state.get("consecutiveHits", 0)) + 1
                if cooldown_remaining > 0:
                    state["lastResult"] = "cooldown"
                    state["lastMessage"] = f"Waiting {cooldown_remaining}s before another action/notification attempt."
                    record_runtime_alert(
                        r["alert_key"],
                        "warning",
                        state["lastMessage"],
                        ttl_seconds=cooldown_remaining,
                        recovery_message=f"{r['label']} path recovered.",
                        now=timestamp,
                    )
                elif state["consecutiveHits"] < AUTOMATION_FAN_CURVE_TRIGGER_SAMPLES:
                    state["lastResult"] = "watching"
                    state["lastMessage"] = (
                        f"Detected {state['consecutiveHits']}/{AUTOMATION_FAN_CURVE_TRIGGER_SAMPLES} consecutive unhealthy {r['label']} samples."
                    )
                    record_runtime_alert(
                        r["alert_key"],
                        "warning",
                        state["lastMessage"],
                        ttl_seconds=r_cooldown,
                        recovery_message=f"{r['label']} path recovered.",
                        now=timestamp,
                    )
                else:
                    success, _, response = r["trigger_action"]()
                    state["lastTriggeredTs"] = timestamp
                    state["consecutiveHits"] = 0
                    state["lastResult"] = "triggered" if success else "error"
                    state["lastMessage"] = response.get("message") or r["success_message"]
                    
                    append_audit_log(
                        actor="system",
                        action=r["audit_action"],
                        result="success" if success else "failure",
                        message=state["lastMessage"],
                        payload=r["audit_payload"](),
                    )
                    
                    if rule_id == "fanCurveSelfHeal" and success:
                        action_triggered = True
                        
                    record_runtime_alert(
                        r["alert_key"],
                        "warning",
                        state["lastMessage"],
                        ttl_seconds=r_cooldown,
                        recovery_message=f"{r['label']} path recovered.",
                        now=timestamp,
                    )

    # 3. Anomali Tespiti (A3)
    history_samples = get_metric_history_samples(limit=30)
    if len(history_samples) >= 30:
        import math
        
        # CPU Anomali
        cpu_vals = [s.get("cpuTotalPercent", 0.0) for s in history_samples if s.get("cpuTotalPercent") is not None]
        if len(cpu_vals) >= 30:
            cpu_mean = sum(cpu_vals) / len(cpu_vals)
            cpu_variance = sum((x - cpu_mean) ** 2 for x in cpu_vals) / len(cpu_vals)
            cpu_stddev = math.sqrt(cpu_variance)
            
            latest_cpu = cpu_vals[-1]
            effective_stddev = max(cpu_stddev, 1.0)
            if latest_cpu > cpu_mean + 3 * effective_stddev and latest_cpu > 40.0:
                record_runtime_alert(
                    "anomaly_cpu_spike",
                    "warning",
                    f"Anomaly detected: CPU usage spike ({latest_cpu}% is significantly higher than rolling 15m average of {cpu_mean:.1f}%).",
                    ttl_seconds=300,
                    recovery_message="CPU usage returned to normal rolling range.",
                    now=timestamp,
                )
            else:
                clear_runtime_alert("anomaly_cpu_spike", "CPU usage returned to normal rolling range.")
                
        # GPU Anomali
        gpu_vals = [s.get("gpuTemp", 0) for s in history_samples if s.get("gpuTemp") is not None]
        if len(gpu_vals) >= 30:
            gpu_mean = sum(gpu_vals) / len(gpu_vals)
            gpu_variance = sum((x - gpu_mean) ** 2 for x in gpu_vals) / len(gpu_vals)
            gpu_stddev = math.sqrt(gpu_variance)
            
            latest_gpu = gpu_vals[-1]
            effective_gpu_stddev = max(gpu_stddev, 1.0)
            if latest_gpu > gpu_mean + 3 * effective_gpu_stddev and latest_gpu > 50:
                record_runtime_alert(
                    "anomaly_gpu_temp_spike",
                    "warning",
                    f"Anomaly detected: GPU temperature spike ({latest_gpu}°C is significantly higher than rolling 15m average of {gpu_mean:.1f}°C).",
                    ttl_seconds=300,
                    recovery_message="GPU temperature returned to normal rolling range.",
                    now=timestamp,
                )
            else:
                clear_runtime_alert("anomaly_gpu_temp_spike", "GPU temperature returned to normal rolling range.")

    return action_triggered


def build_automation_payload(config: dict[str, Any], now: int | None = None) -> dict[str, Any]:
    timestamp = int(now if now is not None else time.time())
    automation_config = config.get("automation", {}) if isinstance(config.get("automation"), dict) else {}
    
    fan_config = automation_config.get("fanCurveSelfHeal", {}) if isinstance(automation_config.get("fanCurveSelfHeal"), dict) else {}
    fan_enabled = bool(fan_config.get("enabled", True))
    fan_cooldown = clamp_int(
        fan_config.get("cooldownSeconds"),
        AUTOMATION_MIN_COOLDOWN_SECONDS,
        AUTOMATION_MAX_COOLDOWN_SECONDS,
        DEFAULT_CONFIG["automation"]["fanCurveSelfHeal"]["cooldownSeconds"],
    )
    gpu_warning_gate = clamp_int(
        config.get("alerts", {}).get("gpuTempWarning"),
        1,
        100,
        DEFAULT_CONFIG["alerts"]["gpuTempWarning"],
    )

    disk_config = automation_config.get("diskSpaceAlert", {}) if isinstance(automation_config.get("diskSpaceAlert"), dict) else {}
    disk_enabled = bool(disk_config.get("enabled", True))
    disk_cooldown = clamp_int(
        disk_config.get("cooldownSeconds"),
        AUTOMATION_MIN_COOLDOWN_SECONDS,
        AUTOMATION_MAX_COOLDOWN_SECONDS,
        DEFAULT_CONFIG["automation"]["diskSpaceAlert"]["cooldownSeconds"],
    )
    disk_critical_gate = clamp_int(
        config.get("alerts", {}).get("diskCritical"),
        1,
        100,
        DEFAULT_CONFIG["alerts"]["diskCritical"],
    )

    with AUTOMATION_LOCK:
        fan_state = _automation_rules_state.setdefault("fanCurveSelfHeal", automation_rule_state_defaults())
        fan_cooldown_remaining = max(0, fan_cooldown - (timestamp - int(fan_state["lastTriggeredTs"]))) if fan_state.get("lastTriggeredTs") else 0
        fan_status = str(fan_state.get("lastResult") or ("disabled" if not fan_enabled else "idle"))
        fan_message = str(fan_state.get("lastMessage") or ("Fan-curve self-heal is disabled." if not fan_enabled else "Automation is standing by."))

        fan_payload = {
            "id": "fanCurveSelfHeal",
            "label": "Fan-curve self-heal",
            "enabled": fan_enabled,
            "status": fan_status,
            "consecutiveHits": int(fan_state.get("consecutiveHits", 0)),
            "triggerSamples": AUTOMATION_FAN_CURVE_TRIGGER_SAMPLES,
            "cooldownSeconds": fan_cooldown,
            "cooldownRemainingSeconds": fan_cooldown_remaining,
            "lastTriggeredTs": int(fan_state.get("lastTriggeredTs", 0) or 0),
            "lastEvaluatedTs": int(fan_state.get("lastEvaluatedTs", timestamp)),
            "lastResult": fan_status,
            "lastMessage": fan_message,
            "lastGpuTemp": fan_state.get("lastGpuTemp"),
            "gpuWarningThreshold": gpu_warning_gate,
            "serviceId": "nvidia-fan-curve",
            "action": "restart",
        }

        disk_state = _automation_rules_state.setdefault("diskSpaceAlert", automation_rule_state_defaults())
        disk_cooldown_remaining = max(0, disk_cooldown - (timestamp - int(disk_state["lastTriggeredTs"]))) if disk_state.get("lastTriggeredTs") else 0
        disk_status = str(disk_state.get("lastResult") or ("disabled" if not disk_enabled else "idle"))
        disk_message = str(disk_state.get("lastMessage") or ("Disk space alert is disabled." if not disk_enabled else "Disk space usage is within safe limits."))

        disk_payload = {
            "id": "diskSpaceAlert",
            "label": "Disk space alert",
            "enabled": disk_enabled,
            "status": disk_status,
            "consecutiveHits": int(disk_state.get("consecutiveHits", 0)),
            "triggerSamples": AUTOMATION_FAN_CURVE_TRIGGER_SAMPLES,
            "cooldownSeconds": disk_cooldown,
            "cooldownRemainingSeconds": disk_cooldown_remaining,
            "lastTriggeredTs": int(disk_state.get("lastTriggeredTs", 0) or 0),
            "lastEvaluatedTs": int(disk_state.get("lastEvaluatedTs", timestamp)),
            "lastResult": disk_status,
            "lastMessage": disk_message,
            "diskCriticalThreshold": disk_critical_gate,
        }

    active_messages = []
    if fan_enabled:
        active_messages.append(fan_message)
    if disk_enabled:
        active_messages.append(disk_message)
    summary = " • ".join(active_messages) if active_messages else "Automation is disabled."

    return {
        "summary": summary,
        "rules": [fan_payload, disk_payload],
        "lastUpdatedTs": timestamp,
    }


# ===== Phase 4 — Automation Rule Registry =====

def build_automation_rule_registry(config: dict[str, Any], now: int | None = None) -> list[dict[str, Any]]:
    """Build read-only automation rule registry with status derived from existing state."""
    timestamp = int(now if now is not None else time.time())
    automation_config = config.get("automation", {}) if isinstance(config.get("automation"), dict) else {}
    audit_config = config.get("audit", {}) if isinstance(config.get("audit"), dict) else {}
    rotation_config = audit_config.get("rotation", {}) if isinstance(audit_config.get("rotation"), dict) else {}
    alerts_config = config.get("alerts", {}) if isinstance(config.get("alerts"), dict) else {}

    registry: list[dict[str, Any]] = []

    # Rule 1: audit_log_rotation
    rotation_enabled = bool(rotation_config.get("enabled", False))
    rotation_mode = str(rotation_config.get("mode", "suggested"))
    registry.append(_build_registry_entry(
        rule_id="audit_log_rotation",
        label="Audit log rotation",
        category="maintenance",
        enabled=rotation_enabled,
        mode=rotation_mode,
        is_risky=True,
        cooldown_seconds=86400,
        requires_localhost=True,
        description="Archive and rotate the audit log when it exceeds configured size or entry limits.",
        config=config,
        now=timestamp,
    ))

    # Rule 2: alert_history_retention
    registry.append(_build_registry_entry(
        rule_id="alert_history_retention",
        label="Alert history retention",
        category="maintenance",
        enabled=True,
        mode="automatic",
        is_risky=False,
        cooldown_seconds=3600,
        requires_localhost=False,
        description="Prune expired resolved alerts from history file automatically.",
        config=config,
        now=timestamp,
    ))

    # Rule 3: metric_history_retention
    registry.append(_build_registry_entry(
        rule_id="metric_history_retention",
        label="Metric history retention",
        category="maintenance",
        enabled=True,
        mode="automatic",
        is_risky=False,
        cooldown_seconds=3600,
        requires_localhost=False,
        description="Rotate metric history JSONL file when it exceeds configured maximum samples.",
        config=config,
        now=timestamp,
    ))

    # Rule 4: doctor_issue_detection
    registry.append(_build_registry_entry(
        rule_id="doctor_issue_detection",
        label="Doctor issue detection",
        category="monitoring",
        enabled=True,
        mode="automatic",
        is_risky=False,
        cooldown_seconds=300,
        requires_localhost=False,
        description="Evaluate system state and generate doctor issues for diagnostic visibility.",
        config=config,
        now=timestamp,
    ))

    # Rule 5: audit_log_size_warning
    registry.append(_build_registry_entry(
        rule_id="audit_log_size_warning",
        label="Audit log size warning",
        category="monitoring",
        enabled=True,
        mode="automatic",
        is_risky=False,
        cooldown_seconds=3600,
        requires_localhost=False,
        description="Check audit log size and warn when it approaches configured limits.",
        config=config,
        now=timestamp,
    ))

    # Rule 6: history_size_warning
    registry.append(_build_registry_entry(
        rule_id="history_size_warning",
        label="History file size warning",
        category="monitoring",
        enabled=True,
        mode="automatic",
        is_risky=False,
        cooldown_seconds=3600,
        requires_localhost=False,
        description="Check metric history file size and warn when it exceeds threshold.",
        config=config,
        now=timestamp,
    ))

    return registry


def _build_registry_entry(
    rule_id: str,
    label: str,
    category: str,
    enabled: bool,
    mode: str,
    is_risky: bool,
    cooldown_seconds: int,
    requires_localhost: bool,
    description: str,
    config: dict[str, Any],
    now: int,
) -> dict[str, Any]:
    """Build a single registry entry with derived status."""
    # Derive status from existing state
    status = "idle"
    last_result = "idle"
    last_message = "Standing by."
    last_run_at: int | None = None
    blocked_reason: str | None = None

    from backend.constants import AUTOMATION_HISTORY_MAX_RECORDS

    audit_meta = collect_audit_log_metadata()
    history_meta: dict[str, Any] = {}
    try:
        from backend.constants import HISTORY_LOG_PATH
        if HISTORY_LOG_PATH.exists():
            history_meta = {
                "exists": True,
                "sizeBytes": HISTORY_LOG_PATH.stat().st_size,
            }
    except OSError:
        history_meta = {"exists": False}

    if not enabled:
        status = "disabled"
        last_result = "disabled"
        last_message = f"{label} is disabled."
        if is_risky:
            blocked_reason = "Risky action — must be explicitly enabled by the user."
    elif rule_id == "audit_log_rotation":
        if audit_meta.get("exists") and audit_meta.get("rotationRecommended"):
            status = "suggested"
            last_result = "suggested"
            last_message = audit_meta.get("rotationReason") or "Rotation recommended based on log size/entries."
        else:
            status = "idle"
            last_result = "idle"
            last_message = "Audit log is within configured limits."
    elif rule_id == "alert_history_retention":
        status = "active"
        last_result = "active"
        last_message = f"Alert history retention active (max {AUTOMATION_HISTORY_MAX_RECORDS} records)."
    elif rule_id == "metric_history_retention":
        status = "active"
        last_result = "active"
        last_message = "Metric history retention active (720 max samples, 1h window)."
    elif rule_id == "doctor_issue_detection":
        status = "active"
        last_result = "active"
        last_message = "Doctor issue detection is running."
    elif rule_id == "audit_log_size_warning":
        if audit_meta.get("exists") and audit_meta.get("totalApproxBytes", 0) > 5 * 1024 * 1024:
            status = "warning"
            last_result = "warning"
            last_message = f"Audit log is {audit_meta['totalApproxBytes'] / 1024 / 1024:.1f} MB."
        else:
            status = "idle"
            last_result = "idle"
            last_message = "Audit log size is within normal range."
    elif rule_id == "history_size_warning":
        hsize = history_meta.get("sizeBytes", 0)
        if hsize > 5 * 1024 * 1024:
            status = "warning"
            last_result = "warning"
            last_message = f"History file is {hsize / 1024 / 1024:.1f} MB."
        else:
            status = "idle"
            last_result = "idle"
            last_message = "History file size is within normal range."

    # Check cooldown state from audit log
    cooldown_remaining = 0
    next_eligible_at: int | None = None
    if last_run_at and cooldown_seconds > 0:
        elapsed = now - last_run_at
        if elapsed < cooldown_seconds:
            cooldown_remaining = cooldown_seconds - elapsed
            next_eligible_at = now + cooldown_remaining
            status = "cooldown"

    safe_to_run = enabled and cooldown_remaining == 0 and not is_risky

    return {
        "id": rule_id,
        "label": label,
        "category": category,
        "enabled": enabled,
        "mode": mode,
        "status": status,
        "lastRunAt": last_run_at,
        "lastResult": last_result,
        "lastMessage": last_message,
        "nextEligibleAt": next_eligible_at,
        "cooldownSeconds": cooldown_seconds,
        "safeToRun": safe_to_run,
        "requiresLocalhost": requires_localhost,
        "description": description,
        "blockedReason": blocked_reason,
    }


# ===== Phase 4 — Automation History Persistence =====

AUTOMATION_HISTORY_LOCK = threading.Lock()


def _automation_history_event(
    rule_id: str,
    event_type: str,
    severity: str,
    title: str,
    message: str,
    result: str,
    reason: str | None = None,
    metadata: dict[str, Any] | None = None,
    now: int | None = None,
) -> dict[str, Any]:
    """Build and record an automation history event."""
    from backend.constants import AUTOMATION_HISTORY_PATH
    import uuid
    timestamp = int(now if now is not None else time.time())
    event = {
        "id": str(uuid.uuid4()),
        "ruleId": rule_id,
        "timestamp": timestamp,
        "type": event_type,
        "severity": severity,
        "title": title,
        "message": message,
        "result": result,
        "reason": reason or None,
        "metadata": {k: v for k, v in (metadata or {}).items() if not k.startswith("_")},
    }
    # Write to JSONL
    try:
        ensure_storage_dirs()
        with AUTOMATION_HISTORY_LOCK:
            try:
                current_lines = AUTOMATION_HISTORY_PATH.read_text(encoding="utf-8").splitlines() if AUTOMATION_HISTORY_PATH.exists() else []
            except OSError:
                current_lines = []
            new_line = json.dumps(event, separators=(",", ":"), ensure_ascii=True)
            if len(current_lines) >= AUTOMATION_HISTORY_MAX_RECORDS:
                kept = current_lines[-(AUTOMATION_HISTORY_MAX_RECORDS - 1):]
                content = "\n".join(kept) + "\n" + new_line + "\n"
                AUTOMATION_HISTORY_PATH.write_text(content, encoding="utf-8")
            else:
                with AUTOMATION_HISTORY_PATH.open("a", encoding="utf-8") as fh:
                    fh.write(new_line + "\n")
    except Exception:
        pass
    return event


def load_automation_history_from_disk() -> list[dict[str, Any]]:
    """Load persisted automation history from JSONL on startup."""
    from backend.constants import AUTOMATION_HISTORY_PATH
    if not AUTOMATION_HISTORY_PATH.exists():
        return []
    loaded: list[dict[str, Any]] = []
    try:
        with AUTOMATION_HISTORY_PATH.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                    if isinstance(record, dict) and record.get("id") and record.get("ruleId"):
                        loaded.append(record)
                except (json.JSONDecodeError, ValueError):
                    continue
    except OSError:
        pass
    return loaded[-AUTOMATION_HISTORY_MAX_RECORDS:]


def build_automation_payload_v2(
    config: dict[str, Any],
    now: int | None = None,
    history_limit: int = AUTOMATION_HISTORY_DEFAULT_LIMIT,
) -> dict[str, Any]:
    """Build GET /api/automation response payload."""
    timestamp = int(now if now is not None else time.time())
    safe_limit = max(1, min(history_limit, AUTOMATION_HISTORY_MAX_RECORDS))

    rules = build_automation_rule_registry(config, now=timestamp)
    enabled_count = sum(1 for r in rules if r.get("enabled"))
    blocked_count = sum(1 for r in rules if r.get("blockedReason"))
    suggestion_count = sum(1 for r in rules if r.get("status") == "suggested")

    # Load recent history
    history_records = load_automation_history_from_disk()

    return {
        "generatedAt": timestamp,
        "summary": {
            "totalRules": len(rules),
            "enabled": enabled_count,
            "blocked": blocked_count,
            "suggestions": suggestion_count,
        },
        "rules": rules,
        "recentHistory": history_records[-safe_limit:],
    }


# ===== Phase 4 — Audit Search / Filter =====

def build_audit_search_payload(
    limit: int = 50,
    type_filter: str | None = None,
    severity_filter: str | None = None,
    q: str | None = None,
    since: int | None = None,
) -> dict[str, Any]:
    """Build GET /api/audit-log/search response payload.

    Phase 8: Adds performance metadata (scannedApproxLines, scanLimit, truncatedDueToScanLimit, sizeWarning).
    Avoids heavy whole-log scans with a practical scan limit.
    """
    timestamp = int(time.time())
    safe_limit = max(1, min(limit, 200))
    scan_limit = safe_limit * 10  # Scan up to 10x the requested limit to find matches
    scanned_approx_lines = 0
    truncated_due_to_scan_limit = False

    if not AUDIT_LOG_PATH.exists():
        return {
            "generatedAt": timestamp,
            "summary": {"matched": 0, "returned": 0, "truncated": False},
            "performance": {
                "scannedApproxLines": 0,
                "scanLimit": scan_limit,
                "truncatedDueToScanLimit": False,
                "sizeWarning": None,
            },
            "query": {"limit": safe_limit, "type": type_filter, "severity": severity_filter, "q": q, "since": since},
            "items": [],
        }

    # Check file size warning
    size_warning: str | None = None
    try:
        file_size = AUDIT_LOG_PATH.stat().st_size
        if file_size > AUDIT_LOG_ROTATION_MAX_BYTES:
            size_warning = f"File is {file_size / 1024 / 1024:.1f} MB, exceeds {AUDIT_LOG_ROTATION_MAX_BYTES / 1024 / 1024:.0f} MB threshold"
    except OSError:
        size_warning = "Could not determine file size"

    entries: list[dict[str, Any]] = []
    try:
        with AUDIT_LOG_PATH.open("r", encoding="utf-8") as fh:
            for line in fh:
                scanned_approx_lines += 1
                if scanned_approx_lines > scan_limit:
                    truncated_due_to_scan_limit = True
                    break
                line = line.strip()
                if not line:
                    continue
                try:
                    parsed = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(parsed, dict):
                    continue
                entry_ts = parsed.get("ts", 0)
                # Apply since filter
                if since is not None and entry_ts < since:
                    continue
                # Apply type/action filter
                if type_filter:
                    action_val = str(parsed.get("action", "")).lower()
                    if type_filter.lower() not in action_val:
                        continue
                # Apply severity filter (maps to result field)
                if severity_filter:
                    result_val = str(parsed.get("result", "")).lower()
                    if severity_filter.lower() != result_val:
                        continue
                # Apply text search (case-insensitive)
                if q:
                    haystack = json.dumps(parsed, ensure_ascii=False).lower()
                    if q.lower() not in haystack:
                        continue
                entries.append(parsed)
    except OSError:
        pass

    # Sort by timestamp descending (most recent first)
    entries.sort(key=lambda e: e.get("ts", 0), reverse=True)

    matched = len(entries)
    returned = min(matched, safe_limit)
    truncated = returned < matched

    # Build safe/summarized items (no raw full bodies in search)
    items = []
    for entry in entries[:returned]:
        safe_entry = {
            "ts": entry.get("ts", 0),
            "time": entry.get("time", ""),
            "actor": str(entry.get("actor", "")),
            "action": str(entry.get("action", "")),
            "result": str(entry.get("result", "")),
            "message": str(entry.get("message", ""))[:250] if entry.get("message") else "",
        }
        # Summarize payload if present — never return raw command output
        payload = entry.get("payload")
        if isinstance(payload, dict) and payload:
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

    return {
        "generatedAt": timestamp,
        "summary": {"matched": matched, "returned": returned, "truncated": truncated},
        "performance": {
            "scannedApproxLines": scanned_approx_lines,
            "scanLimit": scan_limit,
            "truncatedDueToScanLimit": truncated_due_to_scan_limit,
            "sizeWarning": size_warning,
        },
        "query": {"limit": safe_limit, "type": type_filter, "severity": severity_filter, "q": q, "since": since},
        "items": items,
    }


def automation_loop() -> None:
    global _automation_thread_started
    with AUTOMATION_LOCK:
        if _automation_thread_started:
            return
        _automation_thread_started = True

    while True:
        try:
            config = load_config()
            fan_control = query_nvidia_fan_control(config)
            gpu_metrics, _, _ = collect_gpu_metrics()
            try:
                from backend.metrics.disk import collect_disk_metrics
                disk_metrics = collect_disk_metrics()
            except ImportError:
                disk_metrics = []
            evaluate_automation_rules(config, fan_control, gpu_metrics, disks=disk_metrics)
        except Exception as exc:
            record_runtime_alert(
                "automation_engine_failure",
                "warning",
                f"Automation loop failed: {exc}",
                ttl_seconds=AUTOMATION_EVALUATION_INTERVAL_SECONDS * 2,
                recovery_message="Automation loop recovered.",
            )
        time.sleep(AUTOMATION_EVALUATION_INTERVAL_SECONDS)


# ===== Phase 5 — Notification & Response Center =====

NOTIFICATION_LOCK = threading.Lock()
NOTIFICATION_FILE_LOCK = threading.Lock()

_notification_history: list[dict[str, Any]] = []


def load_notification_history_from_disk() -> None:
    """Load persisted notification history from notifications.jsonl on startup."""
    from backend.constants import NOTIFICATIONS_LOG_PATH, NOTIFICATION_MAX_RECORDS
    if not NOTIFICATIONS_LOG_PATH.exists():
        return
    loaded: list[dict[str, Any]] = []
    try:
        with NOTIFICATIONS_LOG_PATH.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                    if isinstance(record, dict) and record.get("id"):
                        loaded.append(record)
                except (json.JSONDecodeError, ValueError):
                    continue
        with NOTIFICATION_LOCK:
            _notification_history[:] = loaded[-NOTIFICATION_MAX_RECORDS:]
    except OSError:
        pass


def _write_notification_record(record: dict[str, Any]) -> None:
    """Append a single notification record to JSONL, enforcing max records."""
    from backend.constants import NOTIFICATIONS_LOG_PATH, NOTIFICATION_MAX_RECORDS
    try:
        ensure_storage_dirs()
        with NOTIFICATION_FILE_LOCK:
            try:
                current_lines = NOTIFICATIONS_LOG_PATH.read_text(encoding="utf-8").splitlines() if NOTIFICATIONS_LOG_PATH.exists() else []
            except OSError:
                current_lines = []
            new_line = json.dumps(record, separators=(",", ":"), ensure_ascii=True)
            if len(current_lines) >= NOTIFICATION_MAX_RECORDS:
                kept = current_lines[-(NOTIFICATION_MAX_RECORDS - 1):]
                content = "\n".join(kept) + "\n" + new_line + "\n"
                NOTIFICATIONS_LOG_PATH.write_text(content, encoding="utf-8")
            else:
                with NOTIFICATIONS_LOG_PATH.open("a", encoding="utf-8") as fh:
                    fh.write(new_line + "\n")
    except Exception:
        pass


def _rewrite_notification_history() -> None:
    """Rewrite the entire JSONL file from current in-memory state."""
    from backend.constants import NOTIFICATIONS_LOG_PATH
    try:
        ensure_storage_dirs()
        with NOTIFICATION_FILE_LOCK, NOTIFICATION_LOCK:
            content = "\n".join(
                json.dumps(r, separators=(",", ":"), ensure_ascii=True) for r in _notification_history
            ) + "\n" if _notification_history else ""
            NOTIFICATIONS_LOG_PATH.write_text(content, encoding="utf-8")
    except Exception:
        pass


def _generate_notification_id() -> str:
    import uuid
    return str(uuid.uuid4())


def detect_desktop_notification_provider(
    config: dict[str, Any],
) -> dict[str, Any]:
    """Detect available desktop notification provider."""
    from backend.constants import DESKTOP_NOTIFY_COMMANDS
    desk_config = config.get("notifications", {}).get("desktop", {})
    configured_command = str(desk_config.get("command", "auto")).strip().lower()

    # Config says disabled
    if configured_command == "disabled":
        return {
            "available": False,
            "status": "disabled",
            "provider": None,
            "reason": "Desktop notifications are disabled in config.",
        }

    # Auto-detect: check each known command
    if configured_command == "auto":
        for cmd in DESKTOP_NOTIFY_COMMANDS:
            location = shutil.which(cmd)
            if location:
                return {
                    "available": True,
                    "status": "available",
                    "provider": cmd,
                    "reason": "",
                }
        return {
            "available": False,
            "status": "unavailable",
            "provider": None,
            "reason": "No desktop notification command found (tried: notify-send, kdialog, qdbus, dbus-send).",
        }

    # Specific command configured
    location = shutil.which(configured_command)
    if location:
        return {
            "available": True,
            "status": "available",
            "provider": configured_command,
            "reason": "",
        }
    return {
        "available": False,
        "status": "unavailable",
        "provider": configured_command,
        "reason": f"Configured command '{configured_command}' not found in PATH.",
    }


def _is_in_quiet_hours(config: dict[str, Any], now: int | None = None) -> bool:
    """Check if current time falls within quiet hours."""
    qh_config = config.get("notifications", {}).get("quietHours", {})
    if not qh_config.get("enabled", False):
        return False

    start_str = str(qh_config.get("start", "23:00"))
    end_str = str(qh_config.get("end", "07:00"))

    try:
        now_sec = int(time.time() if now is None else now) % 86400
        start_parts = start_str.split(":")
        end_parts = end_str.split(":")
        start_sec = int(start_parts[0]) * 3600 + int(start_parts[1]) * 60
        end_sec = int(end_parts[0]) * 3600 + int(end_parts[1]) * 60
    except (ValueError, IndexError):
        return False

    if start_sec <= end_sec:
        return start_sec <= now_sec <= end_sec
    # Overnight range (e.g., 23:00 - 07:00)
    return now_sec >= start_sec or now_sec <= end_sec


def _severity_level(severity: str) -> int:
    mapping = {"info": 0, "warning": 1, "critical": 2}
    return mapping.get(str(severity).strip().lower(), 0)


def _should_suppress_notification(
    alert: dict[str, Any],
    config: dict[str, Any],
    now: int | None = None,
) -> tuple[bool, str]:
    """Check if a notification should be suppressed based on policy."""
    timestamp = int(now if now is not None else time.time())
    notif_config = config.get("notifications", {})
    severity = str(alert.get("severity", "info")).strip().lower()
    category = str(alert.get("category", "system")).strip().lower()
    dedupe_key = str(alert.get("dedupeKey", alert.get("id", "")))

    # Category filter
    cats = notif_config.get("categories", {})
    if isinstance(cats, dict) and not cats.get(category, True):
        return True, f"Category '{category}' is disabled in notification policy."

    # Quiet hours
    if _is_in_quiet_hours(config, now=timestamp):
        return True, "Quiet hours are active."

    # Cooldown/dedupe check
    cooldown = notif_config.get("cooldownSeconds", NOTIFICATION_COOLDOWN_DEFAULT)
    if cooldown > 0:
        with NOTIFICATION_LOCK:
            for record in _notification_history:
                if record.get("dedupeKey") == dedupe_key:
                    cooldown_until = record.get("cooldownUntil", 0)
                    if timestamp < cooldown_until:
                        return True, f"Cooldown active until {cooldown_until} for dedupeKey '{dedupe_key}'."
                    break

    return False, ""


def dispatch_notification(
    alert: dict[str, Any],
    config: dict[str, Any],
    channel: str = "dashboard",
    now: int | None = None,
) -> dict[str, Any]:
    """Dispatch a notification event based on alert and config policy.

    Returns the notification record.
    """
    from backend.constants import NOTIFICATION_CATEGORIES, NOTIFICATION_SEVERITIES
    timestamp = int(now if now is not None else time.time())
    notif_config = config.get("notifications", {})
    notif_enabled = bool(notif_config.get("enabled", False))

    severity = str(alert.get("severity", "warning")).strip().lower()
    if severity not in NOTIFICATION_SEVERITIES:
        severity = "warning"
    category = str(alert.get("category", "system")).strip().lower()
    if category not in NOTIFICATION_CATEGORIES:
        category = "system"
    dedupe_key = str(alert.get("dedupeKey", alert.get("id", ""))).strip()
    if not dedupe_key:
        dedupe_key = f"auto_{_generate_notification_id()}"

    # Sanitize title/message
    title = str(alert.get("title", "")).strip()[:200] or "System notification"
    message = str(alert.get("message", "")).strip()[:500] or title

    # Build notification record
    record: dict[str, Any] = {
        "id": _generate_notification_id(),
        "alertId": str(alert.get("id", dedupe_key)),
        "dedupeKey": dedupe_key,
        "category": category,
        "severity": severity,
        "title": title,
        "message": message,
        "channel": channel,
        "status": "queued",
        "createdAt": timestamp,
        "sentAt": None,
        "lastSeenAt": None,
        "suppressedReason": None,
        "cooldownUntil": timestamp + notif_config.get("cooldownSeconds", NOTIFICATION_COOLDOWN_DEFAULT),
        "metadata": {
            "source": alert.get("source", ""),
            "value": alert.get("value"),
            "threshold": alert.get("threshold"),
            "unit": alert.get("unit", ""),
        },
    }

    # Check overall notification enabled
    if not notif_enabled:
        record["status"] = "suppressed"
        record["suppressedReason"] = "Notifications are disabled in config."
        _write_notification_record(record)
        with NOTIFICATION_LOCK:
            _notification_history.append(record)
            if len(_notification_history) > NOTIFICATION_MAX_RECORDS:
                _notification_history[:] = _notification_history[-NOTIFICATION_MAX_RECORDS:]
        return record

    # Check channel-specific policy
    if channel == "desktop":
        channel_config = notif_config.get("desktop", {})
        if not channel_config.get("enabled", False):
            record["status"] = "suppressed"
            record["suppressedReason"] = "Desktop notifications are disabled."
            _write_notification_record(record)
            with NOTIFICATION_LOCK:
                _notification_history.append(record)
                if len(_notification_history) > NOTIFICATION_MAX_RECORDS:
                    _notification_history[:] = _notification_history[-NOTIFICATION_MAX_RECORDS:]
            # Still return for dashboard
            return record

        # Severity filter for desktop
        min_sev = str(channel_config.get("minSeverity", "critical")).strip().lower()
        if _severity_level(severity) < _severity_level(min_sev):
            record["status"] = "suppressed"
            record["suppressedReason"] = f"Severity '{severity}' below desktop minimum '{min_sev}'."
            _write_notification_record(record)
            with NOTIFICATION_LOCK:
                _notification_history.append(record)
                if len(_notification_history) > NOTIFICATION_MAX_RECORDS:
                    _notification_history[:] = _notification_history[-NOTIFICATION_MAX_RECORDS:]
            return record

        # Check provider availability
        provider_info = detect_desktop_notification_provider(config)
        if not provider_info["available"]:
            record["status"] = "failed"
            record["suppressedReason"] = f"Desktop provider unavailable: {provider_info.get('reason', 'unknown')}"
            _write_notification_record(record)
            with NOTIFICATION_LOCK:
                _notification_history.append(record)
                if len(_notification_history) > NOTIFICATION_MAX_RECORDS:
                    _notification_history[:] = _notification_history[-NOTIFICATION_MAX_RECORDS:]
            return record

        # Suppression checks (category, quiet hours, cooldown)
        suppressed, reason = _should_suppress_notification(alert, config, now=timestamp)
        if suppressed:
            record["status"] = "suppressed"
            record["suppressedReason"] = reason
            _write_notification_record(record)
            with NOTIFICATION_LOCK:
                _notification_history.append(record)
                if len(_notification_history) > NOTIFICATION_MAX_RECORDS:
                    _notification_history[:] = _notification_history[-NOTIFICATION_MAX_RECORDS:]
            return record

        # Attempt desktop notification
        success = _send_desktop_notification(provider_info, title, message, severity)
        if success:
            record["status"] = "sent"
            record["sentAt"] = timestamp
        else:
            record["status"] = "failed"
            record["suppressedReason"] = "Desktop notification command returned an error."

    # Dashboard channel
    elif channel == "dashboard":
        channel_config = notif_config.get("dashboard", {})
        if not channel_config.get("enabled", False):
            record["status"] = "suppressed"
            record["suppressedReason"] = "Dashboard notifications are disabled."
            _write_notification_record(record)
            with NOTIFICATION_LOCK:
                _notification_history.append(record)
                if len(_notification_history) > NOTIFICATION_MAX_RECORDS:
                    _notification_history[:] = _notification_history[-NOTIFICATION_MAX_RECORDS:]
            return record

        min_sev_dash = str(channel_config.get("minSeverity", "warning")).strip().lower()
        if _severity_level(severity) < _severity_level(min_sev_dash):
            record["status"] = "suppressed"
            record["suppressedReason"] = f"Severity '{severity}' below dashboard minimum '{min_sev_dash}'."
            _write_notification_record(record)
            with NOTIFICATION_LOCK:
                _notification_history.append(record)
                if len(_notification_history) > NOTIFICATION_MAX_RECORDS:
                    _notification_history[:] = _notification_history[-NOTIFICATION_MAX_RECORDS:]
            return record

        # Suppression checks
        suppressed, reason = _should_suppress_notification(alert, config, now=timestamp)
        if suppressed:
            record["status"] = "suppressed"
            record["suppressedReason"] = reason
        else:
            record["status"] = "sent"
            record["sentAt"] = timestamp
    else:
        record["status"] = "failed"
        record["suppressedReason"] = f"Unknown channel: {channel}"

    # Persist
    _write_notification_record(record)
    with NOTIFICATION_LOCK:
        _notification_history.append(record)
        if len(_notification_history) > NOTIFICATION_MAX_RECORDS:
            _notification_history[:] = _notification_history[-NOTIFICATION_MAX_RECORDS:]

    return record


def _send_desktop_notification(
    provider_info: dict[str, Any],
    title: str,
    message: str,
    severity: str,
) -> bool:
    """Send a desktop notification using the detected provider.

    Returns True if the command succeeded.
    """
    provider = provider_info.get("provider")
    if not provider:
        return False

    severity = str(severity).strip().lower()
    urgency = "normal"
    if severity == "critical":
        urgency = "critical"
    elif severity == "info":
        urgency = "low"

    try:
        if provider == "notify-send":
            # Safe argument list, no shell=True
            cmd = [
                "notify-send",
                "--urgency", urgency,
                "--app-name", "Linux Status Dashboard",
                title,
                message,
            ]
            result = run_process(cmd)
            return result is not None and result.returncode == 0

        if provider == "kdialog":
            cmd = [
                "kdialog",
                "--title", "Linux Status Dashboard",
                "--passivepopup", f"{title}\n{message}",
                "10",
            ]
            result = run_process(cmd)
            return result is not None and result.returncode == 0

        if provider in ("qdbus", "qdbus-qt6"):
            # Use qdbus to send notification via DBus
            cmd = [
                provider,
                "org.freedesktop.Notifications",
                "/org/freedesktop/Notifications",
                "org.freedesktop.Notifications.Notify",
                "Linux Status Dashboard",
                "0",
                "",  # icon
                title,
                message,
                "[]",
                "{}",
                "5000",
            ]
            result = run_process(cmd)
            return result is not None and result.returncode == 0

        if provider == "dbus-send":
            cmd = [
                "dbus-send",
                "--dest=org.freedesktop.Notifications",
                "--type=method_call",
                "--print-reply",
                "/org/freedesktop/Notifications",
                "org.freedesktop.Notifications.Notify",
                f"string:Linux Status Dashboard",
                f"uint32:0",
                f"string:",
                f"string:{title}",
                f"string:{message}",
                "array:string:",
                "dict:string:string:urgency", urgency,
                "int32:5000",
            ]
            result = run_process(cmd)
            return result is not None and result.returncode == 0

        return False
    except Exception:
        return False


def handle_notification_action(
    notification_id: str,
    action: str,
    duration_seconds: int | None = None,
    now: int | None = None,
) -> dict[str, Any]:
    """Handle notification action (dismiss, snooze, mark_read).

    Returns a result dict with ok/message fields.
    """
    from backend.constants import (
        NOTIFICATION_SNOOZE_MIN_SECONDS,
        NOTIFICATION_SNOOZE_MAX_SECONDS,
        NOTIFICATION_SNOOZE_DEFAULT_SECONDS,
    )
    timestamp = int(now if now is not None else time.time())
    action = str(action).strip().lower()

    if action not in ("dismiss", "snooze", "mark_read"):
        return {"ok": False, "message": f"Unknown action: {action}. Supported: dismiss, snooze, mark_read."}

    with NOTIFICATION_LOCK:
        record = None
        for r in _notification_history:
            if r.get("id") == notification_id:
                record = r
                break

        if not record:
            return {"ok": False, "message": f"Notification '{notification_id}' not found."}

        if action == "dismiss":
            record["status"] = "dismissed"
            record["lastSeenAt"] = timestamp
        elif action == "mark_read":
            if record.get("status") not in ("dismissed", "snoozed"):
                record["status"] = "dismissed"
            record["lastSeenAt"] = timestamp
        elif action == "snooze":
            duration = clamp_int(
                duration_seconds,
                NOTIFICATION_SNOOZE_MIN_SECONDS,
                NOTIFICATION_SNOOZE_MAX_SECONDS,
                NOTIFICATION_SNOOZE_DEFAULT_SECONDS,
            )
            record["status"] = "snoozed"
            record["cooldownUntil"] = timestamp + duration
            record["lastSeenAt"] = timestamp

    # Rewrite file with updated state
    _rewrite_notification_history()

    # Write audit log entry
    append_audit_log(
        "user",
        "notification_action",
        "success",
        f"Notification {action} for '{notification_id}'.",
        {"notificationId": notification_id, "action": action, "durationSeconds": duration_seconds},
    )

    return {"ok": True, "message": f"Notification {action} completed.", "notification": record}


def build_notification_payload(
    config: dict[str, Any],
    status_filter: str | None = None,
    severity_filter: str | None = None,
    limit: int = NOTIFICATION_DEFAULT_LIMIT,
    now: int | None = None,
) -> dict[str, Any]:
    """Build GET /api/notifications response payload."""
    from backend.constants import NOTIFICATION_MAX_LIMIT, NOTIFICATION_MAX_RECORDS
    timestamp = int(now if now is not None else time.time())
    safe_limit = max(1, min(limit, NOTIFICATION_MAX_LIMIT))

    with NOTIFICATION_LOCK:
        items = list(_notification_history)

    # Apply filters
    if status_filter:
        sf = str(status_filter).strip().lower()
        items = [r for r in items if r.get("status") == sf]
    if severity_filter:
        sv = str(severity_filter).strip().lower()
        items = [r for r in items if r.get("severity") == sv]

    # Sort by createdAt descending
    items.sort(key=lambda r: r.get("createdAt", 0), reverse=True)

    total = len(items)
    summary: dict[str, int] = {
        "total": total,
        "sent": 0,
        "suppressed": 0,
        "failed": 0,
        "dismissed": 0,
        "snoozed": 0,
        "queued": 0,
    }
    for item in items:
        s = str(item.get("status", "")).strip().lower()
        if s in summary:
            summary[s] += 1

    capability = detect_desktop_notification_provider(config)
    policy = config.get("notifications", {})

    return {
        "generatedAt": timestamp,
        "summary": summary,
        "policy": policy,
        "capabilities": {
            "desktopNotifications": capability,
        },
        "items": items[:safe_limit],
    }


def build_notification_summary(config: dict[str, Any]) -> dict[str, Any]:
    """Build a lightweight notification summary for snapshot."""
    with NOTIFICATION_LOCK:
        items = list(_notification_history)

    active = [r for r in items if r.get("status") in ("queued", "sent")]
    summary: dict[str, int] = {
        "total": len(items),
        "active": len(active),
        "sent": sum(1 for r in items if r.get("status") == "sent"),
        "suppressed": sum(1 for r in items if r.get("status") == "suppressed"),
        "failed": sum(1 for r in items if r.get("status") == "failed"),
        "dismissed": sum(1 for r in items if r.get("status") == "dismissed"),
        "snoozed": sum(1 for r in items if r.get("status") == "snoozed"),
    }

    capability = detect_desktop_notification_provider(config)
    qh_config = config.get("notifications", {}).get("quietHours", {})

    return {
        "summary": summary,
        "capability": {
            "desktopNotifications": capability,
        },
        "quietHours": {
            "enabled": bool(qh_config.get("enabled", False)),
            "start": str(qh_config.get("start", "23:00")),
            "end": str(qh_config.get("end", "07:00")),
        },
    }
