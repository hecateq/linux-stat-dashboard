from __future__ import annotations
import copy
import ipaddress
import json
import os
import re
import shutil
import socket
import threading
import time
from pathlib import Path
from typing import Any

from backend.constants import (
    HOST_OVERVIEW_REFRESH_SECONDS,
    HOST_OVERVIEW_STALE_SECONDS,
    HOST_OVERVIEW_MAX_LISTENERS,
    HOST_OVERVIEW_MAX_CONNECTIONS,
    DEVELOPER_SERVICE_ALLOWLIST,
    SERVICE_ACTION_ALLOWLIST,
    FAN_CURVE_SERVICE,
)
from backend.config import parse_port_number, normalize_watched_ports
from backend.utils import run_command, run_process, read_uptime_seconds, format_duration, probe_tcp_port, systemctl_show, systemctl_user_show

HOST_OVERVIEW_LOCK = threading.Lock()
_host_overview_cache: dict[str, Any] = {}


def parse_os_release_text(text: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        cleaned = value.strip()
        if len(cleaned) >= 2 and cleaned.startswith('"') and cleaned.endswith('"'):
            cleaned = bytes(cleaned[1:-1], "utf-8").decode("unicode_escape")
        fields[key.strip()] = cleaned
    return fields


def read_os_release_fields(paths: tuple[Path, ...] | None = None) -> dict[str, str]:
    release_paths = paths or (Path("/etc/os-release"), Path("/usr/lib/os-release"))
    for path in release_paths:
        try:
            if path.exists():
                return parse_os_release_text(path.read_text(encoding="utf-8"))
        except OSError:
            continue
    return {}


def detect_session_type(environment: dict[str, str] | None = None) -> str:
    env = environment or os.environ
    explicit = str(env.get("XDG_SESSION_TYPE") or "").strip().lower()
    if explicit in {"wayland", "x11", "tty"}:
        return explicit
    if env.get("WAYLAND_DISPLAY"):
        return "wayland"
    if env.get("DISPLAY"):
        return "x11"
    return "unknown"


def classify_ip_scope(value: str) -> str:
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        return "unknown"
    if address.is_loopback:
        return "loopback"
    if address.is_link_local:
        return "link-local"
    if address.is_private:
        return "private"
    if address.is_global:
        return "public"
    if address.is_unspecified:
        return "wildcard"
    return "unknown"


def collect_host_addresses() -> list[dict[str, str]]:
    addresses: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()

    process = run_process(["ip", "-json", "addr", "show", "up"])
    if process and process.returncode == 0:
        try:
            payload = json.loads(process.stdout)
        except json.JSONDecodeError:
            payload = []
        if isinstance(payload, list):
            for interface in payload:
                if not isinstance(interface, dict):
                    continue
                for addr_info in interface.get("addr_info", []):
                    if not isinstance(addr_info, dict):
                        continue
                    family = str(addr_info.get("family") or "").strip().lower()
                    local = str(addr_info.get("local") or "").strip()
                    if family not in {"inet", "inet6"} or not local:
                        continue
                    scope = classify_ip_scope(local)
                    if scope == "loopback":
                        continue
                    normalized_family = "ipv4" if family == "inet" else "ipv6"
                    key = (normalized_family, local)
                    if key in seen:
                        continue
                    seen.add(key)
                    addresses.append({"family": normalized_family, "value": local, "scope": scope})

    if addresses:
        return addresses[:4]

    for host in {socket.gethostname().strip(), socket.getfqdn().strip()}:
        if not host:
            continue
        try:
            results = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
        except socket.gaierror:
            continue
        for family, _, _, _, sockaddr in results:
            if family not in {socket.AF_INET, socket.AF_INET6}:
                continue
            local = str(sockaddr[0]).split("%", 1)[0]
            scope = classify_ip_scope(local)
            if scope == "loopback":
                continue
            normalized_family = "ipv4" if family == socket.AF_INET else "ipv6"
            key = (normalized_family, local)
            if key in seen:
                continue
            seen.add(key)
            addresses.append({"family": normalized_family, "value": local, "scope": scope})
    return addresses[:4]


def host_identity_error(message: str) -> dict[str, Any]:
    uname = os.uname()
    return {
        "state": "error",
        "summary": "Host identity collection failed.",
        "hostname": socket.gethostname(),
        "fqdn": socket.getfqdn(),
        "sessionType": "unknown",
        "uptimeHuman": "-",
        "os": {"prettyName": "Unknown Linux", "id": "unknown", "versionId": ""},
        "kernel": {"release": uname.release, "arch": uname.machine},
        "addresses": [],
        "error": message,
        "notes": [],
    }


def collect_host_identity() -> dict[str, Any]:
    uname = os.uname()
    hostname = socket.gethostname()
    fqdn = socket.getfqdn()
    release = read_os_release_fields()
    addresses = collect_host_addresses()
    notes: list[str] = []
    state = "ok"

    pretty_name = release.get("PRETTY_NAME") or release.get("NAME") or "Linux"
    if not release:
        state = "partial"
        notes.append("os-release metadata is unavailable on this host.")
    if not addresses:
        state = "partial"
        notes.append("No non-loopback IP addresses were detected.")

    session_type = detect_session_type()
    summary = f"{hostname} • {pretty_name} • kernel {uname.release}"

    return {
        "state": state,
        "summary": summary,
        "hostname": hostname,
        "fqdn": fqdn,
        "sessionType": session_type,
        "uptimeHuman": format_duration(read_uptime_seconds()),
        "os": {
            "prettyName": pretty_name,
            "id": release.get("ID", "unknown"),
            "versionId": release.get("VERSION_ID", ""),
        },
        "kernel": {"release": uname.release, "arch": uname.machine},
        "addresses": addresses,
        "error": "",
        "notes": notes,
    }


def parse_socket_address(value: str) -> tuple[str, int | None]:
    raw = str(value or "").strip()
    if not raw:
        return "", None

    if raw.startswith("[") and "]" in raw:
        host, _, remainder = raw[1:].partition("]")
        port_text = remainder[1:] if remainder.startswith(":") else remainder
    else:
        host, separator, port_text = raw.rpartition(":")
        if not separator:
            return raw, None
        if not host:
            host = "*"

    cleaned_host = host.strip().strip("[]").split("%", 1)[0] or "*"
    if port_text == "*":
        return cleaned_host, None
    return cleaned_host, parse_port_number(port_text)


def build_socket_display(host: str, port: int | None) -> str:
    if port is None:
        return host or "-"
    return f"{host}:{port}"


def parse_ss_process_field(value: str) -> dict[str, Any]:
    process_match = re.search(r'"([^\"]+)"', value)
    pid_match = re.search(r"pid=(\d+)", value)
    return {
        "process": process_match.group(1) if process_match else "-",
        "pid": int(pid_match.group(1)) if pid_match else None,
    }


def parse_ss_snapshot_line(line: str) -> dict[str, Any] | None:
    parts = line.split(maxsplit=6)
    if len(parts) < 6:
        return None

    process_field = parts[6] if len(parts) > 6 else ""
    local_host, local_port = parse_socket_address(parts[4])
    peer_host, peer_port = parse_socket_address(parts[5])
    process_meta = parse_ss_process_field(process_field)

    return {
        "proto": parts[0],
        "state": parts[1],
        "localHost": local_host,
        "localPort": local_port,
        "peerHost": peer_host,
        "peerPort": peer_port,
        "process": process_meta["process"],
        "pid": process_meta["pid"],
    }


def classify_bind_exposure(host: str) -> dict[str, str]:
    normalized = str(host or "").strip().lower()
    if not normalized:
        return {"scope": "unknown", "exposure": "unknown"}
    if normalized in {"127.0.0.1", "::1", "localhost"}:
        return {"scope": "loopback", "exposure": "local-only"}
    if normalized in {"0.0.0.0", "::", "*"}:
        return {"scope": "wildcard", "exposure": "network-visible"}

    try:
        address = ipaddress.ip_address(normalized)
    except ValueError:
        return {"scope": "unknown", "exposure": "unknown"}

    if address.is_loopback:
        return {"scope": "loopback", "exposure": "local-only"}
    if address.is_unspecified:
        return {"scope": "wildcard", "exposure": "network-visible"}
    if address.is_private or address.is_link_local:
        return {"scope": "private", "exposure": "network-visible"}
    if address.is_global:
        return {"scope": "public", "exposure": "network-visible"}
    return {"scope": "unknown", "exposure": "unknown"}


def network_exposure_error(message: str, state: str = "error") -> dict[str, Any]:
    return {
        "state": state,
        "summary": "Network exposure data is unavailable.",
        "counts": {
            "listenersTotal": 0,
            "localOnly": 0,
            "networkVisible": 0,
            "unknown": 0,
            "established": 0,
        },
        "listeners": [],
        "connections": [],
        "error": message,
        "notes": [],
    }


def normalize_process_name(name: str | None) -> str:
    return os.path.basename(str(name or "").strip()).lower()


def collect_listening_sockets() -> dict[str, Any]:
    process = run_process(["ss", "-H", "-ltnup"])
    if process is None:
        return {"state": "unsupported", "rows": [], "error": "ss command is unavailable."}
    if process.returncode != 0:
        error_text = (process.stderr or process.stdout).strip()
        return {"state": "error", "rows": [], "error": error_text or "Unable to inspect listening sockets."}

    rows: list[dict[str, Any]] = []
    for raw_line in process.stdout.splitlines():
        parsed = parse_ss_snapshot_line(raw_line)
        if not parsed:
            continue
        exposure = classify_bind_exposure(parsed["localHost"])
        rows.append(
            {
                "proto": parsed["proto"],
                "bind": build_socket_display(parsed["localHost"], parsed["localPort"]),
                "port": parsed["localPort"],
                "process": parsed["process"],
                "pid": parsed["pid"],
                "scope": exposure["scope"],
                "exposure": exposure["exposure"],
            }
        )

    rows.sort(key=lambda row: (row["exposure"] != "network-visible", row["bind"], row["proto"]))
    return {"state": "ok", "rows": rows, "error": ""}


def collect_established_connections() -> dict[str, Any]:
    process = run_process(["ss", "-H", "-tnp", "state", "established"])
    if process is None:
        return {"state": "unsupported", "rows": [], "error": "ss command is unavailable."}
    if process.returncode != 0:
        error_text = (process.stderr or process.stdout).strip()
        return {"state": "error", "rows": [], "error": error_text or "Unable to inspect active connections."}

    rows: list[dict[str, Any]] = []
    for raw_line in process.stdout.splitlines():
        parsed = parse_ss_snapshot_line(raw_line)
        if not parsed:
            continue
        rows.append(
            {
                "proto": parsed["proto"],
                "state": parsed["state"].lower(),
                "local": build_socket_display(parsed["localHost"], parsed["localPort"]),
                "remote": build_socket_display(parsed["peerHost"], parsed["peerPort"]),
                "process": parsed["process"],
                "pid": parsed["pid"],
            }
        )

    rows.sort(key=lambda row: (normalize_process_name(row["process"]), row["remote"], row["local"]))
    return {"state": "ok", "rows": rows, "error": ""}


def build_exposure_risk_labels(listener_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    risk_labels: list[dict[str, Any]] = []
    for row in listener_rows:
        host = str(row.get("bind", "")).split(":")[0] if ":" in str(row.get("bind", "")) else str(row.get("bind", ""))
        port = row.get("port")
        process = row.get("process", "unknown")
        exposure = row.get("exposure", "unknown")
        
        if exposure == "local-only":
            risk_labels.append({
                "risk": "low",
                "reason": "Bound to loopback interface only",
                "port": port,
                "address": host,
                "service": process,
            })
        elif exposure == "network-visible":
            is_docker = "docker" in (process or "").lower()
            is_dev_service = port in {3000, 5173, 8080, 8000}
            is_wildcard = host in {"0.0.0.0", "::", "*"}
            if is_wildcard and not is_docker:
                risk = "high"
                reason = f"Wildcard bind ({host}) exposes service on all interfaces"
            elif is_docker:
                risk = "medium"
                reason = "Docker port exposed on network interface"
            elif is_dev_service:
                risk = "medium"
                reason = f"Development service ({process}) bound to network interface"
            else:
                risk = "medium"
                reason = f"Service ({process}) listening on network-visible interface"
            risk_labels.append({
                "risk": risk,
                "reason": reason,
                "port": port,
                "address": host,
                "service": process,
            })
        else:
            risk_labels.append({
                "risk": "unknown",
                "reason": "Exposure scope could not be determined",
                "port": port,
                "address": host,
                "service": process,
            })
    return risk_labels


def collect_network_exposure() -> dict[str, Any]:
    listener_result = collect_listening_sockets()
    connection_result = collect_established_connections()

    listener_rows = listener_result["rows"]
    connection_rows = connection_result["rows"]
    network_visible = sum(1 for row in listener_rows if row["exposure"] == "network-visible")
    local_only = sum(1 for row in listener_rows if row["exposure"] == "local-only")
    unknown = max(0, len(listener_rows) - network_visible - local_only)

    notes: list[str] = []
    errors = [result["error"] for result in (listener_result, connection_result) if result["error"]]
    section_states = {listener_result["state"], connection_result["state"]}
    if section_states == {"unsupported"}:
        state = "unsupported"
    elif "error" in section_states and not listener_rows and not connection_rows:
        state = "error"
    elif any(section_state in {"error", "unsupported"} for section_state in section_states):
        state = "partial"
    else:
        state = "ok"

    if listener_result["state"] != "ok":
        notes.append(listener_result["error"] or "Listening socket inspection is unavailable.")
    if connection_result["state"] != "ok":
        notes.append(connection_result["error"] or "Active connection inspection is unavailable.")

    summary = (
        f"{len(listener_rows)} listeners • {local_only} local-only • {network_visible} network-visible"
        f" • {len(connection_rows)} established"
    )

    risk_labels = build_exposure_risk_labels(listener_rows)

    return {
        "state": state,
        "summary": summary,
        "counts": {
            "listenersTotal": len(listener_rows),
            "localOnly": local_only,
            "networkVisible": network_visible,
            "unknown": unknown,
            "established": len(connection_rows),
        },
        "listeners": listener_rows[:HOST_OVERVIEW_MAX_LISTENERS],
        "connections": connection_rows[:HOST_OVERVIEW_MAX_CONNECTIONS],
        "riskLabels": risk_labels,
        "error": " • ".join(errors),
        "notes": notes,
    }


def parse_ufw_default_policies(text: str) -> tuple[str, str]:
    match = re.search(
        r"Default:\s*([a-z]+)\s*\(incoming\),\s*([a-z]+)\s*\(outgoing\)",
        text,
        flags=re.IGNORECASE,
    )
    if not match:
        return "unknown", "unknown"
    return match.group(1).lower(), match.group(2).lower()


def parse_iptables_policies(text: str) -> tuple[str, str]:
    incoming = "unknown"
    outgoing = "unknown"
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("-P INPUT "):
            incoming = stripped.removeprefix("-P INPUT ").strip().lower()
        elif stripped.startswith("-P OUTPUT "):
            outgoing = stripped.removeprefix("-P OUTPUT ").strip().lower()
    return incoming, outgoing


def firewall_summary_error(message: str, state: str = "error") -> dict[str, Any]:
    return {
        "state": state,
        "summary": "Firewall summary is unavailable.",
        "backend": "unknown",
        "enabled": None,
        "defaultIncoming": "unknown",
        "defaultOutgoing": "unknown",
        "error": message,
        "notes": [],
    }


def collect_ufw_summary() -> dict[str, Any]:
    process = run_process(["ufw", "status"])
    if process is None:
        return firewall_summary_error("ufw command is unavailable.", state="unsupported")
    output = (process.stdout or process.stderr or "").strip()
    if process.returncode != 0 and "status" not in output.lower():
        return firewall_summary_error(output or "Unable to inspect UFW status.")

    status_match = re.search(r"Status:\s*(active|inactive)", output, flags=re.IGNORECASE)
    enabled = None if not status_match else status_match.group(1).lower() == "active"
    default_incoming, default_outgoing = parse_ufw_default_policies(output)
    state = "ok" if status_match else "partial"
    summary = "UFW status is unavailable."
    if enabled is True:
        summary = "UFW active"
    elif enabled is False:
        summary = "UFW inactive"
    if default_incoming != "unknown":
        summary = f"{summary} • default incoming {default_incoming}"
    return {
        "state": state,
        "summary": summary,
        "backend": "ufw",
        "enabled": enabled,
        "defaultIncoming": default_incoming,
        "defaultOutgoing": default_outgoing,
        "error": "" if status_match else output or "Unable to parse UFW status.",
        "notes": [],
    }


def collect_firewalld_summary() -> dict[str, Any]:
    process = run_process(["firewall-cmd", "--state"])
    if process is None:
        return firewall_summary_error("firewall-cmd is unavailable.", state="unsupported")
    output = (process.stdout or process.stderr or "").strip().lower()
    if process.returncode == 0 and output == "running":
        return {
            "state": "ok",
            "summary": "firewalld running",
            "backend": "firewalld",
            "enabled": True,
            "defaultIncoming": "unknown",
            "defaultOutgoing": "unknown",
            "error": "",
            "notes": [],
        }
    if "not running" in output:
        return {
            "state": "ok",
            "summary": "firewalld not running",
            "backend": "firewalld",
            "enabled": False,
            "defaultIncoming": "unknown",
            "defaultOutgoing": "unknown",
            "error": "",
            "notes": [],
        }
    return firewall_summary_error(output or "Unable to inspect firewalld state.")


def collect_nftables_summary() -> dict[str, Any]:
    process = run_process(["nft", "list", "ruleset"])
    if process is None:
        return firewall_summary_error("nft command is unavailable.", state="unsupported")
    if process.returncode != 0:
        error_text = (process.stderr or process.stdout).strip()
        return firewall_summary_error(error_text or "Unable to inspect nftables ruleset.")
    has_rules = bool(process.stdout.strip())
    return {
        "state": "ok",
        "summary": "nftables ruleset detected" if has_rules else "nftables ruleset is empty",
        "backend": "nftables",
        "enabled": has_rules,
        "defaultIncoming": "unknown",
        "defaultOutgoing": "unknown",
        "error": "",
        "notes": [],
    }


def collect_iptables_summary() -> dict[str, Any]:
    process = run_process(["iptables", "-S"])
    if process is None:
        return firewall_summary_error("iptables is unavailable.", state="unsupported")
    if process.returncode != 0:
        error_text = (process.stderr or process.stdout).strip()
        return firewall_summary_error(error_text or "Unable to inspect iptables rules.")

    default_incoming, default_outgoing = parse_iptables_policies(process.stdout)
    has_rules = bool(process.stdout.strip())
    summary = "iptables rules detected" if has_rules else "iptables returned no rules"
    if default_incoming != "unknown":
        summary = f"{summary} • default incoming {default_incoming}"
    return {
        "state": "ok",
        "summary": summary,
        "backend": "iptables",
        "enabled": has_rules,
        "defaultIncoming": default_incoming,
        "defaultOutgoing": default_outgoing,
        "error": "",
        "notes": [],
    }


def collect_firewall_summary() -> dict[str, Any]:
    if shutil.which("ufw"):
        return collect_ufw_summary()
    if shutil.which("firewall-cmd"):
        return collect_firewalld_summary()
    if shutil.which("nft"):
        return collect_nftables_summary()
    if shutil.which("iptables"):
        return collect_iptables_summary()
    return firewall_summary_error("No supported firewall tool was detected.", state="unsupported")


def build_host_overall_summary(network_exposure: dict[str, Any], firewall: dict[str, Any]) -> dict[str, str]:
    counts = network_exposure.get("counts", {}) if isinstance(network_exposure, dict) else {}
    listener_total = int(counts.get("listenersTotal") or 0)
    network_visible = int(counts.get("networkVisible") or 0)
    firewall_enabled = firewall.get("enabled") if isinstance(firewall, dict) else None

    if network_exposure.get("state") in {"error", "unsupported"}:
        return {
            "state": "unknown",
            "risk": "unknown",
            "summary": "Network exposure data is unavailable.",
        }

    if network_visible > 0:
        if firewall_enabled is True:
            return {
                "state": "warning",
                "risk": "lan_visible",
                "summary": f"{network_visible} network-visible listeners detected; {firewall.get('summary', 'firewall summary available')}",
            }
        if firewall_enabled is False:
            return {
                "state": "warning",
                "risk": "lan_visible",
                "summary": f"{network_visible} network-visible listeners detected; firewall is not reported active.",
            }
        return {
            "state": "unknown",
            "risk": "lan_visible",
            "summary": f"{network_visible} network-visible listeners detected; firewall status is unknown.",
        }

    if listener_total > 0:
        return {
            "state": "ok",
            "risk": "local_only",
            "summary": "All detected listeners are loopback-only.",
        }

    return {
        "state": "ok",
        "risk": "local_only",
        "summary": "No listening sockets were detected.",
    }


def build_host_overview_payload(now: int | None = None) -> dict[str, Any]:
    global _host_overview_cache

    timestamp = int(now if now is not None else time.time())
    with HOST_OVERVIEW_LOCK:
        cached = dict(_host_overview_cache) if isinstance(_host_overview_cache, dict) else None
        if cached and timestamp < int(cached.get("nextRefreshAt") or 0):
            payload = copy.deepcopy(cached["payload"])
            payload["meta"]["cached"] = True
            payload["meta"]["cacheAgeSeconds"] = max(0, timestamp - int(payload["meta"]["timestamp"]))
            return payload

    notes: list[str] = []
    try:
        identity = collect_host_identity()
    except Exception as exc:  # pragma: no cover - defensive section fallback
        identity = host_identity_error(str(exc))
    try:
        network_exposure = collect_network_exposure()
    except Exception as exc:  # pragma: no cover - defensive section fallback
        network_exposure = network_exposure_error(str(exc))
    try:
        firewall = collect_firewall_summary()
    except Exception as exc:  # pragma: no cover - defensive section fallback
        firewall = firewall_summary_error(str(exc))

    for section in (identity, network_exposure, firewall):
        notes.extend(section.pop("notes", []))
        if section.get("state") == "error" and section.get("error"):
            notes.append(str(section["error"]))

    overall = build_host_overall_summary(network_exposure, firewall)
    payload = {
        "meta": {
            "timestamp": timestamp,
            "refreshSeconds": HOST_OVERVIEW_REFRESH_SECONDS,
            "staleAfterSeconds": HOST_OVERVIEW_STALE_SECONDS,
            "cached": False,
            "cacheAgeSeconds": 0,
        },
        "identity": identity,
        "networkExposure": network_exposure,
        "firewall": firewall,
        "overall": overall,
        "notes": notes[:8],
    }

    with HOST_OVERVIEW_LOCK:
        _host_overview_cache = {
            "nextRefreshAt": timestamp + HOST_OVERVIEW_REFRESH_SECONDS,
            "payload": copy.deepcopy(payload),
        }

    return payload




def read_only_service_status(service_definition: dict[str, Any], port_rows: list[dict[str, Any]]) -> dict[str, Any]:
    matched_ports = [row for row in port_rows if row["port"] in service_definition.get("ports", [])]
    port_open = any(row["open"] for row in matched_ports)
    matched_unit: dict[str, Any] | None = None

    for unit in service_definition.get("units", []):
        state = systemctl_show(unit["name"], ["LoadState", "ActiveState", "SubState", "UnitFileState"], scope=unit["scope"])
        if state.get("LoadState") not in {"", "not-found"}:
            matched_unit = {
                "name": unit["name"],
                "scope": unit["scope"],
                "state": state,
            }
            break

    if matched_unit:
        state = matched_unit["state"]
        active = state.get("ActiveState") == "active"
        status = "active" if active else state.get("ActiveState") or "inactive"
        detail = state.get("SubState") or state.get("UnitFileState") or "unknown"
        if port_open and not active:
            detail = f"{detail} • port responding"
        return {
            "id": service_definition["id"],
            "label": service_definition["label"],
            "status": status,
            "active": active,
            "detected": True,
            "scope": matched_unit["scope"],
            "unit": matched_unit["name"],
            "detail": detail,
            "portOpen": port_open,
            "ports": [row["target"] for row in matched_ports],
        }

    if port_open:
        return {
            "id": service_definition["id"],
            "label": service_definition["label"],
            "status": "listening",
            "active": True,
            "detected": True,
            "scope": "port",
            "unit": "-",
            "detail": "No matching systemd unit detected, but a watched local port is responding.",
            "portOpen": True,
            "ports": [row["target"] for row in matched_ports],
        }

    return {
        "id": service_definition["id"],
        "label": service_definition["label"],
        "status": "unknown",
        "active": False,
        "detected": False,
        "scope": "-",
        "unit": "-",
        "detail": "No systemd unit or watched local port was detected.",
        "portOpen": False,
        "ports": [row["target"] for row in matched_ports],
    }


def collect_developer_services(port_rows: list[dict[str, Any]]) -> dict[str, Any]:
    rows = [read_only_service_status(service_definition, port_rows) for service_definition in DEVELOPER_SERVICE_ALLOWLIST]
    for row in rows:
        service_id = row.get("id", "")
        if service_id in SERVICE_ACTION_ALLOWLIST:
            service_config = SERVICE_ACTION_ALLOWLIST[service_id]
            allowed = (
                row.get("unit") == service_config.get("unit")
                and row.get("scope") == service_config.get("scope")
            )
            row["safeAction"] = {
                "allowed": allowed,
                "actions": service_config.get("actions", []) if allowed else [],
                "serviceId": service_id,
                "label": service_config.get("label", "") if allowed else "",
            }
        else:
            row["safeAction"] = {
                "allowed": False,
                "actions": [],
                "serviceId": service_id,
                "label": "",
            }
    active_count = sum(1 for row in rows if row["active"])
    
    containers: list[dict[str, Any]] = []
    is_docker_active = any(row.get("id") == "docker" and row.get("active") for row in rows)
    if is_docker_active:
        import shutil
        docker_path = shutil.which("docker")
        if docker_path:
            output = run_command([docker_path, "stats", "--no-stream", "--format", "{{json .}}"])
            if output:
                for line in output.splitlines():
                    cleaned_line = line.strip()
                    if not cleaned_line:
                        continue
                    try:
                        c_data = json.loads(cleaned_line)
                        containers.append({
                            "name": c_data.get("Name") or c_data.get("Container") or "unknown",
                            "cpu": c_data.get("CPUPerc", "0%").replace("%", "").strip(),
                            "memory": c_data.get("MemUsage", "0 / 0").split("/")[0].strip(),
                            "memPercent": c_data.get("MemPerc", "0%").replace("%", "").strip(),
                            "status": "running"
                        })
                    except (json.JSONDecodeError, ValueError, IndexError):
                        pass

    return {
        "services": rows,
        "containers": containers,
        "summary": {
            "count": len(rows),
            "active": active_count,
            "inactive": max(0, len(rows) - active_count),
        },
    }


def fan_curve_service_state() -> dict[str, Any]:
    state = systemctl_user_show(FAN_CURVE_SERVICE, ["LoadState", "ActiveState", "SubState", "UnitFileState"])
    return {
        "exists": state.get("LoadState") not in {"", "not-found"},
        "active": state.get("ActiveState") == "active",
        "subState": state.get("SubState", "unknown"),
        "unitFileState": state.get("UnitFileState", "unknown"),
    }


def collect_watched_ports(config: dict[str, Any]) -> dict[str, Any]:
    watched_ports = normalize_watched_ports(config.get("developer", {}).get("watchedPorts"))
    rows: list[dict[str, Any]] = []
    open_count = 0

    for item in watched_ports:
        probe = probe_tcp_port(item["host"], item["port"])
        if probe["open"]:
            open_count += 1
        rows.append(
            {
                "label": item["label"],
                "host": item["host"],
                "port": item["port"],
                "target": f"{item['host']}:{item['port']}",
                "open": probe["open"],
                "status": probe["status"],
                "latencyMs": probe["latencyMs"],
                "detail": probe["error"] or (f"Listening in {probe['latencyMs']} ms" if probe["latencyMs"] is not None else "Listening"),
            }
        )

    return {
        "watched": rows,
        "summary": {
            "count": len(rows),
            "open": open_count,
            "closed": max(0, len(rows) - open_count),
        },
    }


def collect_power_metrics() -> dict[str, Any]:
    """Collect power/battery state from /sys/class/power_supply."""
    power_supply_path = Path("/sys/class/power_supply")
    if not power_supply_path.exists():
        return {
            "available": False,
            "summary": "Power supply information unavailable",
            "sources": [],
        }

    sources: list[dict[str, Any]] = []
    has_battery = False

    try:
        for entry in power_supply_path.iterdir():
            if not entry.is_dir():
                continue

            # Skip non-power entries
            try:
                entry_type = (entry / "type").read_text(encoding="utf-8").strip()
            except OSError:
                continue

            if entry_type not in {"Battery", "Mains", "USB"}:
                continue

            source: dict[str, Any] = {
                "name": entry.name,
                "type": entry_type,
                "status": "unknown",
                "present": False,
                "scope": "unknown",
            }

            # Read present status
            try:
                present_text = (entry / "present").read_text(encoding="utf-8").strip()
                source["present"] = present_text == "1"
            except OSError:
                pass

            if not source["present"]:
                continue

            # Read scope (System or Device) - helps filter peripheral batteries
            try:
                scope_text = (entry / "scope").read_text(encoding="utf-8").strip()
                source["scope"] = scope_text
            except OSError:
                pass

            # Read status
            try:
                source["status"] = (entry / "status").read_text(encoding="utf-8").strip()
            except OSError:
                pass

            # Read capacity (battery percentage)
            if entry_type == "Battery":
                has_battery = True
                try:
                    capacity_text = (entry / "capacity").read_text(encoding="utf-8").strip()
                    source["capacity"] = int(capacity_text)
                except (OSError, ValueError):
                    pass

                # Try to read charge percent if capacity not available
                if "capacity" not in source:
                    try:
                        charge_text = (entry / "charge_now").read_text(encoding="utf-8").strip()
                        charge_full_text = (entry / "charge_full").read_text(encoding="utf-8").strip()
                        if charge_text and charge_full_text:
                            charge_now = int(charge_text)
                            charge_full = int(charge_full_text)
                            if charge_full > 0:
                                source["capacity"] = round((charge_now / charge_full) * 100)
                    except (OSError, ValueError):
                        pass

            # Read power now (current power draw in microwatts)
            try:
                power_text = (entry / "power_now").read_text(encoding="utf-8").strip()
                source["powerUw"] = int(power_text)
            except (OSError, ValueError):
                try:
                    # Try current_now as alternative
                    current_text = (entry / "current_now").read_text(encoding="utf-8").strip()
                    voltage_text = (entry / "voltage_now").read_text(encoding="utf-8").strip()
                    if current_text and voltage_text:
                        source["powerUw"] = int(current_text) * int(voltage_text) // 1000000
                except (OSError, ValueError):
                    pass

            sources.append(source)

    except OSError:
        pass

    # Filter out device-scoped batteries when system-scoped sources exist
    # Peripheral batteries (headset, mouse, etc.) should not be treated as host power
    system_sources = [s for s in sources if s.get("scope") == "System"]
    mains_sources = [s for s in sources if s.get("type") == "Mains"]
    usb_sources = [s for s in sources if s.get("type") == "USB"]

    # Prefer system-scoped sources; fall back to mains/usb; ignore device-scoped
    if system_sources:
        sources = system_sources
    elif mains_sources or usb_sources:
        sources = mains_sources + usb_sources
    else:
        # Only device-scoped batteries exist - treat as unavailable
        device_only_sources = [s for s in sources if s.get("scope") == "Device"]
        if device_only_sources:
            return {
                "available": False,
                "summary": "Power supply information unavailable",
                "sources": [],
            }

    # Build summary
    if not sources:
        return {
            "available": False,
            "summary": "No power sources detected",
            "sources": [],
        }

    # Determine overall status
    if has_battery:
        battery = next((s for s in sources if s["type"] == "Battery"), None)
        if battery:
            status = battery.get("status", "unknown")
            capacity = battery.get("capacity")
            if status in {"Charging", "Full"}:
                summary = "On AC power"
            elif status == "Discharging" and capacity is not None:
                summary = f"On battery ({capacity}%)"
            elif status == "Full":
                summary = "Battery full"
            else:
                summary = f"Battery: {status}"
        else:
            summary = "Power available"
    else:
        ac_sources = [s for s in sources if s["type"] == "Mains"]
        if ac_sources:
            summary = "AC power connected"
        else:
            summary = "Power source detected"

    return {
        "available": True,
        "summary": summary,
        "sources": sources,
    }

