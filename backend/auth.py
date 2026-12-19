"""Şifre saklama ve JWT ile giriş.

Şifreler PBKDF2-SHA256 (600.000 tur, rastgele tuz) ile saklanır; düz şifre
hiçbir yerde tutulmaz.
"""
import hashlib
import hmac
import os
import secrets
from datetime import timedelta

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from database import get_db
from models import Kullanici, simdi_utc

JWT_SECRET = os.getenv("JWT_SECRET") or secrets.token_urlsafe(32)  # .env'de yoksa her açılışta yenilenir
JWT_ALGORITMA = "HS256"
TOKEN_SURESI = timedelta(hours=8)
TUR_SAYISI = 600_000

_bearer = HTTPBearer(auto_error=False)


def sifre_hashle(sifre: str) -> str:
    tuz = secrets.token_hex(16)
    ozet = hashlib.pbkdf2_hmac("sha256", sifre.encode(), bytes.fromhex(tuz), TUR_SAYISI).hex()
    return f"pbkdf2${TUR_SAYISI}${tuz}${ozet}"


def sifre_dogrula(sifre: str, kayitli: str) -> bool:
    try:
        _, tur, tuz, ozet = kayitli.split("$")
        yeni = hashlib.pbkdf2_hmac("sha256", sifre.encode(), bytes.fromhex(tuz), int(tur)).hex()
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(yeni, ozet)


def token_uret(kullanici: Kullanici) -> str:
    veri = {"sub": str(kullanici.id), "rol": kullanici.rol, "exp": simdi_utc() + TOKEN_SURESI}
    return jwt.encode(veri, JWT_SECRET, algorithm=JWT_ALGORITMA)


def mevcut_kullanici(
    kimlik: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> Kullanici:
    if kimlik is None:
        raise HTTPException(status_code=401, detail="Giriş yapmanız gerekiyor")
    try:
        veri = jwt.decode(kimlik.credentials, JWT_SECRET, algorithms=[JWT_ALGORITMA])
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Oturum süresi dolmuş, tekrar giriş yapın")
    kullanici = db.get(Kullanici, int(veri["sub"]))
    if kullanici is None:
        raise HTTPException(status_code=401, detail="Kullanıcı bulunamadı")
    return kullanici


def istege_bagli_kullanici(
    kimlik: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> Kullanici | None:
    """Token varsa ve geçerliyse kullanıcıyı, yoksa None döner (PK-26).
    Anonim bildirim yine çalışsın diye hata vermez."""
    if kimlik is None:
        return None
    try:
        veri = jwt.decode(kimlik.credentials, JWT_SECRET, algorithms=[JWT_ALGORITMA])
    except jwt.PyJWTError:
        return None
    return db.get(Kullanici, int(veri["sub"]))


def belediye_gerekli(kullanici: Kullanici = Depends(mevcut_kullanici)) -> Kullanici:
    if kullanici.rol != "belediye":
        raise HTTPException(status_code=403, detail="Bu işlem yalnızca belediye personeline açık")
    return kullanici
