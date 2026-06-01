# Phase 3 History & Persistence Report

## Summary
Phase 3 implements persistent alert history across restarts, a read-only alert history API, combined events timeline, audit log rotation support with localhost guard, metric history retention policy enforcement with metadata, dashboard UI panels, and snapshot enhancements. All 126 tests pass (109 existing + 17 new).

## Project Root
`/home/berkay/Masaüstü/Projeler/LinuxStatusProjem`

## Changed Files
- `backend/constants.py` — New constants for alert history, events, and audit rotation
- `backend/automation.py` — Alert history persistence, events builder, audit rotation handler, history metadata
- `backend/server.py` — New API endpoints, snapshot extensions, metrics integration
- `static/index.html` — 4 new dashboard panels + card toggles
- `static/app.js` — 4 new render functions + refresh cycle wiring
- `tests/test_monitoring_wave.py` — 17 new tests
- `docs/api-contract.md` — Phase 3 contract documentation added

## Created Files
- `PHASE_3_HISTORY_PERSISTENCE_REPORT.md` — This report

## Backend Features Added

### Alert History Persistence
- Storage: `~/.local/share/linux-status-dashboard/alerts.jsonl` (JSONL)
- Same `dedupeKey` increments `occurrences`, no duplicate rows
- Missing alerts are marked `status: resolved` with `resolvedAt` timestamp
- Max 500 records; 7-day stale resolved record cleanup
- Corrupt lines skipped gracefully
- Loaded from disk on server startup via `load_alert_history_from_disk()` in `main()`
- Synced every metrics cycle via `sync_phase2_alerts_to_history()` in `collect_metrics()`

### GET /api/alert-history
- Query params: `?status=active|resolved` (optional) and `?limit=N` (default 50, max 500)
- Response: `{ generatedAt, summary: {total, active, resolved}, retention: {maxRecords}, items: [...] }`
- Safe fallback for bad params

### GET /api/events
- Combines alert history, summarized audit actions, and diagnostic runtime alerts
- Event model: `id, type (alert|audit|diagnostic|system), severity, title, message, timestamp, source, metadata`
- Default limit 50, max 200
- No raw command output or full audit bodies

### POST /api/audit-log/rotate
- Localhost-only write guard (`is_local_client()`)
- Copies current `actions.log` to `actions-{timestamp}.log`, creates new empty log
- No data loss: archive is written first, then original is truncated
- Writes rotation audit entry to new log
- If log doesn't exist or is empty, returns `409 Conflict` with explanation

### Audit Rotation Metadata
- `collect_audit_log_rotation_metadata()` extends existing metadata with:
  - `rotationReason`: why rotation is recommended (file size > 10MB or entries > 5000)
  - `maxRecommendedBytes`: threshold (10MB)
  - `archiveCandidates`: existing archive files list

### Metric History Retention
- `build_history_payload()` now returns backward-compatible `metadata` field with:
  - `storagePath`, `entryCount`, `maxEntries`, `oldestEntryAt`, `newestEntryAt`, `retentionPolicy`, `sizeWarning`
- Existing `retentionSeconds`, `sampleCount`, `samples`, `fanEvents` preserved

### Snapshot Enhancement
- `build_snapshot_payload()` accepts 4 new optional parameters: `alert_history_summary`, `audit_log_summary`, `history_storage_summary`, `recent_events_summary`
- New fields only present when explicitly provided (backward compatible)

## Dashboard Features Added
4 new collapsible panels in the "Deep dive" workspace:
- **Alert History**: Shows persistent alert records with status, severity, and occurrences
- **Recent Events**: Combined timeline from alerts, audits, and diagnostics
- **History Storage Status**: Metric history JSONL file metadata
- **Audit Rotation Status**: Audit log rotation readiness with archive count

All panels gracefully fall back with empty state messages when backend data is unavailable.

## API Contract Updates
- `GET /api/alert-history` — New endpoint documented
- `GET /api/events` — New endpoint documented  
- `POST /api/audit-log/rotate` — New endpoint documented with security guard
- `GET /api/history` — `metadata` field added (backward compatible)
- `GET /api/audit-log` — `rotationReason`, `maxRecommendedBytes`, `archiveCandidates` added
- `GET /api/snapshot` — New lightweight summary fields
- `config.dashboard.cards` — 4 new card IDs: `alert_history`, `events`, `history_storage_status`, `audit_rotation_status`

## Alert History Persistence
- **Storage:** `~/.local/share/linux-status-dashboard/alerts.jsonl` (JSONL)
- **Max records:** 500 (`ALERT_HISTORY_MAX_RECORDS`)
- **Dedupe:** Same `dedupeKey` increments occurrences counter
- **Resolve:** Alert not present in current cycle → `status: resolved`
- **Cleanup:** Resolved records older than 7 days removed
- **Corruption:** Malformed JSON lines silently skipped
- **Startup:** `load_alert_history_from_disk()` called in `main()`
- **Sync:** `sync_phase2_alerts_to_history()` called each `collect_metrics()` cycle

## Audit Log Rotation / Metadata
- **Endpoint added:** `POST /api/audit-log/rotate`
- **Why added:** Required by Phase 3 spec. Safe implementation with localhost-only guard, no data loss, and rotation audit entry.
- **Metadata extended:** `collect_audit_log_rotation_metadata()` adds `rotationReason`, `maxRecommendedBytes`, `archiveCandidates`
- **Safety:** Archive written before truncation. If archive write fails, original remains intact.
- **Tests:** Cover no-log, archive-creation, rotation audit entry, and metadata shape

## Metric History Retention
- `METRIC_HISTORY_MAX_SAMPLES` (720) already enforced in `_write_history_sample_to_disk()`
- `METRIC_HISTORY_RETENTION_SECONDS` (3600) already enforced
- **New:** Backward-compatible `metadata` field in `GET /api/history` with size warning (>5MB)
- Corrupt JSON lines already skipped in `load_history_from_disk()`

## Recent Events
- `GET /api/events` added
- Combines: alert history (active/resolved), audit actions (summarized), diagnostic runtime alerts
- Default limit 50, max 200
- No raw command output or full audit bodies in response
- Event types: `alert`, `audit`, `diagnostic`, `system`

## Snapshot Updates
- `build_snapshot_payload()` accepts 4 new optional parameters
- `/api/snapshot` response conditionally includes: `alertHistorySummary`, `auditLogSummary`, `historyStorageSummary`, `recentEventsSummary`
- All summaries are lightweight (no raw dumps)

## Tests
17 new tests added to `tests/test_monitoring_wave.py`:
1. `test_sync_phase2_alerts_to_history_creates_new_records` — First write creates record
2. `test_sync_phase2_alerts_to_history_dedupe_increments_occurrences` — Same dedupeKey increments
3. `test_sync_phase2_alerts_to_history_resolves_removed_alerts` — Missing alert → resolved
4. `test_load_alert_history_from_disk_restores_records` — Restart persistence
5. `test_load_alert_history_from_disk_corrupt_line_skipped` — Corrupt file safe
6. `test_build_alert_history_payload_shape_and_filter` — Response shape + status filter
7. `test_build_alert_history_payload_empty_graceful` — Empty history
8. `test_build_events_payload_combines_sources` — Alert/audit/diagnostic combination
9. `test_build_events_payload_limit_and_safe` — Limit + no sensitive data
10. `test_handle_audit_rotation_no_log` — No log → no rotation
11. `test_handle_audit_rotation_creates_archive` — Archive creation + rotation audit
12. `test_collect_audit_log_rotation_metadata` — Rotation metadata shape
13. `test_build_history_payload_metadata_backward_compatible` — History metadata
14. `test_build_snapshot_payload_includes_phase3_summaries` — Snapshot summaries
15. `test_build_alert_history_payload_safe_bad_params` — Bad params safe fallback
16. `test_sanitize_config_includes_phase3_cards` — Card IDs in config
17. `test_build_events_payload_no_raw_command_output` — No sensitive data

**Test result:** `python3 -m unittest tests.test_monitoring_wave -v` → 126 tests OK (0.301s)

**Node check:** `node --check static/app.js` → OK (no errors)

## Security Notes
- `POST /api/audit-log/rotate` has `is_local_client()` guard (localhost only)
- No process kill, auto restart, disk cleanup, or service allowlist expansion
- No SQLite, no external dependencies added
- Events endpoint excludes raw command output and full audit bodies
- Alert history storage follows existing XDG data directory convention
- Local-only write guards from previous phases preserved

## Dependency Notes
- Zero new dependencies. Pure Python stdlib throughout.
- No SQLite. JSONL file-based persistence matches project convention.

## Remaining Risks
1. **Alert history file growth:** Max 500 records limit prevents unbounded growth. 7-day stale resolved record cleanup provides additional safety.
2. **Audit rotation is manual:** No automatic rotation trigger. Admin must call `POST /api/audit-log/rotate` or set up a cron job.
3. **Events endpoint with large audit logs:** `build_events_payload()` reads recent audit entries. On systems with very large audit logs, this could be slow. Default limit of 50 mitigates this.
4. **History metadata backward compatibility:** Old frontends ignore the new `metadata` field, but the `samples` field is preserved at the same location.

## Next Recommended Phase
Phase 4 — **Audit Log & Automation Enhancements**:
- Automatic audit rotation (time-based or size-triggered)
- Audit search/filter endpoint
- Automation rule history persistence
- Browser-based E2E tests with Playwright
