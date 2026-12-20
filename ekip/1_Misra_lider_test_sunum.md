# Mısra – Lider, test ve sunum

## Bu klasördeki dosyalar
| Dosya | Ne işe yarar |
|---|---|
| README.md | Projenin tam tanıtımı: amaç, teknolojiler, mimari, akış şemaları, API, maliyet |
| PROJE_PLANI.md | Projenin başında yapılan plan: görev dağılımı, sprintler, kurallar |
| PROJE_DURUMU.md | Ne bitti, ne kaldı listesi |
| render.yaml | Siteyi Render'a kuran ayar dosyası (web servisi + PostgreSQL) |
| backend/tests/test_kap.py | 43 otomatik test (bildirim, mama/su, spam kuralı, giriş, panel, fotoğraf) |
| sema/ | Akış şemaları ve ekran görüntüleri (sunum için) |
| etiketler/ | 6 temsili QR etiketi ve A4 baskı PDF'i |

## Jira görevleri
PK-1 (gereksinimler ve roller), PK-2 (GitHub ve Jira bağlantısı), PK-12 (uçtan uca test), PK-21 (otomatik testler), PK-22 (siteyi Render'a yükleme), PK-31 (mama/su ayrımı, ortak görev).
PK-24 (rapor boşlukları ve sunum videosu) sende.

## Testleri çalıştırma
```
cd backend
pip install -r requirements.txt
python -m pytest -q tests
```
Beklenen sonuç: `43 passed`.

## Sunumda gösterilecek akış
1. https://patikap.onrender.com açılır (ilk açılış 30–60 sn sürebilir, ücretsiz sunucu uyuyor; sunumdan 5 dk önce bir kez aç).
2. Telefonla bir QR etiketi okutulur → kap sayfası açılır.
3. Mama+su kabında (HB-003) "Su: Boş" bildirilir, sonra "Mamayı doldurdum" denir.
4. Haritada kabın rengi değişir; panelde "Su bitmiş" sayısı artar.
5. Kırık bildirimi fotoğrafla yapılır, panelden fotoğraf açılıp "Çözüldü" denir.
