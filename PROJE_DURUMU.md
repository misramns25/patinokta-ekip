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

## Ekip arkadaşlarının yapacakları

Her görevin adım adım açıklaması Jira'da yazılı. PK-25…PK-28'i Mısra tamamladı ve Jira'da kendisine atadı; ekip arkadaşları bu kısımları inceleyip isterse geliştirir (kendi dallarında, kendi commit'leriyle). Herkes kendi dalında çalışıp commit mesajına görev numarasını yazacak, pull request açacak; Mısra inceleyip birleştirecek.

### Uğur (backend)

- [ ] Kendi alanındaki kodu oku ve sunumda anlatabilecek hale gel: `backend/routers/kap.py`, `routers/panel.py`, `auth.py`, `durum.py`
- [x] **PK-25** Arıza bildirimine fotoğraf yükleme servisi *(Mısra tamamladı)*
- [x] **PK-26** Giriş yapmış gönüllünün bildirimlerini hesabına kaydetme ve geçmiş servisi *(Mısra tamamladı)*

### Esmanur (frontend)

- [ ] Kendi taslaklarının (harita, yönetici paneli, bildirim sayfası) API'ye nasıl bağlandığını incele: `frontend/harita.html`, `panel.html`, `js/panel.js`, `js/kap.js`, `js/ortak.js`
- [x] **PK-27** Sitenin tanıtım (giriş) sayfası *(Mısra tamamladı)*
- [x] **PK-28** Gönüllü kayıt/giriş ekranı ve QR sayfasına fotoğraf seçme *(Mısra tamamladı)*

### Nihal (veritabanı)

- [ ] Şemayı ve örnek veriyi incele: `db/schema.sql`, `db/ornek_veri.sql`, `backend/models.py`, `backend/baslangic.py`, `scripts/qr_uret.py`
- [ ] **PK-29** Gerçek kap konumlarını panelden gir, deneme verisini kaldır *(panelde Kaldır butonu ve `db/deneme_kaplarini_kaldir.sql` hazır; sahada konumların girilmesi ve Render'da `ORNEK_VERI=false` kaldı)*
- [ ] **PK-30** Veritabanı yedekleme ve 30 günlük yenileme planı *(rehber `db/YEDEKLEME.md` hazır; ilk yedeğin alınması kaldı)*
- [ ] **PK-23** QR etiketlerini bas, kaplara yerleştir, sahada test et

### Başlarken (herkes)

```bash
git clone https://github.com/misramns25/patinokta-ekip.git
cd patinokta-ekip/backend
python -m venv venv && venv\Scripts\activate     # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
pytest -v                                         # 25 test geçmeli
git checkout -b feature/PK-25-foto                # kendi görev numaranla
```

## İsteğe bağlı geliştirmeler

- [ ] Mama ve suyun ayrı takibi

## Commit kuralı (hatırlatma)

Her commit mesajı Jira görev numarasıyla başlasın, böylece Jira'da görünür:

```
git commit -m "PK-23 saha kurulumu için gerçek kap konumları eklendi"
```
