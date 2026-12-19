-- PatiKap örnek verisi (İzmir pilot bölgeleri)
-- Çalıştırma: psql -d patikap -f db/ornek_veri.sql
-- Koordinatlar YAKLAŞIKTIR. Gerçek kap konumlarını yönetici panelinde
-- haritaya tıklayarak girin; buradakiler sadece deneme içindir.

INSERT INTO lokasyon (ad, kod_on, enlem, boylam) VALUES
    ('Buca – Hasanağa Bahçesi', 'HB', 38.382500, 27.183300),
    ('Alsancak – Gar çevresi',  'AL', 38.436100, 27.145800),
    ('Konak – Merkez',          'KN', 38.418900, 27.128700),
    ('Bornova – Küçükpark',     'BR', 38.461500, 27.220500);

INSERT INTO kap (kod, lokasyon_id, aciklama, tur, enlem, boylam) VALUES
    ('HB-001', 1, 'Giriş, bankların yanı', 'mama',    38.382700, 27.183000),
    ('HB-002', 1, 'Havuz kenarı',          'su',      38.382200, 27.183800),
    ('HB-003', 1, 'Spor alanı',            'mama_su', 38.383000, 27.184100),
    ('AL-001', 2, 'Gar önü',               'su',      38.436300, 27.145500),
    ('KN-001', 3, 'Saat Kulesi yanı',      'mama',    38.418700, 27.129100),
    ('BR-001', 4, 'Küçükpark girişi',      'mama_su', 38.461700, 27.220200);

-- Belediye kullanıcısı SQL ile değil, şifresi güvenli saklansın diye
-- scripts/yonetici_olustur.py ile oluşturulur.

INSERT INTO bildirim (kap_id, tur, cihaz_izi, tarih) VALUES
    (1, 'dolduruldu', 'ornek', (NOW() AT TIME ZONE 'utc') - INTERVAL '3 hours'),
    (2, 'bos',        'ornek', (NOW() AT TIME ZONE 'utc') - INTERVAL '40 minutes'),
    (3, 'kirik',      'ornek', (NOW() AT TIME ZONE 'utc') - INTERVAL '5 hours'),
    (3, 'dolu',       'ornek', (NOW() AT TIME ZONE 'utc') - INTERVAL '5 hours'),
    (4, 'dolu',       'ornek', (NOW() AT TIME ZONE 'utc') - INTERVAL '60 hours');
