"""Her aktif kap için QR etiketi (PNG) üretip qr/ klasörüne kaydeder.
Tek tek indirmek için panelde her kabın yanındaki "QR" bağlantısı da kullanılabilir.

Kullanım (proje kök klasöründen):
    python scripts/qr_uret.py                      # veritabanındaki tüm kaplar
    python scripts/qr_uret.py HB-001 HB-002        # sadece verilen kodlar

Adres SITE_URL ortam değişkeninden (.env) alınır, ör. https://patikap.com
"""
import os
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "backend"))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(KOK / "backend" / ".env")

from qr import etiket_png  # noqa: E402

CIKTI = KOK / "qr"


def kodlari_getir() -> list[str]:
    if len(sys.argv) > 1:
        return [k.upper() for k in sys.argv[1:]]
    from sqlalchemy import select

    from database import SessionLocal
    from models import Kap

    with SessionLocal() as db:
        return list(db.scalars(select(Kap.kod).where(Kap.aktif.is_(True)).order_by(Kap.kod)))


if __name__ == "__main__":
    kodlar = kodlari_getir()
    if not kodlar:
        sys.exit("Kap bulunamadı.")
    CIKTI.mkdir(exist_ok=True)
    for kod in kodlar:
        yol = CIKTI / f"{kod}.png"
        yol.write_bytes(etiket_png(kod))
        print("Üretildi:", yol)
    print(f"{len(kodlar)} etiket, adres: {os.getenv('SITE_URL', 'http://localhost:8000')}/kap/<kod>")
