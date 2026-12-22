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
import math
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from auth import belediye_gerekli, istege_bagli_kullanici, mevcut_kullanici
from database import get_db
from models import Kullanici, Lokasyon, Veteriner, YardimCagrisi, YardimOlay, simdi_utc
from routers.kap import cihaz_izi
from schemas import CagriDurumu, TamamlaIstek, TedaviKaydi, UstlenIstek, VeterinerBasvuru, VeterinerIstek, VeterinerKaydi, YardimIstek, YardimKaydi, YardimOlayKaydi

router = APIRouter(prefix="/api", tags=["veteriner ve yardım"])

TURKIYE = timezone(timedelta(hours=3))   # Türkiye 2016'dan beri yaz/kış saati uygulamıyor
SAATLIK_CAGRI_SINIRI = 3


def _dakika(saat: str) -> int:
    s, d = saat.split(":")
    return int(s) * 60 + int(d)


def su_an_acik(vet: Veteriner, simdi: datetime | None = None) -> bool:
    """Çalışma saatine göre şu an açık mı? Gece yarısını geçen saatleri de (20:00–02:00) anlar."""
    if not vet.aktif or vet.musait is False:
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


def _vet_kaydi(db: Session, vet: Veteriner, telefon_goster: bool, ozel: bool = False) -> VeterinerKaydi:
    bolge = db.get(Lokasyon, vet.lokasyon_id).ad if vet.lokasyon_id else None
    teslim = select(func.count(YardimCagrisi.id)).where(YardimCagrisi.veteriner_id == vet.id,
                                                        YardimCagrisi.durum == "tamamlandi")
    teslim_toplam = db.scalar(teslim) or 0
    teslim_30g = db.scalar(teslim.where(YardimCagrisi.guncelleme > simdi_utc() - timedelta(days=30))) or 0
    son_teslim = db.scalar(select(func.max(YardimCagrisi.guncelleme)).where(
        YardimCagrisi.veteriner_id == vet.id, YardimCagrisi.durum == "tamamlandi"))
    return VeterinerKaydi(id=vet.id, ad=vet.ad, klinik=vet.klinik,
                          telefon=vet.telefon if (telefon_goster or vet.herkese_acik) else None,
                          herkese_acik=vet.herkese_acik, musait=vet.musait is not False,
                          hesap_bagli=vet.kullanici_id is not None, email=vet.email if ozel else None,
                          teslim_toplam=teslim_toplam, teslim_30g=teslim_30g,
                          son_teslim=son_teslim,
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
    return sorted(liste, key=lambda v: (not v.su_an_acik, -v.teslim_30g))


@router.post("/veteriner-basvuru", status_code=201, summary="Gönüllü veteriner olarak başvur")
def veteriner_basvuru(istek: VeterinerBasvuru, request: Request, db: Session = Depends(get_db)):
    """PK-57: Veteriner kendini başvurur; kayıt belediye onaylayana kadar listede görünmez (aktif=False)."""
    if not istek.izin:
        raise HTTPException(status_code=400, detail="Telefonunun gönüllülerle paylaşılmasına izin vermen gerekiyor")
    _lokasyon_kontrol(db, istek.lokasyon_id)
    _ayni_telefon_kontrol(db, istek.telefon)
    son_saat = db.scalar(select(func.count(Veteriner.id)).where(Veteriner.basvuru_izi == cihaz_izi(request),
                                                                Veteriner.basvuru_tarihi > simdi_utc() - timedelta(hours=1)))
    if son_saat >= SAATLIK_CAGRI_SINIRI:
        raise HTTPException(status_code=429, detail="Kısa sürede çok fazla başvuru yapıldı, lütfen daha sonra deneyin")
    veri = istek.model_dump(exclude={"izin"})
    db.add(Veteriner(**veri, aktif=False, basvuru_izi=cihaz_izi(request), basvuru_tarihi=simdi_utc()))
    db.commit()
    return {"mesaj": "Teşekkürler! Başvurun belediyeye iletildi; onaylanınca gönüllü veteriner listesinde görüneceksin."}


@router.get("/veterinerler/{vet_id}/gecmis", response_model=list[TedaviKaydi],
            summary="Veterinere ulaştırılan son hayvanlar (herkese açık)")
def tedavi_gecmisi(vet_id: int, db: Session = Depends(get_db)):
    """PK-59: Veterinerin aktifliği şeffaf olsun; kişisel bilgi (telefon, konum, kim götürdü) gösterilmez."""
    vet = db.get(Veteriner, vet_id)
    if vet is None or not vet.aktif:
        raise HTTPException(status_code=404, detail="Veteriner bulunamadı")
    cagrilar = db.scalars(select(YardimCagrisi).where(YardimCagrisi.veteriner_id == vet_id,
                                                       YardimCagrisi.durum == "tamamlandi")
                          .order_by(YardimCagrisi.guncelleme.desc()).limit(10)).all()
    return [TedaviKaydi(tarih=c.guncelleme, bolge=db.get(Lokasyon, c.lokasyon_id).ad if c.lokasyon_id else None,
                        aciklama=c.aciklama if len(c.aciklama) <= 80 else c.aciklama[:77] + "…") for c in cagrilar]


# ---------- Belediye: veteriner yönetimi ----------
@router.get("/panel/veterinerler", response_model=list[VeterinerKaydi], summary="Tüm veterinerler (belediye)",
            dependencies=[Depends(belediye_gerekli)], tags=["belediye paneli"])
def panel_veterinerler(db: Session = Depends(get_db)):
    return [_vet_kaydi(db, v, True, ozel=True) for v in db.scalars(select(Veteriner).order_by(Veteriner.ad))]


def telefon_rakamlari(telefon: str | None) -> str:
    """0 555 123 45 67, +90 555 123 4567 ve 05551234567 aynı numara sayılsın: son 10 rakam."""
    return "".join(ch for ch in (telefon or "") if ch.isdigit())[-10:]


def _ayni_telefon_kontrol(db: Session, telefon: str | None, haric_id: int | None = None):
    """PK-58: Aynı veteriner iki kez eklenmesin (aynı telefon numarası)."""
    rakam = telefon_rakamlari(telefon)
    if len(rakam) < 7:
        return
    for v in db.scalars(select(Veteriner).where(Veteriner.telefon.is_not(None))):
        if v.id != haric_id and telefon_rakamlari(v.telefon) == rakam:
            durum = "onay bekleyen bir başvuru" if (v.basvuru_tarihi and not v.aktif) else "kayıtlı bir veteriner"
            raise HTTPException(status_code=409, detail=f"Bu telefon numarasıyla {durum} zaten var ({v.ad})")


def _email_kontrol(db: Session, email: str | None, haric_id: int | None = None) -> str | None:
    """PK-67: Bir e-posta yalnızca bir veteriner kaydına bağlanabilir."""
    if not email:
        return None
    email = email.strip().lower()
    baska = db.scalar(select(Veteriner).where(func.lower(Veteriner.email) == email))
    if baska is not None and baska.id != haric_id:
        raise HTTPException(status_code=409, detail=f"Bu e-posta başka bir veteriner kaydında var ({baska.ad})")
    return email


def _bekleyen_hesap(db: Session, email: str | None) -> int | None:
    """Veteriner hesabı önce açıldıysa, belediye e-postayı yazınca kayda bağlanır."""
    if not email:
        return None
    k = db.scalar(select(Kullanici).where(Kullanici.email == email, Kullanici.rol == "veteriner"))
    if k is None or db.scalar(select(Veteriner.id).where(Veteriner.kullanici_id == k.id)):
        return None
    return k.id


def _lokasyon_kontrol(db: Session, lokasyon_id: int | None):
    if lokasyon_id is not None and db.get(Lokasyon, lokasyon_id) is None:
        raise HTTPException(status_code=404, detail="Bölge bulunamadı")


@router.post("/panel/veterinerler", response_model=VeterinerKaydi, status_code=201, summary="Veteriner ekle (belediye)",
             dependencies=[Depends(belediye_gerekli)], tags=["belediye paneli"])
def veteriner_ekle(istek: VeterinerIstek, db: Session = Depends(get_db)):
    _lokasyon_kontrol(db, istek.lokasyon_id)
    _ayni_telefon_kontrol(db, istek.telefon)
    veri = istek.model_dump()
    veri["email"] = _email_kontrol(db, istek.email)
    vet = Veteriner(**veri)
    vet.kullanici_id = _bekleyen_hesap(db, vet.email)
    db.add(vet)
    db.commit()
    return _vet_kaydi(db, vet, True, ozel=True)


@router.put("/panel/veterinerler/{vet_id}", response_model=VeterinerKaydi, summary="Veteriner bilgisini güncelle (belediye)",
            dependencies=[Depends(belediye_gerekli)], tags=["belediye paneli"])
def veteriner_guncelle(vet_id: int, istek: VeterinerIstek, db: Session = Depends(get_db)):
    vet = db.get(Veteriner, vet_id)
    if vet is None:
        raise HTTPException(status_code=404, detail="Veteriner bulunamadı")
    _lokasyon_kontrol(db, istek.lokasyon_id)
    _ayni_telefon_kontrol(db, istek.telefon, haric_id=vet.id)
    veri = istek.model_dump()
    veri["email"] = _email_kontrol(db, istek.email, haric_id=vet.id)
    for alan, deger in veri.items():
        setattr(vet, alan, deger)
    if vet.kullanici_id is None:
        vet.kullanici_id = _bekleyen_hesap(db, vet.email)
    db.commit()
    return _vet_kaydi(db, vet, True, ozel=True)


@router.delete("/panel/veterinerler/{vet_id}", summary="Veteriner kaydını sil (belediye)",
               dependencies=[Depends(belediye_gerekli)], tags=["belediye paneli"])
def veteriner_sil(vet_id: int, db: Session = Depends(get_db)):
    """Veteriner listeden tamamen çıkar. Geçmiş yardım çağrıları silinmez; yalnızca o veterinerle
    bağları kaldırılır. Veterinerin bağlı hesabı varsa gönüllü hesabına döner (veteriner sayfasına giremez)."""
    vet = db.get(Veteriner, vet_id)
    if vet is None:
        raise HTTPException(status_code=404, detail="Veteriner bulunamadı")
    ad = vet.ad
    db.execute(update(YardimCagrisi).where(YardimCagrisi.veteriner_id == vet_id).values(veteriner_id=None))
    db.execute(update(YardimOlay).where(YardimOlay.veteriner_id == vet_id).values(veteriner_id=None))
    if vet.kullanici_id is not None:
        hesap = db.get(Kullanici, vet.kullanici_id)
        if hesap is not None and hesap.rol == "veteriner":
            hesap.rol = "gonullu"
    db.delete(vet)
    db.commit()
    return {"mesaj": f"{ad} silindi."}


# ---------- Yardım çağrıları ----------
# PK-58: Çakışma kuralları
# - Aynı hayvan için açık bir çağrı varsa yeni çağrı açılmaz: son 6 saatte açılmış, 150 m içindeki
#   (konum yoksa aynı bölgedeki ve aynı cihazdan gelen) açık çağrıya eklenir, "bildiren" sayısı artar,
#   biri "acil" derse çağrı acile yükselir.
# - Üstlenme/bırakma/kapatma tek bir koşullu UPDATE ile yapılır; iki gönüllü aynı anda
#   "Ben götürüyorum" derse yalnızca biri kazanır, diğeri 409 alır.
# - Her değişiklik yardim_olay tablosuna yazılır (kayıt geçmişi).
TEKRAR_PENCERESI = timedelta(hours=6)
TEKRAR_MESAFESI_M = 150


def mesafe_m(enlem1: float, boylam1: float, enlem2: float, boylam2: float) -> float:
    """İki nokta arasındaki yaklaşık mesafe (metre, haversine)."""
    r = 6371000
    f1, f2 = math.radians(enlem1), math.radians(enlem2)
    df, dl = math.radians(enlem2 - enlem1), math.radians(boylam2 - boylam1)
    a = math.sin(df / 2) ** 2 + math.cos(f1) * math.cos(f2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def olay_yaz(db: Session, cagri_id: int, olay: str, kullanici: Kullanici | None = None, veteriner_id: int | None = None):
    db.add(YardimOlay(cagri_id=cagri_id, olay=olay, kullanici_id=kullanici.id if kullanici else None,
                      veteriner_id=veteriner_id))


def _yardim_kaydi(db: Session, c: YardimCagrisi, kullanici: Kullanici | None, yeni: bool = True) -> YardimKaydi:
    belediye = kullanici is not None and kullanici.rol == "belediye"
    benim = kullanici is not None and c.ustlenen_id == kullanici.id
    ustlenen = db.get(Kullanici, c.ustlenen_id).ad if c.ustlenen_id else None
    vet = db.get(Veteriner, c.veteriner_id).ad if c.veteriner_id else None
    bolge = db.get(Lokasyon, c.lokasyon_id).ad if c.lokasyon_id else None
    return YardimKaydi(id=c.id, aciklama=c.aciklama, aciliyet=c.aciliyet, bolge=bolge, enlem=c.enlem, boylam=c.boylam,
                       iletisim=c.iletisim if (benim or belediye) else None, durum=c.durum, ustlenen=ustlenen,
                       benim=benim, veteriner=vet, tarih=c.tarih, bildiren_sayisi=c.bildiren_sayisi or 1, yeni=yeni)


def _ayni_hayvan(db: Session, istek: YardimIstek, iz: str) -> YardimCagrisi | None:
    adaylar = db.scalars(select(YardimCagrisi).where(
        YardimCagrisi.durum.in_(["acik", "ustlenildi"]),
        YardimCagrisi.tarih > simdi_utc() - TEKRAR_PENCERESI)).all()
    for c in adaylar:
        if istek.enlem is not None and c.enlem is not None:
            if mesafe_m(istek.enlem, istek.boylam, c.enlem, c.boylam) <= TEKRAR_MESAFESI_M:
                return c
        elif istek.lokasyon_id is not None and c.lokasyon_id == istek.lokasyon_id and c.cihaz_izi == iz:
            return c
    return None


@router.post("/yardim", response_model=YardimKaydi, status_code=201, summary="Hasta/yaralı hayvan için yardım çağrısı aç")
def yardim_ac(istek: YardimIstek, request: Request, kullanici: Kullanici | None = Depends(istege_bagli_kullanici),
              db: Session = Depends(get_db)):
    if istek.lokasyon_id is None and (istek.enlem is None or istek.boylam is None):
        raise HTTPException(status_code=400, detail="Konumunu paylaş ya da bir bölge seç")
    _lokasyon_kontrol(db, istek.lokasyon_id)
    iz = cihaz_izi(request)

    mevcut = _ayni_hayvan(db, istek, iz)
    if mevcut is not None:
        if mevcut.cihaz_izi != iz:
            mevcut.bildiren_sayisi = (mevcut.bildiren_sayisi or 1) + 1
        if istek.aciliyet == "acil":
            mevcut.aciliyet = "acil"
        if not mevcut.iletisim and istek.iletisim:
            mevcut.iletisim = istek.iletisim.strip()
        mevcut.guncelleme = simdi_utc()
        olay_yaz(db, mevcut.id, "tekrar_bildirildi", kullanici)
        db.commit()
        return _yardim_kaydi(db, mevcut, kullanici, yeni=False)

    son_saat = db.scalar(select(func.count(YardimCagrisi.id)).where(
        YardimCagrisi.cihaz_izi == iz, YardimCagrisi.tarih > simdi_utc() - timedelta(hours=1)))
    if son_saat >= SAATLIK_CAGRI_SINIRI:
        raise HTTPException(status_code=429, detail="Kısa sürede çok fazla çağrı açıldı, lütfen daha sonra deneyin")
    c = YardimCagrisi(aciklama=istek.aciklama.strip(), aciliyet=istek.aciliyet, lokasyon_id=istek.lokasyon_id,
                      enlem=istek.enlem, boylam=istek.boylam, iletisim=(istek.iletisim or "").strip() or None,
                      cihaz_izi=iz, bildiren_sayisi=1)
    db.add(c)
    db.flush()
    olay_yaz(db, c.id, "acildi", kullanici)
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


@router.get("/yardim/{cagri_id}/durum", response_model=CagriDurumu, summary="Açtığım çağrının durumu (herkese açık)")
def cagri_durumu(cagri_id: int, db: Session = Depends(get_db)):
    """PK-59: Girişsiz kullanıcı (QR okutan) açtığı çağrının ne olduğunu takip eder; kişisel bilgi dönmez."""
    c = _cagri(db, cagri_id)
    return CagriDurumu(id=c.id, durum=c.durum, aciliyet=c.aciliyet, bildiren_sayisi=c.bildiren_sayisi or 1,
                       veteriner=db.get(Veteriner, c.veteriner_id).ad if c.veteriner_id else None,
                       tarih=c.tarih, guncelleme=c.guncelleme)


@router.post("/yardim/{cagri_id}/ustlen", response_model=YardimKaydi, summary="Ben götürüyorum (çağrıyı üstlen)")
def ustlen(cagri_id: int, istek: UstlenIstek, kullanici: Kullanici = Depends(mevcut_kullanici),
           db: Session = Depends(get_db)):
    _cagri(db, cagri_id)
    if istek.veteriner_id is not None:
        vet = db.get(Veteriner, istek.veteriner_id)
        if vet is None or not vet.aktif:
            raise HTTPException(status_code=404, detail="Veteriner bulunamadı")
    # Koşullu güncelleme: yalnızca hâlâ "acik" ise üstlenilir (aynı anda iki kişi basarsa biri kazanır)
    sonuc = db.execute(update(YardimCagrisi)
                       .where(YardimCagrisi.id == cagri_id, YardimCagrisi.durum == "acik")
                       .values(durum="ustlenildi", ustlenen_id=kullanici.id, veteriner_id=istek.veteriner_id,
                               guncelleme=simdi_utc()))
    if sonuc.rowcount == 0:
        db.rollback()
        raise HTTPException(status_code=409, detail="Bu çağrıyı başka bir gönüllü üstlendi ya da kapandı")
    olay_yaz(db, cagri_id, "ustlenildi", kullanici, istek.veteriner_id)
    db.commit()
    c = _cagri(db, cagri_id)
    db.refresh(c)
    return _yardim_kaydi(db, c, kullanici)


def _ustlenenin_islemi(db: Session, cagri_id: int, kullanici: Kullanici, degerler: dict, olay: str) -> YardimKaydi:
    _cagri(db, cagri_id)
    kosul = [YardimCagrisi.id == cagri_id, YardimCagrisi.durum == "ustlenildi"]
    if kullanici.rol != "belediye":
        kosul.append(YardimCagrisi.ustlenen_id == kullanici.id)
    sonuc = db.execute(update(YardimCagrisi).where(*kosul).values(**degerler, guncelleme=simdi_utc()))
    if sonuc.rowcount == 0:
        db.rollback()
        raise HTTPException(status_code=403, detail="Bu çağrıyı yalnızca üstlenen gönüllü değiştirebilir")
    olay_yaz(db, cagri_id, olay, kullanici, degerler.get("veteriner_id"))
    db.commit()
    c = _cagri(db, cagri_id)
    db.refresh(c)
    return _yardim_kaydi(db, c, kullanici)


@router.post("/yardim/{cagri_id}/birak", response_model=YardimKaydi, summary="Üstlendiğim çağrıyı başkasına bırak")
def birak(cagri_id: int, kullanici: Kullanici = Depends(mevcut_kullanici), db: Session = Depends(get_db)):
    return _ustlenenin_islemi(db, cagri_id, kullanici, {"durum": "acik", "ustlenen_id": None, "veteriner_id": None},
                              "birakildi")


@router.post("/yardim/{cagri_id}/tamamla", response_model=YardimKaydi, summary="Hayvanı veterinere teslim ettim")
def tamamla(cagri_id: int, istek: TamamlaIstek | None = None, kullanici: Kullanici = Depends(mevcut_kullanici),
            db: Session = Depends(get_db)):
    """Götürülen veteriner üstlenirken seçilmediyse burada seçilir; tedavi geçmişine bu yazılır."""
    degerler = {"durum": "tamamlandi"}
    if istek and istek.veteriner_id is not None:
        vet = db.get(Veteriner, istek.veteriner_id)
        if vet is None or not vet.aktif:
            raise HTTPException(status_code=404, detail="Veteriner bulunamadı")
        degerler["veteriner_id"] = vet.id
    return _ustlenenin_islemi(db, cagri_id, kullanici, degerler, "tamamlandi")


@router.get("/yardim/{cagri_id}/gecmis", response_model=list[YardimOlayKaydi], summary="Çağrının kayıt geçmişi")
def gecmis(cagri_id: int, kullanici: Kullanici = Depends(mevcut_kullanici), db: Session = Depends(get_db)):
    """Belediye her çağrının, gönüllü yalnızca kendisinin yer aldığı çağrıların geçmişini görür."""
    _cagri(db, cagri_id)
    olaylar = db.scalars(select(YardimOlay).where(YardimOlay.cagri_id == cagri_id).order_by(YardimOlay.tarih, YardimOlay.id)).all()
    if kullanici.rol != "belediye" and not any(o.kullanici_id == kullanici.id for o in olaylar):
        raise HTTPException(status_code=403, detail="Bu çağrının geçmişini yalnızca belediye ve çağrıda yer alan gönüllüler görür")
    return [YardimOlayKaydi(olay=o.olay, kim=db.get(Kullanici, o.kullanici_id).ad if o.kullanici_id else None,
                            veteriner=db.get(Veteriner, o.veteriner_id).ad if o.veteriner_id else None, tarih=o.tarih)
            for o in olaylar]


@router.post("/panel/yardim/{cagri_id}/iptal", response_model=YardimKaydi, summary="Yanlış/gereksiz çağrıyı kapat (belediye)",
             tags=["belediye paneli"])
def iptal(cagri_id: int, kullanici: Kullanici = Depends(belediye_gerekli), db: Session = Depends(get_db)):
    c = _cagri(db, cagri_id)
    if c.durum in ("tamamlandi", "iptal"):
        raise HTTPException(status_code=409, detail="Bu çağrı zaten kapanmış")
    c.durum, c.guncelleme = "iptal", simdi_utc()
    olay_yaz(db, c.id, "iptal", kullanici)
    db.commit()
    return _yardim_kaydi(db, c, kullanici)


@router.get("/panel/yardim", response_model=list[YardimKaydi], summary="Yardım çağrıları ve geçmişi (belediye)",
            tags=["belediye paneli"])
def panel_yardim(gun: int = Query(30, ge=1, le=3650, description="Son kaç günün çağrıları"),
                 durum: str | None = Query(None, pattern="^(acik|ustlenildi|tamamlandi|iptal)$"),
                 kullanici: Kullanici = Depends(belediye_gerekli), db: Session = Depends(get_db)):
    kosul = [YardimCagrisi.tarih > simdi_utc() - timedelta(days=gun)]
    if durum:
        kosul.append(YardimCagrisi.durum == durum)
    cagrilar = db.scalars(select(YardimCagrisi).where(*kosul)
                          .order_by((YardimCagrisi.durum == "acik").desc(), YardimCagrisi.tarih.desc())).all()
    return [_yardim_kaydi(db, c, kullanici) for c in cagrilar]
