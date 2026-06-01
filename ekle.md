1. Ana Ürün Modülleri
Linux Control Center
├── System Monitoring
├── Fan Control
├── Widget Customization
├── Alerts & Safety
├── Developer Mode
├── Agent / Script Telemetry
├── Game Server Control
├── Tray App
├── History & Audit
├── Themes
└── Settings / Profiles

Bu yapıyla proje sadece “sistem durumu gösteren widget” olmaktan çıkar; masaüstü sistem kontrol merkezi olur.

2. Fan Control Özellikleri
2.1. Manual Fan Slider

Preset chip’ler kalabilir ama yanına sürüklenebilir slider eklenmeli.

Özellik
Curve | 45% | 60% | 75% | 90%
Manual Speed: 35% ━━━━━━━━━●━━━━ 75%
Davranış
Özellik	Açıklama
Min/max limit	Örn. 30–100 arası
Güvenli aralık	Normal kullanıcı için 35–90
Advanced mode	25–100 açılabilir
Anlık uygulama	Slider bırakıldığında fan hızı uygulanır
Debounce	Sürüklerken 20 kere komut atmaz, son değeri uygular
2.2. Özelleştirilebilir Fan Curve Editor

Sıcaklık → fan hızı grafiği üzerinden ayarlanabilir eğri.

Örnek curve
GPU Sıcaklığı	Fan Hızı
35°C	30%
50°C	40%
60°C	55%
70°C	70%
80°C	90%
UI
Grafik üzerinde noktaları sürükleme
Yeni nokta ekleme
Nokta silme
Curve preview
Test mode
Save profile
Apply now
Ek güvenlik
80°C üstü için minimum fan limiti zorlanabilir.
Çok düşük fan curve girilirse uyarı verilir.
Curve geçersizse uygulanmaz.
2.3. Hazır Fan Profilleri
Silent
Balanced
Performance
Extreme
Custom
Profil	Kullanım	Davranış
Silent	Masaüstü, düşük ses	yavaş fan artışı
Balanced	Günlük kullanım	dengeli eğri
Performance	Oyun/geliştirme	daha agresif fan
Extreme	yüksek sıcaklık koruması	hızlı fan tepkisi
Custom	kullanıcı eğrisi	manuel tanımlı
2.4. Otomatik Curve ↔ Manual Geçiş

Bu güzel ama dikkatli tasarlanmalı.

Örnek kurallar
Koşul	Aksiyon
GPU > 82°C	manual 90%
GPU > 86°C	manual 100%
GPU < 70°C 3 dakika boyunca	curve moda geri dön
Fan write failed	read-only mode
Curve service stopped	widget uyarı verir
Ekstra öneri

Buna Thermal Policy Engine diyebiliriz.

Thermal Policy Engine
├── sıcaklık okur
├── aktif profili kontrol eder
├── fan mode kararını verir
├── emergency cooling tetikler
└── audit log’a yazar
2.5. Son N Dakikanın RPM Grafiği

Fan tarafında geçmiş grafik çok değerli olur.

Gösterilecekler
Fan 0 RPM
Fan 1 RPM
Target speed %
GPU temperature
Fan mode değişimleri
Süre seçenekleri
5 min | 15 min | 30 min | 1 hour | 6 hours

Bu veri SQLite içinde tutulabilir.

3. Monitoring Özellikleri
3.1. CPU Load Grafiği

Şu an sadece load average varsa yeterli değil. CPU için gerçek kullanım grafiği eklenmeli.

Gösterilecekler
toplam CPU kullanımı
per-core kullanım
load average
CPU frequency
CPU sıcaklığı
CPU throttling durumu
Veri kaynakları
/proc/stat
/proc/cpuinfo
sensors -j
3.2. Network I/O

Interface bazlı upload/download.

Gösterilecekler
eth0     ↓ 12.4 MB/s   ↑ 1.2 MB/s
wlan0    ↓ 0.8 MB/s    ↑ 0.1 MB/s
Veri kaynağı
/proc/net/dev
Ekstra
aktif interface algılama
toplam günlük trafik
peak speed
VPN interface algılama: tun0, wg0
Docker bridge ayırma: docker0, br-*
3.3. Disk I/O

Sadece disk doluluğu değil, okuma/yazma hızları da eklenmeli.

Gösterilecekler
nvme0n1   Read 124 MB/s   Write 38 MB/s
sda       Read 12 MB/s    Write 4 MB/s
Veri kaynakları
/proc/diskstats
iostat

Ben ilk aşamada /proc/diskstats öneririm. Ek bağımlılık istemez.

3.4. CPU Per-Core Temperature

sensors -j zaten kullanıldığı için düşük maliyetli.

UI
CPU Package: 64°C
Core 0: 58°C
Core 1: 61°C
Core 2: 60°C
...
Widget’ta gösterim

Kompakt görünümde sadece:

CPU 64°C

Expanded görünümde core detayları.

3.5. Swap Detayı

Swap kullanımı var ama hangi süreç swap kullanıyor bilgisi daha değerli.

Gösterilecekler
Process	PID	Swap
firefox	1821	420 MB
code	2442	190 MB
discord	2011	80 MB
Veri kaynağı
/proc/[pid]/status
VmSwap
3.6. GPU VRAM Per-Process

Bu çok iyi özellik olur.

Gösterilecekler
Process	PID	VRAM
firefox	1842	812 MB
steam	3012	620 MB
game	4221	5.4 GB
Veri kaynağı
nvidia-smi --query-compute-apps=pid,process_name,used_memory --format=csv

veya grafik süreçler için:

nvidia-smi pmon
4. Widget UX Özellikleri
4.1. Expand / Collapse Mode

Bu kesin eklenmeli.

Compact pinned view
Health 91
CPU 54°C
GPU 62°C
RAM 43%
Fan Curve
Expanded view
CPU detayları
GPU detayları
fan grafiği
disk I/O
network I/O
top process
alerts
service status
4.2. Konfigüre Edilebilir Kartlar

Kullanıcı hangi blokları görmek istediğini seçebilmeli.

Ayarlar
[✓] CPU
[✓] GPU
[✓] RAM
[✓] Disk
[✓] Fan
[✓] Network
[ ] Processes
[ ] Developer Ports
[ ] Agent Heartbeat
Daha gelişmiş
sürükle-bırak sıralama
kart boyutu seçme
sadece compact mode’da göster / sadece expanded mode’da göster
4.3. Dark / Light Tema

KDE renk şemasına otomatik adapte olmalı.

Tema davranışı
KDE Tema	App Tema
Dark	Calm Dark
Light	Calm Light
High Contrast	Accessible
OLED	OLED Black
4.4. Boyut Presetleri
Compact
Normal
Wide
Vertical
Ultra Dense

Senin monitör düzenin için özellikle Vertical önemli.

4.5. Dikey Monitör Optimizasyonu

Sağ/sol dikey monitörde kullanılacak dar ve uzun layout.

Vertical layout örneği
┌──────────────┐
│ Health 91    │
├──────────────┤
│ CPU 54°C     │
│ GPU 62°C     │
│ RAM 43%      │
├──────────────┤
│ Fan Curve    │
│ 1730 RPM     │
├──────────────┤
│ Net ↓ ↑      │
├──────────────┤
│ Alerts       │
└──────────────┘

Bu projeye ciddi kullanım değeri katar.

5. Alert ve Bildirim Sistemi
5.1. Kullanıcı Tanımlı Eşikler

Örnek:

GPU 85°C üstüne çıkarsa uyar.
RAM %90 üstüne çıkarsa uyar.
Disk %95 üstüne çıkarsa uyar.
Fan write failed olursa kritik uyarı ver.
Config örneği
{
  "alerts": {
    "gpuTempWarning": 80,
    "gpuTempCritical": 87,
    "cpuTempWarning": 85,
    "memoryWarning": 90,
    "diskWarning": 92
  }
}
5.2. KDE Bildirimleri

notify-send ile sistem bildirimi:

notify-send "Linux Control Center" "GPU sıcaklığı 85°C üstüne çıktı."
Bildirim seviyeleri
Seviye	Örnek
Info	Profil değişti
Warning	GPU 80°C
Critical	GPU 90°C
Recovery	Sıcaklık normale döndü
5.3. Bildirim Susturma

Aynı uyarı sürekli gelmemeli.

Kural
Aynı uyarı 10 dakika içinde tekrar bildirilmez.

veya:

Sadece durum değişince bildir:
normal -> warning
warning -> critical
critical -> normal
6. Servis Yönetimi
6.1. Genel Systemd Service Manager

Sadece backend değil, özel servisleri de kontrol edebilmeli.

Takip edilecek servisler
linux-status-dashboard.service
nvidia-fan-curve.service
docker.service
postgresql.service
redis.service
mongodb.service
custom-agent.service
Aksiyonlar
Start
Stop
Restart
Enable
Disable
View Logs
Güvenlik

Bunlar direkt herkesin önüne koyulmamalı. Advanced Actions altında olmalı.

6.2. Service Logs

Widget içinde değil, desktop app içinde log görüntüleme olabilir.

journalctl --user -u linux-status-dashboard.service -n 100
journalctl --user -u nvidia-fan-curve.service -n 100
7. Process Yönetimi
7.1. Process Listeleme

Şu an RAM kullanan süreçler listeleniyor. Bunu genişletiriz.

Kolonlar
Process	PID	CPU	RAM	Swap	VRAM	Action
firefox	1821	14%	3.2 GB	420 MB	812 MB	Details
code	2421	8%	2.4 GB	190 MB	0 MB	Details
7.2. Kill Komutu

Olur ama güvenlikli olmalı.

Davranış
Tek tıkla kill yok.
Önce detay ekranı.
Sonra onay.
Önce SIGTERM, sonra gerekirse SIGKILL.
Terminate Process
Force Kill
Copy PID
Open Details
7.3. Process Priority / Nice

Safety Agent için güzel olur.

Aksiyonlar
Lower Priority
Restore Priority
Pause Process
Resume Process

Komutlar:

renice
kill -STOP
kill -CONT

Bu özellik güçlü ama riskli. Sadece advanced mode’da açılmalı.

8. Thermal Safety Agent

Bu senin yazdığın en güçlü fikirlerden biri.

8.1. Amaç

Sıcaklık tehlikeli seviyeye çıkınca sadece fan artırmak değil, sistem yükünü de azaltmak.

Senaryo
GPU 88°C üstüne çıktı.
Fan %100 yapıldı.
En çok GPU/CPU kullanan süreçler tespit edildi.
Scraping/render/AI task varsa önceliği düşürüldü.
Gerekirse kullanıcıdan onayla pause edildi.
8.2. Safety Agent Modları
Mod	Davranış
Passive	sadece uyarı verir
Assisted	öneri sunar
Active	fan + nice uygular
Aggressive	pause/stop önerir veya uygular

Ben varsayılanı Assisted yapardım. Direkt process durdurmak tehlikeli olabilir.

8.3. Güvenli Liste / Yasaklı Liste
Örnek
{
  "safetyAgent": {
    "protectedProcesses": ["kwin", "plasmashell", "systemd", "Xorg"],
    "managedProcesses": ["blender", "python", "node", "ollama", "ffmpeg"]
  }
}

Sistem süreçlerine dokunmamalı.

9. Agent Heartbeat / Telemetry

Bu sana çok uygun bir modül.

9.1. Amaç

Otonom çalışan agent, script, bot, watcher ve servislerin canlılık durumunu izlemek.

Gösterilecekler
Agent Heartbeat
OpenCode Watcher      Alive    last ping 12s ago
Scraper Worker        Alive    current job: proxy-test
Discord Bot           Warning  last event 4m ago
Build Agent           Idle     no active task
9.2. Heartbeat API

Backend’e küçük endpoint eklenebilir:

POST /api/v1/heartbeat

Payload:

{
  "name": "scraper-worker",
  "status": "running",
  "task": "proxy validation",
  "pid": 4212,
  "meta": {
    "processed": 1200,
    "errors": 3
  }
}
9.3. Görev Hiyerarşisi

İleri seviye:

Mission: Website Build
├── Agent: Planner
├── Agent: Frontend Worker
├── Agent: Backend Worker
└── Agent: Tester

Bu modül ayrı bir Developer / Agent Dashboard sekmesi olabilir.

10. Game Server Control Panel

Olur. Ama bunu ana widget’a değil, desktop app içinde ayrı sekmeye koymak daha iyi.

10.1. Local Game Server

Takip edilecekler:

process alive mı
RAM kullanımı
CPU kullanımı
port açık mı
oyuncu sayısı
log tail
start/stop/restart
10.2. Remote VDS Game Server

Aynı ağdaki veya VDS üzerindeki sunucular için iki yol var:

Seçenek A — SSH ile kontrol
Desktop App -> SSH -> VDS
Seçenek B — Remote Agent
Desktop App -> HTTP API -> Remote lightweight Go agent

Ben uzun vadede remote Go agent öneririm.

Örnek
Local Linux Control Center
    ↓
Remote Game Agent
    ↓
CS2 / Satisfactory / Minecraft Server
11. Ping Monitor

Kesin eklenebilir. Çok hafif ve kullanışlı.

11.1. Takip Edilecekler
Google DNS        18 ms
Cloudflare        15 ms
Game Server       42 ms
VDS               31 ms
GitHub            55 ms
11.2. Ek özellikler
packet loss
son 15 dakika ping grafiği
sunucu down bildirimi
DNS resolve süresi
HTTP health check
12. Kalıcı Ayar Sistemi

Bu artık şart.

12.1. Config Dosyası
~/.config/linux-control-center/config.json

veya:

~/.config/linux-control-center/config.toml

Ben Go tarafında TOML veya JSON öneririm. Başlangıç için JSON daha basit.

12.2. Saklanacaklar
{
  "app": {
    "theme": "calm-dark",
    "layout": "vertical",
    "refreshIntervalMs": 2000
  },
  "fan": {
    "mode": "curve",
    "profile": "balanced",
    "manualSpeed": 60
  },
  "widget": {
    "cards": ["health", "cpu", "gpu", "ram", "fan", "network"],
    "expanded": false
  },
  "alerts": {
    "gpuTempWarning": 80,
    "gpuTempCritical": 87
  },
  "developer": {
    "watchedPorts": [3000, 3001, 5173, 4096, 5432, 6379, 27017, 3580]
  }
}
13. Developer Mode

Bu modülü mutlaka eklerdim.

13.1. Dev Services Panel
Servis	Kontrol
Docker	active/inactive
PostgreSQL	active/inactive
Redis	active/inactive
MongoDB	active/inactive
Node dev server	port var mı
Vite/Next.js	port var mı
OpenCode/OpenAgent	süreç var mı
Antigravity	süreç var mı
Ekstra servisler
Ollama
Docker Compose stack’leri
Coolify tunnel / proxy
local MCP servers
Playwright test server
GitHub CLI auth status
13.2. Port Watcher

Varsayılan portlar:

3000  Next.js
3001  Alternative Next.js
5173  Vite
4096  Custom
5432  PostgreSQL
6379  Redis
27017 MongoDB
3580  Linux Status Backend
11434 Ollama
Ek özellik

Port sahibi process’i göster:

3000 active  node     PID 4211
5432 active  postgres PID 980
3580 active  linux-control PID 1522
13.3. Project Mode

Bu çok iyi olur.

Örnek proje config
{
  "projects": [
    {
      "name": "ZTN Studio Website",
      "path": "/home/berkay/Projects/ztn-website",
      "ports": [3000],
      "services": ["mongodb", "docker"],
      "git": true
    }
  ]
}
UI
ZTN Studio Website
- Next.js running
- MongoDB connected
- Docker active
- Git branch: main
- Last commit: 2h ago
- Uncommitted files: 4
14. Tray Icon

Widget dışında günlük kullanım için çok değerli.

14.1. Tray Menü
Open Dashboard
Fan Mode
  Curve
  45%
  60%
  75%
  90%
Profiles
  Silent
  Balanced
  Performance
Restart Backend
Show Alerts
Quit
14.2. Tray Badge

İkon durumları:

Durum	Anlam
Normal	sistem sağlıklı
Yellow	warning
Red	critical
Blue	manual fan mode
Gray	backend offline
15. Read-only Mode

Bu kesin eklenmeli.

15.1. Davranış

Eğer sudo -n nvidia-settings çalışmazsa:

Fan Control: Read Only
Reason: write permission failed
UI
manual slider disable
preset chip disable
curve apply disable
sadece RPM/temperature gösterilir
“Fix permissions” rehberi gösterilir
16. Action Audit Log

Bu da kesin eklenmeli.

16.1. Ne kaydedilecek?
2026-04-30 12:44: user changed fan mode curve -> manual 60%
2026-04-30 13:10: emergency cooling activated
2026-04-30 13:12: safety agent lowered priority of blender PID 4211
2026-04-30 13:20: profile changed balanced -> performance
16.2. Saklama

Başlangıç:

~/.local/share/linux-control-center/actions.log

Daha iyi çözüm:

~/.local/share/linux-control-center/history.sqlite

Tablolar:

metric_samples
fan_events
alert_events
service_events
process_events
audit_log
17. Tema ve Görsel Özelleştirme
17.1. Tema Paketleri
Tema	Görsel Yön
Calm Dark	düşük gürültü, masaüstü uyumlu
Neon Tech	gaming / cyberpunk
Minimal Glass	şeffaf, modern
Terminal	monospaced, hacker style
OLED	tam siyah, düşük göz yorgunluğu
ZTN Studio	kendi marka teması
Plasma Native	KDE renklerine uyumlu
17.2. Ek Görsel Özellikler
animasyonlu health ring
mini sparklines
soft glow sadece kritik alanlarda
durum badge’leri
sade icon set
blur/glass opsiyonel
reduced motion seçeneği
18. Ekstra Eklenebilecek Özellikler

Senin listeye ek olarak şunları da koyardım.

18.1. System Health Score

Tek bakışta genel skor.

System Health: 91 / 100

Hesaplama:

Metrik	Ağırlık
GPU sıcaklığı	yüksek
CPU sıcaklığı	yüksek
RAM kullanımı	orta
disk doluluk	orta
fan control state	yüksek
servis hataları	yüksek
network down	düşük/orta
18.2. Doctor / Diagnostics

Tek tuşla sistem kontrolü.

linux-control doctor

Kontrol eder:

nvidia-smi var mı
nvidia-settings çalışıyor mu
sensors var mı
fan write permission var mı
backend portu açık mı
KDE widget kurulu mu
systemd service aktif mi
config dosyası geçerli mi
18.3. Debug Bundle Export

Sorun olduğunda tek dosya üretir:

linux-control-debug-2026-04-30.zip

İçerik:

config
son loglar
service status
son API health çıktısı
fan control state
collector errors

Bu özellikle kendi projenin bakımında çok işe yarar.

18.4. Plugin Sistemi

İleri seviye ama çok iyi olur.

plugins/
├── docker.plugin.json
├── ollama.plugin.json
├── game-server.plugin.json
├── opencode.plugin.json
└── mcp.plugin.json

Her plugin:

hangi portları izler
hangi process’leri arar
hangi servisleri kontrol eder
hangi kartı UI’da gösterir
18.5. Docker / Compose Monitor

Developer mode için önemli.

Gösterilecekler
Docker: active
Containers:
- postgres   running
- redis      running
- web        exited

Aksiyonlar:

Start
Stop
Restart
View Logs
Open Shell
18.6. Ollama / Local AI Monitor

Senin kullanımına uygun.

Gösterilecekler
Ollama service aktif mi
port 11434 açık mı
loaded model var mı
VRAM kullanımı
aktif request var mı
model listesi
18.7. MCP Server Monitor

Senin agent/MCP kullanımına uygun.

İzlenecekler
GitHub MCP
Playwright MCP
Context7 MCP
Fetch MCP
Websearch MCP
custom MCP servers

Gösterim:

MCP Servers
github       online
playwright   online
context7     offline
fetch        online
18.8. Git Project Health

Project Mode içine eklenebilir.

Gösterilecekler
branch
uncommitted changes
last commit
remote ahead/behind
GitHub repo link
son workflow durumu
18.9. Backup / Snapshot Status

Projeler için son yedek durumu.

ZTN Studio Website
Last backup: 2h ago
Status: healthy

Bu ileride MinIO/S3/SeaweedFS sistemlerine de bağlanabilir.

18.10. Remote Node Agent

İleride başka makineleri de izlemek için.

Main Desktop
├── Local metrics
├── VDS metrics
├── Game server metrics
└── Mac mini metrics

Go backend burada çok iyi çalışır.

19. Özellikleri Önceliklendirme
Phase 1 — Temel Ürünleşme

Bunlar ilk yapılmalı.

Öncelik	Özellik
1	Go backend’e geçiş
2	mevcut /api/metrics uyumluluğu
3	fan control state machine
4	kalıcı config sistemi
5	read-only mode
6	manual fan slider
7	web/desktop fan control ekranı
8	CPU usage + network I/O
9	widget compact/expanded mode
10	action audit log
Phase 2 — Güçlü Kullanım
Öncelik	Özellik
1	fan curve editor
2	fan profilleri
3	RPM grafiği
4	CPU per-core temperature
5	disk I/O
6	alert thresholds
7	KDE notify-send
8	service manager
9	dev services panel
10	port watcher
Phase 3 — Sana Özel Güçlü Modlar
Öncelik	Özellik
1	Project Mode
2	Agent Heartbeat
3	MCP server monitor
4	Docker/Compose monitor
5	Ollama/local AI monitor
6	Safety Agent
7	Ping monitor
8	Game server control
9	tray icon
10	remote node agent
Phase 4 — Premium / Ürün Seviyesi
Öncelik	Özellik
1	plugin sistemi
2	debug bundle export
3	theme marketplace mantığı
4	remote dashboard
5	AppImage / AUR package
6	auto-update
7	cloud-free sync/export
8	advanced anomaly detection
20. Teknik Stack Önerisi

Ben bu liste için şu stack’i seçerdim:

Backend:
Go
net/http veya chi
SQLite
JSON config
systemd integration
subprocess collectors

Frontend:
Tauri
React
TypeScript
Tailwind CSS
Zustand
Recharts
shadcn/ui tarzı component yapısı

Widget:
KDE Plasma QML
Aynı Go API’ye bağlanır

Tray:
Tauri tray veya ayrı küçük Go tray helper

Data:
~/.config/linux-control-center/config.json
~/.local/share/linux-control-center/history.sqlite
~/.local/share/linux-control-center/actions.log
21. Net Ürün Adı Önerisi

Bence şu isimlerden biri uygun:

İsim	Yorum
RigPanel	güçlü, kısa, gaming/dev hissi var
Linux Control Center	açıklayıcı, profesyonel
Plasma Control Hub	KDE odaklı
ThermalDeck	fan/sıcaklık odağı güçlü
ZTN Control Center	marka odaklı
SystemForge	developer/tooling hissi

Benim net tercihim:

RigPanel

Alt açıklama:

Local-first Linux monitoring and control center.
22. Nihai Özellik Paketi

Toparlarsak, “olur” dediğim ana paket şu:

Fan Control
- slider
- curve editor
- fan profiles
- auto thermal policy
- RPM history

Monitoring
- CPU usage
- CPU per-core temp
- network I/O
- disk I/O
- swap per-process
- GPU VRAM per-process

Widget UX
- compact/expanded
- vertical layout
- configurable cards
- dark/light
- size presets

Alerts & Safety
- thresholds
- KDE notifications
- emergency coolinge
- Safety Agent
- audit log

Developer Mode
- dev services
- port watcher
- project mode
- Docker monitor
- Ollama monitor
- MCP monitor

Agent Mode
- heartbeat API
- agent status
- task hierarchy
- last success/failure

Server Mode
- ping monitor
- game server control
- remote node agent

Desktop Integration
- tray icon
- service manager
- read-only mode
- doctor command
- debug bundle

Visual
- theme packs
- OLED mode
- ZTN theme
- minimal/premium UI


Önce: SQLite gerçekten gerekli mi?
Doc'ta 4 farklı veri tipi var ama hepsinin saklama ihtiyacı aynı değil:
VeriYazım sıklığıSorgu paterniDoğru çözümMetric samples (CPU/GPU/RAM/RPM)2 sn'de bir, sürekliSon N dakika grafiğiRing buffer (RAM) + opsiyonel rollupAudit log (user actions)Sık değil, event-basedKronolojik listeSQLiteAlert eventsSeyrekFiltreli listeSQLiteFan curve / profile configÇok seyrekDirekt okumaJSON dosya
Kritik içgörü: 2 saniyede bir metric'i SQLite'a yazmak gereksiz. 24 saat × 43200 sample × 8 metric ≈ 350K row/gün. Disk yazımı, fsync yükü, SSD aşınması, hepsi boşa.
Önerdiğim mimari
1. Hot data (son 1-2 saat) → RAM ring buffer
Go tarafında basit bir struct:
gotype MetricRing struct {
    samples [3600]Sample  // 1 saat @ 1sn
    head    int
    mu      sync.RWMutex
}
Widget grafikleri buradan okur. WebSocket veya HTTP pull, fark etmez. Restart'ta kaybolur — zaten umursamıyorsun, son 1 saat metric kim ne yapacak.
2. Warm data (son 7-30 gün) → SQLite, downsampled
1 dakikada bir ring buffer'dan aggregate (avg, min, max) alıp SQLite'a yaz.
1 saniye → 1 dakika rollup:  60x azalma
Bir günde: 1440 row/metric  (350K yerine)
Bu Prometheus'un yaptığı şey, sen mini versiyonunu yapıyorsun.
3. Audit & alert events → ayrı SQLite tabloları
Bunlar zaten az ve önemli, rollup gerekmez.
Tek dosya, çok tablo
~/.local/share/rigpanel/rigpanel.db
İki dosya yapma (history.sqlite + actions.log doc'taki gibi). Tek dosya, ATTACH derdi yok, backup kolay.
Şema önerisi
sql-- Rollup metrics (1 dakika granül)
CREATE TABLE metrics_1m (
    ts          INTEGER NOT NULL,           -- unix epoch
    metric      TEXT NOT NULL,              -- 'cpu_temp', 'gpu_temp', 'fan0_rpm', ...
    avg_val     REAL NOT NULL,
    min_val     REAL NOT NULL,
    max_val     REAL NOT NULL,
    PRIMARY KEY (metric, ts)
) WITHOUT ROWID;

CREATE INDEX idx_metrics_ts ON metrics_1m(ts);

-- Audit (user/system actions)
CREATE TABLE audit_log (
    id          INTEGER PRIMARY KEY,
    ts          INTEGER NOT NULL,
    actor       TEXT NOT NULL,              -- 'user', 'safety_agent', 'system'
    action      TEXT NOT NULL,              -- 'fan_mode_change', 'profile_apply'
    payload     TEXT,                       -- JSON
    result      TEXT NOT NULL               -- 'success', 'denied', 'error'
);

CREATE INDEX idx_audit_ts ON audit_log(ts DESC);

-- Alerts
CREATE TABLE alert_events (
    id          INTEGER PRIMARY KEY,
    ts          INTEGER NOT NULL,
    severity    TEXT NOT NULL,              -- 'warning', 'critical', 'recovery'
    source      TEXT NOT NULL,              -- 'gpu_temp', 'fan_write_fail'
    value       REAL,
    threshold   REAL,
    message     TEXT NOT NULL,
    acked       INTEGER DEFAULT 0
);

CREATE INDEX idx_alerts_ts ON alert_events(ts DESC);

-- Fan events (mode changes, emergency cooling)
CREATE TABLE fan_events (
    id          INTEGER PRIMARY KEY,
    ts          INTEGER NOT NULL,
    event_type  TEXT NOT NULL,              -- 'mode_switch', 'emergency', 'curve_apply'
    from_state  TEXT,
    to_state    TEXT,
    trigger     TEXT,                       -- 'user', 'auto', 'safety'
    meta        TEXT                        -- JSON
);
WITHOUT ROWID metric tablosu için önemli — composite primary key'le storage daha kompakt.
Pragma ayarları (zorunlu)
Doc'ta hiç yok ama bunlar olmadan widget açıkken backend yazınca lock yersin:
sqlPRAGMA journal_mode = WAL;          -- concurrent reader/writer
PRAGMA synchronous = NORMAL;        -- FULL gereksiz, NORMAL crash-safe
PRAGMA busy_timeout = 5000;         -- 5sn lock bekle
PRAGMA foreign_keys = ON;
PRAGMA temp_store = MEMORY;
PRAGMA mmap_size = 134217728;       -- 128MB mmap, küçük DB için yeterli
Go'da mattn/go-sqlite3 veya daha hızlı modernc.org/sqlite (pure Go, CGO yok — cross-compile kolay). Senin durumunda modernc.org/sqlite öneririm; CachyOS'ta bir derdin yok ama AUR paketi yaparken CGO bağımlılığı çıkmasın.
Retention (kritik, doc'ta yok)
Background job, günde bir kez:
sql-- Son 30 günden eski metric'leri sil
DELETE FROM metrics_1m WHERE ts < strftime('%s', 'now', '-30 days');

-- Audit log son 90 gün
DELETE FROM audit_log WHERE ts < strftime('%s', 'now', '-90 days');

-- Alert son 30 gün (acked olanlar)
DELETE FROM alert_events 
WHERE ts < strftime('%s', 'now', '-30 days') AND acked = 1;

-- Aylık VACUUM
VACUUM;
30 gün metric × 8 metric × 1440 dakika ≈ 350K row. Disk'te ~30-50 MB. Kabul edilebilir.
Daha da basitleştirmek istersen
Phase 1'de SQLite'ı tamamen atla. Sadece:

RAM ring buffer (son 1 saat metric)
JSON append-only log dosyası audit için (actions.jsonl)
JSON config

SQLite'ı ne zaman ekle:

Audit log'u UI'dan filtreli aramaya başlayınca
1 saatten uzun grafikler isteyince
Alert history paneli yapınca

Yani Phase 2 işi, Phase 1 değil. Solo founder olarak bir tablo bile kurmadan çalışan bir backend çıkarmak daha hızlı.

Sana net soru: Bu projede grafiklerde kaç saatlik geçmiş göstermek istiyorsun?

Sadece son 1 saat → SQLite gerek yok, ring buffer yeter
Son 24 saat → SQLite + rollup şart
Haftalık/aylık trendler → SQLite + 2 seviyeli rollup (1m + 1h)

Buna göre şemayı sadeleştirebiliriz.