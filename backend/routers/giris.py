"""Gönüllü kaydı ve giriş. Belediye hesabı buradan açılamaz;
scripts/yonetici_olustur.py ile oluşturulur."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from auth import sifre_dogrula, sifre_hashle, token_uret
from database import get_db
from models import Kullanici
from schemas import GirisIstek, GirisYanit, KayitIstek

router = APIRouter(prefix="/api/auth", tags=["giriş"])


@router.post("/kayit", response_model=GirisYanit, status_code=201)
def kayit(veri: KayitIstek, db: Session = Depends(get_db)):
    email = veri.email.lower()
    if db.scalar(select(Kullanici.id).where(Kullanici.email == email)):
        raise HTTPException(status_code=409, detail="Bu e-posta ile kayıtlı bir hesap var")
    kullanici = Kullanici(ad=veri.ad, email=email, sifre_hash=sifre_hashle(veri.sifre), rol="gonullu")
    db.add(kullanici)
    db.commit()
    db.refresh(kullanici)
    return GirisYanit(access_token=token_uret(kullanici), ad=kullanici.ad, rol=kullanici.rol)


@router.post("/giris", response_model=GirisYanit)
def giris(veri: GirisIstek, db: Session = Depends(get_db)):
    kullanici = db.scalar(select(Kullanici).where(Kullanici.email == veri.email.lower()))
    if kullanici is None or not sifre_dogrula(veri.sifre, kullanici.sifre_hash):
        raise HTTPException(status_code=401, detail="E-posta veya şifre hatalı")
    return GirisYanit(access_token=token_uret(kullanici), ad=kullanici.ad, rol=kullanici.rol)
