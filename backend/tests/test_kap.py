"""PatiKap API testleri. Çalıştırma: backend klasöründe `pytest -v`

Testler geçici bir SQLite veritabanı kullanır, PostgreSQL gerekmez.
"""
import os
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["DATABASE_URL"] = "sqlite:///./test_patikap.db"

import pytest  # noqa: E402
from sqlalchemy import func, select, update  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from auth import sifre_hashle  # noqa: E402
from database import Base, SessionLocal, engine  # noqa: E402
from main import app  # noqa: E402
from models import Bildirim, Kap, Kullanici, Lokasyon, simdi_utc  # noqa: E402

TEST_SIFRESI = "deneme-sifre-123"


@pytest.fixture(autouse=True)
def temiz_veritabani():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        db.add(Lokasyon(id=1, ad="Buca – Hasanağa Bahçesi", kod_on="HB", enlem=38.3825, boylam=27.1833))
        db.add(Lokasyon(id=2, ad="Alsancak – Gar çevresi", kod_on="AL", enlem=38.4361, boylam=27.1458))
        db.add(Kap(id=1, kod="HB-001", lokasyon_id=1, aciklama="Giriş", tur="mama", enlem=38.3827, boylam=27.1830))
        db.add(Kap(id=2, kod="HB-002", lokasyon_id=1, aciklama="Havuz kenarı", tur="su", enlem=38.3822, boylam=27.1838))
        db.add(Kullanici(ad="Belediye", email="belediye@test.com", sifre_hash=sifre_hashle(TEST_SIFRESI), rol="belediye"))
        db.commit()
    yield


def istemci(ip: str = "1.1.1.1") -> TestClient:
    return TestClient(app, headers={"x-forwarded-for": ip})


def bildir(kod: str, tur: str, ip: str):
    return istemci(ip).post(f"/api/kap/{kod}/bildirim", json={"tur": tur})


def belediye_basligi() -> dict:
    r = istemci().post("/api/auth/giris", json={"email": "belediye@test.com", "sifre": TEST_SIFRESI})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def gonullu_basligi() -> dict:
    r = istemci().post("/api/auth/kayit", json={"ad": "Gönüllü", "email": "gonullu@test.com", "sifre": "gonullu-123"})
    assert r.status_code == 201
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


# ---------- QR sayfası ve bildirim ----------
def test_kap_getir_ilk_durum_bilinmiyor():
    veri = istemci().get("/api/kap/HB-001").json()
    assert veri["kod"] == "HB-001"
    assert veri["tur"] == "mama"
    assert veri["doluluk"] == "bilinmiyor"


def test_olmayan_kap_404():
    assert istemci().get("/api/kap/YOK-999").status_code == 404
    assert bildir("YOK-999", "bos", "1.1.1.1").status_code == 404


def test_kucuk_harf_kod_calisir():
    assert istemci().get("/api/kap/hb-001").status_code == 200


def test_bos_bildirimi_durumu_degistirir():
    assert bildir("HB-001", "bos", "1.1.1.1").status_code == 201
    assert istemci().get("/api/kap/HB-001").json()["doluluk"] == "bos"


def test_ayni_cihaz_10_dakikada_tekrar_bildiremez():
    assert bildir("HB-001", "bos", "2.2.2.2").status_code == 201
    assert bildir("HB-001", "dolu", "2.2.2.2").status_code == 429


def test_farkli_cihaz_ve_farkli_kap_engellenmez():
    assert bildir("HB-001", "bos", "3.3.3.3").status_code == 201
    assert bildir("HB-001", "dolu", "4.4.4.4").status_code == 201
    assert bildir("HB-002", "bos", "3.3.3.3").status_code == 201
    assert istemci().get("/api/kap/HB-001").json()["doluluk"] == "dolu"


def test_ariza_bildirimi_doluluga_dokunmaz_ama_listelenir():
    bildir("HB-001", "dolu", "5.5.5.5")
    r = istemci("6.6.6.6").post("/api/kap/HB-001/bildirim", json={"tur": "kirik", "not_metni": "Kenarı çatlak"})
    assert r.status_code == 201
    veri = istemci().get("/api/kap/HB-001").json()
    assert veri["doluluk"] == "dolu"
    assert [a["tur"] for a in veri["acik_arizalar"]] == ["kirik"]


def test_gecersiz_tur_reddedilir():
    assert bildir("HB-001", "patladi", "1.1.1.1").status_code == 422


def test_24_saatten_eski_dolu_bilinmiyor_olur():
    with SessionLocal() as db:
        db.add(Bildirim(kap_id=1, tur="dolu", cihaz_izi="x", tarih=simdi_utc() - timedelta(hours=25)))
        db.commit()
    assert istemci().get("/api/kap/HB-001").json()["doluluk"] == "bilinmiyor"


def test_ben_doldurdum_kabi_dolu_yapar():
    bildir("HB-001", "bos", "7.7.7.7")
    r = bildir("HB-001", "dolduruldu", "8.8.8.8")
    assert r.status_code == 201
    assert "doldurduğun" in r.json()["mesaj"]
    veri = istemci().get("/api/kap/HB-001").json()
    assert veri["doluluk"] == "dolu"
    assert veri["son_doldurulma"] is not None


# ---------- Harita listesi ----------
def test_kaplar_listesi_ve_harita_durumlari():
    bildir("HB-001", "bos", "1.1.1.1")
    with SessionLocal() as db:   # HB-002: 3 gündür bildirim yok → kritik
        db.add(Bildirim(kap_id=2, tur="dolu", cihaz_izi="x", tarih=simdi_utc() - timedelta(hours=72)))
        db.commit()
    kaplar = {k["kod"]: k for k in istemci().get("/api/kaplar").json()}
    assert kaplar["HB-001"]["durum"] == "bos"
    assert kaplar["HB-002"]["durum"] == "kritik"
    assert kaplar["HB-001"]["enlem"] == pytest.approx(38.3827)


def test_ariza_haritada_bostan_once_gelir():
    bildir("HB-001", "bos", "1.1.1.1")
    bildir("HB-001", "kirli", "2.2.2.2")
    bildir("HB-001", "kirli", "3.3.3.3")      # ikinci kişi doğruladı
    kap = next(k for k in istemci().get("/api/kaplar").json() if k["kod"] == "HB-001")
    assert kap["durum"] == "ariza"
    assert kap["ariza_dogrulandi"] is True
    assert kap["acik_ariza_sayisi"] == 2


def test_tek_kisinin_fotografsiz_arizasi_yanlis_alarm_sayilmaz():
    bildir("HB-001", "bos", "1.1.1.1")
    bildir("HB-001", "kirik", "2.2.2.2")
    kap = next(k for k in istemci().get("/api/kaplar").json() if k["kod"] == "HB-001")
    assert kap["durum"] == "bos"                 # harita rengi değişmedi
    assert kap["acik_ariza_sayisi"] == 1          # ama belediye listesinde görünüyor
    assert kap["ariza_dogrulandi"] is False


def test_lokasyonlar():
    bolgeler = istemci().get("/api/lokasyonlar").json()
    assert [b["kod_on"] for b in bolgeler] == ["HB", "AL"]


def test_qr_etiketi_png_doner():
    r = istemci().get("/api/kap/HB-001/qr")
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/png"
    assert r.content[:8] == b"\x89PNG\r\n\x1a\n"


# ---------- Giriş ve yetki ----------
def test_yanlis_sifre_401():
    r = istemci().post("/api/auth/giris", json={"email": "belediye@test.com", "sifre": "yanlis-sifre"})
    assert r.status_code == 401


def test_kayit_her_zaman_gonullu_olur_ve_ayni_email_reddedilir():
    gonullu_basligi()
    r = istemci().post("/api/auth/kayit", json={"ad": "Başka Kişi", "email": "gonullu@test.com", "sifre": "baska-sifre"})
    assert r.status_code == 409


def test_panel_girissiz_401_gonullu_403():
    assert istemci().get("/api/panel/rapor").status_code == 401
    assert istemci().get("/api/panel/rapor", headers=gonullu_basligi()).status_code == 403
    assert istemci().get("/api/panel/rapor", headers={"Authorization": "Bearer sahte"}).status_code == 401


# ---------- Belediye paneli ----------
def test_rapor():
    bildir("HB-001", "bos", "1.1.1.1")
    bildir("HB-002", "kirik", "2.2.2.2")
    v = istemci().get("/api/panel/rapor", headers=belediye_basligi()).json()
    assert v["toplam_kap"] == 2
    assert v["bos"] == 1
    assert v["acik_ariza"] == 1
    assert v["bildirim_24s"] == 2


def test_iki_farkli_cihazdan_ariza_oncelikli_ve_cozulunce_kapanir():
    bildir("HB-001", "kirik", "1.1.1.1")
    bildir("HB-001", "kirik", "2.2.2.2")
    bildir("HB-002", "kirli", "3.3.3.3")
    h = belediye_basligi()
    liste = istemci().get("/api/panel/arizalar", headers=h).json()
    assert liste[0]["kap_kod"] == "HB-001" and liste[0]["oncelikli"] is True
    assert next(a for a in liste if a["kap_kod"] == "HB-002")["oncelikli"] is False

    r = istemci().patch(f"/api/bildirim/{liste[0]['id']}/coz", headers=h)
    assert r.status_code == 200
    kalan = istemci().get("/api/panel/arizalar", headers=h).json()
    assert [a["kap_kod"] for a in kalan] == ["HB-002"]   # HB-001'in iki kaydı birden kapandı


def test_kap_ekle_sirali_kod_uretir():
    h = belediye_basligi()
    yeni = {"lokasyon_id": 1, "aciklama": "Spor alanı", "tur": "mama_su", "enlem": 38.383, "boylam": 27.1841}
    r = istemci().post("/api/kap", json=yeni, headers=h)
    assert r.status_code == 201
    assert r.json()["kod"] == "HB-003"
    r2 = istemci().post("/api/kap", json={**yeni, "lokasyon_id": 2}, headers=h)
    assert r2.json()["kod"] == "AL-001"
    assert istemci().post("/api/kap", json=yeni, headers=gonullu_basligi()).status_code == 403


def test_kap_ekle_gecersiz_bolge_404():
    yeni = {"lokasyon_id": 99, "aciklama": "X yeri", "tur": "su", "enlem": 38.0, "boylam": 27.0}
    assert istemci().post("/api/kap", json=yeni, headers=belediye_basligi()).status_code == 404


# ---------- Sayfalar ----------
@pytest.mark.parametrize("yol,icerik", [
    ("/kap/HB-001", "Kapta sorun var mı?"), ("/harita", "PatiKap"), ("/panel", "Belediye Paneli"),
    ("/", "Nasıl çalışır?"), ("/gonullu", "Gönüllü ol"),
])
def test_sayfalar_aciliyor(yol, icerik):
    r = istemci().get(yol)
    assert r.status_code == 200
    assert icerik in r.text


def test_hic_bildirimi_olmayan_kap_kritik_degil_bilinmiyor():
    kap = next(k for k in istemci().get("/api/kaplar").json() if k["kod"] == "HB-001")
    assert kap["durum"] == "bilinmiyor"


# ---------- PK-25: Fotoğraf ----------
def ornek_png(genislik=2000, yukseklik=1500) -> bytes:
    import io
    from PIL import Image
    tampon = io.BytesIO()
    Image.new("RGB", (genislik, yukseklik), (200, 120, 40)).save(tampon, format="PNG")
    return tampon.getvalue()


def ariza_bildir(ip="9.9.9.9", tur="kirik") -> int:
    r = istemci(ip).post("/api/kap/HB-001/bildirim", json={"tur": tur})
    assert r.status_code == 201
    return r.json()["bildirim_id"]


def foto_yukle(bid, ip="9.9.9.9", icerik=None, tur="image/png"):
    return istemci(ip).post(f"/api/kap/HB-001/bildirim/{bid}/foto",
                            files={"foto": ("kap.png", icerik if icerik is not None else ornek_png(), tur)})


def test_foto_yukle_kucultulur_ve_belediye_gorur():
    bid = ariza_bildir()
    assert foto_yukle(bid).status_code == 201
    r = istemci().get(f"/api/bildirim/{bid}/foto", headers=belediye_basligi())
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg"
    import io
    from PIL import Image
    resim = Image.open(io.BytesIO(r.content))
    assert max(resim.size) == 1024
    ariza = istemci().get("/api/panel/arizalar", headers=belediye_basligi()).json()[0]
    assert ariza["foto_var"] is True


def test_fotoyu_girissiz_veya_gonullu_goremez():
    bid = ariza_bildir()
    foto_yukle(bid)
    assert istemci().get(f"/api/bildirim/{bid}/foto").status_code == 401
    assert istemci().get(f"/api/bildirim/{bid}/foto", headers=gonullu_basligi()).status_code == 403


def test_baska_cihaz_ve_doluluk_bildirimine_foto_eklenemez():
    bid = ariza_bildir(ip="9.9.9.9")
    assert foto_yukle(bid, ip="8.8.8.8").status_code == 403
    dolu = istemci("7.7.7.7").post("/api/kap/HB-001/bildirim", json={"tur": "dolu"}).json()["bildirim_id"]
    assert foto_yukle(dolu, ip="7.7.7.7").status_code == 400


def test_gecersiz_dosya_ve_ikinci_foto_reddedilir():
    bid = ariza_bildir()
    assert foto_yukle(bid, icerik=b"resim degil", tur="image/png").status_code == 400
    assert foto_yukle(bid, icerik=b"%PDF", tur="application/pdf").status_code == 400
    assert foto_yukle(bid).status_code == 201
    assert foto_yukle(bid).status_code == 409


def test_15_dakika_sonra_foto_eklenemez():
    bid = ariza_bildir()
    with SessionLocal() as db:
        b = db.get(Bildirim, bid)
        b.tarih = simdi_utc() - timedelta(minutes=16)
        db.commit()
    assert foto_yukle(bid).status_code == 403


# ---------- PK-26: Gönüllü geçmişi ----------
def test_anonim_bildirim_hesapsiz_girisli_bildirim_hesaba_yazilir():
    h = gonullu_basligi()
    istemci("1.1.1.1").post("/api/kap/HB-001/bildirim", json={"tur": "bos"})
    r = istemci("2.2.2.2").post("/api/kap/HB-002/bildirim", json={"tur": "dolduruldu"}, headers=h)
    assert r.status_code == 201
    gecmis = istemci().get("/api/auth/ben/bildirimler", headers=h).json()
    assert [(g["kap_kod"], g["tur"]) for g in gecmis] == [("HB-002", "dolduruldu")]
    ben = istemci().get("/api/auth/ben", headers=h).json()
    assert ben["rol"] == "gonullu" and ben["bildirim_sayisi"] == 1


def test_gecmis_baskasinin_bildirimini_gostermez_ve_giris_ister():
    istemci("3.3.3.3").post("/api/kap/HB-001/bildirim", json={"tur": "bos"}, headers=belediye_basligi())
    assert istemci().get("/api/auth/ben/bildirimler", headers=gonullu_basligi()).json() == []
    assert istemci().get("/api/auth/ben/bildirimler").status_code == 401


def test_gecersiz_token_ile_bildirim_anonim_kaydedilir():
    r = istemci("4.4.4.4").post("/api/kap/HB-001/bildirim", json={"tur": "bos"},
                                headers={"Authorization": "Bearer bozuk"})
    assert r.status_code == 201


# ---------- PK-29: Kap kaldırma ----------
def test_kap_kaldirilinca_listeden_cikar_gecmis_kalir():
    istemci("1.1.1.1").post("/api/kap/HB-001/bildirim", json={"tur": "bos"})
    h = belediye_basligi()
    assert istemci().patch("/api/kap/HB-001/pasif", headers=h).status_code == 200
    assert "HB-001" not in [k["kod"] for k in istemci().get("/api/kaplar").json()]
    assert istemci().get("/api/kap/HB-001").status_code == 404
    with SessionLocal() as db:
        assert db.query(Bildirim).filter_by(kap_id=1).count() == 1
    assert istemci().patch("/api/kap/HB-002/pasif", headers=gonullu_basligi()).status_code == 403


# ---------- Mama ve su ayrı takip ----------
def mama_su_kabi_ekle(kod="HB-009"):
    with SessionLocal() as db:
        db.add(Kap(kod=kod, lokasyon_id=1, aciklama="Spor alanı", tur="mama_su", enlem=38.383, boylam=27.184))
        db.commit()


def test_mama_su_kabinda_icerik_secilmeli():
    mama_su_kabi_ekle()
    r = istemci().post("/api/kap/HB-009/bildirim", json={"tur": "bos"})
    assert r.status_code == 422
    assert istemci().post("/api/kap/HB-009/bildirim", json={"tur": "bos", "icerik": "su"}).status_code == 201


def test_mama_ve_su_ayri_hesaplanir():
    mama_su_kabi_ekle()
    istemci("1.1.1.1").post("/api/kap/HB-009/bildirim", json={"tur": "dolu", "icerik": "mama"})
    istemci("2.2.2.2").post("/api/kap/HB-009/bildirim", json={"tur": "bos", "icerik": "su"})
    veri = istemci().get("/api/kap/HB-009").json()
    durumlar = {i["icerik"]: i["doluluk"] for i in veri["icerikler"]}
    assert durumlar == {"mama": "dolu", "su": "bos"}
    assert veri["doluluk"] == "bos"          # biri boşsa kap boş görünür
    kap = next(k for k in istemci().get("/api/kaplar").json() if k["kod"] == "HB-009")
    assert (kap["mama"], kap["su"], kap["durum"]) == ("dolu", "bos", "bos")


def test_suyu_doldurmak_mamayi_etkilemez():
    mama_su_kabi_ekle()
    istemci("1.1.1.1").post("/api/kap/HB-009/bildirim", json={"tur": "bos", "icerik": "mama"})
    istemci("2.2.2.2").post("/api/kap/HB-009/bildirim", json={"tur": "bos", "icerik": "su"})
    r = istemci("3.3.3.3").post("/api/kap/HB-009/bildirim", json={"tur": "dolduruldu", "icerik": "su"})
    assert "Suyu" in r.json()["mesaj"] or "suyu" in r.json()["mesaj"]
    durumlar = {i["icerik"]: i["doluluk"] for i in istemci().get("/api/kap/HB-009").json()["icerikler"]}
    assert durumlar == {"mama": "bos", "su": "dolu"}


def test_ayni_cihaz_mama_ve_suyu_ayri_bildirebilir_ama_ayni_icerigi_tekrar_edemez():
    mama_su_kabi_ekle()
    c = istemci("5.5.5.5")
    assert c.post("/api/kap/HB-009/bildirim", json={"tur": "bos", "icerik": "mama"}).status_code == 201
    assert c.post("/api/kap/HB-009/bildirim", json={"tur": "bos", "icerik": "su"}).status_code == 201
    assert c.post("/api/kap/HB-009/bildirim", json={"tur": "kirli"}).status_code == 201
    assert c.post("/api/kap/HB-009/bildirim", json={"tur": "dolu", "icerik": "mama"}).status_code == 429


def test_tek_turlu_kaba_yanlis_icerik_reddedilir():
    # HB-001 yalnızca mama kabı
    assert istemci().post("/api/kap/HB-001/bildirim", json={"tur": "bos", "icerik": "su"}).status_code == 400
    veri = istemci().get("/api/kap/HB-001").json()
    assert [i["icerik"] for i in veri["icerikler"]] == ["mama"]


def test_rapor_mama_ve_su_bos_sayilari():
    mama_su_kabi_ekle()
    istemci("1.1.1.1").post("/api/kap/HB-009/bildirim", json={"tur": "bos", "icerik": "su"})
    istemci("2.2.2.2").post("/api/kap/HB-001/bildirim", json={"tur": "bos"})
    v = istemci().get("/api/panel/rapor", headers=belediye_basligi()).json()
    assert (v["mama_bos"], v["su_bos"]) == (1, 1)


def test_eski_icerigsiz_bildirim_tum_iceriklere_uygulanir():
    mama_su_kabi_ekle()
    with SessionLocal() as db:
        kap = db.query(Kap).filter_by(kod="HB-009").one()
        db.add(Bildirim(kap_id=kap.id, tur="dolu", cihaz_izi="eski"))
        db.commit()
    durumlar = {i["icerik"]: i["doluluk"] for i in istemci().get("/api/kap/HB-009").json()["icerikler"]}
    assert durumlar == {"mama": "dolu", "su": "dolu"}


# ---------- PK-36: bölge istatistikleri (belediye) ----------
def test_bolge_raporu_yalnizca_belediyeye_acik():
    assert istemci().get("/api/panel/bolgeler").status_code == 401
    assert istemci().get("/api/panel/bolgeler", headers=gonullu_basligi()).status_code == 403


def test_bolge_raporu_bolge_bolge_hesaplar():
    bildir("HB-001", "bos", "1.1.1.1")
    bildir("HB-002", "dolduruldu", "2.2.2.2")
    bildir("HB-002", "kirik", "3.3.3.3")
    veri = istemci().get("/api/panel/bolgeler", headers=belediye_basligi()).json()
    hb = next(b for b in veri if b["kod_on"] == "HB")
    assert hb["kap_sayisi"] == 2 and hb["bos"] == 1 and hb["mama_bos"] == 1 and hb["su_bos"] == 0
    assert hb["acik_ariza"] == 1 and hb["bildirim_7g"] == 3 and hb["doldurma_7g"] == 1
    assert hb["son_bildirim"] is not None
    al = next(b for b in veri if b["kod_on"] == "AL")
    assert al["kap_sayisi"] == 0 and al["bildirim_7g"] == 0 and al["son_bildirim"] is None


# ---------- PK-39: belediye personeli yetkisi ----------
def test_gonullu_belediye_personeli_yapilir_ve_panele_girer():
    gonullu = gonullu_basligi()
    assert istemci().get("/api/panel/rapor", headers=gonullu).status_code == 403
    r = istemci().patch("/api/panel/personel", json={"email": "GONULLU@test.com", "rol": "belediye"},
                        headers=belediye_basligi())
    assert r.status_code == 200 and r.json()["rol"] == "belediye"
    assert istemci().get("/api/panel/rapor", headers=gonullu).status_code == 200
    liste = istemci().get("/api/panel/personel", headers=belediye_basligi()).json()
    assert {k["email"] for k in liste} == {"belediye@test.com", "gonullu@test.com"}


def test_personel_yetkisi_kurallari():
    gonullu = gonullu_basligi()
    assert istemci().patch("/api/panel/personel", json={"email": "belediye@test.com", "rol": "belediye"},
                           headers=gonullu).status_code == 403
    assert istemci().patch("/api/panel/personel", json={"email": "yok@test.com"},
                           headers=belediye_basligi()).status_code == 404
    assert istemci().patch("/api/panel/personel", json={"email": "belediye@test.com", "rol": "gonullu"},
                           headers=belediye_basligi()).status_code == 400


# ---------- PK-40: içerik ayrıntısı ve veri temizliği ----------
def test_kap_ozeti_mama_su_ayri_doldurulma():
    istemci("1.1.1.1").post("/api/kap/HB-001/bildirim", json={"tur": "dolduruldu"})
    kap = next(k for k in istemci().get("/api/kaplar").json() if k["kod"] == "HB-001")
    assert kap["icerikler"][0]["icerik"] == "mama" and kap["icerikler"][0]["son_doldurulma"]


def test_eski_veriler_temizlenir_son_doldurma_korunur():
    from temizlik import eski_verileri_temizle
    eski = simdi_utc() - timedelta(days=120)
    with SessionLocal() as db:
        db.add(Bildirim(kap_id=1, tur="dolu", icerik="mama", cihaz_izi="a", tarih=eski))
        db.add(Bildirim(kap_id=1, tur="dolduruldu", icerik="mama", cihaz_izi="a", tarih=eski))
        db.add(Bildirim(kap_id=1, tur="dolduruldu", icerik="mama", cihaz_izi="b", tarih=eski + timedelta(days=1)))
        db.add(Bildirim(kap_id=1, tur="kirik", cihaz_izi="c", durum="cozuldu", tarih=eski))
        db.add(Bildirim(kap_id=1, tur="kirli", cihaz_izi="d", durum="acik", tarih=eski))
        db.add(Bildirim(kap_id=1, tur="bos", icerik="mama", cihaz_izi="e", tarih=simdi_utc()))
        db.commit()
        sonuc = eski_verileri_temizle(db)
        kalan = {(b.tur, b.cihaz_izi) for b in db.scalars(select(Bildirim))}
    assert sonuc.silinen_doluluk == 2 and sonuc.silinen_ariza == 1
    assert kalan == {("dolduruldu", "b"), ("kirli", "d"), ("bos", "e")}


def test_temizlik_yalnizca_belediye():
    assert istemci().post("/api/panel/temizlik").status_code == 401
    r = istemci().post("/api/panel/temizlik", headers=belediye_basligi())
    assert r.status_code == 200 and set(r.json()) == {"silinen_doluluk", "silinen_ariza", "silinen_foto"}


# ---------- PK-41: doldurma grafikleri ----------
def test_doldurma_istatistigi_bolge_ve_gun():
    bildir("HB-001", "dolduruldu", "1.1.1.1")          # mama kabı
    bildir("HB-002", "dolduruldu", "2.2.2.2")          # su kabı
    with SessionLocal() as db:                         # bugün, daha önce yapılmış ikinci doldurma
        simdi = simdi_utc()
        onceki = max(simdi - timedelta(minutes=40), simdi.replace(hour=0, minute=0, second=1, microsecond=0))
        db.add(Bildirim(kap_id=1, tur="dolduruldu", icerik="mama", cihaz_izi="y", tarih=onceki))
        db.commit()
    with SessionLocal() as db:                         # 20 gün önceki kayıt 14 günlük grafiğe girmez
        db.add(Bildirim(kap_id=1, tur="dolduruldu", icerik="mama", cihaz_izi="x", tarih=simdi_utc() - timedelta(days=20)))
        db.commit()
    v = istemci().get("/api/panel/doldurma", headers=belediye_basligi()).json()
    hb = next(b for b in v["bolgeler"] if b["bolge"].startswith("Buca"))
    assert (hb["mama"], hb["su"]) == (2, 1)
    assert len(v["gunluk"]) == 14 and v["gunluk"][-1] == {"gun": simdi_utc().date().isoformat(), "mama": 2, "su": 1}
    v30 = istemci().get("/api/panel/doldurma?gun=30&lokasyon_id=1", headers=belediye_basligi()).json()
    assert len(v30["bolgeler"]) == 1 and v30["bolgeler"][0]["mama"] == 3


def test_doldurma_istatistigi_yalnizca_belediye():
    assert istemci().get("/api/panel/doldurma").status_code == 401


# ---------- PK-42: Şifremi unuttum ----------
def _sifirlama_tokeni(email: str) -> str:
    r = istemci().post("/api/panel/sifre-baglantisi", json={"email": email}, headers=belediye_basligi())
    assert r.status_code == 200 and "/sifre-yenile#" in r.json()["baglanti"]
    return r.json()["baglanti"].split("#", 1)[1]


def test_sifre_sifirlama_baglantisi_ile_yeni_sifre():
    gonullu_basligi()                                  # gonullu@test.com / gonullu-123
    token = _sifirlama_tokeni("gonullu@test.com")
    r = istemci().post("/api/auth/sifre-yenile", json={"token": token, "yeni_sifre": "yepyeni-sifre-9"})
    assert r.status_code == 200
    assert istemci().post("/api/auth/giris", json={"email": "gonullu@test.com", "sifre": "gonullu-123"}).status_code == 401
    assert istemci().post("/api/auth/giris", json={"email": "gonullu@test.com", "sifre": "yepyeni-sifre-9"}).status_code == 200
    # Bağlantı ikinci kez kullanılamaz
    assert istemci().post("/api/auth/sifre-yenile", json={"token": token, "yeni_sifre": "baska-sifre-77"}).status_code == 400


def test_sifirlama_tokeni_giris_yerine_kullanilamaz_ve_yetki_ister():
    gonullu_basligi()
    token = _sifirlama_tokeni("belediye@test.com")
    assert istemci().get("/api/panel/rapor", headers={"Authorization": f"Bearer {token}"}).status_code == 401
    assert istemci().post("/api/panel/sifre-baglantisi", json={"email": "belediye@test.com"},
                          headers=gonullu_basligi_tekrar()).status_code == 403
    assert istemci().post("/api/auth/sifre-yenile", json={"token": "uydurma", "yeni_sifre": "12345678"}).status_code == 400


def gonullu_basligi_tekrar() -> dict:
    r = istemci().post("/api/auth/giris", json={"email": "gonullu@test.com", "sifre": "gonullu-123"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


# ---------- PK-43: Aynı bildirim tekrar kaydedilmez, fotoğraf sınırı ----------
def _bildirim_sayisi() -> int:
    with SessionLocal() as db:
        return db.scalar(select(func.count(Bildirim.id)))


def test_ayni_doluluk_30_dakikada_tekrar_kaydedilmez():
    assert bildir("HB-001", "bos", "1.1.1.1").json()["kaydedildi"] is True
    r = bildir("HB-001", "bos", "2.2.2.2")               # başka kişi, aynı bilgi
    assert r.status_code == 201 and r.json()["kaydedildi"] is False and r.json()["bildirim_id"] is None
    assert bildir("HB-001", "dolduruldu", "3.3.3.3").json()["kaydedildi"] is True   # farklı durum kaydedilir
    assert _bildirim_sayisi() == 2


def test_ayni_ariza_ayni_kisiden_ve_dogrulandiktan_sonra_tekrar_kaydedilmez():
    assert bildir("HB-001", "kirik", "1.1.1.1").status_code == 201
    with SessionLocal() as db:                           # 10 dk spam süresini geç
        db.execute(update(Bildirim).values(tarih=simdi_utc() - timedelta(minutes=20)))
        db.commit()
    assert bildir("HB-001", "kirik", "1.1.1.1").status_code == 409      # aynı kişi aynı arıza
    assert bildir("HB-001", "kirik", "2.2.2.2").json()["kaydedildi"] is True   # ikinci kişi doğrular
    assert bildir("HB-001", "kirik", "3.3.3.3").json()["kaydedildi"] is False  # fazlası kaydedilmez
    assert _bildirim_sayisi() == 2
    satirlar = istemci().get("/api/panel/arizalar", headers=belediye_basligi()).json()
    assert len(satirlar) == 1 and satirlar[0]["bildiren_sayisi"] == 2 and satirlar[0]["oncelikli"]


def test_ayni_arizaya_tek_fotograf():
    import io
    from PIL import Image
    def png():
        tampon = io.BytesIO(); Image.new("RGB", (40, 40), "brown").save(tampon, "PNG"); return tampon.getvalue()
    b1 = bildir("HB-001", "kirik", "1.1.1.1").json()["bildirim_id"]
    b2 = bildir("HB-001", "kirik", "2.2.2.2").json()["bildirim_id"]
    r1 = istemci("1.1.1.1").post(f"/api/kap/HB-001/bildirim/{b1}/foto", files={"foto": ("a.png", png(), "image/png")})
    r2 = istemci("2.2.2.2").post(f"/api/kap/HB-001/bildirim/{b2}/foto", files={"foto": ("b.png", png(), "image/png")})
    assert r1.status_code == 201 and r2.status_code == 409
    satir = istemci().get("/api/panel/arizalar", headers=belediye_basligi()).json()[0]
    assert satir["foto_idler"] == [b1]
    assert istemci().get(f"/api/bildirim/{b1}/foto", headers=belediye_basligi()).status_code == 200


# ---------- PK-45: Takip edilen bölge ve katkılarım ----------
def test_takip_bolgesi_secilir_ve_birakilir():
    g = gonullu_basligi()
    assert istemci().get("/api/auth/ben", headers=g).json()["takip_lokasyon_id"] is None
    assert istemci().put("/api/auth/ben/takip", json={"lokasyon_id": 2}, headers=g).json()["takip_lokasyon_id"] == 2
    assert istemci().get("/api/auth/ben", headers=g).json()["takip_lokasyon_id"] == 2
    assert istemci().put("/api/auth/ben/takip", json={"lokasyon_id": 99}, headers=g).status_code == 404
    assert istemci().put("/api/auth/ben/takip", json={"lokasyon_id": None}, headers=g).json()["takip_lokasyon_id"] is None
    assert istemci().put("/api/auth/ben/takip", json={"lokasyon_id": 1}).status_code == 401


def test_katkilarim():
    g = gonullu_basligi()
    istemci("1.1.1.1").post("/api/kap/HB-001/bildirim", json={"tur": "dolduruldu"}, headers=g)
    istemci("1.1.1.1").post("/api/kap/HB-002/bildirim", json={"tur": "bos"}, headers=g)
    istemci("1.1.1.1").post("/api/kap/HB-002/bildirim", json={"tur": "kirik"}, headers=g)
    istemci("5.5.5.5").post("/api/kap/HB-002/bildirim", json={"tur": "dolduruldu"})   # anonim, sayılmaz
    with SessionLocal() as db:                       # dün de katkı yapmış
        kid = db.scalar(select(Kullanici.id).where(Kullanici.email == "gonullu@test.com"))
        db.add(Bildirim(kap_id=1, tur="dolu", icerik="mama", cihaz_izi="z", kullanici_id=kid,
                        tarih=simdi_utc() - timedelta(days=1)))
        db.commit()
    k = istemci().get("/api/auth/ben/katki", headers=g).json()
    assert (k["toplam_doldurma"], k["bu_ay_mama"], k["bu_ay_su"]) == (1, 1, 0)
    assert k["son_7_gun"] == 4 and k["gun_serisi"] == 2
    assert k["bu_ay_ariza"] == 1


# ---------- PK-49: Bağış ----------
BAGIS = {"ad": "Ayşe", "iletisim": "ayse@ornek.com", "tur": "mama", "miktar": 10, "lokasyon_id": 1}


def test_bagis_sozu_birakilir_ozet_teslimden_sonra_artar():
    r = istemci().post("/api/bagis", json=BAGIS)
    assert r.status_code == 201
    bagis_id = r.json()["bagis_id"]
    ozet = istemci().get("/api/bagis/ozet").json()
    assert ozet["mama_kg"] == 0 and ozet["bekleyen"] == 1
    r = istemci().patch(f"/api/panel/bagislar/{bagis_id}", json={"durum": "teslim_alindi"}, headers=belediye_basligi())
    assert r.status_code == 200 and r.json()["bolge"].startswith("Buca")
    ozet = istemci().get("/api/bagis/ozet").json()
    assert ozet["mama_kg"] == 10 and ozet["bagisci_sayisi"] == 1 and ozet["bekleyen"] == 0


def test_bagis_listesi_yalnizca_belediye():
    istemci().post("/api/bagis", json=BAGIS)
    assert istemci().get("/api/panel/bagislar").status_code == 401
    assert istemci().get("/api/panel/bagislar", headers=gonullu_basligi()).status_code == 403
    liste = istemci().get("/api/panel/bagislar", headers=belediye_basligi()).json()
    assert liste[0]["iletisim"] == "ayse@ornek.com"


def test_bagis_gecersiz_ve_sinir():
    assert istemci().post("/api/bagis", json={**BAGIS, "miktar": 0}).status_code == 422
    assert istemci().post("/api/bagis", json={**BAGIS, "tur": "altin"}).status_code == 422
    assert istemci().post("/api/bagis", json={**BAGIS, "lokasyon_id": 99}).status_code == 404
    for miktar in (1, 2, 3):
        assert istemci("9.9.9.9").post("/api/bagis", json={**BAGIS, "miktar": miktar}).status_code == 201
    assert istemci("9.9.9.9").post("/api/bagis", json={**BAGIS, "miktar": 4}).status_code == 429


# ---------- PK-52: Veteriner ve yardımlaşma ağı ----------
from datetime import datetime  # noqa: E402

from models import Veteriner  # noqa: E402
from routers.veteriner import TURKIYE, su_an_acik  # noqa: E402

VET = {"ad": "Simay Yılmaz", "klinik": "Örnek Klinik", "telefon": "0 555 000 00 00", "lokasyon_id": 1,
       "acilis": "20:00", "kapanis": "02:00"}


def test_acik_mi_gece_yarisini_gecen_saat():
    v = Veteriner(ad="x", acilis="20:00", kapanis="02:00", yirmi_dort_saat=False, aktif=True)
    assert su_an_acik(v, datetime(2026, 1, 1, 23, 0, tzinfo=TURKIYE))
    assert su_an_acik(v, datetime(2026, 1, 1, 1, 30, tzinfo=TURKIYE))
    assert not su_an_acik(v, datetime(2026, 1, 1, 12, 0, tzinfo=TURKIYE))
    v2 = Veteriner(ad="y", acilis="09:00", kapanis="18:00", yirmi_dort_saat=False, aktif=True)
    assert su_an_acik(v2, datetime(2026, 1, 1, 9, 0, tzinfo=TURKIYE))
    assert not su_an_acik(v2, datetime(2026, 1, 1, 18, 0, tzinfo=TURKIYE))
    v3 = Veteriner(ad="z", acilis="09:00", kapanis="18:00", yirmi_dort_saat=True, aktif=True)
    assert su_an_acik(v3, datetime(2026, 1, 1, 4, 0, tzinfo=TURKIYE))


def test_veteriner_ekleme_belediyeye_ozel_telefon_girise_ozel():
    assert istemci().post("/api/panel/veterinerler", json=VET, headers=gonullu_basligi()).status_code == 403
    r = istemci().post("/api/panel/veterinerler", json=VET, headers=belediye_basligi())
    assert r.status_code == 201 and r.json()["telefon"] == VET["telefon"]
    acik = istemci().get("/api/veterinerler").json()
    assert acik[0]["ad"] == "Simay Yılmaz" and acik[0]["telefon"] is None
    assert istemci().get("/api/veterinerler", headers=belediye_basligi()).json()[0]["telefon"] == VET["telefon"]
    assert istemci().post("/api/panel/veterinerler", json={**VET, "acilis": "25:00"},
                          headers=belediye_basligi()).status_code == 422


def test_yardim_cagrisi_ustlenme_ve_tamamlama():
    vet_id = istemci().post("/api/panel/veterinerler", json={**VET, "yirmi_dort_saat": True},
                            headers=belediye_basligi()).json()["id"]
    r = istemci().post("/api/yardim", json={"aciklama": "Arka bacağı yaralı kedi", "aciliyet": "acil",
                                            "enlem": 38.38, "boylam": 27.18, "iletisim": "0 555 111 11 11"})
    assert r.status_code == 201 and r.json()["iletisim"] is None
    cid = r.json()["id"]
    assert istemci().get("/api/yardim").status_code == 401
    gonullu = gonullu_basligi()
    liste = istemci().get("/api/yardim", headers=gonullu).json()
    assert liste[0]["durum"] == "acik" and liste[0]["iletisim"] is None
    r = istemci().post(f"/api/yardim/{cid}/ustlen", json={"veteriner_id": vet_id}, headers=gonullu)
    assert r.status_code == 200 and r.json()["benim"] and r.json()["iletisim"] == "0 555 111 11 11"
    # ikinci kişi üstlenemez, başkası kapatamaz
    assert istemci().post(f"/api/yardim/{cid}/ustlen", json={}, headers=belediye_basligi()).status_code == 409
    assert istemci().post(f"/api/yardim/{cid}/tamamla", headers=gonullu).json()["durum"] == "tamamlandi"
    assert istemci().get("/api/yardim", headers=gonullu).json() == []


def test_yardim_konum_veya_bolge_gerekir():
    assert istemci().post("/api/yardim", json={"aciklama": "Hasta kedi var"}).status_code == 400
    assert istemci().post("/api/yardim", json={"aciklama": "Hasta kedi var", "lokasyon_id": 1}).status_code == 201


def test_bagis_veteriner_turu():
    r = istemci().post("/api/bagis", json={**BAGIS, "tur": "veteriner", "miktar": 250})
    assert r.status_code == 201
    istemci().patch(f"/api/panel/bagislar/{r.json()['bagis_id']}", json={"durum": "teslim_alindi"}, headers=belediye_basligi())
    assert istemci().get("/api/bagis/ozet").json()["veteriner_tl"] == 250


# ---------- PK-54: Beklenen bağış (fire payı) ----------
def test_bagis_tahmini_fire_payi():
    b = belediye_basligi()
    # geçmiş: 1 teslim, 1 iptal → oran = (1+3)/(2+5) = 4/7
    for durum in ("teslim_alindi", "iptal"):
        bid = istemci("2.2.2.2").post("/api/bagis", json={**BAGIS, "miktar": 10}).json()["bagis_id"]
        istemci().patch(f"/api/panel/bagislar/{bid}", json={"durum": durum}, headers=b)
    istemci("3.3.3.3").post("/api/bagis", json={**BAGIS, "miktar": 70})
    mama = next(t for t in istemci().get("/api/panel/bagis-tahmini", headers=b).json() if t["tur"] == "mama")
    assert mama["soz_toplami"] == 70 and mama["bekleyen_soz"] == 1
    assert abs(mama["gerceklesme_orani"] - 4 / 7) < 0.001
    assert mama["beklenen"] == 40                       # 70 × 4/7
    assert 0 <= mama["alt"] <= 40 <= mama["ust"] <= 70
    # eski söz daha az ağırlık alır
    with SessionLocal() as db:
        from models import Bagis
        db.execute(update(Bagis).where(Bagis.durum == "bekliyor").values(tarih=simdi_utc() - timedelta(days=45)))
        db.commit()
    mama = next(t for t in istemci().get("/api/panel/bagis-tahmini", headers=b).json() if t["tur"] == "mama")
    assert mama["beklenen"] == 20                       # 70 × 4/7 × 0,5
    assert istemci().get("/api/panel/bagis-tahmini").status_code == 401


# ---------- PK-56: Kedi / köpek kapları ----------
def test_kap_hayvan_varsayilan_ve_degistirme():
    b = belediye_basligi()
    r = istemci().post("/api/kap", json={"lokasyon_id": 1, "aciklama": "Köpek kabı", "tur": "mama", "hayvan": "kopek",
                                         "enlem": 38.38, "boylam": 27.18}, headers=b)
    assert r.status_code == 201 and r.json()["hayvan"] == "kopek"
    kod = r.json()["kod"]
    assert istemci().get(f"/api/kap/{kod}").json()["hayvan"] == "kopek"
    assert istemci().patch(f"/api/kap/{kod}/hayvan", json={"hayvan": "ortak"}, headers=b).json()["hayvan"] == "ortak"
    assert istemci().patch(f"/api/kap/{kod}/hayvan", json={"hayvan": "kus"}, headers=b).status_code == 422
    assert istemci().patch(f"/api/kap/{kod}/hayvan", json={"hayvan": "kedi"}, headers=gonullu_basligi()).status_code == 403
    assert istemci().get("/api/kap/HB-001").json()["hayvan"] in ("kedi", "kopek", "ortak")


# ---------- PK-57: Veteriner başvurusu ----------
def test_veteriner_basvurusu_onaylanana_kadar_gorunmez():
    basvuru = {"ad": "Gülten Mansuroğlu", "telefon": "0 555 222 22 22", "lokasyon_id": 1, "yirmi_dort_saat": True}
    assert istemci().post("/api/veteriner-basvuru", json={**basvuru, "izin": False}).status_code == 400
    assert istemci().post("/api/veteriner-basvuru", json={**basvuru, "izin": True}).status_code == 201
    assert istemci().get("/api/veterinerler").json() == []
    b = belediye_basligi()
    kayit = istemci().get("/api/panel/veterinerler", headers=b).json()[0]
    assert kayit["basvuru"] and not kayit["aktif"]
    onay = {k: kayit[k] for k in ("ad", "klinik", "telefon", "lokasyon_id", "adres", "acilis", "kapanis", "yirmi_dort_saat")}
    assert istemci().put(f"/api/panel/veterinerler/{kayit['id']}", json={**onay, "aktif": True}, headers=b).json()["basvuru"] is False
    assert istemci().get("/api/veterinerler").json()[0]["ad"] == "Gülten Mansuroğlu"


# ---------- PK-58: Çakışmaları önleme ve çağrı geçmişi ----------
def test_ayni_hayvan_icin_ikinci_cagri_acilmaz():
    ilk = istemci("5.5.5.5").post("/api/yardim", json={"aciklama": "Yaralı kedi", "enlem": 38.38, "boylam": 27.18}).json()
    assert ilk["yeni"] and ilk["bildiren_sayisi"] == 1
    # 50 m ötede başka biri aynı hayvanı acil olarak bildiriyor
    ikinci = istemci("6.6.6.6").post("/api/yardim", json={"aciklama": "Kedi yürüyemiyor", "aciliyet": "acil",
                                                          "enlem": 38.38045, "boylam": 27.18}).json()
    assert ikinci["id"] == ilk["id"] and not ikinci["yeni"]
    assert ikinci["bildiren_sayisi"] == 2 and ikinci["aciliyet"] == "acil"
    # 1 km ötede: farklı hayvan, yeni çağrı
    ucuncu = istemci("6.6.6.6").post("/api/yardim", json={"aciklama": "Başka kedi", "enlem": 38.39, "boylam": 27.18}).json()
    assert ucuncu["id"] != ilk["id"] and ucuncu["yeni"]


def test_ayni_anda_iki_gonullu_ustlenemez_ve_gecmis_tutulur():
    cid = istemci().post("/api/yardim", json={"aciklama": "Yaralı köpek", "lokasyon_id": 1}).json()["id"]
    g = gonullu_basligi()
    b = belediye_basligi()
    assert istemci().post(f"/api/yardim/{cid}/ustlen", json={}, headers=g).status_code == 200
    assert istemci().post(f"/api/yardim/{cid}/ustlen", json={}, headers=b).status_code == 409
    assert istemci().post(f"/api/yardim/{cid}/birak", headers=g).status_code == 200
    assert istemci().post(f"/api/yardim/{cid}/ustlen", json={}, headers=b).status_code == 200
    assert istemci().post(f"/api/yardim/{cid}/tamamla", headers=g).status_code == 403   # artık onun değil
    assert istemci().post(f"/api/yardim/{cid}/tamamla", headers=b).status_code == 200
    olaylar = [o["olay"] for o in istemci().get(f"/api/yardim/{cid}/gecmis", headers=b).json()]
    assert olaylar == ["acildi", "ustlenildi", "birakildi", "ustlenildi", "tamamlandi"]
    assert istemci().get(f"/api/yardim/{cid}/gecmis", headers=g).status_code == 200      # çağrıda yer aldı
    assert istemci().post(f"/api/panel/yardim/{cid}/iptal", headers=b).status_code == 409  # kapanmış çağrı
    assert len(istemci().get("/api/panel/yardim?gun=365&durum=tamamlandi", headers=b).json()) == 1


def test_ayni_telefonla_ikinci_veteriner_ve_cift_bagis_engellenir():
    b = belediye_basligi()
    assert istemci().post("/api/panel/veterinerler", json=VET, headers=b).status_code == 201
    ayni = {**VET, "ad": "Başka Ad", "telefon": "+90 555 000 0000"}
    assert istemci().post("/api/panel/veterinerler", json=ayni, headers=b).status_code == 409
    assert istemci().post("/api/veteriner-basvuru", json={**ayni, "izin": True}).status_code == 409
    r1 = istemci().post("/api/bagis", json=BAGIS).json()
    r2 = istemci().post("/api/bagis", json={**BAGIS, "iletisim": "AYSE@ornek.com"}).json()
    assert r1["bagis_id"] == r2["bagis_id"]


def test_ayni_noktaya_ikinci_kap_eklenmez():
    b = belediye_basligi()
    kap = {"lokasyon_id": 1, "aciklama": "Yeni kap", "tur": "mama", "hayvan": "kedi", "enlem": 38.3900, "boylam": 27.1900}
    assert istemci().post("/api/kap", json=kap, headers=b).status_code == 201
    assert istemci().post("/api/kap", json={**kap, "enlem": 38.39002}, headers=b).status_code == 409
    assert istemci().post("/api/kap", json={**kap, "hayvan": "kopek"}, headers=b).status_code == 201


# ---------- PK-59: Girişsiz kullanıcı için veteriner listesi, tedavi geçmişi, çağrı durumu ----------
def test_girissiz_kullanici_veteriner_gecmisi_ve_cagri_durumu():
    b = belediye_basligi()
    gizli = istemci().post("/api/panel/veterinerler", json={**VET, "yirmi_dort_saat": True}, headers=b).json()
    acik = istemci().post("/api/panel/veterinerler", json={**VET, "ad": "Ayhan Arıcı", "telefon": "0 555 999 99 99",
                                                          "herkese_acik": True}, headers=b).json()
    liste = {v["ad"]: v for v in istemci().get("/api/veterinerler").json()}
    assert liste["Simay Yılmaz"]["telefon"] is None               # yalnızca gönüllülere izin vermiş
    assert liste["Ayhan Arıcı"]["telefon"] == "0 555 999 99 99"   # herkese açık izni var
    # QR okutan girişsiz kişi çağrı açar ve durumunu izler
    cid = istemci("8.8.8.8").post("/api/yardim", json={"aciklama": "Gözü akan yavru kedi", "lokasyon_id": 1}).json()["id"]
    assert istemci().get(f"/api/yardim/{cid}/durum").json()["durum"] == "acik"
    g = gonullu_basligi()
    istemci().post(f"/api/yardim/{cid}/ustlen", json={}, headers=g)
    assert istemci().post(f"/api/yardim/{cid}/tamamla", json={"veteriner_id": gizli["id"]}, headers=g).status_code == 200
    durum = istemci().get(f"/api/yardim/{cid}/durum").json()
    assert durum["durum"] == "tamamlandi" and durum["veteriner"] == "Simay Yılmaz"
    vet = next(v for v in istemci().get("/api/veterinerler").json() if v["id"] == gizli["id"])
    assert vet["teslim_toplam"] == 1 and vet["teslim_30g"] == 1 and vet["son_teslim"]
    gecmis = istemci().get(f"/api/veterinerler/{gizli['id']}/gecmis").json()
    assert gecmis[0]["aciklama"] == "Gözü akan yavru kedi" and "iletisim" not in gecmis[0]
    olaylar = istemci().get(f"/api/yardim/{cid}/gecmis", headers=b).json()
    assert olaylar[-1]["olay"] == "tamamlandi" and olaylar[-1]["veteriner"] == "Simay Yılmaz"


# ---------- PK-60/61/62: Etki raporu, sponsor, yedek ----------
def test_etki_raporu_sponsor_ve_yedek():
    b = belediye_basligi()
    istemci("4.4.4.1").post("/api/kap/HB-001/bildirim", json={"tur": "dolduruldu"})
    assert istemci().patch("/api/kap/HB-001/sponsor", json={"sponsor": "Örnek Mama A.Ş."}, headers=b).json()["sponsor"] == "Örnek Mama A.Ş."
    assert istemci().patch("/api/kap/HB-001/sponsor", json={"sponsor": "x"}, headers=gonullu_basligi()).status_code == 403
    assert istemci().get("/api/kap/HB-001").json()["sponsor"] == "Örnek Mama A.Ş."
    e = istemci().get("/api/etki?gun=30").json()
    assert e["doldurma"] == 1 and e["aktif_kap"] == 2 and e["anonim_katilimci"] == 1
    assert e["sponsorlar"] == [{"ad": "Örnek Mama A.Ş.", "kap_sayisi": 1}]
    assert e["bolgeler"][0]["doldurma"] == 1
    assert istemci().get("/api/panel/yedek").status_code == 401
    r = istemci().get("/api/panel/yedek", headers=b)
    assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
    yedek = r.json()
    assert len(yedek["kap"]) == 2 and "sifre_hash" not in yedek["kullanici"][0] and "cihaz_izi" not in yedek["bildirim"][0]
    assert istemci().patch("/api/kap/HB-001/sponsor", json={"sponsor": ""}, headers=b).json()["sponsor"] is None


# ---------- PK-67: Gönüllü veterinerin kendi hesabı ----------
VET_HESAP = {"ad": "Ayhan Arıcı", "email": "ayhan@ornek.com", "sifre": "veteriner-123", "telefon": "0 555 444 44 44",
             "lokasyon_id": 1, "yirmi_dort_saat": True, "izin": True}


def test_veteriner_hesap_acar_onaylanir_profil_gunceller():
    r = istemci().post("/api/veteriner/hesap", json=VET_HESAP)
    assert r.status_code == 201 and r.json()["rol"] == "veteriner"
    v = {"Authorization": f"Bearer {r.json()['access_token']}"}
    ben = istemci().get("/api/veteriner/ben", headers=v).json()
    assert not ben["aktif"] and ben["basvuru"] and ben["hesap_bagli"]
    assert istemci().get("/api/veterinerler").json() == []                # onaylanmadan listede yok
    b = belediye_basligi()
    kayit = istemci().get("/api/panel/veterinerler", headers=b).json()[0]
    onay = {k: kayit[k] for k in ("ad", "klinik", "telefon", "lokasyon_id", "adres", "acilis", "kapanis",
                                  "yirmi_dort_saat", "herkese_acik", "email")}
    istemci().put(f"/api/panel/veterinerler/{kayit['id']}", json={**onay, "aktif": True}, headers=b)
    assert istemci().get("/api/veterinerler").json()[0]["su_an_acik"]
    # Veteriner "müsait değilim" der: listede kapalı görünür, onayı değiştiremez
    profil = {"telefon": "0 555 444 44 44", "lokasyon_id": 1, "yirmi_dort_saat": True, "musait": False, "aktif": False}
    guncel = istemci().put("/api/veteriner/ben", json=profil, headers=v).json()
    assert guncel["musait"] is False and guncel["aktif"] is True
    assert istemci().get("/api/veterinerler").json()[0]["su_an_acik"] is False
    assert istemci().get("/api/veteriner/ben", headers=gonullu_basligi()).status_code == 403
    assert istemci().post("/api/veteriner/hesap", json=VET_HESAP).status_code == 409


def test_belediyenin_ekledigi_veteriner_hesap_acinca_baglanir_ve_cagri_teslim_alir():
    b = belediye_basligi()
    vet = istemci().post("/api/panel/veterinerler", json={**VET, "email": "simay@ornek.com", "yirmi_dort_saat": True},
                         headers=b).json()
    r = istemci().post("/api/veteriner/hesap", json={"ad": "Simay Yılmaz", "email": "simay@ornek.com", "sifre": "veteriner-123"})
    assert r.status_code == 201
    v = {"Authorization": f"Bearer {r.json()['access_token']}"}
    ben = istemci().get("/api/veteriner/ben", headers=v).json()
    assert ben["id"] == vet["id"] and ben["aktif"]
    # Açık çağrı bölgesinde görünür; gönüllü bu veterinere götürür; veteriner teslim alır
    cid = istemci().post("/api/yardim", json={"aciklama": "Yaralı kedi", "lokasyon_id": 1, "iletisim": "0 555 777 77 77"}).json()["id"]
    liste = istemci().get("/api/veteriner/cagrilar", headers=v).json()
    assert liste[0]["id"] == cid and liste[0]["iletisim"] is None
    g = gonullu_basligi()
    istemci().post(f"/api/yardim/{cid}/ustlen", json={"veteriner_id": vet["id"]}, headers=g)
    liste = istemci().get("/api/veteriner/cagrilar", headers=v).json()
    assert liste[0]["benim"] and liste[0]["iletisim"] == "0 555 777 77 77"
    assert istemci().post(f"/api/veteriner/cagrilar/{cid}/teslim-aldim", headers=v).json()["durum"] == "tamamlandi"
    assert istemci().post(f"/api/veteriner/cagrilar/{cid}/teslim-aldim", headers=v).status_code == 409
    olaylar = istemci().get(f"/api/yardim/{cid}/gecmis", headers=b).json()
    assert olaylar[-1]["olay"] == "tamamlandi" and olaylar[-1]["kim"] == "Simay Yılmaz"


def test_veteriner_silinir_gecmis_kalir():
    c, h = istemci(), belediye_basligi()
    vet = c.post("/api/panel/veterinerler", json={**VET, "telefon": "05550009988", "email": None}, headers=h).json()
    cagri = c.post("/api/yardim", json={"aciklama": "Ayağı yaralı kedi", "aciliyet": "normal", "lokasyon_id": 1}).json()
    assert c.delete(f"/api/panel/veterinerler/{vet['id']}").status_code == 401
    assert c.delete(f"/api/panel/veterinerler/{vet['id']}", headers=gonullu_basligi()).status_code == 403
    assert c.delete(f"/api/panel/veterinerler/{vet['id']}", headers=h).status_code == 200
    assert all(v["id"] != vet["id"] for v in c.get("/api/panel/veterinerler", headers=h).json())
    assert c.get(f"/api/yardim/{cagri['id']}/durum").status_code == 200
    assert c.delete(f"/api/panel/veterinerler/{vet['id']}", headers=h).status_code == 404
