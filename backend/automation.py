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
    """
    timestamp = int(time.time())
    safe_limit = max(1, min(limit, MAX_EVENT_LIMIT))
    events: list[dict[str, Any]] = []

    # Add alert history events (active and recently resolved)
    with ALERT_HISTORY_LOCK:
        alert_records = list(_persisted_alert_history)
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
