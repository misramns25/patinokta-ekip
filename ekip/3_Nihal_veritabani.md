# Nihal – Veritabanı (PostgreSQL)

## Bu klasördeki dosyalar
| Dosya | Ne işe yarar |
|---|---|
| db/schema.sql | Tablolar: lokasyon, kap, kullanici, bildirim (icerik: mama/su), foto |
| db/ornek_veri.sql | 4 bölge ve 6 örnek kap (HB-001 mama, HB-002 su, HB-003 mama+su …) |
| db/deneme_kaplarini_kaldir.sql | Sunum sonrası örnek kapları temizler |
| db/YEDEKLEME.md | pg_dump ile yedek alma ve geri yükleme |
| backend/models.py | Aynı tabloların Python (SQLAlchemy) karşılığı |
| backend/baslangic.py | Site açılırken tabloları kurar, eksik sütunu (bildirim.icerik) ekler, örnek veriyi yükler |
| scripts/qr_uret.py | Her kap için QR etiketi üretir |
| scripts/yonetici_olustur.py | Belediye hesabı oluşturur |

Temsili QR etiketleri (PK-23) Mısra'nın paketinde, `etiketler/` klasöründe.

## Jira görevleri
PK-3, PK-4, PK-11, PK-18, PK-23, PK-29, PK-30

## Tablolar arası ilişki
lokasyon 1—N kap 1—N bildirim N—1 kullanici; bildirim 1—1 foto.
Kabın durumu tabloda tutulmaz; son bildirimlerden hesaplanır (mama ve su ayrı ayrı).

## Yerelde kurulum
```
createdb patikap
psql patikap -f db/schema.sql
psql patikap -f db/ornek_veri.sql
```
