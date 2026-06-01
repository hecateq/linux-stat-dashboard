# STATIC FRONTEND KNOWLEDGE BASE

## OVERVIEW
Static dashboard frontend: one HTML shell, one monolithic JS controller, one shared stylesheet.

## STRUCTURE
```text
static/
├── index.html   # panel order, control markup, ids, data-panel/data-collapsible
├── app.js       # fetch/render/action logic, refresh loop, settings sync
└── styles.css   # tokens, grids, panels, badges, responsive layout
```

## WHERE TO LOOK
| Task | Location | Notes |
|------|----------|-------|
| Add/reorder panels | `index.html` | panel ids and collapsible wiring live here |
| Add API read/write behavior | `app.js` | `loadMetrics()`, `loadDiagnostics()`, `loadHostOverview()`, `postJSON()` |
| Change settings UI | `index.html`, `app.js` | dashboard/widget cards and layout controls must stay in sync |
| Change fan controls | `app.js` | `renderFanControl()`, `applyFanAction()` |
| Change host overview / diagnostics UX | `app.js` | diagnostics is optional+silent; host overview renders explicit fallback |
| Restyle cards/layout | `styles.css` | tokens live in `:root`; grids/panels below |

## CONVENTIONS
- Keep HTML IDs, `data-panel`, `data-collapsible`, and JS selectors synchronized.
- `loadMetrics()` is the refresh root; secondary panels piggyback on it.
- Dashboard card visibility persists through backend config; collapsible state persists through `localStorage`.
- Widget settings shown in the dashboard edit `config.widget`; they are not purely frontend-local.

## ANTI-PATTERNS
- Do not add a new panel/card toggle without updating default config in `app.py`, settings wiring in `app.js`, and the HTML controls.
- Do not silently swallow failures unless the panel is intentionally optional; diagnostics is optional, host overview is not.
- Do not edit root snapshot/QA artifacts as if they were live UI source files.
- Do not split API field names between frontend and backend; tests cover config contract drift for a reason.

## NOTES
- `app.js` is intentionally centralized; most UI changes touch one file rather than many modules.
- `styles.css` is shared across all dashboard sections, so layout changes are cross-cutting.
