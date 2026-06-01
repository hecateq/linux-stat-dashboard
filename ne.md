Sistem İzleme

CPU kullanımı (core bazlı, frekans, sıcaklık)
RAM / Swap kullanımı ve top tüketiciler
Disk I/O, doluluk, SMART sağlık durumu
GPU kullanımı, VRAM, sıcaklık (NVIDIA/AMD/Intel)
Ağ trafiği (interface bazlı upload/download, bağlantılar)
Sistem yükü (load average), uptime
Sıcaklık sensörleri ve fan hızları
Güç tüketimi / batarya durumu


Çekirdek Sistem İzleme
CPU kullanım yüzdesi
CPU çekirdek bazlı kullanım
CPU sıcaklığı
CPU frekans takibi
CPU boost / governor durumu
RAM kullanımı
Swap kullanımı
Disk kullanım oranı
Disk okuma/yazma hızı
Disk sağlık durumu
NVMe sıcaklık takibi
Sistem uptime bilgisi
Load average takibi
Kernel sürümü gösterimi
Dağıtım bilgisi gösterimi
Oturum tipi gösterimi: Wayland / X11

Paket Yönetimi

Yüklü paket listesi ve boyutları
Güncelleme kontrolü ve toplu güncelleme
Eski/kullanılmayan paketleri temizleme
Repo yönetimi



Disk & Dosya Sistemi

Mount/unmount işlemleri
Disk kullanım haritası (en büyük klasörler/dosyalar)
Duplicate dosya tespiti
Trash temizleme
LVM / RAID durumu



Ağ

Açık portlar ve dinleyen servisler
Aktif bağlantılar (kim nereye bağlı)
DNS/ping/traceroute araçları
Firewall (ufw/iptables/nftables) kuralları
VPN bağlantı yönetimi
Wi-Fi ağları, sinyal gücü
Bandwidth limit/shaping



Donanım

CPU/GPU/RAM/Anakart bilgisi
USB/PCI cihazları
Kernel ve sürücü versiyonları
Disk modeli ve sağlığı



Performans & Optimizasyon

Benchmark araçları (CPU, disk, ağ)
Bottleneck tespiti
CPU governor ayarı (performance/powersave)
I/O scheduler değiştirme
ZRAM / Swap ayarları
Thermal throttling tespiti



Genel

Dashboard (özelleştirilebilir widget'lar)
Bildirim/alarm sistemi (eşik bazlı)
CLI + TUI + GUI modu
Uzaktan SSH üzerinden başka makineyi izleme
Export (JSON/CSV/Prometheus metrics)
Dark/light tema
Kısayol tuşları
Log/rapor geçmişi
Plugin/script desteği




1. Kaynak ve Performans İzleme
Anlık İşlemci (CPU) Takibi: Çekirdek bazlı kullanım oranları, sıcaklık değerleri ve frekans hızı.

Bellek (RAM & Swap) Yönetimi: Kullanılan, önbelleğe alınan ve boşta kalan miktarların görselleştirilmesi.

Disk I/O Analizi: Okuma/yazma hızları, disk doluluk oranları ve partition sağlık durumu (S.M.A.R.T. verileri).

GPU Monitor: VRAM kullanımı, sıcaklık ve grafik işlemci yükü (özellikle yüksek performanslı donanımlar için).

Günlük ve Dosya Sistemi (Logs & Files)
Real-time Log Streamer: /var/log altındaki kritik logları veya uygulama bazlı log dosyalarını anlık filtreleyerek (grep benzeri) akıtma.

Dosya Değişiklik Takibi: Belirli klasörlerdeki dosya değişikliklerini (create, delete, modify) izleyen bir "File Watcher" mekanizması.

Disk Temizlik Aracı: Paket yöneticisi önbelleği (apt cache), geçici dosyalar (temp) ve kullanılmayan Docker imajları için otomatik temizlik önerileri.


Güç Profilleri: Performans veya enerji tasarrufu modları arasında geçiş yapabilme.



Oyun ve Düşük Gecikme Modu
Game mode aç/kapat
Oyun profili otomasyonu
CPU performans modu
GPU performans modu
Gereksiz servisleri kapatma
Discord / Steam / Lutris / Heroic durum paneli



KDE / Masaüstü Entegrasyonu
KDE Plasma tema durumu
Global theme değiştirme
Icon theme değiştirme
Cursor theme değiştirme
Window decoration değiştirme
KWin script yönetimi
Plasma widget yönetimi
Panel yedekleme
Panel geri yükleme
KDE ayar yedeği alma
Wayland uyumluluk kontrolü
Ekran düzeni kaydetme
Çoklu monitör profil yönetimi




Geliştirici Araçları
Node.js sürüm kontrolü
Python sürüm kontrolü
Go sürüm kontrolü
Java sürüm kontrolü
Docker durumu
Docker container listesi
Docker resource kullanımı
PostgreSQL servis durumu
Redis servis durumu
MongoDB servis durumu
Açık localhost portları
Port çakışması tespiti
Proje klasörü hızlı erişim
Terminal komut kısayolları
Git durum paneli



Otomasyon Sistemi
Sıcaklık artınca fan profilini değiştirme
Oyun açılınca performans profiline geçme
Kod editörü açılınca geliştirici profiline geçme
Pil seviyesi düşünce güç tasarrufuna geçme
Disk dolunca temizlik önerisi verme
Kritik servis durunca bildirim gönderme
Belirli saatlerde sistem kontrolü
Güncelleme sonrası sağlık kontrolü
Boot sonrası otomatik rapor üretme
Kural tabanlı aksiyon sistemi



Bildirim ve Uyarılar
Kritik sıcaklık bildirimi
Yüksek RAM kullanımı bildirimi
Yüksek CPU kullanımı bildirimi
Disk doluluk bildirimi
Servis çökme bildirimi
Ağ kopma bildirimi
Güncelleme bildirimi
Fan arızası bildirimi
GPU power limit uyarısı
Snapshot hatırlatması



Arayüz Özellikleri
Modern dashboard
Kompakt mod
Genişletilmiş mod
Kart tabanlı görünüm
Sürükle-bırak kart düzenleme
Özelleştirilebilir widget sistemi
Dark / Light tema
KDE temasına otomatik uyum
Sistem tepsisi entegrasyonu
Mini floating monitor
Grafik tabanlı veri gösterimi
Hızlı aksiyon butonları
Arama paneli
Komut paleti



Yedekleme ve Geri Yükleme
Sistem ayar yedeği
KDE ayar yedeği
Fan profili yedeği
Performans profili yedeği
Uygulama ayar yedeği
Paket listesi yedeği



Süreç ve Servis Yönetimi
Aktif process listesi
CPU’ya göre process sıralama
RAM’e göre process sıralama
GPU’ya göre process sıralama
Process sonlandırma
Process önceliği değiştirme
Systemd servis listesi
Servis başlatma
Servis durdurma
Servis yeniden başlatma
Boot sırasında açılan servisler
Başlangıç uygulamaları yönetimi
Hatalı servisleri gösterme



CachyOS / Arch Odaklı Özellikler
Pacman güncelleme risk kontrolü
AUR paket risk göstergesi
Orphan package temizleme önerisi
Pacman lock kontrolü
Mirror hız testi
Mirror otomatik sıralama
Kernel varyantı karşılaştırma
CachyOS kernel durumu
Scheduler bilgisi gösterimi
BORE / EEVDF / farklı scheduler kontrolü
Paket güncellemeden önce snapshot önerisi
Güncelleme sonrası otomatik sağlık testi


Çoklu Monitör Profilleri
Kodlama ekran düzeni profili
Oyun ekran düzeni profili
Yayın/recording ekran düzeni profili
Tek monitör modu
Dikey monitör özel profil
Refresh rate kontrolü
Resolution kontrolü
VRR aktif/pasif kontrolü
Monitör bazlı brightness kontrolü
Monitör bazlı scaling profili
Dock/undock sonrası otomatik ekran düzeni




Geliştirici Workflow Genişletmeleri

node_modules klasörlerini bulma ve toplu silme (proje bazlı)




Monitor profilleri (oyun / iş / gece)


Hızlı Aksiyon (Komut Paleti İçin)

Tek tuşla geliştirme ortamını kapat (Docker stop all, Node kill all)
Tek tuşla "boss mode" — tarayıcı/Discord kapat
Anlık screenshot + OCR
Pano (clipboard) geçmişi
Snippet manager (sık kullanılan komutlar)


Ağ Detay

Hangi process internete bağlı (per-app bandwidth)
DNS değiştirme presetleri (Cloudflare/Google/local)
/etc/hosts hızlı düzenleme
Local domain test (*.local, *.test)



OOM killer geçmişi (hangi process öldü)


Bluetooth cihaz yönetimi (kulaklık/controller)
Audio output hızlı değiştirme (PipeWire/PulseAudio)