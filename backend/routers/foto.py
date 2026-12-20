"""PK-25: Arıza bildirimine fotoğraf ekleme ve görüntüleme.

Kurallar
- Fotoğraf yalnızca kırık/kirli bildirimine eklenir.
- Fotoğrafı, bildirimi yapan cihaz bildirimden sonraki 15 dakika içinde ekleyebilir
  (başkası başkasının bildirimine fotoğraf ekleyemesin).
- En fazla 5 MB; yalnızca JPEG, PNG veya WebP.
- Fotoğraf en uzun kenarı 1024 px olacak şekilde küçültülür, JPEG'e çevrilir ve
  EXIF bilgileri (konum dahil) silinir; böylece hem yer kaplamaz hem kişisel veri taşımaz.
- Fotoğrafları yalnızca belediye personeli görebilir (içinde insan yüzü vb. olabilir).
"""
import io
from datetime import timedelta

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from fastapi.responses import Response
from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy import select
from sqlalchemy.orm import Session

from auth import belediye_gerekli
from database import get_db
from durum import ARIZA_TURLERI
from models import Bildirim, Foto, simdi_utc
from routers.kap import cihaz_izi, kap_bul

router = APIRouter(prefix="/api", tags=["fotoğraf"])

EN_BUYUK_BOYUT = 5 * 1024 * 1024   # 5 MB
EN_UZUN_KENAR = 1024               # px
EKLEME_SURESI = timedelta(minutes=15)
IZINLI_TURLER = {"image/jpeg", "image/png", "image/webp"}


def kucult(ham: bytes) -> bytes:
    """Resmi doğrular, döndürmeyi düzeltir, küçültür ve EXIF'siz JPEG olarak döner."""
    try:
        resim = Image.open(io.BytesIO(ham))
        resim.load()
    except (UnidentifiedImageError, OSError):
        raise HTTPException(status_code=400, detail="Dosya geçerli bir resim değil")
    resim = ImageOps.exif_transpose(resim).convert("RGB")   # telefonun yan çektiği fotoğrafı düzelt
    resim.thumbnail((EN_UZUN_KENAR, EN_UZUN_KENAR))
    cikti = io.BytesIO()
    resim.save(cikti, format="JPEG", quality=80, optimize=True)  # EXIF yazılmaz
    return cikti.getvalue()


@router.post("/kap/{kod}/bildirim/{bildirim_id}/foto", status_code=201, summary="Kırık/kirli bildirimine fotoğraf ekle")
async def foto_ekle(
    kod: str,
    bildirim_id: int,
    request: Request,
    foto: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    kap = kap_bul(db, kod)
    bildirim = db.get(Bildirim, bildirim_id)
    if bildirim is None or bildirim.kap_id != kap.id:
        raise HTTPException(status_code=404, detail="Bildirim bulunamadı")
    if bildirim.tur not in ARIZA_TURLERI:
        raise HTTPException(status_code=400, detail="Fotoğraf yalnızca kırık/kirli bildirimine eklenebilir")
    if bildirim.cihaz_izi != cihaz_izi(request):
        raise HTTPException(status_code=403, detail="Bu bildirime fotoğraf ekleyemezsiniz")
    if simdi_utc() - bildirim.tarih > EKLEME_SURESI:
        raise HTTPException(status_code=403, detail="Fotoğraf ekleme süresi doldu")
    if db.scalar(select(Foto.id).where(Foto.bildirim_id == bildirim.id)):
        raise HTTPException(status_code=409, detail="Bu bildirime zaten fotoğraf eklenmiş")
    # PK-43: Aynı kabın aynı açık arızası için tek fotoğraf yeterli (panel kalabalık olmasın)
    ayni_ariza = select(Bildirim.id).where(Bildirim.kap_id == kap.id, Bildirim.tur == bildirim.tur,
                                           Bildirim.durum == "acik")
    if db.scalar(select(Foto.id).where(Foto.bildirim_id.in_(ayni_ariza)).limit(1)):
        raise HTTPException(status_code=409, detail="Bu arıza için zaten bir fotoğraf var; yenisine gerek yok, teşekkürler")
    if foto.content_type not in IZINLI_TURLER:
        raise HTTPException(status_code=400, detail="Yalnızca JPEG, PNG veya WebP yükleyebilirsiniz")

    ham = await foto.read(EN_BUYUK_BOYUT + 1)
    if len(ham) > EN_BUYUK_BOYUT:
        raise HTTPException(status_code=413, detail="Fotoğraf en fazla 5 MB olabilir")

    db.add(Foto(bildirim_id=bildirim.id, icerik=kucult(ham)))
    bildirim.foto_yolu = f"/api/bildirim/{bildirim.id}/foto"
    db.commit()
    return {"mesaj": "Fotoğraf eklendi, teşekkürler!"}


@router.get(
    "/bildirim/{bildirim_id}/foto",
    response_class=Response,
    responses={200: {"content": {"image/jpeg": {}}}},
    dependencies=[Depends(belediye_gerekli)],
    summary="Arıza fotoğrafını görüntüle (yalnızca belediye)",
)
def foto_getir(bildirim_id: int, db: Session = Depends(get_db)):
    foto = db.scalar(select(Foto).where(Foto.bildirim_id == bildirim_id))
    if foto is None:
        raise HTTPException(status_code=404, detail="Fotoğraf bulunamadı")
    return Response(foto.icerik, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=3600"})
