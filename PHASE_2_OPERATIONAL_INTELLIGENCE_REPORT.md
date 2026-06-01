# Phase 2 Operational Intelligence Report

## Summary
Phase 2 kapsamında Linux Status Dashboard'a yedi ana özellik eklenmiştir: Doctor/Diagnostics genişletmesi, Smart Alert Sistemi, Health Score modeli, Capability Matrix, Host Exposure Risk Labels, Audit Log Metadata ve Snapshot Export endpoint'i. Tüm backend değişiklikleri Python stdlib ile uyumludur, hiçbir harici bağımlılık eklenmemiştir. Dashboard'a 6 yeni panel eklenmiş, mevcut 109 testin tamamı geçmektedir.

## Project Root
`/home/berkay/Masaüstü/Projeler/LinuxStatusProjem`

## Changed Files
1. `backend/server.py` — Ana değişiklik dosyası. `collect_diagnostics()` fonksiyonuna doctor payload eklendi; `build_doctor_payload()`, `build_doctor_permissions()`, `build_doctor_issues()`, `build_capability_matrix()`, `collect_audit_log_metadata()`, `build_phase2_alerts()`, `build_phase2_alert_item()`, `build_snapshot_payload()`, `command_status_batch()` fonksiyonları eklendi. `GET /api/snapshot` endpoint'i eklendi. `GET /api/audit-log` metadata ile genişletildi. `collect_metrics()` fonksiyonuna `phase2Alerts` alanı eklendi.
2. `backend/metrics/host.py` — `build_exposure_risk_labels()` fonksiyonu eklendi. `collect_network_exposure()` fonksiyonu `riskLabels` alanı ile genişletildi.
3. `backend/constants.py` — `DEFAULT_CONFIG` dashboard kart listesine 5 yeni kart ID'si eklendi: `phase2_alerts`, `doctor_panel`, `capability_matrix`, `exposure_risk`, `audit_log_status`.
4. `static/index.html` — 6 yeni collapsible panel eklendi: Active Alerts, Doctor & Diagnostics, Capability Matrix, Host Exposure Risk Labels, Audit Log Status. Kart toggle kontrolleri eklendi.
5. `static/app.js` — 5 yeni render fonksiyonu eklendi: `renderPhase2Alerts()`, `renderDoctorPanel()`, `renderCapabilityMatrix()`, `renderExposureRisk()`, `renderAuditLogStatus()`. Audit log metadata fetch eklendi.
6. `docs/api-contract.md` — Phase 2 API değişiklikleri ve yeni modeller dokümante edildi.

## Created Files
1. `PHASE_2_OPERATIONAL_INTELLIGENCE_REPORT.md` — Bu dosya.

## Backend Features Added

### 1. Doctor Payload
`GET /api/diagnostics` endpoint'i genişletilerek `doctor` alanı eklendi:
- **commands**: 8 farklı komutun kullanılabilirlik durumu (nvidia-smi, nvidia-settings, sensors, smartctl, systemctl, docker, ss, kpackagetool6)
- **capabilities**: 11 yetenek durumu (nvidiaTelemetry, nvidiaFanWrite, amdTelemetry, sensors, smartHealth, docker, systemdUser, hostExposure, plasmaWidgetTooling, historyPersistence, auditLog)
- **permissions**: Fan yazma izni, session ortamı, servis action boundary, port binding conflict, config/data path yazılabilirliği
- **issues**: Otomatik değerlendirme ile oluşturulan doktor sorunları listesi

### 2. Smart Alert Sistemi
`build_phase2_alerts()` fonksiyonu ile aşağıdaki alert türleri desteklenir:
- Yüksek CPU kullanımı (uyarı: %80+, kritik: %95+)
- Yüksek RAM kullanımı (config threshold'larına göre)
- Yüksek Swap kullanımı (%50+)
- Yüksek Disk kullanımı (config threshold'larına göre)
- Yüksek GPU sıcaklığı (config threshold'larına göre)
- Fan yazma izni yok
- İzlenen servis down
- Audit log büyüme riski

### 3. Health Score
Mevcut `build_system_health()` fonksiyonu korunmuştur. Skor 0-100 aralığındadır. Alert faktörleri, CPU yükü, RAM basıncı, disk basıncı, CPU termal, fan durumu, ping ve load average temel alınarak hesaplanır.

### 4. Capability Matrix
`build_capability_matrix()` ile 11 yetenek için `{available, status, reason}` yapısında veri döndürülür.

### 5. Host Exposure Risk Labels
`build_exposure_risk_labels()` ile her listener için risk etiketi oluşturulur:
- **low**: Loopback bağlantıları (127.0.0.1, ::1)
- **high**: Wildcard bind (0.0.0.0, ::, *) — Docker olmayan
- **medium**: Docker portları, dev servisleri, diğer network-visible listener'lar

### 6. Audit Log Metadata
`collect_audit_log_metadata()` ile dosya boyutu, entry sayısı, rotasyon önerisi, en eski/en yeni entry zaman bilgisi döndürülür.

### 7. Snapshot Export
`GET /api/snapshot` endpoint'i ile hafif, read-only sistem snapshot'ı alınabilir. Ham komut çıktısı veya büyük history dump'ı içermez.

## Dashboard Features Added
Dashboard'a 6 yeni collapsible panel eklenmiştir:
1. **Active Alerts** paneli — phase2 alert'lerini listeler
2. **Doctor & Diagnostics** paneli — komut durumu, izinler, doktor sorunları
3. **Capability Matrix** paneli — sistem yetenek matrisi
4. **Host Exposure Risk Labels** paneli — listener bazında risk etiketleri
5. **Audit Log Status** paneli — audit log metadata
6. **Health Score** mevcut haliyle korunmuştur

Tüm paneller mevcut tasarımla uyumludur, hiçbir widget/plasmoid/QML değişikliği yapılmamıştır.

## API Contract Updates
- `GET /api/diagnostics`: `doctor`, `capabilities` alanları eklendi
- `GET /api/audit-log`: `metadata` alanı eklendi
- `GET /api/metrics`: `phase2Alerts` alanı eklendi
- `GET /api/host-overview`: `networkExposure.riskLabels` alanı eklendi
- `GET /api/snapshot`: Yeni endpoint

## Alert Model
Her alert aşağıdaki alanları içerir:
- `id`, `category`, `severity`, `title`, `message`, `value`, `threshold`, `unit`, `source`
- `firstSeenAt`, `lastSeenAt`, `cooldownSeconds`, `dedupeKey`, `suggestion`, `dismissible`

## Doctor / Diagnostics Model
Doctor payload 4 ana bölümden oluşur: `commands` (8 komut), `capabilities` (11 yetenek), `permissions` (6 kontrol), `issues` (değerlendirme sonucu oluşan sorunlar).

## Health Score Model
Mevcut `{score, status, summary, factors[]}` yapısı korunmuştur. Aynı model `build_snapshot_payload()` içinde `healthScore` olarak kullanılır.

## Capability Matrix
11 yetenek için `{available, status, reason}` yapısı. Hem `doctor.capabilities` hem de üst seviye `capabilities` alanında döndürülür.

## Host Exposure Risk Labels
Her listener için `{risk, reason, port, address, service}` yapısında risk etiketi. `networkExposure.riskLabels` alanında döndürülür.

## Audit Log Metadata
`{exists, totalApproxBytes, entries, rotationRecommended, oldestEntryAt, newestEntryAt}` yapısı. `GET /api/audit-log` yanıtında `metadata` alanında döndürülür.

## Snapshot Endpoint
`GET /api/snapshot` — 9 alanlı JSON: `generatedAt`, `healthScore`, `activeAlerts`, `diagnostics`, `capabilities`, `hostExposure`, `serviceStatus`, `fanControlState`, `systemSummary`. Ham çıktı veya büyük dump içermez.

## Tests
Toplam 109 test bulunmaktadır (önceki 86 temel + 23 yeni Phase 2 testi). Yeni testler:
- Doctor payload: yapı, issue severities, capability matrix shape
- Phase 2 alerts: disk, RAM, fan write, service down, healthy state
- Health score: good, warning, critical, score range
- Host exposure: localhost low, wildcard high, docker medium, empty fallback
- Audit log: no log, with entries, rotation metadata
- Snapshot: top-level fields, no raw command output
- Diagnostics includes doctor
- Metrics includes phase2Alerts

Test komutu: `python3 -m unittest tests.test_monitoring_wave -v`
Test sonucu: **109/109 PASSED** (0 failures, 0 errors)

## Security Notes
- Tüm mevcut güvenlik sınırları korunmuştur
- `build_doctor_issues()` tüm issue'ları `safeToAutoFix: false` olarak işaretler
- Snapshot endpoint'i ham komut çıktısı veya hassas data içermez
- Risk label'ları yalnızca visibility amaçlıdır, aksiyon alınmaz
- Audit log metadata'sı dosya içeriğini (entry body) değil, yalnızca metadata'yı döndürür
- Local-only write guard'ları korunmuştur

## Dependency Notes
Hiçbir harici bağımlılık eklenmemiştir. Tüm değişiklikler Python stdlib ve mevcut HTML/CSS/JS ile uyumludur.

## Remaining Risks
1. Audit log dosyası rotasyonu otomatik değildir, yalnızca metadata ile bildirilir
2. Phase 2 alert'leri bellekte tutulur, disk'e persist edilmez (servis restart'ında sıfırlanır)
3. Risk label'ları yalnızca ss çıktısına dayanır, Docker port eşlemesi her zaman doğru olmayabilir
4. Doctor issue'ları otomatik düzeltme yapmaz (safeToAutoFix=false)
5. Widget/plasmoid/QML dosyalarına dokunulmamıştır, widget phase2 verilerini tüketmez

## Next Recommended Phase
Önerilen sonraki adımlar:
1. **Phase 3 — History & Persistence**: Audit log rotasyonu, alert history persistansı, metric history retention politikası
2. **Phase 4 — Automation Expansion**: Yeni otomasyon kuralları (CPU termal throttling, GPU fan PID kontrolü)
3. **Phase 5 — Widget Sync**: Widget'a phase2 alert ve health score desteği eklenmesi
4. **Phase 6 — Performance**: History verisi için SQLite migrasyonu, büyük dosyalar için streaming
