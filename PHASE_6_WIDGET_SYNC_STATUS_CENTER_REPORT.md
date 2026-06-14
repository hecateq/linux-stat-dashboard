# Phase 6 Widget Sync & Compact Status Center Report

## Summary

Phase 6, KDE Plasma 6 widget'ına Health Score, Active Alert Badge, Notification Badge, Backend Offline/Degraded State ve Open Dashboard Action ekleyerek widget'ı zenginleştirir. Ayrıca widget config contract'ına yeni `show*` flag'leri eklenmiş ve backward-compatible şekilde sanitize edilmiştir. Hiçbir yeni backend endpoint'i eklenmemiş, mevcut endpoint'ler (`GET /api/metrics` ve `GET /api/notifications`) kullanılmıştır. 12 yeni test eklenmiş, toplam test sayısı 197 → 209'a çıkmıştır.

## Project Root

`/home/berkay/Masaüstü/Projeler/LinuxStatusProjem`

## Changed Files

| Dosya | Değişiklik |
|---|---|
| `backend/constants.py` | `DEFAULT_CONFIG["widget"]` içine `showHealthScore`, `showAlertBadge`, `showNotificationBadge`, `showBackendStatus` alanları eklendi (varsayılan: `true`) |
| `backend/config.py` | `sanitize_config()` widget bölümünde 4 yeni boolean alan normalizasyonu eklendi |
| `plasmoid/com.berkay.linuxstatuswidget/contents/ui/main.qml` | 7 yeni property, 30+ yeni helper fonksiyon, 2. Timer (notification polling), health/alert/notification/backend/openDashboard UI bölümleri eklendi |
| `tests/test_monitoring_wave.py` | 12 yeni test (widget config sanitize, backward compatibility, health/phase2Alerts/notifications contract) |
| `README.md` | Phase 6 açıklaması eklendi |
| `docs/api-contract.md` | widget config contract, Plasma Widget consumers, Phase 6 section eklendi |
| `docs/system-overview.md` | KDE Plasma Widget, Testing, Phase 6 bilgileri güncellendi |

## Created Files

| Dosya | Açıklama |
|---|---|
| `PHASE_6_WIDGET_SYNC_STATUS_CENTER_REPORT.md` | Bu rapor |

## Backend Changes

- **constants.py**: `DEFAULT_CONFIG["widget"]` içinde 4 yeni boolean alan (`showHealthScore`, `showAlertBadge`, `showNotificationBadge`, `showBackendStatus`) varsayılan `true`.
- **config.py**: `sanitize_config()` widget bölümünde bu alanlar `bool()` ile normalize edilir. Eski config'lerde bu alanlar yoksa `True` varsayılan kullanılır.
- Yeni endpoint eklenmedi. Mevcut `/api/metrics` (health, phase2Alerts) ve `/api/notifications?limit=20` kullanıldı.
- Çekirdek backend API davranışı değişmedi.

## Widget Features Added

1. **Widget Health Score**: Compact modda chip (`Score • 92`), expanded modda detaylı kart (skor/100, status, özet). Backend `health.score` (0-100), `health.status`, `health.summary` alanlarını kullanır.
2. **Active Alert Badge**: Compact modda chip (`Alerts • 3 (1 critical)`), expanded modda alert sayıları ve en kritik başlık. `phase2Alerts` array'ini kullanır.
3. **Notification Badge**: Compact modda chip (`Notif • 15`), expanded modda bildirim özeti (total, failed, suppressed, en son başlık, disabled durumu). Her 15 saniyede `GET /api/notifications?limit=20` sorgular.
4. **Backend Offline State**: Backend online/offline/degraded tespiti. Friendly mesaj ("Backend offline — no data yet", "Backend offline — last data 30s ago", "Degraded — ..."). Backend offline → fan controls otomatik devre dışı.
5. **Open Dashboard Action**: Expanded modda tıklanabilir buton. `Qt.openUrlExternally("http://127.0.0.1:3580")` kullanır. Backend offline iken bile çalışır.
6. **Layout Polish**: Compact modda yeni chip'ler summary kartı Flow içinde. Expanded modda ayrı kartlar halinde sağlık/alert/notification/backend durumu.

## Widget Config Contract

Yeni config anahtarları (`config.widget`):

| Anahtar | Tip | Varsayılan | Açıklama |
|---|---|---|---|
| `showHealthScore` | bool | true | Health score 0-100 göstergesini göster |
| `showAlertBadge` | bool | true | Aktif alert sayısı rozetini göster |
| `showNotificationBadge` | bool | true | Bildirim sayısı rozetini göster |
| `showBackendStatus` | bool | true | Backend online/offline durumunu göster |

Eski config'lerde bu alanlar yoksa `sanitize_config()` varsayılan `true` değerini atar. Tüm geçersiz değerler `bool()` ile normalize edilir.

## API Contract Updates

- **config.widget Contract**: Yeni 4 boolean alan dokümante edildi.
- **Plasma Widget Consumers**: `GET /api/notifications?limit=20` eklendi. Yeni tüketilen field'lar: `health.score`, `health.status`, `phase2Alerts`, notification `summary.total/failed/suppressed`, `policy.enabled`.
- **Yeni endpoint eklenmedi**. Tüm mevcut endpoint'ler backward-compatible kaldı.
- **Phase 6** bölümü api-contract.md sonuna eklendi.

## Health Score Integration

- **Veri Kaynağı**: `GET /api/metrics` → `health.score` (0-100), `health.status` (excellent/good/warning/critical), `health.summary` (string)
- **Widget Tüketimi**: `healthScoreValue()`, `healthScoreStatus()`, `healthScoreSummary()`, `healthScoreColor()`
- **Compact**: Summary kartı Flow içinde `InlineChip` (yeşil/sarı/kırmızı renkli)
- **Expanded**: Ayrı Rectangle kart (başlık, skor/status, özet)
- **Fallback**: `health` objesi yoksa veya `score` undefined ise `healthScoreValue()` -1 döner, chip görünmez

## Alert Badge Integration

- **Veri Kaynağı**: `GET /api/metrics` → `phase2Alerts` array
- **Widget Tüketimi**: `activeAlerts()`, `activeAlertCount()`, `criticalAlertCount()`, `warningAlertCount()`, `mostRecentAlertTitle()`, `alertBadgeColor()`
- **Compact**: Summary kartı Flow içinde `InlineChip` (alert sayısı, critical varsa "3 (1 critical)")
- **Expanded**: Ayrı Rectangle kart (başlık "Active Alerts", sayılar/kritik-uyarı ayrımı, en kritik başlık)
- **Fallback**: `phase2Alerts` yoksa `activeAlerts()` boş array döner, chip görünmez

## Notification Badge Integration

- **Veri Kaynağı**: `GET /api/notifications?limit=20` (15 sn polling)
- **Widget Tüketimi**: `notificationTotal()`, `notificationFailedCount()`, `notificationSuppressedCount()`, `latestNotificationTitle()`, `notificationDisabled()`
- **Compact**: Summary kartı Flow içinde `InlineChip` (notification sayısı)
- **Expanded**: Ayrı Rectangle kart (başlık "Notifications", sayılar/disabled durumu, en son başlık)
- **Fallback**: Endpoint hatası → `notificationError = true`, chip görünmez, expanded kart görünmez

## Backend Offline State

- **Tespit**: `requestMetrics()` callback'inde başarılı yanıt → `isBackendOnline = true`, hata → `isBackendOnline = false`
- **Son Refresh**: `lastSuccessfulRefreshAt` timestamp (Unix saniye), `secondsSinceLastRefresh()` ile saniye cinsinden süre
- **Degrade**: `degradedReason` string, `isBackendDegraded()` helper
- **Widget UI**: Expanded modda "Backend Status" kartı (renk kodlu: yeşil=online, sarı=degraded, kırmızı=offline). Son refresh zamanı.
- **Fan Controls**: `showFanCard` property'si `root.isBackendOnline` kontrolü ekledi. `fanStatusSubtitle()` offline mesajı döndürür.
- **No endless spinner**: Widget hata durumunda son bilinen metrikleri göstermeye devam eder, fan kontrolleri devre dışı kalır.

## Open Dashboard Action

- **Konum**: Expanded modda en altta, fan kontrolünden önce
- **Mekanizma**: `Qt.openUrlExternally("http://127.0.0.1:3580")` — Qt'nin güvenli URL açma API'si
- **Güvenlik**: Shell komutu yok. Hardcoded URL (widget config'den gelen host/port yok—mevcut QML kodu da hardcoded 127.0.0.1:3580 kullanıyor)
- **Backend Offline**: Çalışır — backend durumundan bağımsız

## Tests

**Mevcut**: 197 test (Phase 5 sonrası QA düzeltmeleriyle)
**Yeni**: 12 test
**Toplam**: 209 test
**Sonuç**: All 209 passed (0.520s)

Yeni testler:

| Test | Status |
|---|---|
| `test_sanitize_config_widget_show_health_score_default_true` | ✅ PASS |
| `test_sanitize_config_widget_show_alert_badge_default_true` | ✅ PASS |
| `test_sanitize_config_widget_show_notification_badge_default_true` | ✅ PASS |
| `test_sanitize_config_widget_show_backend_status_default_true` | ✅ PASS |
| `test_sanitize_config_widget_show_flags_explicit_false_respected` | ✅ PASS |
| `test_sanitize_config_widget_show_flags_invalid_values_fallback` | ✅ PASS |
| `test_sanitize_config_widget_show_flags_old_config_backward_compatible` | ✅ PASS |
| `test_widget_config_old_config_persisted_show_flags` | ✅ PASS |
| `test_metrics_payload_includes_health_and_phase2_alerts` | ✅ PASS |
| `test_collect_metrics_health_phase2_alerts_contract` | ✅ PASS |
| `test_build_notification_payload_summary_includes_widget_fields` | ✅ PASS |
| `test_notification_payload_empty_graceful_widget_contract` | ✅ PASS |

## QML Validation

- **QML syntax tool**: Kullanılamıyor (sistemde `qmllint`, `qmlformat`, `qmlscene` yok)
- **Manuel inceleme**: Yapıldı
  - İmport'lar: `QtQuick`, `QtQuick.Layouts`, `QtQuick.Controls`, `org.kde.kirigami`, `org.kde.plasma.core`, `org.kde.plasma.plasmoid` — hepsi orijinal kodla aynı
  - Yeni property'ler: `isBackendOnline` (bool), `lastSuccessfulRefreshAt` (int), `degradedReason` (string), `notificationData` (var), `notificationLoading` (bool), `notificationError` (bool) — doğru tipler
  - Yeni fonksiyonlar: Tüm `root.fonksiyon()` çağrıları tanımlanmış fonksiyonlarla eşleşiyor
  - Template literal: QML'de `\`...\`` backtick string'leri Qt 6'da destekleniyor
  - `Qt.openUrlExternally`: Qt 6 global API, varsayılan olarak mevcut
  - Komponent referansları: `healthSummaryContent`, `alertSummaryContent`, `notifSummaryContent`, `backendStatusContent` id'leri benzersiz ve kullanılmış
  - `Layout.fillWidth`: Tüm yeni Rectangle'lar doğru layout property'lerine sahip
  - Renkler: Tema uyumlu (`Qt.alpha(root.textStrong, 0.035)`, `root.borderSoft`, `root.accentColor`), harsh hardcoded renk yok

## Security Notes

- **Open Dashboard**: `Qt.openUrlExternally` kullanıldı, shell komutu yok, güvenli
- **Notification endpoint**: Widget sadece `GET /api/notifications` okur. `POST /api/notifications/action` çağrılmaz.
- **Endpoint korumaları**: Tüm POST endpoint'leri `is_local_client()` ile korunur — widget değişiklik yapmadı
- **Fan controls offline guard**: Backend offline iken fan kontrolleri otomatik devre dışı
- **Hardcode**: Dashboard URL hardcoded (`"http://127.0.0.1:3580"`) — widget zaten mevcut endpoint'leri hardcoded kullanıyor
- **Widget config show* flag'leri**: Yalnızca QML görünürlük kontrolü, backend etkisi yok

## Dependency Notes

- Yeni bağımlılık eklenmedi
- Tüm özellikler mevcut Python stdlib ve Qt/QML API'leri ile çalışır
- `Qt.openUrlExternally` Qt 6'nın standart QML global API'sidir, ek kurulum gerektirmez

## Remaining Risks

1. **QML syntax validation**: `qmllint` veya `qmlformat` aracı olmadan QML çalışma zamanı hataları ancak KDE Plasma oturumunda görülebilir. Potansiyel risk: template literal syntax'ı veya property binding hataları.
2. **Notification polling**: Widget 15 saniyede bir `/api/notifications?limit=20` sorgular. Yoğun notification history'si olan sistemlerde widget performansı etkilenebilir (limit=20 ile sınırlı).
3. **Backend offline detection**: Widget, yalnızca XHR hata durumuna göre backend offline kararı verir. Backend yavaş yanıt verirse (timeout=3sn) yanlışlıkla offline olarak işaretlenebilir.
4. **Widget config show* flag'leri**: `showHealthScore`, `showAlertBadge`, `showNotificationBadge`, `showBackendStatus` yalnızca QML'de okunur. Bu ayarları değiştirecek bir UI henüz yoktur (manuel config veya POST /api/config ile yapılabilir).
5. **Başka bir backend offline detection yok**: Widget, `GET /api/metrics` yanıt vermezse tüm widget "offline" moda geçer. Notification polling ayrı olduğu için notification endpoint'i çalışsa bile widget offline kalır.

## Next Recommended Phase

- **Phase 7 — Config UI Expansion**: Widget ve dashboard için kullanıcı arayüzünden config show* flag'lerini değiştirebilecek bir arayüz eklenebilir. Dashboard settings paneli widget config'ini de yönetebilir.
- **Phase 8 — Multi-Endpoint Dashboard**: Widget'ın `/api/snapshot` endpoint'ini tüketmesi sağlanarak tek bir hafif istekle tüm veriyi alması optimize edilebilir.
- **Phase 9 — Accessibility & i18n**: Widget ve dashboard için erişilebilirlik iyileştirmeleri ve çoklu dil desteği eklenebilir.
