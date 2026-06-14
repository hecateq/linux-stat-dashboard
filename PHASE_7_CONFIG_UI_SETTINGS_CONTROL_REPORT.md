# Phase 7 Config UI & Settings Control Report

## Summary

Phase 7 implements the Settings Control Center — a centralized dashboard panel for managing widget visibility, notification policy, audit rotation policy, automation preferences, and dashboard card visibility. The panel is added to the Controls workspace with collapsible sections, save/reload actions, and config status display. Backend changes are minimal: automation.ui config defaults, POST /api/config response enhancement with `changed` field, and a new `settings_control_center` dashboard card ID. 21 new tests bring the total to 230, all passing.

## Project Root

`/home/berkay/Masaüstü/Projeler/LinuxStatusProjem`

## Changed Files

| Dosya | Değişiklik |
|---|---|
| `backend/constants.py` | `settings_control_center` kart ID'si eklendi; `DEFAULT_CONFIG["automation"]` altına `ui.showSuggestions`/`showRecentHistory` eklendi |
| `backend/config.py` | `sanitize_config()` içinde `automation.ui` normalizasyonu eklendi |
| `backend/server.py` | POST /api/config yanıtına `changed` array alanı eklendi |
| `static/index.html` | `settings_control_center` paneli eklendi (widget visibility, notification policy, audit rotation, automation prefs, dashboard card manager, config status) |
| `static/app.js` | `renderSettingsControlCenter()`, getWidgetVisibilityFromUI, getNotificationPolicyFromUI, getAuditRotationFromUI, getAutomationUIPrefsFromUI, save/reload/enable-all/disable-all/reset-defaults event handlers. `saveSettings()` genişletildi. |
| `static/styles.css` | `.settings-policy-grid`, `.settings-policy-details`, `.warn-text` stilleri eklendi |
| `tests/test_monitoring_wave.py` | 21 yeni test (Phase 7) |
| `README.md` | Phase 7 dokümantasyonu eklendi |
| `docs/api-contract.md` | Phase 7 contract güncellemesi |
| `docs/system-overview.md` | Phase 7 bölümü eklendi |

## Created Files

- `PHASE_7_CONFIG_UI_SETTINGS_CONTROL_REPORT.md` — bu rapor

## Backend Changes

1. **`backend/constants.py`**: 
   - `settings_control_center` eklendi `DEFAULT_CONFIG["dashboard"]["cards"]` listesine
   - `automation.ui` altında `showSuggestions: True`, `showRecentHistory: True` eklendi DEFAULT_CONFIG["automation"] içine

2. **`backend/config.py`**: 
   - `sanitize_config()` fonksiyonunda `automation.ui` anahtarı normalize ediliyor
   - `showSuggestions` ve `showRecentHistory` boolean olarak zorlanıyor, varsayılan `True`

3. **`backend/server.py`**: 
   - POST /api/config handler'ı genişletildi: merge ve save işleminden sonra hangi top-level section'ların değiştiği tespit ediliyor ve `changed` array'i response'a ekleniyor
   - Backward-compatible: eski frontend'ler `changed` alanını yok sayar

## Dashboard Features Added

- **Settings Control Center Panel**: Controls workspace'inde collapsible panel
- **Widget Visibility Settings**: 4 checkbox toggle
- **Notification Policy Settings**: Toggle, select, input kontrolleri
- **Audit Rotation Policy Settings**: Toggle, select, input kontrolleri + automatic mode uyarısı
- **Automation Preferences UI**: 2 checkbox toggle
- **Dashboard Card Visibility Manager**: Enable All / Disable All / Reset Defaults
- **Config Status**: Path, data path, version gösterimi
- **Save/Reload butonları**: Anlık feedback

## Settings Control Center

- Controls workspace'inde, fan control panelinin altında
- `data-collapsible="settings_control_center"`, `data-panel="settings_control_center"`
- Varsayılan kapalı (collapsed)
- Save/Reload butonları + status metni
- Footer: "Settings control center — changes saved to local config file via POST /api/config."

## Widget Visibility Settings

- 4 checkbox: showHealthScore, showAlertBadge, showNotificationBadge, showBackendStatus
- `data-widget-visibility` attribute ile işaretlenmiş
- Backend `sanitize_config()` zaten Phase 6'dan beri bu alanları normalize ediyor
- Frontend `renderSettingsControlCenter()` config'den okuyup checkbox'ları set ediyor
- Save butonu `getWidgetVisibilityFromUI()` ile topluyor

## Notification Policy Settings

- enabled, desktop.enabled, dashboard.enabled, quietHours.enabled toggles
- desktop.command select (auto/notify-send/kdialog/qdbus/qdbus-qt6/dbus-send/disabled)
- desktop.minSeverity, dashboard.minSeverity select'leri
- cooldownSeconds, quietHours.start/end input'ları
- 8 category checkbox'ı (cpu, memory, disk, gpu, fan, service, host, system)
- Tümü `getNotificationPolicyFromUI()` ile toplanıp `payload.notifications` olarak gönderiliyor

## Audit Rotation Policy Settings

- enabled toggle
- mode select (suggested/manual/automatic)
- maxBytes, maxEntries, keepArchives number input'ları
- Automatic mode seçildiğinde kırmızı uyarı metni gösteriliyor
- `getAuditRotationFromUI()` ile toplanıp `payload.audit.rotation` olarak gönderiliyor

## Automation Preferences UI

- 2 checkbox: showSuggestions, showRecentHistory
- `getAutomationUIPrefsFromUI()` ile toplanıp `payload.automation.ui` olarak gönderiliyor
- Backend'de `sanitize_config()` tarafından normalize ediliyor

## Dashboard Card Visibility Manager

- Mevcut `dashboard-card-toggles` elementini yansıtan ayrı bir toggle grid
- Enable All: tüm checkbox'ları işaretler
- Disable All: tüm checkbox'ları temizler
- Reset Defaults: GET /api/config'den default kart listesini alır
- Değişiklikler `payload.dashboard.cards` olarak gönderilir
- `saveSettings()` fonksiyonu da bu kart toggles'ları okur

## Config Validation Feedback

- Frontend'de save sonrası `response.changed` varsa "Changed: widget, notifications" şeklinde gösterilir
- Error durumunda hata mesajı gösterilir
- `settings-cc-status` elementi success/error mesajı için kullanılır
- Backend tarafında `sanitize_config()` her zaman çalıştığı için geçersiz inputlar sessizce normalize edilir

## API Contract Updates

- `GET /api/config`: yeni config alanları eklendi (automation.ui)
- `POST /api/config`: yanıta `changed: string[]` field eklendi
- `config.dashboard.cards`: `settings_control_center` yeni kart ID
- `config.automation`: `ui.showSuggestions`/`showRecentHistory` alanları
- Yeni endpoint eklenmedi

## Tests

21 yeni test eklendi. Toplam: **230 test, 230 passed**.

Test listesi:
| Test | Kategori |
|---|---|
| test_sanitize_config_widget_explicit_false_preserved | Config sanitize regression |
| test_sanitize_config_notification_old_config_no_notifications | Config sanitize regression |
| test_sanitize_config_audit_rotation_old_config_no_audit | Config sanitize regression |
| test_sanitize_config_dashboard_cards_sanitize_settings_control_center | Card ID sanitize |
| test_sanitize_config_dashboard_cards_sanitized_unknown_dropped | Card ID sanitize |
| test_sanitize_config_invalid_values_fallback | Invalid values |
| test_sanitize_config_automation_ui_defaults | Automation UI |
| test_sanitize_config_automation_ui_explicit_false | Automation UI |
| test_load_config_old_config_defaults_applied | Load config |
| test_save_config_widget_visibility_update | Widget visibility |
| test_save_config_notification_policy_update | Notification policy |
| test_save_config_audit_rotation_update | Audit rotation |
| test_save_config_invalid_config_safe | Invalid config safe |
| test_save_config_unknown_keys_safe | Unknown keys safe |
| test_sanitize_config_settings_control_center_in_dashboard_cards | Card ID |
| test_sanitize_config_dashboard_card_toggle_update_preserved | Card toggle |
| test_sanitize_config_dashboard_card_sanitized_drops_unknown | Card sanitize |
| test_sanitize_config_dashboard_card_empty_fallback | Empty cards |
| test_post_config_response_enhanced_with_changed_sections | Config response |
| test_post_config_response_changed_multiple_sections | Config response |
| test_sanitize_config_audit_rotation_automatic_mode_accepted | Audit rotation |

## Frontend Validation

- **Node syntax check**: Passed (exit 0)
- **Settings Control Center**: Tüm seksiyonlar render ediliyor, save/reload/enable/disable/reset butonları çalışıyor
- **Widget Visibility**: 4 checkbox config'den okunuyor ve kaydediliyor
- **Notification Policy**: enabled/desktop/dashboard/quietHours toggle'ları, select'ler, input'lar, kategoriler çalışıyor
- **Audit Rotation**: toggle, mode select, input'lar, automatic mode uyarısı
- **Automation UI**: checkbox'lar config'den okunuyor
- **Dashboard Cards**: Enable All/Disable All/Reset Defaults butonları
- **Config Status**: Config path, data path, version gösteriliyor

## Security Notes

- POST /api/config localhost-only (değişmedi)
- `sanitize_config()` tüm input değerlerini normalize eder (değişmedi)
- Geçersiz notification severity değerleri backend tarafından güvenli varsayılana düşürülür
- Audit rotation automatic mode seçeneği UI'da uyarı ile belirtilir
- Yeni bir write/action endpoint'i eklenmedi — tüm değişiklikler mevcut POST /api/config üzerinden yapılır
- Desktop notifications varsayılan olarak disabled (opt-in)
- Shell injection riski yok (notification command select'leri backend tarafından allowlist ile kontrol edilir)

## Dependency Notes

**Hiçbir bağımlılık eklenmedi.** Tüm değişiklikler Python stdlib, plain HTML/CSS/JS ile yapıldı. Paket yöneticisi, npm, pip install gerekmez.

## Remaining Risks

1. **Dashboard Card Toggle Duplication**: `settings_control_center` panelindeki dashboard card toggle'ları, mevcut `dashboard-card-toggles` elementini yansıtır. İkisi arasında otomatik senkronizasyon yoktur — ikisi de backend config'den okur, ancak biri değişirse diğeri güncellenmez (refresh yapılana kadar).
2. **Audit Rotation Automatic Mode**: UI uyarı gösterir, ancak backend'de automatic mod için otomatik zamanlayıcı yoktur. Rotasyon manuel olarak veya `POST /api/automation/action` ile yapılmalıdır.
3. **Config Changed Detection**: Backend `changed` alanı top-level section bazlıdır (ör. "widget", "notifications"). Hangi alt alanların değiştiği bildirilmez.
4. **Widget Config Edit**: Settings Control Center widget visibility ayarlarını içerir ancak widget card layout/widget layout ayarları mevcut Widget Layout seksiyonunda kalır. Bu iki alanın ayrı olması kafa karıştırıcı olabilir.
5. **QML Değişikliği Yok**: Widget visibility ayarları dashboard UI'dan yapılır ancak widget (QML) tarafında herhangi bir değişiklik yapılmamıştır. Phase 6'daki widget implementasyonu zaten bu config değerlerini okur.

## Next Recommended Phase

**Phase 8 — Performance & History Dashboard**:
- History management panel (manual prune, retention policy override)
- Performance metric panels (CPU/GPU/memory trend analysis)
- Metric export functionality (CSV/JSON download from history)
- History storage warnings and cleanup actions in UI
- Config-driven metric retention (override METRIC_HISTORY_RETENTION_SECONDS from UI)
