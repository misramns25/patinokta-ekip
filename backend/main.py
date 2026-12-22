from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from baslangic import hazirla
from routers import foto, giris, kap, panel, bagis, veteriner, veteriner_hesap, etki

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"

@asynccontextmanager
async def omur(_app):
    hazirla()   # tablolar, bölgeler, yönetici hesabı
    yield


API_ACIKLAMA = """
QR kodlu sokak hayvanı **mama ve su kabı** takip sistemi. Sitedeki bütün sayfalar
(QR sayfası, harita, gönüllü sayfası, belediye paneli) veriyi bu API'den alır.

## Kim neyi kullanabilir?

| Grup | Kim kullanır | Giriş gerekir mi? |
|---|---|---|
| **herkese açık** | QR'ı okutan herkes, harita | Hayır |
| **giriş** | Gönüllüler (kayıt, giriş, kendi geçmişi) | Kayıt ve giriş hariç evet |
| **belediye paneli** | Yalnızca belediye personeli | Evet, belediye hesabı |
| **fotoğraf** | Yükleme herkese açık, görüntüleme yalnızca belediye | Görüntülemede evet |

## Giriş nasıl yapılır?

1. `POST /api/auth/giris` ile e-posta ve şifre gönder; yanıtta `access_token` gelir.
2. Sonraki isteklerde başlığa ekle: `Authorization: Bearer <access_token>` (8 saat geçerli).
3. Bu sayfada denemek için sağ üstteki **Authorize** düğmesine token'ı yapıştır.

## Bildirim örneği

```
POST /api/kap/HB-003/bildirim
{"tur": "bos", "icerik": "su"}
```

- `tur`: `dolu`, `bos`, `dolduruldu`, `kirik`, `kirli`
- `icerik`: `mama` veya `su`. Mama+su kabında doluluk bildirimlerinde zorunlu, kırık/kirli için gönderilmez.

## Kurallar ve hata kodları

| Kod | Anlamı |
|---|---|
| 201 | Bildirim kaydedildi |
| 400 / 422 | Eksik ya da hatalı bilgi (örneğin mama+su kabında `icerik` seçilmemiş) |
| 401 | Giriş yapılmamış ya da token süresi dolmuş |
| 403 | Bu işlem için yetki yok (örneğin gönüllü panel verisini istedi) |
| 404 | Kap bulunamadı |
| 409 | Aynı kişi aynı açık arızayı tekrar bildirdi ya da arızanın zaten fotoğrafı var |
| 429 | Aynı kişi aynı kabın aynı içeriği için 10 dakika içinde tekrar bildirdi |

Eskime kuralı: 24 saatten eski "dolu" bilgisi "bilinmiyor" sayılır; 48 saattir bildirim
gelmeyen kap "kritik" olur.

Tekrar kuralı: aynı içerik için aynı doluluk durumu 30 dakika içinde ikinci kez kaydedilmez,
2 kişiyle doğrulanmış arızaya yeni kayıt açılmaz. Bu durumlarda yanıt `"kaydedildi": false` olur.
"""

ETIKETLER = [
    {"name": "herkese açık", "description": "Giriş gerekmez. QR sayfası ve harita bu uçları kullanır."},
    {"name": "giriş", "description": "Gönüllü kaydı ve giriş. Girişte dönen token diğer isteklerde kullanılır."},
    {"name": "belediye paneli", "description": "Yalnızca belediye hesabıyla. Rapor, bölge istatistikleri, arızalar, kap ekleme/kaldırma."},
    {"name": "fotoğraf", "description": "Kırık/kirli bildirimine fotoğraf ekleme ve belediyenin görüntülemesi."},
    {"name": "bağış", "description": "Bağış sözü bırakma ve toplamlar. Site para tahsil etmez; belediye teslim alınca işaretler."},
    {"name": "veteriner ve yardım", "description": "Gönüllü veteriner ağı ve hasta/yaralı hayvan için yardım çağrıları. Telefonlar yalnızca giriş yapmış kullanıcılara görünür."},
    {"name": "etki ve şeffaflık", "description": "Herkese açık etki raporu (toplam sayılar, kişisel bilgi yok) ve belediye için veri yedeği."},
    {"name": "sistem", "description": "Sunucunun ayakta olup olmadığını kontrol eder."},
]

app = FastAPI(
    lifespan=omur,
    title="PatiKap API",
    description=API_ACIKLAMA,
    version="1.0.0",
    openapi_tags=ETIKETLER,
    docs_url="/docs",
    redoc_url="/api-belgesi",
)

app.include_router(kap.router)
app.include_router(giris.router)
app.include_router(panel.router)
app.include_router(foto.router)
app.include_router(bagis.router)
app.include_router(veteriner.router)
app.include_router(veteriner_hesap.router)
app.include_router(etki.router)
app.mount("/static", StaticFiles(directory=FRONTEND), name="static")


@app.get("/", include_in_schema=False)
def ana_sayfa():
    """PK-27: Tanıtım sayfası."""
    return FileResponse(FRONTEND / "index.html")


@app.get("/harita", include_in_schema=False)
def harita_sayfasi():
    return FileResponse(FRONTEND / "harita.html")


@app.get("/panel", include_in_schema=False)
def panel_sayfasi():
    return FileResponse(FRONTEND / "panel.html")


@app.get("/sifre-yenile", include_in_schema=False)
def sifre_yenile_sayfasi():
    """PK-42: Sıfırlama bağlantısının açtığı sayfa."""
    return FileResponse(FRONTEND / "sifre-yenile.html")


@app.get("/bagis", include_in_schema=False)
def bagis_sayfasi():
    """PK-49: Bağış sayfası."""
    return FileResponse(FRONTEND / "bagis.html")


@app.get("/veteriner", include_in_schema=False)
def veteriner_sayfasi():
    """PK-52: Veteriner ve yardımlaşma ağı sayfası."""
    return FileResponse(FRONTEND / "veteriner.html")


@app.get("/veteriner-ol", include_in_schema=False)
def veteriner_ol_sayfasi():
    """PK-57: Gönüllü veterinerlerin başvuru sayfası."""
    return FileResponse(FRONTEND / "veteriner-ol.html")


@app.get("/etki", include_in_schema=False)
def etki_sayfasi():
    """PK-60: Şeffaflık / etki sayfası."""
    return FileResponse(FRONTEND / "etki.html")


@app.get("/kvkk", include_in_schema=False)
def kvkk_sayfasi():
    """PK-63: KVKK aydınlatma metni."""
    return FileResponse(FRONTEND / "kvkk.html")


@app.get("/manifest.webmanifest", include_in_schema=False)
def manifest():
    """PK-64: Telefona yüklenebilir site (PWA) tanımı."""
    return FileResponse(FRONTEND / "manifest.webmanifest", media_type="application/manifest+json")


@app.get("/sw.js", include_in_schema=False)
def service_worker():
    """PK-64: Service worker kök adresten sunulur ki tüm sayfaları kapsasın."""
    return FileResponse(FRONTEND / "js" / "sw.js", media_type="application/javascript",
                        headers={"Cache-Control": "no-cache"})


@app.get("/gonullu", include_in_schema=False)
def gonullu_sayfasi():
    """PK-28: Gönüllü kayıt/giriş ve bildirim geçmişi."""
    return FileResponse(FRONTEND / "gonullu.html")


@app.get("/kap/{kod}", include_in_schema=False)
def kap_sayfasi(kod: str):
    """QR kodun açtığı sayfa. Kodu sayfadaki JavaScript adres çubuğundan okur."""
    return FileResponse(FRONTEND / "kap.html")


@app.get("/saglik", tags=["sistem"], summary="Sunucu çalışıyor mu?")
def saglik():
    return {"durum": "calisiyor"}
