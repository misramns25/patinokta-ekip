from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

BildirimTuru = Literal["bos", "dolu", "kirik", "kirli", "dolduruldu"]
DolulukDurumu = Literal["dolu", "bos", "bilinmiyor"]
HaritaDurumu = Literal["dolu", "bos", "bilinmiyor", "ariza", "kritik"]
KapTuru = Literal["mama", "su", "mama_su"]


# ---------- Bildirim ----------
class BildirimIstek(BaseModel):
    tur: BildirimTuru
    not_metni: str | None = Field(default=None, max_length=500)


class BildirimYanit(BaseModel):
    mesaj: str
    bildirim_id: int


class AcikAriza(BaseModel):
    tur: str
    tarih: datetime


# ---------- Kap ----------
class KapYanit(BaseModel):
    """QR sayfasının gösterdiği tek kap."""
    kod: str
    aciklama: str | None
    lokasyon: str
    tur: KapTuru
    doluluk: DolulukDurumu
    son_guncelleme: datetime | None
    son_doldurulma: datetime | None
    acik_arizalar: list[AcikAriza]


class KapOzet(BaseModel):
    """Harita ve panel listesindeki kap."""
    kod: str
    aciklama: str | None
    tur: KapTuru
    lokasyon_id: int
    lokasyon: str
    enlem: float | None
    boylam: float | None
    doluluk: DolulukDurumu
    durum: HaritaDurumu
    son_bildirim: datetime | None
    son_doldurulma: datetime | None
    acik_ariza_sayisi: int


class KapEkle(BaseModel):
    lokasyon_id: int
    aciklama: str = Field(min_length=2, max_length=200)
    tur: KapTuru = "mama"
    enlem: float = Field(ge=-90, le=90)
    boylam: float = Field(ge=-180, le=180)


class LokasyonYanit(BaseModel):
    id: int
    ad: str
    kod_on: str
    enlem: float | None
    boylam: float | None


# ---------- Giriş ----------
class KayitIstek(BaseModel):
    ad: str = Field(min_length=2, max_length=100)
    email: EmailStr
    sifre: str = Field(min_length=8, max_length=128)


class GirisIstek(BaseModel):
    email: EmailStr
    sifre: str


class GirisYanit(BaseModel):
    access_token: str
    token_type: str = "bearer"
    ad: str
    rol: str


class KullaniciBilgi(BaseModel):
    ad: str
    email: str
    rol: str
    bildirim_sayisi: int


class BenimBildirimim(BaseModel):
    kap_kod: str
    kap_aciklama: str | None
    lokasyon: str
    tur: str
    tarih: datetime


# ---------- Panel ----------
class Rapor(BaseModel):
    toplam_kap: int
    dolu: int
    bos: int
    bilinmiyor: int
    acik_ariza: int
    kritik: int
    bildirim_24s: int


class ArizaKaydi(BaseModel):
    id: int
    kap_kod: str
    kap_aciklama: str | None
    lokasyon: str
    tur: str
    not_metni: str | None
    tarih: datetime
    oncelikli: bool
    foto_var: bool = False
