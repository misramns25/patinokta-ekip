"""PK-67: Gönüllü veterinerin kendi hesabı.

- Veteriner /veteriner-ol sayfasından e-posta ve şifreyle hesap açar.
  * Belediye bu e-postayı daha önce bir veteriner kaydına yazdıysa hesap o kayda bağlanır
    (kayıt zaten onaylıdır).
  * Yoksa yeni bir başvuru oluşur; belediye onaylayana kadar listede görünmez.
- Giriş yapan veteriner:
  * profilini (klinik, telefon, saatler, izinler) günceller ve "şu an müsait değilim" diyebilir,
  * kendisine götürülen çağrıları ve kendi bölgesindeki açık çağrıları görür,
  * kendisine getirilen hayvan için "Teslim aldım" der (çağrı kapanır, geçmişe yazılır).
- Onay (listede görünmek) yalnızca belediyededir; veteriner bunu kendisi değiştiremez.
"""
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from auth import mevcut_kullanici, sifre_hashle, token_uret
from database import get_db
from models import Kullanici, Veteriner, YardimCagrisi, simdi_utc
from routers.kap import cihaz_izi
from routers.veteriner import (SAATLIK_CAGRI_SINIRI, _ayni_telefon_kontrol, _lokasyon_kontrol, _vet_kaydi,
                               _yardim_kaydi, olay_yaz)
from schemas import GirisYanit, VeterinerHesapIstek, VeterinerKaydi, VeterinerProfil, YardimKaydi

router = APIRouter(prefix="/api/veteriner", tags=["veteriner ve yardım"])


def veteriner_gerekli(kullanici: Kullanici = Depends(mevcut_kullanici)) -> Kullanici:
    if kullanici.rol != "veteriner":
        raise HTTPException(status_code=403, detail="Bu sayfa yalnızca gönüllü veterinerlere açık")
    return kullanici


def _benim_kaydim(db: Session, kullanici: Kullanici) -> Veteriner:
    vet = db.scalar(select(Veteriner).where(Veteriner.kullanici_id == kullanici.id))
    if vet is None:   # belediye e-postayı sonradan yazmış olabilir
        vet = db.scalar(select(Veteriner).where(func.lower(Veteriner.email) == kullanici.email,
                                                Veteriner.kullanici_id.is_(None)))
        if vet is not None:
            vet.kullanici_id = kullanici.id
            db.commit()
    if vet is None:
        raise HTTPException(status_code=404, detail="Hesabına bağlı bir veteriner kaydı yok; belediyeyle iletişime geç")
    return vet


@router.post("/hesap", response_model=GirisYanit, status_code=201, summary="Gönüllü veteriner hesabı aç")
def hesap_ac(istek: VeterinerHesapIstek, request: Request, db: Session = Depends(get_db)):
    email = istek.email.lower()
    if db.scalar(select(Kullanici.id).where(Kullanici.email == email)):
        raise HTTPException(status_code=409, detail="Bu e-posta ile kayıtlı bir hesap var; giriş yap")
    mevcut = db.scalar(select(Veteriner).where(func.lower(Veteriner.email) == email, Veteriner.kullanici_id.is_(None)))
    if mevcut is None:
        # Yeni başvuru: telefon ve paylaşım izni zorunlu
        if not istek.telefon:
            raise HTTPException(status_code=400, detail="Telefon numaranı yaz")
        if not istek.izin:
            raise HTTPException(status_code=400, detail="Telefonunun gönüllülerle paylaşılmasına izin vermen gerekiyor")
        _lokasyon_kontrol(db, istek.lokasyon_id)
        _ayni_telefon_kontrol(db, istek.telefon)
        iz = cihaz_izi(request)
        son_saat = db.scalar(select(func.count(Veteriner.id)).where(
            Veteriner.basvuru_izi == iz, Veteriner.basvuru_tarihi > simdi_utc() - timedelta(hours=1)))
        if son_saat >= SAATLIK_CAGRI_SINIRI:
            raise HTTPException(status_code=429, detail="Kısa sürede çok fazla başvuru yapıldı, lütfen daha sonra deneyin")
    kullanici = Kullanici(ad=istek.ad.strip(), email=email, sifre_hash=sifre_hashle(istek.sifre), rol="veteriner")
    db.add(kullanici)
    db.flush()
    if mevcut is not None:
        mevcut.kullanici_id = kullanici.id
    else:
        db.add(Veteriner(ad=istek.ad.strip(), email=email, kullanici_id=kullanici.id, telefon=istek.telefon,
                         klinik=istek.klinik, lokasyon_id=istek.lokasyon_id, adres=istek.adres,
                         acilis=istek.acilis, kapanis=istek.kapanis, yirmi_dort_saat=istek.yirmi_dort_saat,
                         herkese_acik=istek.herkese_acik, aktif=False,
                         basvuru_izi=cihaz_izi(request), basvuru_tarihi=simdi_utc()))
    db.commit()
    return GirisYanit(access_token=token_uret(kullanici), ad=kullanici.ad, rol=kullanici.rol)


@router.get("/ben", response_model=VeterinerKaydi, summary="Veterinerin kendi kaydı")
def ben(kullanici: Kullanici = Depends(veteriner_gerekli), db: Session = Depends(get_db)):
    return _vet_kaydi(db, _benim_kaydim(db, kullanici), True, ozel=True)


@router.put("/ben", response_model=VeterinerKaydi, summary="Profilini ve müsaitliğini güncelle")
def profil_guncelle(istek: VeterinerProfil, kullanici: Kullanici = Depends(veteriner_gerekli),
                    db: Session = Depends(get_db)):
    vet = _benim_kaydim(db, kullanici)
    _lokasyon_kontrol(db, istek.lokasyon_id)
    _ayni_telefon_kontrol(db, istek.telefon, haric_id=vet.id)
    for alan, deger in istek.model_dump().items():
        setattr(vet, alan, deger)
    db.commit()
    return _vet_kaydi(db, vet, True, ozel=True)


@router.get("/cagrilar", response_model=list[YardimKaydi],
            summary="Bana götürülen çağrılar ve bölgemdeki açık çağrılar")
def cagrilarim(kullanici: Kullanici = Depends(veteriner_gerekli), db: Session = Depends(get_db)):
    vet = _benim_kaydim(db, kullanici)
    son_30 = simdi_utc() - timedelta(days=30)
    kosul = [
        (YardimCagrisi.veteriner_id == vet.id) & (
            (YardimCagrisi.durum == "ustlenildi") | (YardimCagrisi.guncelleme > son_30)),
        YardimCagrisi.durum == "acik" if vet.lokasyon_id is None
        else (YardimCagrisi.durum == "acik") & or_(YardimCagrisi.lokasyon_id == vet.lokasyon_id,
                                                   YardimCagrisi.lokasyon_id.is_(None)),
    ]
    cagrilar = db.scalars(select(YardimCagrisi).where(or_(*kosul)).order_by(
        (YardimCagrisi.veteriner_id == vet.id).desc(), (YardimCagrisi.aciliyet == "acil").desc(),
        YardimCagrisi.tarih.desc()).limit(50)).all()
    sonuc = []
    for c in cagrilar:
        kayit = _yardim_kaydi(db, c, kullanici)
        # Hayvan bu veterinere getiriliyorsa, çağrıyı açanın telefonu veterinere de gösterilir
        kayit.iletisim = c.iletisim if c.veteriner_id == vet.id else None
        kayit.benim = c.veteriner_id == vet.id
        sonuc.append(kayit)
    return sonuc


@router.post("/cagrilar/{cagri_id}/teslim-aldim", response_model=YardimKaydi, summary="Hayvanı teslim aldım")
def teslim_aldim(cagri_id: int, kullanici: Kullanici = Depends(veteriner_gerekli), db: Session = Depends(get_db)):
    vet = _benim_kaydim(db, kullanici)
    sonuc = db.execute(update(YardimCagrisi).where(
        YardimCagrisi.id == cagri_id, YardimCagrisi.veteriner_id == vet.id, YardimCagrisi.durum == "ustlenildi")
        .values(durum="tamamlandi", guncelleme=simdi_utc()))
    if sonuc.rowcount == 0:
        db.rollback()
        raise HTTPException(status_code=409, detail="Bu çağrı sana yönlendirilmemiş ya da zaten kapanmış")
    olay_yaz(db, cagri_id, "tamamlandi", kullanici, vet.id)
    db.commit()
    c = db.get(YardimCagrisi, cagri_id)
    kayit = _yardim_kaydi(db, c, kullanici)
    kayit.iletisim, kayit.benim = c.iletisim, True
    return kayit
