from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, LargeBinary, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


def simdi_utc() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Lokasyon(Base):
    __tablename__ = "lokasyon"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ad: Mapped[str] = mapped_column(String(100))
    kod_on: Mapped[str] = mapped_column(String(5), unique=True)  # ör. HB
    enlem: Mapped[float | None] = mapped_column(Numeric(9, 6, asdecimal=False))
    boylam: Mapped[float | None] = mapped_column(Numeric(9, 6, asdecimal=False))

    kaplar: Mapped[list["Kap"]] = relationship(back_populates="lokasyon")


class Kap(Base):
    __tablename__ = "kap"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kod: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    lokasyon_id: Mapped[int] = mapped_column(ForeignKey("lokasyon.id"))
    aciklama: Mapped[str | None] = mapped_column(String(200))
    tur: Mapped[str] = mapped_column(String(10), default="mama")  # mama | su | mama_su
    # PK-56: kedi maması köpeğe, köpek maması kediye uygun değil; kap kimin için?
    hayvan: Mapped[str] = mapped_column(String(6), default="kedi")  # kedi | kopek | ortak
    # PK-61: kabı destekleyen kurum/kişi (QR sayfasında ve etki sayfasında görünür)
    sponsor: Mapped[str | None] = mapped_column(String(80), nullable=True)
    enlem: Mapped[float | None] = mapped_column(Numeric(9, 6, asdecimal=False))
    boylam: Mapped[float | None] = mapped_column(Numeric(9, 6, asdecimal=False))
    aktif: Mapped[bool] = mapped_column(Boolean, default=True)

    lokasyon: Mapped[Lokasyon] = relationship(back_populates="kaplar")
    bildirimler: Mapped[list["Bildirim"]] = relationship(back_populates="kap")


class Kullanici(Base):
    __tablename__ = "kullanici"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ad: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(150), unique=True)
    sifre_hash: Mapped[str] = mapped_column(String(255))
    rol: Mapped[str] = mapped_column(String(20))  # gonullu | belediye | veteriner
    # PK-45: Gönüllünün takip ettiği bölge (girişte önce bu bölge gösterilir)
    takip_lokasyon_id: Mapped[int | None] = mapped_column(ForeignKey("lokasyon.id"), nullable=True)


class Bildirim(Base):
    __tablename__ = "bildirim"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kap_id: Mapped[int] = mapped_column(ForeignKey("kap.id"))
    kullanici_id: Mapped[int | None] = mapped_column(ForeignKey("kullanici.id"))
    tur: Mapped[str] = mapped_column(String(20))  # bos | dolu | kirik | kirli | dolduruldu
    icerik: Mapped[str | None] = mapped_column(String(5))  # mama | su (doluluk bildirimlerinde)
    not_metni: Mapped[str | None] = mapped_column(Text)
    foto_yolu: Mapped[str | None] = mapped_column(String(255))
    cihaz_izi: Mapped[str | None] = mapped_column(String(64))
    durum: Mapped[str] = mapped_column(String(20), default="acik")  # acik | cozuldu
    tarih: Mapped[datetime] = mapped_column(DateTime, default=simdi_utc, server_default=func.now())

    kap: Mapped[Kap] = relationship(back_populates="bildirimler")


class Foto(Base):
    """Arıza bildirimine eklenen fotoğraf. Render'ın dosya sistemi kalıcı olmadığı için
    küçültülmüş JPEG olarak veritabanında saklanır."""
    __tablename__ = "foto"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bildirim_id: Mapped[int] = mapped_column(ForeignKey("bildirim.id"), unique=True)
    icerik: Mapped[bytes] = mapped_column(LargeBinary)
    tarih: Mapped[datetime] = mapped_column(DateTime, default=simdi_utc)


class Bagis(Base):
    """PK-49: Bağış sözü. Site para almaz; bağışçı sözünü bırakır, belediye teslim alınca işaretler."""
    __tablename__ = "bagis"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ad: Mapped[str] = mapped_column(String(100))
    iletisim: Mapped[str] = mapped_column(String(150))            # e-posta veya telefon
    tur: Mapped[str] = mapped_column(String(10))                  # mama | kap | para | veteriner
    miktar: Mapped[int] = mapped_column(Integer)                  # kg | adet | TL
    lokasyon_id: Mapped[int | None] = mapped_column(ForeignKey("lokasyon.id"), nullable=True)
    notu: Mapped[str | None] = mapped_column(String(300))
    durum: Mapped[str] = mapped_column(String(15), default="bekliyor")  # bekliyor | teslim_alindi | iptal
    tarih: Mapped[datetime] = mapped_column(DateTime, default=simdi_utc)
    cihaz_izi: Mapped[str] = mapped_column(String(64))


class Veteriner(Base):
    """PK-52: Yardımlaşma ağındaki gönüllü veteriner (belediye panelden ekler)."""
    __tablename__ = "veteriner"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ad: Mapped[str] = mapped_column(String(100))
    klinik: Mapped[str | None] = mapped_column(String(120))
    telefon: Mapped[str | None] = mapped_column(String(25))
    lokasyon_id: Mapped[int | None] = mapped_column(ForeignKey("lokasyon.id"), nullable=True)
    adres: Mapped[str | None] = mapped_column(String(200))
    acilis: Mapped[str] = mapped_column(String(5), default="09:00")   # SS:DD, Türkiye saati
    kapanis: Mapped[str] = mapped_column(String(5), default="18:00")  # gece yarısını geçebilir (ör. 20:00–02:00)
    yirmi_dort_saat: Mapped[bool] = mapped_column(Boolean, default=False)
    aktif: Mapped[bool] = mapped_column(Boolean, default=True)
    # PK-59: telefon QR okutan herkese gösterilsin mi (veterinerin ayrı izni)
    herkese_acik: Mapped[bool] = mapped_column(Boolean, default=False)
    # PK-57: kendi başvurusuyla gelen kayıtlar (belediye onaylayana kadar aktif=False)
    basvuru_tarihi: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    basvuru_izi: Mapped[str | None] = mapped_column(String(64), nullable=True)
    # PK-67: veterinerin kendi hesabı. Belediye e-postayı yazar; veteriner o e-postayla hesap açınca bağlanır.
    email: Mapped[str | None] = mapped_column(String(150), nullable=True)
    kullanici_id: Mapped[int | None] = mapped_column(ForeignKey("kullanici.id"), nullable=True, unique=True)
    # Veteriner kendisi "şu an hizmet veremiyorum" diyebilir (belediye onayı olan `aktif`ten ayrı)
    musait: Mapped[bool] = mapped_column(Boolean, default=True)


class YardimCagrisi(Base):
    """PK-52: Hasta/yaralı hayvan için yardım çağrısı; bir gönüllü üstlenip veterinere götürür."""
    __tablename__ = "yardim_cagrisi"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    aciklama: Mapped[str] = mapped_column(String(300))
    aciliyet: Mapped[str] = mapped_column(String(10), default="normal")   # acil | normal
    lokasyon_id: Mapped[int | None] = mapped_column(ForeignKey("lokasyon.id"), nullable=True)
    enlem: Mapped[float | None] = mapped_column(Numeric(9, 6, asdecimal=False))
    boylam: Mapped[float | None] = mapped_column(Numeric(9, 6, asdecimal=False))
    iletisim: Mapped[str | None] = mapped_column(String(150))
    durum: Mapped[str] = mapped_column(String(15), default="acik")   # acik | ustlenildi | tamamlandi | iptal
    ustlenen_id: Mapped[int | None] = mapped_column(ForeignKey("kullanici.id"), nullable=True)
    veteriner_id: Mapped[int | None] = mapped_column(ForeignKey("veteriner.id"), nullable=True)
    tarih: Mapped[datetime] = mapped_column(DateTime, default=simdi_utc)
    guncelleme: Mapped[datetime] = mapped_column(DateTime, default=simdi_utc)
    cihaz_izi: Mapped[str] = mapped_column(String(64))
    # PK-58: aynı hayvan için gelen tekrar bildirimler yeni çağrı açmaz, sayacı artırır
    bildiren_sayisi: Mapped[int] = mapped_column(Integer, default=1)


class YardimOlay(Base):
    """PK-58: Çağrının kayıt geçmişi (kim, ne zaman, ne yaptı). Silinmez, yalnızca eklenir."""
    __tablename__ = "yardim_olay"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cagri_id: Mapped[int] = mapped_column(ForeignKey("yardim_cagrisi.id"), index=True)
    olay: Mapped[str] = mapped_column(String(20))   # acildi | tekrar_bildirildi | ustlenildi | birakildi | tamamlandi | iptal
    kullanici_id: Mapped[int | None] = mapped_column(ForeignKey("kullanici.id"), nullable=True)
    veteriner_id: Mapped[int | None] = mapped_column(ForeignKey("veteriner.id"), nullable=True)
    tarih: Mapped[datetime] = mapped_column(DateTime, default=simdi_utc)
