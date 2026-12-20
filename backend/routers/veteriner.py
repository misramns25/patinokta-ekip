"""PK-52: Veteriner ve yardımlaşma ağı.

- Belediye, gönüllü veterinerleri çalışma saatleriyle panelden ekler.
- Herkes listeyi ve "şu an açık mı?" bilgisini görür; telefon numaraları yalnızca
  giriş yapmış gönüllü/belediye kullanıcılarına gösterilir (numaralar herkese açık
  bir sayfada toplanmasın diye).
- Hasta veya yaralı bir hayvan gören herkes yardım çağrısı açar. Giriş yapmış bir
  gönüllü "Ben götürüyorum" diyerek çağrıyı üstlenir (aynı anda tek kişi), hayvanı
  açık bir veterinere götürünce "Teslim ettim" der.
- Çağrıyı açanın iletişim bilgisini yalnızca üstlenen gönüllü ve belediye görür.
"""
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from auth import belediye_gerekli, istege_bagli_kullanici, mevcut_kullanici
from database import get_db
from models import Kullanici, Lokasyon, Veteriner, YardimCagrisi, simdi_utc
from routers.kap import cihaz_izi
from schemas import UstlenIstek, VeterinerBasvuru, VeterinerIstek, VeterinerKaydi, YardimIstek, YardimKaydi

router = APIRouter(prefix="/api", tags=["veteriner ve yardım"])

TURKIYE = timezone(timedelta(hours=3))   # Türkiye 2016'dan beri yaz/kış saati uygulamıyor
SAATLIK_CAGRI_SINIRI = 3


def _dakika(saat: str) -> int:
    s, d = saat.split(":")
    return int(s) * 60 + int(d)


def su_an_acik(vet: Veteriner, simdi: datetime | None = None) -> bool:
    """Çalışma saatine göre şu an açık mı? Gece yarısını geçen saatleri de (20:00–02:00) anlar."""
    if not vet.aktif:
        return False
    if vet.yirmi_dort_saat:
        return True
    simdi = simdi or datetime.now(TURKIYE)
    an = simdi.hour * 60 + simdi.minute
    ac, kapa = _dakika(vet.acilis), _dakika(vet.kapanis)
    if ac == kapa:
        return True
    if ac < kapa:
        return ac <= an < kapa
    return an >= ac or an < kapa


def _vet_kaydi(db: Session, vet: Veteriner, telefon_goster: bool) -> VeterinerKaydi:
    bolge = db.get(Lokasyon, vet.lokasyon_id).ad if vet.lokasyon_id else None
    return VeterinerKaydi(id=vet.id, ad=vet.ad, klinik=vet.klinik, telefon=vet.telefon if telefon_goster else None,
                          bolge=bolge, lokasyon_id=vet.lokasyon_id, adres=vet.adres, acilis=vet.acilis,
                          kapanis=vet.kapanis, yirmi_dort_saat=vet.yirmi_dort_saat, aktif=vet.aktif,
                          su_an_acik=su_an_acik(vet), basvuru=bool(vet.basvuru_tarihi) and not vet.aktif)


@router.get("/veterinerler", response_model=list[VeterinerKaydi], summary="Gönüllü veterinerler (açık olanlar üstte)")
def veterinerler(yalniz_acik: bool = Query(False, description="Yalnızca şu an açık olanlar"),
                 kullanici: Kullanici | None = Depends(istege_bagli_kullanici), db: Session = Depends(get_db)):
    liste = [_vet_kaydi(db, v, kullanici is not None)
             for v in db.scalars(select(Veteriner).where(Veteriner.aktif.is_(True)).order_by(Veteriner.ad))]
    if yalniz_acik:
        liste = [v for v in liste if v.su_an_acik]
    return sorted(liste, key=lambda v: not v.su_an_acik)


@router.post("/veteriner-basvuru", status_code=201, summary="Gönüllü veteriner olarak başvur")
def veteriner_basvuru(istek: VeterinerBasvuru, request: Request, db: Session = Depends(get_db)):
    """PK-57: Veteriner kendini başvurur; kayıt belediye onaylayana kadar listede görünmez (aktif=False)."""
    if not istek.izin:
        raise HTTPException(status_code=400, detail="Telefonunun gönüllülerle paylaşılmasına izin vermen gerekiyor")
    _lokasyon_kontrol(db, istek.lokasyon_id)
    son_saat = db.scalar(select(func.count(Veteriner.id)).where(Veteriner.basvuru_izi == cihaz_izi(request),
                                                                Veteriner.basvuru_tarihi > simdi_utc() - timedelta(hours=1)))
    if son_saat >= SAATLIK_CAGRI_SINIRI:
        raise HTTPException(status_code=429, detail="Kısa sürede çok fazla başvuru yapıldı, lütfen daha sonra deneyin")
    veri = istek.model_dump(exclude={"izin"})
    db.add(Veteriner(**veri, aktif=False, basvuru_izi=cihaz_izi(request), basvuru_tarihi=simdi_utc()))
    db.commit()
    return {"mesaj": "Teşekkürler! Başvurun belediyeye iletildi; onaylanınca gönüllü veteriner listesinde görüneceksin."}


# ---------- Belediye: veteriner yönetimi ----------
@router.get("/panel/veterinerler", response_model=list[VeterinerKaydi], summary="Tüm veterinerler (belediye)",
            dependencies=[Depends(belediye_gerekli)], tags=["belediye paneli"])
def panel_veterinerler(db: Session = Depends(get_db)):
    return [_vet_kaydi(db, v, True) for v in db.scalars(select(Veteriner).order_by(Veteriner.ad))]


def _lokasyon_kontrol(db: Session, lokasyon_id: int | None):
    if lokasyon_id is not None and db.get(Lokasyon, lokasyon_id) is None:
        raise HTTPException(status_code=404, detail="Bölge bulunamadı")


@router.post("/panel/veterinerler", response_model=VeterinerKaydi, status_code=201, summary="Veteriner ekle (belediye)",
             dependencies=[Depends(belediye_gerekli)], tags=["belediye paneli"])
def veteriner_ekle(istek: VeterinerIstek, db: Session = Depends(get_db)):
    _lokasyon_kontrol(db, istek.lokasyon_id)
    vet = Veteriner(**istek.model_dump())
    db.add(vet)
    db.commit()
    return _vet_kaydi(db, vet, True)


@router.put("/panel/veterinerler/{vet_id}", response_model=VeterinerKaydi, summary="Veteriner bilgisini güncelle (belediye)",
            dependencies=[Depends(belediye_gerekli)], tags=["belediye paneli"])
def veteriner_guncelle(vet_id: int, istek: VeterinerIstek, db: Session = Depends(get_db)):
    vet = db.get(Veteriner, vet_id)
    if vet is None:
        raise HTTPException(status_code=404, detail="Veteriner bulunamadı")
    _lokasyon_kontrol(db, istek.lokasyon_id)
    for alan, deger in istek.model_dump().items():
        setattr(vet, alan, deger)
    db.commit()
    return _vet_kaydi(db, vet, True)


# ---------- Yardım çağrıları ----------
def _yardim_kaydi(db: Session, c: YardimCagrisi, kullanici: Kullanici | None) -> YardimKaydi:
    belediye = kullanici is not None and kullanici.rol == "belediye"
    benim = kullanici is not None and c.ustlenen_id == kullanici.id
    ustlenen = db.get(Kullanici, c.ustlenen_id).ad if c.ustlenen_id else None
    vet = db.get(Veteriner, c.veteriner_id).ad if c.veteriner_id else None
    bolge = db.get(Lokasyon, c.lokasyon_id).ad if c.lokasyon_id else None
    return YardimKaydi(id=c.id, aciklama=c.aciklama, aciliyet=c.aciliyet, bolge=bolge, enlem=c.enlem, boylam=c.boylam,
                       iletisim=c.iletisim if (benim or belediye) else None, durum=c.durum, ustlenen=ustlenen,
                       benim=benim, veteriner=vet, tarih=c.tarih)


@router.post("/yardim", response_model=YardimKaydi, status_code=201, summary="Hasta/yaralı hayvan için yardım çağrısı aç")
def yardim_ac(istek: YardimIstek, request: Request, kullanici: Kullanici | None = Depends(istege_bagli_kullanici),
              db: Session = Depends(get_db)):
    if istek.lokasyon_id is None and (istek.enlem is None or istek.boylam is None):
        raise HTTPException(status_code=400, detail="Konumunu paylaş ya da bir bölge seç")
    _lokasyon_kontrol(db, istek.lokasyon_id)
    iz = cihaz_izi(request)
    son_saat = db.scalar(select(func.count(YardimCagrisi.id)).where(
        YardimCagrisi.cihaz_izi == iz, YardimCagrisi.tarih > simdi_utc() - timedelta(hours=1)))
    if son_saat >= SAATLIK_CAGRI_SINIRI:
        raise HTTPException(status_code=429, detail="Kısa sürede çok fazla çağrı açıldı, lütfen daha sonra deneyin")
    c = YardimCagrisi(aciklama=istek.aciklama.strip(), aciliyet=istek.aciliyet, lokasyon_id=istek.lokasyon_id,
                      enlem=istek.enlem, boylam=istek.boylam, iletisim=(istek.iletisim or "").strip() or None,
                      cihaz_izi=iz)
    db.add(c)
    db.commit()
    return _yardim_kaydi(db, c, kullanici)


@router.get("/yardim", response_model=list[YardimKaydi], summary="Açık ve üstlenilmiş yardım çağrıları (giriş gerekir)")
def yardim_listesi(kullanici: Kullanici = Depends(mevcut_kullanici), db: Session = Depends(get_db)):
    """Gönüllüler açık çağrıları ve kendi üstlendiklerini görür; acil olanlar üstte."""
    sorgu = select(YardimCagrisi).where(YardimCagrisi.durum.in_(["acik", "ustlenildi"]))
    cagrilar = db.scalars(sorgu.order_by((YardimCagrisi.aciliyet == "acil").desc(), YardimCagrisi.tarih.desc())).all()
    return [_yardim_kaydi(db, c, kullanici) for c in cagrilar]


def _cagri(db: Session, cagri_id: int) -> YardimCagrisi:
    c = db.get(YardimCagrisi, cagri_id)
    if c is None:
        raise HTTPException(status_code=404, detail="Çağrı bulunamadı")
    return c


@router.post("/yardim/{cagri_id}/ustlen", response_model=YardimKaydi, summary="Ben götürüyorum (çağrıyı üstlen)")
def ustlen(cagri_id: int, istek: UstlenIstek, kullanici: Kullanici = Depends(mevcut_kullanici),
           db: Session = Depends(get_db)):
    c = _cagri(db, cagri_id)
    if c.durum != "acik":
        raise HTTPException(status_code=409, detail="Bu çağrıyı başka bir gönüllü üstlendi ya da kapandı")
    if istek.veteriner_id is not None:
        vet = db.get(Veteriner, istek.veteriner_id)
        if vet is None or not vet.aktif:
            raise HTTPException(status_code=404, detail="Veteriner bulunamadı")
        c.veteriner_id = vet.id
    c.durum, c.ustlenen_id, c.guncelleme = "ustlenildi", kullanici.id, simdi_utc()
    db.commit()
    return _yardim_kaydi(db, c, kullanici)


@router.post("/yardim/{cagri_id}/birak", response_model=YardimKaydi, summary="Üstlendiğim çağrıyı başkasına bırak")
def birak(cagri_id: int, kullanici: Kullanici = Depends(mevcut_kullanici), db: Session = Depends(get_db)):
    c = _cagri(db, cagri_id)
    if c.durum != "ustlenildi" or (c.ustlenen_id != kullanici.id and kullanici.rol != "belediye"):
        raise HTTPException(status_code=403, detail="Bu çağrıyı yalnızca üstlenen gönüllü bırakabilir")
    c.durum, c.ustlenen_id, c.veteriner_id, c.guncelleme = "acik", None, None, simdi_utc()
    db.commit()
    return _yardim_kaydi(db, c, kullanici)


@router.post("/yardim/{cagri_id}/tamamla", response_model=YardimKaydi, summary="Hayvanı veterinere teslim ettim")
def tamamla(cagri_id: int, kullanici: Kullanici = Depends(mevcut_kullanici), db: Session = Depends(get_db)):
    c = _cagri(db, cagri_id)
    if c.durum != "ustlenildi" or (c.ustlenen_id != kullanici.id and kullanici.rol != "belediye"):
        raise HTTPException(status_code=403, detail="Bu çağrıyı yalnızca üstlenen gönüllü kapatabilir")
    c.durum, c.guncelleme = "tamamlandi", simdi_utc()
    db.commit()
    return _yardim_kaydi(db, c, kullanici)


@router.post("/panel/yardim/{cagri_id}/iptal", response_model=YardimKaydi, summary="Yanlış/gereksiz çağrıyı kapat (belediye)",
             tags=["belediye paneli"])
def iptal(cagri_id: int, kullanici: Kullanici = Depends(belediye_gerekli), db: Session = Depends(get_db)):
    c = _cagri(db, cagri_id)
    c.durum, c.guncelleme = "iptal", simdi_utc()
    db.commit()
    return _yardim_kaydi(db, c, kullanici)


@router.get("/panel/yardim", response_model=list[YardimKaydi], summary="Son 30 günün yardım çağrıları (belediye)",
            tags=["belediye paneli"])
def panel_yardim(kullanici: Kullanici = Depends(belediye_gerekli), db: Session = Depends(get_db)):
    sinir = simdi_utc() - timedelta(days=30)
    cagrilar = db.scalars(select(YardimCagrisi).where(YardimCagrisi.tarih > sinir)
                          .order_by((YardimCagrisi.durum == "acik").desc(), YardimCagrisi.tarih.desc())).all()
    return [_yardim_kaydi(db, c, kullanici) for c in cagrilar]
