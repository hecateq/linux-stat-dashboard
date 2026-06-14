# Linux Status Dashboard

Local web dashboard for watching system temperatures, CPU activity, network I/O, RAM, swap, disk usage, GPU telemetry, fan speeds and top processes.

## Features

- CPU / motherboard / NVMe / GPU temperature overview
- Live CPU usage with per-core activity sampling
- Interface-level network I/O sampling from `/proc/net/dev`
- Disk read/write throughput sampling from `/proc/diskstats`
- RAM and swap usage
- Per-process swap visibility from `/proc/*/status`
- Mounted disk usage cards
- NVIDIA GPU utilization and VRAM usage when `nvidia-smi` is available
- Per-process GPU VRAM visibility when `nvidia-smi --query-compute-apps` is available
- Short-window in-memory history for CPU, memory, network, disk I/O, GPU temperature and fan RPM trends
- Fan RPM list from `lm-sensors`
- Web dashboard GPU fan control with named profiles and a release-to-apply manual slider
- Plasma widget GPU fan control with named profiles and a release-to-apply manual slider
- Persistent local config for refresh rate, alert thresholds, fan-range mode, dashboard layout/card visibility, and widget layout/card visibility
- Action audit log for fan/config/alert transitions
- Alert cooldown/dedupe plus critical surfacing for local fan-control failures
- Local developer status: watched ports, service status, and localhost-only heartbeat API
- Read-only local diagnostics endpoint with command, config, fan-control and recent service-log visibility
- Localhost-only audited service-action endpoint for restarting the allowlisted NVIDIA fan-curve helper service (narrow local control, not general service management)
- Top memory-consuming processes enriched with CPU, swap and VRAM columns
- Multi-card action-oriented overview at the top of the dashboard with five cards: priority, thermals/fan, storage, developer runtime, and host/network exposure
- Quick-action buttons in each card can reveal relevant hidden/collapsed dashboard panels before scrolling
- Read-only power / CPU policy panel with governor and frequency range summary
- Storage health / SMART status visibility on disk cards
- Python stdlib `unittest` harness for the new parser/collector logic
- Built-in port safety: refuses to start if port `3580` is already in use
- Local automation & rules status panel with conservative self-heal capabilities
- Fan-curve self-heal rule (local-only, conservative scope with cooldown/gate logic)

## Full system documentation

For the full end-to-end technical document, see:

- [`docs/system-overview.md`](docs/system-overview.md)

## Phase 10 — Metrics Engine Performance & System Health Timeline

- **Collector Timing Instrumentation**: `collectorPerformance` field added to `/api/metrics` — per-collector timing (durationMs, status ok|slow|failed, error, cached), total duration, slow/failed collector lists, slow threshold configuration.
- **Safe Collector Wrapper**: `collect_with_timing()` helper wraps any collector function with time.monotonic() timing, safe error handling (no raw stack traces), and fallback value on failure.
- **Metric Cache Visibility**: `cacheStatus` field in `/api/metrics` exposes ping and host overview cache state (cached, cacheAgeSeconds, cacheTtlSeconds).
- **Health Timeline Persistence**: JSONL file at `~/.local/share/linux-status-dashboard/health-timeline.jsonl`. Max 1000 records. Duplicate spam prevention within same refresh cycle. Corrupt lines skipped on load.
- **`GET /api/health-timeline`**: Read-only endpoint with limit (default 100, max 1000) and status filter (good|warning|critical). Returns generatedAt, summary totals, retention metadata, sanitized storage path.
- **Metrics Performance Endpoint Decision**: `collectorPerformance` integrated into `/api/metrics`. No separate `/api/metrics-performance` endpoint.
- **Fan Control Diagnostics**: Enhanced `fanControlDiagnostics` in doctor permissions — telemetryReadable, writeAllowed, lastError, mode, profile, providerAvailability, permissionSuggestion, offlineActionDisabledReason.
- **Dashboard Metric Performance Panel**: New `metric_performance` panel showing total duration, collector list with timing/status badges, slow/failed collectors, cache status.
- **Dashboard Health Timeline Panel**: New `health_timeline` panel showing recent timeline records (score, status, active/critical/warning alert counts, slow/failed collectors, timestamp, summary).
- **Snapshot Enhancement**: `metricPerformanceSummary` and `healthTimelineSummary` added to snapshot (summary only, no raw dumps).
- **Config Backward Compatibility**: New `config.performance.slowCollectorThresholdMs/metricsPerformanceEnabled` and `config.healthTimeline.enabled/maxRecords` with safe clamping.
- **31 new tests** covering collector timing, cache status, health timeline persistence, endpoint, fan diagnostics, snapshot, config, and frontend validation.
- No new external dependencies. No QML/widget changes. No WebSocket/SSE.
- Backward-compatible: Old configs load without errors.

## Phase 9 — Dashboard UX Polish & Information Architecture

- **Dashboard IA Restructure**: Workspaces renamed to Overview, Operations, History, Settings. Panels reorganized into cleaner hierarchy: critical/operational panels in Overview, live telemetry/fan control in Operations, history/log/export in History, configuration in Settings.
- **Status Header Bar**: Compact top-level status header showing overall health score, active critical/warning alert counts, backend online/offline state, notification failed/suppressed count, storage warning count, and last refresh time. Graceful missing payload handling.
- **Panel Density & Visual Hierarchy**: Standardized title/subtitle layout, contrast-aware badge text colors, improved spacing, empty/loading/error state helpers (`createEmptyState`, `createLoadingState`, `createErrorState`, `safeRender`, `truncateText`).
- **Settings Control Center**: Clear subsections (Widget Visibility, Notification Policy, Audit Rotation, Automation, Dashboard Cards, Config Status). Save All Settings / Reload From Backend with changed sections messages. Automatic audit mode warning.
- **History Management UX**: Clean storage status display with readable entry/size/retention layout, warning badges, simplified Export Center that avoids rendering large JSON in the DOM (prefers download-ready state).
- **Audit Explorer UX**: Compact filters, result summary (matched, returned, truncated), performance warning (scan limit), truncated payload display (no raw full payload), clear empty state.
- **Notification Center UX**: Simplified policy summary/capability display, consistent badges for failed/suppressed/dismissed/snoozed, clearer test notification area, dismiss/snooze only where appropriate, simpler quiet hours/cooldown explanation.
- **Accessibility**: Dynamic aria-labels on collapsible panel toggle buttons, contrast-aware badge text (`#86efac`/`#fcd34d`/`#fda4af`), proper aria-expanded/aria-controls, visible focus outline preserved.
- **Frontend State Consistency**: Notification data cached for status header, re-render from normalized config after settings save, graceful backend unavailable handling.
- No new API endpoints. No QML/widget changes. Backward-compatible config. No new external dependencies.

## Phase 8 — Performance & History Dashboard

- **History Config**: Backward-compatible `config.history.metrics` (maxSamples, retentionSeconds, sizeWarningBytes), `alerts.maxRecords/resolvedRetentionDays`, `notifications.maxRecords`, `automation.maxRecords`.
- **Storage Status API**: `GET /api/storage-status` — Summarizes all JSONL storage (metric/alert/notification/automation history, audit log, audit archives) with totals, warnings, per-item metadata.
- **History Export API**: `GET /api/export/history?type=metrics|alerts|notifications|automation|audit|events&format=json&limit=500` — Export history data with safe audit payload summarization.
- **Audit Search Performance Guard**: Response now includes `performance` metadata (scannedApproxLines, scanLimit, truncatedDueToScanLimit, sizeWarning).
- **Events Performance Guard**: Response now includes `sourcesReturned` and `scanLimited` metadata.
- **Snapshot Enhancement**: Response now includes `storageSummary` (summary only, no raw dump).
- **Config Status Enhancement**: `inspect_config_state()` returns config/data paths, storage status summary, history config summary, last changed sections, defaults note.
- **Settings UI Cleanup**: Dashboard card toggles and Settings Control Center card list are now synchronized bidirectionally. Enable All/Disable All/Reset Defaults sync both views.
- **History Management Panel**: Shows storage item status, size warnings, retention policy, audit archive count. Includes **History Retention Settings** controls (maxSamples, retentionSeconds, sizeWarningBytes) saving via POST /api/config.
- **Export Center**: Type/format/limit selectors, export button, copy/download JSON with truncated preview for large exports.
- Backward-compatible: All new config fields default to safe values. Old configs load without errors.
- No QML/widget modifications needed.
- 28 new tests covering config sanitization, storage status, export, audit performance, events performance, snapshot, config status, and frontend validation.

## Phase 7 — Config UI Expansion & Settings Control Center

- **Settings Control Center Panel**: Central dashboard panel for managing all configuration categories.
- **Widget Visibility Settings**: Toggle `showHealthScore`, `showAlertBadge`, `showNotificationBadge`, `showBackendStatus` via checkboxes in the dashboard UI. Saved via `POST /api/config`. Separate from widget layout toggles.
- **Notification Policy Settings**: Manage `config.notifications` — enabled, desktop/dashboard channel toggles, desktop command selection, minSeverity selectors, cooldownSeconds, quietHours enabled/start/end, category checkboxes.
- **Audit Rotation Policy Settings**: Manage `config.audit.rotation` — enabled, mode (suggested/manual/automatic), maxBytes, maxEntries, keepArchives. Warning displayed when automatic mode is selected.
- **Automation Preferences UI**: Configure `config.automation.ui.showSuggestions` and `showRecentHistory` (both default true).
- **Dashboard Card Visibility Manager**: Batch toggle all dashboard card IDs via Enable All, Disable All, or Reset Defaults buttons. Card list mirrors the existing dashboard card toggle list.
- **Config Validation Feedback**: `POST /api/config` response now includes a `"changed"` array listing the top-level sections that were modified. Success/error feedback on the frontend.
- **Config Status Display**: Shows config path, data path, and config version in the settings panel.
- Backward-compatible: All new config fields default to safe values. Old configs load without errors. `sanitize_config()` handles missing keys gracefully.
- No QML/widget modifications needed for this phase.
- 21 new tests covering config sanitization, save/load behavior, and API contract verification.

## Phase 6 — Widget Sync & Compact Status Center

- **Widget Health Score**: Backend `health.score` (0-100) ve `health.status` değerlerini compact/expanded modda gösterir.
- **Active Alert Badge**: `phase2Alerts` üzerinden aktif alert sayısı, kritik/uyarı ayrımı, en kritik başlık.
- **Notification Badge**: `GET /api/notifications?limit=20` üzerinden bildirim sayısı, failed/suppressed, en son başlık.
- **Backend Offline State**: Backend online/offline/degraded durumu, son refresh zamanı, friendly hata mesajı.
- **Open Dashboard Action**: `Qt.openUrlExternally("http://127.0.0.1:3580")` ile güvenli dashboard açma.
- **Fan Controls Offline Guard**: Backend offline iken fan kontrolleri otomatik devre dışı.
- **Widget Config Toggles**: `showHealthScore`, `showAlertBadge`, `showNotificationBadge`, `showBackendStatus` ile özellikler kapatılabilir.
- Backward-compatible: Eski config'lerde yeni alanlar yoksa varsayılan `true` kabul edilir.

## Phase 5 — Notification & Response Center

- `GET /api/notifications` — Read-only notification history with policy, capability, and status/severity filtering.
- `POST /api/notifications/action` — Dismiss, snooze, or mark_read notifications (localhost-only).
- `POST /api/notifications/test` — Send test notifications to dashboard or desktop (localhost-only).
- Desktop notification capability auto-detection (`notify-send`, `kdialog`, `qdbus`, `dbus-send`) with graceful fallback.
- Notification history persisted to `~/.local/share/linux-status-dashboard/notifications.jsonl` (JSONL, max 500 records).
- Configurable notification policy: enabled/disabled, per-channel minSeverity, category filters, quiet hours, cooldown/dedupe.
- Desktop notifications default off — opt-in only.
- Dashboard **Notification Center** panel with policy summary, capability status, counts, test controls, and dismiss/snooze actions.
- Alert response state linked to notification actions (dismiss/snooze without marking alerts as resolved).
- Snapshot endpoint enhanced with `notificationSummary`, `notificationCapabilitySummary`, `quietHoursSummary`.

## Phase 4 — Automation & Audit Control Center

- `GET /api/automation` — Read-only automation rule registry with status, cooldown, and recent history.
- `POST /api/automation/action` — Safe action endpoint (localhost-only). Only `audit_log_rotation` + `run_now` supported.
- `GET /api/audit-log/search` — Search/filter audit log with type, severity, text query, and since filters.
- Automation history persisted to `~/.local/share/linux-status-dashboard/automation-history.jsonl` (JSONL format, max 500 records).
- Audit rotation policy config (`config.audit.rotation`) — default disabled, suggested mode.
- Dashboard panels: **Automation Control Center** and **Audit Explorer** on the Deep Dive workspace.
- Existing automation rules (fan-curve self-heal, disk space alert) remain unchanged in the existing automation panel.

## Run

```bash
cd /path/to/LinuxStatusProjem
python3 app.py
```

Or from any checkout location:

```bash
python3 app.py
```

Then open:

```text
http://127.0.0.1:3580
```

## Optional arguments

```bash
python3 app.py --host 127.0.0.1 --port 3580
```

You can also override with environment variables:

```bash
DASHBOARD_HOST=127.0.0.1 DASHBOARD_PORT=3580 python3 app.py
```

## Port conflict behavior

If something else is already using `3580`, the app exits immediately and prints the conflicting listener. That prevents accidental clashes with other local services.

## KDE Plasma widget

Widget uses a collapsed/expanded behavior for progressive disclosure. In collapsed mode (default), it shows a calm summary with compact fan status only. Expanded mode reveals detailed metrics and the full GPU fan control panel. The widget remains intentionally narrower than the web dashboard.

This project also includes a Plasma 6 desktop widget that consumes the local API from `http://127.0.0.1:3580/api/metrics`.

## Local persistence

The backend now creates these local files on demand:

- `~/.config/linux-status-dashboard/config.json`
- `~/.local/share/linux-status-dashboard/actions.log`

Short-window metric history is persisted to a JSONL file on disk under `~/.local/share/linux-status-dashboard/history.jsonl` and loaded back on service restart. No SQLite database is required.

## Diagnostics API

`GET /api/diagnostics` returns a local-only, read-only diagnostics snapshot for the current backend instance. It bundles command availability (`nvidia-smi`, `nvidia-settings`, `sensors`), fan write allowance, config presence/validity, watched port and developer service state, recent alert/audit context, and recent service log snippets when `journalctl` access is available.

## GPU fan control write path

Manual GPU fan writes use `sudo -n nvidia-settings`. The backend now auto-discovers the active graphical session (`XAUTHORITY`, `DISPLAY`, `WAYLAND_DISPLAY`, `XDG_RUNTIME_DIR`, and the user DBus session bus) and replaces stale session hints when they no longer point at real files, so the user-systemd dashboard service can stay writable instead of falling back to read-only after login changes. The install script still imports the current session environment into the user systemd manager before it starts the dashboard service.

If fan telemetry works but the UI still reports read-only, verify that `sudo -n nvidia-settings -q GPUFanControlState -t` succeeds for your user, then restart the dashboard service after logging in so the backend can re-check the current session files and alternate local display/auth combinations. Re-running `./install-widget.sh` is the heavier but valid recovery path if you also want to refresh the service install flow.

## Host Overview API

`GET /api/host-overview` returns network exposure context including firewall state, listening sockets, active connections, and identity summary. The response includes `meta.cached`, `meta.cacheAgeSeconds`, and `meta.staleAfterSeconds` fields to indicate cache freshness. The web dashboard displays this data in three places:
- the top summary `Host exposure` card,
- the action-oriented overview card,
- the detailed collapsible panel in the advanced section.

### Install the widget and user service

The install script renders the user service with the current checkout path and resolved `python3` path:

```bash
cd /path/to/LinuxStatusProjem
chmod +x install-widget.sh uninstall-widget.sh
./install-widget.sh
```

Then open **Add Widgets** in KDE and add **Linux Status Widget** to the desktop.

**Fedora notes:**
- Requires Python 3 (already available on Fedora)
- User systemd is used for the backend service
- KDE Plasma 6 widget tooling required (`kpackagetool6`)
- firewalld integration is already supported by the backend
- Default runtime is local-only (`127.0.0.1:3580`)

### Remove it later

```bash
./uninstall-widget.sh
```
