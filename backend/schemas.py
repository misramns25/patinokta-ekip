from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

BildirimTuru = Literal["bos", "dolu", "kirik", "kirli", "dolduruldu"]
Icerik = Literal["mama", "su"]
DolulukDurumu = Literal["dolu", "bos", "bilinmiyor"]
HaritaDurumu = Literal["dolu", "bos", "bilinmiyor", "ariza", "kritik"]
KapTuru = Literal["mama", "su", "mama_su"]
Hayvan = Literal["kedi", "kopek", "ortak"]


# ---------- Bildirim ----------
class BildirimIstek(BaseModel):
    tur: BildirimTuru
    icerik: Icerik | None = None   # mama+su kabında doluluk bildirimi için zorunlu
    not_metni: str | None = Field(default=None, max_length=500)


class BildirimYanit(BaseModel):
    mesaj: str
    bildirim_id: int | None
    kaydedildi: bool = True     # PK-43: aynı bildirim az önce yapıldıysa yeni kayıt açılmaz


class AcikAriza(BaseModel):
    tur: str
    tarih: datetime


# ---------- Kap ----------
class IcerikYanit(BaseModel):
    icerik: Icerik
    doluluk: DolulukDurumu
    son_guncelleme: datetime | None
    son_doldurulma: datetime | None


class KapYanit(BaseModel):
    """QR sayfasının gösterdiği tek kap."""
    kod: str
    aciklama: str | None
    lokasyon: str
    tur: KapTuru
    hayvan: Hayvan = "ortak"
    sponsor: str | None = None
    doluluk: DolulukDurumu
    son_guncelleme: datetime | None
    son_doldurulma: datetime | None
    icerikler: list[IcerikYanit]
    acik_arizalar: list[AcikAriza]


class KapOzet(BaseModel):
    """Harita ve panel listesindeki kap."""
    kod: str
    aciklama: str | None
    tur: KapTuru
    hayvan: Hayvan = "ortak"
    sponsor: str | None = None
    lokasyon_id: int
    lokasyon: str
    enlem: float | None
    boylam: float | None
    doluluk: DolulukDurumu
    mama: DolulukDurumu | None   # kapta mama yoksa boş (None)
    su: DolulukDurumu | None
    durum: HaritaDurumu
    son_bildirim: datetime | None
    son_doldurulma: datetime | None
    icerikler: list["IcerikYanit"] = []     # PK-40: mama ve su için ayrı son güncelleme / son doldurulma
    ariza_dogrulandi: bool = False          # PK-40: tek kişinin fotoğrafsız bildirimi doğrulanmamış sayılır
    acik_ariza_sayisi: int


class KapEkle(BaseModel):
    lokasyon_id: int
    aciklama: str = Field(min_length=2, max_length=200)
    tur: KapTuru = "mama"
    hayvan: Hayvan = "kedi"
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


class SifreYenileIstek(BaseModel):
    """PK-42: Sıfırlama bağlantısındaki anahtar ve kişinin kendi seçtiği yeni şifre."""
    token: str
    yeni_sifre: str = Field(min_length=8, max_length=128)


class SifirlamaBaglantisi(BaseModel):
    ad: str
    email: str
    baglanti: str
    gecerlilik: str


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
    takip_lokasyon_id: int | None = None     # PK-45


class TakipIstek(BaseModel):
    lokasyon_id: int | None = None           # None: takibi bırak


class Katki(BaseModel):
    """PK-45: Gönüllünün katkı özeti."""
    bu_ay_doldurma: int
    bu_ay_mama: int
    bu_ay_su: int
    bu_ay_kontrol: int        # dolu / boş bildirimi
    bu_ay_ariza: int          # kırık / kirli bildirimi
    bu_ay_kap: int            # bu ay ilgilendiği farklı kap sayısı
    toplam_doldurma: int
    son_7_gun: int
    gun_serisi: int           # üst üste katkı yaptığı gün sayısı (bugün ya da dünden geriye)


class BenimBildirimim(BaseModel):
    kap_kod: str
    kap_aciklama: str | None
    lokasyon: str
    tur: str
    icerik: str | None
    tarih: datetime


# ---------- Panel ----------
class Rapor(BaseModel):
    toplam_kap: int
    dolu: int
    bos: int
    bilinmiyor: int
    mama_bos: int
    su_bos: int
    acik_ariza: int
    kritik: int
    bildirim_24s: int


class BolgeRaporu(BaseModel):
    """PK-36: Belediye paneli için bölge bazında istatistik."""
    bolge: str
    kod_on: str
    kap_sayisi: int
    dolu: int
    bos: int
    bilinmiyor: int
    mama_bos: int
    su_bos: int
    acik_ariza: int
    kritik: int
    bildirim_7g: int
    doldurma_7g: int
    son_bildirim: datetime | None = None


class BolgeDoldurma(BaseModel):
    """PK-41: Bir bölgenin seçilen dönemdeki mama/su doldurma sayıları."""
    bolge: str
    mama: int
    su: int


class GunlukDoldurma(BaseModel):
    gun: str          # YYYY-MM-DD (UTC)
    mama: int
    su: int


class DoldurmaIstatistigi(BaseModel):
    gun_sayisi: int
    bolgeler: list[BolgeDoldurma]
    gunluk: list[GunlukDoldurma]


class PersonelIstek(BaseModel):
    """PK-39: Kayıtlı bir gönüllüye belediye yetkisi ver ya da geri al."""
    email: EmailStr
    rol: Literal["belediye", "gonullu"] = "belediye"


class PersonelKaydi(BaseModel):
    ad: str
    email: str
    rol: str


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
    bildiren_sayisi: int = 1          # PK-43: aynı kap ve arıza için kaç farklı kişi bildirdi
    foto_idler: list[int] = []        # PK-43: fotoğraflı bildirimler (en fazla 1)


# PK-49: Bağış
class BagisIstek(BaseModel):
    ad: str = Field(min_length=2, max_length=100)
    iletisim: str = Field(min_length=5, max_length=150, description="E-posta veya telefon")
    tur: Literal["mama", "kap", "para", "veteriner"] = Field(description="mama (kg), kap (adet), para (TL) veya veteriner masrafı (TL)")
    miktar: int = Field(gt=0, le=100000)
    lokasyon_id: int | None = Field(default=None, description="Boş bırakılırsa en çok ihtiyaç olan bölge")
    notu: str | None = Field(default=None, max_length=300)


class BagisYanit(BaseModel):
    bagis_id: int
    mesaj: str


class BagisOzeti(BaseModel):
    mama_kg: int
    kap_adet: int
    para_tl: int
    veteriner_tl: int = 0
    bagisci_sayisi: int
    bekleyen: int


class BagisKaydi(BaseModel):
    id: int
    ad: str
    iletisim: str
    tur: str
    miktar: int
    bolge: str | None
    notu: str | None
    durum: str
    tarih: datetime


class BagisDurumIstek(BaseModel):
    durum: Literal["bekliyor", "teslim_alindi", "iptal"]


# PK-52: Veteriner ve yardımlaşma ağı
SAAT_DESENI = r"^([01]\d|2[0-3]):[0-5]\d$"


class VeterinerIstek(BaseModel):
    ad: str = Field(min_length=2, max_length=100)
    klinik: str | None = Field(default=None, max_length=120)
    telefon: str | None = Field(default=None, max_length=25, pattern=r"^[0-9 +()\-]{7,25}$")
    lokasyon_id: int | None = None
    adres: str | None = Field(default=None, max_length=200)
    acilis: str = Field(default="09:00", pattern=SAAT_DESENI)
    kapanis: str = Field(default="18:00", pattern=SAAT_DESENI)
    yirmi_dort_saat: bool = False
    aktif: bool = True
    herkese_acik: bool = False   # PK-59: telefon girişsiz ziyaretçilere de görünsün
    email: EmailStr | None = Field(default=None, description="PK-67: veteriner bu e-postayla hesap açınca kayda bağlanır")


class VeterinerKaydi(BaseModel):
    id: int
    ad: str
    klinik: str | None
    telefon: str | None = Field(description="Yalnızca giriş yapmış kullanıcılara gösterilir")
    bolge: str | None
    lokasyon_id: int | None
    adres: str | None
    acilis: str
    kapanis: str
    yirmi_dort_saat: bool
    aktif: bool
    su_an_acik: bool
    basvuru: bool = False
    herkese_acik: bool = False
    musait: bool = True
    hesap_bagli: bool = False       # PK-67: veterinerin kendi hesabı var mı
    email: str | None = None        # yalnızca belediye ve veterinerin kendisi görür
    teslim_toplam: int = 0          # PK-59: bu veterinere ulaştırılan hayvan sayısı
    teslim_30g: int = 0
    son_teslim: datetime | None = None   # PK-57: kendi başvurdu, henüz onaylanmadı


class YardimIstek(BaseModel):
    aciklama: str = Field(min_length=5, max_length=300)
    aciliyet: Literal["acil", "normal"] = "normal"
    lokasyon_id: int | None = None
    enlem: float | None = Field(default=None, ge=-90, le=90)
    boylam: float | None = Field(default=None, ge=-180, le=180)
    iletisim: str | None = Field(default=None, max_length=150)


class UstlenIstek(BaseModel):
    veteriner_id: int | None = None


class YardimKaydi(BaseModel):
    id: int
    aciklama: str
    aciliyet: str
    bolge: str | None
    enlem: float | None
    boylam: float | None
    iletisim: str | None = Field(description="Yalnızca üstlenen gönüllü ve belediye görür")
    durum: str
    ustlenen: str | None
    benim: bool = False
    veteriner: str | None
    tarih: datetime
    bildiren_sayisi: int = 1
    yeni: bool = True   # PK-58: False ise aynı hayvan için açık bir çağrı zaten vardı, ona eklendi


# PK-54: Söz verilen bağışlar için fire payı düşülmüş tahmin
class BagisTahmini(BaseModel):
    tur: str
    birim: str
    bekleyen_soz: int = Field(description="Henüz teslim alınmamış söz sayısı")
    soz_toplami: int = Field(description="Bekleyen sözlerin toplam miktarı")
    gerceklesme_orani: float = Field(description="Geçmişe göre teslim olasılığı (0–1), az veride başlangıç varsayımına yakın")
    gecmis_teslim: int
    gecmis_iptal: int
    beklenen: int = Field(description="Fire payı düşülmüş tahmini miktar")
    alt: int = Field(description="%80 aralığın alt sınırı")
    ust: int = Field(description="%80 aralığın üst sınırı")


# PK-56: Kabın kimin için olduğu (kedi / köpek / ortak)
class HayvanIstek(BaseModel):
    hayvan: Hayvan


# PK-57: Gönüllü veteriner başvurusu (belediye onaylayınca listede görünür)
class VeterinerBasvuru(BaseModel):
    ad: str = Field(min_length=2, max_length=100)
    klinik: str | None = Field(default=None, max_length=120)
    telefon: str = Field(max_length=25, pattern=r"^[0-9 +()\-]{7,25}$")
    lokasyon_id: int | None = None
    adres: str | None = Field(default=None, max_length=200)
    acilis: str = Field(default="09:00", pattern=SAAT_DESENI)
    kapanis: str = Field(default="18:00", pattern=SAAT_DESENI)
    yirmi_dort_saat: bool = False
    herkese_acik: bool = Field(default=False, description="Telefon QR okutan herkese de gösterilsin")
    izin: bool = Field(description="Telefonun giriş yapmış gönüllülerle paylaşılmasına izin")


# PK-58: Çağrı kayıt geçmişi
class YardimOlayKaydi(BaseModel):
    olay: str
    kim: str | None
    veteriner: str | None
    tarih: datetime


# PK-59: Veterinerin tedavi geçmişi ve çağrının herkese açık durumu
class TedaviKaydi(BaseModel):
    tarih: datetime
    bolge: str | None
    aciklama: str


class CagriDurumu(BaseModel):
    id: int
    durum: str
    aciliyet: str
    bildiren_sayisi: int
    veteriner: str | None
    tarih: datetime
    guncelleme: datetime


class TamamlaIstek(BaseModel):
    veteriner_id: int | None = None


# PK-61: Kap sponsoru
class SponsorIstek(BaseModel):
    sponsor: str | None = Field(default=None, max_length=80, description="Boş gönderilirse sponsor kaldırılır")


# PK-60: Etki raporu
class EtkiBolge(BaseModel):
    bolge: str
    kap: int
    doldurma: int
    veterinere_ulasan: int


class Sponsor(BaseModel):
    ad: str
    kap_sayisi: int


class Etki(BaseModel):
    gun: int
    doldurma: int
    kontrol: int
    ariza_cozulen: int
    veterinere_ulasan: int
    acik_cagri: int
    aktif_gonullu: int
    anonim_katilimci: int = Field(description="Giriş yapmadan QR ile bildirim yapan farklı cihaz sayısı")
    aktif_kap: int
    gonullu_veteriner: int
    bagis_mama_kg: int
    bagis_kap: int
    bagis_destek_tl: int
    bagis_veteriner_tl: int
    bolgeler: list[EtkiBolge]
    sponsorlar: list[Sponsor]


# PK-67: Veterinerin kendi hesabı
class VeterinerHesapIstek(BaseModel):
    ad: str = Field(min_length=2, max_length=100)
    email: EmailStr
    sifre: str = Field(min_length=8, max_length=128)
    telefon: str | None = Field(default=None, max_length=25, pattern=r"^[0-9 +()\-]{7,25}$")
    klinik: str | None = Field(default=None, max_length=120)
    lokasyon_id: int | None = None
    adres: str | None = Field(default=None, max_length=200)
    acilis: str = Field(default="09:00", pattern=SAAT_DESENI)
    kapanis: str = Field(default="18:00", pattern=SAAT_DESENI)
    yirmi_dort_saat: bool = False
    herkese_acik: bool = False
    izin: bool = False


class VeterinerProfil(BaseModel):
    klinik: str | None = Field(default=None, max_length=120)
    telefon: str = Field(max_length=25, pattern=r"^[0-9 +()\-]{7,25}$")
    lokasyon_id: int | None = None
    adres: str | None = Field(default=None, max_length=200)
    acilis: str = Field(default="09:00", pattern=SAAT_DESENI)
    kapanis: str = Field(default="18:00", pattern=SAAT_DESENI)
    yirmi_dort_saat: bool = False
    herkese_acik: bool = False
    musait: bool = True
