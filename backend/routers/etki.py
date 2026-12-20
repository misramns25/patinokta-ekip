"""PK-60: Şeffaflık / etki raporu (herkese açık) ve PK-62: belediye için veri yedeği.

Etki sayfası belediyenin ve sponsorların "ne değişti?" sorusuna sayıyla cevap verir.
Kişisel bilgi içermez: yalnızca toplam sayılar, bölge adları ve sponsor adları döner.
"""
import json
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy import distinct, func, select
from sqlalchemy.orm import Session

from auth import belediye_gerekli
from database import get_db
from models import Bagis, Bildirim, Kap, Kullanici, Lokasyon, Veteriner, YardimCagrisi, YardimOlay, simdi_utc
from schemas import Etki, EtkiBolge, Sponsor

router = APIRouter(prefix="/api", tags=["etki ve şeffaflık"])


@router.get("/etki", response_model=Etki, summary="Etki raporu: dönemde neler değişti? (herkese açık)")
def etki(gun: int = Query(30, ge=1, le=365, description="Son kaç gün"), db: Session = Depends(get_db)):
    sinir = simdi_utc() - timedelta(days=gun)

    def say(*kosul):
        return db.scalar(select(func.count(Bildirim.id)).where(Bildirim.tarih > sinir, *kosul)) or 0

    doldurma = say(Bildirim.tur == "dolduruldu")
    kontrol = say(Bildirim.tur.in_(["dolu", "bos"]))
    ariza_cozulen = say(Bildirim.tur.in_(["kirik", "kirli"]), Bildirim.durum == "cozuldu")
    ulasan = db.scalar(select(func.count(YardimCagrisi.id)).where(
        YardimCagrisi.durum == "tamamlandi", YardimCagrisi.guncelleme > sinir)) or 0
    acik_cagri = db.scalar(select(func.count(YardimCagrisi.id)).where(
        YardimCagrisi.durum.in_(["acik", "ustlenildi"]))) or 0

    gonulluler = set(db.scalars(select(Bildirim.kullanici_id).distinct().where(
        Bildirim.tarih > sinir, Bildirim.kullanici_id.is_not(None))))
    gonulluler |= set(db.scalars(select(YardimOlay.kullanici_id).distinct().where(
        YardimOlay.tarih > sinir, YardimOlay.kullanici_id.is_not(None))))
    anonim_cihaz = db.scalar(select(func.count(distinct(Bildirim.cihaz_izi))).where(
        Bildirim.tarih > sinir, Bildirim.kullanici_id.is_(None))) or 0

    def bagis(tur: str) -> int:
        return db.scalar(select(func.coalesce(func.sum(Bagis.miktar), 0)).where(
            Bagis.tur == tur, Bagis.durum == "teslim_alindi", Bagis.tarih > sinir)) or 0

    bolgeler = []
    for b in db.scalars(select(Lokasyon).order_by(Lokasyon.id)):
        kap_idler = select(Kap.id).where(Kap.lokasyon_id == b.id)
        bolgeler.append(EtkiBolge(
            bolge=b.ad,
            kap=db.scalar(select(func.count(Kap.id)).where(Kap.lokasyon_id == b.id, Kap.aktif.is_(True))) or 0,
            doldurma=say(Bildirim.tur == "dolduruldu", Bildirim.kap_id.in_(kap_idler)),
            veterinere_ulasan=db.scalar(select(func.count(YardimCagrisi.id)).where(
                YardimCagrisi.durum == "tamamlandi", YardimCagrisi.guncelleme > sinir,
                YardimCagrisi.lokasyon_id == b.id)) or 0))

    sponsorlar = [Sponsor(ad=ad, kap_sayisi=n) for ad, n in db.execute(
        select(Kap.sponsor, func.count(Kap.id)).where(Kap.aktif.is_(True), Kap.sponsor.is_not(None))
        .group_by(Kap.sponsor).order_by(func.count(Kap.id).desc())).all()]

    return Etki(
        gun=gun, doldurma=doldurma, kontrol=kontrol, ariza_cozulen=ariza_cozulen,
        veterinere_ulasan=ulasan, acik_cagri=acik_cagri,
        aktif_gonullu=len(gonulluler), anonim_katilimci=anonim_cihaz,
        aktif_kap=db.scalar(select(func.count(Kap.id)).where(Kap.aktif.is_(True))) or 0,
        gonullu_veteriner=db.scalar(select(func.count(Veteriner.id)).where(Veteriner.aktif.is_(True))) or 0,
        bagis_mama_kg=bagis("mama"), bagis_kap=bagis("kap"), bagis_destek_tl=bagis("para"),
        bagis_veteriner_tl=bagis("veteriner"), bolgeler=bolgeler, sponsorlar=sponsorlar)


# ---------- PK-62: Veri yedeği ----------
GIZLI_ALANLAR = {"sifre_hash", "cihaz_izi", "basvuru_izi"}  # şifre özetleri ve cihaz izleri (fotoğraflar yedeğe girmez)


def _satirlar(db: Session, model) -> list[dict]:
    sonuc = []
    for nesne in db.scalars(select(model)):
        satir = {}
        for sutun in model.__table__.columns:
            if sutun.name in GIZLI_ALANLAR:
                continue
            deger = getattr(nesne, sutun.key)
            satir[sutun.name] = deger.isoformat() if isinstance(deger, datetime) else deger
        sonuc.append(satir)
    return sonuc


@router.get("/panel/yedek", summary="Tüm verinin yedeğini JSON olarak indir (belediye)",
            dependencies=[Depends(belediye_gerekli)], tags=["belediye paneli"],
            responses={200: {"content": {"application/json": {}}}})
def yedek(db: Session = Depends(get_db)):
    """Ücretsiz veritabanının süresi dolmadan ya da başka sunucuya geçmeden önce veriyi saklamak için.
    Şifre özetleri, cihaz izleri ve fotoğraf dosyaları yedeğe girmez."""
    veri = {
        "olusturma": simdi_utc().isoformat() + "Z",
        "lokasyon": _satirlar(db, Lokasyon), "kap": _satirlar(db, Kap), "bildirim": _satirlar(db, Bildirim),
        "kullanici": _satirlar(db, Kullanici), "veteriner": _satirlar(db, Veteriner),
        "yardim_cagrisi": _satirlar(db, YardimCagrisi), "yardim_olay": _satirlar(db, YardimOlay),
        "bagis": _satirlar(db, Bagis),
    }
    ad = f"patikap-yedek-{simdi_utc():%Y-%m-%d}.json"
    return Response(json.dumps(veri, ensure_ascii=False, indent=1), media_type="application/json",
                     headers={"Content-Disposition": f'attachment; filename="{ad}"'})
