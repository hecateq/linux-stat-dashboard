# LinuxStatusProjem — A'dan Z'ye Sistem Dokümantasyonu

> **Sürüm:** 1.0.0 (Phase 10)  
> **Varsayılan Adres:** `http://127.0.0.1:3580`  
> **Platform:** Linux (KDE Plasma 6)  
> **Python:** 3.11+ (stdlib only, harici bağımlılık yok)  
> **Son Güncelleme:** 2026-06-11

---

## İçindekiler

1. [Genel Bakış](#1-genel-bakış)
2. [Proje Yapısı](#2-proje-yapısı)
3. [Başlangıç Akışı](#3-başlangıç-akışı)
4. [API Endpoint'leri](#4-api-endpointleri)
5. [Metrik Toplayıcılar](#5-metrik-toplayıcılar)
6. [Yapılandırma Sistemi](#6-yapılandırma-sistemi)
7. [Otomasyon Motoru](#7-otomasyon-motoru)
8. [Web Dashboard](#8-web-dashboard)
9. [Plasma Widget](#9-plasma-widget)
10. [Systemd Servisi](#10-systemd-servisi)
11. [Test Suite](#11-test-suite)
12. [Güvenlik Mekanizmaları](#12-güvenlik-mekanizmaları)
13. [Harici Komutlar](#13-harici-komutlar)
14. [Tasarım Kararları](#14-tasarım-kararları)
15. [Dosya İstatistikleri](#15-dosya-istatistikleri)

---

## 1. Genel Bakış

**LinuxStatusProjem**, yerel Linux masaüstü sistemlerini izlemek için geliştirilmiş, **sıfır harici bağımlılıkla** çalışan bir sistem dashboard'udur. Proje üç ana bileşenden oluşur:

| Bileşen | Teknoloji | Görev |
|---------|-----------|-------|
| **Backend** | Python stdlib (`http.server`, `threading`, `subprocess`) | Metrik toplama, API sunumu, otomasyon motoru |
| **Web Dashboard** | Vanilla HTML/CSS/JS (`static/`) | Tarayıcı üzerinden sistem izleme ve kontrol |
| **Plasma Widget** | QML + Qt (`plasmoid/`) | KDE Plasma 6 masaüstü entegrasyonu |

### 1.1. Temel Özellikler

- CPU sıcaklık (package/core), kullanım (per-core), frekans, governor
- RAM ve Swap kullanımı, per-process swap görünürlüğü
- Disk kullanımı (mount bazlı), SMART sağlık durumu, I/O hızları
- NVIDIA GPU (birincil) ve AMD GPU (rocm-smi/sysfs fallback) telemetrisi
- GPU fan kontrolü (profil bazlı ve manuel slider)
- Ağ arayüzleri bazında rx/tx hızları, ping probu
- Güvenlik duvarı durumu (UFW → firewalld → nft → iptables)
- Dinleyici servisler ve açık bağlantılar
- Docker container canlı istatistikleri
- Geliştirici servis durumu (7 allowlist servis)
- Otomasyon kuralları (fan curve self-heal, disk alanı uyarısı, Z-Score anomali)
- Bildirim motoru (desktop + dashboard kanalları)
- Metrik geçmişi (JSONL persistans), health timeline
- Audit log (JSONL, rotasyon destekli)
- Kalp atışı (heartbeat) sistemi

### 1.2. Mimari Diyagram

```mermaid
graph TD
    subgraph "Kullanıcı Arayüzleri"
        WB["Web Browser<br/>http://127.0.0.1:3580"]
        PW["Plasma 6 Widget<br/>QML"]
    end

    subgraph "Python Backend (127.0.0.1:3580)"
        APP["app.py<br/>Facade Proxy"]
        SRV["server.py<br/>HTTP Server + API Routes"]
        CFG["config.py<br/>Config Yönetimi"]
        CONS["constants.py<br/>Sabitler & Varsayılanlar"]
        UTILS["utils.py<br/>OS Yardımcıları"]
        
        subgraph "Metric Collectors"
            CPU["metrics/cpu.py"]
            MEM["metrics/memory.py"]
            DISK["metrics/disk.py"]
            NET["metrics/network.py"]
            GPU["metrics/gpu.py"]
            AMDGPU["metrics/amd_gpu.py"]
            HOST["metrics/host.py"]
        end
        
        AUTO["automation.py<br/>Kural Motoru & Anomali"]
    end

    subgraph "Sistem Kaynakları"
        PROC["/proc/*<br/>stat, meminfo, cpuinfo"]
        SYSFS["/sys/*<br/>cpufreq, hwmon, drm"]
        SENSORS["sensors -j<br/>lm-sensors"]
        NVIDIA["nvidia-smi<br/>nvidia-settings"]
        SMART["smartctl<br/>SMART Health"]
        DOCKER["docker stats"]
        SYSTEMCTL["systemctl<br/>systemd"]
    end
    
    subgraph "Kalıcı Depolama (XDG)"
        CONFIG["~/.config/linux-status-dashboard/config.json"]
        DATA["~/.local/share/linux-status-dashboard/<br/>history.jsonl, alerts.jsonl,<br/>notifications.jsonl, actions.log,<br/>automation-history.jsonl,<br/>health-timeline.jsonl"]
    end

    WB -->|GET /api/*| SRV
    PW -->|GET /api/metrics| SRV
    SRV --> APP
    APP --> CPU & MEM & DISK & NET & GPU & AMDGPU & HOST
    SRV --> AUTO
    CPU --> PROC & SYSFS & SENSORS
    MEM --> PROC
    DISK -->|df, lsblk, smartctl| SYSFS & SMART
    NET -->|/proc/net/dev, ping| PROC
    GPU --> NVIDIA
    AMDGPU -->|rocm-smi/sysfs| SYSFS
    HOST -->|ss, ip, ufw, docker, systemctl| PROC & SYSTEMCTL & DOCKER
    AUTO -->|okuma/yazma| DATA
    SRV -->|okuma/yazma| DATA
    CFG -->|okuma/yazma| CONFIG
```

---

## 2. Proje Yapısı

```
LinuxStatusProjem/
├── app.py                         # Facade entry point (110 satır)
├── backend/                       # Ana Python paketi
│   ├── __init__.py                 # Paket işaretçisi
│   ├── server.py                   # HTTP sunucu, API route'ları (2.615 satır)
│   ├── utils.py                    # Paylaşılan OS yardımcıları (136 satır)
│   ├── config.py                   # Konfigürasyon yönetimi (474 satır)
│   ├── constants.py                # Tüm sabitler ve varsayılanlar (425 satır)
│   ├── automation.py               # Self-heal & anomali motoru (2.462 satır)
│   └── metrics/                    # Metrik toplayıcı modülleri
│       ├── __init__.py
│       ├── cpu.py                  # CPU & sıcaklık (298 satır)
│       ├── disk.py                 # Depolama SMART/IO (408 satır)
│       ├── gpu.py                  # NVIDIA GPU (480 satır)
│       ├── amd_gpu.py              # AMD GPU fallback (150 satır)
│       ├── memory.py               # RAM & Swap (136 satır)
│       ├── network.py              # Ağ & ping (263 satır)
│       └── host.py                 # Kimlik, güvenlik duvarı, servisler (1.042 satır)
├── static/                         # Web dashboard
│   ├── index.html                  # Dashboard HTML (1.451 satır)
│   ├── app.js                      # Dashboard JS (4.037 satır)
│   └── styles.css                  # Dashboard CSS (1.797 satır)
├── plasmoid/com.berkay.linuxstatuswidget/
│   ├── metadata.json               # Widget metadata
│   └── contents/ui/main.qml        # Widget UI (1.570 satır)
├── systemd/
│   └── linux-status-dashboard.service  # Servis şablonu (14 satır)
├── tests/
│   └── test_monitoring_wave.py     # Test paketi (5.645 satır, ~319 test)
├── docs/
│   ├── system-overview.md          # Mimari doküman
│   └── api-contract.md             # API sözleşmesi (2.997 satır)
├── install-widget.sh               # Kurulum betiği
├── uninstall-widget.sh             # Kaldırma betiği
└── README.md                       # Proje README
```

### 2.1. Modül Sorumlulukları

| Dosya | Sorumluluk | Kritik Fonksiyon/Sınıf |
|-------|-----------|----------------------|
| `app.py` | Entry point, facade proxy, sys.modules re-binding | `FacadeModule`, `main()` |
| `server.py` | HTTP sunucu, tüm GET/POST route'ları, metrik toplama | `DashboardHandler`, `main()`, `collect_metrics()` |
| `config.py` | JSON config okuma/yazma, sanitizasyon, normalizasyon | `load_config()`, `save_config()`, `sanitize_config()` |
| `constants.py` | Tüm sabitler, DEFAULT_CONFIG, allowlist'ler | `DEFAULT_CONFIG`, `SERVICE_ACTION_ALLOWLIST` |
| `utils.py` | Subprocess, dosya okuma, port probing yardımcıları | `run_command()`, `run_process()`, `run_json()` |
| `automation.py` | Kural motoru, anomali tespiti, alert/notification yönetimi | `evaluate_automation_rules()`, `automation_loop()` |
| `cpu.py` | CPU kullanımı, frekans, sıcaklık sensörleri | `collect_cpu_metrics()`, `collect_sensor_metrics()` |
| `disk.py` | Disk kullanımı, I/O hızları, SMART sağlık | `collect_disk_metrics()`, `build_disk_io_metrics()` |
| `gpu.py` | NVIDIA GPU telemetrisi, fan kontrolü | `collect_gpu_metrics()`, `query_nvidia_fan_control()` |
| `amd_gpu.py` | AMD GPU fallback (rocm-smi / sysfs) | `collect_amd_gpu_metrics()` |
| `memory.py` | RAM/Swap kullanımı, process listesi | `collect_memory_metrics()`, `collect_top_processes()` |
| `network.py` | Ağ arayüzleri, ping probu | `collect_network_metrics()`, `build_ping_payload()` |
| `host.py` | Host kimlik, güvenlik duvarı, servisler, Docker | `build_host_overview_payload()`, `collect_watched_ports()` |

---

## 3. Başlangıç Akışı

### 3.1. `app.py` — Facade Pattern

`app.py`, Python modül sistemini kullanarak bir **facade proxy** görevi görür:

1. Tüm backend modüllerini `import` eder
2. `from backend.* import *` ile tüm sembolleri kendi namespace'ine çeker
3. `sys.modules[__name__]`'i `FacadeModule` proxy'si ile değiştirir
4. `FacadeModule.__getattr__()`: Sembolleri backend modüllerinde sırayla arar
5. `FacadeModule.__setattr__()`: Test monkeypatching'ini destekler:
   - `_ping_cache`, `_host_overview_cache` → doğrudan ilgili modüle yansıtır
   - `CONFIG_DIR`, `DATA_DIR`, `CONFIG_PATH`, `AUDIT_LOG_PATH` → tüm modüllere yayar
   - Diğer tüm atamalar → tanımlı olduğu her modülde güncellenir
6. `if __name__ == "__main__": _sys.exit(main())` ile `server.main()`'i çağırır

```python
# Kullanım (herhangi bir dizinden):
python3 app.py
# Veya:
python3 /path/to/LinuxStatusProjem/app.py
```

### 3.2. `server.py:main()` — Startup Sırası

```mermaid
sequenceDiagram
    participant CLI as Kullanıcı
    participant App as app.py
    participant Server as server.py
    participant Disk as XDG Depolama
    participant Auto as automation.py

    CLI->>App: python3 app.py
    App->>Server: main() çağrısı
    Server->>Server: argparse ile --host/--port oku
    Note over Server: Çevre değişkenleri:<br/>DASHBOARD_HOST, DASHBOARD_PORT
    Server->>Server: SafeThreadingHTTPServer oluştur
    alt Port dolu (EADDRINUSE)
        Server->>Server: ss -ltnp ile sahibini bul
        Server-->>CLI: Hata: "Port 3580 kullanımda"
    else Port boş
        Server->>Disk: load_history_from_disk()
        Server->>Disk: load_alert_history_from_disk()
        Server->>Disk: load_notification_history_from_disk()
        Server->>Disk: _load_health_timeline_from_disk()
        Server->>Auto: automation_loop() daemon thread başlat
        Note over Auto: 30 saniyede bir kural değerlendirme
        Server->>Server: server.serve_forever()
        Server-->>CLI: "Dashboard running at http://127.0.0.1:3580"
    end
```

**Adımlar:**

1. **CLI Argümanları**: `--host` (varsayılan `127.0.0.1`), `--port` (varsayılan `3580`). Çevre değişkenleri: `DASHBOARD_HOST`, `DASHBOARD_PORT`
2. **SafeThreadingHTTPServer**: `ThreadingHTTPServer`'ın alt sınıfı, daemon thread'ler, `SO_REUSEADDR` ile port tekrar kullanımı
3. **Port Çakışması**: `EADDRINUSE` hatasında `ss -ltnp` çalıştırılır, çakışan servis gösterilir, exit code 1 ile çıkılır
4. **Diskten State Yükleme**:
   - `history.jsonl` → metrik geçmişi
   - `alerts.jsonl` → kalıcı alert geçmişi
   - `notifications.jsonl` → bildirim geçmişi
   - `health-timeline.jsonl` → sağlık skoru zaman çizelgesi
5. **automation_loop**: 30 saniyede bir `evaluate_automation_rules()` çağıran daemon thread
6. **serve_forever()**: `KeyboardInterrupt` ile temiz kapanma, `finally` bloğunda `server_close()`

### 3.3. Önemli Sabitler

| Sabit | Değer | Açıklama |
|-------|-------|----------|
| `DEFAULT_HOST` | `127.0.0.1` | Varsayılan dinleme adresi |
| `DEFAULT_PORT` | `3580` | Varsayılan port |
| `REFRESH_SECONDS` | `5` | UI refresh interval'ı |
| `TOP_PROCESS_COUNT` | `8` | En çok kaynak tüketen process sayısı |
| `HOST_OVERVIEW_REFRESH_SECONDS` | `60` | Host overview cache TTL |
| `HOST_OVERVIEW_STALE_SECONDS` | `120` | Host overview stale eşiği |
| `AUTOMATION_EVALUATION_INTERVAL_SECONDS` | `30` | Otomasyon kural değerlendirme aralığı |
| `HEALTH_TIMELINE_MAX_RECORDS` | `1000` | Maksimum sağlık zaman çizelgesi kaydı |
| `NOTIFICATION_MAX_RECORDS` | `500` | Maksimum bildirim kaydı |

---

## 4. API Endpoint'leri

Tüm API'ler `http://127.0.0.1:3580` üzerinden sunulur. Yanıt formatı: `application/json; charset=utf-8`. Cache-Control: `no-store`.

### 4.1. GET Endpoint'leri (27 adet)

| # | Path | Amaç | Query Parametreleri |
|---|------|------|---------------------|
| 1 | `/api/metrics` | **Ana metrik payload** — tüm toplayıcıların çıktısı | — |
| 2 | `/api/health` | Basit sağlık kontrolü | — |
| 3 | `/api/diagnostics` | Full sistem teşhis snapshot'ı | — |
| 4 | `/api/host-overview` | Host kimlik + ağ exposure + güvenlik duvarı | — (60s cache) |
| 5 | `/api/config` | Güncel konfigürasyon | — |
| 6 | `/api/audit-log` | Audit log girişleri + metadata | — |
| 7 | `/api/history` | Metrik geçmişi (sparkline'lar) | — |
| 8 | `/api/fan-control` | GPU fan kontrol durumu | — |
| 9 | `/api/process-detail` | Process inceleme | `pid=N` |
| 10 | `/api/v1/heartbeat` | Heartbeat kayıtları | — |
| 11 | `/api/alert-history` | Kalıcı alert geçmişi | `status=active\|resolved`, `limit=N` |
| 12 | `/api/events` | Birleşik olay zaman çizelgesi | `limit=N` (max 200) |
| 13 | `/api/automation` | Otomasyon kural kaydı + geçmiş | `historyLimit=N` (max 200) |
| 14 | `/api/audit-log/search` | Audit log arama | `q=`, `type=`, `severity=`, `since=`, `limit=` |
| 15 | `/api/notifications` | Bildirim geçmişi | `status=`, `severity=`, `limit=` (max 200) |
| 16 | `/api/storage-status` | JSONL depolama durumu | — |
| 17 | `/api/export/history` | Veri dışa aktarma | `type=`, `format=json`, `limit=` (max 5000) |
| 18 | `/api/health-timeline` | Sağlık skoru zaman çizelgesi | `limit=N` (max 1000), `status=good\|warning\|critical` |
| 19 | `/api/snapshot` | Hafif, salt-okunur snapshot | — |
| 20–26 | `/*` | Statik dosyalar (`index.html`, `app.js`, `styles.css`) | — |

### 4.2. POST Endpoint'leri (9 adet, tümü localhost-only)

| # | Path | Guard | Request Body | Amaç |
|---|------|-------|-------------|------|
| 1 | `/api/config` | `is_local_client()` | JSON config objesi | Konfigürasyon kaydetme |
| 2 | `/api/v1/heartbeat` | `is_local_client()` | `{name, ttl?, metadata?}` | Kalp atışı kaydetme |
| 3 | `/api/process-action` | `is_local_client()` | `{pid, action, increaseBy?}` | Process önceliğini düşürme |
| 4 | `/api/service-action` | `is_local_client()` + allowlist | `{serviceId, action}` | Servis başlat/durdur/yeniden başlat |
| 5 | `/api/audit-log/rotate` | `is_local_client()` | — | Audit log rotasyonu |
| 6 | `/api/automation/action` | `is_local_client()` | `{ruleId, action}` | Otomasyon aksiyonu (sadece audit_log_rotation) |
| 7 | `/api/notifications/action` | `is_local_client()` | `{notificationId, action, durationSeconds?}` | Bildirim dismiss/snooze/mark_read |
| 8 | `/api/notifications/test` | `is_local_client()` | `{channel, severity?, title?, message?}` | Test bildirimi gönderme |
| 9 | `/api/fan-control` | `is_local_client()` + `writeAllowed` | `{action, ...}` | Fan profili/hız kontrolü |

### 4.3. GET /api/metrics — Ana Payload Yapısı

```json
{
  "meta": {
    "hostname": "berkay-pc",
    "timestamp": 1717000000,
    "refreshSeconds": 5,
    "python": "3.11.6",
    "configPath": "/home/user/.config/linux-status-dashboard/config.json",
    "auditLogPath": "/home/user/.local/share/linux-status-dashboard/actions.log"
  },
  "overview": {
    "uptimeSeconds": 36000,
    "uptimeHuman": "10h 0m 0s",
    "cpuCount": 8,
    "loadAverage": [1.2, 0.8, 0.5],
    "healthScore": 92
  },
  "config": { /* sanitize_config() çıktısı */ },
  "health": { "score": 92, "status": "excellent", "factors": [...] },
  "cpu": { "totalPercent": 12.5, "perCorePercent": [...], "thermal": {...} },
  "memory": { "ram": {...}, "swap": {...} },
  "network": [ /* arayüz bazında rx/tx */ ],
  "ping": { "targets": [...], "summary": {...} },
  "power": { "summary": "AC powered", "sources": [...] },
  "diskIo": [ /* disk bazında read/write hızları */ ],
  "gpus": [ /* GPU telemetrisi */ ],
  "gpuProcesses": [ /* GPU process VRAM */ ],
  "temperatures": [ /* tüm sıcaklık sensörleri */ ],
  "fans": [ /* fan RPM listesi */ ],
  "fanControl": { /* nvidia fan kontrol durumu */ },
  "disks": [ /* mount bazında disk kullanımı + SMART */ ],
  "automation": { /* kural motoru durumu */ },
  "processSwap": [ /* swap kullanan process'ler */ ],
  "topProcesses": [ /* en çok kaynak tüketenler */ ],
  "developer": {
    "watchedPorts": {...},
    "services": {...},
    "heartbeats": {...}
  },
  "alerts": [ /* string veya string[] */ ],
  "alertHistory": [ /* son 25 alert */ ],
  "auditLog": [ /* son 12 audit kaydı */ ],
  "notes": [ /* string[] */ ],
  "collectorPerformance": {
    "totalDurationMs": 45.2,
    "collectors": {
      "cpu": { "durationMs": 5.1, "status": "ok" },
      "memory": { "durationMs": 2.3, "status": "ok" },
      "gpu": { "durationMs": 15.7, "status": "ok" },
      "disk": { "durationMs": 8.9, "status": "ok" },
      "network": { "durationMs": 3.2, "status": "ok" },
      "host": { "durationMs": 1.1, "status": "ok" },
      "temperatures": { "durationMs": 4.0, "status": "ok" },
      "ping": { "durationMs": 120.5, "status": "slow" }
    },
    "slowCollectors": ["ping"],
    "failedCollectors": [],
    "slowThresholdMs": 2000
  },
  "cacheStatus": {
    "ping": { "cached": true, "cacheAgeSeconds": 15, "cacheTtlSeconds": 30 },
    "hostOverview": { "cached": true, "cacheAgeSeconds": 42, "cacheTtlSeconds": 60 }
  }
}
```

### 4.4. POST Yanıtları — Standart Hata Formatı

```json
// Başarılı:
{"ok": true, "message": "Configuration saved.", "config": {...}}

// Hatalı:
{"ok": false, "message": "Configuration writes are restricted to localhost clients."}

// Oturum engellendi (403):
{"ok": false, "message": "Fan control writes are restricted to localhost clients."}
```

---

## 5. Metrik Toplayıcılar

### 5.1. CPU (`cpu.py` — 298 satır)

**Veri Kaynakları:**
- `/proc/stat` → CPU kullanım yüzdeleri (total + per-core)
- `/proc/cpuinfo` → Ortalama frekans (CPU MHz)
- `/sys/devices/system/cpu/cpu0/cpufreq/` → Governor, frekans aralığı
- `sensors -j` (lm-sensors) → Sıcaklık sensörleri, fan RPM

**CPU Sıcaklık Kategorizasyonu:**

| Kategori | Eşleşme |
|----------|---------|
| `CPU` | `k10temp`, `cpu`, `tctl`, `tccd` |
| `Storage` | `nvme`, `composite` |
| `GPU` | `nvidia`, `gpu` |
| `Wi-Fi` | `iwlwifi` |
| `Memory` | `jc42`, `dimm` |
| `Motherboard` | Diğer tüm sensörler |

**Package Sıcaklık Öncelik Sırası:**
1. `package` etiketi (Intel)
2. `tdie` (AMD Ryzen)
3. `tctl` (AMD)
4. `physical id 0` / `cpu` etiketi
5. Diğer (en düşük öncelik)

**Thread-safe**: `CPU_LOCK` ile korunur. İlk snapshot sıfır kabul edilir, ikinci çağrıda gerçek yüzdeler hesaplanır.

```python
# Örnek çıktı:
{
  "totalPercent": 12.5,
  "perCorePercent": [8.2, 15.3, 10.1, 7.8],
  "frequencyMHz": 2400.5,
  "sampleAgeSeconds": 1.0,
  "governor": "powersave",
  "availableGovernors": ["conservative", "ondemand", ...],
  "frequencyRange": {"minMHz": 800.0, "maxMHz": 4700.0},
  "thermal": {
    "available": true,
    "package": {"chip": "k10temp", "label": "Tctl", "value": 65.2, "category": "CPU"},
    "cores": [{"core": 0, "value": 62.1}, {"core": 1, "value": 64.5}],
    "maxCelsius": 68.3,
    "averageCoreCelsius": 63.2
  }
}
```

### 5.2. Disk (`disk.py` — 408 satır)

**Veri Kaynakları:**
- `df -P -B1` → Disk kullanımı (mount bazında)
- `lsblk -J -b -o ...` → Blok cihaz modelleri
- `/proc/diskstats` → Disk I/O hızları (read/write bytes/sec)
- `smartctl -j -H -l health` → SMART sağlık durumu (5 dakika cache)

**Gösterilen Mount'lar:**
- `/` (kök)
- `/boot/efi`
- `/run/media/*` (harici medya)

**SMART Cache:** Her cihaz için 5 dakika TTL. `_storage_health_cache` sözlüğünde tutulur.

```python
# Örnek çıktı:
{
  "mountpoint": "/",
  "size": 500000000000,
  "used": 250000000000,
  "available": 250000000000,
  "percent": 50.0,
  "filesystem": "/dev/nvme0n1p2",
  "model": "Samsung SSD 980 PRO",
  "fstype": "ext4",
  "health": {
    "available": true,
    "passed": true,
    "status": "PASSED",
    "temperature": 35.0
  }
}
```

### 5.3. GPU — NVIDIA (`gpu.py` — 480 satır)

**Veri Kaynakları:**
- `nvidia-smi --query-gpu=index,uuid,name,temperature.gpu,utilization.gpu,memory.used,memory.total,... --format=csv,noheader` → GPU metrikleri
- `nvidia-smi --query-compute-apps=pid,process_name,used_memory --format=csv,noheader` → Process VRAM
- `nvidia-settings -q GPUFanControlState -t` → Fan kontrol durumu
- `nvidia-settings -q [fan:N]/GPUTargetFanSpeed -t` → Fan hızı

**Ortam Keşfi:**
- `DISPLAY`, `XAUTHORITY`, `WAYLAND_DISPLAY` otomatik tespit
- `/tmp/.X11-unix/` dizini taranarak aktif display'ler bulunur
- `~/.Xauthority`, `$XDG_RUNTIME_DIR/xauth_*` dosyaları kontrol edilir
- X11 socket'leri taranır: `:0`, `:1`, mevcut socket'ler

**Fan Kontrolü:**
- Profiller: `silent` (%45), `balanced` (%60), `performance` (%75), `extreme` (%90), `curve` (servis), `custom`
- Manuel hız: `GPU_FAN_SAFE_MIN_SPEED` (%35) ile `GPU_FAN_SAFE_MAX_SPEED` (%90) arası
- Advanced range: `GPU_FAN_MIN_SPEED` (%25) - `GPU_FAN_MAX_SPEED` (%100)
- Yazma: `sudo -n nvidia-settings -a GPUFanControlState=1 -a [fan:N]/GPUTargetFanSpeed=HIZ`

```python
# Fan kontrol çıktısı:
{
  "available": true,
  "writeAllowed": true,
  "readOnly": false,
  "mode": "manual",
  "profile": "balanced",
  "manualSpeed": 60,
  "speedRange": {"min": 35, "max": 90},
  "curveService": {
    "exists": true,
    "active": false,
    "name": "nvidia-fan-curve.service"
  },
  "targets": [{"index": 0, "label": "GPU 0", "currentSpeed": 60}]
}
```

### 5.4. GPU — AMD (`amd_gpu.py` — 150 satır)

**Tier 1** — `rocm-smi --showuse --showtemp --showmemuse --json`:
- Kullanım, sıcaklık, VRAM kullanımı
- JSON çıktısı parse edilir

**Tier 2** — Sysfs fallback:
- `/sys/class/drm/card*/device/gpu_busy_percent` → Kullanım
- `hwmon/temp1_input` → Sıcaklık
- `mem_info_vram_used` / `mem_info_vram_total` → VRAM

### 5.5. Memory (`memory.py` — 136 satır)

**Veri Kaynakları:**
- `/proc/meminfo` → RAM/Swap toplam, kullanılan, available, cached, shared
- `/proc/*/status` (VmSwap) → Process swap kullanımı
- `ps -eo pid,comm,%cpu,%mem,rss --sort=-rss` → En çok kaynak tüketen process'ler

**Process Zenginleştirme:**
- CPU yüzdesi, bellek yüzdesi, RSS
- Swap kullanımı (`/proc/*/status` VmSwap)
- GPU VRAM kullanımı (nvidia-smi ile eşleştirme)

### 5.6. Network (`network.py` — 263 satır)

**Veri Kaynakları:**
- `/proc/net/dev` → Arayüz bazında rx/tx bayt sayıları
- `ping -n -c 1 -W <timeout>` → Gecikme probları

**Arayüz Sınıflandırması:**

| Tip | Desen |
|-----|-------|
| `physical` | Varsayılan |
| `vpn` | `wg*`, `tun*` |
| `wireless` | `wl*`, `wlan*` |
| `container` | `docker*`, `br-*`, `veth*` |
| `virtual` | `virbr*`, `vmnet*` |

**Ping Cache:** 30 saniye TTL (yapılandırılabilir 10-300s). `_ping_cache` sözlüğü, `PING_LOCK` ile thread-safe.

### 5.7. Host (`host.py` — 1.042 satır)

**Veri Kaynakları:**
- `/etc/os-release`, `os.uname()` → Kimlik bilgileri
- `hostname`, `ip -json addr show up` → Ağ adresleri
- `ss -H -ltnup` → Dinleyici socket'ler (max 8)
- `ss -H -tnp state established` → Aktif bağlantılar (max 8)
- `ufw status` / `firewall-cmd --state` / `nft list ruleset` / `iptables -S` → Güvenlik duvarı
- `systemctl show <servis>` → Servis durumları
- `docker stats --no-stream --format '{{json .}}'` → Docker container'lar
- `/sys/class/power_supply/*` → Güç kaynakları

**Geliştirici Servis Allowlist (7 servis):**

| Servis ID | Etiket | Unit(ler) | Port |
|-----------|--------|-----------|------|
| `linux-status-dashboard` | Linux Status Dashboard | `linux-status-dashboard.service` (user/system) | 3580 |
| `nvidia-fan-curve` | NVIDIA Fan Curve | `nvidia-fan-curve.service` (user) | — |
| `docker` | Docker | `docker.service`, `docker.socket` (system) | — |
| `postgresql` | PostgreSQL | `postgresql.service` (system) | 5432 |
| `redis` | Redis | `redis.service`, `redis-server.service` (system) | 6379 |
| `mongodb` | MongoDB | `mongod.service`, `mongodb.service` (system) | 27017 |
| `ollama` | Ollama | `ollama.service` (system) | 11434 |

**Güç Yönetimi:**
- `AC` (priz), `BAT` (pil), `USB` (USB-C), `UPS` (kesintisiz güç kaynağı)
- Device-scoped peripheral bataryaları (`mouse`, `keyboard`, `headset`) otomatik filtrelenir
- `capacity`, `status`, `voltage`, `current` bilgileri

**Host Overview Cache:**
- 60 saniye yenileme aralığı
- 120 saniye stale eşiği
- Thread-safe: `HOST_OVERVIEW_LOCK`

---

## 6. Yapılandırma Sistemi

### 6.1. XDG Yolları

| Değişken | Varsayılan Değer | Amaç |
|----------|-----------------|------|
| `CONFIG_DIR` | `~/.config/linux-status-dashboard/` | Config dosyası |
| `DATA_DIR` | `~/.local/share/linux-status-dashboard/` | Veri dosyaları |
| `CONFIG_PATH` | `~/.config/linux-status-dashboard/config.json` | JSON config |
| `AUDIT_LOG_PATH` | `~/.local/share/linux-status-dashboard/actions.log` | Audit log |
| `HISTORY_LOG_PATH` | `~/.local/share/linux-status-dashboard/history.jsonl` | Metrik geçmişi |
| `ALERTS_LOG_PATH` | `~/.local/share/linux-status-dashboard/alerts.jsonl` | Alert geçmişi |
| `NOTIFICATIONS_LOG_PATH` | `~/.local/share/linux-status-dashboard/notifications.jsonl` | Bildirim geçmişi |
| `AUTOMATION_HISTORY_PATH` | `~/.local/share/linux-status-dashboard/automation-history.jsonl` | Otomasyon geçmişi |
| `HEALTH_TIMELINE_PATH` | `~/.local/share/linux-status-dashboard/health-timeline.jsonl` | Sağlık zaman çizelgesi |

### 6.2. Config Bölümleri (~80+ anahtar)

| Bölüm | Alt Bölümler | Açıklama |
|-------|-------------|----------|
| `app` | `theme`, `layout`, `refreshIntervalMs` | Genel uygulama ayarları |
| `dashboard` | `layout`, `cards[]` (35 kart ID) | Dashboard düzeni |
| `fan` | `mode`, `profile`, `manualSpeed`, `allowAdvancedRange` | GPU fan kontrolü |
| `widget` | `expanded`, `layout`, `showHealthScore`, `showAlertBadge`, `showNotificationBadge`, `showBackendStatus`, `cards[]` | Widget ayarları |
| `alerts` | 8 threshold + `cooldownSeconds` + `maxRecords` + `resolvedRetentionDays` | Alert eşikleri |
| `developer` | `watchedPorts[]` (max 16) | Geliştirici port izleme |
| `ping` | `targets[]` (max 8), `cacheSeconds`, `timeoutSeconds` | Ping yapılandırması |
| `automation` | `ui.*`, `fanCurveSelfHeal.*`, `diskSpaceAlert.*`, `maxRecords` | Otomasyon kuralları |
| `notifications` | `enabled`, `desktop.*`, `dashboard.*`, `quietHours.*`, `categories.*` | Bildirim politikası |
| `audit` | `rotation.*` | Audit rotasyonu |
| `history` | `metrics.*` | Metrik geçmişi |
| `performance` | `slowCollectorThresholdMs`, `metricsPerformanceEnabled` | Performans izleme |
| `healthTimeline` | `enabled`, `maxRecords` | Sağlık zaman çizelgesi |

### 6.3. Config Sanitizasyonu

`sanitize_config()` fonksiyonu:

1. **Merge**: Varsayılan config ile kullanıcı config'ini recursive merge eder
2. **Clamp**: Tüm sayısal değerleri `clamp_int()` / `clamp_float()` ile güvenli aralığa çeker
3. **Normalizasyon**:
   - `normalize_local_host()` → her zaman `127.0.0.1` döndürür
   - `normalize_watched_ports()` → tüm host'ları `127.0.0.1`'e zorlar, max 16 girdi
   - `normalize_ping_targets()` → public IP'leri reddeder, sadece local/private IP'lere izin verir, max 8 girdi
   - `normalize_card_list()` → sadece geçerli kart ID'lerini kabul eder
   - `normalize_fan_profile()` → geçerli profil adını döndürür
4. **Kritik > Warning Kontrolü**: `gpuTempCritical > gpuTempWarning`, aynı `cpu`, `memory`, `disk` için
5. **Bilinmeyen anahtarlar sessizce yok sayılır**
6. **Atomic yazma**: Temp dosya + `.replace()` ile yarıda kesilmeye karşı koruma

```python
# Atomic yazma (config.py):
payload = json.dumps(sanitized, indent=2, sort_keys=True)
temp_path = CONFIG_PATH.with_suffix(".tmp")
temp_path.write_text(f"{payload}\n", encoding="utf-8")
temp_path.replace(CONFIG_PATH)
```

### 6.4. Varsayılan Eşik Değerleri

| Anahtar | Varsayılan | Min | Max |
|---------|-----------|-----|-----|
| `gpuTempWarning` | 80°C | 1 | 100 |
| `gpuTempCritical` | 87°C | 1 | 100 |
| `cpuTempWarning` | 85°C | 1 | 100 |
| `cpuTempCritical` | 92°C | 1 | 100 |
| `memoryWarning` | %90 | 1 | 100 |
| `memoryCritical` | %96 | 1 | 100 |
| `diskWarning` | %92 | 1 | 100 |
| `diskCritical` | %97 | 1 | 100 |
| `alertCooldownSeconds` | 300 | 0 | 3600 |

---

## 7. Otomasyon Motoru

`backend/automation.py` (2.462 satır) — Sistemin kural motoru, anomali tespiti, heartbeat, alert ve bildirim yönetimini içerir.

### 7.1. Mimari

```mermaid
graph TD
    subgraph "automation_loop (30s)"
        Eval["evaluate_automation_rules()"]
    end

    subgraph "Rule 1: Fan Curve Self-Heal"
        FC1["nvidia-fan-curve.service inaktif mi?"]
        FC2["GPU sıcaklık ≥ warning gate?"]
        FC3["3 ardışık unhealthy sample?"]
        FC4["Cooldown geçti mi? (900s)"]
        FC_ACTION["Restart nvidia-fan-curve.service"]
    end

    subgraph "Rule 2: Disk Space Alert"
        DS1["Herhangi bir mount ≥ diskCritical?"]
        DS2["3 ardışık unhealthy sample?"]
        DS3["Cooldown geçti mi? (1800s)"]
        DS_ACTION["Runtime alert + audit log"]
    end

    subgraph "Anomaly Detection (Z-Score)"
        ZS["30 sample'lık window"]
        ZS_CPU["CPU ≥ %40?<br/>mean + 3σ ≥ threshold?"]
        ZS_GPU["GPU temp ≥ 50°C?<br/>mean + 3σ ≥ threshold?"]
        ZS_ALERT["Alert TTL: 300s"]
    end

    subgraph "Heartbeat System"
        HB["POST /api/v1/heartbeat"]
        HB_STALE["Stale detection + auto-purge"]
    end

    subgraph "Alert & Notification"
        AL["Alert tipleri: gpu_temp, cpu_temp,<br/>memory, disk:{mountpoint}"]
        AL_DEDUP["Cooldown bazlı dedup (300s)"]
        AL_DESKTOP["Desktop notification (notify-send)"]
        AL_HISTORY["Persist to alerts.jsonl"]
    end

    Eval --> FC1
    Eval --> DS1
    Eval --> ZS
    Eval --> HB_STALE
    
    FC1 -->|"inactive"| FC2
    FC2 -->|"≥ eşik"| FC3
    FC3 -->|"3/3"| FC4
    FC4 -->|"geçti"| FC_ACTION

    DS1 -->|"≥ eşik"| DS2
    DS2 -->|"3/3"| DS3
    DS3 -->|"geçti"| DS_ACTION

    AL --> AL_DEDUP
    AL_DEDUP --> AL_DESKTOP
    AL_DESKTOP --> AL_HISTORY
```

### 7.2. Kural 1: Fan Curve Self-Heal

| Parametre | Değer |
|-----------|-------|
| **Trigger** | Curve modu + servis mevcut + servis inaktif + GPU sıcaklık ≥ warning eşiği |
| **Unhealthy Sample Sayısı** | 3 ardışık |
| **Aksiyon** | `nvidia-fan-curve.service` yeniden başlatma |
| **Cooldown** | 900 saniye (yapılandırılabilir: 60–86400) |

```python
# Örnek kural durumu:
{
  "id": "fan_curve_self_heal",
  "label": "Fan Curve Self-Heal",
  "enabled": true,
  "status": "watching",
  "cooldownRemaining": 0,
  "unhealthyCount": 0,
  "triggerCount": 3,
  "lastTriggered": null,
  "lastActionResult": null
}
```

### 7.3. Kural 2: Disk Space Alert

| Parametre | Değer |
|-----------|-------|
| **Trigger** | Herhangi bir mount ≥ `diskCritical` (%97 varsayılan) |
| **Unhealthy Sample Sayısı** | 3 ardışık |
| **Aksiyon** | Runtime alert + audit log (auto-fix yok) |
| **Cooldown** | 1800 saniye (yapılandırılabilir: 60–86400) |

### 7.4. Anomali Tespiti (Z-Score)

| Parametre | Değer |
|-----------|-------|
| **Window** | 30 sample (15 dakika) |
| **Z-Score Eşiği** | 3.0 (mean + 3σ) |
| **Minimum σ** | 1.0 |
| **CPU Min Eşik** | %40 |
| **GPU Temp Min Eşik** | 50°C |
| **Alert TTL** | 300 saniye |

### 7.5. Heartbeat Sistemi

| Parametre | Değer |
|-----------|-------|
| **Max Entry** | 64 |
| **TTL** | 60 saniye (yapılandırılabilir: 5–3600) |
| **Guard** | `POST /api/v1/heartbeat` → localhost-only |
| **Stale Temizliği** | Otomatik, her `automation_loop` çevriminde |

```python
# Heartbeat kaydı:
POST /api/v1/heartbeat
{"name": "my-script", "ttl": 120, "metadata": {"version": "1.0"}}

# Yanıt:
{"ok": true, "message": "Heartbeat accepted.", "entry": {...}, "heartbeats": {...}}
```

### 7.6. Alert Sistemi

**4 Alert Tipi:**
- `gpu_temp` — GPU sıcaklık eşiği aşımı
- `cpu_temp` — CPU sıcaklık eşiği aşımı
- `memory` — RAM kullanım eşiği aşımı
- `disk:{mountpoint}` — Disk doluluk eşiği aşımı

**Özellikler:**
- Warning/critical ayrımı (critical > warning zorunlu)
- Cooldown bazlı dedup (fingerprint ile, varsayılan 300s)
- Desktop notification: `notify-alert` ile state transition'larında
- Kalıcı geçmiş: `alerts.jsonl` (max 500 kayıt)

### 7.7. Notification Motoru (Phase 5)

**Desktop Sağlayıcılar (otomatik tespit sırası):**
1. `notify-send`
2. `kdialog`
3. `qdbus` / `qdbus-qt6`
4. `dbus-send`

**Suppression Zinciri:**
```
enabled → channel → severity → category → quiet hours → cooldown
```

**Varsayılan Durum:**
- `notifications.enabled`: `false` (kapalı)
- `desktop.enabled`: `false`
- `dashboard.enabled`: `true`
- `dashboard.minSeverity`: `warning`

**Aksiyonlar:**
- `dismiss` — Bildirimi kapat
- `snooze` — Ertele (60–86400s, varsayılan 3600s)
- `mark_read` — Okundu işaretle

### 7.8. Audit Log

- **Format**: JSONL (`actions.log`)
- **Rotasyon**: Archive + yeni dosya (suggested/manual/automatic modları)
- **Önerilen Sınır**: 5000 entry / 10MB
- **Search Endpoint**: `GET /api/audit-log/search?type=&severity=&q=&since=`
- **Alanlar**: `timestamp, type, severity, message, payload`

```python
# Audit log örneği:
{"timestamp": 1717000000, "type": "fan_action", "severity": "success",
 "message": "Fan speed set to manual 60%", "payload": {"action": "set_fan_speed", ...}}
```

### 7.9. Metric History

- **In-memory**: 720 sample (max), 1 saat retention
- **Persist**: JSONL (`history.jsonl`), restart'ta yüklenir
- **Sample Fields**: `cpuTotalPercent, memoryPercent, gpuTemp, networkRx/Tx, diskRead/Write, fanRpm/Target/Mode/Profile`

---

## 8. Web Dashboard

### 8.1. Genel Mimari

- **Tip**: Tek sayfa uygulama (SPA)
- **Bağımlılık**: Yok (vanilla JS, harici kütüphane/framework yok)
- **Tema**: Koyu tema, CSS custom properties ile
- **Responsive Breakpoint'ler**: 1320px, 920px, 760px
- **Erişilebilirlik**: Skip link, live region, ARIA attribute'leri

### 8.2. Çalışma Alanları (Workspaces)

| Workspace | İçerik |
|-----------|--------|
| **Overview** | Özet kartları, action triage, alert paneli |
| **Operations** | Fan kontrolü, canlı telemetri (CPU, güç, ağ, ping, disk I/O, sıcaklıklar, diskler, process'ler, fan/GPU) |
| **History** | Geçmiş trendleri, audit log, otomasyon, teşhis, geliştirici durumu, host overview, heartbeat, alert geçmişi, doktor, yetenek matrisi, exposure risk, otomasyon kontrol, audit explorer, metrik performans, sağlık zaman çizelgesi, geçmiş yönetimi |
| **Settings** | Bildirim merkezi, ayar kontrol merkezi, widget görünürlüğü, bildirim politikası, audit rotasyonu, otomasyon tercihleri, kart görünürlük yöneticisi |

### 8.3. Yenileme Mekanizması

- `/api/metrics` → her 5 saniyede bir poll (yapılandırılabilir)
- Paralel fetch: 11 GET endpoint'i her çevrimde
- Exponential backoff: 5s → max 30s (hata durumunda)
- Sekme görünürlük değişimi tetikler
- `AbortController` ile iptal desteği

### 8.4. Status Header Bar

Üstte kompakt durum çubuğu:
- Health score (0–100)
- Aktif critical/warning alert sayısı
- Backend online/offline durumu
- Notification failed/suppressed sayısı
- Storage warning sayısı
- Son refresh zamanı

### 8.5. Dashboard Kartları (35 adet)

```javascript
// Tüm kart ID'leri:
[
  "summary", "alerts", "cpu", "power", "network", "ping",
  "disk_io", "developer", "heartbeat", "temperatures", "disks",
  "top_processes", "swap_process", "fans_gpu", "history",
  "audit_log", "automation", "diagnostics", "host_overview",
  "phase2_alerts", "doctor_panel", "capability_matrix",
  "exposure_risk", "audit_log_status", "alert_history", "events",
  "history_storage_status", "audit_rotation_status",
  "automation_control_center", "audit_explorer",
  "notification_center", "settings_control_center",
  "history_management", "metric_performance", "health_timeline"
]
```

### 8.6. Yardımcı Fonksiyonlar (Phase 9)

| Fonksiyon | Amaç |
|-----------|------|
| `createEmptyState()` | Boş durum göstergesi |
| `createLoadingState()` | Yükleniyor göstergesi |
| `createErrorState()` | Hata durumu göstergesi |
| `safeRender()` | null/undefined korumalı render |
| `truncateText()` | Uzun metin kırpma |
| `renderBadge()` | Contrast-aware badge (yeşil/sarı/kırmızı) |

---

## 9. Plasma Widget

### 9.1. Widget Yapısı

- **Paket**: `com.berkay.linuxstatuswidget`
- **Dosyalar**: `metadata.json` + `contents/ui/main.qml` (1.570 satır)
- **API**: `Plasma/Applet`, `declarativeappletscript`, `X-Plasma-API-Minimum-Version: 6.0`

### 9.2. Veri Akışı

| Timer | Interval | Endpoint | Kullanım |
|-------|----------|----------|----------|
| Timer 1 | 5000ms | `GET /api/metrics` | Ana metrikler |
| Timer 2 | 15000ms | `GET /api/notifications?limit=20` | Bildirim durumu |

Tüm URL'ler `127.0.0.1:3580`'e sabitlenmiştir.

### 9.3. Widget Bileşenleri

| Bileşen | Açıklama |
|---------|----------|
| `StatusBadge` | Sağlık durumu rozeti |
| `InlineChip` | Kompakt değer göstergesi |
| `ActionChipButton` | Aksiyon butonu |
| `MetricTile` | Metrik karosu |
| `DashboardView` | Ana widget görünümü |

### 9.4. Görüntülenen Metrikler

**Compact Mod (varsayılan):**
- Health score chip (0–100)
- Health status (good/warning/critical)
- Alert sayısı chip'i
- Bildirim sayısı chip'i
- Backend durumu chip'i
- CPU sıcaklık, Memory %, GPU sıcaklık/VRAM
- Fan kontrol durumu

**Expanded Mod:**
- Tüm compact metrikler
- Detaylı fan kontrol paneli (profil butonları + manual slider)
- System Health summary kartı
- Active Alerts summary kartı
- Notifications summary kartı
- Backend Status kartı
- Dashboard'u aç butonu

### 9.5. `bestCpuTemp` Fallback (3 Aşamalı)

1. **Priority list**: `tctl`, `tdie`, `package id 0`, `core 0`, `core`, `cpu`
2. **Any CPU category**: İlk eşleşen CPU kategorisi sıcaklığı
3. **NaN**: Hiçbiri bulunamazsa

### 9.6. Widget Kurulumu

```bash
# Kurulum:
./install-widget.sh

# Kaldırma:
./uninstall-widget.sh
```

`install-widget.sh` şunları yapar:
1. Eski servisi durdurur ve devre dışı bırakır
2. Çalışan `app.py` süreçlerini temizler
3. systemd şablonunu render eder (`@@WORKDIR@@`, `@@PYTHON@@`)
4. Oturum ortamını systemd'e aktarır (`DISPLAY`, `WAYLAND_DISPLAY`, `XAUTHORITY`, `XDG_RUNTIME_DIR`, `DBUS_SESSION_BUS_ADDRESS`, `XDG_SESSION_TYPE`)
5. Servisi etkinleştirir ve başlatır
6. Widget paketini yükler (`kpackagetool6`)

### 9.7. Widget Offline Guard

- Backend offline iken fan kontrolleri otomatik devre dışı
- `showFanCard` false olur
- Fan durumu: "Backend offline — fan control unavailable"
- Sağlık/alert/bildirim rozetleri gizlenir

---

## 10. Systemd Servisi

### 10.1. Servis Şablonu

```ini
[Unit]
Description=Linux Status Dashboard backend
After=graphical-session.target
Wants=graphical-session.target

[Service]
Type=simple
WorkingDirectory=@@WORKDIR@@
ExecStart=@@PYTHON@@ -u @@WORKDIR@@/app.py
Restart=on-failure
RestartSec=3

[Install]
WantedBy=default.target
```

- `@@WORKDIR@@` → Proje dizini (install script tarafından doldurulur)
- `@@PYTHON@@` → `python3` binary yolu (install script tarafından doldurulur)
- `-u` flag → stdout buffer'ı devre dışı
- `Restart=on-failure` → Hata durumunda 3 saniye sonra yeniden başlatma

### 10.2. Oturum Ortamı Aktarımı

Install script, systemd user manager'a şu ortam değişkenlerini aktarır:

```
DISPLAY, WAYLAND_DISPLAY, XAUTHORITY, XDG_RUNTIME_DIR,
DBUS_SESSION_BUS_ADDRESS, XDG_SESSION_TYPE
```

Bu, özellikle `nvidia-settings`'in GPU fan kontrolü için gerekli X11/Wayland oturum bilgilerine erişebilmesi için kritiktir.

### 10.3. Servis Yönetimi

```bash
# Durum görüntüleme:
systemctl --user status linux-status-dashboard.service

# Yeniden başlatma:
systemctl --user restart linux-status-dashboard.service

# Durdurma:
systemctl --user stop linux-status-dashboard.service

# Günlük görüntüleme:
journalctl --user -u linux-status-dashboard.service -n 50 -f
```

---

## 11. Test Suite

### 11.1. Genel Bilgiler

| Özellik | Değer |
|---------|-------|
| Dosya | `tests/test_monitoring_wave.py` |
| Boyut | 5.645 satır |
| Sınıf | `MonitoringWaveTests(unittest.TestCase)` |
| Test Sayısı | ~319 |
| Çalıştırma | `python3 -m unittest tests.test_monitoring_wave` |
| Framework | Python stdlib `unittest` (pytest/tox yok) |

### 11.2. Test Desenleri

- **Monkeypatching**: El yapımı (`unittest.mock` kullanılmaz)
- **State Yönetimi**: `setUp`/`tearDown` 15 global değişkeni snapshot'lar
- **Dosya İzolasyonu**: `tempfile.TemporaryDirectory` ile filesystem izolasyonu
- **Sanal Komutlar**: Sistem araçlarını mock'lamak için fake binary command'ler

### 11.3. Test Kapsamı

| Kategori | Test Sayısı | Kapsam |
|----------|-------------|--------|
| Config sanitize/load/save/normalize | ~42 | Config sistemi |
| Core metrics payload | ~8 | Ana metrik çıktısı |
| Disk/Storage | ~15 | Disk metrikleri, SMART |
| GPU environment | 4 | NVIDIA ortam keşfi |
| Process safety | 6 | Process güvenlik kontrolleri |
| Firewall | 3 | Güvenlik duvarı tespiti |
| Host overview & ping | 7 | Host kimlik, network |
| System health scoring | 5 | Sağlık skoru hesaplama |
| Power metrics | 3 | Güç kaynağı metrikleri |
| Diagnostics & doctor | 6 | Teşhis snapshot'ı |
| Heartbeat & alerts | 5 | Heartbeat ve alert sistemi |
| Service actions | 9 | Servis aksiyonları |
| Automation rules | 18 | Kural motoru ve Z-Score |
| Audit log | 15 | Audit log okuma/yazma/rotasyon |
| Alert history | 8 | Kalıcı alert geçmişi |
| Events | 3 | Olay zaman çizelgesi |
| Notifications | 25 | Bildirim motoru |
| Widget config | 7 | Widget yapılandırması |
| Snapshot | 7 | Snapshot endpoint'i |
| Export | 6 | Veri dışa aktarma |
| Storage status | 5 | Depolama durumu |
| Phase 9 UX | 27 | Dashboard UX testleri |
| Phase 10 performance | 18 | Performans metrikleri, health timeline |
| Install/uninstall | 2 | Widget kurulum/kaldırma |

---

## 12. Güvenlik Mekanizmaları

### 12.1. Localhost-Only Guarantee

Tüm POST endpoint'leri `is_local_client()` ile korunur:

```python
def is_local_client(self) -> bool:
    try:
        return ipaddress.ip_address(self.client_address[0]).is_loopback
    except ValueError:
        return False
```

| Endpoint | Guard | HTTP 403 Yanıtı |
|----------|-------|-----------------|
| `POST /api/config` | `is_local_client()` | "Configuration writes are restricted to localhost clients." |
| `POST /api/v1/heartbeat` | `is_local_client()` | "Heartbeat writes are restricted to localhost clients." |
| `POST /api/process-action` | `is_local_client()` | "Safe process actions are restricted to localhost clients." |
| `POST /api/service-action` | `is_local_client()` | "Service actions are restricted to localhost clients." |
| `POST /api/audit-log/rotate` | `is_local_client()` | "Audit log rotation is restricted to localhost clients." |
| `POST /api/automation/action` | `is_local_client()` | "Automation actions are restricted to localhost clients." |
| `POST /api/notifications/action` | `is_local_client()` | "Notification actions are restricted to localhost clients." |
| `POST /api/notifications/test` | `is_local_client()` | "Notification test is restricted to localhost clients." |
| `POST /api/fan-control` | `is_local_client()` + `writeAllowed` | "Fan control writes are restricted..." |

### 12.2. Config Sanitizasyon Güvenliği

| Kural | Açıklama |
|-------|----------|
| `normalize_local_host()` | Her zaman `127.0.0.1` döndürür |
| `normalize_watched_ports()` | Tüm host'ları `127.0.0.1`'e zorlar, max 16 |
| `normalize_ping_host()` | Sadece loopback/private/link-local IP'lere izin verir, public IP reddedilir |
| `clamp_int()` / `clamp_float()` | Tüm sayısal değerler güvenli aralığa sıkıştırılır |
| `alerts critical > warning` | Kritik eşik, warning eşiğinden büyük olmalıdır |

### 12.3. Process Güvenliği

| Kural | Değer |
|-------|-------|
| **İzin verilen tek aksiyon** | `lower_priority` (nice arttırma) |
| **Max nice increase** | 10 |
| **PID 1** | Her zaman engelli |
| **root-owned process** | Her zaman engelli |
| **Farklı kullanıcı process** | Dashboard kullanıcısına ait olmayan process'ler engelli |

**Korunan Process İsimleri:**
```
init, systemd, kthreadd, dbus-daemon, dbus-broker, sddm, xorg,
xwayland, kwin, kwin_wayland, kwin_x11, plasmashell, ksmserver,
pipewire, wireplumber
```

### 12.4. Servis Aksiyon Kısıtlamaları

| Servis | İzin Verilen Aksiyonlar |
|--------|------------------------|
| `nvidia-fan-curve` | Sadece `restart` |
| `docker` | `start`, `stop`, `restart` |
| `postgresql` | `start`, `stop`, `restart` |
| `redis` | `start`, `stop`, `restart` |
| `mongodb` | `start`, `stop`, `restart` |
| `ollama` | `start`, `stop`, `restart` |

- Sistem servisleri `sudo -n` gerektirir
- Tüm aksiyonlar audit log'a yazılır

### 12.5. Shell Injection Koruması

- Tüm subprocess çağrıları **list-form** komut kullanır
- `shell=True` **hiçbir yerde kullanılmaz**
- Komut çıktıları üzerinde `eval`/`exec` yapılmaz

```python
# GÜVENLİ — list-form:
subprocess.run(["nvidia-smi", "--query-gpu=...", "--format=csv,noheader"],
               text=True, capture_output=True, check=False)

# TEHLİKELİ — asla kullanılmaz:
# subprocess.run(f"nvidia-smi --query-gpu={user_input}", shell=True)
```

### 12.6. Veri Güvenliği

- Tüm JSONL dosyaları append-only formatındadır
- Audit log payload'ları 4KB üzerinde truncate edilir
- Storage path'leri API yanıtlarında sanitize edilir
- Desktop notification'lar varsayılan olarak kapalıdır

---

## 13. Harici Komutlar

| Komut | Modül | Amaç | Güvenlik Notu |
|-------|-------|------|---------------|
| `sensors -j` | cpu.py | Sıcaklık/fan sensörleri | Salt okunur |
| `df -P -B1` | disk.py | Disk kullanımı | Salt okunur |
| `lsblk -J -b -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS,MODEL` | disk.py | Blok cihaz bilgisi | Salt okunur |
| `smartctl -j -H -l health` | disk.py | SMART sağlık | Salt okunur |
| `nvidia-smi --query-gpu=...` | gpu.py | GPU metrikleri | Salt okunur |
| `nvidia-smi --query-compute-apps=...` | gpu.py | GPU process VRAM | Salt okunur |
| `nvidia-settings -q GPUFanControlState` | gpu.py | Fan kontrol durumu | Salt okunur |
| `nvidia-settings -a GPUFanControlState=...` | gpu.py | Fan hızı yazma | **Yazma** (sudo -n) |
| `rocm-smi --showuse --showtemp --showmemuse --json` | amd_gpu.py | AMD GPU metrikleri | Salt okunur |
| `ps -eo pid,comm,%cpu,%mem,rss` | memory.py | Process listesi | Salt okunur |
| `ping -n -c 1 -W` | network.py | Gecikme probları | Salt okunur |
| `ip -json addr show up` | host.py | Ağ adresleri | Salt okunur |
| `ss -H -ltnup` | host.py | Dinleyici socket'ler | Salt okunur |
| `ss -H -tnp state established` | host.py | TCP bağlantıları | Salt okunur |
| `ufw status` | host.py | UFW güvenlik duvarı | Salt okunur |
| `firewall-cmd --state` | host.py | firewalld durumu | Salt okunur |
| `nft list ruleset` | host.py | nftables kuralları | Salt okunur |
| `iptables -S` | host.py | iptables kuralları | Salt okunur |
| `systemctl show <service>` | gpu.py, host.py | Servis durumu | Salt okunur |
| `systemctl --user <action> <service>` | server.py | Servis yönetimi | **Yazma** (kısıtlı) |
| `docker stats --no-stream` | host.py | Container kaynakları | Salt okunur |
| `notify-send` | automation.py | Desktop bildirimi | Yazma (opt-in) |

---

## 14. Tasarım Kararları

### 14.1. Sıfır Harici Bağımlılık (Zero External Dependencies)

- **Karar**: Flask, psutil, requests gibi hiçbir harici kütüphane kullanılmaz
- **Gerekçe**: `pip install` gerektirmez, herhangi bir Python 3 kurulumunda çalışır
- **Etki**: Bazı metrikler daha fazla kod gerektirir (örn. CPU kullanımı için `/proc/stat` parsing)

### 14.2. Localhost-Only Tasarımı

- **Karar**: Varsayılan `127.0.0.1:3580`, tüm POST endpoint'leri localhost korumalı
- **Gerekçe**: Kişisel masaüstü aracı, ağ servisi değil
- **Etki**: Uzaktan erişim için reverse proxy gerekir

### 14.3. JSONL Persistence

- **Karar**: SQLite yerine append-only JSONL formatı
- **Gerekçe**: Basit, thread-safe (append-only), kolay okunabilir, kolay yedeklenebilir
- **Dezavantaj**: Karmaşık sorgulama yok, lineer tarama

### 14.4. XDG-Uyumlu Yollar

- **Karar**: `~/.config/` ve `~/.local/share/` kullanımı
- **Gerekçe**: Linux standartlarına uygun, backup/restore uyumlu
- **Etki**: Kullanıcı bazlı izolasyon, her kullanıcının kendi config'i

### 14.5. Monolitik API

- **Karar**: `/api/metrics` tek endpoint'te tüm metrikler
- **Gerekçe**: Polling bazlı UI için tek sorgu yeterli, widget ve dashboard aynı endpoint'i kullanır
- **Dezavantaj**: Büyük JSON payload (gereksiz veri transferi)

### 14.6. Fan Curve Self-Heal Muhafazakarlığı

- **Karar**: 3 ardışık sample + cooldown süresi
- **Gerekçe**: Yanlış pozitifleri önlemek, fan curve servisini gereksiz yere başlatmamak
- **Etki**: Gerçek bir arıza durumunda 90 saniye kadar gecikebilir

### 14.7. Process Güvenlik Sınırlamaları

- **Karar**: Sadece `nice` arttırma, asla kill/restart yok
- **Gerekçe**: Sistem kararlılığını korumak, kazara hasarı önlemek
- **Etki**: Kötü amaçlı process'ler durdurulamaz

### 14.8. Kullanıcı Systemd Servisi

- **Karar**: root gerekmez, user session'da çalışır
- **Gerekçe**: Güvenlik, izolasyon, kolay kurulum
- **Etki**: Bazı sistem servisleri için `sudo -n` gerekir

### 14.9. Phase-Based Geliştirme

- **Karar**: Özellikler aşamalı olarak eklendi (Base → Phase 10)
- **Gerekçe**: Her aşama test edilebilir, geriye dönük uyumlu, bağımsız deploy edilebilir
- **Etki**: Config şeması genişledi, ancak eski config'ler her zaman yüklenebilir

### 14.10. Oturum Ortamı Import'u

- **Karar**: Install script, DISPLAY/WAYLAND/XAUTHORITY ortamını systemd'e aktarır
- **Gerekçe**: systemd user servisi, X11/Wayland oturum değişkenlerini miras almaz; nvidia-settings'in çalışması için gereklidir
- **Etki**: Login sonrası servis restart'ı gerekebilir

---

## 15. Dosya İstatistikleri

| Bileşen | Dosya Sayısı | Toplam Satır |
|---------|-------------|--------------|
| Backend core (`server.py`, `config.py`, `constants.py`, `utils.py`, `automation.py`) | 5 | ~4.100 |
| Backend metrics (`cpu.py`, `disk.py`, `gpu.py`, `amd_gpu.py`, `memory.py`, `network.py`, `host.py`) | 7 | ~2.777 |
| Frontend (`index.html`, `app.js`, `styles.css`) | 3 | ~7.285 |
| Widget (`metadata.json`, `main.qml`) | 2 | ~1.593 |
| Test (`test_monitoring_wave.py`) | 1 | 5.645 |
| Doküman (`system-overview.md`, `api-contract.md`) | 2 | ~3.334 |
| Script (`install-widget.sh`, `uninstall-widget.sh`) | 2 | 53 |
| **Toplam** | **23** | **~27.249** |

### 15.1. En Büyük Dosyalar

| Dosya | Satır | % Toplam |
|-------|-------|----------|
| `tests/test_monitoring_wave.py` | 5.645 | %20,7 |
| `static/app.js` | 4.037 | %14,8 |
| `docs/api-contract.md` | 2.997 | %11,0 |
| `backend/server.py` | 2.615 | %9,6 |
| `backend/automation.py` | 2.462 | %9,0 |
| `static/styles.css` | 1.797 | %6,6 |
| `plasmoid/.../main.qml` | 1.570 | %5,8 |
| `static/index.html` | 1.451 | %5,3 |
| `backend/metrics/host.py` | 1.042 | %3,8 |

---

## Ek: Hızlı Başlangıç

```bash
# 1. Projeyi çalıştırma
cd /path/to/LinuxStatusProjem
python3 app.py

# 2. Web dashboard'u açma
# http://127.0.0.1:3580

# 3. Testleri çalıştırma
python3 -m unittest tests.test_monitoring_wave -v

# 4. Widget ve servisi kurma
chmod +x install-widget.sh uninstall-widget.sh
./install-widget.sh

# 5. Servisi kaldırma
./uninstall-widget.sh

# 6. Servis logları
journalctl --user -u linux-status-dashboard.service -n 50 -f
```

## Ek: Sık Kullanılan Komutlar

```bash
# Farklı port ile çalıştırma
python3 app.py --port 3581

# Çevre değişkeni ile çalıştırma
DASHBOARD_HOST=127.0.0.1 DASHBOARD_PORT=3580 python3 app.py

# Sadece belirli bir testi çalıştırma
python3 -m unittest tests.test_monitoring_wave.MonitoringWaveTests.test_collect_metrics_exposes_sanitized_config

# Config dosyasını görüntüleme
cat ~/.config/linux-status-dashboard/config.json

# Veri dosyalarını görüntüleme
ls -la ~/.local/share/linux-status-dashboard/
```

---

> Bu doküman, LinuxStatusProjem sistemini A'dan Z'ye kapsayan tek referans kaynağıdır.  
> Herhangi bir güncelleme veya değişiklik sonrası bu dokümanın da güncellenmesi önerilir.  
> **Son Güncelleme:** 2026-06-11
