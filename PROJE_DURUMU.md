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
- [x] 25 otomatik test, hepsi geçiyor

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

### 2. Saha denemesi (PK-23)

- [ ] Panelden gerçek kapları haritaya tıklayarak ekle (deneme kaplarının yerine)
- [ ] Her kabın QR etiketini panelden indir, laminasyonlu bastır
- [ ] Hasanağa Bahçesi'ndeki kaplara yapıştır, her birini telefonla okutup kontrol et
- [ ] Birkaç gün bildirim topla

### 3. Rapor (PK-24)

- [ ] Danışman adını yaz
- [ ] QR etiketi fiyatını ve geliştirme saatlerini maliyet tablosuna yaz
- [ ] Pilotta gerçekte kaç kap olduğunu yaz (raporda 20 varsayıldı)
- [ ] Saha denemesi sonuçlarını yaz: kaç kap, hangi tarihler, kaç bildirim
- [ ] Ekran görüntülerini ekle (harita, panel, QR sayfası)

### 4. Sunum ve video (PK-24)

- [ ] 2–3 dakikalık video: telefonla QR okut → "Boş" bildir → haritada turuncu olsun → biri "Ben doldurdum" desin → yeşil olsun → panelde arıza kapat
- [ ] Sunum slaytları: sorun, çözüm, canlı demo, teknolojiler, Jira/GitHub ekranları, maliyet, gelecek çalışmalar
- [ ] Sunumdan önce siteyi bir kez açıp uyandır (ücretsiz plan uykuya geçiyor)

### 5. Dikkat

- [ ] **Render veritabanı 30 gün sonra sona eriyor** (yaklaşık 19 Ocak 2027). Sunum tarihinden önce Render'dan yeniden oluştur.
- [ ] Atlassian şifresini değiştir (sohbete yazılmıştı)

## İsteğe bağlı geliştirmeler

- [ ] Kırık/kirli bildirimine fotoğraf yükleme
- [ ] Gönüllüler için kayıt/giriş ekranı
- [ ] Siteye tanıtım (giriş) sayfası
- [ ] Mama ve suyun ayrı takibi

## Commit kuralı (hatırlatma)

Her commit mesajı Jira görev numarasıyla başlasın, böylece Jira'da görünür:

```
git commit -m "PK-23 saha kurulumu için gerçek kap konumları eklendi"
```
