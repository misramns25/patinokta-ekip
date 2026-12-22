# PatiKap – QR Kodlu Sokak Hayvanı Mama Kabı Takip Sistemi

> Programlama 2 dönem projesi · Belediye ve gönüllüleri tek çatı altında buluşturan mama ve su kabı takip sistemi

**Proje yönetimi:** [Jira – PatiKap (PK)](https://misramns25.atlassian.net/jira/software/projects/PK/boards/34/backlog) · **Kod:** [GitHub – patinokta-ekip](https://github.com/misramns25/patinokta-ekip)

**Proje planı:** [`patikap.md`](patikap.md) (projenin başında hazırlanan plan: amaç, kapsam, görev dağılımı, sprintler)

**Sayfalar:** `/kap/HB-001` (QR sayfası) · `/harita` (herkese açık harita) · `/panel` (belediye paneli) · `/docs` (API belgesi)

## İçindekiler

1. [Proje Hakkında](#1-proje-hakkında)
2. [Hedef Kitle ve Roller](#2-hedef-kitle-ve-roller)
3. [Kullanılan Teknolojiler](#3-kullanılan-teknolojiler)
4. [Akış Şemaları](#4-akış-şemaları)
5. [Veritabanı Tasarımı](#5-veritabanı-tasarımı)
6. [API Uç Noktaları](#6-api-uç-noktaları)
7. [Ekip ve Görev Dağılımı](#7-ekip-ve-görev-dağılımı)
8. [Sprint Planı ve Jira Görevleri](#8-sprint-planı-ve-jira-görevleri)
9. [Git ve Jira Çalışma Kuralları](#9-git-ve-jira-çalışma-kuralları)
10. [Kurulum](#10-kurulum)
11. [Maliyet ve Kazanç Modeli](#11-maliyet-ve-kazanç-modeli)

---

## 1. Proje Hakkında

**Sorun:** İzmir'de Buca Hasanağa Bahçesi ve diğer pilot bölgelerdeki mama kaplarının boş, kırık ya da kirli olduğu zamanında fark edilmiyor. Bazı kaplar günlerce boş kalırken bazılarına aynı gün birden fazla gönüllü gidiyor. Belediye ile gönüllüler arasında ortak bir iletişim kanalı yok.

**Çözüm:** Her kabın üzerinde o kaba özel bir QR kod bulunur. Vatandaş QR'ı okutur ve **uygulama indirmeden** kabı tek dokunuşla işaretler:

| Buton | Anlamı | Kime gider |
|---|---|---|
| 🟢 Dolu | Kapta mama var | Gönüllülere bilgi |
| 🔴 Boş | Kap doldurulmalı | Gönüllülere |
| ⚠️ Kırık | Kap değiştirilmeli | Belediyenin arıza listesine |
| 🧽 Kirli | Kap temizlenmeli | Belediyenin arıza listesine |
| 🥣 Mamayı / Suyu doldurdum | Kabı az önce doldurdum | O içerik dolu görünür, "son doldurulma" zamanı sayfada yazar |

**Mama ve su ayrı takip edilir.** Mama+su kabında QR sayfası iki ayrı durum kutusu ve iki ayrı buton satırı gösterir (🍖 Mama, 💧 Su). Biri boşsa kap haritada boş görünür; panel "Mama bitmiş" ve "Su bitmiş" sayılarını ayrı verir.

**Amaçlar:**

- Her kabın son durumunu herkes için görünür kılmak
- Bildirimi 10 saniyenin altında, uygulama indirmeden yaptırmak
- Herkese açık bir haritada tüm kapları duruma göre renkli göstermek
- Belediyeye boş, arızalı ve 48 saattir bildirim almayan (kritik) kapları tek ekranda gösteren bir panel sunmak
- Yeni kapları haritaya tıklayarak ekleyip QR etiketini panelden indirmek
- Gönüllülerin "doldurdum" kaydıyla aynı kaba gereksiz ziyareti azaltmak

## 2. Hedef Kitle ve Roller

| Rol | Kim | Yapabilecekleri |
|---|---|---|
| Anonim kullanıcı | Parkı kullanan her vatandaş | Kabın durumunu görür, boş/dolu/kırık/kirli bildirir, "Ben doldurdum" der, not ekler |
| Gönüllü | Kayıtlı hayvanseverler | Yukarıdakilere ek olarak kendi bildirim geçmişini görür |
| Belediye personeli | Veteriner İşleri, Park ve Bahçeler | Haritaya tıklayarak kap ekler, QR etiketini indirir, arızaları kapatır, rapor alır |

## 3. Kullanılan Teknolojiler

| Katman | Teknoloji |
|---|---|
| Backend | Python, FastAPI, Uvicorn, SQLAlchemy, Pydantic |
| Veritabanı | PostgreSQL |
| Kimlik doğrulama | JWT (PyJWT), PBKDF2-SHA256 şifre özeti |
| Frontend | HTML, CSS, JavaScript (fetch API), Leaflet.js + OpenStreetMap |
| QR üretimi | Python `qrcode` kütüphanesi |
| Proje yönetimi | Jira (Scrum, 2 haftalık sprintler) |
| Sürüm kontrolü | Git, GitHub (GitHub for Atlassian ile Jira'ya bağlı) |
| Geliştirme ortamı | Visual Studio Code |
| Yapay zekâ desteği | Claude, ChatGPT |

## 4. Akış Şemaları

### 4.1 Kullanıcı akışı (QR'dan bildirime)

```mermaid
flowchart TD
    A(["Vatandaş kabın yanına gelir"]) --> B["QR kodu telefonla okutur"]
    B --> C["Kap sayfası açılır<br/>kap adı, son durum, son güncelleme"]
    C --> D{"Ne bildiriyor?"}

    D -->|"Dolu / Boş"| E["Doluluk bildirimi"]
    D -->|"Kırık / Kirli"| F["Arıza bildirimi<br/>isteğe bağlı fotoğraf ve not"]

    E --> G{"Aynı cihazdan son 10 dk<br/>içinde bildirim var mı?"}
    F --> G
    G -->|"Evet"| H["Uyarı: 10 dakika sonra<br/>tekrar deneyin"]
    G -->|"Hayır"| I[("Bildirim PostgreSQL'e<br/>kaydedilir")]

    I --> J["Teşekkür mesajı gösterilir"]
    I --> K{"Bildirim türü?"}

    K -->|"Boş"| L["Kap panelde ve haritada<br/>kırmızı görünür"]
    L --> M["Biri kabı doldurur"]
    M --> N["'Ben doldurdum' butonuna basar"]
    N --> O(["Kap yeşil / dolu görünür"])

    K -->|"Kırık / Kirli"| P["Belediye arıza listesine düşer"]
    P --> Q{"2 farklı cihazdan<br/>bildirildi mi?"}
    Q -->|"Evet"| R["Öncelikli olarak işaretlenir"]
    Q -->|"Hayır"| S["Normal öncelik"]
    R --> T["Personel kabı onarır / temizler"]
    S --> T
    T --> U(["Panelde 'çözüldü' olarak kapatılır"])

    K -->|"Dolu"| V(["Kap durumu güncellenir"])
```

### 4.2 Sistem mimarisi

```mermaid
flowchart LR
    QR["QR etiketi<br/>patikap.com/kap/HB-001"] -->|"okutulur"| TEL["Vatandaş / gönüllü telefonu<br/>kap.html"]
    PANEL["Belediye paneli<br/>panel.html"]
    HARITA["Herkese açık harita<br/>harita.html + Leaflet"]

    TEL -->|"HTTPS"| NGINX["Nginx<br/>HTTPS + ters vekil"]
    HARITA -->|"HTTPS"| NGINX
    PANEL -->|"HTTPS + JWT"| NGINX
    NGINX --> API["FastAPI<br/>REST API, iş kuralları"]
    API -->|"SQLAlchemy"| DB[("PostgreSQL")]
    API -->|"GET /api/kap/{kod}/qr"| QRGEN["qrcode kütüphanesi<br/>QR etiketi üretir"]
    QRGEN -.->|"basılır, kaba yapıştırılır"| QR
```

### 4.3 Geliştirme akışı (Jira → VS Code → GitHub)

```mermaid
flowchart LR
    J1["Jira'da görev<br/>PK-12"] --> J2["Görevi kendine ata<br/>'Devam ediyor'"]
    J2 --> V1["VS Code'da dal aç<br/>feature/PK-12-bildirim"]
    V1 --> V2["Kodu yaz ve test et"]
    V2 --> V3["Commit: 'PK-12 ...'<br/>ve push"]
    V3 --> G1["GitHub'da pull request<br/>başlıkta PK-12"]
    G1 --> G2{"Lider inceledi mi?"}
    G2 -->|"Düzeltme gerekli"| V2
    G2 -->|"Onaylandı"| G3["main dalına birleştir"]
    G3 --> J3(["Jira'da PK-12<br/>'Tamamlandı'"])
```

## 5. Veritabanı Tasarımı

```mermaid
erDiagram
    LOKASYON ||--o{ KAP : "içerir"
    KAP ||--o{ BILDIRIM : "alır"
    KULLANICI |o--o{ BILDIRIM : "yapar"

    LOKASYON {
        int id PK
        varchar ad "Buca – Hasanağa Bahçesi"
        varchar kod_on UK "HB"
        numeric enlem
        numeric boylam
    }
    KAP {
        int id PK
        varchar kod UK "HB-001"
        int lokasyon_id FK
        varchar aciklama
        varchar tur "mama | su | mama_su"
        numeric enlem
        numeric boylam
        boolean aktif
    }
    KULLANICI {
        int id PK
        varchar ad
        varchar email UK
        varchar sifre_hash
        varchar rol "gonullu | belediye"
    }
    BILDIRIM {
        int id PK
        int kap_id FK
        int kullanici_id FK "anonimse bos"
        varchar tur "bos | dolu | kirik | kirli | dolduruldu"
        text not_metni
        varchar foto_yolu
        varchar cihaz_izi
        varchar durum "acik | cozuldu"
        timestamp tarih
    }
```

Kabın anlık durumu ayrı bir sütunda tutulmaz; `backend/durum.py` bildirimlerden hesaplar, böylece geçmiş kayıtlar korunur. Lokasyon bir bölgedir (ör. Buca – Hasanağa Bahçesi); `kod_on` o bölgedeki kap kodlarının önekidir.

## 6. API Uç Noktaları

Canlı ve denenebilir belge: **https://patikap.onrender.com/docs** (Swagger; kim neyi kullanır, giriş nasıl yapılır, hata kodları orada da yazılı). Okumaya uygun sürüm: `/api-belgesi`.

**Giriş gerektiren uçlar:** önce `POST /api/auth/giris` ile token alınır, sonra her isteğe `Authorization: Bearer <token>` başlığı eklenir.

| Metot | Adres | Yetki | İşlev |
|---|---|---|---|
| GET | `/api/kap/{kod}` | Herkes | Kap bilgisi, doluluk, son doldurulma, açık arızalar |
| POST | `/api/kap/{kod}/bildirim` | Herkes | `bos`, `dolu`, `kirik`, `kirli` veya `dolduruldu`; doluluk bildiriminde `icerik`: `mama` / `su` (mama+su kabında zorunlu) |
| GET | `/api/kaplar` | Herkes | Harita için tüm kaplar, konumları ve renk durumu |
| GET | `/api/lokasyonlar` | Herkes | Bölgeler ve harita merkezleri |
| GET | `/api/kap/{kod}/qr` | Herkes | Yazdırılabilir QR etiketi (PNG) |
| POST | `/api/auth/kayit` | Herkes | Gönüllü kaydı (her zaman `gonullu` rolüyle) |
| POST | `/api/auth/giris` | Herkes | Giriş, JWT döner |
| GET | `/api/panel/rapor` | Belediye | Toplam, dolu, boş, bilinmiyor, açık arıza, kritik, son 24 saat |
| GET | `/api/panel/bolgeler` | Belediye | Bölge bölge: kap, dolu, boş, mama/su bitmiş, açık arıza, kritik, son 7 gün bildirim ve doldurma, son bildirim |
| GET / PATCH | `/api/panel/personel` | Belediye | Personel listesi / kayıtlı bir gönüllüye belediye yetkisi ver |
| GET | `/api/panel/doldurma?gun=14&lokasyon_id=` | Belediye | Bölgelere ve günlere göre mama/su doldurma sayıları (grafikler) |
| POST | `/api/panel/sifre-baglantisi` | Belediye | Şifresini unutan kişi için 1 saatlik sıfırlama bağlantısı |
| PUT | `/api/auth/ben/takip` | Gönüllü | Takip ettiğim bölgeyi kaydet / bırak |
| GET | `/api/auth/ben/katki` | Gönüllü | Katkılarım: bu ayki doldurma, kontrol, arıza, gün serisi |
| POST | `/api/auth/sifre-yenile` | Bağlantıyı alan kişi | Bağlantıdaki anahtarla yeni şifre belirle |
| POST | `/api/panel/temizlik` | Belediye | Eski bildirimleri ve fotoğrafları temizle |
| GET | `/api/panel/arizalar` | Belediye | Açık kırık/kirli bildirimleri, öncelikliler üstte |
| PATCH | `/api/bildirim/{id}/coz` | Belediye | Arızayı (o kaptaki aynı türden tüm açık kayıtlarla) kapatır |
| POST | `/api/kap` | Belediye | Yeni kap ekler, sıradaki kodu (HB-004 gibi) kendisi verir |

**İş kuralları** (`backend/durum.py`, `backend/routers/kap.py`)

- Aynı cihaz aynı kabın aynı içeriği (mama, su ya da arıza) için 10 dakikada en fazla 1 bildirim yapabilir
- **Tekrar eden bildirim kaydedilmez:** aynı içerik için aynı doluluk durumu 30 dakika içinde ikinci kez kaydedilmez; aynı kişi aynı açık arızayı tekrar bildiremez; 2 kişiyle doğrulanmış arızaya yeni kayıt açılmaz
- **Fotoğraf sınırı:** bir bildirime 1, aynı kabın aynı açık arızasına toplam 1 fotoğraf (en fazla 5 MB, 1024 px'e küçültülür)
- **Yanlış alarm koruması:** tek kişinin fotoğrafsız kırık/kirli bildirimi haritanın rengini değiştirmez; ikinci bir kişi aynı kabı bildirince ya da fotoğraf eklenince doğrulanır. Belediye panelinde "Doğrulanmadı" etiketiyle yine görünür
- **Veri temizliği:** 90 günden eski doluluk bildirimleri ve çözülmüş arızalar, 30 günden eski çözülmüş arıza fotoğrafları site açılırken silinir; açık arızalar ve her kabın son doldurulma kaydı korunur (cihaz, IP'nin SHA-256 özetiyle tanınır; ham IP saklanmaz).
- "Dolu" veya "Ben doldurdum" bilgisi 24 saatten eskiyse kap "bilinmiyor" görünür.
- Son bildirimi 48 saatten eski olan kap **kritik** sayılır; hiç bildirimi olmayan yeni kap "bilinmiyor" (gri) görünür.
- Haritadaki renk önceliği: kritik › kırık/kirli › boş › dolu › bilinmiyor.
- Aynı kap ve arıza türü için 2 farklı cihazdan bildirim gelirse panelde öncelikli (kırmızı satır) görünür.
- Belediye hesabı web'den açılamaz; `scripts/yonetici_olustur.py` ile oluşturulur.

## 7. Ekip ve Görev Dağılımı

| Üye | Rol | Sorumluluk |
|---|---|---|
| Mısra Mansuroğlu | Ekip lideri, test, sunum | Jira sprintleri, GitHub düzeni, PR onayı, testler, yayına alma, rapor ve sunum |
| Uğur | Backend | FastAPI servisleri, JWT, iş kuralları |
| Nihal | Veritabanı | PostgreSQL şeması, örnek veri, QR betiği, temsili QR etiketleri, yedekleme |
| Esmanur | Frontend | QR sayfası, giriş ekranı, panel, harita |

## 8. Sprint Planı ve Jira Görevleri

Jira proje anahtarı: **PK** · Sprint süresi: 2 hafta

### Sprint 1 – Analiz ve kurulum

| Görev | Açıklama | Sorumlu |
|---|---|---|
| PK-1 | Proje gereksinimlerini ve kullanıcı rollerini belirle | Mısra |
| PK-2 | GitHub deposunu, dal kurallarını ve Jira–GitHub bağlantısını kur | Mısra |
| PK-3 | PostgreSQL şemasını (lokasyon, kap, kullanici, bildirim) oluştur | Nihal |
| PK-4 | Hasanağa Bahçesi için örnek lokasyon ve kap verisini hazırla | Nihal |
| PK-5 | QR sayfası ve yönetim paneli ekran taslaklarını çiz | Esmanur |
| PK-6 | FastAPI proje iskeletini kur ve PostgreSQL bağlantısını yap | Uğur |

### Sprint 2 – Temel akış (QR → bildirim → veritabanı)

| Görev | Açıklama | Sorumlu |
|---|---|---|
| PK-7 | Kap bilgisi ve son durumunu dönen GET /api/kap/{kod} servisini yaz | Uğur |
| PK-8 | Boş/dolu/kırık/kirli bildirimini kaydeden POST servisini yaz | Uğur |
| PK-9 | kap.html sayfasını mobil uyumlu dört butonla hazırla | Esmanur |
| PK-10 | kap.html'i API'ye bağla ve bildirim sonrası teşekkür mesajı göster | Esmanur |
| PK-11 | Her kap için QR görseli üreten qr_uret.py betiğini yaz | Nihal |
| PK-12 | QR okut → bildirim → veritabanı akışını uçtan uca test et | Mısra |

### Sprint 3 – Roller ve belediye paneli

| Görev | Açıklama | Sorumlu |
|---|---|---|
| PK-13 | Gönüllü kaydı ve JWT ile giriş servisini yaz | Uğur |
| PK-14 | Panel servislerini yalnızca belediye rolüne açan yetki kontrolünü ekle | Uğur |
| PK-15 | giris.html ve panel.html sayfalarını hazırla | Esmanur |
| PK-16 | Panelde durum filtresini ve arıza listesini göster | Esmanur |
| PK-17 | Arızayı "çözüldü" olarak kapatan PATCH servisini yaz | Uğur |
| PK-18 | "Doldurdum" kaydını ve kabın durum hesaplamasını doğrula | Nihal |

### Sprint 4 – Tamamlama ve yayına alma

| Görev | Açıklama | Sorumlu |
|---|---|---|
| PK-19 | Kapları Leaflet haritasında duruma göre renkli noktalarla göster | Esmanur |
| PK-20 | 10 dakika spam kuralını ve 24 saat eskime kuralını uygula | Uğur |
| PK-21 | pytest ile API testlerini yaz (404, 429, 401 durumları dahil) | Mısra |
| PK-22 | Siteyi sunucuya yükle, alan adı ve HTTPS'i ayarla | Mısra |
| PK-23 | Temsili QR etiketlerini hazırla (sunum için; sahaya gerçek kap konmuyor) | Nihal |
| PK-24 | Sene sonu raporunu ve sunum videosunu hazırla | Mısra |

### Ek görevler (proje sırasında eklendi)

| Görev | Açıklama | Alan |
|---|---|---|
| PK-25 | Arıza bildirimine fotoğraf yükleme servisini yaz | Uğur |
| PK-26 | Giriş yapmış gönüllünün bildirimlerini kendi hesabına kaydet ve geçmişini döndür | Uğur |
| PK-27 | Sitenin tanıtım (giriş) sayfasını hazırla | Esmanur |
| PK-28 | Gönüllü kayıt/giriş ekranını ve QR sayfasına fotoğraf seçmeyi ekle | Esmanur |
| PK-29 | Kap ekleme/kaldırma ve deneme verisini temizleme betiği | Nihal |
| PK-30 | Veritabanı yedekleme ve 30 günlük yenileme planı | Nihal |
| PK-31 | Mama ve suyu ayrı takip et | Ortak (backend + frontend) |
| PK-32 | Bölge istatistikleri servisi (GET /api/istatistik) | Uğur |
| PK-33 | Bölge istatistikleri sayfası (istatistik.html) | Esmanur |
| PK-34 | Rapor sorguları ve indeksler (db/raporlar.sql) | Nihal |
| PK-35 | Turkuaz–kahverengi tema ve mama kabı simgeli butonlar | Ortak (frontend) |
| PK-36 | Belediye panelinde bölge istatistikleri (GET /api/panel/bolgeler) | Ortak (backend + frontend) |
| PK-37 | Bölge istatistiklerini CSV (Excel) olarak indirme | Uğur |
| PK-38 | Belediye panelinde "şu an durum" grafiği (boş kap oranı, açık arıza) | Esmanur |
| PK-39 | Panelden belediye personeli yetkisi verme | Ortak (backend + frontend) |
| PK-40 | Yanlış alarm koruması, mama/su son doldurulma, veri temizliği | Ortak |
| PK-41 | Belediye paneline mama/su doldurma grafikleri | Ortak (backend + frontend) |
| PK-42 | Şifremi unuttum: sıfırlama bağlantısı ve yönetici kurtarma | Ortak (backend + frontend) |
| PK-43 | Arıza fotoğrafı panelde, fotoğraf sınırı, tekrar eden bildirimlerin engellenmesi | Ortak (backend + frontend) |
| PK-44 | Gönüllü: giriş sonrası yakınımdaki kaplar haritası, yol tarifi | Ortak (frontend) |
| PK-45 | Düzenli gönüllüler: takip edilen bölge, katkılarım, bugün kimse bakmadı uyarısı | Ortak (backend + frontend) |
| PK-46 | Tanıtım sayfasında kedi maskotu (marka yüzü), API bağlantısı kaldırıldı | Ortak (frontend) |
| PK-47 | Gönüllü simgesi turuncu kedi oldu | Ortak (frontend) |
| PK-48 | Tombul maskot, altın Z madalyon, kedili adım simgeleri | Ortak (frontend) |
| PK-49 | Bağış: bağış sözü sayfası, belediye panelinde bağış listesi, toplamlar | Ortak (backend + frontend + veritabanı) |
| PK-50 | Hata düzeltmeleri: harita yüklenmezse sayfa çökmesin, anlaşılır hata mesajları, tek tip önbellek sürümü | Ortak (frontend) |
| PK-51 | Maskot ailesi: beyaz yavru ve yatan tekir-beyaz kedi | Ortak (frontend) |
| PK-52 | Veteriner ve yardımlaşma ağı: gönüllü veterinerler (şu an açık mı), yardım çağrısı, "ben götürüyorum", veteriner bağışı | Ortak (backend + frontend + veritabanı) |
| PK-53 | Mama kabı kedilerin arasında, kediler yakınlaştırıldı | Ortak (frontend) |
| PK-54 | Beklenen bağış tahmini: geçmiş teslim oranı (Bayes düzeltmeli) ve söz yaşına göre fire payı, %80 aralık | Ortak (backend + frontend) |
| PK-55 | Maskot ailesine Alman kurdu | Ortak (frontend) |
| PK-56 | Kedi / köpek / ortak kap ayrımı: QR sayfasında doğru mama uyarısı, haritada filtre, panelde değiştirme | Ortak (backend + frontend + veritabanı) |
| PK-57 | Menüde 'Gönüllü veteriner ol' (gönüllü veteriner başvurusu, belediye onayı), ana sayfada 'Veterinere ulaş' butonu; Alman kurdu kullanıcıya bakıyor | Ortak (backend + frontend) |
| PK-58 | Çakışmaları önleme (aynı hayvana tek çağrı, aynı anda tek üstlenen, aynı telefonla tek veteriner, çift bağış ve aynı noktaya ikinci kap engeli) ve yardım çağrısı kayıt geçmişi | Ortak (backend + frontend + veritabanı) |
| PK-59 | QR okutan girişsiz kullanıcılar için veteriner hizmeti: açtığım çağrılar, veterinerin aktifliği ve tedavi geçmişi, izinle herkese açık telefon | Ortak (backend + frontend) |
| PK-60 | Herkese açık etki raporu (/etki): doldurma, kontrol, veterinere ulaşan, bağış, gönüllü, bölgeler | Ortak (backend + frontend) |
| PK-61 | Kap sponsorluğu: QR sayfasında teşekkür, panelden giriş, etki sayfasında liste | Ortak (backend + frontend + veritabanı) |
| PK-62 | Belediye panelinden tüm verinin yedeği (şifre/cihaz izi/fotoğraf hariç) | Ortak (backend + frontend) |
| PK-63 | KVKK aydınlatma metni ve formlarda bağlantı | Ortak (frontend) |
| PK-64 | Telefona yüklenebilir site (PWA) ve yeni çağrı bildirimi | Ortak (frontend) |
| PK-65 | QR ile gelen kişi bildirimden sonra ana sayfaya yönlendirilir ve karşılanır | Ortak (frontend) |
| PK-66 | GitHub Actions: her gönderimde testler, siteyi uyanık tutma | Ortak (DevOps) |
| PK-67 | Gönüllü veteriner hesabı: başvuru ve giriş, kendisine gelen çağrılar, teslim aldım, profil ve müsaitlik | Ortak (backend + frontend + veritabanı) |

PK-32 ve PK-33 iptal edildi: bölge istatistikleri PK-36 ile belediye paneline eklendi.

Görevlerin güncel durumu (kimin tamamladığı dahil) `PROJE_DURUMU.md` dosyasında ve Jira'da.

## 9. Git ve Jira Çalışma Kuralları

- `main` dalına doğrudan commit atılmaz.
- Her görev kendi dalında yapılır: `feature/PK-<numara>-<kisa-ad>`
- Commit mesajı görev numarasıyla başlar: `PK-8 bildirim servisi eklendi`
- Pull request başlığında görev numarası olur, lider onaylayınca birleştirilir.
- Smart Commit örneği: `PK-8 #comment spam kontrolü eklendi #time 2h`
- GitHub ve Jira hesaplarında aynı e-posta kullanılır.

## 10. Kurulum

```bash
git clone https://github.com/<ekip>/patikap.git
cd patikap/backend
python -m venv venv
venv\Scripts\activate            # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt

copy .env.example .env           # macOS/Linux: cp .env.example .env  → içini düzenleyin

createdb patikap
psql -d patikap -f ../db/schema.sql
psql -d patikap -f ../db/ornek_veri.sql

cd ..
python scripts/yonetici_olustur.py   # belediye hesabı (şifre ekranda görünmez)
cd backend
uvicorn main:app --reload
```

Ardından: `http://localhost:8000/harita`, `http://localhost:8000/panel`, `http://localhost:8000/kap/HB-001`, `http://localhost:8000/docs`

Testler (PostgreSQL gerekmez, geçici SQLite kullanır): `backend` klasöründe `pytest -q` → 60 test

Proje klasör yapısı:

```
patikap/
├── backend/
│   ├── main.py            sayfa yönlendirmeleri ve uygulama
│   ├── database.py        veritabanı bağlantısı
│   ├── models.py          tablolar (SQLAlchemy)
│   ├── schemas.py         istek/yanıt modelleri (Pydantic)
│   ├── durum.py           kap durumu kuralları
│   ├── auth.py            şifre özeti, JWT, yetki kontrolü
│   ├── qr.py              QR etiketi üretimi
│   ├── routers/           kap.py (herkese açık), giris.py, panel.py (belediye)
│   └── tests/             pytest testleri
├── frontend/
│   ├── kap.html           QR sayfası
│   ├── harita.html        herkese açık harita
│   ├── panel.html         belediye paneli
│   ├── css/  js/
├── db/                    schema.sql, ornek_veri.sql
├── scripts/               qr_uret.py, yonetici_olustur.py
└── README.md
```

### Yayına alma (Render)

Depodaki `render.yaml`, Render'da web servisini ve PostgreSQL veritabanını birlikte kurar.

1. render.com'da GitHub hesabıyla oturum açın.
2. **New → Blueprint** seçin, `patinokta-ekip` deposunu bağlayın.
3. Sorulan iki değeri girin: `YONETICI_EMAIL` (belediye girişi e-postası) ve `YONETICI_SIFRE` (en az 8 karakter).
4. **Apply** deyin. Birkaç dakika sonra site `https://patikap-xxxx.onrender.com` gibi bir adreste açılır.

Uygulama ilk açılışta tabloları, İzmir pilot bölgelerini ve (`ORNEK_VERI=true` iken) 6 deneme kabını kendisi oluşturur; belediye hesabını da bu iki değerle açar. QR etiketleri Render'ın verdiği adresi otomatik kullanır.

Ücretsiz planın sınırları: web servisi 15 dakika istek almazsa uykuya geçer ve ilk açılış yaklaşık 1 dakika sürer; ücretsiz veritabanı 30 gün sonra sona erer, sunumdan önce yenilenmelidir.

## 11. Maliyet ve Kazanç Modeli

**Maliyet kalemleri:** QR etiket baskısı (laminasyonlu), alan adı (yıllık), sunucu (aylık), geliştirme emeği, kırık kap değişimi. SSL (Let's Encrypt), Leaflet ve OpenStreetMap ücretsizdir.

**Kazanç ve sürdürülebilirlik:**

- Belediyelere yıllık lisans (pilot belediyeye ilk yıl ücretsiz)
- Mama firmalarının kap sponsorluğu
- QR sayfasından gönüllülere bağış
- Belediyeye operasyonel tasarruf: boş kaba gidilmeyen saha ziyaretleri
