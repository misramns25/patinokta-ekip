"""Bir kabın durumunu bildirimlerden hesaplayan ortak kurallar.

QR sayfası, herkese açık harita ve yönetici paneli aynı kuralları kullanır.

Mama ve su ayrı takip edilir: doluluk bildirimleri (bos, dolu, dolduruldu) "icerik"
alanında mama ya da su taşır. Mama+su kabında iki ayrı durum, tek türlü kapta tek durum vardır.
İçeriği boş olan eski bildirimler kabın tüm içeriklerine uygulanır.
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from models import Bildirim, Foto, Kap, simdi_utc

ESKIME_SURESI = timedelta(hours=24)   # 24 saatten eski "dolu" bilgisi güvenilmez
KRITIK_SURESI = timedelta(hours=48)   # son bildirim 48 saatten eskiyse kap kritik
DOLULUK_TURLERI = ("bos", "dolu", "dolduruldu")
ARIZA_TURLERI = ("kirik", "kirli")
KAP_ICERIKLERI = {"mama": ("mama",), "su": ("su",), "mama_su": ("mama", "su")}


@dataclass
class IcerikDurumu:
    icerik: str                         # mama | su
    doluluk: str                        # dolu | bos | bilinmiyor
    son_guncelleme: datetime | None
    son_doldurulma: datetime | None


@dataclass
class KapDurumu:
    doluluk: str                        # kabın genel durumu: herhangi biri boşsa "bos"
    son_doluluk_tarihi: datetime | None
    son_doldurulma: datetime | None
    son_bildirim: datetime | None       # her türden en son bildirim
    acik_arizalar: list[Bildirim]
    kritik: bool
    icerikler: list[IcerikDurumu] = field(default_factory=list)
    # PK-40: Yanlış alarm koruması. Tek kişinin fotoğrafsız kırık/kirli bildirimi haritayı
    # değiştirmez; ikinci bir kişi aynı arızayı bildirince ya da fotoğraf eklenince doğrulanır.
    ariza_dogrulandi: bool = False

    @property
    def harita_durumu(self) -> str:
        """Haritadaki renk. Öncelik: kritik > arıza > boş > dolu > bilinmiyor."""
        if self.kritik:
            return "kritik"
        if self.acik_arizalar and self.ariza_dogrulandi:
            return "ariza"
        return self.doluluk

    def icerik(self, ad: str) -> IcerikDurumu | None:
        return next((i for i in self.icerikler if i.icerik == ad), None)


def _son(db: Session, kap: Kap, turler, icerik: str | None = None) -> Bildirim | None:
    sorgu = select(Bildirim).where(Bildirim.kap_id == kap.id, Bildirim.tur.in_(turler))
    if icerik is not None:
        sorgu = sorgu.where(or_(Bildirim.icerik == icerik, Bildirim.icerik.is_(None)))
    return db.scalar(sorgu.order_by(Bildirim.tarih.desc(), Bildirim.id.desc()).limit(1))


def _doluluk(son: Bildirim | None, simdi: datetime) -> str:
    if son is None:
        return "bilinmiyor"
    if son.tur == "bos":
        return "bos"
    if simdi - son.tarih > ESKIME_SURESI:
        return "bilinmiyor"
    return "dolu"


def genel_doluluk(durumlar: list[str]) -> str:
    """Biri boşsa kap boş; hepsi doluysa dolu; aksi halde bilinmiyor."""
    if "bos" in durumlar:
        return "bos"
    if durumlar and all(d == "dolu" for d in durumlar):
        return "dolu"
    return "bilinmiyor"


def kap_durumu(db: Session, kap: Kap) -> KapDurumu:
    simdi = simdi_utc()

    icerikler = []
    for ad in KAP_ICERIKLERI.get(kap.tur, ("mama",)):
        son = _son(db, kap, DOLULUK_TURLERI, ad)
        doldurma = _son(db, kap, ("dolduruldu",), ad)
        icerikler.append(IcerikDurumu(
            icerik=ad,
            doluluk=_doluluk(son, simdi),
            son_guncelleme=son.tarih if son else None,
            son_doldurulma=doldurma.tarih if doldurma else None,
        ))

    tarihler = [i.son_guncelleme for i in icerikler if i.son_guncelleme]
    doldurmalar = [i.son_doldurulma for i in icerikler if i.son_doldurulma]
    son_herhangi = _son(db, kap, DOLULUK_TURLERI + ARIZA_TURLERI)
    son_tarih = son_herhangi.tarih if son_herhangi else None
    arizalar = list(
        db.scalars(
            select(Bildirim)
            .where(Bildirim.kap_id == kap.id, Bildirim.tur.in_(ARIZA_TURLERI), Bildirim.durum == "acik")
            .order_by(Bildirim.tarih.desc())
        )
    )

    cihazlar = {a.cihaz_izi for a in arizalar}
    fotolu = bool(arizalar) and db.scalar(
        select(Foto.id).where(Foto.bildirim_id.in_([a.id for a in arizalar])).limit(1)) is not None
    ariza_dogrulandi = len(cihazlar) >= 2 or fotolu

    return KapDurumu(
        ariza_dogrulandi=ariza_dogrulandi,
        doluluk=genel_doluluk([i.doluluk for i in icerikler]),
        son_doluluk_tarihi=max(tarihler) if tarihler else None,
        son_doldurulma=max(doldurmalar) if doldurmalar else None,
        son_bildirim=son_tarih,
        acik_arizalar=arizalar,
        # Hiç bildirimi olmayan (yeni takılmış) kap kritik değil, "bilinmiyor" görünür
        kritik=son_tarih is not None and simdi - son_tarih > KRITIK_SURESI,
        icerikler=icerikler,
    )
