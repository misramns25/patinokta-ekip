"""Herkese açık uçlar: QR sayfası, bildirim, harita listesi, QR etiketi."""
import hashlib
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from auth import istege_bagli_kullanici
from database import get_db
from durum import kap_durumu
from models import Bildirim, Kap, Kullanici, Lokasyon, simdi_utc
from qr import etiket_png
from schemas import AcikAriza, BildirimIstek, BildirimYanit, KapOzet, KapYanit, LokasyonYanit

router = APIRouter(prefix="/api", tags=["herkese açık"])

SPAM_SURESI = timedelta(minutes=10)   # aynı cihaz aynı kaba 10 dk'da bir bildirim


def kap_bul(db: Session, kod: str) -> Kap:
    kap = db.scalar(select(Kap).where(Kap.kod == kod.upper(), Kap.aktif.is_(True)))
    if kap is None:
        raise HTTPException(status_code=404, detail="Kap bulunamadı")
    return kap


def cihaz_izi(request: Request) -> str:
    """IP adresini saklamadan aynı cihazı tanımak için SHA-256 özeti."""
    ip = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    ip = ip or (request.client.host if request.client else "bilinmiyor")
    return hashlib.sha256(ip.encode()).hexdigest()


def kap_ozet(db: Session, kap: Kap) -> KapOzet:
    d = kap_durumu(db, kap)
    return KapOzet(
        kod=kap.kod,
        aciklama=kap.aciklama,
        tur=kap.tur,
        lokasyon_id=kap.lokasyon_id,
        lokasyon=kap.lokasyon.ad,
        enlem=kap.enlem,
        boylam=kap.boylam,
        doluluk=d.doluluk,
        durum=d.harita_durumu,
        son_bildirim=d.son_bildirim,
        son_doldurulma=d.son_doldurulma,
        acik_ariza_sayisi=len(d.acik_arizalar),
    )


@router.get("/lokasyonlar", response_model=list[LokasyonYanit])
def lokasyonlar(db: Session = Depends(get_db)):
    return db.scalars(select(Lokasyon).order_by(Lokasyon.id)).all()


@router.get("/kaplar", response_model=list[KapOzet])
def kaplar(db: Session = Depends(get_db)):
    """Harita ve panel için tüm aktif kaplar ve durumları."""
    tum = db.scalars(select(Kap).where(Kap.aktif.is_(True)).order_by(Kap.kod)).all()
    return [kap_ozet(db, k) for k in tum]


@router.get("/kap/{kod}", response_model=KapYanit)
def kap_getir(kod: str, db: Session = Depends(get_db)):
    kap = kap_bul(db, kod)
    d = kap_durumu(db, kap)
    return KapYanit(
        kod=kap.kod,
        aciklama=kap.aciklama,
        lokasyon=kap.lokasyon.ad,
        tur=kap.tur,
        doluluk=d.doluluk,
        son_guncelleme=d.son_doluluk_tarihi,
        son_doldurulma=d.son_doldurulma,
        acik_arizalar=[AcikAriza(tur=a.tur, tarih=a.tarih) for a in d.acik_arizalar],
    )


@router.get("/kap/{kod}/qr", response_class=Response, responses={200: {"content": {"image/png": {}}}})
def kap_qr(kod: str, db: Session = Depends(get_db)):
    kap = kap_bul(db, kod)
    return Response(
        etiket_png(kap.kod),
        media_type="image/png",
        headers={"Content-Disposition": f'inline; filename="{kap.kod}.png"'},
    )


@router.post("/kap/{kod}/bildirim", response_model=BildirimYanit, status_code=201)
def bildirim_yap(
    kod: str,
    veri: BildirimIstek,
    request: Request,
    db: Session = Depends(get_db),
    kullanici: Kullanici | None = Depends(istege_bagli_kullanici),
):
    kap = kap_bul(db, kod)
    iz = cihaz_izi(request)

    yakin_zamanda = db.scalar(
        select(Bildirim.id).where(
            Bildirim.kap_id == kap.id,
            Bildirim.cihaz_izi == iz,
            Bildirim.tarih > simdi_utc() - SPAM_SURESI,
        )
    )
    if yakin_zamanda:
        raise HTTPException(status_code=429, detail="Bu kap için 10 dakika içinde tekrar bildirim yapamazsınız")

    bildirim = Bildirim(
        kap_id=kap.id, tur=veri.tur, not_metni=veri.not_metni, cihaz_izi=iz,
        kullanici_id=kullanici.id if kullanici else None,   # PK-26: girişliyse hesaba yazılır
    )
    db.add(bildirim)
    db.commit()
    db.refresh(bildirim)
    mesaj = (
        "Teşekkürler, kabı doldurduğun için! 🐾"
        if veri.tur == "dolduruldu"
        else "Teşekkürler! Bildiriminiz alındı."
    )
    return BildirimYanit(mesaj=mesaj, bildirim_id=bildirim.id)
