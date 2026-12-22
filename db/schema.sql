-- PatiKap veritabanı şeması (PostgreSQL)
-- Çalıştırma: psql -d patikap -f db/schema.sql

DROP TABLE IF EXISTS foto;
DROP TABLE IF EXISTS bildirim;
DROP TABLE IF EXISTS kullanici;
DROP TABLE IF EXISTS kap;
DROP TABLE IF EXISTS lokasyon;

-- Bölge / pilot alan (ör. Buca – Hasanağa Bahçesi)
CREATE TABLE lokasyon (
    id      SERIAL PRIMARY KEY,
    ad      VARCHAR(100) NOT NULL,
    kod_on  VARCHAR(5) UNIQUE NOT NULL,                -- kap kodlarının öneki, ör. HB
    enlem   NUMERIC(9, 6),                             -- haritanın odaklanacağı merkez
    boylam  NUMERIC(9, 6)
);

CREATE TABLE kap (
    id           SERIAL PRIMARY KEY,
    kod          VARCHAR(20) UNIQUE NOT NULL,          -- QR'daki kod, ör. HB-001
    lokasyon_id  INT NOT NULL REFERENCES lokasyon(id),
    aciklama     VARCHAR(200),
    tur          VARCHAR(10) NOT NULL DEFAULT 'mama'
                 CHECK (tur IN ('mama', 'su', 'mama_su')),
    enlem        NUMERIC(9, 6),                        -- kabın kendi konumu
    boylam       NUMERIC(9, 6),
    aktif        BOOLEAN NOT NULL DEFAULT TRUE,
    -- PK-56: kedi maması köpeğe, köpek maması kediye uygun değil
    hayvan       VARCHAR(6) NOT NULL DEFAULT 'kedi' CHECK (hayvan IN ('kedi', 'kopek', 'ortak')),
    sponsor      VARCHAR(80)                           -- PK-61: kabı destekleyen kurum
);

CREATE TABLE kullanici (
    id          SERIAL PRIMARY KEY,
    ad          VARCHAR(100) NOT NULL,
    email       VARCHAR(150) UNIQUE NOT NULL,
    sifre_hash  VARCHAR(255) NOT NULL,
    rol         VARCHAR(20) NOT NULL CHECK (rol IN ('gonullu', 'belediye')),
    takip_lokasyon_id INT REFERENCES lokasyon(id)   -- gönüllünün takip ettiği bölge (isteğe bağlı)
);

CREATE TABLE bildirim (
    id            SERIAL PRIMARY KEY,
    kap_id        INT NOT NULL REFERENCES kap(id),
    kullanici_id  INT REFERENCES kullanici(id),       -- anonim bildirimde boş
    tur           VARCHAR(20) NOT NULL
                  CHECK (tur IN ('bos', 'dolu', 'kirik', 'kirli', 'dolduruldu')),
    icerik        VARCHAR(5) CHECK (icerik IN ('mama', 'su')),  -- doluluk bildiriminde mama mı su mu
    not_metni     TEXT,
    foto_yolu     VARCHAR(255),
    cihaz_izi     VARCHAR(64),                        -- IP'nin SHA-256 özeti
    durum         VARCHAR(20) NOT NULL DEFAULT 'acik'
                  CHECK (durum IN ('acik', 'cozuldu')),
    tarih         TIMESTAMP NOT NULL DEFAULT (NOW() AT TIME ZONE 'utc')
);

CREATE INDEX idx_bildirim_kap_tarih ON bildirim (kap_id, tarih DESC);
CREATE INDEX idx_bildirim_cihaz ON bildirim (kap_id, cihaz_izi, tarih DESC);

-- Arıza fotoğrafı (küçültülmüş JPEG), bildirim başına en fazla bir tane
CREATE TABLE foto (
    id           SERIAL PRIMARY KEY,
    bildirim_id  INT UNIQUE NOT NULL REFERENCES bildirim(id),
    icerik       BYTEA NOT NULL,
    tarih        TIMESTAMP NOT NULL DEFAULT (NOW() AT TIME ZONE 'utc')
);

-- PK-49: Bağış sözleri (site para almaz; belediye teslim alınca işaretler)
CREATE TABLE bagis (
    id           SERIAL PRIMARY KEY,
    ad           VARCHAR(100) NOT NULL,
    iletisim     VARCHAR(150) NOT NULL,
    tur          VARCHAR(10)  NOT NULL CHECK (tur IN ('mama', 'kap', 'para', 'veteriner')),
    miktar       INT          NOT NULL CHECK (miktar > 0),
    lokasyon_id  INT REFERENCES lokasyon(id),
    notu         VARCHAR(300),
    durum        VARCHAR(15)  NOT NULL DEFAULT 'bekliyor' CHECK (durum IN ('bekliyor', 'teslim_alindi', 'iptal')),
    tarih        TIMESTAMP    NOT NULL DEFAULT (NOW() AT TIME ZONE 'utc'),
    cihaz_izi    VARCHAR(64)  NOT NULL
);

-- PK-52: Gönüllü veteriner ağı (belediye panelden ekler; telefon yalnızca giriş yapanlara görünür)
CREATE TABLE veteriner (
    id               SERIAL PRIMARY KEY,
    ad               VARCHAR(100) NOT NULL,
    klinik           VARCHAR(120),
    telefon          VARCHAR(25),
    lokasyon_id      INT REFERENCES lokasyon(id),
    adres            VARCHAR(200),
    acilis           VARCHAR(5)  NOT NULL DEFAULT '09:00',   -- SS:DD, Türkiye saati
    kapanis          VARCHAR(5)  NOT NULL DEFAULT '18:00',   -- gece yarısını geçebilir
    yirmi_dort_saat  BOOLEAN     NOT NULL DEFAULT FALSE,
    aktif            BOOLEAN     NOT NULL DEFAULT TRUE,
    herkese_acik     BOOLEAN     NOT NULL DEFAULT FALSE,    -- PK-59: telefon girişsiz ziyaretçilere de görünsün (veterinerin izniyle)
    basvuru_tarihi   TIMESTAMP,                              -- PK-57: kendi başvurusu (onaylanana kadar aktif=FALSE)
    basvuru_izi      VARCHAR(64),
    email            VARCHAR(150),                           -- PK-67: veteriner bu e-postayla hesap açınca bağlanır
    kullanici_id     INT UNIQUE REFERENCES kullanici(id),    -- PK-67: veterinerin kendi hesabı
    musait           BOOLEAN     NOT NULL DEFAULT TRUE       -- PK-67: veteriner "şu an müsait değilim" diyebilir
);

-- PK-52: Hasta/yaralı hayvan için yardım çağrısı
CREATE TABLE yardim_cagrisi (
    id            SERIAL PRIMARY KEY,
    aciklama      VARCHAR(300) NOT NULL,
    aciliyet      VARCHAR(10)  NOT NULL DEFAULT 'normal' CHECK (aciliyet IN ('acil', 'normal')),
    lokasyon_id   INT REFERENCES lokasyon(id),
    enlem         NUMERIC(9, 6),
    boylam        NUMERIC(9, 6),
    iletisim      VARCHAR(150),
    durum         VARCHAR(15)  NOT NULL DEFAULT 'acik' CHECK (durum IN ('acik', 'ustlenildi', 'tamamlandi', 'iptal')),
    ustlenen_id   INT REFERENCES kullanici(id),
    veteriner_id  INT REFERENCES veteriner(id),
    tarih         TIMESTAMP    NOT NULL DEFAULT (NOW() AT TIME ZONE 'utc'),
    guncelleme    TIMESTAMP    NOT NULL DEFAULT (NOW() AT TIME ZONE 'utc'),
    cihaz_izi     VARCHAR(64)  NOT NULL,
    bildiren_sayisi INT        NOT NULL DEFAULT 1,      -- PK-58: aynı hayvanı kaç kişi bildirdi
    CHECK (lokasyon_id IS NOT NULL OR (enlem IS NOT NULL AND boylam IS NOT NULL))
);

-- PK-58: Yardım çağrısının kayıt geçmişi (yalnızca eklenir, değiştirilmez)
CREATE TABLE yardim_olay (
    id            SERIAL PRIMARY KEY,
    cagri_id      INT NOT NULL REFERENCES yardim_cagrisi(id),
    olay          VARCHAR(20) NOT NULL CHECK (olay IN ('acildi', 'tekrar_bildirildi', 'ustlenildi', 'birakildi', 'tamamlandi', 'iptal')),
    kullanici_id  INT REFERENCES kullanici(id),
    veteriner_id  INT REFERENCES veteriner(id),
    tarih         TIMESTAMP NOT NULL DEFAULT (NOW() AT TIME ZONE 'utc')
);
CREATE INDEX ix_yardim_olay_cagri ON yardim_olay (cagri_id);
