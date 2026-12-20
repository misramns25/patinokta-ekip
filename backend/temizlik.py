"""PK-40: Veritabanında gereksiz veri birikmesin.

Kabın durumu yalnızca son bildirimlerden hesaplanır (24 saatte eskir), bu yüzden eski
doluluk bildirimlerini sonsuza kadar saklamaya gerek yok. Kurallar:

- Doluluk bildirimleri (dolu, boş, doldurdum) 90 günden eskiyse silinir.
  Her kabın her içeriği (mama/su) için en son "doldurdum" kaydı korunur; panel
  "son doldurulma" bilgisini kaybetmez.
- Çözülmüş arızalar 90 günden eskiyse fotoğraflarıyla birlikte silinir.
- Çözülmüş arızaların fotoğrafları 30 gün sonra silinir (en çok yer kaplayan veri).
- Açık arızalara ve fotoğraflarına dokunulmaz.

Site her açıldığında (baslangic.hazirla) ve belediye panelinden elle çalıştırılabilir.
"""
from dataclasses import asdict, dataclass
from datetime import timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from durum import ARIZA_TURLERI, DOLULUK_TURLERI
from models import Bildirim, Foto, simdi_utc

DOLULUK_SAKLAMA = timedelta(days=90)
COZULMUS_ARIZA_SAKLAMA = timedelta(days=90)
FOTO_SAKLAMA = timedelta(days=30)


@dataclass
class TemizlikSonucu:
    silinen_doluluk: int = 0
    silinen_ariza: int = 0
    silinen_foto: int = 0

    def sozluk(self) -> dict:
        return asdict(self)


def eski_verileri_temizle(db: Session) -> TemizlikSonucu:
    simdi = simdi_utc()
    sonuc = TemizlikSonucu()

    # Her kap ve içerik için en son "doldurdum" kaydı korunur
    korunan = select(func.max(Bildirim.id)).where(Bildirim.tur == "dolduruldu").group_by(
        Bildirim.kap_id, Bildirim.icerik)
    korunan_idler = set(db.scalars(korunan))

    eski_doluluk = [b for b in db.scalars(select(Bildirim.id).where(
        Bildirim.tur.in_(DOLULUK_TURLERI), Bildirim.tarih < simdi - DOLULUK_SAKLAMA)) if b not in korunan_idler]
    if eski_doluluk:
        db.execute(delete(Foto).where(Foto.bildirim_id.in_(eski_doluluk)))
        sonuc.silinen_doluluk = db.execute(delete(Bildirim).where(Bildirim.id.in_(eski_doluluk))).rowcount

    eski_ariza = list(db.scalars(select(Bildirim.id).where(
        Bildirim.tur.in_(ARIZA_TURLERI), Bildirim.durum == "cozuldu",
        Bildirim.tarih < simdi - COZULMUS_ARIZA_SAKLAMA)))
    if eski_ariza:
        sonuc.silinen_foto += db.execute(delete(Foto).where(Foto.bildirim_id.in_(eski_ariza))).rowcount
        sonuc.silinen_ariza = db.execute(delete(Bildirim).where(Bildirim.id.in_(eski_ariza))).rowcount

    eski_foto_bildirimleri = select(Bildirim.id).where(
        Bildirim.durum == "cozuldu", Bildirim.tarih < simdi - FOTO_SAKLAMA)
    sonuc.silinen_foto += db.execute(delete(Foto).where(Foto.bildirim_id.in_(eski_foto_bildirimleri))).rowcount

    db.commit()
    return sonuc
