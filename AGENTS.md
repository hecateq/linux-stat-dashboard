# PROJECT KNOWLEDGE BASE

**Generated:** 2026-05-24T15:30:00+03:00
**Git:** unavailable in this workspace (not a git repo)

## OVERVIEW
Local-only Linux system dashboard. `backend/` paketi static web arayüzünü, Plasma 6 widget'ını besleyen ve fan curve kurtarma otomasyonu çalıştıran Python stdlib tabanlı backend sunucusudur. `app.py` modüler backend'i başlatan facade görevi görür.

## STRUCTURE
```text
LinuxStatusProjem/
├── app.py                                  # Entry point facade/proxy
├── backend/                                # Modular backend packages
│   ├── server.py                           # HTTP Server & API routes
│   ├── utils.py                            # Shared OS & helper utilities
│   ├── config.py                           # Configuration & sanitization
│   ├── constants.py                        # Constants & default configs
│   ├── automation.py                       # Self-heal & anomaly engine
│   └── metrics/                            # Metric collector modules
│       ├── cpu.py                          # CPU core & temperature usage
│       ├── disk.py                         # Storage SMART/health & layout
│       ├── gpu.py                          # NVIDIA GPU primary telemetry
│       ├── amd_gpu.py                      # AMD GPU fallback telemetry
│       ├── memory.py                       # RAM & Swap allocation
│       ├── network.py                      # Network interfaces & ping probe
│       └── host.py                         # Identity, firewall, developer & docker services
├── static/                                 # Dashboard HTML/CSS/JS
├── plasmoid/com.berkay.linuxstatuswidget/  # Plasma 6 widget package
├── systemd/                                # User service unit
├── tests/                                  # stdlib unittest contract suite
├── docs/                                   # Canonical architecture/system notes
└── .playwright-mcp/ + qa-* + *.yml/log     # Generated QA evidence, not source
```

## WHERE TO LOOK
| Task | Location | Notes |
|------|----------|-------|
| Add/change API route | `backend/server.py` | `DashboardHandler.do_GET()` / `do_POST()` |
| Change config contract | `backend/config.py`, `backend/constants.py` | `sanitize_config()` / `DEFAULT_CONFIG` |
| Change dashboard UI | `static/index.html`, `static/app.js` | UI IDs and JS selectors |
| Change widget UI | `plasmoid/com.berkay.linuxstatuswidget/contents/ui/main.qml` | separate QML UI, same backend contract |
| Change service/install flow | `install-widget.sh`, `systemd/` | user-systemd setup |
| Change host exposure / diagnostics | `backend/metrics/host.py` | host & developer telemetry |
| Change automation / anomaly engine | `backend/automation.py` | rules engine, Z-Score anomaly & heartbeat |
| Change GPU telemetry | `backend/metrics/gpu.py`, `backend/metrics/amd_gpu.py` | NVIDIA & AMD GPU metrics |
| Update architecture docs | `docs/system-overview.md` | canonical doc |

## CODE MAP
| Symbol | Type | Location | Role |
|--------|------|----------|------|
| `main` | function | `backend/server.py` | backend bootstrap, port binding |
| `DashboardHandler` | class | `backend/server.py` | static serving + API surface |
| `sanitize_config` | function | `backend/config.py` | normalizes dashboard/widget/fan/ping/automation config |
| `collect_metrics` | function | `backend/server.py` | primary dashboard payload aggregator |
| `evaluate_automation_rules` | function | `backend/automation.py` | evaluates multi-rule engine (fan curve, disk space, rolling anomaly) |
| `loadMetrics` | function | `static/app.js` | frontend refresh root |
| `renderDeveloperStatus` | function | `static/app.js` | renders ports, services, and docker containers |
| `PlasmoidItem` | QML root | `plasmoid/.../contents/ui/main.qml` | widget polling, bestCpuTemp fallback, health.status bindings |

## CONVENTIONS
- Plain Python stdlib server. No Flask/FastAPI, no package manifest, no build pipeline, no CI files.
- Default runtime is local-only: `127.0.0.1:3580`. Write endpoints rely on loopback checks.
- Persistent config/log state lives in XDG paths under `~/.config/linux-status-dashboard/` and `~/.local/share/linux-status-dashboard/`.
- Dashboard and widget share backend config, but each has its own layout/cards contract.
- Tests import `backend` package components, patch module globals, and restore state in `tearDown()`.

## ANTI-PATTERNS (THIS PROJECT)
- Do not treat `.playwright-mcp/`, `qa-*.png`, `*.log`, `*snapshot*.md`, or root `*.yml` files as canonical source.
- Do not widen local-only guarantees casually; localhost guards, service allowlists, and protected processes are intentional safety boundaries.
- Do not change widget port/endpoint assumptions without updating `main.qml`, README/docs, and install/service guidance together.
- Do not treat device-scoped peripheral batteries as host power; backend intentionally filters them out.
- Safe process action only lowers scheduling priority; it is not a kill/restart/escalation surface.

## UNIQUE STYLES
- UI is status-first: summary and action cards come before dense diagnostic panels.
- `static/index.html` and `static/app.js` are deliberately hard-wired through fixed IDs and `data-panel` / `data-collapsible`.
- Plasma widget is intentionally narrower than the web dashboard; it is not a 1:1 clone.
- `SCAN_REPORT.md` is historical context, not the source of truth.

## COMMANDS
```bash
python3 app.py
python3 app.py --host 127.0.0.1 --port 3580
python3 -m unittest tests.test_monitoring_wave
./install-widget.sh
./uninstall-widget.sh
systemctl --user status linux-status-dashboard.service
```

## NOTES
- Ignore `tests/__pycache__/` and other generated caches when documenting structure.
- Modulary layout splits duties cleanly: `server.py` runs loop, `metrics/` poll devices.
