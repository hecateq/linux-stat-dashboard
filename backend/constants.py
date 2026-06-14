from __future__ import annotations
import copy
from pathlib import Path
from typing import Any

APP_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = APP_DIR / "static"
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 3580
REFRESH_SECONDS = 5
TOP_PROCESS_COUNT = 8
FAN_CURVE_SERVICE = "nvidia-fan-curve.service"
GPU_FAN_MIN_SPEED = 25
GPU_FAN_MAX_SPEED = 100
GPU_FAN_SAFE_MIN_SPEED = 35
GPU_FAN_SAFE_MAX_SPEED = 90
CONFIG_DIR = Path.home() / ".config" / "linux-status-dashboard"
DATA_DIR = Path.home() / ".local" / "share" / "linux-status-dashboard"
CONFIG_PATH = CONFIG_DIR / "config.json"
AUDIT_LOG_PATH = DATA_DIR / "actions.log"
ALERT_HISTORY_LIMIT = 25
DEFAULT_HEARTBEAT_TTL_SECONDS = 60
MAX_HEARTBEAT_TTL_SECONDS = 3600
MAX_HEARTBEAT_ENTRIES = 64
DEFAULT_ALERT_COOLDOWN_SECONDS = 300
RUNTIME_ALERT_TTL_SECONDS = 900
RUNTIME_ALERT_RECOVERY_RETENTION_SECONDS = 120
SERVICE_LOG_LINE_LIMIT = 8
SAFE_PROCESS_ACTION = "lower_priority"
DEFAULT_NICE_INCREASE = 5
MAX_NICE_INCREASE = 10
HOST_OVERVIEW_REFRESH_SECONDS = 60
HOST_OVERVIEW_STALE_SECONDS = 120
HOST_OVERVIEW_MAX_LISTENERS = 8
HOST_OVERVIEW_MAX_CONNECTIONS = 8

PROTECTED_PROCESS_NAMES = frozenset(
    {
        "init",
        "systemd",
        "kthreadd",
        "dbus-daemon",
        "dbus-broker",
        "sddm",
        "xorg",
        "xwayland",
        "kwin",
        "kwin_wayland",
        "kwin_x11",
        "plasmashell",
        "ksmserver",
        "pipewire",
        "wireplumber",
    }
)

ALERT_THRESHOLD_KEYS = (
    "gpuTempWarning",
    "gpuTempCritical",
    "cpuTempWarning",
    "cpuTempCritical",
    "memoryWarning",
    "memoryCritical",
    "diskWarning",
    "diskCritical",
)

DEFAULT_WATCHED_PORTS = [
    {"label": "Dashboard", "host": "127.0.0.1", "port": DEFAULT_PORT},
    {"label": "Local web dev", "host": "127.0.0.1", "port": 3000},
    {"label": "Ollama", "host": "127.0.0.1", "port": 11434},
    {"label": "PostgreSQL", "host": "127.0.0.1", "port": 5432},
    {"label": "Redis", "host": "127.0.0.1", "port": 6379},
    {"label": "MongoDB", "host": "127.0.0.1", "port": 27017},
]

DEFAULT_PING_TARGETS = [
    {"label": "Loopback IPv4", "host": "127.0.0.1"},
    {"label": "Localhost", "host": "localhost"},
    {"label": "Loopback IPv6", "host": "::1"},
]

DEVELOPER_SERVICE_ALLOWLIST = [
    {
        "id": "linux-status-dashboard",
        "label": "Linux Status Dashboard",
        "units": [
            {"name": "linux-status-dashboard.service", "scope": "user"},
            {"name": "linux-status-dashboard.service", "scope": "system"},
        ],
        "ports": [DEFAULT_PORT],
    },
    {
        "id": "nvidia-fan-curve",
        "label": "NVIDIA Fan Curve",
        "units": [{"name": FAN_CURVE_SERVICE, "scope": "user"}],
        "ports": [],
    },
    {
        "id": "docker",
        "label": "Docker",
        "units": [
            {"name": "docker.service", "scope": "system"},
            {"name": "docker.socket", "scope": "system"},
        ],
        "ports": [],
    },
    {
        "id": "postgresql",
        "label": "PostgreSQL",
        "units": [
            {"name": "postgresql.service", "scope": "system"},
            {"name": "postgresql@.service", "scope": "system"},
        ],
        "ports": [5432],
    },
    {
        "id": "redis",
        "label": "Redis",
        "units": [
            {"name": "redis.service", "scope": "system"},
            {"name": "redis-server.service", "scope": "system"},
        ],
        "ports": [6379],
    },
    {
        "id": "mongodb",
        "label": "MongoDB",
        "units": [
            {"name": "mongod.service", "scope": "system"},
            {"name": "mongodb.service", "scope": "system"},
        ],
        "ports": [27017],
    },
    {
        "id": "ollama",
        "label": "Ollama",
        "units": [{"name": "ollama.service", "scope": "system"}],
        "ports": [11434],
    },
]

SERVICE_ACTION_ALLOWLIST: dict[str, dict[str, Any]] = {
    "nvidia-fan-curve": {
        "label": "NVIDIA Fan Curve",
        "scope": "user",
        "unit": FAN_CURVE_SERVICE,
        "actions": ["restart"],
    },
    "docker": {
        "label": "Docker",
        "scope": "system",
        "unit": "docker.service",
        "actions": ["start", "stop", "restart"],
    },
    "postgresql": {
        "label": "PostgreSQL",
        "scope": "system",
        "unit": "postgresql.service",
        "actions": ["start", "stop", "restart"],
    },
    "redis": {
        "label": "Redis",
        "scope": "system",
        "unit": "redis.service",
        "actions": ["start", "stop", "restart"],
    },
    "mongodb": {
        "label": "MongoDB",
        "scope": "system",
        "unit": "mongod.service",
        "actions": ["start", "stop", "restart"],
    },
    "ollama": {
        "label": "Ollama",
        "scope": "system",
        "unit": "ollama.service",
        "actions": ["start", "stop", "restart"],
    },
}

FAN_PROFILE_SPEEDS = {
    "silent": 45,
    "balanced": 60,
    "performance": 75,
    "extreme": 90,
}

FAN_PROFILE_LABELS = {
    "curve": "Curve",
    "silent": "Silent",
    "balanced": "Balanced",
    "performance": "Performance",
    "extreme": "Extreme",
    "custom": "Custom",
}

DEFAULT_CONFIG: dict[str, Any] = {
    "app": {
        "theme": "calm-dark",
        "layout": "adaptive",
        "refreshIntervalMs": REFRESH_SECONDS * 1000,
    },
    "dashboard": {
        "layout": "normal",
        "cards": [
            "summary",
            "alerts",
            "cpu",
            "power",
            "network",
            "ping",
            "disk_io",
            "developer",
            "heartbeat",
            "temperatures",
            "disks",
            "top_processes",
            "swap_process",
            "fans_gpu",
            "history",
            "audit_log",
            "automation",
            "diagnostics",
            "host_overview",
            "phase2_alerts",
            "doctor_panel",
            "capability_matrix",
            "exposure_risk",
            "audit_log_status",
            "alert_history",
            "events",
            "history_storage_status",
            "audit_rotation_status",
            "automation_control_center",
            "audit_explorer",
            "notification_center",
            "settings_control_center",
            "history_management",
            "metric_performance",
            "health_timeline",
        ],
    },
    "fan": {
        "mode": "curve",
        "profile": "balanced",
        "manualSpeed": 60,
        "allowAdvancedRange": False,
    },
    "widget": {
        "expanded": False,
        "layout": "normal",
        "showHealthScore": True,
        "showAlertBadge": True,
        "showNotificationBadge": True,
        "showBackendStatus": True,
        "cards": [
            "summary",
            "cpu",
            "memory",
            "gpu",
            "disk",
            "fan_control",
            "status",
        ],
    },
    "alerts": {
        "gpuTempWarning": 80,
        "gpuTempCritical": 87,
        "cpuTempWarning": 85,
        "cpuTempCritical": 92,
        "memoryWarning": 90,
        "memoryCritical": 96,
        "diskWarning": 92,
        "diskCritical": 97,
        "cooldownSeconds": DEFAULT_ALERT_COOLDOWN_SECONDS,
        "maxRecords": 500,
        "resolvedRetentionDays": 7,
    },
    "developer": {
        "watchedPorts": copy.deepcopy(DEFAULT_WATCHED_PORTS),
    },
    "ping": {
        "targets": copy.deepcopy(DEFAULT_PING_TARGETS),
        "cacheSeconds": 30,
        "timeoutSeconds": 1.0,
    },
    "automation": {
        "ui": {
            "showSuggestions": True,
            "showRecentHistory": True,
        },
        "fanCurveSelfHeal": {
            "enabled": True,
            "cooldownSeconds": 900,
        },
        "diskSpaceAlert": {
            "enabled": True,
            "cooldownSeconds": 1800,
        },
        "maxRecords": 500,
    },
    "history": {
        "metrics": {
            "maxSamples": 720,
            "retentionSeconds": 3600,
            "sizeWarningBytes": 5242880,
        },
    },
    "audit": {
        "rotation": {
            "enabled": False,
            "mode": "suggested",
            "maxBytes": 10485760,
            "maxEntries": 5000,
            "keepArchives": 5,
        },
    },
}

# Phase 10 — Metrics Performance & Health Timeline
HEALTH_TIMELINE_PATH = DATA_DIR / "health-timeline.jsonl"
HEALTH_TIMELINE_MAX_RECORDS = 1000
HEALTH_TIMELINE_DEFAULT_LIMIT = 100
HEALTH_TIMELINE_SLOW_COLLECTOR_THRESHOLD_MS = 2000

DEFAULT_PERFORMANCE_CONFIG: dict[str, Any] = {
    "performance": {
        "slowCollectorThresholdMs": 2000,
        "metricsPerformanceEnabled": True,
    },
    "healthTimeline": {
        "enabled": True,
        "maxRecords": 1000,
    },
}

AUTOMATION_FAN_CURVE_TRIGGER_SAMPLES = 3
AUTOMATION_MIN_COOLDOWN_SECONDS = 60
AUTOMATION_MAX_COOLDOWN_SECONDS = 86400
AUTOMATION_EVALUATION_INTERVAL_SECONDS = 30

# Phase 4 — Automation Registry & History
AUTOMATION_HISTORY_PATH = DATA_DIR / "automation-history.jsonl"
AUTOMATION_HISTORY_MAX_RECORDS = 500
AUTOMATION_HISTORY_DEFAULT_LIMIT = 50

# Phase 4 — Audit Rotation Policy Config Defaults
AUDIT_ROTATION_DEFAULT_ENABLED = False
AUDIT_ROTATION_DEFAULT_MODE = "suggested"
AUDIT_ROTATION_DEFAULT_MAX_BYTES = 10485760  # 10 MB
AUDIT_ROTATION_DEFAULT_MAX_ENTRIES = 5000
AUDIT_ROTATION_DEFAULT_KEEP_ARCHIVES = 5

PROC_ROOT = Path("/proc")
DISK_SECTOR_BYTES = 512
METRIC_HISTORY_RETENTION_SECONDS = 3600
METRIC_HISTORY_MAX_SAMPLES = 720
METRIC_HISTORY_MIN_INTERVAL_SECONDS = 1
HISTORY_LOG_PATH = DATA_DIR / "history.jsonl"
ALERTS_LOG_PATH = DATA_DIR / "alerts.jsonl"
ALERT_HISTORY_MAX_RECORDS = 500
ALERT_HISTORY_DEFAULT_LIMIT = 50
DEFAULT_EVENT_LIMIT = 50
MAX_EVENT_LIMIT = 200
AUDIT_LOG_ROTATION_MAX_BYTES = 10 * 1024 * 1024
AUDIT_LOG_ROTATION_MAX_ENTRIES = 5000

# Phase 5 — Notification & Response Center
NOTIFICATIONS_LOG_PATH = DATA_DIR / "notifications.jsonl"
NOTIFICATION_MAX_RECORDS = 500
NOTIFICATION_DEFAULT_LIMIT = 50
NOTIFICATION_MAX_LIMIT = 200
NOTIFICATION_COOLDOWN_DEFAULT = 900  # 15 minutes
NOTIFICATION_QUIET_HOURS_START_DEFAULT = "23:00"
NOTIFICATION_QUIET_HOURS_END_DEFAULT = "07:00"
NOTIFICATION_SNOOZE_MIN_SECONDS = 60
NOTIFICATION_SNOOZE_MAX_SECONDS = 86400
NOTIFICATION_SNOOZE_DEFAULT_SECONDS = 3600
NOTIFICATION_TEST_TITLE_MAX_LENGTH = 120
NOTIFICATION_TEST_MESSAGE_MAX_LENGTH = 500
DESKTOP_NOTIFY_COMMANDS = ("notify-send", "kdialog", "qdbus", "qdbus-qt6", "dbus-send")

DEFAULT_NOTIFICATION_CONFIG: dict[str, Any] = {
    "notifications": {
        "enabled": False,
        "maxRecords": 500,
        "desktop": {
            "enabled": False,
            "command": "auto",
            "minSeverity": "critical",
        },
        "dashboard": {
            "enabled": True,
            "minSeverity": "warning",
        },
        "cooldownSeconds": NOTIFICATION_COOLDOWN_DEFAULT,
        "quietHours": {
            "enabled": False,
            "start": NOTIFICATION_QUIET_HOURS_START_DEFAULT,
            "end": NOTIFICATION_QUIET_HOURS_END_DEFAULT,
        },
        "categories": {
            "cpu": True,
            "memory": True,
            "disk": True,
            "gpu": True,
            "fan": True,
            "service": True,
            "host": True,
            "system": True,
        },
    },
}

NOTIFICATION_SEVERITIES = ("info", "warning", "critical")
NOTIFICATION_STATUSES = ("queued", "sent", "suppressed", "failed", "dismissed", "snoozed")
NOTIFICATION_CHANNELS = ("dashboard", "desktop")
NOTIFICATION_CATEGORIES = ("cpu", "memory", "disk", "gpu", "fan", "service", "host", "system")


TEMPERATURE_TOKENS = (
    "temp",
    "tctl",
)
