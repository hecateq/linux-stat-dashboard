# Phase 4 Automation & Audit Control Report

## Summary
Phase 4 implements the Automation & Audit Control Center with 7 major features: Automation Rule Registry, Automation History Persistence, GET /api/automation endpoint, POST /api/automation/action endpoint, GET /api/audit-log/search endpoint, Audit Rotation Policy Config, Dashboard Automation Control Center and Audit Explorer panels. 22 new tests added (148 total, all passing). Zero new dependencies.

## Project Root
`/home/berkay/Masaüstü/Projeler/LinuxStatusProjem`

## Changed Files
- `backend/constants.py` — Added `AUTOMATION_HISTORY_PATH`, `AUTOMATION_HISTORY_MAX_RECORDS`, `AUTOMATION_HISTORY_DEFAULT_LIMIT`, `AUDIT_ROTATION_DEFAULT_*` constants. Added `audit.rotation` to `DEFAULT_CONFIG`. Added `automation_control_center`, `audit_explorer` card IDs.
- `backend/automation.py` — Added `build_automation_rule_registry()`, `_build_registry_entry()`, `_automation_history_event()`, `load_automation_history_from_disk()`, `build_automation_payload_v2()`, `build_audit_search_payload()`. Added `AUTOMATION_HISTORY_LOCK` thread lock.
- `backend/config.py` — Added audit rotation policy sanitization in `sanitize_config()`. Imported `AUDIT_ROTATION_DEFAULT_*` constants.
- `backend/server.py` — Added imports for new automation functions. Added routes for `GET /api/automation`, `GET /api/audit-log/search`, `POST /api/automation/action`. Enhanced snapshot with `automationSummary`, `auditSearchSummary`, `auditRotationPolicySummary`.
- `static/index.html` — Added `automation_control_center` and `audit_explorer` collapsible panels with controls. Added card toggle checkboxes.
- `static/app.js` — Added `renderAutomationControlCenter()`, `renderAuditExplorer()`, `performAuditExplorerSearch()` with debounce. Added automation fetch to refresh loop. Added event listeners for audit explorer inputs and search button.
- `tests/test_monitoring_wave.py` — Added 22 new tests covering automation registry shape, risky actions, fields, enabled defaults, history write/read/corrupt/max, payload v2 summary/limits/bad params, audit search limit/filters/bad params/sensitive output/since/empty, rotation config backward compatibility/old config/normalization/automatic default, phase 4 card IDs, generatedAt field.
- `docs/api-contract.md` — Documented GET /api/automation, POST /api/automation/action, GET /api/audit-log/search, automation history persistence, audit rotation policy config, snapshot additions, dashboard panels, security boundaries.
- `README.md` — Added Phase 4 feature summary.
- `docs/system-overview.md` — Updated test count to 148, added Phase 4 API endpoints and dashboard panel descriptions.

## Created Files
- `PHASE_4_AUTOMATION_AUDIT_CONTROL_REPORT.md` — This file.

## Backend Features Added
1. **Automation Rule Registry** (`build_automation_rule_registry()`): 6 rules — audit_log_rotation, alert_history_retention, metric_history_retention, doctor_issue_detection, audit_log_size_warning, history_size_warning. Each with id, label, category, enabled, mode, status, lastRunAt, lastResult, lastMessage, nextEligibleAt, cooldownSeconds, safeToRun, requiresLocalhost, description, blockedReason.
2. **Automation History Persistence** (`_automation_history_event()`, `load_automation_history_from_disk()`): JSONL at `~/.local/share/linux-status-dashboard/automation-history.jsonl`. Event model with id (UUID), ruleId, timestamp, type, severity, title, message, result, reason, metadata. Max 500 records, corrupt lines skipped.
3. **GET /api/automation**: Read-only endpoint. Response includes generatedAt, summary (totalRules, enabled, blocked, suggestions), rules, recentHistory. Optional `?historyLimit=20` with safe fallback.
4. **POST /api/automation/action**: Localhost-only. Only `audit_log_rotation` + `run_now` supported. Unknown rule/action rejected. Calls existing `handle_audit_rotation()`. Writes result to automation history and audit log.
5. **GET /api/audit-log/search**: Filters: limit (50 default, max 200), type, severity, q (case-insensitive text search), since (timestamp). No raw command output. Payload summarized/truncated. Prioritizes recent records.
6. **Audit Rotation Policy Config**: `config.audit.rotation` with enabled (default false), mode (suggested/manual/automatic), maxBytes (10MB), maxEntries (5000), keepArchives (5). Backward-compatible sanitize.
7. **Snapshot Enhancement**: Added `automationSummary`, `auditSearchSummary`, `auditRotationPolicySummary` fields.

## Dashboard Features Added
1. **Automation Control Center** (`data-panel="automation_control_center"`): Rule count, enabled/disabled/blocked/suggestions, per-rule status/lastRun/blockedReason/cooldown. `Run rotation` button for `audit_log_rotation` only when safeToRun. Recent automation history list.
2. **Audit Explorer** (`data-panel="audit_explorer"`): Search input, type/severity filters, limit control, search button with debounced input (600ms). Results list with actor/action/message/payload. Rotation status section.
3. Both panels are collapsible with card visibility toggle in settings.

## API Contract Updates
- Documented GET /api/automation with full schema and rule model.
- Documented POST /api/automation/action with request/response/error formats.
- Documented GET /api/audit-log/search with filters and response schema.
- Documented automation history persistence storage path and event model.
- Documented audit rotation policy config with all fields.
- Documented snapshot Phase 4 additions.
- Updated security boundaries table.
- Added Known Uncertainties section for Phase 4.

## Automation Registry
- 6 rules total in registry.
- Risky rule (audit_log_rotation): default enabled=false, blockedReason set.
- Non-risky rules (alert_history_retention, metric_history_retention, doctor_issue_detection, audit_log_size_warning, history_size_warning): default enabled=true.
- No process kill, service restart beyond audit rotation, or disk cleanup rules.
- Status derived from existing audit/history/doctor metadata where available.

## Automation History Persistence
- Storage: `~/.local/share/linux-status-dashboard/automation-history.jsonl`
- Event model includes: id (UUID), ruleId, timestamp, type (suggested|manual_run|automatic_run|blocked|failed), severity, title, message, result (skipped|success|failed|blocked), reason, metadata.
- Max 500 records (oldest pruned).
- Corrupt JSON lines silently skipped.
- Survives server restart (written to disk, loaded on demand).

## Automation Action Endpoint
- POST /api/automation/action was added per requirements.
- Localhost-only guard (is_local_client() check).
- Only `audit_log_rotation` + `run_now` is supported.
- Unknown ruleId or action rejected with 400 Bad Request.
- Calls existing `handle_audit_rotation()` function.
- Result written to both audit log and automation history JSONL.
- Does NOT support service restart, process kill, or disk cleanup.

## Audit Search / Filter
- GET /api/audit-log/search added (backward-compatible, does not break GET /api/audit-log).
- Parameters: limit (default 50, max 200), type (action filter), severity (result filter), q (text search), since (timestamp filter).
- Case-insensitive text search across all fields.
- Safe param fallback (negative/zero limit clamps to 1, invalid ints use default).
- No raw full bodies or sensitive command output. Payload values summarized, long strings truncated.
- Response grouped by matched/returned/truncated counts.

## Audit Rotation Policy
- Backward-compatible config sanitization in `sanitize_config()`.
- Default: enabled=false, mode=suggested, maxBytes=10485760, maxEntries=5000, keepArchives=5.
- Automatic mode not default.
- Old configs (without `audit` section) auto-migrate to defaults.
- Mode restricted to suggested/manual/automatic; invalid values fall back to suggested.

## Snapshot Updates
- `/api/snapshot` enhanced with 3 new optional fields:
  - `automationSummary`: {totalRules, enabled, blocked, suggestions}
  - `auditSearchSummary`: {available, totalApproxBytes, entries}
  - `auditRotationPolicySummary`: {enabled, mode, maxBytes, maxEntries, keepArchives}
- All are backward-compatible (existing consumers unaffected).

## Tests
- 22 new tests added for Phase 4 features.
- Total: 148 tests (up from 126).
- Test coverage includes:
  - Automation registry shape, risky actions absent, enabled false default, status/safeToRun/blockedReason fields.
  - Automation history write/read, corrupt line skip, max limit.
  - build_automation_payload_v2 summary, historyLimit safe, bad params fallback.
  - Audit search limit, filters (type/severity/q), bad params fallback, no raw sensitive output, since filter, empty log.
  - Audit rotation config: backward compatible, old config migration, normalization, no automatic default, keepArchives normalized.
  - Phase 4 card IDs in sanitize_config.
- All 148 tests pass.
- Command: `python3 -m unittest tests.test_monitoring_wave -v` → OK (148 tests, 0 failures).

## Security Notes
- POST /api/automation/action protected by `is_local_client()` (localhost-only).
- Risky rule (audit_log_rotation) default disabled. User must explicitly enable.
- No process kill, service restart, or disk cleanup rules in registry.
- Audit search endpoint never returns raw command output or full audit bodies.
- Payload fields in search results are summarized; long values truncated at 200 chars.
- All write actions logged to audit log and automation history.

## Dependency Notes
- Zero new dependencies added.
- Uses Python stdlib only (json, threading, uuid, pathlib).
- No Flask/FastAPI/Pydantic/pytest added.
- No Playwright/E2E dependency added.
- Widget/plasmoid/QML files untouched.

## Remaining Risks
1. Automation history loaded from disk on each GET /api/automation call (not cached in memory). Could be slow with 500 records but JSONL parsing is fast.
2. Audit search iterates entire log file on each request. With very large audit logs (>10000 entries), response time may increase. Limit param helps.
3. POST /api/automation/action only supports audit_log_rotation. Future rules would need their own action handlers.
4. The `_build_registry_entry` function has a cooldown calculation based on `lastRunAt` which is always None (not tracked yet). Cooldown display will show "0 remaining" until rule execution tracking is added.
5. Audit search payload summarization truncates strings at 200 chars - this could lose context for long messages.

## Next Recommended Phase
Phase 5 could focus on:
- **Automation Scheduling**: Add cron-like scheduling for automatic audit rotation when `mode: "automatic"`.
- **Alert Notification Channels**: Add email/desktop notification dispatch for critical alerts.
- **Performance Optimizations**: Indexed audit log search with binary search for `since` filters.
- **Dashboard Theme System**: User-selectable light/dark theme with persisted preference.
- **Export/Import**: Config and history export/import for backup and migration.
