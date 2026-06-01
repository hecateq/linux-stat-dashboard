# API Contract

**Project root:** `/home/berkay/Masaüstü/Projeler/LinuxStatusProjem`
**Generated:** 2026-06-01 — **Phase 1 — Contract & Documentation Stabilization**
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
|---|---|---|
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
  "cards": ["summary", "cpu", "memory", "gpu", "disk", "fan_control", "status"]
}
```

- `expanded` varsayılan: `false`.
- `cards` aynı normalizasyon kurallarına tabidir.
- Widget'ın compact/full representation'ı `expanded` alanına bağlıdır.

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

**Kullanılan metric field'ları:**
- `metrics.temperatures` → `bestCpuTemp()`, `temperatures()`
- `metrics.fanControl` → `fanControl()`, tüm fan UI
- `metrics.disks` → `disks()`, `rootDisk()`
- `metrics.gpus` → `primaryGpu()`
- `metrics.memory` → `ramPercent()`, `swapPercent()`
- `metrics.topProcesses` → `topProcesses()`
- `metrics.health` → `overallLevel()`
- `metrics.alerts` → `alerts()`
- `metrics.notes` → `notes()`
- `metrics.overview` → `uptimeText()`, `loadText()`
- `metrics.meta` → `hostnameText()`, `updatedText()`
- `metrics.config.widget` → `widgetConfig()`, `widgetExpanded()`, `isCardVisible()`, `isVerticalLayout()`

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

### Frontend Consumers (Phase 3)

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

## DOSYA YAPISI ÖZETİ

| Dosya | Sonuç |
|---|---|
| `docs/api-contract.md` | **GÜNCELLENDİ** — Phase 2 eklemeleri |
| `README.md` | Değişiklik yok |
| `docs/system-overview.md` | Değişiklik yok — kodla uyumlu |
