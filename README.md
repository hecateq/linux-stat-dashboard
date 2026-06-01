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
