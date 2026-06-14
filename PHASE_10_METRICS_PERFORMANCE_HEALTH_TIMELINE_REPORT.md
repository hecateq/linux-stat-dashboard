# Phase 10 Metrics Performance & Health Timeline Report

## Summary
Phase 10, Metrics Engine Performance & System Health Timeline, backend performans izleme ve sistem sağlık geçmişi altyapısını ekler. `collect_with_timing()` wrapper'ı ile her metrik toplayıcının süresi ölçülür, `collectorPerformance` alanı `/api/metrics` yanıtına eklenir. Sistem sağlık skoru geçmişi JSONL dosyasına persist edilir ve `GET /api/health-timeline` endpoint'i ile okunabilir. Fan kontrol teşhis bilgileri genişletilir. Dashboard'a iki yeni panel eklenir: Metric Performance ve Health Timeline.

## Project Root
`/home/berkay/Masaüstü/Projeler/LinuxStatusProjem`

## Changed Files
| File | Değişiklik |
|---|---|
| `backend/constants.py` | Health timeline sabitleri, performans config varsayılanları, dashboard kart listesine `metric_performance` ve `health_timeline` eklendi |
| `backend/config.py` | `sanitize_config()` içinde `performance` ve `healthTimeline` bölüm validasyonu eklendi |
| `backend/server.py` | `collect_with_timing()`, `build_collector_performance()`, `build_fan_diagnostics()`, health timeline persistence, `GET /api/health-timeline` endpoint, `collect_metrics()` içinde timing wrapper, `cacheStatus`, snapshot `metricPerformanceSummary`/`healthTimelineSummary` |
| `static/index.html` | `metric_performance` ve `health_timeline` HTML panelleri |
| `static/app.js` | `renderMetricPerformance()`, `renderHealthTimeline()` fonksiyonları, `loadMetrics()` içinde paralel health-timeline fetch |
| `tests/test_monitoring_wave.py` | 31 yeni Phase 10 testi eklendi |
| `docs/api-contract.md` | Phase 10 API değişiklikleri dokümante edildi |
| `README.md` | Phase 10 özellikleri eklendi |

## Created Files
| File | Açıklama |
|---|---|
| `PHASE_10_METRICS_PERFORMANCE_HEALTH_TIMELINE_REPORT.md` | Bu rapor |

## Backend Features Added

### 1. Safe Collector Wrapper (`collect_with_timing`)
```python
def collect_with_timing(
    collector_id: str, label: str, fn: Any,
    fallback: Any = None, slow_threshold_ms: float = 2000.0,
) -> tuple[dict[str, Any], Any]:
```
- Zamanlama için `time.monotonic()` kullanır
- Hata durumunda safe fallback döner, raw stack trace içermez
- Yavaş collector'ları eşik değerine göre işaretler
- Tuple olarak `(collector_item, result)` döner

### 2. Collector Performance Builder
```python
build_collector_performance(items, slow_threshold_ms, generated_at)
```
- Toplam süre, yavaş/başarısız collector listeleri
- `generatedAt`, `totalDurationMs`, `slowCollectorThresholdMs`, `collectors[]`

### 3. Health Timeline Persistence
- JSONL: `~/.local/share/linux-status-dashboard/health-timeline.jsonl`
- In-memory `_HEALTH_TIMELINE` listesi + JSONL dosya
- Dedup: Aynı refresh cycle'ında aynı kayıt tekrar yazılmaz
- Corrupt satırlar yüklenirken atlanır
- Max kayıt limiti (varsayılan 1000)

### 4. Health Timeline Endpoint (`GET /api/health-timeline`)
- Parametreler: `limit` (max 1000), `status` (good|warning|critical)
- Yanıt: `generatedAt`, `summary{total,returned,critical,warning,good}`, `retention{maxRecords,storagePath}`, `items[]`
- Read-only, hassas veri içermez, path sanitize edilir

### 5. Metrics Performance Endpoint Decision
**Karar:** Ayrı `/api/metrics-performance` endpoint'i eklenmedi. `collectorPerformance` doğrudan `/api/metrics` içine yerleştirildi. Gerekçe: Timing verisi ana metriklerle birlikte toplanıyor; ayrı endpoint ek yük ve senkronizasyon sorunu yaratırdı.

### 6. Fan Control Diagnostics Enhancement
`build_doctor_permissions()` çıktısına `fanControlDiagnostics` eklendi:
- `telemetryReadable`, `writeAllowed`, `lastError`, `mode`, `profile`
- `providerAvailability{nvidiaSettings, nvidiaSmi}`
- `permissionSuggestion`, `offlineActionDisabledReason`

### 7. Snapshot Enhancement
- `metricPerformanceSummary`: `{totalDurationMs, slowCollectorCount, failedCollectorCount}`
- `healthTimelineSummary`: `{totalRecords, criticalRecords, maxRecords}`
- Sadece özet, raw dump yok

## Dashboard Features Added

### Metric Performance Panel (`metric_performance`)
- Panel ID: `metric_performance`
- Summary: Toplam süre, yavaş/başarısız collector sayısı
- Stats: Duration, collector sayısı, eşik, zaman damgası
- Collector listesi: Her collector için durum badge, süre, hata mesajı, cache bilgisi
- Cache Status: ping ve hostOverview cache durumu

### Health Timeline Panel (`health_timeline`)
- Panel ID: `health_timeline`
- Summary: Toplam kayıt, kritik/uyarı/iyi dağılımı
- Meta: Total, returned, critical/warning/good sayıları, max records, storage path
- Records list: Skor, durum badge, aktif alert sayısı, başarısız/yavaş collector sayısı, zaman damgası, özet

## Collector Performance
Her metrik toplayıcı `collect_with_timing()` ile sarılır:
- **Timing:** `time.monotonic()` ile ölçüm, milisaniye hassasiyet
- **Status:** `ok` (normal), `slow` (eşik aşıldı), `failed` (hata), `skipped` (atlandı)
- **Hata yönetimi:** Hata mesajı 120 karakterle sınırlı, raw stack trace yok
- **Fallback:** Her collector için güvenli varsayılan değer tanımlı

Kollektör ID'leri: `cpu`, `memory`, `disk`, `disk_io`, `network`, `gpu`, `gpu_processes`, `temperatures`, `fans`, `processes`, `top_processes`, `services`, `host_overview`, `ping`, `power`, `alerts`, `automation`, `heartbeats`.

## Cache Status
- `cacheStatus` alanı `/api/metrics` yanıtına eklendi
- Ping cache: `cached`, `cacheAgeSeconds`, `cacheTtlSeconds`
- Host overview cache: `cached`, `cacheAgeSeconds`, `cacheTtlSeconds` — `build_host_overview_payload()` meta alanından alınır
- Eksik/boş durumda graceful empty object döner
- **Fix:** `cacheStatus.hostOverview` artık `_host_overview_cache` placeholder'ı yerine `build_host_overview_payload()`'dan gerçek `meta.cached`, `meta.cacheAgeSeconds`, `meta.refreshSeconds` değerlerini kullanır.

## Health Timeline Persistence
- **Dosya:** `~/.local/share/linux-status-dashboard/health-timeline.jsonl`
- **Format:** JSONL, her satır bir health timeline kaydı
- **Max kayıt:** Varsayılan 1000 (yapılandırılabilir)
- **Dedup:** Aynı refresh cycle'ında aynı kayıt sadece bir kez yazılır
- **Corrupt satır:** `_load_health_timeline_from_disk()` JSON parse hatası olan satırları atlar
- **Startup yükleme:** `main()` içinde `_load_health_timeline_from_disk()` çağrılır
- **Kayıt yapısı:** `timestamp`, `score`, `status`, `activeAlerts`, `criticalAlerts`, `warningAlerts`, `storageWarnings`, `notificationFailures`, `slowCollectors[]`, `failedCollectors[]`, `summary`

## Health Timeline Endpoint
- **Path:** `GET /api/health-timeline`
- **Parametreler:**
  - `limit`: int, varsayılan 100, max 1000
  - `status`: string, `good` | `warning` | `critical` (opsiyonel filtre)
- **Yanıt:**
  ```json
  {
    "generatedAt": 1717000000,
    "summary": { "total": 50, "returned": 50, "critical": 2, "warning": 5, "good": 43 },
    "retention": { "maxRecords": 1000, "storagePath": "~/.local/share/..." },
    "items": [...]
  }
  ```
- **Güvenlik:** Read-only, path sanitize, hassas veri yok

## Metrics Performance Endpoint
Ayrı endpoint eklenmedi. Collector timing verisi `/api/metrics` içindeki `collectorPerformance` alanına yerleştirildi.

## Fan Control Diagnostics
`build_fan_diagnostics()` fonksiyonu ile mevcut fan_control dict'inden türetilir:
- `telemetryReadable`: Fan telemetrisi okunabiliyor mu?
- `writeAllowed`: Fan yazma izni var mı?
- `lastError`: Son hata mesajı
- `mode`: Mevcut fan modu (curve/manual/unavailable)
- `profile`: Aktif profil
- `providerAvailability`: nvidia-settings/nvidia-smi kullanılabilirliği
- `permissionSuggestion`: Yazma izni yoksa öneri
- `offlineActionDisabledReason`: Donanım yoksa açıklama

Fan yazma davranışı/sudo/aksiyon değişmez. Sadece teşhis görünürlüğü artırıldı.

## Snapshot Updates
`GET /api/snapshot` yanıtına iki yeni özet alanı eklendi:
- `metricPerformanceSummary`: `totalDurationMs`, `slowCollectorCount`, `failedCollectorCount`
- `healthTimelineSummary`: `totalRecords`, `criticalRecords`, `maxRecords`
- Sadece özet, raw dump yok (collectors[] veya items[] içermez)

**Fix:** `metricPerformanceSummary` artık modül-seviyesi `_LAST_COLLECTOR_PERFORMANCE` değişkenini kullanır. Her `collect_metrics()` çağrısı sonunda güncellenir. `build_snapshot_payload()` bu snapshot'ı okur. Eğer hiç `collect_metrics()` çağrılmamışsa (örneğin backend yeni başladıysa) güvenli sıfır değerler döner.

## Config Updates
### performance (Phase 10)
```json
{
  "performance": {
    "slowCollectorThresholdMs": 2000,
    "metricsPerformanceEnabled": true
  }
}
```
- `slowCollectorThresholdMs`: 100–30000 arası clamp, varsayılan 2000ms
- `metricsPerformanceEnabled`: boolean

### healthTimeline (Phase 10)
```json
{
  "healthTimeline": {
    "enabled": true,
    "maxRecords": 1000
  }
}
```
- `maxRecords`: 10–10000 arası clamp
- Geçersiz değerler güvenli aralığa clamp edilir
- Eski config'ler hatasız yüklenir, eksik alanlar varsayılanla doldurulur

## Tests
31 yeni test eklendi (toplam 316 test, 285 orijinal + 31 yeni):

| Test | Kapsam |
|---|---|
| `test_collect_with_timing_ok_status` | Normal tamamlama |
| `test_collect_with_timing_failed_status` | Hata durumu ve fallback |
| `test_collect_with_timing_slow_threshold` | Yavaş eşik işareti |
| `test_collect_with_timing_no_raw_traceback` | Raw stack trace yok |
| `test_build_collector_performance_shape` | Payload yapısı |
| `test_collector_performance_in_collect_metrics` | `/api/metrics` entegrasyonu |
| `test_cache_status_in_collect_metrics` | Cache status varlığı |
| `test_health_timeline_append_and_read` | Yazma/okuma |
| `test_health_timeline_duplicate_spam_prevention` | Dedup |
| `test_health_timeline_corrupt_line_skip` | Corrupt satır atlama |
| `test_health_timeline_max_records` | Max kayıt limiti |
| `test_health_timeline_build_record_shape` | Kayıt yapısı |
| `test_build_health_timeline_payload_shape` | Payload yapısı |
| `test_build_health_timeline_payload_limit_clamp` | Limit clamping |
| `test_build_health_timeline_payload_status_filter` | Status filtre |
| `test_build_health_timeline_payload_empty` | Boş durum |
| `test_build_health_timeline_payload_path_sanitize` | Path sanitize |
| `test_build_fan_diagnostics_shape` | Fan diyagnostik yapısı |
| `test_build_fan_diagnostics_no_hardware` | Donanım yok |
| `test_snapshot_metric_performance_summary_reflects_last_perf` | Snapshot metricPerformanceSummary reflects last collector perf |
| `test_snapshot_metric_performance_summary_unavailable` | Snapshot metricPerformanceSummary safe zero shape when unavailable |
| `test_snapshot_has_health_timeline_summary` | Snapshot healthTimelineSummary |
| `test_sanitize_config_includes_performance_defaults` | Config varsayılanları |
| `test_sanitize_config_clamps_performance_threshold` | Config clamping |
| `test_sanitize_config_includes_health_timeline_defaults` | Config varsayılanları |
| `test_sanitize_config_clamps_health_timeline_max_records` | Config clamping |
| `test_dashboard_cards_include_phase10_panels` | Dashboard kart ID'leri |
| `test_app_js_node_check` | JS syntax doğrulama |
| `test_index_html_contains_phase10_panels` | HTML panel varlığı |
| `test_metric_performance_render_functions_exist` | JS render fonksiyonları |
| `test_metric_performance_panel_ids_exist` | HTML element ID'leri |
| `test_health_timeline_panel_ids_exist` | HTML element ID'leri |

## Frontend Validation
- `node --check static/app.js` — JS syntax hatasız
- `index.html` tüm gerekli panel ID'lerini içerir
- `app.js` `renderMetricPerformance()` ve `renderHealthTimeline()` fonksiyonlarını içerir
- Panel ID'leri: `metric-performance-summary`, `metric-performance-stats`, `metric-performance-collectors`, `metric-performance-cache`, `health-timeline-summary`, `health-timeline-meta`, `health-timeline-records`

## Security Notes
- Health timeline storage path sanitize edilir (`~/...` formatı)
- `GET /api/health-timeline` read-only, hassas veri içermez
- `collect_with_timing()` hata mesajları 120 karakterle sınırlı, raw stack trace yok
- Fan diagnostics mevcut veriden türetilir, yeni güvenlik açığı oluşturmaz
- Localhost-only guards korunur
- Servis allowlist genişletilmez

## Dependency Notes
- Yeni external bağımlılık eklenmedi
- Tüm değişiklikler Python stdlib ile yapıldı
- JSONL persistence için ek kütüphane gerekmez
- Frontend değişiklikleri saf JavaScript, framework gerekmez

## Remaining Risks
1. **Collector timing overhead**: `collect_with_timing` wrapper try/except ve time.monotonic() ekler. Overhead < 0.1ms, çok hızlı collector'larda okuma gürültüsü olabilir.
2. **Health timeline dedup**: Aynı health durumu değişmezse sadece ilk kayıt yazılır. Sürekli aynı durumda seyrek kayıt oluşabilir.
3. **JSONL file growth**: Max 1000 kayıt limitine rağmen dosya boyutu zamanla artabilir. Şu an için sadece max satır bazlı kesme var, boyut bazlı kesme yok.
4. **Provider availability detection**: `build_fan_diagnostics()` içindeki `nvidiaSettings`/`nvidiaSmi` availability bilgisi `curveService` ve `fanIds` varlığına göre belirlenir — kesin binary yoklaması yapılmaz.

## Next Recommended Phase
Önerilen sıradaki faz: **Phase 11 — WebSocket Real-Time Updates & Metric Streaming**
- SSE veya WebSocket ile push-based metric güncellemeleri
- Long-polling yerine anlık bildirim
- Daha düşük gecikmeli dashboard güncellemeleri
- Health timeline için real-time events
- Collector performans anormallikleri için otomatik uyarılar
