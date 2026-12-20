"""Yalnızca belediye personeline açık uçlar."""
from datetime import datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import distinct, func, select
from sqlalchemy.orm import Session

from auth import belediye_gerekli, sifirlama_tokeni_uret
from database import get_db
from durum import ARIZA_TURLERI, kap_durumu
from models import Bildirim, Foto, Kap, Kullanici, Lokasyon, simdi_utc
from routers.kap import kap_bul, kap_ozet
from schemas import HayvanIstek, SponsorIstek, ArizaKaydi, BolgeDoldurma, BolgeRaporu, DoldurmaIstatistigi, GunlukDoldurma, KapEkle, KapOzet, PersonelIstek, PersonelKaydi, Rapor, SifirlamaBaglantisi

router = APIRouter(prefix="/api", tags=["belediye paneli"], dependencies=[Depends(belediye_gerekli)])


@router.get("/panel/rapor", response_model=Rapor, summary="Genel durum sayıları")
def rapor(db: Session = Depends(get_db)):
    kaplar = db.scalars(select(Kap).where(Kap.aktif.is_(True))).all()
    sayac = {"dolu": 0, "bos": 0, "bilinmiyor": 0}
    ariza = kritik = mama_bos = su_bos = 0
    for kap in kaplar:
        d = kap_durumu(db, kap)
        sayac[d.doluluk] += 1
        mama_bos += bool(d.icerik("mama") and d.icerik("mama").doluluk == "bos")
        su_bos += bool(d.icerik("su") and d.icerik("su").doluluk == "bos")
        ariza += bool(d.acik_arizalar)
        kritik += d.kritik
    son_24s = db.scalar(select(func.count(Bildirim.id)).where(Bildirim.tarih > simdi_utc() - timedelta(hours=24)))
    return Rapor(toplam_kap=len(kaplar), acik_ariza=ariza, kritik=kritik, bildirim_24s=son_24s,
                 mama_bos=mama_bos, su_bos=su_bos, **sayac)


@router.get("/panel/bolgeler", response_model=list[BolgeRaporu], summary="Bölge bölge istatistikler")
def bolge_raporu(db: Session = Depends(get_db)):
    """PK-36: Her bölgenin anlık durumu ve son 7 günlük hareketi (yalnızca belediye)."""
    yedi_gun_once = simdi_utc() - timedelta(days=7)
    sonuc = []
    for bolge in db.scalars(select(Lokasyon).order_by(Lokasyon.id)).all():
        kaplar = db.scalars(select(Kap).where(Kap.lokasyon_id == bolge.id, Kap.aktif.is_(True))).all()
        s = {"dolu": 0, "bos": 0, "bilinmiyor": 0, "mama_bos": 0, "su_bos": 0, "acik_ariza": 0, "kritik": 0}
        for kap in kaplar:
            d = kap_durumu(db, kap)
            s[d.doluluk] += 1
            s["mama_bos"] += bool(d.icerik("mama") and d.icerik("mama").doluluk == "bos")
            s["su_bos"] += bool(d.icerik("su") and d.icerik("su").doluluk == "bos")
            s["acik_ariza"] += bool(d.acik_arizalar)
            s["kritik"] += d.kritik
        idler = [k.id for k in kaplar]
        bildirim_7g = doldurma_7g = 0
        son = None
        if idler:
            son_7g = select(func.count(Bildirim.id)).where(Bildirim.kap_id.in_(idler), Bildirim.tarih > yedi_gun_once)
            bildirim_7g = db.scalar(son_7g)
            doldurma_7g = db.scalar(son_7g.where(Bildirim.tur == "dolduruldu"))
            son = db.scalar(select(func.max(Bildirim.tarih)).where(Bildirim.kap_id.in_(idler)))
        sonuc.append(BolgeRaporu(bolge=bolge.ad, kod_on=bolge.kod_on, kap_sayisi=len(kaplar),
                                 bildirim_7g=bildirim_7g, doldurma_7g=doldurma_7g, son_bildirim=son, **s))
    return sonuc


@router.get("/panel/arizalar", response_model=list[ArizaKaydi], summary="Açık kırık/kirli bildirimleri")
def arizalar(db: Session = Depends(get_db)):
    """Açık kırık/kirli bildirimleri, aynı kap ve aynı arıza için TEK satır (PK-43).
    2+ farklı kişi bildirdiyse ya da fotoğraf varsa öncelikli sayılır ve listenin başına gelir."""
    kayitlar = db.scalars(
        select(Bildirim)
        .where(Bildirim.tur.in_(ARIZA_TURLERI), Bildirim.durum == "acik")
        .order_by(Bildirim.tarih.desc())
    ).all()
    gruplar: dict[tuple[int, str], list[Bildirim]] = {}
    for b in kayitlar:
        gruplar.setdefault((b.kap_id, b.tur), []).append(b)

    fotolu = set(db.scalars(select(Foto.bildirim_id).where(Foto.bildirim_id.in_([b.id for b in kayitlar]))))
    sonuc = []
    for grup in gruplar.values():
        en_yeni = grup[0]
        notlar = [b.not_metni for b in grup if b.not_metni]
        kisi = len({b.cihaz_izi for b in grup})
        foto_idler = [b.id for b in grup if b.id in fotolu][:1]
        sonuc.append(ArizaKaydi(
            id=en_yeni.id, kap_kod=en_yeni.kap.kod, kap_aciklama=en_yeni.kap.aciklama,
            lokasyon=en_yeni.kap.lokasyon.ad, tur=en_yeni.tur,
            not_metni=" · ".join(dict.fromkeys(notlar)) or None, tarih=en_yeni.tarih,
            oncelikli=kisi >= 2, foto_var=bool(foto_idler), bildiren_sayisi=kisi, foto_idler=foto_idler,
        ))
    sonuc.sort(key=lambda a: not a.oncelikli)  # öncelikliler üstte, kendi içinde yeni → eski
    return sonuc


@router.patch("/bildirim/{bildirim_id}/coz", summary="Arızayı çözüldü olarak kapat")
def ariza_coz(bildirim_id: int, db: Session = Depends(get_db)):
    """Arızayı kapatır. Aynı kaptaki aynı türden diğer açık bildirimler de kapanır."""
    b = db.get(Bildirim, bildirim_id)
    if b is None or b.tur not in ARIZA_TURLERI:
        raise HTTPException(status_code=404, detail="Arıza kaydı bulunamadı")
    acik = db.scalars(
        select(Bildirim).where(Bildirim.kap_id == b.kap_id, Bildirim.tur == b.tur, Bildirim.durum == "acik")
    ).all()
    for kayit in acik:
        kayit.durum = "cozuldu"
    db.commit()
    return {"mesaj": f"{b.kap.kod} için {len(acik)} {b.tur} bildirimi çözüldü olarak kapatıldı"}


@router.post("/kap", response_model=KapOzet, status_code=201, summary="Yeni kap ekle")
def kap_ekle(veri: KapEkle, db: Session = Depends(get_db), _: Kullanici = Depends(belediye_gerekli)):
    lokasyon = db.get(Lokasyon, veri.lokasyon_id)
    if lokasyon is None:
        raise HTTPException(status_code=404, detail="Bölge bulunamadı")

    # PK-58: Aynı noktaya (5 m içine) aynı türde ikinci aktif kap eklenmesin
    from routers.veteriner import mesafe_m
    for k in db.scalars(select(Kap).where(Kap.aktif.is_(True), Kap.lokasyon_id == lokasyon.id, Kap.enlem.is_not(None))):
        if k.tur == veri.tur and k.hayvan == veri.hayvan and mesafe_m(veri.enlem, veri.boylam, k.enlem, k.boylam) <= 5:
            raise HTTPException(status_code=409, detail=f"Bu noktada aynı türde bir kap zaten var: {k.kod}")

    # Bölge önekine göre sıradaki kod: HB-001, HB-002 ...
    mevcut = set(db.scalars(select(Kap.kod).where(Kap.kod.like(f"{lokasyon.kod_on}-%"))))
    sira = 1
    while f"{lokasyon.kod_on}-{sira:03d}" in mevcut:
        sira += 1

    kap = Kap(
        kod=f"{lokasyon.kod_on}-{sira:03d}", lokasyon_id=lokasyon.id, aciklama=veri.aciklama.strip(),
        tur=veri.tur, hayvan=veri.hayvan, enlem=round(veri.enlem, 6), boylam=round(veri.boylam, 6),
    )
    db.add(kap)
    db.commit()
    db.refresh(kap)
    return kap_ozet(db, kap)


@router.patch("/kap/{kod}/hayvan", response_model=KapOzet, summary="Kabın kimin için olduğunu değiştir (kedi/köpek/ortak)")
def kap_hayvan(kod: str, veri: HayvanIstek, db: Session = Depends(get_db)):
    """PK-56: Kedi ve köpek mamaları farklı; kap etiketi doğru olsun ki gönüllü doğru mamayı koysun."""
    kap = kap_bul(db, kod)
    kap.hayvan = veri.hayvan
    db.commit()
    return kap_ozet(db, kap)


@router.patch("/kap/{kod}/sponsor", response_model=KapOzet, summary="Kabın sponsorunu yaz ya da kaldır")
def kap_sponsor(kod: str, veri: SponsorIstek, db: Session = Depends(get_db)):
    """PK-61: Kabı destekleyen kurum (ör. bir mama markası) QR sayfasında teşekkürle gösterilir."""
    kap = kap_bul(db, kod)
    kap.sponsor = (veri.sponsor or "").strip() or None
    db.commit()
    return kap_ozet(db, kap)


@router.patch("/kap/{kod}/pasif", summary="Kabı kaldır (pasifleştir)")
def kap_pasiflestir(kod: str, db: Session = Depends(get_db)):
    """PK-29: Kabı kaldırır (pasif yapar). Geçmiş bildirimler silinmez, kap harita ve listeden çıkar."""
    kap = db.scalar(select(Kap).where(Kap.kod == kod.upper(), Kap.aktif.is_(True)))
    if kap is None:
        raise HTTPException(status_code=404, detail="Kap bulunamadı")
    kap.aktif = False
    db.commit()
    return {"mesaj": f"{kap.kod} kaldırıldı"}


# ---------- PK-39: Belediye personeli yetkisi ----------
@router.get("/panel/personel", response_model=list[PersonelKaydi], summary="Belediye personeli listesi")
def personel_listesi(db: Session = Depends(get_db)):
    kisiler = db.scalars(select(Kullanici).where(Kullanici.rol == "belediye").order_by(Kullanici.ad)).all()
    return [PersonelKaydi(ad=k.ad, email=k.email, rol=k.rol) for k in kisiler]


@router.patch("/panel/personel", response_model=PersonelKaydi, summary="Kayıtlı bir gönüllüye belediye yetkisi ver ya da geri al")
def personel_yetkisi(istek: PersonelIstek, db: Session = Depends(get_db),
                     ben: Kullanici = Depends(belediye_gerekli)):
    """Şifre burada belirlenmez: kişi önce /gonullu sayfasından kendi şifresiyle kayıt olur,
    sonra belediye personeli onu e-postasıyla yetkilendirir."""
    kisi = db.scalar(select(Kullanici).where(func.lower(Kullanici.email) == istek.email.lower()))
    if kisi is None:
        raise HTTPException(status_code=404, detail="Bu e-postayla kayıtlı kimse yok. Önce /gonullu sayfasından kayıt olmalı.")
    if kisi.id == ben.id and istek.rol != "belediye":
        raise HTTPException(status_code=400, detail="Kendi belediye yetkinizi kaldıramazsınız")
    kisi.rol = istek.rol
    db.commit()
    return PersonelKaydi(ad=kisi.ad, email=kisi.email, rol=kisi.rol)


# ---------- PK-40: Veri temizliği ----------
@router.post("/panel/temizlik", summary="Eski bildirimleri ve fotoğrafları temizle")
def temizlik(db: Session = Depends(get_db)):
    """90 günden eski doluluk bildirimleri ve çözülmüş arızalar, 30 günden eski çözülmüş
    arıza fotoğrafları silinir. Açık arızalara ve son doldurulma kayıtlarına dokunulmaz.
    Site her açıldığında da kendiliğinden çalışır."""
    from temizlik import eski_verileri_temizle
    return eski_verileri_temizle(db).sozluk()


# ---------- PK-41: Mama/su doldurma istatistikleri (grafikler için) ----------
@router.get("/panel/doldurma", response_model=DoldurmaIstatistigi, summary="Bölgelere ve günlere göre mama/su doldurma sayıları")
def doldurma_istatistigi(
    gun: int = Query(14, ge=1, le=90, description="Kaç günlük veri"),
    lokasyon_id: int | None = Query(None, description="Yalnızca bu bölge (boşsa hepsi)"),
    db: Session = Depends(get_db),
):
    """"Doldurdum" bildirimlerinden hesaplanır. İçeriği yazılmamış eski kayıtlar (yalnız mama ya da
    yalnız su kabı) kabın türüne göre sayılır."""
    bugun = simdi_utc().date()
    baslangic = bugun - timedelta(days=gun - 1)
    sorgu = (select(Bildirim.tarih, Bildirim.icerik, Kap.tur, Lokasyon.id, Lokasyon.ad)
             .join(Kap, Kap.id == Bildirim.kap_id).join(Lokasyon, Lokasyon.id == Kap.lokasyon_id)
             .where(Bildirim.tur == "dolduruldu", Bildirim.tarih >= datetime.combine(baslangic, time.min)))
    if lokasyon_id is not None:
        sorgu = sorgu.where(Lokasyon.id == lokasyon_id)

    bolgeler = {l.ad: {"mama": 0, "su": 0} for l in db.scalars(select(Lokasyon).order_by(Lokasyon.id))
                if lokasyon_id is None or l.id == lokasyon_id}
    gunluk = {(baslangic + timedelta(days=i)).isoformat(): {"mama": 0, "su": 0} for i in range(gun)}
    for tarih, icerik, kap_turu, _lid, bolge_adi in db.execute(sorgu):
        icerik = icerik or ("su" if kap_turu == "su" else "mama")
        bolgeler[bolge_adi][icerik] += 1
        anahtar = tarih.date().isoformat()
        if anahtar in gunluk:
            gunluk[anahtar][icerik] += 1
    return DoldurmaIstatistigi(
        gun_sayisi=gun,
        bolgeler=[BolgeDoldurma(bolge=ad, **s) for ad, s in bolgeler.items()],
        gunluk=[GunlukDoldurma(gun=g, **s) for g, s in gunluk.items()],
    )


# ---------- PK-42: Şifre sıfırlama bağlantısı ----------
@router.post("/panel/sifre-baglantisi", response_model=SifirlamaBaglantisi,
             summary="Şifresini unutan kişi için sıfırlama bağlantısı oluştur")
def sifre_baglantisi(istek: PersonelIstek, request: Request, db: Session = Depends(get_db)):
    """Belediye personeli, şifresini unutan bir gönüllü ya da personel için 1 saat geçerli bağlantı
    oluşturur ve kişiye iletir. Yeni şifreyi kişi kendisi belirler; belediye şifreyi hiç görmez."""
    kisi = db.scalar(select(Kullanici).where(func.lower(Kullanici.email) == istek.email.lower()))
    if kisi is None:
        raise HTTPException(status_code=404, detail="Bu e-postayla kayıtlı kimse yok")
    baglanti = f"{str(request.base_url).rstrip('/')}/sifre-yenile#{sifirlama_tokeni_uret(kisi)}"
    return SifirlamaBaglantisi(ad=kisi.ad, email=kisi.email, baglanti=baglanti, gecerlilik="1 saat, tek kullanımlık")
