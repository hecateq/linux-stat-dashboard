# Linux Status Dashboard — System Overview

Bu doküman, `LinuxStatusProjem` içindeki sistemin mevcut durumunu uçtan uca anlatır. Amaç, projeyi ileride güvenle geliştirebilmek için mevcut mimariyi, runtime davranışını, servisleri, widget yapısını ve GPU fan control akışını tek yerde toplamaktır.

---

## 1. Amaç

Proje, yerel Linux masaüstü sistemini izlemek ve KDE Plasma masaüstünde widget olarak göstermek için tasarlanmıştır.

Ana hedefler:
- Sistem sıcaklıklarını (CPU AMD/Intel fallback zinciri, GPU NVIDIA/AMD) göstermek
- RAM / Swap kullanımını göstermek
- Disk kullanımını ve SMART sağlık durumunu göstermek
- GPU telemetrisini (NVIDIA birincil, AMD sysfs/rocm-smi fallback) göstermek
- Fan RPM verisini ve GPU fan control yeteneklerini sunmak
- En çok kaynak tüketen süreçleri (nice ayarlı güvenli süreç önceliği yönetimiyle) göstermek
- Docker container'larının canlı telemetrilerini ve durumlarını listelemek
- Gelişmiş kural motoruyla otomasyon (fan curve self-heal, disk space) ve rolling Z-Score tabanlı anomali algılama kuralları çalıştırmak
- KDE Plasma widget üzerinden hızlı durum takibi ve entegre GPU fan kontrolü sağlamak

---

## 2. Yüksek seviye mimari

Sistem 3 ana parçadan oluşur:

1. **Python Backend (`backend/` paketi & `app.py`)**
   - Yerel HTTP server (`127.0.0.1:3580`)
   - `app.py` başlattığı facade görevi görür, tüm istekleri `backend/server.py` üzerinden yönlendirir.
   - `backend/automation.py` in-memory/on-disk history loglama, Z-Score anomali ve otomasyon kural motorunu çalıştırır.

2. **Web Dashboard**
   - Static HTML/CSS/JS arayüzü (`static/` dizini)
   - Named fan profiles, manual speed slider, docker container listesi, config ve audit logları gösterir.

3. **KDE Plasma 6 widget (plasmoid)**
   - Masaüstüne sabit eklenebilir kompakt QML arayüzü (`plasmoid/com.berkay.linuxstatuswidget/` dizini)
   - `bestCpuTemp()` ile AMD/Intel işlemcilerde en uygun sıcaklık etiketini bulur, `overallLevel()` durumunu doğrudan backend `health.status` değerine bağlar.

---

## 3. Proje dizin yapısı

```text
LinuxStatusProjem/
├── app.py                                  # Backend entry point facade
├── backend/                                # Modular backend package
│   ├── server.py                           # HTTP Server & API routes
│   ├── utils.py                            # OS & process execution utilities
│   ├── config.py                           # JSON configuration & clamp/sanitization
│   ├── constants.py                        # Constants & DEFAULT_CONFIG structure
│   ├── automation.py                       # Rules engine & anomaly detection
│   └── metrics/                            # Metric pollers
│       ├── cpu.py                          # CPU cores & thermal sensors
│       ├── disk.py                         # Storage df & SMART health
│       ├── gpu.py                          # NVIDIA GPU primary telemetry
│       ├── amd_gpu.py                      # AMD GPU fallback (rocm-smi / sysfs)
│       ├── memory.py                       # RAM & Swap allocation
│       ├── network.py                      # NICs & ping probe with timeout config
│       └── host.py                         # Exposure, firewall, ports & docker stats
├── static/                                 # Dashboard web assets
├── plasmoid/com.berkay.linuxstatuswidget/  # KDE Plasma 6 widget
├── systemd/                                # systemd unit configuration
├── tests/                                  # stdlib unittest suite
├── docs/                                   # System overview & design notes
└── .playwright-mcp/                        # Generated QA workspace evidence
```

---

## 4. Backend Mimarisi

### 4.1. Genel Rol
Plain Python stdlib tabanlı HTTP sunucusudur. Harici kütüphane bağımlılığı (`psutil`, `Flask` vb.) bulunmaz.
Güvenlik açısından write API'leri (`POST /api/fan-control`, `POST /api/config`, `POST /api/service-action`) `is_local_client()` kontrolüyle localhost dışındaki ağ isteklerine kapalıdır (HTTP 403 Forbidden).

### 4.2. Donanım Uyumluluğu
- **CPU (AMD & Intel):** CPU sıcaklığı okunurken Ryzen işlemcilerin k10temp (`tctl`, `tdie`) etiketleri, Intel işlemcilerin `package id 0` / `core` etiketleri sırayla taranarak en iyi eşleşen sensör değeri kullanılır.
- **GPU (NVIDIA & AMD):** NVIDIA ekran kartları `nvidia-smi` üzerinden izlenir. Algılanamazsa `amd_gpu.py` modülü üzerinden `rocm-smi` JSON çıktısı veya sysfs fallback (`gpu_busy_percent`, `mem_info_vram_*`, `temp1_input`) ile AMD GPU'lar otomatik taranır.

### 4.3. Kural Motoru & Anomali Algılama
`backend/automation.py` içindeki kural motoru dinamik kural şablonlarını `{ id, label, enabled, unhealthy, trigger_action, audit_action }` yapısında döner:
- **Fan-curve self-heal:** nvidia-fan-curve servisi inaktifse ve GPU sıcaklığı alert eşiğinin üzerindeyse ardışık 3 sample sonrasında servisi yeniden başlatır.
- **Disk space alert:** Herhangi bir disk doluluk oranı `diskCritical` eşiğini aşarsa consecutive hits sonrasında audit log yazar ve alert üretir.
- **Z-Score Anomali Algılama:** Son 15 dakikalık rolling history (30 sample) toplanarak CPU kullanımı veya GPU sıcaklığındaki ani artışlar `Mean + 3*StdDev` formülüyle (3-sigma) algılanıp arayüze yansıtılır.

---

## 5. Backend API Referansı

### 5.1. `GET /api/metrics`
Tüm sistem metriklerini tek büyük bir JSON payload içinde döndürür. Arayüzler ve Widget bu endpoint'i sorgular.
İçerisinde `automation` alanı altında tüm otomasyon kurallarının anlık durum mesajları, limitleri ve tetiklenme bilgileri yer alır.

### 5.2. `GET /api/diagnostics`
Sistemin donanım, servis ve konfigürasyon uygunluğuna ek olarak, Claude Code ve diğer açık kod geliştirici araçlarının (`claude`, `git`, `npm`, `node`, `python3`) kullanılabilirlik durumlarını da raporlayan güvenli bir doctor snapshot'ıdır.

### 5.3. `POST /api/fan-control`
GPU fan hızını manuel sabitlemek veya curve servisini başlatmak için kullanılır. Localhost dışı isteklere kapalıdır.
Manuel hızlar izin verilen sınırlar (`speedRange`) dahilinde otomatik olarak sınırlandırılır (clamp).

### 5.4. `POST /api/config`
Web panel veya widget layout/kart ayarlarını sunucu üzerinde XDG yollarında kalıcı olarak saklar.

### 5.5. `GET /api/automation` (Phase 4)
Automation rule registry, status, cooldown ve recent history. Read-only.

### 5.6. `POST /api/automation/action` (Phase 4)
Localhost-only. Yalnızca `audit_log_rotation` + `run_now` desteklenir.

### 5.7. `GET /api/audit-log/search` (Phase 4)
Audit log arama/filtreleme. `limit`, `type`, `severity`, `q`, `since` parametreleri.

---

## 6. Web Dashboard (`static/`)

Web dashboard responsive ve modüler bir tasarıma sahiptir:
- **Identity & Firewall:** Sunucu kimliği ve listening sockets detayları.
- **Docker Containers:** Docker servisi aktif olduğunda `docker stats` verisini parse ederek aktif container'ların CPU, Bellek ve yüzdelik kullanımlarını gösterir.
- **History & Trends:** CPU, Bellek, Disk I/O ve GPU sıcaklık verilerini sunucuda persist edilen history sample'ları üzerinden görselleştirir.
- **Automation Control Center (Phase 4):** Rule registry, status, suggestions, recent history. `audit_log_rotation` için Run rotation butonu.
- **Audit Explorer (Phase 4):** Audit log arama/filtreleme, type/severity/q filtreleri, rotation status.

---

## 7. KDE Plasma Widget

Masaüstüne pinlenebilen widget iki mod sunar:
- **Collapsed Mode (Özet):** Sunucu genel sağlık durumunu `health.status` değerine göre (healthy, watch, critical) dinamik renk bandıyla ve `bestCpuTemp()` ile AMD/Intel işlemcilerin sıcaklık fallback'leriyle gösterir. Health score chip (0-100), alert sayısı chip'i ve notification sayısı chip'i içerir.
- **Expanded Mode (Detaylı):** Tüm detay kartlarını, preset fan profili butonlarını (`Silent`, `Balanced`, `Performance`, `Extreme`) ve manual fan slider denetimini açar. Ek olarak System Health summary, Active Alerts summary, Notifications summary ve Backend Status kartlarını gösterir.

### Phase 6 — Widget Sync Features

- **Health Score**: Backend `health.score` üzerinden 0-100 skor, status (good/warning/critical) ve kısa özet. Compact modda chip, expanded modda detaylı kart.
- **Alert Badge**: `phase2Alerts` üzerinden aktif alert sayısı, kritik/uyarı ayrımı, en kritik alert başlığı. Backend offline iken gösterilmez.
- **Notification Badge**: `GET /api/notifications?limit=20` üzerinden toplam bildirim sayısı, failed/suppressed sayıları, en son bildirim başlığı. 15 saniyede bir poll edilir. Backend offline iken sessizce başarısız olur.
- **Backend Durumu**: Backend online/offline/degraded tespiti, `isBackendOnline` property'si, son başarılı refresh zamanı, degrade mesajı.
- **Open Dashboard Action**: `Qt.openUrlExternally("http://127.0.0.1:3580")` ile güvenli dashboard açma butonu (expanded modda). Shell komutu kullanılmaz.
- **Offline Guard**: Backend offline iken fan kontrolleri (`showFanCard`) otomatik devre dışı bırakılır. Fan durumu "Backend offline — fan control unavailable" gösterir.
- **Widget Config**: Yeni `showHealthScore`, `showAlertBadge`, `showNotificationBadge`, `showBackendStatus` boolean flag'leri ile özellikler kapatılabilir. Varsayılan `true`. Eski config'lerde bu alanlar yoksa varsayılan kabul edilir.

---

## 8. Test ve Doğrulama

Toplam 209 testlik unittest paketi `tests/test_monitoring_wave.py` altında toplanmıştır (197 mevcut + 12 Phase 6):
```bash
python3 -m unittest tests.test_monitoring_wave -v
```
Bu testler API endpoint korumalarını, sanitize mekanizmasını, disk doluluk ve fan curve otomasyon kurallarını, Phase 2 özelliklerini (doctor payload, smart alerts, health score, capability matrix, exposure risk labels, audit log metadata, snapshot export), Phase 4 özelliklerini (automation rule registry, audit search/filter, automation history persistence), Phase 5 Notification & Response Center özelliklerini (config sanitize, capability detection, history persistence, dispatcher, action handling, API payloads) ve Phase 6 Widget Sync & Compact Status Center özelliklerini (widget config show* flag defaults, backward compatibility, health/phase2Alerts/notifications contract) sahte handler ve mocks yardımıyla test eder.

## 9. Notification & Response Center (Phase 5)

Phase 5, bildirim yönetimi ve kullanıcı yanıt mekanizmasını ekler:

### Notification Policy Config
- `~/.config/linux-status-dashboard/config.json` → `config.notifications`
- notifications.enabled: false (varsayılan), desktop.enabled: false (varsayılan)
- dashboard.enabled: true (varsayılan), minSeverity: warning
- Cooldown/dedupe (default 900s), quiet hours, category filters
- Geçersiz değerler güvenli varsayılana normalize edilir

### Desktop Notification Capability Detection
- Otomatik keşif: notify-send → kdialog → qdbus → dbus-send
- Config override: `desktop.command = "notify-send"` veya `"disabled"`
- Diagnostics'te `capabilities.desktopNotifications` alanı

### Notification History
- JSONL formatında persist: `~/.local/share/linux-status-dashboard/notifications.jsonl`
- Max 500 kayıt, bozuk satırlar atlanır, restart korunur
- Model: id, alertId, dedupeKey, category, severity, title, message, channel, status, createdAt, sentAt, cooldownUntil

### Health Timeline (Phase 10)
- JSONL formatında persist: `~/.local/share/linux-status-dashboard/health-timeline.jsonl`
- Max 1000 kayıt (yapılandırılabilir), bozuk satırlar atlanır, restart korunur
- Dedup: Aynı refresh cycle'ında aynı kayıt tekrar yazılmaz
- Model: timestamp, score, status, activeAlerts, criticalAlerts, warningAlerts, storageWarnings, notificationFailures, slowCollectors[], failedCollectors[], summary

### API Endpoint
- `GET /api/health-timeline` — limit/status filtreleme, read-only, path sanitize

### API Endpoints
- `GET /api/notifications` — status/severity/limit filtreleme, policy + capability
- `POST /api/notifications/action` — dismiss/snooze/mark_read (localhost-only)
- `POST /api/notifications/test` — test bildirimi (localhost-only)

### Güvenlik
- Desktop notifications default off
- Safe arg list (shell=True yok)
- Title/message length clamping
- Unknown action/id safe errors
- Cooldown/dedupe spam prevention

---

## Phase 7 — Config UI Expansion & Settings Control Center

### Amaç
Web dashboard'a merkezi bir Settings Control Center paneli ekleyerek widget visibility, notification policy, audit rotation policy, automation preferences ve dashboard card visibility yönetimini tek bir yerden yapılabilir hale getirir.

### Settings Control Center Paneli
- `controls` workspace'inde `settings_control_center` paneli
- Collapsible, varsayılan kapalı
- Save / Reload / Enable All / Disable All / Reset Defaults aksiyon butonları
- Config status (path, data path, version) gösterimi

### Widget Visibility Settings
- `config.widget.showHealthScore`, `showAlertBadge`, `showNotificationBadge`, `showBackendStatus` checkbox'ları
- Backend `sanitize_config()` üzerinden normalize edilir
- Varsayılan: tümü `true`

### Notification Policy Settings
- `config.notifications` altındaki tüm alanlar UI'dan düzenlenebilir
- enabled/disabled toggle, desktop/dashboard channel, command selector, minSeverity, cooldown, quiet hours, categories
- Desktop notifications default off (opt-in)

### Audit Rotation Policy Settings
- `config.audit.rotation` — enabled, mode (suggested/manual/automatic), maxBytes, maxEntries, keepArchives
- Automatic mode seçildiğinde UI uyarı gösterir

### Automation Preferences UI
- `config.automation.ui.showSuggestions` ve `showRecentHistory`
- Varsayılan: her ikisi de `true`

### Dashboard Card Visibility Manager
- Mevcut dashboard card listesini yansıtan toggle grid
- Enable All / Disable All / Reset Defaults butonları
- Değişiklikler `POST /api/config` ile kaydedilir

### Backend Değişiklikleri
- `backend/constants.py`: `settings_control_center` kart ID, `automation.ui` config defaults
- `backend/config.py`: `automation.ui` sanitize
- `backend/server.py`: POST /api/config yanıtına `changed` array

### API Contract
- `GET /api/config` — yeni alanlarla genişletildi (backward-compatible)
- `POST /api/config` — yanıta `changed` field eklendi
- Yeni endpoint eklenmedi

### Test Coverage
- 21 yeni test: config sanitize regression, save/load, POST validation, card sanitize
- Toplam test sayısı: 230 (Phase 7 sonrası)

---

## 10. Phase 8 — Performance & History Dashboard

### Amaç
Sistemdeki JSONL storage dosyalarının durumunu izlemek, history verisini dışa aktarmak ve ilgili API endpoint'lerine performans metadata'sı eklemek.

### Yeni Endpoint'ler
1. **`GET /api/storage-status`** — Tüm JSONL storage dosyalarının özeti (metric history, alert history, notification history, automation history, audit log, audit archives)
2. **`GET /api/export/history`** — History verisini JSON formatında dışa aktarma

### Varolan Endpoint Değişiklikleri
1. **`GET /api/audit-log/search`** — Response'a `performance` alanı eklendi (scannedApproxLines, scanLimit, truncatedDueToScanLimit, sizeWarning)
2. **`GET /api/events`** — Response'a `sourcesReturned` ve `scanLimited` metadata alanları eklendi
3. **`GET /api/snapshot`** — Response'a `storageSummary` alanı eklendi (özet, raw dump yok)
4. **`inspect_config_state()`** — configPath, dataPath, storageStatusSummary, historyConfigSummary, lastChangedSections, defaultsNote alanları eklendi

### History Config
- `config.history.metrics.maxSamples` (10-10000, default 720)
- `config.history.metrics.retentionSeconds` (60-86400, default 3600)
- `config.history.metrics.sizeWarningBytes` (1MB-100MB, default 5MB)
- `alerts.maxRecords` (10-10000, default 500)
- `alerts.resolvedRetentionDays` (1-365, default 7)
- `notifications.maxRecords` (10-10000, default 500)
- `automation.maxRecords` (10-10000, default 500)

### Dashboard UI
- **History Management Panel** (Deep Dive workspace): Storage status, size warning, retention policy
- **Export Center**: Type select (metrics/alerts/notifications/automation/audit/events), format select (json), limit input, export button, download JSON
- **Settings UI Cleanup**: Dashboard card toggles ve Settings Control Center arasında çift yönlü senkronizasyon

### Backend Değişiklikleri
- `backend/constants.py`: Yeni config alanları, yeni kart ID `history_management`
- `backend/config.py`: History/alert/notification/automation config normalizasyonu
- `backend/server.py`: `build_storage_status_payload()`, `build_history_export_payload()`, endpoint'ler, snapshot güncellemesi
- `backend/automation.py`: Audit search ve events performans metadata

### Test Coverage
- 28 yeni test: history config, storage status, export, audit/events performance, snapshot, config status, frontend selectors
- Toplam test sayısı: 258 (Phase 8 sonrası)

---

## 11. Phase 10 — Metrics Engine Performance & System Health Timeline

Phase 10, backend performans izleme ve sistem sağlık geçmişi altyapısını ekler:

- **Collector Timing Instrumentation**: `collect_with_timing()` wrapper'ı ile her metrik toplayıcının süresi `time.monotonic()` ile ölçülür. Sonuçlar `/api/metrics` yanıtındaki `collectorPerformance` alanında döner.
- **Safe Error Handling**: Hata durumunda safe fallback, 120 karakterle sınırlı hata mesajı, raw stack trace yok.
- **Cache Status**: `cacheStatus` alanı ping ve host overview cache durumunu gösterir.
- **Health Timeline Persistence**: JSONL dosyasına health skoru geçmişi yazılır, startup'ta yüklenir. Dedup, corrupt satır atlama, max kayıt limiti.
- **GET /api/health-timeline**: Read-only endpoint ile limit ve status filtresi destekli sorgulama.
- **Dashboard Panels**: Metric Performance (kolektör süreleri, cache durumu) ve Health Timeline (sağlık skoru geçmişi) panelleri.
- **Fan Diagnostics**: Mevcut fan_control verisinden türetilen gelişmiş teşhis bilgileri (telemetryReadable, writeAllowed, providerAvailability, permissionSuggestion).
- **Config**: `config.performance.slowCollectorThresholdMs/metricsPerformanceEnabled` ve `config.healthTimeline.enabled/maxRecords`.
- **Backward-compatible**: Yeni alanlar isteğe bağlı, eski config'ler hatasız yüklenir.
- Toplam test sayısı: 316 (Phase 10 sonrası)

## 12. Phase 9 — Dashboard UX Polish & Information Architecture

### Amaç
Dashboard kullanıcı deneyimini iyileştirmek: bilgi mimarisini netleştirmek, görsel hiyerarşiyi standartlaştırmak, boş/yükleniyor/hata durumlarını tutarlı hale getirmek, erişilebilirliği temel düzeyde artırmak.

### Dashboard IA Değişiklikleri
- **Workspace yeniden adlandırma**: Overview (triaj), Operations (canlı telemetri + fan kontrol), History (log/export/denetim), Settings (yapılandırma)
- Panel ID'leri korundu (`data-panel` değerleri değişmedi)
- Kart görünürlük yapılandırması geriye uyumlu

### Yeni Bileşenler
- **Status Header**: Sağlık skoru, alert sayısı, backend durumu, notification özeti, storage uyarıları, son refresh zamanı
- **Helper Fonksiyonlar**: `createEmptyState()`, `createLoadingState()`, `createErrorState()`, `safeRender()`, `truncateText()`
- **Contrast-aware badge renkleri**: `#86efac` (ok), `#fcd34d` (warn), `#fda4af` (danger)

### UX İyileştirmeleri
- Settings Control Center: net alt bölümler, Save/Reload butonları, değişen bölüm bildirimi, audit otomatik mod uyarısı
- History Management: okunabilir storage durumu, Export Center'da büyük JSON'ı DOM'da göstermeme, download-ready state
- Audit Explorer: kompakt filtreler, performans uyarısı, kırpılmış payload gösterimi
- Notification Center: sadeleştirilmiş politika özeti, tutarlı badge'ler, dismiss/snooze yalnızca uygun yerlerde

### Accessibility
- Collapsible toggle butonlarına dinamik `aria-label` (panel başlığına göre)
- Mevcut `aria-expanded`/`aria-controls` korundu
- Badge metin kontrastı iyileştirildi

### Backend Değişiklikleri
- Yeni endpoint eklenmedi
- API şekli değişmedi
- Config şeması değişmedi

### Test Coverage
- 27 yeni test: page nav yapısı, panel varlığı, card ID regression, status header seçicileri, settings/history/operations seçicileri, helper fonksiyonları, a11y, CSS varlığı, JS syntax kontrolü, critical DOM ID regression, panel structure tests
- Toplam test sayısı: 316 (Phase 10 sonrası)
