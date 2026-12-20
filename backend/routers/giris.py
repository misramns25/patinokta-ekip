"""Gönüllü kaydı ve giriş. Belediye hesabı buradan açılamaz;
scripts/yonetici_olustur.py ile oluşturulur."""
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from auth import mevcut_kullanici, sifirlama_tokeni_coz, sifre_dogrula, sifre_hashle, token_uret
from database import get_db
from models import Bildirim, Kullanici, Lokasyon, simdi_utc
from schemas import BenimBildirimim, GirisIstek, GirisYanit, Katki, KayitIstek, KullaniciBilgi, SifreYenileIstek, TakipIstek

router = APIRouter(prefix="/api/auth", tags=["giriş"])


@router.post("/kayit", response_model=GirisYanit, status_code=201, summary="Gönüllü olarak kayıt ol")
def kayit(veri: KayitIstek, db: Session = Depends(get_db)):
    email = veri.email.lower()
    if db.scalar(select(Kullanici.id).where(Kullanici.email == email)):
        raise HTTPException(status_code=409, detail="Bu e-posta ile kayıtlı bir hesap var")
    kullanici = Kullanici(ad=veri.ad, email=email, sifre_hash=sifre_hashle(veri.sifre), rol="gonullu")
    db.add(kullanici)
    db.commit()
    db.refresh(kullanici)
    return GirisYanit(access_token=token_uret(kullanici), ad=kullanici.ad, rol=kullanici.rol)


@router.post("/giris", response_model=GirisYanit, summary="Giriş yap, anahtar (token) al")
def giris(veri: GirisIstek, db: Session = Depends(get_db)):
    kullanici = db.scalar(select(Kullanici).where(Kullanici.email == veri.email.lower()))
    if kullanici is None or not sifre_dogrula(veri.sifre, kullanici.sifre_hash):
        raise HTTPException(status_code=401, detail="E-posta veya şifre hatalı")
    return GirisYanit(access_token=token_uret(kullanici), ad=kullanici.ad, rol=kullanici.rol)


# ---------- PK-26: Giriş yapmış kullanıcının bilgileri ve geçmişi ----------
@router.get("/ben", response_model=KullaniciBilgi, summary="Giriş yapan kişinin bilgisi")
def ben(kullanici: Kullanici = Depends(mevcut_kullanici), db: Session = Depends(get_db)):
    sayi = db.scalar(select(func.count(Bildirim.id)).where(Bildirim.kullanici_id == kullanici.id))
    return KullaniciBilgi(ad=kullanici.ad, email=kullanici.email, rol=kullanici.rol, bildirim_sayisi=sayi,
                          takip_lokasyon_id=kullanici.takip_lokasyon_id)


@router.get("/ben/bildirimler", response_model=list[BenimBildirimim], summary="Gönüllünün kendi bildirim geçmişi")
def benim_bildirimlerim(kullanici: Kullanici = Depends(mevcut_kullanici), db: Session = Depends(get_db)):
    kayitlar = db.scalars(
        select(Bildirim)
        .where(Bildirim.kullanici_id == kullanici.id)
        .order_by(Bildirim.tarih.desc())
        .limit(50)
    ).all()
    return [
        BenimBildirimim(kap_kod=b.kap.kod, kap_aciklama=b.kap.aciklama, lokasyon=b.kap.lokasyon.ad,
                        tur=b.tur, icerik=b.icerik, tarih=b.tarih)
        for b in kayitlar
    ]


# ---------- PK-42: Şifremi unuttum ----------
@router.post("/sifre-yenile", summary="Sıfırlama bağlantısıyla yeni şifre belirle")
def sifre_yenile(veri: SifreYenileIstek, db: Session = Depends(get_db)):
    """Bağlantıyı belediye personeli panelden oluşturur; yeni şifreyi yalnızca kişinin kendisi belirler.
    Bağlantı 1 saat geçerlidir ve bir kez kullanılabilir."""
    kullanici = sifirlama_tokeni_coz(veri.token, db)
    kullanici.sifre_hash = sifre_hashle(veri.yeni_sifre)
    db.commit()
    return {"mesaj": "Şifreniz değişti. Yeni şifrenizle giriş yapabilirsiniz.", "rol": kullanici.rol}


# ---------- PK-45: Düzenli gönüllüler ----------
@router.put("/ben/takip", response_model=KullaniciBilgi, summary="Takip ettiğim bölgeyi seç (boş gönderilirse bırakılır)")
def takip_bolgesi(veri: TakipIstek, kullanici: Kullanici = Depends(mevcut_kullanici), db: Session = Depends(get_db)):
    if veri.lokasyon_id is not None and db.get(Lokasyon, veri.lokasyon_id) is None:
        raise HTTPException(status_code=404, detail="Bölge bulunamadı")
    kullanici.takip_lokasyon_id = veri.lokasyon_id
    db.commit()
    return ben(kullanici, db)


@router.get("/ben/katki", response_model=Katki, summary="Katkılarım: bu ayki doldurma, kontrol ve arıza bildirimleri")
def katkilarim(kullanici: Kullanici = Depends(mevcut_kullanici), db: Session = Depends(get_db)):
    simdi = simdi_utc()
    ay_basi = simdi.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    kayitlar = db.scalars(select(Bildirim).where(Bildirim.kullanici_id == kullanici.id)).all()
    bu_ay = [b for b in kayitlar if b.tarih >= ay_basi]
    doldurma = [b for b in bu_ay if b.tur == "dolduruldu"]

    gunler = {b.tarih.date() for b in kayitlar}
    seri, gun = 0, simdi.date()
    if gun not in gunler:                 # bugün henüz katkı yoksa seri dünden sayılır
        gun -= timedelta(days=1)
    while gun in gunler:
        seri += 1
        gun -= timedelta(days=1)

    return Katki(
        bu_ay_doldurma=len(doldurma),
        bu_ay_mama=sum(1 for b in doldurma if (b.icerik or "mama") == "mama"),
        bu_ay_su=sum(1 for b in doldurma if b.icerik == "su"),
        bu_ay_kontrol=sum(1 for b in bu_ay if b.tur in ("dolu", "bos")),
        bu_ay_ariza=sum(1 for b in bu_ay if b.tur in ("kirik", "kirli")),
        bu_ay_kap=len({b.kap_id for b in bu_ay}),
        toplam_doldurma=sum(1 for b in kayitlar if b.tur == "dolduruldu"),
        son_7_gun=sum(1 for b in kayitlar if b.tarih >= simdi - timedelta(days=7)),
        gun_serisi=seri,
    )
