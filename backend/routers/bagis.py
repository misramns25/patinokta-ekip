"""PK-49: Bağış.

Site para tahsil etmez (pilot aşamasında ödeme altyapısı yok). Bağışçı ne
vereceğini (mama kg, kap adedi veya TL) ve hangi bölgeye gitmesini istediğini
bırakır; belediye personeli bağışçıyla iletişime geçip teslim alınca işaretler.
Ana sayfada yalnızca teslim alınan bağışların toplamı görünür; bağışçının
iletişim bilgisini yalnızca belediye görür.
"""
import math
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from auth import belediye_gerekli
from database import get_db
from models import Bagis, Lokasyon, simdi_utc
from routers.kap import cihaz_izi
from schemas import BagisDurumIstek, BagisIstek, BagisKaydi, BagisOzeti, BagisTahmini, BagisYanit

router = APIRouter(prefix="/api", tags=["bağış"])

SAATLIK_SINIR = 3  # aynı cihaz 1 saatte en fazla 3 bağış sözü bırakabilir


@router.post("/bagis", response_model=BagisYanit, status_code=201, summary="Bağış sözü bırak")
def bagis_birak(istek: BagisIstek, request: Request, db: Session = Depends(get_db)):
    if istek.lokasyon_id is not None and db.get(Lokasyon, istek.lokasyon_id) is None:
        raise HTTPException(status_code=404, detail="Bölge bulunamadı")
    iz = cihaz_izi(request)
    # PK-58: Aynı kişi aynı sözü 10 dakika içinde tekrar gönderirse (çift tıklama) yeni kayıt açılmaz
    ayni = db.scalar(select(Bagis).where(
        func.lower(Bagis.iletisim) == istek.iletisim.strip().lower(), Bagis.tur == istek.tur,
        Bagis.miktar == istek.miktar, Bagis.durum == "bekliyor", Bagis.tarih > simdi_utc() - timedelta(minutes=10)))
    if ayni is not None:
        return BagisYanit(bagis_id=ayni.id, mesaj="Bu bağış sözün zaten alınmıştı, teşekkürler! Tekrar kaydetmedik.")
    son_saat = db.scalar(select(func.count(Bagis.id)).where(
        Bagis.cihaz_izi == iz, Bagis.tarih > simdi_utc() - timedelta(hours=1)))
    if son_saat >= SAATLIK_SINIR:
        raise HTTPException(status_code=429, detail="Kısa sürede çok fazla bağış sözü bırakıldı, lütfen daha sonra deneyin")
    bagis = Bagis(ad=istek.ad.strip(), iletisim=istek.iletisim.strip(), tur=istek.tur, miktar=istek.miktar,
                  lokasyon_id=istek.lokasyon_id, notu=(istek.notu or "").strip() or None, cihaz_izi=iz)
    db.add(bagis)
    db.commit()
    return BagisYanit(bagis_id=bagis.id,
                      mesaj="Teşekkürler! Belediye ekibi teslimat için seninle iletişime geçecek.")


@router.get("/bagis/ozet", response_model=BagisOzeti, summary="Bağış toplamları")
def bagis_ozeti(db: Session = Depends(get_db)):
    """Teslim alınan bağışların toplamı ve bekleyen söz sayısı (kişisel bilgi içermez)."""
    def toplam(tur: str) -> int:
        return db.scalar(select(func.coalesce(func.sum(Bagis.miktar), 0)).where(
            Bagis.tur == tur, Bagis.durum == "teslim_alindi")) or 0
    bagisci = db.scalar(select(func.count(func.distinct(Bagis.iletisim))).where(Bagis.durum == "teslim_alindi")) or 0
    bekleyen = db.scalar(select(func.count(Bagis.id)).where(Bagis.durum == "bekliyor")) or 0
    return BagisOzeti(mama_kg=toplam("mama"), kap_adet=toplam("kap"), para_tl=toplam("para"), veteriner_tl=toplam("veteriner"),
                      bagisci_sayisi=bagisci, bekleyen=bekleyen)


@router.get("/panel/bagislar", response_model=list[BagisKaydi], summary="Bağış sözleri (belediye)",
            dependencies=[Depends(belediye_gerekli)], tags=["belediye paneli"])
def bagislar(db: Session = Depends(get_db)):
    satirlar = db.execute(select(Bagis, Lokasyon.ad).outerjoin(Lokasyon, Bagis.lokasyon_id == Lokasyon.id)
                          .order_by((Bagis.durum == "bekliyor").desc(), Bagis.tarih.desc()).limit(200)).all()
    return [BagisKaydi(id=b.id, ad=b.ad, iletisim=b.iletisim, tur=b.tur, miktar=b.miktar, bolge=bolge,
                       notu=b.notu, durum=b.durum, tarih=b.tarih) for b, bolge in satirlar]


@router.patch("/panel/bagislar/{bagis_id}", response_model=BagisKaydi, summary="Bağış durumunu değiştir (belediye)",
              dependencies=[Depends(belediye_gerekli)], tags=["belediye paneli"])
def bagis_durumu(bagis_id: int, istek: BagisDurumIstek, db: Session = Depends(get_db)):
    bagis = db.get(Bagis, bagis_id)
    if bagis is None:
        raise HTTPException(status_code=404, detail="Bağış bulunamadı")
    bagis.durum = istek.durum
    db.commit()
    bolge = db.get(Lokasyon, bagis.lokasyon_id).ad if bagis.lokasyon_id else None
    return BagisKaydi(id=bagis.id, ad=bagis.ad, iletisim=bagis.iletisim, tur=bagis.tur, miktar=bagis.miktar,
                      bolge=bolge, notu=bagis.notu, durum=bagis.durum, tarih=bagis.tarih)


# ---------- PK-54: Beklenen bağış tahmini (fire payı) ----------
# Her söz gerçekleşmez. Bir sözün teslim olasılığı iki şeye bağlı tahmin edilir:
# 1) O türdeki geçmiş sözlerin teslim oranı. Az veri varken oran aşırı oynamasın diye
#    Bayes (Beta) düzeltmesi: başlangıç varsayımı %60 teslim, 5 sözlük ağırlıkla.
#    oran = (teslim + 3) / (teslim + iptal + 5)
# 2) Sözün yaşı: uzun süre teslim edilmeyen sözün gerçekleşme olasılığı düşer.
# Beklenen = Σ miktar × olasılık. Belirsizlik: her söz ya gelir ya gelmez (Bernoulli),
# varyans = Σ miktar² × p × (1 − p); %80 aralık ≈ beklenen ± 1,28 × standart sapma.
ON_TESLIM, ON_IPTAL = 3, 2
BIRIMLER = {"mama": "kg", "kap": "adet", "para": "TL", "veteriner": "TL"}


def yas_carpani(gun: float) -> float:
    if gun <= 14:
        return 1.0
    if gun <= 30:
        return 0.75
    if gun <= 60:
        return 0.5
    return 0.25


def bagis_tahmini_hesapla(db: Session) -> list[BagisTahmini]:
    simdi = simdi_utc()
    sonuc = []
    for tur, birim in BIRIMLER.items():
        teslim = db.scalar(select(func.count(Bagis.id)).where(Bagis.tur == tur, Bagis.durum == "teslim_alindi")) or 0
        iptal = db.scalar(select(func.count(Bagis.id)).where(Bagis.tur == tur, Bagis.durum == "iptal")) or 0
        oran = (teslim + ON_TESLIM) / (teslim + iptal + ON_TESLIM + ON_IPTAL)
        bekleyenler = db.scalars(select(Bagis).where(Bagis.tur == tur, Bagis.durum == "bekliyor")).all()
        beklenen = varyans = 0.0
        for b in bekleyenler:
            p = oran * yas_carpani((simdi - b.tarih).total_seconds() / 86400)
            beklenen += b.miktar * p
            varyans += b.miktar ** 2 * p * (1 - p)
        sapma = 1.28 * math.sqrt(varyans)
        sonuc.append(BagisTahmini(
            tur=tur, birim=birim, bekleyen_soz=len(bekleyenler), soz_toplami=sum(b.miktar for b in bekleyenler),
            gerceklesme_orani=round(oran, 3), gecmis_teslim=teslim, gecmis_iptal=iptal,
            beklenen=round(beklenen), alt=max(0, round(beklenen - sapma)),
            ust=min(sum(b.miktar for b in bekleyenler), round(beklenen + sapma))))
    return sonuc


@router.get("/panel/bagis-tahmini", response_model=list[BagisTahmini], summary="Beklenen bağış (fire payı düşülmüş tahmin)",
            dependencies=[Depends(belediye_gerekli)], tags=["belediye paneli"])
def bagis_tahmini(db: Session = Depends(get_db)):
    return bagis_tahmini_hesapla(db)
