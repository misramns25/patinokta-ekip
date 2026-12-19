-- PK-29: Gerçek kaplar panelden eklendikten sonra deneme kaplarını kaldırır.
-- Kaplar silinmez, pasif yapılır; geçmiş bildirimler korunur.
-- Render'da: patikap-db → Connect → harici bağlantı adresiyle
--   psql "<adres>" -f db/deneme_kaplarini_kaldir.sql
-- Bunun yerine panelde her kabın yanındaki "Kaldır" butonu da kullanılabilir.

UPDATE kap
SET aktif = FALSE
WHERE kod IN ('HB-001', 'HB-002', 'HB-003', 'AL-001', 'KN-001', 'BR-001')
  AND aktif = TRUE;

SELECT kod, aciklama, aktif FROM kap ORDER BY kod;
