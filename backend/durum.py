"""Bir kabın durumunu bildirimlerden hesaplayan ortak kurallar.

QR sayfası, herkese açık harita ve yönetici paneli aynı kuralları kullanır.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from models import Bildirim, Kap, simdi_utc

ESKIME_SURESI = timedelta(hours=24)   # 24 saatten eski "dolu" bilgisi güvenilmez
KRITIK_SURESI = timedelta(hours=48)   # son bildirim 48 saatten eskiyse kap kritik
DOLULUK_TURLERI = ("bos", "dolu", "dolduruldu")
ARIZA_TURLERI = ("kirik", "kirli")


@dataclass
class KapDurumu:
    doluluk: str                       # dolu | bos | bilinmiyor
    son_doluluk_tarihi: datetime | None
    son_doldurulma: datetime | None
    son_bildirim: datetime | None      # her türden en son bildirim
    acik_arizalar: list[Bildirim]
    kritik: bool

    @property
    def harita_durumu(self) -> str:
        """Haritadaki renk. Öncelik: kritik > arıza > boş > dolu > bilinmiyor."""
        if self.kritik:
            return "kritik"
        if self.acik_arizalar:
            return "ariza"
        return self.doluluk


def _son(db: Session, kap: Kap, turler) -> Bildirim | None:
    return db.scalar(
        select(Bildirim)
        .where(Bildirim.kap_id == kap.id, Bildirim.tur.in_(turler))
        .order_by(Bildirim.tarih.desc(), Bildirim.id.desc())
        .limit(1)
    )


def kap_durumu(db: Session, kap: Kap) -> KapDurumu:
    simdi = simdi_utc()

    son_doluluk = _son(db, kap, DOLULUK_TURLERI)
    if son_doluluk is None:
        doluluk = "bilinmiyor"
    elif son_doluluk.tur == "bos":
        doluluk = "bos"
    elif simdi - son_doluluk.tarih > ESKIME_SURESI:
        doluluk = "bilinmiyor"
    else:
        doluluk = "dolu"

    son_doldurma = _son(db, kap, ("dolduruldu",))
    son_herhangi = _son(db, kap, DOLULUK_TURLERI + ARIZA_TURLERI)
    arizalar = list(
        db.scalars(
            select(Bildirim)
            .where(Bildirim.kap_id == kap.id, Bildirim.tur.in_(ARIZA_TURLERI), Bildirim.durum == "acik")
            .order_by(Bildirim.tarih.desc())
        )
    )
    son_tarih = son_herhangi.tarih if son_herhangi else None

    return KapDurumu(
        doluluk=doluluk,
        son_doluluk_tarihi=son_doluluk.tarih if son_doluluk else None,
        son_doldurulma=son_doldurma.tarih if son_doldurma else None,
        son_bildirim=son_tarih,
        acik_arizalar=arizalar,
        # Hiç bildirimi olmayan (yeni takılmış) kap kritik değil, "bilinmiyor" görünür
        kritik=son_tarih is not None and simdi - son_tarih > KRITIK_SURESI,
    )
