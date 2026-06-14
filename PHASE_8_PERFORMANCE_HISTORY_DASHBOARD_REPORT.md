# Phase 8 Performance & History Dashboard Report

## Summary

Phase 8 adds performance metadata to existing endpoints, storage status monitoring, history export capabilities, History Management dashboard panel, Export Center UI, and Settings UI cleanup. 28 new tests bring the total to 258, all passing.

## Project Root

`/home/berkay/Masaüstü/Projeler/LinuxStatusProjem`

## Changed Files

| Dosya | Değişiklik |
|---|---|
| `backend/constants.py` | Yeni kart ID `history_management`; yeni config defaults `history.metrics.*`, `alerts.maxRecords/resolvedRetentionDays`, `notifications.maxRecords`, `automation.maxRecords` |
| `backend/config.py` | `sanitize_config()` içinde history/alert/notification/automation config normalizasyonu eklendi |
| `backend/server.py` | Yeni endpoint'ler: `GET /api/storage-status`, `GET /api/export/history`. Yeni fonksiyonlar: `_jsonl_storage_summary()`, `build_storage_status_payload()`, `build_history_export_payload()`. `inspect_config_state()` genişletildi. `build_snapshot_payload()` içine `storageSummary` eklendi. |
| `backend/automation.py` | `build_audit_search_payload()`: performance metadata (scannedApproxLines, scanLimit, truncatedDueToScanLimit, sizeWarning). `build_events_payload()`: sourcesReturned/scanLimited metadata. Duplicate `line.strip()` temizlendi. |
| `static/index.html` | Yeni panel: `history_management` (storage status + history retention controls + export center). Yeni kart toggle: `history_management`. History retention düzenleme kontrolleri (maxSamples, retentionSeconds, sizeWarningBytes). |
| `static/app.js` | Yeni fonksiyonlar: `renderHistoryManagement()`, `renderHistoryManagementFallback()`, `renderHistoryRetentionSettings()`. Export button/download handler. Settings UI sync (bidirectional card toggle sync via `syncCardTogglesFromCC()`). `loadMetrics()` döngüsüne storage-status fetch eklendi. History retention save handler. |
| `tests/test_monitoring_wave.py` | 28 yeni test (Phase 8). Storage status path sanitization assertionları eklendi. Snapshot testi sağlamlaştırıldı. |
| `docs/api-contract.md` | Güncellendi — Phase 8 endpoint contract'ları |
| `README.md` | Güncellendi — Phase 8 bölümü eklendi |
| `docs/system-overview.md` | Güncellendi — Phase 8 bölümü eklendi |

## Created Files

- `PHASE_8_PERFORMANCE_HISTORY_DASHBOARD_REPORT.md` — bu rapor

## Backend Features Added

1. **Storage Status Endpoint** (`GET /api/storage-status`): JSONL storage dosyalarının özetini döndürür. Metric history, alert history, notification history, automation history, audit log ve audit archive'ler için ayrı ayrı metadata sağlar. Eksik dosyaları graceful handling, bozuk satırları atlar.

2. **History Export Endpoint** (`GET /api/export/history`): Seçilen tip (metrics/alerts/notifications/automation/audit/events) ve formatta (json) history verisini dışa aktarır. Limit parametresi max 5000 clamp. Audit payload'ları özetlenir/truncate edilir, ham komut çıktısı döndürülmez.

3. **Audit Search Performance Guard**: `build_audit_search_payload()` response'una `performance` alanı eklendi: scannedApproxLines, scanLimit, truncatedDueToScanLimit, sizeWarning. Büyük log dosyalarında scan limit uygulanır (limit * 10 satır).

4. **Events Performance Guard**: `build_events_payload()` response'una `sourcesReturned` (her kaynaktan kaç kayıt alındığı) ve `scanLimited` (limit aşıldıysa true) alanları eklendi.

5. **Snapshot Enhancement**: `build_snapshot_payload()` artık `storageSummary` alanı içerir (totalStores, totalEntries, warnings, critical — sadece özet, raw dump yok).

6. **Config Status Enhancement**: `inspect_config_state()` yeni alanlar: configPath, dataPath, storageStatusSummary, historyConfigSummary, lastChangedSections, defaultsNote.

## Dashboard Features Added

- **History Management Panel**: Deep Dive workspace'inde collapsible panel. Storage item status, size warnings, retention policy, audit archive count, export buttons.
- **Export Center**: Type select (metrics/alerts/notifications/automation/audit/events), Format select (json), Limit input (1-5000), Export button, Download JSON button. Large exports (>50000 chars) truncated in preview.

## Settings UI Cleanup

Dashboard card toggle duplication fix — `#dashboard-card-toggles` ve `#settings-cc-dashboard-cards` arasında **çift yönlü** senkronizasyon sağlandı:

- **CC → Dashboard**: Settings Control Center toggle değişince `syncCardTogglesFromCC()` çağrılır. Bu fonksiyon tüm CC toggles'ları okur, `#dashboard-card-toggles` elementindeki checkbox'ları günceller ve `applyCardVisibility()` ile panel görünürlüğünü günceller.
- **Dashboard → CC**: `#dashboard-card-toggles` değişince event handler tüm dashboard toggles'ları okur, görünürlüğü günceller ve `#settings-cc-dashboard-cards` elementindeki tüm checkbox'ları senkronize eder.
- Enable All / Disable All / Reset Defaults her iki listeyi de `syncCardTogglesFromCC()` üzerinden günceller.
- `syncCardTogglesFromCC()` fonksiyonu tüm CC checkbox'larını okur, dashboard checkbox'larını günceller, görünür kart setini hesaplar ve `applyCardVisibility()` çağırır.
- Config kaydı sonrası frontend state'i backend'den normalize edilmiş duruma göre güncellenir.
- Yeni backend endpoint eklenmedi (mevcut POST /api/config kullanılır).

## History Config

Backward-compatible config alanları eklendi:

```json
{
  "history": {
    "metrics": {
      "maxSamples": 720,
      "retentionSeconds": 3600,
      "sizeWarningBytes": 5242880
    }
  },
  "alerts": {
    "maxRecords": 500,
    "resolvedRetentionDays": 7,
    ...
  },
  "notifications": {
    "maxRecords": 500,
    ...
  }
}
```

- `config.automation.maxRecords`: 500 (varsayılan)
- Tüm alanlar `sanitize_config()` içinde clamp ile güvence altına alınmıştır
- Eski config'lerde bu alanlar yoksa varsayılan değerler kullanılır
- Geçersiz/çok düşük/çok yüksek değerler güvenli aralığa clamp'lenir

## Storage Status Endpoint

`GET /api/storage-status` — 6 storage türünü analiz eder. **Tüm dosya yolları sanitize edilmiştir**; mutlak `/home/...` yolları yerine `~/.local/share/...` formatında görüntülenir. Bu, kullanıcı gizliliği ve güvenlik denetimi gereğidir.

| Store ID | Kaynak | Label |
|---|---|---|
| `history` | `~/.local/share/linux-status-dashboard/history.jsonl` | Metric History |
| `alerts` | `~/.local/share/linux-status-dashboard/alerts.jsonl` | Alert History |
| `notifications` | `~/.local/share/linux-status-dashboard/notifications.jsonl` | Notification History |
| `automation-history` | `~/.local/share/linux-status-dashboard/automation-history.jsonl` | Automation History |
| `actions` | `~/.local/share/linux-status-dashboard/actions.log` | Audit Log |
| `audit_archives` | `~/.local/share/linux-status-dashboard/` | Audit Archives |

Her storage için: exists, approxBytes, entries, maxEntries, sizeWarning, retentionPolicy, oldestEntryAt, newestEntryAt.

Toplam: totalStores, totalEntries, warnings, critical.

Dosyalar satır satır okunur, bozuk satırlar atlanır, büyük dosyalarda tam bellek yüklemesi yapılmaz.

## History Export Endpoint

`GET /api/export/history?type=metrics&format=json&limit=500`

- Desteklenen tipler: metrics, alerts, notifications, automation, audit, events
- Desteklenen format: json (CSV opsiyonel olarak eklenmedi — güvenlik riski oluşturmaz ancak mevcut JSON altyapısıyla uyumlu değil)
- Limit: varsayılan 500, max 5000 clamp
- Audit export: payload alanları özetlenir, `_` prefix'li alanlar atlanır, uzun string'ler truncate edilir
- Invalid type/format: safe error mesajı

## History Management Panel

Deep Dive workspace'inde `history_management` paneli:
- Storage status items (her JSONL dosyası için)
- Size warning gösterimi
- Retention policy
- Audit archive count
- **History Retention Settings**: `history.metrics.maxSamples`, `history.metrics.retentionSeconds`, `history.metrics.sizeWarningBytes` için sayısal input kontrolleri. Değişiklikler mevcut `POST /api/config` endpoint'i üzerinden kaydedilir. Backend `sanitize_config()` tarafından clamp/safe normalization uygulanır. Yeni endpoint eklenmedi.
- Export buttons
- Graceful backend unavailable fallback

## Audit Search Performance Guard

`build_audit_search_payload()` artık:
- `scan_limit = limit * 10` maksimum satır tarar
- `scannedApproxLines`: taranan satır sayısı
- `scanLimit`: maksimum taranacak satır sayısı
- `truncatedDueToScanLimit`: scan limiti aşıldıysa true
- `sizeWarning`: dosya boyutu uyarısı (null veya metin)
- Mevcut filtreler (type, severity, q, since) değişmeden çalışır

## Events Performance Guard

`build_events_payload()` artık:
- `sourcesReturned`: her kaynaktan (alert_history, audit_log, runtime_alerts) kaç kayıt alındığı
- `scanLimited`: toplam kaynak kaydı limit * 3'ü aştıysa true
- Varsayılan limit ve backward-compatible response korunur

## Snapshot Updates

`build_snapshot_payload()` artık `storageSummary` içerir:
```json
{
  "storageSummary": {
    "totalStores": 6,
    "totalEntries": 1500,
    "warnings": 1,
    "critical": 0
  }
}
```

Sadece özet, raw dump yok.

## Tests

28 yeni test eklendi, toplam 258 test:

| Kategori | Test Sayısı | Açıklama |
|---|---|---|
| History Config | 7 | Old config backward-compatible, invalid clamps, valid preservation, alerts/notifications/automation extensions |
| Storage Status | 4 | Missing files, existing JSONL, corrupt lines, summary totals |
| Export | 6 | Metrics, alerts, audit summarized, invalid type, invalid format, limit clamp |
| Audit Search | 2 | Performance metadata, filters still work |
| Events | 2 | Performance metadata, limit fallback |
| Snapshot | 2 | StorageSummary shape, no raw dump |
| Config Status | 2 | Enhanced fields, without file |
| Frontend Validation | 3 | Card ID presence, HTML selectors, JS selectors |

## Frontend Validation

Static HTML/JS selector checks:
- `history_management` panel ID HTML'de mevcut
- Export Center HTML IDs: export-type, export-format, export-limit, export-btn, export-download-btn, export-result
- JS fonksiyonları: renderHistoryManagement, exportBtnEl, exportDownloadBtnEl
- API endpoint `/api/storage-status` JS'de referans edilmiş

## Security Notes

- **Storage status**: Hassas dosya içeriği döndürülmez, yalnızca metadata (exists, approxBytes, entries, timestamps). **Tüm dosya yolları `~/.local/share/...` formatında sanitize edilir**, mutlak `/home/...` yolları döndürülmez.
- **Export endpoint**: Audit payload'ları özetlenir/truncate edilir, `_` prefix'li alanlar atlanır, ham komut çıktısı döndürülmez
- **Snapshot storageSummary**: Raw dump içermez, sadece sayısal özet
- **Config status**: Config içeriği dump edilmez, sadece yol/metadata gösterilir
- **Audit search**: Performans metadata'sı dosya boyutu/yol içerir, hassas log içeriği döndürülmez
- Tüm write endpoint'leri `is_local_client()` koruması altındadır (değişmedi)

## Dependency Notes

- Yeni bağımlılık eklenmedi
- Python stdlib + mevcut import'lar yeterli
- Frontend'de yeni kütüphane eklenmedi (vanilla JS)
- ESLint/prettier gibi tooling eklenmedi

## Remaining Risks

1. **Storage status line scanning**: `_jsonl_storage_summary()` her satırı JSON parse eder. 100K+ satırlı dosyalarda tam tarama 1-2 saniye sürebilir. Büyük audit log'larda audit search scan limit uygulanır, storage status için sınır yoktur.
2. **Export large datasets**: 5000 limitli export'larda büyük JSON yanıtları (birkaç MB) oluşabilir. Frontend'de önizleme 50000 karakterle sınırlıdır, tam indirme için "Download JSON" butonu kullanılır.
3. **Settings UI sync**: Card toggle senkronizasyonu `syncCardTogglesFromCC()` fonksiyonu ile çift yönlü çalışır. Tüm değişiklikler panel görünürlüğünü anında günceller. Backend'den normalize edilmiş config yüklendiğinde tüm toggles tekrar senkronize edilir.
4. **Widget/QML untouched**: Phase 8 hiçbir widget/QML dosyasını değiştirmez.
5. **History config backward-compatible**: Eski config dosyalarında `history` anahtarı yoksa varsayılan değerler kullanılır. Yeni alanlar mevcut config dosyasına otomatik eklenmez (sadece `sanitize_config()` çıktısında bulunur).
6. **Storage status path sanitization**: Tüm dosya yolları `~/.local/share/...` formatında görüntülenir. Bu, kullanıcı gizliliği için backend tarafında yapılır.
7. **History retention UI**: `history.metrics` ayarları History Management panelinde düzenlenebilir. Değişiklikler `POST /api/config` ile kaydedilir. Backend tarafında `sanitize_config()` ile clamp edilir.

## Next Recommended Phase

1. **Storage Size Warning Auto-Notification**: Storage status `sizeWarning` flag'ine dayalı otomatik bildirim/uyarı sistemi
2. **Automated History Pruning**: `history.metrics.maxSamples` ve `alerts.maxRecords` limitlerine dayalı otomatik temizleme cron'u
3. **Export Format Expansion**: CSV, JSONL export format desteği
4. **History Retention Dashboard Controls**: Kullanıcının history retention ayarlarını UI'dan değiştirebilmesi
5. **Storage Trend Graphs**: History storage kullanımı için zaman içinde grafik gösterimi
