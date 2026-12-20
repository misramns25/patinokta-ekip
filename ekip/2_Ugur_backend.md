# Uğur – Backend (FastAPI)

## Bu klasördeki dosyalar
| Dosya | Ne işe yarar |
|---|---|
| backend/main.py | Uygulamanın girişi; sayfa adresleri (/, /harita, /panel, /kap/HB-001) ve servisler burada bağlanır |
| backend/database.py | PostgreSQL bağlantısı (DATABASE_URL ortam değişkeninden) |
| backend/schemas.py | API'nin aldığı ve döndüğü veri biçimleri (Pydantic) |
| backend/durum.py | Kabın durumunu hesaplar: mama ve su ayrı; biri boşsa kap boş; 24 saat eskime, 48 saat kritik |
| backend/auth.py | Şifre özetleme (PBKDF2), JWT üretimi, belediye rolü kontrolü |
| backend/qr.py | Kap için QR etiketi PNG'si üretir |
| backend/routers/kap.py | Kap bilgisi ve bildirim servisleri; 10 dakika spam kuralı (mama, su ve arıza için ayrı) |
| backend/routers/giris.py | Gönüllü kaydı, giriş, "Bildirimlerim" |
| backend/routers/panel.py | Belediye paneli: rapor, arıza listesi, çözüldü, kap ekleme/kaldırma |
| backend/routers/foto.py | Kırık/kirli bildirimine fotoğraf ekleme |
| backend/requirements.txt | Gerekli Python paketleri |
| backend/.env.example | Ortam değişkenleri örneği (gerçek şifre yazılmaz) |

## Jira görevleri
PK-6, PK-7, PK-8, PK-13, PK-14, PK-17, PK-20, PK-25, PK-26, PK-31 (ortak)

## Örnek: bildirim gönderme
```
POST /api/kap/HB-003/bildirim
{"tur": "bos", "icerik": "su"}
```
`tur`: bos, dolu, dolduruldu, kirik, kirli. Mama+su kabında doluluk bildiriminde `icerik` (mama / su) zorunludur; kırık/kirli için gönderilmez.

## Çalıştırma
Tek başına çalışmaz; veritabanı dosyaları (Nihal) ve sayfalar (Esmanur) ile birlikte tam projede çalışır:
```
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```
Sonra http://localhost:8000/docs adresinde tüm servisler denenebilir.
