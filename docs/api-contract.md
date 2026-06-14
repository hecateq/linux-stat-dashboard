# API Contract

**Project root:** `/home/berkay/Masaüstü/Projeler/LinuxStatusProjem`
**Generated:** 2026-06-01 — **Phase 10 — Metrics Engine Performance & System Health Timeline**

> **Phase 9 Note:** No new API endpoints or API shape changes were introduced in Phase 9. All changes are limited to frontend HTML/CSS/JS restructuring, UX improvements, accessibility, and test expansion. The backend config contract, endpoint signatures, and response shapes are unchanged.
**Generator:** API Contract Manager agent

Bu doküman, backend Python HTTP sunucusu (`backend/server.py`) ile frontend tüketiciler (web dashboard `static/app.js`, Plasma widget `plasmoid/.../main.qml`, test suite `tests/test_monitoring_wave.py`) arasındaki API sözleşmesini tanımlar.

---

## Genel Kurallar

| Kural | Değer |
|---|---|
| Taban URL | `http://127.0.0.1:3580` |
| Content-Type (yanıt) | `application/json; charset=utf-8` |
| Cache-Control (tüm API yanıtları) | `no-store` |
| Hata formatı | `{"ok": false, "message": "<hata metni>"}` — tüm endpoint'lerde tutarlı |
| JSON body zorunluluğu (POST) | `Content-Type` kontrolü yok; body `{}` varsayılır |
| Statik dosyalar | `/` → `static/index.html`, `/app.js`, `/styles.css`, `/favicon.ico` → `204 No Content` |
| HTTP metod desteği | `GET` ve `POST` yalnızca. Diğer metodlar `405` değil, `GET` handler'ına düşer (statik dosya arar) |

---

## ENDPOINT'LER

---

### GET /api/metrics
**Amaç:** Tüm sistem metriklerini tek büyük JSON payload içinde döndürür. Ana veri kaynağı.

**Kim tüketiyor:**
- Web dashboard (`static/app.js`: `loadMetrics()` → `renderMetrics()`)
- Plasma widget (`main.qml`: `requestMetrics()` → tüm property bağlantıları)
- Testler (`tests/test_monitoring_wave.py`: `test_collect_metrics_exposes_sanitized_dashboard_and_widget_config`, `test_collect_metrics_includes_power_payload`)

**Request:** — (GET, query parametresi yok)

**Response (200 OK):**
```json
{
  "meta": {
    "hostname": "string",
    "timestamp": 1717000000,
    "refreshSeconds": 5.0,
    "python": "3.11.6",
    "configPath": "/home/user/.config/linux-status-dashboard/config.json",
    "auditLogPath": "/home/user/.local/share/linux-status-dashboard/actions.log"
  },
  "overview": {
    "uptimeSeconds": 3600,
    "uptimeHuman": "1h 0m 0s",
    "cpuCount": 8,
    "loadAverage": [1.2, 0.8, 0.5],
    "healthScore": 92
  },
  "config": { /* sanitize_config() çıktısı — tüm config şeması */ },
  "health": { /* build_system_health() çıktısı */ },
  "cpu": { "totalPercent": 12.5, "perCorePercent": [...], "frequencyMHz": 2400, "sampleAgeSeconds": 1, "thermal": {...}, "governor": "powersave", "availableGovernors": [...], "frequencyRange": {...} },
  "memory": { "ram": {"percent": 45.2, "used": ..., "available": ..., "total": ...}, "swap": {"percent": 10, ...} },
  "network": [ /* collect_network_metrics() — her interface için rxBytesPerSecond, txBytesPerSecond, name, type */ ],
  "ping": { /* build_ping_payload() — available, targets[], summary{}, cache meta */ },
  "power": { /* collect_power_metrics() — available, summary, sources[] */ },
  "diskIo": [ /* build_disk_io_metrics() — her disk için readBytesPerSecond, writeBytesPerSecond, busyPercent */ ],
  "gpus": [ /* collect_gpu_metrics() — temperature, utilization, memoryUsedMiB, memoryTotalMiB, name */ ],
  "gpuProcesses": [ /* parse ettirilmiş nvidia-smi process list */ ],
  "temperatures": [ /* sorted: category, label, chip, value */ ],
  "fans": [ /* sorted: label, chip, rpm */ ],
  "fanControl": { /* query_nvidia_fan_control() — available, writeAllowed, readOnly, mode, profile, speedRange, summaryTarget, targets, curveService, ... */ },
  "disks": [ /* enrich_disk_with_health() — mountpoint, percent, used, available, size, model, health{...} */ ],
  "automation": { /* build_automation_payload() — summary, rules[], lastUpdatedTs */ },
  "processSwap": [ /* TOP_PROCESS_COUNT adet: pid, command, swap, rss */ ],
  "topProcesses": [ /* pid, command, cpuPercent, rss, swap, gpuMemoryMiB, percent */ ],
  "developer": {
    "watchedPorts": { "watched": [...], "summary": {"count": N, "open": N, "closed": N} },
    "services": { "services": [...], "summary": {"count": N, "active": N, "inactive": N}, "containers": [...] },
    "heartbeats": { /* build_heartbeat_payload() */ }
  },
  "alerts": ["string or string[]"],
  "alertHistory": [ /* son ALERT_HISTORY_LIMIT (25) alert transition kaydı */ ],
  "auditLog": [ /* read_recent_audit_entries() — son 12 kayıt */ ],
  "notes": ["string or string[]"]
}
```

**Önemli field'lar:**
| Field | Tip | Açıklama |
|:---|---|---|
| `meta.hostname` | string | Makine adı |
| `meta.refreshSeconds` | number | UI'ın refresh interval'ı (config'den) |
| `overview.healthScore` | number | 0–100 health score |
| `health.score` | number | build_system_health() hesaplaması |
| `health.status` | string | `excellent`, `good`, `warning`, `critical` |
| `health.factors` | array | Her faktör: `{key, label, impact, status, detail}` |
| `cpu.thermal` | object | `{available, package: {label, value, chip}, cores: [{core, value, chip}], maxCelsius, averageCoreCelsius}` |
| `fanControl` | object | Fan state snapshot (detaylı field'lar için aşağıya bak) |
| `automation` | object | Kural motoru durumu |
| `ping` | object | `available`, `targets[]`, `summary{count,reachable,unreachable}` |
| `collectorPerformance` | object (Phase 10) | `generatedAt`, `totalDurationMs`, `slowCollectorThresholdMs`, `collectors[]`, `slowCollectors[]`, `failedCollectors[]` — her collector için timing ve durum |
| `cacheStatus` | object (Phase 10) | `ping` ve `hostOverview` için cache bilgisi: `{cached, cacheAgeSeconds, cacheTtlSeconds}` |

**Hata formatı:** Standart (500 Internal Server Error durumunda HTML dönebilir — `SimpleHTTPRequestHandler` davranışı)

**Güvenlik sınırı:** Yok — herkese açık GET. Ancak sunucu yalnızca `127.0.0.1:3580` dinler.

**Notlar:**
- Bu endpoint en ağır payload'u döndürür (tüm metrikler tek seferde).
- Her çağrıda tüm metrik toplayıcılar sıfırdan çalışır.
- `append_metric_history_sample()` her `collect_metrics()` çağrısında bir history sample'ı ekler (JSONL dosyasına persist edilir).

---

### GET /api/health
**Amaç:** Basit canlılık kontrolü.

**Kim tüketiyor:**
- Doğrudan frontend tüketimi yok (web dashboard `app.js` bu endpoint'i çağırmaz; widget da çağırmaz)
- Sadece manuel/script kontrolü

**Request:** —

**Response (200 OK):**
```json
{
  "status": "ok",
  "port": 3580
}
```

**Önemli field'lar:** —

**Hata formatı:** Standart

**Güvenlik sınırı:** Yok

**Notlar:** Çok hafif, üretim monitoring için uygun.

---

### GET /api/diagnostics
**Amaç:** Backend'in kendi durumunu teşhis eden read-only snapshot. Komut kullanılabilirliği, config durumu, fan izin durumu, son servis log'ları.

**Kim tüketiyor:**
- Web dashboard (`static/app.js`: `loadDiagnostics()` → `renderDiagnostics()`)
- Testler (`test_collect_diagnostics_returns_safe_fallbacks`)

**Request:** — (GET, query parametresi yok)

**Response (200 OK):**
```json
{
  "timestamp": 1717000000,
  "health": {
    "status": "ok",
    "host": "127.0.0.1",
    "port": 3580,
    "loopbackOnly": true,
    "portProbe": {"open": true, "status": "open", "latencyMs": 1.1, "error": ""},
    "listener": "LISTEN 0 128 127.0.0.1:3580"
  },
  "commands": {
    "nvidiaSmi": {"command": "nvidia-smi", "available": false, "path": ""},
    "nvidiaSettings": {"command": "nvidia-settings", "available": false, "path": ""},
    "sensors": {"command": "sensors", "available": true, "path": "/usr/bin/sensors"},
    "claude": {"command": "claude", "available": false, "path": ""},
    "git": {"command": "git", "available": true, "path": "/usr/bin/git"},
    "npm": {"command": "npm", "available": true, "path": "/usr/bin/npm"},
    "node": {"command": "node", "available": true, "path": "/usr/bin/node"},
    "python3": {"command": "python3", "available": true, "path": "/usr/bin/python3"}
  },
  "config": {"path": "...", "exists": true, "validJson": true, "sanitized": true, "error": ""},
  "fanControl": {
    "available": false,
    "writeAllowed": false,
    "readOnlyReason": "",
    "mode": "unknown",
    "curveService": {},
    "fanIds": []
  },
  "developer": {
    "watchedPorts": {},
    "services": {}
  },
  "recentState": {
    "alertHistory": [],
    "runtimeAlerts": [],
    "fanEvents": [],
    "auditLog": []
  },
  "serviceLogs": []
}
```

**Önemli field'lar:**
| Field | Açıklama |
|---|---|
| `health.portProbe` | Backend'in kendi portuna TCP probe sonucu |
| `commands.*.available` | Sistemde hangi araçların kurulu olduğu |
| `config.sanitized` | Config dosyası sanitize edilmiş mi? |
| `recentState.runtimeAlerts` | Aktif runtime alert kayıtları |
| `recentState.auditLog` | Son 8 audit log girişi |

**Hata formatı:** Standart

**Güvenlik sınırı:** Read-only, loopback zorunluluğu yok. Ancak bazı alanlar (serviceLogs) journalctl gerektirir.

**Notlar:** İsteğe bağlı panel — frontend'de sessizce başarısız olabilir. Diagnostic amaçlıdır, production monitoring için tasarlanmamıştır.

---

### GET /api/host-overview
**Amaç:** Host kimlik, firewall, dinleyen soketler, aktif bağlantılar. Cache'lenir (60 sn refresh, 120 sn stale).

**Kim tüketiyor:**
- Web dashboard (`static/app.js`: `loadHostOverview()` → `renderHostOverview()`)
- Action overview kartı (`renderActionOverview()` host overview verisini kullanır)

**Request:** — (GET, query parametresi yok)

**Response (200 OK):**
```json
{
  "meta": {
    "cached": false,
    "cacheAgeSeconds": 0,
    "staleAfterSeconds": 120,
    "freshUntilSeconds": 60,
    "collectedAt": 1717000000
  },
  "overall": {
    "risk": "local_only",
    "summary": "All listeners are loopback-bound.",
    "label": "Local only"
  },
  "identity": {
    "state": "ok",
    "summary": "workstation • Fedora 42 • kernel 6.8.9",
    "hostname": "workstation",
    "fqdn": "workstation.local",
    "sessionType": "wayland",
    "uptimeHuman": "1h 0m 0s",
    "os": {"prettyName": "Fedora 42", "id": "fedora", "versionId": "42"},
    "kernel": {"release": "6.8.9", "arch": "x86_64"},
    "addresses": [{"family": "ipv4", "value": "192.168.1.12", "scope": "private"}],
    "error": "",
    "notes": []
  },
  "networkExposure": {
    "state": "ok",
    "summary": "2 listeners • 1 local-only • 0 network-visible • 3 established",
    "counts": {"listenersTotal": 2, "localOnly": 2, "networkVisible": 0, "unknown": 0, "established": 3},
    "listeners": [],
    "connections": [],
    "error": "",
    "notes": []
  },
  "firewall": {
    "state": "ok",
    "summary": "UFW active • default incoming deny",
    "backend": "ufw",
    "enabled": true,
    "defaultIncoming": "deny",
    "defaultOutgoing": "allow",
    "error": "",
    "notes": []
  },
  "notes": []
}
```

**Önemli field'lar:**
| Field | Açıklama |
|---|---|
| `meta.cached` | Cache'den mi servis edildi? |
| `meta.cacheAgeSeconds` | Cache'in yaşı |
| `overall.risk` | `local_only`, `lan_visible`, `review`, `unknown` |
| `networkExposure.counts.networkVisible` | Ağa açık dinleyen soket sayısı |
| `identity.addresses` | Non-loopback IP adresleri |
| `firewall.backend` | `ufw`, `firewalld`, `unknown` |

**Hata formatı:** Standart (backend tüm collector hatalarını `error` ve `notes` alanlarında bildirir)

**Güvenlik sınırı:** Read-only. Hassas ağ bilgisi içerebilir ancak sunucu loopback'tedir.

**Notlar:**
- `HOST_OVERVIEW_REFRESH_SECONDS` (60) saniyede bir yeniden toplanır.
- Cache `HOST_OVERVIEW_STALE_SECONDS` (120) sonra stale sayılır.
- Frontend `loadHostOverview()` hatayı sessizce render eder, dashboard'u bloke etmez.

---

### GET /api/config
**Amaç:** Mevcut sanitize edilmiş konfigürasyonu döndürür.

**Kim tüketiyor:**
- Web dashboard (`static/app.js`: `renderSettings()` config verisini gösterir)
- Testler (`test_load_config_migrates_legacy_widget_settings`, vs.)

**Request:** —

**Response (200 OK):** `sanitize_config()` çıktısının tamamı — aşağıdaki Config Contract bölümüne bak.

**Önemli field'lar:** Tüm config DTO'ları — aşağıda `config.dashboard`, `config.widget`, `config.fan` vb. olarak dokümante edilmiştir.

**Hata formatı:** Standart

**Güvenlik sınırı:** Yok (GET). Config hassas değildir.

---

### GET /api/audit-log
**Amaç:** Son audit log kayıtlarını döndürür.

**Kim tüketiyor:**
- Doğrudan frontend tüketimi yok (audit log `GET /api/metrics` içinde `auditLog` field'ı olarak gelir)
- Manuel/script kontrolü

**Request:** —

**Response (200 OK):**
```json
{
  "entries": [
    {"ts": 1717000000, "time": "2026-05-30 12:00:00", "actor": "system", "action": "fan_curve_self_heal", "result": "success", "message": "...", "payload": {}}
  ]
}
```

**Önemli field'lar:**
| Field | Açıklama |
|---|---|
| `entries[].actor` | `system` veya `user` |
| `entries[].action` | İşlem türü: `fan_mode_change`, `config_update`, `process_priority_adjust`, `fan_write_rejected`, `alert_transition`, `fan_curve_self_heal`, `disk_space_alert`, `service_action` |
| `entries[].result` | `success`, `failure`, `blocked`, `noop`, `recovery`, `warning`, `critical` |

**Hata formatı:** Standart

---

### GET /api/history
**Amaç:** Metric history sample'larını ve son fan event'lerini döndürür. Veri JSONL dosyasından yüklenir (`~/.local/share/linux-status-dashboard/history.jsonl`).

**Kim tüketiyor:**
- Web dashboard (`static/app.js`: `loadMetrics()` içinde `requestJSON("/api/history")` → `renderHistory()`)

**Request:** —

**Response (200 OK):**
```json
{
  "retentionSeconds": 3600,
  "sampleCount": 120,
  "samples": [
    {
      "ts": 1717000000,
      "cpuTotalPercent": 12.5,
      "memoryPercent": 45.2,
      "gpuTemp": 64,
      "networkRxBytesPerSecond": 150.0,
      "networkTxBytesPerSecond": 50.0,
      "diskReadBytesPerSecond": 512.0,
      "diskWriteBytesPerSecond": 1024.0,
      "fanMaxRpm": 1400,
      "fanTargetPercent": 60,
      "fanMode": "manual",
      "fanProfile": "balanced"
    }
  ],
  "fanEvents": [
    {"ts": ..., "time": "...", "actor": "user", "action": "fan_mode_change", "result": "success", "message": "...", "payload": {...}}
  ]
}
```

**Önemli field'lar:**
| Field | Açıklama |
|---|---|
| `retentionSeconds` | `METRIC_HISTORY_RETENTION_SECONDS` (3600 = 1 saat) |
| `sampleCount` | Mevcut sample sayısı |
| `samples[].gpuTemp` | `null` olabilir (GPU yoksa) |
| `historyLogPath` | **Döndürülmez** — ancak `~/.local/share/linux-status-dashboard/history.jsonl` yolunda saklanır |

**Hata formatı:** Standart

**Notlar:**
- History JSONL dosyasına persist edilir (`_write_history_sample_to_disk()`).
- `load_history_from_disk()` sunucu başlangıcında dosyayı okur. Bu sayede servis restart'ında history boş kalmaz.
- Bu `README.md`'deki "in memory only" ifadesiyle ÇELİŞİR (doc drift — düzeltildi, aşağıya bak).

---

### GET /api/fan-control
**Amaç:** NVIDIA GPU fan kontrolünün anlık durumunu döndürür. `query_nvidia_fan_control()` ile aynı çıktı.

**Kim tüketiyor:**
- Doğrudan frontend tüketimi yok (fanControl `GET /api/metrics` içinde gelir)

**Request:** —

**Response (200 OK):**
```json
{
  "available": true,
  "supported": true,
  "reason": "...",
  "fanIds": [0, 1],
  "targets": [{"id": 0, "targetSpeed": 60}, {"id": 1, "targetSpeed": 60}],
  "summaryTarget": 60,
  "manualEnabled": true,
  "writeAllowed": true,
  "readOnly": false,
  "readOnlyReason": "",
  "mode": "manual",
  "profile": "balanced",
  "profileLabel": "Balanced",
  "availableProfiles": [
    {"id": "silent", "label": "Silent", "speed": 45},
    {"id": "balanced", "label": "Balanced", "speed": 60},
    {"id": "performance", "label": "Performance", "speed": 75},
    {"id": "extreme", "label": "Extreme", "speed": 90}
  ],
  "manualSpeed": 60,
  "safeRange": {"min": 35, "max": 90},
  "advancedRange": {"min": 25, "max": 100},
  "speedRange": {"min": 35, "max": 90},
  "allowAdvancedRange": false,
  "curveService": {
    "exists": true,
    "active": true,
    "subState": "running",
    "unitFileState": "enabled"
  }
}
```

**Önemli field'lar:**
| Field | Açıklama |
|---|---|
| `available` | NVIDIA GPU fan control kullanılabilir mi? |
| `writeAllowed` | Bu oturumda fan yazma izni var mı? |
| `readOnly` | Sadece okuma modu |
| `mode` | `curve`, `manual`, `auto`, `unavailable` |
| `speedRange` | Aktif hız aralığı (allowAdvancedRange'a bağlı) |
| `curveService.active` | systemd fan curve servisi çalışıyor mu? |

**Hata formatı:** Standart

---

### GET /api/process-detail?pid=N
**Amaç:** Belirli bir PID hakkında detaylı bilgi (owner, nice, safety, safeAction).

**Kim tüketiyor:**
- Web dashboard (`static/app.js`: `loadProcessDetail(pid)` → `renderProcessDetail()`)
- `handle_process_priority_action()` internal çağrısı

**Request query:**
| Param | Tip | Zorunlu | Açıklama |
|---|---|---|---|
| `pid` | int | Evet | Pozitif tam sayı PID |

**Response (200 OK):**
```json
{
  "ok": true,
  "process": {
    "pid": 4242,
    "command": "python",
    "commandLine": "python worker.py",
    "state": "Sleeping",
    "owner": "berkay",
    "ownerUid": 1000,
    "parentPid": 77,
    "threads": 2,
    "rss": 1048576,
    "swap": 524288,
    "virtualMemory": 4194304,
    "nice": 3,
    "cwd": "/home/berkay",
    "exe": "/usr/bin/python3",
    "gpuMemoryMiB": 0,
    "gpuName": "",
    "safety": {
      "allowed": true,
      "currentUid": 1000,
      "ownerUid": 1000,
      "ownerMatchesCurrentUser": true,
      "protectedName": false,
      "reasons": [],
      "summary": "Eligible for a local priority decrease only."
    },
    "safeAction": {
      "action": "lower_priority",
      "label": "Lower priority (+5 nice)",
      "allowed": true,
      "increaseBy": 5,
      "currentNice": 3,
      "nextNice": 8,
      "maxNice": 19,
      "summary": "Only lowers scheduling priority by increasing nice. Never raises priority, never kills the process."
    }
  }
}
```

**Hata (400 Bad Request):**
```json
{"ok": false, "message": "PID must be a positive integer."}
```

**Hata (400 Bad Request — process not found):**
```json
{"ok": false, "message": "Process 99999 is no longer available."}
```

**Önemli field'lar:**
| Field | Açıklama |
|---|---|
| `process.safety.allowed` | Bu PID'de safe action yapılabilir mi? |
| `process.safeAction.allowed` | nice düşürme işlemi şu anda mümkün mü? |
| `process.safeAction.increaseBy` | Varsayılan nice artış miktarı (5) |
| `process.gpuMemoryMiB` | Bu PID'in GPU VRAM kullanımı (varsa) |

**Güvenlik sınırı:** Yok (GET). Hassas process bilgisi içerir ancak loopback'tedir.

---

### GET /api/v1/heartbeat
**Amaç:** Tüm kayıtlı heartbeat entry'lerini döndürür. `GET /api/metrics` içindeki `developer.heartbeats` ile aynı yapı.

**Kim tüketiyor:**
- Doğrudan frontend tüketimi yok (heartbeat'ler metrics içinde gelir)
- Harici agent'lar (POST ile heartbeat gönderenler)

**Request:** — (GET, query parametresi yok)

**Response (200 OK):** `build_heartbeat_payload()` çıktısı:
```json
{
  "timestamp": 1717000000,
  "entries": [
    {
      "source": "agent-a",
      "status": "ok",
      "message": "...",
      "ttlSeconds": 60,
      "lastSeenTs": 1717000000,
      "staleAfterTs": 1717000060,
      "ageSeconds": 5,
      "stale": false,
      "state": "fresh",
      "details": {}
    }
  ],
  "summary": {
    "count": 1,
    "fresh": 1,
    "stale": 0,
    "error": 0,
    "warn": 0
  }
}
```

---

### POST /api/config
**Amaç:** Konfigürasyonu günceller. Merge edilir (partial update), sanitize edilir ve persist edilir.

**Kim tüketiyor:**
- Web dashboard (`static/app.js`: `saveSettings()`)
- Plasma widget (`main.qml`: `setWidgetExpanded()` → widget.expanded toggle)
- Testler (`test_save_config_partial_widget_expanded_preserves_existing_layout_and_cards`)

**Request body:** Kısmi config objesi. Örnek:
```json
{
  "app": {"refreshIntervalMs": 10000},
  "fan": {"allowAdvancedRange": true},
  "alerts": {"gpuTempWarning": 80},
  "dashboard": {"layout": "vertical", "cards": ["summary", "cpu"]},
  "widget": {"expanded": true, "layout": "normal", "cards": ["summary", "cpu", "gpu", "fan_control", "status"]},
  "automation": {"fanCurveSelfHeal": {"enabled": true, "cooldownSeconds": 900}}
}
```

**Response (200 OK):**
```json
{
  "ok": true,
  "message": "Configuration saved.",
  "config": { /* sanitize edilmiş tam config */ }
}
```

**Hata (403 Forbidden):**
```json
{"ok": false, "message": "Configuration writes are restricted to localhost clients."}
```

**Hata (400 Bad Request):**
```json
{"ok": false, "message": "Invalid JSON body."}
```

**Güvenlik sınırı:** `is_local_client()` kontrolü — yalnızca loopback IP'lerden gelen POST'lar kabul edilir.

**Notlar:** Büyük payload'lar audit log'da `{"truncated": true, "size": N}` olarak kaydedilir (4KB eşik).

---

### POST /api/v1/heartbeat
**Amaç:** Harici bir agent'dan heartbeat kaydı alır. Kaynak adı benzersiz olmalıdır. TTL sonrası entry stale olur ve temizlenir.

**Kim tüketiyor:**
- Harici agent'lar (örneğin Claude Code, cron job'ları)
- Testler (`test_upsert_heartbeat_rejects_missing_source`, `test_build_heartbeat_payload_marks_stale_entries`)

**Request body:**
```json
{
  "source": "agent-a",
  "status": "ok",
  "message": "All systems nominal.",
  "ttlSeconds": 60,
  "details": {}
}
```

**Response (202 Accepted):**
```json
{
  "ok": true,
  "message": "Heartbeat accepted.",
  "entry": { /* build_heartbeat_entry() */ },
  "heartbeats": { /* build_heartbeat_payload() */ }
}
```

**Hata (400 Bad Request):**
```json
{"ok": false, "message": "Heartbeat requires a non-empty 'source'."}
```

**Hata (403 Forbidden):**
```json
{"ok": false, "message": "Heartbeat writes are restricted to localhost clients."}
```

**Güvenlik sınırı:** `is_local_client()` — yalnızca loopback.

**Kısıtlar:**
- `MAX_HEARTBEAT_ENTRIES`: 64
- `source` maksimum 80 karakter, `message` maksimum 240 karakter
- `status` yalnızca: `ok`, `warn`, `error`, `idle`, `running`
- `ttlSeconds`: 5–3600 arası (varsayılan 60)

---

### POST /api/process-action
**Amaç:** Bir process'in scheduling priority'sini düşürür (nice artırır). Yalnızca `lower_priority` action'ı desteklenir.

**Kim tüketiyor:**
- Web dashboard (`static/app.js`: `applyProcessPriorityAction()`)
- Testler (`test_handle_process_priority_action_lowers_nice_for_owned_process`)

**Request body:**
```json
{
  "action": "lower_priority",
  "pid": 4242,
  "increaseBy": 5
}
```

**Response (200 OK):**
```json
{
  "ok": true,
  "message": "Lowered scheduling priority for python (PID 4242) from nice 3 to 8. This is a local-only safe intervention.",
  "process": { /* collect_process_detail() çıktısı */ }
}
```

**Hata (400 Bad Request):**
```json
{"ok": false, "message": "Only the safe 'lower_priority' action is available in this wave."}
```

**Hata (403 Forbidden):**
```json
{"ok": false, "message": "Safe intervention blocked for PID 1: core system PID is protected.", "process": {...}}
```

**Hata (403 Forbidden — non-local):**
```json
{"ok": false, "message": "Safe process actions are restricted to localhost clients."}
```

**Hata (404 Not Found):**
```json
{"ok": false, "message": "Process 99999 is no longer available."}
```

**Güvenlik sınırı:**
1. `is_local_client()` — yalnızca loopback
2. `build_process_safety_record()` — PID <= 1, root-owned, protected name, farklı UID kontrolü
3. `SAFE_PROCESS_ACTION = "lower_priority"` — yalnızca nice düşürmeye izin verilir, asla kill/restart
4. `increaseBy` sınırı: 1–10 (varsayılan 5)
5. `MAX_NICE_INCREASE` = 10
6. `os.setpriority()` hataları ProcessLookupError, PermissionError, OSError olarak yakalanır

---

### POST /api/service-action
**Amaç:** Allowlist'teki servislerde start/stop/restart işlemi yapar.

**Kim tüketiyor:**
- Web dashboard (`static/app.js`: `applyServiceAction()`)
- `automation.py`: `evaluate_automation_rules()` (fan-curve self-heal)
- Testler (`test_handle_service_action_restarts_allowlisted_user_service`)

**Request body:**
```json
{
  "serviceId": "nvidia-fan-curve",
  "action": "restart"
}
```

**Response (200 OK):**
```json
{
  "ok": true,
  "message": "Successfully executed restart on nvidia-fan-curve.service.",
  "service": { /* güncellenmiş servis durumu */ },
  "developer": { "services": { /* güncellenmiş tüm servis listesi */ } }
}
```

**Hata (400 Bad Request):**
```json
{"ok": false, "message": "Service action requires a serviceId."}
```

**Hata (403 Forbidden — non-local):**
```json
{"ok": false, "message": "Service actions are restricted to localhost clients."}
```

**Hata (409 Conflict):**
```json
{"ok": false, "message": "Service action blocked: nvidia-fan-curve.service is not installed for this user session."}
```

**Allowlist (`SERVICE_ACTION_ALLOWLIST`):**
| serviceId | Scope | Unit | İzin verilen action'lar |
|---|---|---|---|
| `nvidia-fan-curve` | user | `nvidia-fan-curve.service` | `restart` |
| `docker` | system | `docker.service` | `start`, `stop`, `restart` |
| `postgresql` | system | `postgresql.service` | `start`, `stop`, `restart` |
| `redis` | system | `redis.service` | `start`, `stop`, `restart` |
| `mongodb` | system | `mongod.service` | `start`, `stop`, `restart` |
| `ollama` | system | `ollama.service` | `start`, `stop`, `restart` |

**Güvenlik sınırı:**
1. `is_local_client()` — yalnızca loopback
2. `SERVICE_ACTION_ALLOWLIST` ile kısıtlı
3. System servisleri `sudo -n systemctl` ile yönetilir
4. Her işlem audit log'a kaydedilir
5. `nvidia-fan-curve` yalnızca `restart` action'ına izin verir (en dar yetki)

---

### POST /api/fan-control
**Amaç:** GPU fan kontrol modunu değiştirir: curve modu, profil bazlı manuel hız, veya doğrudan manuel hız.

**Kim tüketiyor:**
- Web dashboard (`static/app.js`: `applyFanAction()` — profil butonları ve slider)
- Plasma widget (`main.qml`: `applyFanAction()` — profil butonları ve slider)
- Testler (`test_do_post_fan_control_rejects_non_local_client`)

**Request body (curve):**
```json
{"action": "curve"}
```

**Request body (profile):**
```json
{"action": "profile", "profile": "balanced"}
```

**Request body (manual):**
```json
{"action": "manual", "speed": 60}
```

**Response (200 OK):**
```json
{
  "ok": true,
  "message": "Curve mode enabled.",
  "fanControl": { /* güncellenmiş fan control durumu */ }
}
```

**Hata (400 Bad Request):**
```json
{"ok": false, "message": "Unsupported fan control action: turbo.", "fanControl": {...}}
```

**Hata (403 Forbidden):**
```json
{"ok": false, "message": "Fan control writes are restricted to localhost clients."}
```

**Hata (403 Forbidden — write not allowed):**
```json
{
  "ok": false,
  "message": "This session can read GPU fan telemetry but is not allowed to write fan settings.",
  "fanControl": {...}
}
```

**Hata (503 Service Unavailable):**
```json
{"ok": false, "message": "GPU fan control is unavailable.", "fanControl": {...}}
```

**Güvenlik sınırı:**
1. `is_local_client()` — yalnızca loopback
2. `fan_state["writeAllowed"]` kontrolü — sudo/nvidia-settings erişimi gerekli
3. `fan_state["available"]` kontrolü — NVIDIA GPU ve nvidia-settings kurulu olmalı
4. Hız sınırı: `safeRange` min=35, max=90 (veya `allowAdvancedRange=true` ise min=25, max=100)
5. Her başarılı/başarısız yazma audit log'a kaydedilir

**Profil hızları:**
| Profil | Hız (%) |
|---|---|
| silent | 45 |
| balanced | 60 |
| performance | 75 |
| extreme | 90 |

---

## CONTRACT DEFINITIONS

---

### config.dashboard Contract

```json
{
  "layout": "normal | vertical",
  "cards": ["summary", "alerts", "cpu", "power", "network", "ping", "disk_io", "developer", "heartbeat", "temperatures", "disks", "top_processes", "swap_process", "fans_gpu", "history", "audit_log", "automation", "diagnostics", "host_overview"]
}
```

- `layout` varsayılan: `"normal"`. `"vertical"` da kabul edilir, diğer tüm değerler `"normal"`'e düşer.
- `cards` normalize edilir: tanınmayan kart ID'leri filtrelenir, duplicate'ler temizlenir, boş liste varsayılana düşer.

---

### config.widget Contract

```json
{
  "expanded": false,
  "layout": "normal | vertical",
  "showHealthScore": true,
  "showAlertBadge": true,
  "showNotificationBadge": true,
  "showBackendStatus": true,
  "cards": ["summary", "cpu", "memory", "gpu", "disk", "fan_control", "status"]
}
```

- `expanded` varsayılan: `false`.
- `showHealthScore`, `showAlertBadge`, `showNotificationBadge`, `showBackendStatus`: Varsayılan `true`. Widget'ın health score, alert badge, notification badge ve backend durumu göstermesini kontrol eder. Eski config'lerde bu alanlar yoksa varsayılan `true` olarak kabul edilir.
- `cards` aynı normalizasyon kurallarına tabidir.
- Widget'ın compact/full representation'ı `expanded` alanına bağlıdır.

**Phase 6 — Widget Sync & Compact Status Center**: Widget artık aşağıdaki ek bilgileri gösterir:
- **Health Score**: 0-100 skor, status (good/warning/critical) ve kısa özet
- **Alert Badge**: `phase2Alerts` üzerinden aktif alert sayısı, kritik/uyarı ayrımı, en kritik alert başlığı
- **Notification Badge**: `GET /api/notifications?limit=20` üzerinden toplam bildirim sayısı, failed/suppressed sayıları, en son bildirim başlığı
- **Backend Durumu**: Backend online/offline, son başarılı refresh zamanı, degrade mesajı
- **Open Dashboard**: `Qt.openUrlExternally("http://127.0.0.1:3580")` ile dashboard'u açar
- Backend offline iken fan kontrolleri devre dışı bırakılır
- Tüm badge'ler widget config (`showHealthScore`, `showAlertBadge`, `showNotificationBadge`, `showBackendStatus`) ile kapatılabilir

---

### config.fan (fanControl) Contract

```json
{
  "mode": "curve | manual | auto",
  "profile": "balanced | silent | performance | extreme | custom | curve",
  "manualSpeed": 60,
  "allowAdvancedRange": false
}
```

- `mode` normalize: geçersiz değerler `"curve"`'e düşer.
- `profile` normalize: eşleşen hız varsa otomatik atanır, yoksa `"custom"`.
- `manualSpeed` active `speedRange` içinde clamp'lenir.
- `speedRange`: `allowAdvancedRange=false` ise 35–90, `true` ise 25–100.

---

### config.alerts Contract

```json
{
  "gpuTempWarning": 80,
  "gpuTempCritical": 87,
  "cpuTempWarning": 85,
  "cpuTempCritical": 92,
  "memoryWarning": 90,
  "memoryCritical": 96,
  "diskWarning": 92,
  "diskCritical": 97,
  "cooldownSeconds": 300
}
```

- Tüm threshold'lar 1–100 arası clamp'lenir.
- Critical her zaman Warning+1 olacak şekilde sanitize edilir.
- `cooldownSeconds`: 0–3600 arası clamp.

---

### config.automation Contract

```json
{
  "fanCurveSelfHeal": {
    "enabled": true,
    "cooldownSeconds": 900
  },
  "diskSpaceAlert": {
    "enabled": true,
    "cooldownSeconds": 1800
  }
}
```

- `cooldownSeconds`: 60–86400 arası clamp.
- Varsayılanlar: fan-curve 900s (15 dk), disk 1800s (30 dk).

---

### heartbeat Contract

**State:** `_heartbeat_state` in-memory dict. Persist edilmez, TTL bazlı temizlenir.

**Entry yapısı (POST /api/v1/heartbeat sonrası dönen):**
```json
{
  "source": "agent-a",
  "status": "ok | warn | error | idle | running",
  "message": "...",
  "ttlSeconds": 60,
  "lastSeenTs": 1717000000,
  "staleAfterTs": 1717000060,
  "ageSeconds": 5,
  "stale": false,
  "state": "fresh | stale",
  "details": {}
}
```

**Payload (GET):**
```json
{
  "timestamp": 1717000000,
  "entries": [/* Entry'ler */],
  "summary": {"count": 1, "fresh": 1, "stale": 0, "error": 0, "warn": 0}
}
```

**Kısıtlar:**
- Maksimum 64 entry
- TTL: 5–3600 saniye
- `source` zorunlu, max 80 karakter
- `message` max 240 karakter

---

### audit Log Contract

**Backend formatı (disk'te JSONL):**
```json
{"ts": 1717000000, "time": "2026-05-30 12:00:00", "actor": "system", "action": "fan_mode_change", "result": "success", "message": "...", "payload": {}}
```

**Dosya yolu:** `~/.local/share/linux-status-dashboard/actions.log`

**API'de dönen:** `read_recent_audit_entries(limit=N)` — son N entry, reverse chronological.

**Aksiyon türleri:**
| action | actor | Açıklama |
|---|---|---|
| `config_update` | user | Config güncelleme (POST /api/config) |
| `fan_mode_change` | user | Fan mod değişikliği (curve/profile/manual) |
| `fan_write_rejected` | user | Fan yazma izni reddedildi |
| `fan_action_rejected` | user | Geçersiz fan action |
| `process_priority_adjust` | user | Process nice değişikliği |
| `service_action` | user | Servis start/stop/restart |
| `alert_transition` | system | Alert state değişimi |
| `fan_curve_self_heal` | system | Otomatik fan curve kurtarma |
| `disk_space_alert` | system | Disk alan uyarısı |

---

### automation Payload Contract

**`build_automation_payload()` çıktısı (`GET /api/metrics` içinde `automation` field'ı):**
```json
{
  "summary": "Fan-curve self-heal is healthy. Disk space usage is within safe limits.",
  "rules": [
    {
      "id": "fanCurveSelfHeal",
      "label": "Fan-curve self-heal",
      "enabled": true,
      "status": "healthy | watching | cooldown | triggered | disabled | error",
      "consecutiveHits": 0,
      "triggerSamples": 3,
      "cooldownSeconds": 900,
      "cooldownRemainingSeconds": 0,
      "lastTriggeredTs": 0,
      "lastEvaluatedTs": 1717000000,
      "lastResult": "healthy",
      "lastMessage": "Curve helper is running normally.",
      "lastGpuTemp": 64,
      "gpuWarningThreshold": 80,
      "serviceId": "nvidia-fan-curve",
      "action": "restart"
    },
    {
      "id": "diskSpaceAlert",
      "label": "Disk space alert",
      "enabled": true,
      "status": "healthy | watching | cooldown | triggered | disabled | error",
      "consecutiveHits": 0,
      "triggerSamples": 3,
      "cooldownSeconds": 1800,
      "cooldownRemainingSeconds": 0,
      "lastTriggeredTs": 0,
      "lastEvaluatedTs": 1717000000,
      "lastResult": "healthy",
      "lastMessage": "Disk space usage is within safe limits.",
      "diskCriticalThreshold": 97
    }
  ],
  "lastUpdatedTs": 1717000000
}
```

---

### history / Metric History Contract

**State:** `_metric_history_samples` in-memory list + `history.jsonl` disk persist.

**Dosya yolu:** `~/.local/share/linux-status-dashboard/history.jsonl`

**Sample yapısı:**
```json
{"ts":1717000000,"cpuTotalPercent":12.5,"memoryPercent":45.2,"gpuTemp":64,"networkRxBytesPerSecond":150.0,"networkTxBytesPerSecond":50.0,"diskReadBytesPerSecond":512.0,"diskWriteBytesPerSecond":1024.0,"fanMaxRpm":1400,"fanTargetPercent":60,"fanMode":"manual","fanProfile":"balanced"}
```

**Kısıtlar:**
| Sabit | Değer |
|---|---|
| `METRIC_HISTORY_RETENTION_SECONDS` | 3600 (1 saat) |
| `METRIC_HISTORY_MAX_SAMPLES` | 720 |
| `METRIC_HISTORY_MIN_INTERVAL_SECONDS` | 1 |
| `HISTORY_LOG_PATH` | `~/.local/share/linux-status-dashboard/history.jsonl` |

**Önemli:** History JSONL dosyasına persist edilir ve `load_history_from_disk()` ile sunucu başlangıcında yüklenir. Bu, servis restart'larında history'nin korunmasını sağlar.

---

## FRONTEND / WIDGET CONSUMERS

### Web Dashboard (`static/app.js`)

| Endpoint | Consumer fonksiyon | Kullanım |
|---|---|---|
| `GET /api/metrics` | `loadMetrics()` → `renderMetrics()` | Ana refresh döngüsü (her 5 sn) |
| `GET /api/history` | `loadMetrics()` içinde `requestJSON("/api/history")` | Paralel, metrics ile eş zamanlı |
| `GET /api/diagnostics` | `loadDiagnostics()` | İsteğe bağlı, sessiz hata |
| `GET /api/host-overview` | `loadHostOverview()` | İsteğe bağlı, fallback render |
| `GET /api/process-detail?pid=N` | `loadProcessDetail(pid)` | Kullanıcı "Inspect" butonuna tıklayınca |
| `POST /api/config` | `saveSettings()` ve `applyFanAction()` altında | Settings paneli kaydet |
| `POST /api/fan-control` | `applyFanAction()` | Profil/slider action |
| `POST /api/process-action` | `applyProcessPriorityAction()` | "Lower priority" butonu |
| `POST /api/service-action` | `applyServiceAction()` | Servis start/stop/restart |

**Refresh döngüsü (main loop):**
1. `GET /api/metrics` — ana veri
2. `GET /api/history` — (paralel)
3. `loadDiagnostics()` — (paralel, isteğe bağlı)
4. `loadHostOverview()` — (paralel, isteğe bağlı)
5. `renderMetrics(data)` — tüm UI güncellemesi
6. `renderHistory(historyData)` — history kartları
7. `scheduleRefresh()` — sonraki refresh'i planla

---

### Plasma Widget (`plasmoid/.../main.qml`)

| Endpoint | Consumer | Kullanım |
|---|---|---|
| `GET /api/metrics` | `requestMetrics()` → `root.metrics = JSON.parse(...)` | Ana polling (5 sn) |
| `POST /api/fan-control` | `applyFanAction()` | Profil/slider action |
| `POST /api/config` | `setWidgetExpanded()` | Widget expanded state toggle |
| `GET /api/notifications?limit=20` | `requestNotifications()` → `root.notificationData` | Notification badge polling (15 sn) |

**Kullanılan metric field'ları:**
- `metrics.temperatures` → `bestCpuTemp()`, `temperatures()`
- `metrics.fanControl` → `fanControl()`, tüm fan UI
- `metrics.disks` → `disks()`, `rootDisk()`
- `metrics.gpus` → `primaryGpu()`
- `metrics.memory` → `ramPercent()`, `swapPercent()`
- `metrics.topProcesses` → `topProcesses()`
- `metrics.health` → `overallLevel()`, `healthScoreValue()`, `healthScoreStatus()`, `healthScoreSummary()`
- `metrics.health.score` → Health score 0-100
- `metrics.health.status` → `excellent`, `good`, `warning`, `critical`
- `metrics.phase2Alerts` → `activeAlerts()`, `activeAlertCount()`, `criticalAlertCount()`, `warningAlertCount()`, `mostRecentAlertTitle()`
- `metrics.alerts` → `alerts()`
- `metrics.notes` → `notes()`
- `metrics.overview` → `uptimeText()`, `loadText()`
- `metrics.overview.healthScore` → overview health score
- `metrics.meta` → `hostnameText()`, `updatedText()`
- `metrics.config.widget` → `widgetConfig()`, `widgetExpanded()`, `isCardVisible()`, `isVerticalLayout()`, `shouldShowHealthScore()`, `shouldShowAlertBadge()`, `shouldShowNotificationBadge()`, `shouldShowBackendStatus()`

**Kullanılan notification field'ları (GET /api/notifications):**
- `summary.total` → `notificationTotal()`
- `summary.failed` → `notificationFailedCount()`
- `summary.suppressed` → `notificationSuppressedCount()`
- `items[0].title` → `latestNotificationTitle()`
- `policy.enabled` → `notificationDisabled()`

**Phase 6 — Widget Sync Features:**
- Health score chip (compact) + health summary card (expanded)
- Active alert badge chip (compact) + alert summary card (expanded)
- Notification badge chip (compact) + notification summary card (expanded)
- Backend online/offline tracking with friendly status text
- Open Dashboard button using `Qt.openUrlExternally`
- Backend offline → fan controls disabled
- Widget config keys for feature visibility toggles

---

### Testler (`tests/test_monitoring_wave.py`)

86 test. Kapsanan contract alanları:
- Config sanitization (`test_sanitize_config_normalizes_dashboard_contract`, widget, ping, alert, automation)
- Config load/save/merge davranışı
- Heartbeat validation, TTL, registry limit
- Process safety & priority action
- Service action allowlist & execution
- Diagnostics fallback'leri
- Host overview caching
- Ping caching
- Alert processing & cooldown
- Metric history sample management
- Fan control security (non-local client rejection)

---

## SECURITY BOUNDARIES

| Sınır | Mekanizma | Endpoint'ler |
|---|---|---|
| Loopback-only writes | `is_local_client()` — `ipaddress.ip_address().is_loopback` | `POST /api/config`, `POST /api/fan-control`, `POST /api/process-action`, `POST /api/service-action`, `POST /api/v1/heartbeat` |
| Process safety | `build_process_safety_record()` | `POST /api/process-action` |
| Protected process names | `PROTECTED_PROCESS_NAMES` (init, systemd, dbus, kwin, plasmashell, pipewire, ...) | `POST /api/process-action` |
| Fan write permission | `writeAllowed` flag (nvidia-settings sudo/display erişimi) | `POST /api/fan-control` |
| Service allowlist | `SERVICE_ACTION_ALLOWLIST` | `POST /api/service-action` |
| Process action safety | Sadece `lower_priority` (nice artırma), asla kill | `POST /api/process-action` |
| Host binding | Varsayılan `127.0.0.1:3580`, `--host` parametre ile değiştirilebilir | Tümü |
| Config sanitization | `sanitize_config()` her yazma/okumada çalışır | `POST /api/config`, `GET /api/config` |
| Audit logging | Tüm write action'lar `append_audit_log()` ile kaydedilir | Tüm POST endpoint'leri |
| Payload size truncation | 4KB üzeri config payload'ları audit'te truncate edilir | `POST /api/config` |

---

## KNOWN UNCERTAINTIES

1. **`GET /api/v1/heartbeat` ve `POST /api/v1/heartbeat`:** V1 prefix'li olmasına rağmen diğer endpoint'ler versiyonsuzdur. Bu bir dökümantasyon/standart sapmasıdır. Gelecekte tümü versiyonlanabilir.

2. **Automation history bellekte persist:** `_automation_rules_state` in-memory'dir, disk'e yazılmaz. Servis restart'ında sıfırlanır.

3. **Metric history ve audit log coğrafyası:** `METRIC_HISTORY_RETENTION_SECONDS` (3600) ile sınırlıdır. Audit log ise dosya boyutu sınırlaması OLMADAN büyür (actions.log dosyası pratikte rotasyon yapmaz).

4. **Fan control `readOnly` tespiti:** `writeAllowed` session bazlıdır, kullanıcı login/sudo yapılandırmasına bağlıdır. Her `POST /api/fan-control` öncesinde kontrol edilir, state değişebilir.

5. **Service-action system servisleri:** `sudo -n systemctl` kullanır. Kullanıcının sudoers yapılandırmasına bağlıdır. Başarısızlık durumunda audit log'a yazılır.

6. **Diagnostics service log'ları:** `journalctl` erişimine bağlıdır. Bazı sistemlerde boş dönebilir.

---

---

## PHASE 3 — HISTORY & PERSISTENCE RELIABILITY

### GET /api/alert-history

**Amaç:** Persistent alert history'yi döndürür. Alert'ler `~/.local/share/linux-status-dashboard/alerts.jsonl` dosyasında JSONL formatında persist edilir ve servis restart'ında korunur.

**Request query:**
| Param | Tip | Varsayılan | Açıklama |
|---|---|---|---|
| `status` | string | (tümü) | `active`, `resolved`, veya boş (tümü) |
| `limit` | int | 50 | Maksimum kayıt sayısı (max 500) |

**Response (200 OK):**
```json
{
  "generatedAt": 1717000000,
  "summary": {
    "total": 10,
    "active": 3,
    "resolved": 7
  },
  "retention": {
    "maxRecords": 500
  },
  "items": [
    {
      "id": "high_cpu",
      "dedupeKey": "high_cpu|300",
      "category": "system",
      "severity": "warning",
      "title": "CPU usage is elevated",
      "message": "Total CPU activity is 85.0%.",
      "firstSeenAt": 1717000000,
      "lastSeenAt": 1717000060,
      "lastValue": 85.0,
      "threshold": 80,
      "unit": "%",
      "occurrences": 3,
      "status": "active|resolved",
      "resolvedAt": null,
      "suggestion": "Check top processes..."
    }
  ]
}
```

**Önemli alanlar:**
| Field | Açıklama |
|---|---|
| `items[].dedupeKey` | Deduplication anahtarı — aynı key'deki alert'ler occurrences sayısını artırır |
| `items[].occurrences` | Bu alert'in toplam görülme sayısı |
| `items[].status` | `active` veya `resolved` |
| `items[].resolvedAt` | Resolved timestamp (null ise hala active) |
| `retention.maxRecords` | Maksimum kayıt sayısı (500) |

**Hata formatı:** Standart

**Notlar:**
- Storage path: `~/.local/share/linux-status-dashboard/alerts.jsonl`
- Aynı `dedupeKey`'e sahip alert'ler records sayısını artırır, yeni satır eklemez
- Alert kaybolduğunda (değer eşiğin altına düştüğünde) `status` → `resolved` olur
- 7 günden eski resolved kayıtlar temizlenir
- Bozuk satırlar sessizce atlanır, backend çökmez

---

### GET /api/events

**Amaç:** Alert, audit ve diagnostic kaynaklarını birleştiren hafif timeline.

**Request query:**
| Param | Tip | Varsayılan | Açıklama |
|---|---|---|---|
| `limit` | int | 50 | Maksimum event sayısı (max 200) |

**Response (200 OK):**
```json
{
  "generatedAt": 1717000000,
  "summary": {
    "total": 15,
    "severity": {"info": 8, "warning": 5, "critical": 2},
    "types": {"alert": 5, "audit": 8, "diagnostic": 2}
  },
  "items": [
    {
      "id": "alert:high_cpu|300",
      "type": "alert|audit|diagnostic|system",
      "severity": "info|warning|critical",
      "title": "CPU usage is elevated",
      "message": "Total CPU activity is 85.0%.",
      "timestamp": 1717000000,
      "source": "system",
      "metadata": {"status": "active", "occurrences": 1}
    }
  ]
}
```

**Güvenlik sınırı:** Ham komut çıktısı veya tam audit body içermez.

---

### POST /api/audit-log/rotate

**Amaç:** Audit log dosyasını arşivler ve yeni boş log oluşturur.

**Request body:** Yok (GET body gerekmez)

**Response (200 OK):**
```json
{
  "ok": true,
  "message": "Audit log rotated successfully. Archive: actions-1717000000.log (1024 bytes).",
  "details": {
    "archiveName": "actions-1717000000.log",
    "archiveSizeBytes": 1024
  }
}
```

**Hata (409 Conflict):**
```json
{"ok": false, "message": "Audit log does not exist; nothing to rotate.", "details": {}}
```

**Güvenlik sınırı:** `is_local_client()` — yalnızca loopback IP'lerden gelen POST'lar kabul edilir.

**Notlar:**
- Mevcut `actions.log` → `actions-{timestamp}.log` olarak arşivlenir
- Yeni boş `actions.log` oluşturulur
- Arşivleme işlemi başarısız olursa orijinal log korunur (data loss önlenir)
- Rotasyon sonrası audit log'a rotasyon kaydı yazılır

---

### GET /api/history (Phase 3 enhancements)

Mevcut response'a backward-compatible `metadata` alanı eklenmiştir:

```json
{
  "metadata": {
    "storagePath": "/home/user/.local/share/linux-status-dashboard/history.jsonl",
    "entryCount": 120,
    "maxEntries": 720,
    "retentionPolicy": "last 3600s or 720 samples",
    "retentionSeconds": 3600,
    "oldestEntryAt": 1717000000,
    "newestEntryAt": 1717003600,
    "sizeWarning": null
  },
  "retentionSeconds": 3600,
  "sampleCount": 120,
  "samples": [...],
  "fanEvents": [...]
}
```

**Yeni alanlar:**
| Field | Açıklama |
|---|---|
| `metadata.storagePath` | JSONL dosyasının tam yolu |
| `metadata.entryCount` | Mevcut entry sayısı |
| `metadata.maxEntries` | Maksimum entry limiti (720) |
| `metadata.oldestEntryAt` | En eski entry timestamp |
| `metadata.newestEntryAt` | En yeni entry timestamp |
| `metadata.sizeWarning` | Dosya boyutu 5MB üzerindeyse uyarı metni |

---

### Audit Log Rotation Metadata (Phase 3)

`GET /api/audit-log` response'una yeni alanlar eklenmiştir:

```json
{
  "entries": [...],
  "metadata": {
    "exists": true,
    "totalApproxBytes": 1024,
    "entries": 12,
    "rotationRecommended": false,
    "oldestEntryAt": null,
    "newestEntryAt": null,
    "rotationReason": null,
    "maxRecommendedBytes": 10485760,
    "archiveCandidates": []
  }
}
```

**Yeni alanlar:**
| Field | Açıklama |
|---|---|
| `rotationReason` | Rotasyon öneriliyorsa nedeni (null = gerek yok) |
| `maxRecommendedBytes` | Önerilen maksimum dosya boyutu (10MB) |
| `archiveCandidates` | Mevcut arşiv dosyalarının listesi |

---

### GET /api/snapshot (Phase 3 enhancements)

Mevcut snapshot response'una aşağıdaki isteğe bağlı alanlar eklenmiştir:

| Field | Açıklama |
|---|---|
| `alertHistorySummary` | `{total, active, resolved}` |
| `auditLogSummary` | `{exists, entries, totalApproxBytes, rotationRecommended, rotationReason}` |
| `historyStorageSummary` | `{storagePath, entryCount, maxEntries, retentionSeconds}` |
| `recentEventsSummary` | `{total, severity: {info, warning, critical}}` |

---

### config.dashboard Contract (Phase 3 additions)

Yeni kart ID'leri:

| Kart ID | Açıklama |
|---|---|
| `alert_history` | Persistent alert history paneli |
| `events` | Recent events timeline paneli |
| `history_storage_status` | Metric history storage metadata paneli |
| `audit_rotation_status` | Audit log rotation readiness paneli |

---

### Alert History Persistence Model

| Alan | Tip | Açıklama |
|---|---|---|
| `id` | string | Alert ID |
| `dedupeKey` | string | Deduplication anahtarı |
| `category` | string | Kategori |
| `severity` | string | `info`, `warning`, `critical` |
| `title` | string | Kısa başlık |
| `message` | string | Detay |
| `firstSeenAt` | int | İlk görülme zamanı |
| `lastSeenAt` | int | Son görülme zamanı |
| `lastValue` | any/null | Son değer |
| `threshold` | any/null | Eşik değeri |
| `unit` | string | Birim |
| `occurrences` | int | Görülme sayısı |
| `status` | string | `active`, `resolved` |
| `resolvedAt` | int/null | Resolution zamanı |
| `suggestion` | string | Kullanıcı önerisi |

**Storage:** `~/.local/share/linux-status-dashboard/alerts.jsonl` (JSONL)
**Maksimum kayıt:** 500 (eski kayıtlar otomatik temizlenir)
**Dedupe:** Aynı `dedupeKey` → `occurrences` artar, yeni kayıt eklenmez
**Resolve:** Alert kaybolunca `status` → `resolved`
**Corrupt file:** Bozuk satırlar sessizce atlanır

---

### Events Model

| Alan | Tip | Açıklama |
|---|---|---|
| `id` | string | Benzersiz event ID |
| `type` | string | `alert`, `audit`, `diagnostic`, `system` |
| `severity` | string | `info`, `warning`, `critical` |
| `title` | string | Kısa başlık |
| `message` | string | Detay |
| `timestamp` | int | Event zamanı |
| `source` | string | Kaynak |
| `metadata` | object | Event tipine göre değişen metadata |

**Kaynaklar:**
- Alert history (`type: alert`)
- Audit log (`type: audit`)
- Runtime alerts (`type: diagnostic`)

---

#---

## PHASE 4 — AUTOMATION & AUDIT CONTROL CENTER

### GET /api/automation

**Amaç:** Automation rule registry, status, ve recent automation history'yi döndürür. Read-only endpoint.

**Request query:**
| Param | Tip | Varsayılan | Açıklama |
|---|---|---|---|
| `historyLimit` | int | 20 | Maksimum history event sayısı (max 200) |

**Response (200 OK):**
```json
{
  "generatedAt": 1717000000,
  "summary": {
    "totalRules": 6,
    "enabled": 5,
    "blocked": 1,
    "suggestions": 0
  },
  "rules": [
    {
      "id": "audit_log_rotation",
      "label": "Audit log rotation",
      "category": "maintenance",
      "enabled": false,
      "mode": "suggested",
      "status": "disabled",
      "lastRunAt": null,
      "lastResult": "disabled",
      "lastMessage": "Audit log rotation is disabled.",
      "nextEligibleAt": null,
      "cooldownSeconds": 86400,
      "safeToRun": false,
      "requiresLocalhost": true,
      "description": "Archive and rotate the audit log.",
      "blockedReason": "Risky action — must be explicitly enabled by the user."
    }
  ],
  "recentHistory": []
}
```

**Automation Registry Rules:**
| Rule ID | Kategori | Varsayılan Enabled | Riskli |
|---|---|---|---|
| `audit_log_rotation` | maintenance | false | Evet |
| `alert_history_retention` | maintenance | true | Hayır |
| `metric_history_retention` | maintenance | true | Hayır |
| `doctor_issue_detection` | monitoring | true | Hayır |
| `audit_log_size_warning` | monitoring | true | Hayır |
| `history_size_warning` | monitoring | true | Hayır |

**Rule Model:**
| Alan | Tip | Açıklama |
|---|---|---|
| `id` | string | Benzersiz rule ID |
| `label` | string | İnsan tarafından okunabilir etiket |
| `category` | string | `maintenance`, `monitoring` |
| `enabled` | bool | Rule aktif mi? |
| `mode` | string | `suggested`, `manual`, `automatic` |
| `status` | string | `idle`, `active`, `disabled`, `suggested`, `warning`, `cooldown` |
| `lastRunAt` | int/null | Son çalıştırma zamanı |
| `lastResult` | string | Son sonuç |
| `lastMessage` | string | Son durum mesajı |
| `nextEligibleAt` | int/null | Bir sonraki uygun zaman |
| `cooldownSeconds` | int | Cooldown süresi |
| `safeToRun` | bool | Şu anda çalıştırılabilir mi? |
| `requiresLocalhost` | bool | Localhost gerektirir mi? |
| `description` | string | Açıklama |
| `blockedReason` | string/null | Engelliyse nedeni |

### POST /api/automation/action

**Amaç:** Automation rule action'larını çalıştırır. Yalnızca `audit_log_rotation` + `run_now` desteklenir.

**Güvenlik sınırı:** `is_local_client()` — yalnızca loopback.

**Request body:**
```json
{
  "ruleId": "audit_log_rotation",
  "action": "run_now"
}
```

**Response (200 OK):**
```json
{
  "ok": true,
  "message": "Audit log rotated successfully. Archive: actions-1717000000.log (1024 bytes).",
  "details": {
    "archiveName": "actions-1717000000.log",
    "archiveSizeBytes": 1024
  }
}
```

**Hata (400 Bad Request):**
```json
{"ok": false, "message": "Unknown rule: invalid_rule. Only 'audit_log_rotation' is supported."}
```

**Hata (403 Forbidden):**
```json
{"ok": false, "message": "Automation actions are restricted to localhost clients."}
```

### GET /api/audit-log/search

**Amaç:** Audit log kayıtlarını arar/filtreler. Mevcut `/api/audit-log` endpoint'ini değiştirmez.

**Request query:**
| Param | Tip | Varsayılan | Açıklama |
|---|---|---|---|
| `limit` | int | 50 | Maksimum kayıt sayısı (max 200) |
| `type` | string | (yok) | Action türü filtresi (örn. `fan_mode_change`) |
| `severity` | string | (yok) | Result/severity filtresi (örn. `success`, `failure`) |
| `q` | string | (yok) | Case-insensitive metin araması |
| `since` | int | (yok) | Unix timestamp — bu tarihten sonraki kayıtlar |

**Response (200 OK):**
```json
{
  "generatedAt": 1717000000,
  "summary": {
    "matched": 10,
    "returned": 5,
    "truncated": true
  },
  "query": {
    "limit": 5,
    "type": "fan_mode_change",
    "severity": null,
    "q": null,
    "since": null
  },
  "items": [
    {
      "ts": 1717000000,
      "time": "2026-05-30 12:00:00",
      "actor": "system",
      "action": "fan_mode_change",
      "result": "success",
      "message": "Rotated audit log.",
      "payload": {"archiveName": "actions-1717000000.log"}
    }
  ]
}
```

**Güvenlik sınırı:** Ham komut çıktısı veya tam audit body içermez. Payload alanları uzunsa truncate edilir.

### Automation History Persistence

**Storage path:** `~/.local/share/linux-status-dashboard/automation-history.jsonl`

**Event Model:**
| Alan | Tip | Açıklama |
|---|---|---|
| `id` | string | UUID |
| `ruleId` | string | Rule ID |
| `timestamp` | int | Event zamanı |
| `type` | string | `suggested`, `manual_run`, `automatic_run`, `blocked`, `failed` |
| `severity` | string | `info`, `warning`, `critical` |
| `title` | string | Kısa başlık |
| `message` | string | Detay |
| `result` | string | `skipped`, `success`, `failed`, `blocked` |
| `reason` | string/null | Başarısızlık/engel nedeni |
| `metadata` | object | Events metadata |

**Maksimum kayıt:** 500 (eski kayıtlar otomatik temizlenir)

### Audit Rotation Policy Config

**Config path:** `~/.config/linux-status-dashboard/config.json` → `config.audit.rotation`

```json
{
  "audit": {
    "rotation": {
      "enabled": false,
      "mode": "suggested",
      "maxBytes": 10485760,
      "maxEntries": 5000,
      "keepArchives": 5
    }
  }
}
```

| Alan | Tip | Varsayılan | Açıklama |
|---|---|---|---|
| `enabled` | bool | false | Rotasyon etkin mi? |
| `mode` | string | `suggested` | `suggested`, `manual`, `automatic` |
| `maxBytes` | int | 10485760 (10MB) | Maksimum byte limiti |
| `maxEntries` | int | 5000 | Maksimum entry limiti |
| `keepArchives` | int | 5 | Saklanacak arşiv sayısı |

### GET /api/snapshot (Phase 4 additions)

Mevcut snapshot response'una aşağıdaki isteğe bağlı alanlar eklenmiştir:

| Field | Açıklama |
|---|---|
| `automationSummary` | `{totalRules, enabled, blocked, suggestions}` |
| `auditSearchSummary` | `{available, totalApproxBytes, entries}` |
| `auditRotationPolicySummary` | `{enabled, mode, maxBytes, maxEntries, keepArchives}` |

### config.dashboard Contract (Phase 4 additions)

Yeni kart ID'leri:

| Kart ID | Açıklama |
|---|---|
| `automation_control_center` | Automation Control Center paneli |
| `audit_explorer` | Audit Explorer paneli |

### Audit Log Search Model

| Alan | Tip | Açıklama |
|---|---|---|
| `generatedAt` | int | Yanıt oluşturulma zamanı |
| `summary.matched` | int | Eşleşen toplam kayıt sayısı |
| `summary.returned` | int | Döndürülen kayıt sayısı |
| `summary.truncated` | bool | Sonuçlar kesildi mi? |
| `query` | object | Kullanılan sorgu parametreleri |
| `items[].ts` | int | Timestamp |
| `items[].actor` | string | İşlemi yapan |
| `items[].action` | string | İşlem türü |
| `items[].result` | string | Sonuç |
| `items[].message` | string | Mesaj (250 karakterle sınırlı) |
| `items[].payload` | object/null | Özetlenmiş payload |

### Dashboard Automation Control Center

Web dashboard'da `automation_control_center` paneli:
- Rule sayısı, enabled/disabled/blocked/suggestions sayıları
- Her rule için status, lastRun, blockedReason, cooldown
- `audit_log_rotation` için `Run rotation` butonu (yalnızca safeToRun=true ise)
- Recent automation history listesi

### Dashboard Audit Explorer

Web dashboard'da `audit_explorer` paneli:
- Search input (`q`)
- Type filter (`type`)
- Severity filter (`severity`)
- Limit kontrolü
- Search butonu ve debounced input
- Sonuç listesi ve rotation status

### Security Boundaries (Phase 4)

| Sınır | Mekanizma | Endpoint'ler |
|---|---|---|
| Loopback-only writes | `is_local_client()` | `POST /api/automation/action` |
| Risky action default disabled | `is_risky=True` + `enabled=False` | Registry'de `audit_log_rotation` |
| No process kill/restart/cleanup | Registry'de bu action'lar yok | Registry |
| No raw command output | `payload` summarize/truncate | `GET /api/audit-log/search` |

### Automation History Storage

**Path:** `~/.local/share/linux-status-dashboard/automation-history.jsonl`
**Format:** JSONL (her satır bir JSON event)
**Max records:** 500
**Corrupt lines:** Sessizce atlanır
**Survives restart:** Dosya disk'te persist edilir, sunucu başlangıcında yüklenir

### Frontend Consumers (Phase 4)

| Endpoint | Consumer Fonksiyon | Kullanım |
|---|---|---|
| `GET /api/automation` | `renderAutomationControlCenter(data)` | Paralel fetch |
| `GET /api/audit-log/search` | `renderAuditExplorer(data)` | Search butonu / debounce |
| `POST /api/automation/action` | `performAuditLogRotation()` | Run rotation butonu |

### Known Uncertainties (Phase 4)

1. **Automation history UUID:** Event ID'ler UUID olarak üretilir. Deterministik değildir.
2. **Audit search payload:** Tam audit body'leri döndürülmez, özetlenir. Payload field'ları 200 karakterle sınırlıdır.
3. **Audit rotation risky:** Varsayılan olarak disabled. Kullanıcı config'den enable etmelidir.
4. **POST /api/automation/action:** Yalnızca `audit_log_rotation` + `run_now` desteklenir. Gelecekte ek rule'lar eklenebilir.
5. **Automation history JSONL:** Belleğe yüklenmez, her `build_automation_payload_v2()` çağrısında disk'ten okunur.
6. **Debounce:** Audit explorer input'ları 600ms debounce ile arar. Çok hızlı yazımlarda backend'e gereksiz istek gitmez.

---

## Frontend Consumers (Phase 3)

| Endpoint | Consumer Fonksiyon | Kullanım |
|---|---|---|
| `GET /api/alert-history` | `renderAlertHistory(data)` | Paralel fetch |
| `GET /api/events` | `renderEvents(data)` | Paralel fetch |
| `GET /api/history` | `renderHistoryStorageStatus(data.metadata)` | Paralel fetch |
| `GET /api/audit-log` | `renderAuditRotationStatus(data)` | Paralel fetch |

**Yeni dashboard kart ID'leri:** `alert_history`, `events`, `history_storage_status`, `audit_rotation_status`

---

### Known Uncertainties (Phase 3)

1. **Alert history dosyası:** `alerts.jsonl` dosyası `METRIC_HISTORY_MAX_SAMPLES` gibi bir limit içermez; `ALERT_HISTORY_MAX_RECORDS` (500) ile sınırlıdır.
2. **Audit rotation:** POST /api/audit-log/rotate yalnızca localhost'tan çağrılabilir. Otomatik rotasyon yoktur (manuel endpoint).
3. **Events endpoint performansı:** Büyük audit log'ları olan sistemlerde `build_events_payload()` audit log'u tarar. `limit` parametresi düşük tutulmalıdır.
4. **History metadata backward compatibility:** `GET /api/history` artık `metadata` alanı içerir. Eski frontend'ler bu alanı yok sayar.

---

### Files Changed (Phase 3)

| Dosya | Değişiklik |
|---|---|
| `backend/constants.py` | Yeni sabitler: `ALERTS_LOG_PATH`, `ALERT_HISTORY_MAX_RECORDS`, `ALERT_HISTORY_DEFAULT_LIMIT`, `DEFAULT_EVENT_LIMIT`, `MAX_EVENT_LIMIT`, `AUDIT_LOG_ROTATION_MAX_BYTES`, `AUDIT_LOG_ROTATION_MAX_ENTRIES`. Yeni kart ID'leri `DEFAULT_CONFIG["dashboard"]["cards"]` içinde. |
| `backend/automation.py` | Yeni fonksiyonlar: `load_alert_history_from_disk()`, `sync_phase2_alerts_to_history()`, `build_alert_history_payload()`, `build_events_payload()`, `handle_audit_rotation()`, `collect_audit_log_metadata()` (server.py'den taşındı), `collect_audit_log_rotation_metadata()`. `build_history_payload()` `metadata` alanı ile genişletildi. |
| `backend/server.py` | Yeni GET endpoint'leri: `/api/alert-history`, `/api/events`. Yeni POST endpoint: `/api/audit-log/rotate`. `build_snapshot_payload()` 4 yeni opsiyonel parametre ile genişletildi. `collect_metrics()` içinde `sync_phase2_alerts_to_history()` çağrısı eklendi. `main()` içinde `load_alert_history_from_disk()` çağrısı eklendi. |
| `static/index.html` | 4 yeni panel: Alert History, Recent Events, History Storage Status, Audit Rotation Status. 4 yeni kart toggle. |
| `static/app.js` | 4 yeni render fonksiyonu: `renderAlertHistory()`, `renderEvents()`, `renderHistoryStorageStatus()`, `renderAuditRotationStatus()`. Refresh döngüsüne yeni fetch'ler eklendi. |
| `tests/test_monitoring_wave.py` | 17 yeni test. |

---

## DOC DRIFT — DÜZELTMELER

### README.md — "Short-window metric history is kept in memory only"

**Hatalı ifade (README.md, satır 90):**
> "Short-window metric history is kept in memory only for now; no SQLite database is required yet."

**Gerçek durum (kod):**
- `automation.py` içinde `_write_history_sample_to_disk()` fonksiyonu her yeni sample'ı `~/.local/share/linux-status-dashboard/history.jsonl` dosyasına JSONL formatında yazar.
- `load_history_from_disk()` sunucu başlangıcında bu dosyayı okuyarak history'yi in-memory state'e yükler.
- Dosya `METRIC_HISTORY_MAX_SAMPLES` (720) satırı aşarsa rotasyon yapar (en eski sample'lar atılır).

**Düzeltme:** "in memory only" → "persisted to JSONL file on disk". Aşağıdaki düzeltme uygulanmıştır.

### docs/system-overview.md

- Test sayısı "86 testlik" doğru (86 adet `def test_` metodu).
- Fan-curve self-heal, disk space alert ve Z-Score anomali dokümantasyonu kodla uyumludur.
- **Değişiklik gerekmez.**

---

---

## PHASE 2 — OPERATIONAL INTELLIGENCE PACK

### GET /api/snapshot

**Amaç:** Hafif, read-only sistem snapshot'ı. Sağlık skoru, aktif uyarılar, yetenek matrisi özeti ve host/servis durumu içerir. Ham komut çıktısı veya büyük history dump'ı içermez.

**Request:** — (GET, query parametresi yok)

**Response (200 OK):**
```json
{
  "generatedAt": 1717000000,
  "healthScore": {"score": 92, "status": "excellent", "summary": "...", "factors": [...]},
  "activeAlerts": [{"id": "...", "category": "...", "severity": "info|warning|critical", "title": "...", "message": "..."}],
  "diagnostics": {"commands": {"nvidiaSmi": {...}, "sensors": {...}, ...}},
  "capabilities": {"nvidiaTelemetry": {"available": bool, "status": "...", "reason": "..."}, ...},
  "hostExposure": {"risk": "...", "summary": "...", "networkVisible": 0},
  "serviceStatus": {"service-id": {"status": "...", "active": bool}},
  "fanControlState": {"available": bool, "mode": "...", "writeAllowed": bool},
  "systemSummary": {"hostname": "...", "cpuPercent": 12.5, "memoryPercent": 45.2, "uptimeHuman": "1h 0m 0s"}
}
```

### GET /api/diagnostics (Phase 2 additions)

Mevcut diagnostics payload'una aşağıdaki alanlar eklenmiştir:

**`doctor` alanı:**
```json
{
  "commands": {
    "nvidia_smi": {"command": "nvidia-smi", "available": bool, "path": ""},
    "nvidia_settings": {...}, "sensors": {...}, "smartctl": {...},
    "systemctl": {...}, "docker": {...}, "ss": {...}, "kpackagetool6": {...}
  },
  "capabilities": {/* capability_matrix şeması */},
  "permissions": {
    "fanWritePermission": {"allowed": bool, "reason": "..."},
    "sessionEnvironment": {"available": bool, "sessionType": "...", "waylandDisplay": bool, "xDisplay": bool},
    "serviceActionBoundary": {"boundary": "...", "sudoAvailable": bool},
    "portBindingConflict": {"status": "available|in_use", "port": 3580, "details": "..."},
    "configPathWritable": bool,
    "dataPathWritable": bool
  },
  "issues": [
    {"id": "fan_write_unavailable", "severity": "info|warning|critical", "title": "...", "message": "...", "evidence": "...", "suggestion": "...", "safeToAutoFix": false}
  ]
}
```

**`capabilities` alanı (üst seviye):** Aynı `doctor.capabilities` yapısı.

### GET /api/audit-log (Phase 2 additions)

Mevcut yanıta `metadata` alanı eklenmiştir:
```json
{
  "entries": [...],
  "metadata": {
    "exists": true,
    "totalApproxBytes": 1024,
    "entries": 12,
    "rotationRecommended": false,
    "oldestEntryAt": 1717000000,
    "newestEntryAt": 1717000500
  }
}
```

### GET /api/metrics (Phase 2 additions)

Mevcut yanıta `phase2Alerts` alanı eklenmiştir:

```json
{
  "phase2Alerts": [
    {
      "id": "high_cpu", "category": "system", "severity": "info|warning|critical",
      "title": "CPU usage is elevated", "message": "...",
      "value": 85.0, "threshold": 80, "unit": "%", "source": "cpu",
      "firstSeenAt": 1717000000, "lastSeenAt": 1717000000,
      "cooldownSeconds": 300, "dedupeKey": "high_cpu|300",
      "suggestion": "Check top processes panel...", "dismissible": true
    }
  ]
}
```

### GET /api/host-overview (Phase 2 additions)

Mevcut `networkExposure` yanıtına `riskLabels` alanı eklenmiştir:

```json
{
  "networkExposure": {
    "riskLabels": [
      {"risk": "low|medium|high", "reason": "...", "port": 3580, "address": "127.0.0.1", "service": "python3"}
    ]
  }
}
```

### Phase 2 Alert Model (Smart Alerts)

| Alan | Tip | Açıklama |
|---|---|---|
| `id` | string | Benzersiz alert ID (örn. `high_cpu`, `high_disk:/`) |
| `category` | string | `system`, `hardware`, `service`, `storage`, `security` |
| `severity` | string | `info`, `warning`, `critical` |
| `title` | string | Kısa başlık |
| `message` | string | Detaylı açıklama |
| `value` | number/null | Mevcut değer |
| `threshold` | number/null | Eşik değeri |
| `unit` | string | Birim (`%`, `°C`, `entries`, `status`) |
| `source` | string | Kaynak metric (`cpu`, `memory`, `gpu`, `disk:/`, `fan`, `service:id`, `audit`) |
| `firstSeenAt` | int | İlk görülme zamanı (Unix timestamp) |
| `lastSeenAt` | int | Son görülme zamanı (Unix timestamp) |
| `cooldownSeconds` | int | Dedupe/cooldown süresi |
| `dedupeKey` | string | Deduplication anahtarı |
| `suggestion` | string | Kullanıcıya öneri |
| `dismissible` | bool | Kullanıcı tarafından kapatılabilir mi? |

### Capability Matrix Model

| Alan | Tip | Açıklama |
|---|---|---|
| `available` | bool | Yetenek kullanılabilir mi? |
| `status` | string | `available`, `unavailable` |
| `reason` | string | Kullanılamıyorsa nedeni |

Desteklenen yetenekler: `nvidiaTelemetry`, `nvidiaFanWrite`, `amdTelemetry`, `sensors`, `smartHealth`, `docker`, `systemdUser`, `hostExposure`, `plasmaWidgetTooling`, `historyPersistence`, `auditLog`

### Doctor Issue Model

| Alan | Tip | Açıklama |
|---|---|---|
| `id` | string | Benzersiz issue ID |
| `severity` | string | `info`, `warning`, `critical` |
| `title` | string | Kısa başlık |
| `message` | string | Detaylı açıklama |
| `evidence` | string | Kanıt/diagnostic verisi |
| `suggestion` | string | Çözüm önerisi |
| `safeToAutoFix` | bool | Otomatik düzeltilebilir mi? (her zaman `false`) |

### Host Exposure Risk Label Model

| Alan | Tip | Açıklama |
|---|---|---|
| `risk` | string | `low`, `medium`, `high`, `unknown` |
| `reason` | string | Risk gerekçesi |
| `port` | int/null | Port numarası |
| `address` | string | Bağlı olduğu adres |
| `service` | string | İşlem adı |

Risk değerlendirme kuralları:
- **low**: Loopback (127.0.0.1, ::1) bağlantıları
- **high**: Wildcard bind (0.0.0.0, ::, *) — Docker olmayan
- **medium**: Docker container port'ları, development servisleri (3000, 5173, 8080, 8000), diğer network-visible listener'lar
- **unknown**: Tespit edilemeyen scope'lar

### Audit Log Metadata Model

| Alan | Tip | Açıklama |
|---|---|---|
| `exists` | bool | Audit log dosyası var mı? |
| `totalApproxBytes` | int | Yaklaşık dosya boyutu |
| `entries` | int | Toplam entry sayısı |
| `rotationRecommended` | bool | Rotasyon öneriliyor mu? (>5000 entry veya >10MB) |
| `oldestEntryAt` | int/null | En eski entry timestamp'i |
| `newestEntryAt` | int/null | En yeni entry timestamp'i |

### Frontend Consumers (Phase 2)

| Endpoint | Consumer Fonksiyon | Kullanım |
|---|---|---|
| `GET /api/metrics` | `renderPhase2Alerts(data.phase2Alerts)` | Ana refresh döngüsü |
| `GET /api/diagnostics` | `renderDoctorPanel(data)`, `renderCapabilityMatrix(data.capabilities)` | isteğe bağlı |
| `GET /api/host-overview` | `renderExposureRisk(data.networkExposure.riskLabels)` | host overview içinde |
| `GET /api/audit-log` | `renderAuditLogStatus(data.metadata)` | paralel fetch |

---

## PHASE 5 — NOTIFICATION & RESPONSE CENTER

### Notification Policy Config

**Config path:** `~/.config/linux-status-dashboard/config.json` → `config.notifications`

```json
{
  "notifications": {
    "enabled": false,
    "desktop": {
      "enabled": false,
      "command": "auto",
      "minSeverity": "critical"
    },
    "dashboard": {
      "enabled": true,
      "minSeverity": "warning"
    },
    "cooldownSeconds": 900,
    "quietHours": {
      "enabled": false,
      "start": "23:00",
      "end": "07:00"
    },
    "categories": {
      "cpu": true, "memory": true, "disk": true, "gpu": true,
      "fan": true, "service": true, "host": true, "system": true
    }
  }
}
```

| Alan | Tip | Varsayılan | Açıklama |
|---|---|---|---|
| `enabled` | bool | false | Notification sistemi etkin mi? |
| `desktop.enabled` | bool | false | Desktop bildirimleri etkin mi? |
| `desktop.command` | string | `auto` | `auto`, `notify-send`, `kdialog`, `qdbus`, `dbus-send`, `disabled` |
| `desktop.minSeverity` | string | `critical` | Desktop bildirimi için minimum severity |
| `dashboard.enabled` | bool | true | Dashboard bildirimleri etkin mi? |
| `dashboard.minSeverity` | string | `warning` | Dashboard bildirimi için minimum severity |
| `cooldownSeconds` | int | 900 | Aynı dedupeKey için cooldown süresi |
| `quietHours.enabled` | bool | false | Sessiz saatler etkin mi? |
| `quietHours.start` | string | `23:00` | Sessiz saat başlangıcı (HH:SS) |
| `quietHours.end` | string | `07:00` | Sessiz saat bitişi (HH:SS) |
| `categories.*` | bool | true | Her kategori için bildirim etkin/devre dışı |

### GET /api/notifications

**Amaç:** Bildirim geçmişini, policy durumunu, capability bilgisini döndürür. Read-only endpoint.

**Request query:**
| Param | Tip | Varsayılan | Açıklama |
|---|---|---|---|
| `status` | string | (tümü) | `queued`, `sent`, `suppressed`, `failed`, `dismissed`, `snoozed` |
| `severity` | string | (tümü) | `info`, `warning`, `critical` |
| `limit` | int | 50 | Maksimum kayıt sayısı (max 200) |

**Response (200 OK):**
```json
{
  "generatedAt": 1717000000,
  "summary": {"total": 10, "sent": 5, "suppressed": 2, "failed": 1, "dismissed": 1, "snoozed": 1, "queued": 0},
  "policy": {
    "enabled": false,
    "desktop": {"enabled": false, "command": "auto", "minSeverity": "critical"},
    "dashboard": {"enabled": true, "minSeverity": "warning"},
    "cooldownSeconds": 900,
    "quietHours": {"enabled": false, "start": "23:00", "end": "07:00"},
    "categories": {"cpu": true, ...}
  },
  "capabilities": {
    "desktopNotifications": {
      "available": true,
      "status": "available",
      "provider": "notify-send",
      "reason": ""
    }
  },
  "items": [
    {
      "id": "uuid",
      "alertId": "high_cpu",
      "dedupeKey": "high_cpu|300",
      "category": "system",
      "severity": "warning",
      "title": "CPU usage is elevated",
      "message": "Total CPU activity is 85.0%.",
      "channel": "dashboard",
      "status": "sent",
      "createdAt": 1717000000,
      "sentAt": 1717000000,
      "lastSeenAt": null,
      "suppressedReason": null,
      "cooldownUntil": 1717000900,
      "metadata": {}
    }
  ]
}
```

### POST /api/notifications/action

**Amaç:** Bildirim aksiyonlarını yönetir (dismiss, snooze, mark_read). Localhost-only.

**Güvenlik sınırı:** `is_local_client()` — yalnızca loopback.

**Request body:**
```json
{
  "notificationId": "uuid",
  "action": "dismiss|snooze|mark_read",
  "durationSeconds": 3600
}
```

- `durationSeconds`: Yalnızca `snooze` için. 60–86400 arası clamp. Varsayılan 3600.

**Response (200 OK):**
```json
{
  "ok": true,
  "message": "Notification dismiss completed.",
  "notification": { /* güncellenmiş notification record */ }
}
```

**Hata (400 Bad Request):**
```json
{"ok": false, "message": "Unknown action: invalid. Supported: dismiss, snooze, mark_read."}
{"ok": false, "message": "Notification 'notfound' not found."}
```

**Hata (403 Forbidden):**
```json
{"ok": false, "message": "Notification actions are restricted to localhost clients."}
```

### POST /api/notifications/test

**Amaç:** Test bildirimi gönderir. Localhost-only.

**Güvenlik sınırı:** `is_local_client()` — yalnızca loopback.

**Request body:**
```json
{
  "channel": "dashboard|desktop",
  "severity": "info|warning|critical",
  "title": "Test notification",
  "message": "This is a test notification."
}
```

- `title`: 120 karakterle sınırlı.
- `message`: 500 karakterle sınırlı.

**Response (200 OK):**
```json
{
  "ok": true,
  "message": "Test notification sent via dashboard.",
  "notification": { /* notification record */ }
}
```

**Hata (503 Service Unavailable — desktop provider yoksa):**
```json
{
  "ok": false,
  "message": "Desktop notification provider is not available: ...",
  "capabilities": {"desktopNotifications": {"available": false, ...}}
}
```

**Hata (403 Forbidden):**
```json
{"ok": false, "message": "Notification test is restricted to localhost clients."}
```

### Notification Capability Detection

`GET /api/diagnostics` içinde `capabilities.desktopNotifications` alanı:

```json
{
  "available": true,
  "status": "available|unavailable|disabled",
  "provider": "notify-send|kdialog|qdbus|qdbus-qt6|dbus-send|null",
  "reason": "Açıklama"
}
```

### Notification History Persistence

**Storage:** `~/.local/share/linux-status-dashboard/notifications.jsonl` (JSONL)
**Max records:** 500
**Corrupt lines:** Sessizce atlanır
**Survives restart:** Dosya disk'te persist edilir, sunucu başlangıcında `load_notification_history_from_disk()` ile yüklenir

### Notification Model

| Alan | Tip | Açıklama |
|---|---|---|
| `id` | string | UUID |
| `alertId` | string | Kaynak alert ID |
| `dedupeKey` | string | Deduplication anahtarı |
| `category` | string | `cpu`, `memory`, `disk`, `gpu`, `fan`, `service`, `host`, `system` |
| `severity` | string | `info`, `warning`, `critical` |
| `title` | string | Başlık (200 karakter) |
| `message` | string | Mesaj (500 karakter) |
| `channel` | string | `dashboard`, `desktop` |
| `status` | string | `queued`, `sent`, `suppressed`, `failed`, `dismissed`, `snoozed` |
| `createdAt` | int | Oluşturulma zamanı |
| `sentAt` | int/null | Gönderilme zamanı |
| `lastSeenAt` | int/null | Son görülme/aksiyon zamanı |
| `suppressedReason` | string/null | Bastırma nedeni |
| `cooldownUntil` | int | Cooldown bitiş zamanı |
| `metadata` | object | Ek bilgiler (source, value, threshold, unit) |

### Notification Dispatcher

Alert-based notification dispatch mantığı:

1. **Severity filter:** Bildirim, channel'ın `minSeverity` eşiğinin altındaysa suppress
2. **Category filter:** Kategori devre dışıysa suppress
3. **Quiet hours:** Aktifse suppress
4. **Cooldown/dedupe:** Aynı `dedupeKey` içinde `cooldownSeconds` varsa suppress
5. **Desktop provider:** Kullanılamıyorsa `failed` statüsü (backend çökmez)
6. **Title/message clamping:** Title max 200, message max 500 karakter

**Desteklenen desktop notification provider'ları:**
| Provider | Komut |
|---|---|
| notify-send | `notify-send --urgency <level> --app-name "Linux Status Dashboard" <title> <message>` |
| kdialog | `kdialog --title "Linux Status Dashboard" --passivepopup <message> 10` |
| qdbus / qdbus-qt6 | DBus Notifications API |
| dbus-send | DBus Notifications API |

**Provider keşif sırası:** `notify-send` → `kdialog` → `qdbus` → `qdbus-qt6` → `dbus-send`

### Notification Actions & Alert Response State

| Action | Etki | Audit kaydı |
|---|---|---|
| `dismiss` | `status` → `dismissed`, `lastSeenAt` güncellenir | `notification_action` |
| `snooze` | `status` → `snoozed`, `cooldownUntil` güncellenir | `notification_action` |
| `mark_read` | `status` → `dismissed` (eğer dismiss/snooze değilse), `lastSeenAt` güncellenir | `notification_action` |

### GET /api/snapshot (Phase 5 additions)

Mevcut snapshot response'una aşağıdaki alanlar eklenmiştir:

| Field | Açıklama |
|---|---|
| `notificationSummary` | `{total, active, sent, suppressed, failed, dismissed, snoozed}` |
| `notificationCapabilitySummary` | `{desktopNotifications: {available, status, provider, reason}}` |
| `quietHoursSummary` | `{enabled, start, end}` |

### Desktop Provider Fallback

1. `desktop.command = "auto"`: Sırasıyla `notify-send`, `kdialog`, `qdbus`, `qdbus-qt6`, `dbus-send` dener
2. `desktop.command = "disabled"`: Desktop bildirimleri tamamen devre dışı
3. `desktop.command = "notify-send"`: Yalnızca `notify-send` kullanılır
4. Eğer seçilen/provider bulunamazsa: `status = "unavailable"`, `reason` açıklamasıyla birlikte

### Security Boundaries (Phase 5)

| Sınır | Mekanizma | Endpoint'ler |
|---|---|---|
| Loopback-only writes | `is_local_client()` | `POST /api/notifications/action`, `POST /api/notifications/test` |
| No shell injection | Safe arg list (`run_process()`), `shell=True` yok | Tüm desktop notify provider'ları |
| Desktop notification default off | `desktop.enabled = False` (varsayılan) | Config |
| No process kill/restart/cleanup | Notification action'ları yalnızca bildirim state'i değiştirir | `POST /api/notifications/action` |
| Title/message length clamp | Title max 120 (test) / 200 (dispatch), message max 500 | Tüm notification dispatch'leri |
| Unknown action safe error | `handle_notification_action` bilinmeyen action'ları reddeder | `POST /api/notifications/action` |
| Unknown notificationId safe error | `handle_notification_action` bulunamayan ID'ler için safe error | `POST /api/notifications/action` |

### Dashboard Notification Center

Web dashboard'da `notification_center` paneli:
- Policy summary (enabled/disabled badge, desktop/dashboard channel, cooldown, categories)
- Desktop capability (provider detect, status badge)
- Notification counts (total, sent, suppressed, failed, dismissed, snoozed)
- Quiet hours & cooldown info
- Test notification controls (title, message, severity, channel, send button)
- Recent notification list with dismiss/snooze action buttons
- Graceful fallback on fetch error

### Frontend Consumers (Phase 5)

| Endpoint | Consumer Fonksiyon | Kullanım |
|---|---|---|
| `GET /api/notifications?limit=50` | `renderNotificationCenter(data)` | Paralel fetch (5sn) |
| `POST /api/notifications/action` | `performNotificationAction(id, action, duration)` | Dismiss/snooze butonları |
| `POST /api/notifications/test` | Test notification butonu | Kullanıcı testi |

### Files Changed (Phase 5)

| Dosya | Değişiklik |
|---|---|
| `backend/constants.py` | Yeni sabitler: `NOTIFICATIONS_LOG_PATH`, `NOTIFICATION_MAX_RECORDS`, `NOTIFICATION_COOLDOWN_DEFAULT`, `DEFAULT_NOTIFICATION_CONFIG`, notification severity/status/channel/category sabitleri. Yeni kart ID `notification_center` eklendi. |
| `backend/config.py` | `sanitize_config()` fonksiyonuna notification config sanitization eklendi (enabled/disabled, desktop/dashboard channel, minSeverity, cooldown, quietHours, categories). |
| `backend/automation.py` | Yeni fonksiyonlar: `load_notification_history_from_disk()`, `_write_notification_record()`, `_rewrite_notification_history()`, `detect_desktop_notification_provider()`, `_is_in_quiet_hours()`, `_should_suppress_notification()`, `dispatch_notification()`, `_send_desktop_notification()`, `handle_notification_action()`, `build_notification_payload()`, `build_notification_summary()`. |
| `backend/server.py` | Yeni API endpoint'leri: `GET /api/notifications`, `POST /api/notifications/action`, `POST /api/notifications/test`. `build_capability_matrix()` fonksiyonuna `desktopNotifications` yeteneği eklendi. `build_snapshot_payload()` snapshot'ına `notificationSummary`, `notificationCapabilitySummary`, `quietHoursSummary` alanları eklendi. `main()` fonksiyonuna `load_notification_history_from_disk()` çağrısı eklendi. |
| `static/index.html` | Yeni panel: `notification_center`. Yeni kart toggle: `notification_center`. |
| `static/app.js` | Yeni fonksiyonlar: `renderNotificationCenter()`, `performNotificationAction()`, `loadNotifications()`. Yeni event handler: test bildirimi butonu. Refresh döngüsüne notification fetch eklendi. |
| `tests/test_monitoring_wave.py` | 36 yeni test. |
| `docs/api-contract.md` | **GÜNCELLENDİ** — Phase 5 eklemeleri. |
| `README.md` | **GÜNCELLENDİ** — Phase 5 bilgisi eklendi. |
| `docs/system-overview.md` | **GÜNCELLENDİ** — Phase 5 bilgisi eklendi. |

### Test Coverage (Phase 5)

36 yeni test:

| Test | Açıklama |
|---|---|
| `test_notification_config_sanitize_old_config` | Eski config'de notifications anahtarı yoksa varsayılanlar |
| `test_notification_config_desktop_disabled_default` | Desktop varsayılan disabled |
| `test_notification_config_invalid_severity_fallback` | Geçersiz minSeverity → varsayılana düşer |
| `test_notification_config_quiet_hours_invalid_fallback` | Geçersiz quiet hours formatı → varsayılana düşer |
| `test_notification_config_category_defaults` | Tüm kategoriler varsayılan True |
| `test_notification_capability_notify_send_available` | notify-send varsa available |
| `test_notification_capability_no_provider_unavailable` | Provider yoksa unavailable |
| `test_notification_capability_shape` | Response shape |
| `test_notification_history_write_and_read` | JSONL yazma/okuma |
| `test_notification_history_corrupt_line_skipped` | Bozuk satır atlanır |
| `test_notification_history_max_limit` | Max kayıt sınırı |
| `test_notification_cooldown_suppression` | Aynı dedupeKey cooldown'da suppress |
| `test_notification_dispatcher_severity_filter` | Severity filtresi |
| `test_notification_dispatcher_quiet_hours_suppression` | Quiet hours suppression |
| `test_notification_dispatcher_desktop_disabled_suppression` | Desktop disabled suppression |
| `test_notification_dispatcher_desktop_failure_graceful` | Desktop failure graceful |
| `test_notification_dispatcher_injection_safe_title_message` | Shell injection güvenliği |
| `test_build_notification_payload_summary_shape` | Payload shape |
| `test_build_notification_payload_status_filter` | Status filtresi |
| `test_build_notification_payload_severity_filter` | Severity filtresi |
| `test_build_notification_payload_limit_fallback` | Limit clamping |
| `test_build_notification_payload_empty_graceful` | Boş history graceful |
| `test_handle_notification_action_localhost_guard` | Bilinmeyen ID safe error |
| `test_handle_notification_action_dismiss` | Dismiss action |
| `test_handle_notification_action_snooze_duration_clamp` | Snooze duration clamp |
| `test_handle_notification_action_mark_read` | mark_read action |
| `test_handle_notification_action_unknown_action_safe` | Bilinmeyen action safe error |
| `test_handle_notification_action_unknown_id_safe` | Bilinmeyen ID safe error |
| `test_handle_notification_action_unknown_audit_written` | Audit kaydı yazılır |
| `test_handle_notification_test_dashboard` | Dashboard test bildirimi |
| `test_notification_test_title_message_clamp` | Title/message clamp |
| `test_notification_audit_entry_written` | Audit entry yazılır |
| `test_handle_notification_action_snooze_seconds_clamp_min` | Minimum snooze |
| `test_notification_summary_shape` | build_notification_summary shape |
| `test_build_notification_payload_items_sorted` | Items sorted descending |
| `test_notification_history_restart_persistence` | Restart persistence |

### Known Uncertainties (Phase 5)

1. **Desktop notification varsayılan olarak disabled:** Kullanıcının açıkça enable etmesi gerekir (`config.notifications.desktop.enabled = true`).
2. **Desktop notification provider keşfi:** `PATH` bazlıdır. KDE oturumunda `qdbus-qt6`, GNOME'da `notify-send` tercih edilir.
3. **Notification history dosyası:** `notifications.jsonl` dosyası `NOTIFICATION_MAX_RECORDS` (500) ile sınırlıdır. Eski kayıtlar otomatik temizlenir.
4. **Cooldown/dedupe:** Aynı `dedupeKey` için cooldown süresi boyunca yeni bildirim gönderilmez. Süre sonunda tekrar gönderilebilir.
5. **Quiet hours:** Sadece bildirim gönderimini engeller, bildirim kaydı tutulmaya devam eder (suppressed statüsüyle).
6. **Alert response state:** Dismiss/snooze notification state'i değiştirir, alert state'ini değiştirmez. Alert ayrı bir mekanizmadır.
7. **Dashboard notification cooldown:** Dashboard channel'ı için cooldown uygulanmaz (her refresh'te gösterilir), ancak aynı dedupeKey'in notification history'de tekrarlanması engellenir.
8. **Process/service action:** Notification action'ları yalnızca bildirim state'ini değiştirir. Process/service action'ları ayrı endpoint'lerdedir.

## PHASE 6 — WIDGET SYNC & COMPACT STATUS CENTER

### Yeni endpoint tüketimi

| Endpoint | Tüketici | Açıklama |
|---|---|---|
| `GET /api/metrics` (mevcut) | Widget health score (`health.score`), alert badge (`phase2Alerts`) | Widget zaten kullanıyor |
| `GET /api/notifications?limit=20` (mevcut) | Widget notification badge | Widget tarafından yeni tüketiliyor |

**Widget tüketimi için yeni field'lar (mevcut endpoint'lerden):**
- `metrics.health.score` → Health score 0-100
- `metrics.health.status` → `excellent`, `good`, `warning`, `critical`
- `metrics.health.summary` → Kısa sağlık özeti
- `metrics.phase2Alerts` → Aktif alert listesi
- `notifications.summary.total/failed/suppressed` → Bildirim özeti
- `notifications.policy.enabled` → Bildirim politikası durumu

### Widget Config Contract (Phase 6 eklemeleri)

Yeni widget config anahtarları (`config.widget`):

| Alan | Tip | Varsayılan | Açıklama |
|---|---|---|---|
| `showHealthScore` | bool | true | Health score 0-100 göstergesini göster |
| `showAlertBadge` | bool | true | Aktif alert sayısı rozetini göster |
| `showNotificationBadge` | bool | true | Bildirim sayısı rozetini göster |
| `showBackendStatus` | bool | true | Backend online/offline durumunu göster |

Eski config'lerde bu alanlar yoksa `sanitize_config()` varsayılan `true` değerini atar.

### QML Widget Özellikleri (Phase 6)

- **Health Score**: Compact modda chip, expanded modda detaylı kart (skor, status, özet)
- **Alert Badge**: Compact modda chip, expanded modda alert sayıları ve en kritik başlık
- **Notification Badge**: Compact modda chip, expanded modda bildirim özeti (total, failed, suppressed)
- **Backend Durumu**: Backend online/offline/degraded göstergesi, son refresh zamanı
- **Open Dashboard**: `Qt.openUrlExternally("http://127.0.0.1:3580")` ile güvenli açma
- Backend offline → fan kontrolleri otomatik devre dışı
- Tüm badge'ler widget config'den kapatılabilir

### Test Coverage (Phase 6)

12 yeni test:

| Test | Açıklama |
|---|---|
| `test_sanitize_config_widget_show_health_score_default_true` | Eski config showHealthScore default true |
| `test_sanitize_config_widget_show_alert_badge_default_true` | Eski config showAlertBadge default true |
| `test_sanitize_config_widget_show_notification_badge_default_true` | Eski config showNotificationBadge default true |
| `test_sanitize_config_widget_show_backend_status_default_true` | Eski config showBackendStatus default true |
| `test_sanitize_config_widget_show_flags_explicit_false_respected` | Explicit false değerleri korunur |
| `test_sanitize_config_widget_show_flags_invalid_values_fallback` | Non-bool değerler bool'a dönüşür |
| `test_sanitize_config_widget_show_flags_old_config_backward_compatible` | Eski config show* olmadan çalışır |
| `test_widget_config_old_config_persisted_show_flags` | Legacy config disk'ten varsayılanlarla yüklenir |
| `test_metrics_payload_includes_health_and_phase2_alerts` | collect_metrics health + phase2Alerts içerir |
| `test_collect_metrics_health_phase2_alerts_contract` | Health/phase2Alerts shape widget için uygun |
| `test_build_notification_payload_summary_includes_widget_fields` | Notification payload widget field'larını içerir |
| `test_notification_payload_empty_graceful_widget_contract` | Boş notification history widget için uygun |

### Files Changed (Phase 6)

| Dosya | Değişiklik |
|---|---|
| `backend/constants.py` | Yeni widget config alanları: `showHealthScore`, `showAlertBadge`, `showNotificationBadge`, `showBackendStatus` |
| `backend/config.py` | `sanitize_config()` widget bölümünde yeni boolean alanların normalizasyonu |
| `plasmoid/.../contents/ui/main.qml` | Health score, alert badge, notification badge, backend durumu, open dashboard, layout polish |
| `tests/test_monitoring_wave.py` | 12 yeni test (Phase 6 widget config, contract, notification) |
| `docs/api-contract.md` | **GÜNCELLENDİ** — Phase 6 eklemeleri |
| `README.md` | **GÜNCELLENDİ** — Phase 6 bilgisi |
| `docs/system-overview.md` | **GÜNCELLENDİ** — Phase 6 bilgisi |

### Known Uncertainties (Phase 6)

1. **Notification polling:** Widget 15 saniyede bir `/api/notifications?limit=20` sorgular. Backend offline ise hata sessizce işlenir.
2. **QML syntax validation:** Sistemde `qmllint` veya `qmlformat` bulunmadığı için QML manuel olarak incelenmiştir. Çalışma zamanı hataları KDE Plasma oturumunda görülebilir.
3. **Widget config show* flag'leri:** Yalnızca QML görünürlüğünü kontrol eder. Backend tarafında bu alanların widget dışında bir etkisi yoktur.
4. **Backend offline tespiti:** Widget, `XMLHttpRequest` hata durumuna göre backend online/offline kararı verir. İlk başarılı istekten önce `isBackendOnline = false`'dur.
5. **Open Dashboard:** `Qt.openUrlExternally` yalnızca KDE Plasma gibi Qt tabanlı ortamlarda çalışır.

## PHASE 7 — CONFIG UI EXPANSION & SETTINGS CONTROL CENTER

### GET /api/config (Phase 7 additions)

Existing response unchanged. New config fields added:

**config.widget visibility flags** (Phase 6, now managed in Settings UI):
| Alan | Tip | Varsayılan | Açıklama |
|---|---|---|---|
| `showHealthScore` | bool | true | Widget health score göstergesi |
| `showAlertBadge` | bool | true | Widget alert badge |
| `showNotificationBadge` | bool | true | Widget notification badge |
| `showBackendStatus` | bool | true | Widget backend durumu |

**config.automation.ui** (Phase 7):
| Alan | Tip | Varsayılan | Açıklama |
|---|---|---|---|
| `showSuggestions` | bool | true | Automation suggestions UI'da göster |
| `showRecentHistory` | bool | true | Automation recent history UI'da göster |

### POST /api/config (Phase 7 additions)

Response now includes optional `changed` field:
```json
{
  "ok": true,
  "message": "Configuration saved.",
  "changed": ["widget", "notifications", "audit"],
  "config": { /* sanitize edilmiş tam config */ }
}
```

| Field | Tip | Açıklama |
|---|---|---|
| `changed` | string[] | (isteğe bağlı) Değiştirilen üst seviye config section'ları |

### config.dashboard Contract (Phase 7 additions)

Yeni kart ID'si:

| Kart ID | Açıklama |
|---|---|
| `settings_control_center` | Settings Control Center paneli |

### config.automation Contract (Phase 7 additions)

```json
{
  "ui": {
    "showSuggestions": true,
    "showRecentHistory": true
  },
  "fanCurveSelfHeal": { ... },
  "diskSpaceAlert": { ... }
}
```

### Frontend Consumers (Phase 7)

| Endpoint | Consumer Fonksiyon | Kullanım |
|---|---|---|
| `GET /api/config` | `renderSettingsControlCenter(config, meta)` | Settings panel render |
| `POST /api/config` | Settings CC Save button / `saveSettings()` | Config güncelleme |

### Settings Control Center Panel

Web dashboard'da `settings_control_center` paneli (Controls workspace):
- **Widget Visibility Settings**: showHealthScore, showAlertBadge, showNotificationBadge, showBackendStatus toggles
- **Notification Policy Settings**: enabled, desktop/dashboard channel, command, minSeverity, cooldown, quietHours, categories
- **Audit Rotation Policy Settings**: enabled, mode (suggested/manual/automatic), maxBytes, maxEntries, keepArchives — automatic mode warning
- **Automation Preferences**: showSuggestions, showRecentHistory toggles
- **Dashboard Card Visibility Manager**: Enable All / Disable All / Reset Defaults buttons
- **Config Status**: config path, data path, config version display
- **Save / Reload Config** action buttons with feedback

### New Config Sections (Phase 7)

**config.notifications** (Phase 5, now editable from UI):
| Alan | Tip | Varsayılan | Açıklama |
|---|---|---|---|
| `enabled` | bool | false | Bildirim sistemi etkin mi? |
| `desktop.enabled` | bool | false | Desktop bildirimleri etkin mi? |
| `desktop.command` | string | "auto" | Desktop bildirim komutu |
| `desktop.minSeverity` | string | "critical" | Minimum severity (desktop) |
| `dashboard.enabled` | bool | true | Dashboard bildirimleri etkin mi? |
| `dashboard.minSeverity` | string | "warning" | Minimum severity (dashboard) |
| `cooldownSeconds` | int | 900 | Cooldown süresi |
| `quietHours.enabled` | bool | false | Sessiz saatler etkin mi? |
| `quietHours.start` | string | "23:00" | Başlangıç saati |
| `quietHours.end` | string | "07:00" | Bitiş saati |
| `categories.*` | bool | true | Kategori bazında bildirim |

**config.audit.rotation** (Phase 4, now editable from UI):
| Alan | Tip | Varsayılan | Açıklama |
|---|---|---|---|
| `enabled` | bool | false | Rotasyon etkin mi? |
| `mode` | string | "suggested" | suggested / manual / automatic |
| `maxBytes` | int | 10485760 | Maksimum byte |
| `maxEntries` | int | 5000 | Maksimum entry |
| `keepArchives` | int | 5 | Saklanacak arşiv sayısı |

### Security Boundaries (Phase 7)

| Sınır | Mekanizma | Açıklama |
|---|---|---|
| Loopback-only writes | `is_local_client()` | POST /api/config zaten localhost-only |
| Config sanitization | `sanitize_config()` | Tüm input değerleri normalize edilir |
| Invalid values fallback | clamp/bool/str normalize | Geçersiz değerler güvenli varsayılana düşer |
| No process kill/restart/cleanup | Yeni action endpoint'i yok | Phase 7 yalnızca config UI ekler, yeni endpoint eklemez |
| Automatic audit rotation risk | UI uyarı | Automatic mode seçildiğinde kırmızı uyarı gösterilir |

### Files Changed (Phase 7)

| Dosya | Değişiklik |
|---|---|
| `backend/constants.py` | Yeni kart ID `settings_control_center`, yeni `automation.ui` config defaults |
| `backend/config.py` | `sanitize_config()` içinde `automation.ui` normalizasyonu |
| `backend/server.py` | POST /api/config yanıtına `changed` alanı eklendi |
| `static/index.html` | Yeni panel: `settings_control_center` — tüm settings seksiyonları |
| `static/app.js` | Yeni render fonksiyonu: `renderSettingsControlCenter()`. Yeni helper'lar: getWidgetVisibilityFromUI, getNotificationPolicyFromUI, getAuditRotationFromUI, getAutomationUIPrefsFromUI. Event handlers: save/reload/enable-all/disable-all/reset-defaults. saveSettings() genişletildi. |
| `static/styles.css` | Yeni stiller: `.settings-policy-grid`, `.settings-policy-details`, `.warn-text` |
| `tests/test_monitoring_wave.py` | 21 yeni test (Phase 7) |
| `docs/api-contract.md` | **GÜNCELLENDİ** — Phase 7 eklemeleri |
| `README.md` | **GÜNCELLENDİ** — Phase 7 bilgisi |
| `docs/system-overview.md` | **GÜNCELLENDİ** — Phase 7 bilgisi |

### Test Coverage (Phase 7)

21 yeni test:

| Test | Açıklama |
|---|---|
| `test_sanitize_config_widget_explicit_false_preserved` | Widget show* explicit false korunur |
| `test_sanitize_config_notification_old_config_no_notifications` | Eski config notifications varsayılanları |
| `test_sanitize_config_audit_rotation_old_config_no_audit` | Eski config audit varsayılanları |
| `test_sanitize_config_dashboard_cards_sanitize_settings_control_center` | settings_control_center kart ID tanınır |
| `test_sanitize_config_dashboard_cards_sanitized_unknown_dropped` | Bilinmeyen kart ID'leri düşer |
| `test_sanitize_config_invalid_values_fallback` | Geçersiz değerler güvenli varsayılana düşer |
| `test_sanitize_config_automation_ui_defaults` | automation.ui varsayılan True |
| `test_sanitize_config_automation_ui_explicit_false` | automation.ui explicit False |
| `test_load_config_old_config_defaults_applied` | Eski config disk'ten varsayılanlarla yüklenir |
| `test_save_config_widget_visibility_update` | Widget visibility güncellenir |
| `test_save_config_notification_policy_update` | Notification policy güncellenir |
| `test_save_config_audit_rotation_update` | Audit rotation güncellenir |
| `test_save_config_invalid_config_safe` | Geçersiz config crash yapmaz |
| `test_save_config_unknown_keys_safe` | Bilinmeyen key'ler crash yapmaz |
| `test_sanitize_config_settings_control_center_in_dashboard_cards` | settings_control_center kartı dahildir |
| `test_sanitize_config_dashboard_card_toggle_update_preserved` | Dashboard kart toggle güncellemesi korunur |
| `test_sanitize_config_dashboard_card_sanitized_drops_unknown` | Dashboard kart sanitize bilinmeyeni düşürür |
| `test_sanitize_config_dashboard_card_empty_fallback` | Boş kart listesi varsayılana düşer |
| `test_post_config_response_enhanced_with_changed_sections` | POST /api/config changed alanı |
| `test_post_config_response_changed_multiple_sections` | Multiple changed section |
| `test_sanitize_config_audit_rotation_automatic_mode_accepted` | automatic mode kabul edilir |

### Known Uncertainties (Phase 7)

1. **Settings Control Center UI**: Yalnızca web dashboard'da bulunur. Widget (QML) için ayrı bir settings UI eklenmemiştir.
2. **Config validation feedback**: `changed` alanı top-level section bazlıdır. Hangi alt alanların değiştiği bildirilmez.
3. **Dashboard Card Visibility Manager**: `settings_control_center` panelindeki kart toggles, mevcut dashboard-card-toggles elementini yansıtır. İkisi arasında otomatik senkronizasyon yoktur (her ikisi de backend config'den okur).
4. **Audit rotation automatic mode**: UI uyarı gösterir ancak backend'de automatic mod henüz otomatik rotasyon zamanlayıcısı içermez. Kullanıcının manuel veya `automation/action` endpoint'i ile çalıştırması gerekir.
5. **Desktop notifications default off**: Desktop notifications varsayılan olarak disabled kalır. Kullanıcı Settings Control Center'dan enable etmelidir.

## DOSYA YAPISI ÖZETİ

| Dosya | Sonuç |
|---|---|
| `docs/api-contract.md` | **GÜNCELLENDİ** — Phase 5 + Phase 6 + Phase 7 + Phase 8 eklemeleri |
| `README.md` | **GÜNCELLENDİ** — Phase 8 bilgisi |
| `docs/system-overview.md` | **GÜNCELLENDİ** — Phase 8 bilgisi |

---

## PHASE 8 — PERFORMANCE & HISTORY DASHBOARD

### GET /api/storage-status (Phase 8)

**Amaç:** JSONL storage dosyalarının özetini döndürür. 6 storage türü için metadata: metric history, alert history, notification history, automation history, audit log, audit archives.

**Request:** —

**Response (200 OK):**
```json
{
  "generatedAt": 1717000000,
  "summary": {"totalStores": 6, "totalEntries": 1500, "warnings": 1, "critical": 0},
  "items": [
    {"id": "history", "label": "Metric History", "path": "...", "exists": true, "approxBytes": 102400, "entries": 500, "maxEntries": 720, "sizeWarning": null, "retentionPolicy": "last 3600s or 720 samples", "oldestEntryAt": 1717000000, "newestEntryAt": 1717003600}
  ]
}
```

### GET /api/export/history (Phase 8)

**Amaç:** Seçilen tip ve formatta history verisini dışa aktarır.

**Query:** `type=metrics|alerts|notifications|automation|audit|events`, `format=json` (default), `limit=500` (max 5000)

**Response (200 OK):** `{"ok": true, "generatedAt": ..., "type": "...", "format": "json", "summary": {"total": N, "limit": N}, "items": [...]}`

**Hata (400):** `{"ok": false, "message": "Invalid export type/format"}`

**Güvenlik:** Audit export payload'ları özetlenir/truncate edilir. Ham komut çıktısı döndürülmez.

### GET /api/audit-log/search (Phase 8 performance metadata)

Response'a `performance` alanı eklendi:
```json
{
  "performance": {
    "scannedApproxLines": 150,
    "scanLimit": 2000,
    "truncatedDueToScanLimit": false,
    "sizeWarning": null
  }
}
```

### GET /api/events (Phase 8 performance metadata)

Response'a `performance` alanı eklendi:
```json
{
  "performance": {
    "sourcesReturned": {"alert_history": 5, "audit_log": 8, "runtime_alerts": 2},
    "scanLimited": false
  }
}
```

### GET /api/snapshot (Phase 8 additions)

Response'a `storageSummary` alanı eklendi (özet, raw dump yok):
```json
{
  "storageSummary": {"totalStores": 6, "totalEntries": 1500, "warnings": 1, "critical": 0}
}
```

### config.dashboard (Phase 8 additions)

| Kart ID | Açıklama |
|---|---|
| `history_management` | History Management & Export Center panel |

### Security Note: Storage Status Path Sanitization

`GET /api/storage-status` tüm dosya yollarını `~/.local/share/...` formatında döndürür. Mutlak `/home/kullanici/...` yolları döndürülmez. Bu, kullanıcı gizliliği ve güvenlik denetimi gereğidir.

### config.history (Phase 8)

```json
{
  "history": {
    "metrics": {
      "maxSamples": 720,
      "retentionSeconds": 3600,
      "sizeWarningBytes": 5242880
    }
  }
}
```

Ayrıca `alerts` config'ine `maxRecords` (10–10000) ve `resolvedRetentionDays` (1–365), `notifications` ve `automation` config'lerine `maxRecords` (10–10000) eklendi.

Bu alanlar History Management paneli içindeki **History Retention Settings** bölümünden düzenlenebilir ve `POST /api/config` ile kaydedilir.

### inspect_config_state (Phase 8 enhancements)

Yeni alanlar: `configPath`, `dataPath`, `storageStatusSummary`, `historyConfigSummary`, `lastChangedSections`, `defaultsNote`.

### Settings UI Cleanup (Phase 8)

Dashboard card toggles (`#dashboard-card-toggles`) ve Settings Control Center (`#settings-cc-dashboard-cards`) arasında çift yönlü senkronizasyon:
- CC toggle değişince → dashboard toggles güncellenir
- Dashboard toggle değişince → CC toggle güncellenir
- Enable All / Disable All / Reset Defaults her iki listeyi de günceller
- Config kaydı sonrası backend'den normalize edilmiş durum alınır

### Frontend Consumers (Phase 8)

| Endpoint | Consumer Fonksiyon | Kullanım |
|---|---|---|
| `GET /api/storage-status` | `renderHistoryManagement(data)` | Paralel fetch (5sn) |
| `GET /api/export/history` | Export button handler | Kullanıcı export aksiyonu |

### Files Changed (Phase 8)

| Dosya | Değişiklik |
|---|---|
| `backend/constants.py` | Yeni kart ID `history_management`; yeni config alanları `history.metrics.*`, `alerts.maxRecords/resolvedRetentionDays`, `notifications.maxRecords`, `automation.maxRecords` |
| `backend/config.py` | `sanitize_config()` içinde history/alert/notification/automation config normalizasyonu |
| `backend/server.py` | Yeni endpoint'ler: `GET /api/storage-status`, `GET /api/export/history`. Yeni fonksiyonlar: `_jsonl_storage_summary()`, `build_storage_status_payload()`, `build_history_export_payload()`. `inspect_config_state()` genişletildi. `build_snapshot_payload()` içine `storageSummary` eklendi. |
| `backend/automation.py` | `build_audit_search_payload()`: performance metadata eklendi. `build_events_payload()`: sourcesReturned/scanLimited eklendi. Duplicate strip temizlendi. |
| `static/index.html` | Yeni panel: `history_management` (storage status + history retention controls + export center). Yeni kart toggle: `history_management`. |
| `static/app.js` | Yeni fonksiyonlar: `renderHistoryManagement()`, `renderHistoryManagementFallback()`, `renderHistoryRetentionSettings()`. Export button/download handler. Settings UI sync helpers (`syncCardTogglesFromCC()` bidir.). History retention save handler. `loadMetrics()` döngüsüne storage-status fetch eklendi. |
| `tests/test_monitoring_wave.py` | 28 yeni test (Phase 8). Path sanitization assertionları eklendi. Snapshot testi sağlamlaştırıldı. |
| `docs/api-contract.md` | **GÜNCELLENDİ** |
| `README.md` | **GÜNCELLENDİ** |
| `docs/system-overview.md` | **GÜNCELLENDİ** |
| `PHASE_8_PERFORMANCE_HISTORY_DASHBOARD_REPORT.md` | **YENİ** |

### Test Coverage (Phase 8)

28 yeni test:

| Test | Açıklama |
|---|---|
| `test_history_config_sanitize_old_config_backward_compatible` | Eski config history varsayılanları |
| `test_history_config_sanitize_invalid_clamps` | Geçersiz değerler clamp |
| `test_history_config_sanitize_valid_preservation` | Geçerli değerler korunur |
| `test_history_config_alerts_extensions` | Alert config extension |
| `test_history_config_alerts_extensions_invalid_clamp` | Invalid alert clamp |
| `test_history_config_notifications_extensions` | Notification config extension |
| `test_history_config_automation_extensions` | Automation config extension |
| `test_storage_status_missing_files` | Eksik dosya graceful |
| `test_storage_status_with_existing_jsonl` | Mevcut JSONL okuma |
| `test_storage_status_corrupt_lines` | Bozuk satır graceful |
| `test_storage_status_summary_totals` | Summary totals |
| `test_export_endpoint_metrics` | Export metrics |
| `test_export_endpoint_alerts` | Export alerts |
| `test_export_endpoint_audit_summarized` | Export audit summarized |
| `test_export_endpoint_invalid_type` | Invalid type error |
| `test_export_endpoint_invalid_format` | Invalid format error |
| `test_export_endpoint_limit_clamp` | Limit clamp |
| `test_audit_search_performance_metadata` | Audit search perf metadata |
| `test_audit_search_filters_still_work` | Audit search filters + perf |
| `test_events_performance_metadata` | Events perf metadata |
| `test_events_limit_fallback` | Events limit fallback |
| `test_snapshot_storage_summary_shape` | Snapshot storageSummary |
| `test_snapshot_storage_summary_no_raw_dump` | No raw dump |
| `test_inspect_config_state_enhanced` | Config state enhanced |
| `test_inspect_config_state_without_file` | Config state no file |
| `test_settings_ui_card_id_history_management_present` | history_management kart ID |
| `test_frontend_selectors_history_management_exist` | Frontend selector check |
| `test_frontend_selectors_storage_status_exist` | Frontend JS selector check |

### GET /api/health-timeline (Phase 10)

**Amaç:** Health timeline kayıtlarını döndürür. Sistem sağlık skoru geçmişini okumak için kullanılır. Read-only endpoint.

**Request (GET):**
| Parametre | Tip | Varsayılan | Açıklama |
|:---|---|---|---|
| `limit` | int | 100 | Döndürülecek maksimum kayıt sayısı (max 1000) |
| `status` | string | - | Filtre: `good`, `warning`, `critical`. Yoksa tümü döner |

**Response (200 OK):**
```json
{
  "generatedAt": 1717000000,
  "summary": {
    "total": 50,
    "returned": 50,
    "critical": 2,
    "warning": 5,
    "good": 43
  },
  "retention": {
    "maxRecords": 1000,
    "storagePath": "~/.local/share/linux-status-dashboard/health-timeline.jsonl"
  },
  "items": [
    {
      "timestamp": 1717000000,
      "score": 85,
      "status": "good",
      "activeAlerts": 1,
      "criticalAlerts": 0,
      "warningAlerts": 1,
      "storageWarnings": 0,
      "notificationFailures": 0,
      "slowCollectors": [],
      "failedCollectors": [],
      "summary": "System metrics are within normal local bounds."
    }
  ]
}
```

**Güvenlik:** Read-only, localhost-only. Hassas veri içermez. Storage path `~/.local/share/...` formatında sanitize edilir.

---

### collectorPerformance (Phase 10) — /api/metrics

`/api/metrics` yanıtına eklendi. Her metric collector için timing bilgisi içerir:

```json
{
  "generatedAt": 1717000000,
  "totalDurationMs": 45.2,
  "slowCollectorThresholdMs": 2000,
  "collectors": [
    {
      "id": "cpu",
      "label": "CPU",
      "durationMs": 5.1,
      "status": "ok",
      "error": "",
      "cached": false
    },
    {
      "id": "memory",
      "label": "Memory",
      "durationMs": 150.3,
      "status": "slow",
      "error": "",
      "cached": false
    }
  ],
  "slowCollectors": [],
  "failedCollectors": []
}
```

**Status değerleri:** `ok` (normal), `slow` (eşik aşıldı), `failed` (hata), `skipped` (atlandı).

Kollektör ID'leri: `cpu`, `memory`, `disk`, `disk_io`, `network`, `gpu`, `gpu_processes`, `temperatures`, `fans`, `processes`, `top_processes`, `services`, `host_overview`, `ping`, `power`, `alerts`, `automation`, `heartbeats`.

---

### cacheStatus (Phase 10) — /api/metrics

Cache durumu metadata'sı:

```json
{
  "ping": {
    "cached": true,
    "cacheAgeSeconds": 15,
    "cacheTtlSeconds": 30
  },
  "hostOverview": {
    "cached": true,
    "cacheAgeSeconds": 0,
    "cacheTtlSeconds": 60
  }
}
```

---

### config.performance (Phase 10)

```json
{
  "performance": {
    "slowCollectorThresholdMs": 2000,
    "metricsPerformanceEnabled": true
  }
}
```

- `slowCollectorThresholdMs`: 100–30000 arası, varsayılan 2000ms
- `metricsPerformanceEnabled`: true/false

### config.healthTimeline (Phase 10)

```json
{
  "healthTimeline": {
    "enabled": true,
    "maxRecords": 1000
  }
}
```

- `maxRecords`: 10–10000 arası, varsayılan 1000

---

### build_fan_diagnostics (Phase 10)

`build_doctor_permissions()` çıktısına `fanControlDiagnostics` alanı eklendi:

```json
{
  "fanControlDiagnostics": {
    "telemetryReadable": true,
    "writeAllowed": false,
    "lastError": "sudo not available",
    "mode": "manual",
    "profile": "balanced",
    "providerAvailability": {
      "nvidiaSettings": true,
      "nvidiaSmi": true
    },
    "permissionSuggestion": "Ensure sudo -n nvidia-settings works without password.",
    "offlineActionDisabledReason": ""
  }
}
```

---

### Snapshot (Phase 10)

`GET /api/snapshot` yanıtına eklendi:

- `metricPerformanceSummary`: `{totalDurationMs, slowCollectorCount, failedCollectorCount}` (özet, raw dump yok)
- `healthTimelineSummary`: `{totalRecords, criticalRecords, maxRecords}` (özet, items yok)

---

### Frontend Consumers (Phase 10)

| Endpoint | Consumer Fonksiyon | Kullanım |
|---|---|---|
| `GET /api/metrics` (`collectorPerformance`) | `renderMetricPerformance(data)` | Her refresh sonrası |
| `GET /api/health-timeline` | `renderHealthTimeline(data)` | Paralel fetch (5sn) |

### Files Changed (Phase 10)

| File | Change |
|---|---|
| `backend/constants.py` | `HEALTH_TIMELINE_PATH`, `HEALTH_TIMELINE_MAX_RECORDS`, `HEALTH_TIMELINE_DEFAULT_LIMIT`, `HEALTH_TIMELINE_SLOW_COLLECTOR_THRESHOLD_MS`, `DEFAULT_PERFORMANCE_CONFIG`, dashboard cards'a `metric_performance` ve `health_timeline` eklendi |
| `backend/config.py` | `sanitize_config()` içinde `performance` ve `healthTimeline` bölüm validasyonu eklendi |
| `backend/server.py` | `collect_with_timing()`, `build_collector_performance()`, `build_fan_diagnostics()`, health timeline persistence (`_append_health_timeline()`, `_load_health_timeline_from_disk()`, `build_health_timeline_payload()`), `collect_metrics()` içinde timing wrapper, `cacheStatus`, `GET /api/health-timeline` endpoint, snapshot `metricPerformanceSummary`/`healthTimelineSummary` |
| `static/index.html` | `metric_performance` ve `health_timeline` panelleri, gerekli element ID'leri |
| `static/app.js` | `renderMetricPerformance()`, `renderHealthTimeline()`, `loadMetrics()` içinde paralel health-timeline fetch |
| `tests/test_monitoring_wave.py` | 31 yeni test (collectorPerformance, cacheStatus, health timeline, fan diagnostics, snapshot, config, frontend validasyon) |

---

### Known Uncertainties (Phase 10)

1. **Collector timing overhead**: `collect_with_timing` wrapper'ı her collector'ı bir try/except ve time.monotonic() ile sarar. Overhead < 0.1ms'dir, ancak çok hızlı collector'larda (<1ms) okuma gürültüsü olabilir.
2. **Health timeline dedup**: Aynı health durumu birden fazla refresh cycle'ında değişmezse sadece ilk kayıt yazılır. Bu genel gürültüyü azaltır ancak bazı kullanım senaryolarında (ör. sürekli aynı durumda olan sistem) seyrek kayıt oluşabilir.
3. **Fan diagnostics**: `build_fan_diagnostics()` mevcut `fan_control` dict'inden türetilir. Provider availability bilgisi `curveService` ve `fanIds` varlığına göre belirlenir — kesin bir `nvidia-settings` yoklaması yapılmaz.
4. **No /api/metrics-performance endpoint**: Karar: `collectorPerformance` `/api/metrics` içine yerleştirildi. Ayrı bir endpoint eklenmedi çünkü timing verisi zaten ana metriklerle birlikte toplanıyor. Ayrı bir endpoint ek yük ve senkronizasyon sorunu yaratırdı.
5. **Widget/QML untouched**: Phase 10 hiçbir widget/QML dosyasını değiştirmez.
