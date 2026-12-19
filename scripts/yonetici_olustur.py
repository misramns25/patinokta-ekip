"""Belediye (yönetici) hesabı oluşturur. Şifre ekranda görünmeden sorulur.

Kullanım (proje kök klasöründen):
    python scripts/yonetici_olustur.py
"""
import getpass
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "backend"))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(KOK / "backend" / ".env")

from sqlalchemy import select  # noqa: E402

from auth import sifre_hashle  # noqa: E402
from database import SessionLocal  # noqa: E402
from models import Kullanici  # noqa: E402

ad = input("Ad Soyad: ").strip()
email = input("E-posta: ").strip().lower()
sifre = getpass.getpass("Şifre (en az 8 karakter): ")
if len(sifre) < 8 or sifre != getpass.getpass("Şifre (tekrar): "):
    sys.exit("Şifre en az 8 karakter olmalı ve iki giriş aynı olmalı.")

with SessionLocal() as db:
    mevcut = db.scalar(select(Kullanici).where(Kullanici.email == email))
    if mevcut:
        mevcut.rol = "belediye"
        mevcut.sifre_hash = sifre_hashle(sifre)
        print(f"{email} belediye rolüne yükseltildi ve şifresi güncellendi.")
    else:
        db.add(Kullanici(ad=ad, email=email, sifre_hash=sifre_hashle(sifre), rol="belediye"))
        print(f"{email} belediye hesabı olarak oluşturuldu.")
    db.commit()
