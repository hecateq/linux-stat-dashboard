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

---

## 6. Web Dashboard (`static/`)

Web dashboard responsive ve modüler bir tasarıma sahiptir:
- **Identity & Firewall:** Sunucu kimliği ve listening sockets detayları.
- **Docker Containers:** Docker servisi aktif olduğunda `docker stats` verisini parse ederek aktif container'ların CPU, Bellek ve yüzdelik kullanımlarını gösterir.
- **History & Trends:** CPU, Bellek, Disk I/O ve GPU sıcaklık verilerini sunucuda persist edilen history sample'ları üzerinden görselleştirir.

---

## 7. KDE Plasma Widget

Masaüstüne pinlenebilen widget iki mod sunar:
- **Collapsed Mode (Özet):** Sunucu genel sağlık durumunu `health.status` değerine göre (healthy, watch, critical) dinamik renk bandıyla ve `bestCpuTemp()` ile AMD/Intel işlemcilerin sıcaklık fallback'leriyle gösterir.
- **Expanded Mode (Detaylı):** Tüm detay kartlarını, preset fan profili butonlarını (`Silent`, `Balanced`, `Performance`, `Extreme`) ve manual fan slider denetimini açar.

---

## 8. Test ve Doğrulama

Toplam 109 testlik unittest paketi `tests/test_monitoring_wave.py` altında toplanmıştır:
```bash
python3 -m unittest tests.test_monitoring_wave -v
```
Bu testler API endpoint korumalarını, sanitize mekanizmasını, disk doluluk ve fan curve otomasyon kurallarını, Phase 2 özelliklerini (doctor payload, smart alerts, health score, capability matrix, exposure risk labels, audit log metadata, snapshot export) sahte handler ve mocks yardımıyla test eder.
