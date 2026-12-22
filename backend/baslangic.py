"""Uygulama açılırken çalışan hazırlık adımları (sunucuda komut çalıştırmaya gerek kalmasın diye).

- Tablolar yoksa oluşturulur.
- Hiç bölge yoksa İzmir pilot bölgeleri eklenir.
- ORNEK_VERI=true ise ve hiç kap yoksa deneme kapları eklenir.
- YONETICI_EMAIL ve YONETICI_SIFRE tanımlıysa ve bu e-postada hesap yoksa belediye hesabı açılır.
"""
import logging
import os

from sqlalchemy import inspect, select, text

from auth import sifre_hashle
from database import Base, SessionLocal, engine
from models import Kap, Kullanici, Lokasyon
from temizlik import eski_verileri_temizle

log = logging.getLogger("patikap")

# Koordinatlar yaklaşıktır; kapları panelden haritaya tıklayarak ekleyin
BOLGELER = [
    ("Buca – Hasanağa Bahçesi", "HB", 38.3825, 27.1833),
    ("Alsancak – Gar çevresi", "AL", 38.4361, 27.1458),
    ("Konak – Merkez", "KN", 38.4189, 27.1287),
    ("Bornova – Küçükpark", "BR", 38.4615, 27.2205),
]

ORNEK_KAPLAR = [
    ("HB-001", "HB", "Giriş, bankların yanı", "mama", 38.3827, 27.1830, "kedi"),
    ("HB-002", "HB", "Havuz kenarı", "su", 38.3822, 27.1838, "ortak"),
    ("HB-003", "HB", "Spor alanı", "mama_su", 38.3830, 27.1841, "kopek"),
    ("AL-001", "AL", "Gar önü", "su", 38.4363, 27.1455, "ortak"),
    ("KN-001", "KN", "Saat Kulesi yanı", "mama", 38.4187, 27.1291, "kedi"),
    ("BR-001", "BR", "Küçükpark girişi", "mama_su", 38.4617, 27.2202, "kopek"),
]


def sutunlari_guncelle() -> None:
    """Var olan tablolara sonradan eklenen sütunları ekler (basit geçiş)."""
    sutunlar = {s["name"] for s in inspect(engine).get_columns("bildirim")}
    if "icerik" not in sutunlar:
        with engine.begin() as baglanti:
            baglanti.execute(text("ALTER TABLE bildirim ADD COLUMN icerik VARCHAR(5)"))
        log.info("bildirim.icerik sütunu eklendi")
    kullanici_sutunlari = {s["name"] for s in inspect(engine).get_columns("kullanici")}
    if "takip_lokasyon_id" not in kullanici_sutunlari:   # PK-45
        with engine.begin() as baglanti:
            baglanti.execute(text("ALTER TABLE kullanici ADD COLUMN takip_lokasyon_id INTEGER REFERENCES lokasyon(id)"))
        log.info("kullanici.takip_lokasyon_id sütunu eklendi")
    kap_sutunlari = {s["name"] for s in inspect(engine).get_columns("kap")}
    if "hayvan" not in kap_sutunlari:   # PK-56: var olan kapların kimin için olduğu bilinmiyor → ortak
        with engine.begin() as baglanti:
            baglanti.execute(text("ALTER TABLE kap ADD COLUMN hayvan VARCHAR(6) NOT NULL DEFAULT 'ortak'"))
        log.info("kap.hayvan sütunu eklendi")
    if "sponsor" not in {s["name"] for s in inspect(engine).get_columns("kap")}:   # PK-61
        with engine.begin() as baglanti:
            baglanti.execute(text("ALTER TABLE kap ADD COLUMN sponsor VARCHAR(80)"))
        log.info("kap.sponsor sütunu eklendi")
    yardim_sutunlari = {s["name"] for s in inspect(engine).get_columns("yardim_cagrisi")}
    if "bildiren_sayisi" not in yardim_sutunlari:   # PK-58
        with engine.begin() as baglanti:
            baglanti.execute(text("ALTER TABLE yardim_cagrisi ADD COLUMN bildiren_sayisi INTEGER NOT NULL DEFAULT 1"))
        log.info("yardim_cagrisi.bildiren_sayisi sütunu eklendi")
    vet_sutunlari = {s["name"] for s in inspect(engine).get_columns("veteriner")}
    for sutun, tanim in (("email", "VARCHAR(150)"), ("kullanici_id", "INTEGER REFERENCES kullanici(id)"),
                         ("musait", "BOOLEAN NOT NULL DEFAULT TRUE")):   # PK-67
        if sutun not in vet_sutunlari:
            with engine.begin() as baglanti:
                baglanti.execute(text(f"ALTER TABLE veteriner ADD COLUMN {sutun} {tanim}"))
            log.info("veteriner.%s sütunu eklendi", sutun)
    if "herkese_acik" not in vet_sutunlari:   # PK-59
        with engine.begin() as baglanti:
            baglanti.execute(text("ALTER TABLE veteriner ADD COLUMN herkese_acik BOOLEAN NOT NULL DEFAULT FALSE"))
        log.info("veteriner.herkese_acik sütunu eklendi")
    if "basvuru_tarihi" not in vet_sutunlari:   # PK-57
        with engine.begin() as baglanti:
            baglanti.execute(text("ALTER TABLE veteriner ADD COLUMN basvuru_tarihi TIMESTAMP"))
            baglanti.execute(text("ALTER TABLE veteriner ADD COLUMN basvuru_izi VARCHAR(64)"))
        log.info("veteriner başvuru sütunları eklendi")


def hazirla() -> None:
    Base.metadata.create_all(engine)
    sutunlari_guncelle()
    with SessionLocal() as db:
        sonuc = eski_verileri_temizle(db)   # PK-40: eski veriler birikmesin
        if any(sonuc.sozluk().values()):
            log.info("Eski veriler temizlendi: %s", sonuc.sozluk())
        if db.scalar(select(Lokasyon.id).limit(1)) is None:
            for ad, kod_on, enlem, boylam in BOLGELER:
                db.add(Lokasyon(ad=ad, kod_on=kod_on, enlem=enlem, boylam=boylam))
            db.commit()
            log.info("Pilot bölgeler eklendi")

        if os.getenv("ORNEK_VERI", "").lower() == "true" and db.scalar(select(Kap.id).limit(1)) is None:
            bolge = {l.kod_on: l.id for l in db.scalars(select(Lokasyon))}
            for kod, kod_on, aciklama, tur, enlem, boylam, hayvan in ORNEK_KAPLAR:
                if kod_on in bolge:
                    db.add(Kap(kod=kod, lokasyon_id=bolge[kod_on], aciklama=aciklama,
                               tur=tur, enlem=enlem, boylam=boylam, hayvan=hayvan))
            db.commit()
            log.info("Deneme kapları eklendi")

        email = os.getenv("YONETICI_EMAIL", "").strip().lower()
        sifre = os.getenv("YONETICI_SIFRE", "")
        if email and len(sifre) >= 8:
            # PK-42: Yönetici şifresini unutursa Render'da YONETICI_SIFRE'yi yeni şifreyle değiştirip
            # YONETICI_SIFRE_SIFIRLA=true ekler; site açılınca şifre güncellenir. Sonra bu değişken silinmeli.
            if os.getenv("YONETICI_SIFRE_SIFIRLA", "").lower() == "true":
                yonetici = db.scalar(select(Kullanici).where(Kullanici.email == email))
                if yonetici is not None:
                    yonetici.sifre_hash = sifre_hashle(sifre)
                    yonetici.rol = "belediye"
                    db.commit()
                    log.warning("Yönetici şifresi ortam değişkeninden yenilendi; YONETICI_SIFRE_SIFIRLA'yı kaldırın")
            if db.scalar(select(Kullanici.id).where(Kullanici.email == email)) is None:
                db.add(Kullanici(ad="Belediye Yöneticisi", email=email,
                                 sifre_hash=sifre_hashle(sifre), rol="belediye"))
                db.commit()
                log.info("Belediye hesabı oluşturuldu: %s", email)
