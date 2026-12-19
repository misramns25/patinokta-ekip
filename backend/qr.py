"""Kap kodundan yazdırılabilir QR etiketi (PNG) üretir."""
import io
import os

import qrcode
from PIL import Image, ImageDraw, ImageFont

def _font(boyut: int):
    for yol in ("DejaVuSans-Bold.ttf", "arialbd.ttf", "Arial Bold.ttf"):
        try:
            return ImageFont.truetype(yol, boyut)
        except OSError:
            continue
    return ImageFont.load_default()


def etiket_png(kod: str, site_url: str | None = None) -> bytes:
    site_url = site_url or os.getenv("SITE_URL") or os.getenv("RENDER_EXTERNAL_URL") or "http://localhost:8000"
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_H, box_size=12, border=2)
    qr.add_data(f"{site_url.rstrip('/')}/kap/{kod}")
    qr_img = qr.make_image(fill_color="black", back_color="white").convert("RGB")

    genislik = qr_img.width
    etiket = Image.new("RGB", (genislik, qr_img.height + 130), "white")
    etiket.paste(qr_img, (0, 0))
    ciz = ImageDraw.Draw(etiket)
    for metin, y, boyut in ((kod, qr_img.height + 10, 44), ("Okut, kabın durumunu bildir", qr_img.height + 70, 26)):
        f = _font(boyut)
        ciz.text(((genislik - ciz.textlength(metin, font=f)) / 2, y), metin, fill="black", font=f)

    tampon = io.BytesIO()
    etiket.save(tampon, format="PNG")
    return tampon.getvalue()
