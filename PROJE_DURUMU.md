# PatiKap – Proje Durumu ve Yapılacaklar

> Son güncelleme: 20 Aralık 2026

## Kısa özet

Yazılım tarafı bitti ve canlıda çalışıyor. Kalan işler: ekip arkadaşlarını Jira'ya eklemek, QR etiketlerini sahaya koymak, saha sonuçlarını rapora yazmak ve sunumu hazırlamak.

## Bağlantılar

| Ne | Adres |
|---|---|
| Canlı site (harita) | https://patikap.onrender.com |
| QR sayfası örneği | https://patikap.onrender.com/kap/HB-001 |
| Belediye paneli | https://patikap.onrender.com/panel |
| API belgesi | https://patikap.onrender.com/docs |
| GitHub deposu | https://github.com/misramns25/patinokta-ekip |
| Jira (PK) | https://misramns25.atlassian.net/jira/software/projects/PK/boards/34/backlog |
| Sene sonu raporu | https://claude.ai/artifact/H2xpDJCymUPvgKMQ63fmQR |

## Bitenler

### Yazılım

- [x] PostgreSQL şeması: bölge, kap, kullanıcı, bildirim tabloları
- [x] FastAPI backend, 11 API uç noktası
- [x] QR sayfası: Dolu, Boş, Kırık, Kirli ve "Ben doldurdum" butonları
- [x] Herkese açık harita: bölge butonları, renkli noktalar, 30 sn'de bir yenileme
- [x] Belediye paneli: giriş, rapor, arıza listesi ve "Çözüldü", haritaya tıklayarak kap ekleme, QR indirme
- [x] Kurallar: 10 dk spam koruması, 24 saat eskime, 48 saat kritik, 2+ kişi bildirirse öncelikli arıza
- [x] Güvenlik: şifreler PBKDF2 ile saklanıyor, JWT ile giriş, XSS koruması, belediye hesabı web'den açılamıyor
- [x] QR etiketi üretimi (panelden PNG olarak indirilebiliyor)
- [x] 36 otomatik test, hepsi geçiyor
- [x] Tanıtım sayfası, gönüllü kayıt/giriş ve bildirim geçmişi, arızaya fotoğraf ekleme, panelden kap kaldırma

### Altyapı ve proje yönetimi

- [x] Jira projesi (PK): 4 sprint, 24 görev
- [x] GitHub deposu, Esmanur'un taslakları geçmişte korunarak
- [x] Jira ve GitHub bağlantısı (GitHub for Atlassian)
- [x] Render'da yayına alma; GitHub'a her gönderimde site kendiliğinden güncelleniyor
- [x] README.md, akış şemaları (kullanıcı akışı, mimari, geliştirme akışı, veritabanı)
- [x] Sene sonu raporu güncel sisteme göre yazıldı

## Yapılacaklar

### 1. Ekip (yarın)

- [ ] Nihal, Uğur ve Esmanur'u Jira projesine davet et (Paylaşın → e-posta → Üye)
- [ ] Davetleri kabul edince Claude'a "eklendiler" yaz; görevleri etiketlere göre atanacak
- [ ] Arkadaşları GitHub deposuna da collaborator olarak ekle (Settings → Collaborators)
- [ ] Herkes GitHub ve Jira'da aynı e-postayı kullansın
- [ ] Jira'da Sprint 1'i başlat, biten görevleri ilgili kişiyle birlikte "Tamamlandı"ya çek

### 2. Temsili QR etiketleri (PK-23) – tamamlandı

- [x] Sahaya gerçek kap konmayacak; 6 deneme kabı için temsili QR etiketleri üretildi (`etiketler/`)
- [ ] Sunumda göstermek için A4 PDF'i yazdır; demo sırasında telefonla okut

### 3. Rapor (PK-24)

- [ ] Danışman adını yaz
- [ ] QR etiketi fiyatını ve geliştirme saatlerini maliyet tablosuna yaz
- [ ] Maliyet tablosundaki 20 kap varsayımını gözden geçir (demo: 6 temsili kap)
- [ ] Ekran görüntülerini ekle (harita, panel, QR sayfası)

### 4. Sunum ve video (PK-24)

- [ ] 2–3 dakikalık video: telefonla QR okut → "Boş" bildir → haritada turuncu olsun → biri "Ben doldurdum" desin → yeşil olsun → panelde arıza kapat
- [ ] Sunum slaytları: sorun, çözüm, canlı demo, teknolojiler, Jira/GitHub ekranları, maliyet, gelecek çalışmalar
- [ ] Sunumdan önce siteyi bir kez açıp uyandır (ücretsiz plan uykuya geçiyor)

### 5. Dikkat

- [ ] **Render veritabanı 30 gün sonra sona eriyor** (yaklaşık 19 Ocak 2027). Sunum tarihinden önce Render'dan yeniden oluştur.
- [ ] Atlassian şifresini değiştir (sohbete yazılmıştı)

## Görevler kişi kişi

31 görevden 29'u tamamlandı. Tamamlanan görevleri Mısra (Claude yardımıyla) yaptı ve Jira'da kendisine atadı; etiketler görevin kimin alanında olduğunu gösterir. Ekip arkadaşları kendi alanlarını inceleyip isterse geliştirir; değişiklikleri kendi commit'leriyle gelir. Her kişinin dosyaları ve görevleri `ekip/` klasöründe ayrıca açıklandı.

### Uğur (backend)
- [x] PK-6 FastAPI iskeleti ve PostgreSQL bağlantısı
- [x] PK-7 Kap bilgisini döndüren servis
- [x] PK-8 Bildirim servisi
- [x] PK-13 Gönüllü kaydı ve JWT ile giriş
- [x] PK-14 Paneli yalnızca belediyeye açan yetki kontrolü
- [x] PK-17 Arızayı "çözüldü" yapan servis
- [x] PK-20 10 dakika spam ve 24 saat eskime kuralları
- [x] PK-25 Arıza bildirimine fotoğraf yükleme
- [x] PK-26 Gönüllünün bildirimlerini hesabına kaydetme ve geçmiş

### Nihal (veritabanı)
- [x] PK-3 Veritabanı şeması
- [x] PK-4 Örnek bölge ve kap verisi
- [x] PK-11 QR üreten betik
- [x] PK-18 "Doldurdum" kaydı ve durum hesabının doğrulanması
- [x] PK-23 Temsili QR etiketleri (`etiketler/`, sahaya konmayacak)
- [x] PK-29 Kap ekleme/kaldırma; kapsam değişti, 6 deneme kabı demo verisi olarak kalıyor
- [x] PK-30 Yedekleme ve 30 günlük yenileme planı (`db/YEDEKLEME.md`)

### Esmanur (frontend)
- [ ] PK-5 QR sayfası ve panel ekran taslakları (Esmanur'un kendi taslakları; Jira'da ona atandı)
- [x] PK-9 Kap sayfası ve butonları
- [x] PK-10 Kap sayfasının API'ye bağlanması ve teşekkür mesajı
- [x] PK-15 Giriş ve panel sayfaları
- [x] PK-16 Panelde filtre ve arıza listesi
- [x] PK-19 Leaflet haritası, renkli noktalar
- [x] PK-27 Tanıtım sayfası
- [x] PK-28 Gönüllü kayıt ekranı ve fotoğraf seçme

### Mısra (lider, test, sunum)
- [x] PK-1 Gereksinimler ve roller
- [x] PK-2 GitHub ve Jira bağlantısı
- [x] PK-12 Uçtan uca test
- [x] PK-21 Otomatik testler (43 test)
- [x] PK-22 Siteyi Render'a yükleme
- [ ] PK-24 Sene sonu raporu ve sunum videosu (rapor ve slaytlar hazır; boşluklar ve video kaldı)

### Ortak
- [x] PK-31 Mama ve suyun ayrı takibi (backend + frontend)

### Başlarken (herkes)

```bash
git clone https://github.com/misramns25/patinokta-ekip.git
cd patinokta-ekip/backend
python -m venv venv && venv\Scripts\activate     # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
pytest -q                                         # 43 test geçmeli
```

## İsteğe bağlı geliştirmeler

- [x] Mama ve suyun ayrı takibi (PK-31)

## Commit kuralı (hatırlatma)

Her commit mesajı Jira görev numarasıyla başlasın, böylece Jira'da görünür:

```
git commit -m "PK-23 saha kurulumu için gerçek kap konumları eklendi"
```
