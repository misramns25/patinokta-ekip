"""Gönüllü kaydı ve giriş. Belediye hesabı buradan açılamaz;
scripts/yonetici_olustur.py ile oluşturulur."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from auth import mevcut_kullanici, sifirlama_tokeni_coz, sifre_dogrula, sifre_hashle, token_uret
from database import get_db
from models import Bildirim, Kullanici
from schemas import BenimBildirimim, GirisIstek, GirisYanit, KayitIstek, KullaniciBilgi, SifreYenileIstek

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
    return KullaniciBilgi(ad=kullanici.ad, email=kullanici.email, rol=kullanici.rol, bildirim_sayisi=sayi)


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
