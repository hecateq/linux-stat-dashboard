# PLASMOID PACKAGE KNOWLEDGE BASE

## OVERVIEW
Single-package Plasma 6 widget that consumes the local dashboard API and exposes a smaller card set than the web UI.

## STRUCTURE
```text
com.berkay.linuxstatuswidget/
├── metadata.json        # package id, name, Plasma metadata
└── contents/ui/main.qml # widget runtime, polling, fan actions, layout
```

## WHERE TO LOOK
| Task | Location | Notes |
|------|----------|-------|
| Rename/package metadata | `metadata.json` | package id/name/version/API level |
| Change widget runtime | `contents/ui/main.qml` | single QML entrypoint |
| Change data endpoint | `contents/ui/main.qml` | hardcoded `127.0.0.1:3580` URLs |
| Change expanded-state persistence | `contents/ui/main.qml`, root `app.py`, `tests/test_monitoring_wave.py` | uses existing `/api/config` contract |
| Change install behavior | root `install-widget.sh`, `uninstall-widget.sh` | outside this subtree, but tightly coupled |
| Change shared widget config | `contents/ui/main.qml`, root `app.py`, `tests/test_monitoring_wave.py` | `config.widget` contract |

## CONVENTIONS
- One-file runtime: most widget behavior lives in `main.qml`.
- Polling cadence is 5 seconds; reads `/api/metrics`, persists `config.widget` changes via `POST /api/config`, and fan writes POST `/api/fan-control`.
- Widget layout is driven by `config.widget.layout` plus the reduced widget card set.
- This UI is intentionally narrower than the dashboard: `summary`, `cpu`, `memory`, `gpu`, `disk`, `fan_control`, `status`.

## ANTI-PATTERNS
- Do not rename `com.berkay.linuxstatuswidget` casually; scripts and packaging depend on it.
- Do not assume a remote service; the widget expects a local backend on `127.0.0.1:3580`.
- Do not mirror every dashboard panel into QML; the smaller surface is intentional.
- Do not change port/endpoint assumptions without touching scripts/docs/service guidance together.

## NOTES
- Root install scripts manage user-systemd and `kpackagetool6`; the widget package alone is not the full deployment story.
- `main.qml` contains both presentation and network behavior, so endpoint changes and UI changes often land together.
