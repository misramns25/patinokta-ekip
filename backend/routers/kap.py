"""Herkese açık uçlar: QR sayfası, bildirim, harita listesi, QR etiketi."""
import hashlib
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from auth import istege_bagli_kullanici
from database import get_db
from durum import ARIZA_TURLERI, DOLULUK_TURLERI, KAP_ICERIKLERI, kap_durumu
from models import Bildirim, Kap, Kullanici, Lokasyon, simdi_utc
from qr import etiket_png
from schemas import AcikAriza, BildirimIstek, BildirimYanit, IcerikYanit, KapOzet, KapYanit, LokasyonYanit

router = APIRouter(prefix="/api", tags=["herkese açık"])

SPAM_SURESI = timedelta(minutes=10)   # aynı cihaz aynı kaba 10 dk'da bir bildirim
TEKRAR_SURESI = timedelta(minutes=30) # PK-43: aynı içerik için aynı durum 30 dk içinde tekrar kaydedilmez
ONAY_ESIGI = 2                         # PK-43: 2 farklı kişinin bildirdiği arıza doğrulanmış sayılır, fazlası kaydedilmez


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
        hayvan=kap.hayvan or "ortak",
        sponsor=kap.sponsor,
        lokasyon_id=kap.lokasyon_id,
        lokasyon=kap.lokasyon.ad,
        enlem=kap.enlem,
        boylam=kap.boylam,
        doluluk=d.doluluk,
        mama=d.icerik("mama").doluluk if d.icerik("mama") else None,
        su=d.icerik("su").doluluk if d.icerik("su") else None,
        durum=d.harita_durumu,
        son_bildirim=d.son_bildirim,
        son_doldurulma=d.son_doldurulma,
        acik_ariza_sayisi=len(d.acik_arizalar),
        icerikler=[IcerikYanit(icerik=i.icerik, doluluk=i.doluluk, son_guncelleme=i.son_guncelleme,
                               son_doldurulma=i.son_doldurulma) for i in d.icerikler],
        ariza_dogrulandi=d.ariza_dogrulandi,
    )


@router.get("/lokasyonlar", response_model=list[LokasyonYanit], summary="Pilot bölgeleri listele")
def lokasyonlar(db: Session = Depends(get_db)):
    return db.scalars(select(Lokasyon).order_by(Lokasyon.id)).all()


@router.get("/kaplar", response_model=list[KapOzet], summary="Tüm kapları durumlarıyla listele (harita)")
def kaplar(db: Session = Depends(get_db)):
    """Harita ve panel için tüm aktif kaplar ve durumları."""
    tum = db.scalars(select(Kap).where(Kap.aktif.is_(True)).order_by(Kap.kod)).all()
    return [kap_ozet(db, k) for k in tum]


@router.get("/kap/{kod}", response_model=KapYanit, summary="Bir kabın bilgisi ve mama/su durumu (QR sayfası)")
def kap_getir(kod: str, db: Session = Depends(get_db)):
    kap = kap_bul(db, kod)
    d = kap_durumu(db, kap)
    return KapYanit(
        kod=kap.kod,
        aciklama=kap.aciklama,
        lokasyon=kap.lokasyon.ad,
        tur=kap.tur,
        hayvan=kap.hayvan or "ortak",
        sponsor=kap.sponsor,
        doluluk=d.doluluk,
        son_guncelleme=d.son_doluluk_tarihi,
        son_doldurulma=d.son_doldurulma,
        icerikler=[IcerikYanit(icerik=i.icerik, doluluk=i.doluluk, son_guncelleme=i.son_guncelleme,
                               son_doldurulma=i.son_doldurulma) for i in d.icerikler],
        acik_arizalar=[AcikAriza(tur=a.tur, tarih=a.tarih) for a in d.acik_arizalar],
    )


@router.get("/kap/{kod}/qr", response_class=Response, responses={200: {"content": {"image/png": {}}}}, summary="Kabın QR etiketini PNG olarak indir")
def kap_qr(kod: str, db: Session = Depends(get_db)):
    kap = kap_bul(db, kod)
    return Response(
        etiket_png(kap.kod),
        media_type="image/png",
        headers={"Content-Disposition": f'inline; filename="{kap.kod}.png"'},
    )


@router.post("/kap/{kod}/bildirim", response_model=BildirimYanit, status_code=201, summary="Kabın durumunu bildir (dolu, boş, doldurdum, kırık, kirli)")
def bildirim_yap(
    kod: str,
    veri: BildirimIstek,
    request: Request,
    db: Session = Depends(get_db),
    kullanici: Kullanici | None = Depends(istege_bagli_kullanici),
):
    kap = kap_bul(db, kod)
    iz = cihaz_izi(request)

    # Mama ve su ayrı takip edilir: doluluk bildiriminde içerik belirlenir
    gecerli = KAP_ICERIKLERI.get(kap.tur, ("mama",))
    if veri.tur in ARIZA_TURLERI:
        icerik = None                      # arıza kabın tamamı için
    elif veri.icerik is None:
        if len(gecerli) > 1:
            raise HTTPException(status_code=422, detail="Bu kapta mama ve su var; hangisini bildirdiğinizi seçin")
        icerik = gecerli[0]
    elif veri.icerik not in gecerli:
        raise HTTPException(status_code=400, detail=f"Bu kap yalnızca {gecerli[0]} kabı")
    else:
        icerik = veri.icerik

    # Aynı cihaz aynı kabın aynı içeriği (ya da arızası) için 10 dakikada bir bildirim yapabilir
    ayni_konu = Bildirim.icerik.is_(None) if icerik is None else Bildirim.icerik == icerik
    yakin_zamanda = db.scalar(
        select(Bildirim.id).where(
            Bildirim.kap_id == kap.id,
            Bildirim.cihaz_izi == iz,
            ayni_konu,
            Bildirim.tarih > simdi_utc() - SPAM_SURESI,
        )
    )
    if yakin_zamanda:
        raise HTTPException(status_code=429, detail="Bu kap için 10 dakika içinde tekrar bildirim yapamazsınız")

    # PK-43: Aynı kap için aynı bildirimi tekrar tekrar kaydetme
    if veri.tur in ARIZA_TURLERI:
        acik_ayni = db.scalars(select(Bildirim).where(
            Bildirim.kap_id == kap.id, Bildirim.tur == veri.tur, Bildirim.durum == "acik")).all()
        if any(b.cihaz_izi == iz for b in acik_ayni):
            raise HTTPException(status_code=409, detail="Bu arızayı zaten bildirdin; belediye ilgileniyor. Teşekkürler!")
        if len({b.cihaz_izi for b in acik_ayni}) >= ONAY_ESIGI:
            return BildirimYanit(mesaj="Bu arıza daha önce bildirildi ve doğrulandı, belediye ilgileniyor. Teşekkürler! 🐾",
                                 bildirim_id=None, kaydedildi=False)
    else:
        son = db.scalar(select(Bildirim).where(
            Bildirim.kap_id == kap.id, Bildirim.tur.in_(DOLULUK_TURLERI), Bildirim.icerik == icerik
        ).order_by(Bildirim.tarih.desc()).limit(1))
        if son is not None and son.tur == veri.tur and simdi_utc() - son.tarih < TEKRAR_SURESI:
            ne = {"dolu": "dolu olduğu", "bos": "boş olduğu", "dolduruldu": "doldurulduğu"}[veri.tur]
            return BildirimYanit(mesaj=f"Bu kabın {ne} birkaç dakika önce bildirildi; aynı bilgi tekrar kaydedilmedi. Teşekkürler! 🐾",
                                 bildirim_id=None, kaydedildi=False)

    bildirim = Bildirim(
        kap_id=kap.id, tur=veri.tur, icerik=icerik, not_metni=veri.not_metni, cihaz_izi=iz,
        kullanici_id=kullanici.id if kullanici else None,   # PK-26: girişliyse hesaba yazılır
    )
    db.add(bildirim)
    db.commit()
    db.refresh(bildirim)
    ad = {"mama": "Mamayı", "su": "Suyu"}.get(icerik, "Kabı")
    mesaj = (
        f"Teşekkürler, {ad.lower()} doldurduğun için! 🐾"
        if veri.tur == "dolduruldu"
        else "Teşekkürler! Bildiriminiz alındı."
    )
    return BildirimYanit(mesaj=mesaj, bildirim_id=bildirim.id)
