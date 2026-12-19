from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from baslangic import hazirla
from routers import foto, giris, kap, panel

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"

@asynccontextmanager
async def omur(_app):
    hazirla()   # tablolar, bölgeler, yönetici hesabı
    yield


app = FastAPI(
    lifespan=omur,
    title="PatiKap API",
    description="QR kodlu sokak hayvanı mama ve su kabı takip sistemi",
    version="0.2.0",
)

app.include_router(kap.router)
app.include_router(giris.router)
app.include_router(panel.router)
app.include_router(foto.router)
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


@app.get("/gonullu", include_in_schema=False)
def gonullu_sayfasi():
    """PK-28: Gönüllü kayıt/giriş ve bildirim geçmişi."""
    return FileResponse(FRONTEND / "gonullu.html")


@app.get("/kap/{kod}", include_in_schema=False)
def kap_sayfasi(kod: str):
    """QR kodun açtığı sayfa. Kodu sayfadaki JavaScript adres çubuğundan okur."""
    return FileResponse(FRONTEND / "kap.html")


@app.get("/saglik", tags=["sistem"])
def saglik():
    return {"durum": "calisiyor"}
