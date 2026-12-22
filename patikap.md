# PatiKap

**QR kodlu sokak hayvanı mama ve su kabı takip sistemi ile gönüllü veteriner ağı**

> Programlama 2 dönem projesi · İzmir pilot uygulaması
> Son güncelleme: 20 Aralık 2026

| | |
|---|---|
| **Canlı site** | <https://patikap.onrender.com> |
| **API belgesi** | <https://patikap.onrender.com/docs> |
| **Etki raporu** | <https://patikap.onrender.com/etki> |
| **Kod deposu** | <https://github.com/misramns25/patinokta-ekip> |
| **Proje yönetimi** | Jira, proje anahtarı `PK` |

---

## İçindekiler

1. [Proje künyesi](#1-proje-künyesi)
2. [Çözdüğümüz sorun](#2-çözdüğümüz-sorun)
3. [Amaç ve hedefler](#3-amaç-ve-hedefler)
4. [Hedef kitle ve roller](#4-hedef-kitle-ve-roller)
5. [Sistem nasıl çalışır?](#5-sistem-nasıl-çalışır)
6. [Özellikler](#6-özellikler)
7. [Kullanılan teknolojiler](#7-kullanılan-teknolojiler)
8. [Mimari ve veritabanı](#8-mimari-ve-veritabanı)
9. [İş kuralları](#9-iş-kuralları)
10. [Güvenlik ve kişisel veriler](#10-güvenlik-ve-kişisel-veriler)
11. [Ekip ve görev dağılımı](#11-ekip-ve-görev-dağılımı)
12. [Sprintler ve Jira](#12-sprintler-ve-jira)
13. [Git ve GitHub kullanımı](#13-git-ve-github-kullanımı)
14. [Test ve kalite](#14-test-ve-kalite)
15. [Maliyet ve gelir modeli](#15-maliyet-ve-gelir-modeli)
16. [SWOT analizi](#16-swot-analizi)
17. [Büyüme yol haritası](#17-büyüme-yol-haritası)
18. [Riskler ve önlemler](#18-riskler-ve-önlemler)
19. [Çalıştırma](#19-çalıştırma)
20. [Teslim edilenler](#20-teslim-edilenler)

---

## 1. Proje künyesi

| Alan | Bilgi |
|---|---|
| Proje adı | PatiKap – QR Kodlu Sokak Hayvanı Mama ve Su Kabı Takip Sistemi |
| Ders | Programlama 2 |
| Paydaş kurum | Belediye (Veteriner İşleri ve Park-Bahçeler birimleri) |
| Pilot bölgeler | İzmir: Buca – Hasanağa Bahçesi, Alsancak, Konak, Bornova |
| Ekip lideri | Mısra Mansuroğlu (lider, test, sunum) |
| Ekip | Uğur (backend), Nihal (veritabanı), Esmanur (frontend) |

## 2. Çözdüğümüz sorun

Parklarda sokak hayvanları için mama ve su kapları bulunuyor, ancak bu kapların durumunu kimse bilmiyor. Bu durum dört soruna yol açıyor:

- **Boşalan kap fark edilmiyor.** Hayvanlar saatlerce mamasız ve susuz kalabiliyor.
- **Emek boşa gidiyor.** Aynı kaba aynı gün birkaç gönüllü gidiyor, başka kaplar ise atlanıyor.
- **Arızalar tesadüfen görülüyor.** Kırık ya da kirli kaplar ancak biri belediyeye haber verirse onarılıyor.
- **Hasta hayvana ulaşmak zor.** Yaralı bir hayvan gören kişi o an hangi veterinerin açık olduğunu bilmiyor.

PatiKap bir bilgi sistemi olmanın ötesinde bu **koordinasyon sorununu** çözer: kabın durumunu herkes görür ve iş doğru kişiye düşer. Boş kap gönüllüye, kırık kap belediyeye, hasta hayvan ise o an açık olan gönüllü veterinere yönlendirilir.

## 3. Amaç ve hedefler

1. Vatandaş, kabın üzerindeki QR kodu okutarak **uygulama indirmeden** ve 10 saniyenin altında bildirim yapabilir.
2. Mama ve su **ayrı ayrı** takip edilir: dolu, boş, "ben doldurdum", kırık, kirli.
3. Herkes tüm kapları bir **haritada** renklerle görür; kedi ve köpek kaplarını ayırabilir.
4. Belediye bir **panelden** boş, arızalı ve uzun süredir bildirim almayan kapları görür, bölgesel istatistik ve grafik alır.
5. Hasta ya da yaralı bir hayvan için **yardım çağrısı** açılır; bir gönüllü hayvanı o an açık olan gönüllü veterinere götürür.
6. **Bağışlar** (mama, kap, destek, veteriner masrafı) kayıt altına alınır ve gerçekleşme ihtimaline göre tahmin edilir.
7. Yapılan iş **şeffaf** biçimde herkese açık bir etki raporunda gösterilir.

## 4. Hedef kitle ve roller

| Rol | Kim | Neler yapabilir? |
|---|---|---|
| QR okutan ziyaretçi | Parktan geçen herkes | Kabın durumunu görür ve bildirir; yardım çağrısı açar, çağrısını takip eder; veterinerleri ve aktifliklerini görür; bağış sözü bırakır |
| Gönüllü | Kayıtlı hayvanseverler | Yukarıdakilere ek olarak en yakın ve ilgi bekleyen kapları görür, bölge takip eder, katkılarını görür, yardım çağrılarını üstlenir, yeni çağrıda bildirim alır |
| Gönüllü veteriner | Kliniği olan veteriner hekimler | Hesap açıp başvurur; onaylanınca listede görünür. Giriş yapınca kendisine gelen çağrıları ve bölgesindeki açık çağrıları görür, hayvanı teslim aldığını işaretler, profilini ve müsaitliğini günceller |
| Belediye personeli | Veteriner İşleri, Park-Bahçeler | Kap ekler, QR etiketi indirir, arızaları kapatır, istatistikleri görür, veterinerleri onaylar, bağışları ve çağrıları yönetir, yedek alır |

## 5. Sistem nasıl çalışır?

```mermaid
flowchart TD
    A(["Vatandaş kabın yanına gelir"]) --> B["QR kodu okutur"]
    B --> C["Kabın sayfası açılır"]
    C --> D{"Ne bildiriyor?"}
    D -->|"Dolu / Boş"| E["Doluluk bildirimi"]
    D -->|"Kırık / Kirli"| F["Arıza bildirimi, not ve fotoğraf"]
    D -->|"Ben doldurdum"| G["Kap dolu olur"]
    E --> H[("Veritabanı")]
    F --> H
    G --> H
    H --> I["Harita ve belediye paneli güncellenir"]
    I --> J{"Durum ne?"}
    J -->|"Arıza"| K["Belediye onarır ve kapatır"]
    J -->|"Boş"| L["Yakındaki gönüllü doldurur"]
    C --> M["Ana sayfaya yönlendirilir ve PatiKap'ı tanır"]
```

**Yardım çağrısı akışı**

```mermaid
flowchart LR
    A["Hasta hayvanı gören kişi"] --> B["Yardım çağrısı açar"]
    B --> C{"Yakında açık çağrı var mı?"}
    C -->|"Evet"| D["Mevcut çağrıya eklenir"]
    C -->|"Hayır"| E["Yeni çağrı"]
    E --> F["Gönüllü: Ben götürüyorum"]
    D --> F
    F --> G["Şu an açık gönüllü veteriner"]
    G --> H["Teslim ettim: kayıt geçmişine yazılır"]
```

## 6. Özellikler

### 6.1 Kap takibi

- QR sayfası: mama ve su için ayrı dolu, boş ve "ben doldurdum" butonları; kırık ve kirli için not ve fotoğraf.
- Kedi, köpek ve ortak kap ayrımı. QR sayfası doğru mamayı söyler, çünkü köpek maması kedilerin ihtiyacı olan taurini yeterince içermez, kedi maması da köpeklere ağır gelir.
- Herkese açık harita: bölge ve kedi/köpek filtresi, renkli durumlar, 30 saniyede bir yenileme.
- Sponsorlu kaplarda QR sayfasında teşekkür notu görünür.

### 6.2 Gönüllüler

- Kayıt ve giriş, takip edilen bölge, "katkılarım" özeti.
- Konuma göre en yakın ve ilgi bekleyen kaplar, yol tarifi.
- "Bugün kimse bakmadı" uyarısı.

### 6.3 Veteriner ve yardımlaşma ağı

- Gönüllü veterinerler çalışma saatlerine göre "şu an açık" ya da "kapalı" görünür. Gece yarısını geçen saatler ve 7/24 hizmet de doğru hesaplanır.
- Her veterinerin aktifliği görünür: son 30 günde ve toplamda kaç hayvana baktığı, son teslimler.
- Yardım çağrısını girişsiz kullanıcı da açabilir ve durumunu takip edebilir.
- Gönüllü "Ben götürüyorum" der; aynı çağrıyı aynı anda yalnızca bir kişi üstlenebilir.
- Her çağrının kim, ne zaman ve ne yaptı bilgisini tutan bir kayıt geçmişi vardır.
- Veteriner kendisi hesap açıp başvurur; belediye onaylayınca listede görünür. Belediyenin eklediği veteriner, belediyeye verdiği e-postayla hesap açınca kendi kaydına bağlanır.
- Veterinerin kendi sayfası: kendisine getirilen çağrılar (çağrıyı açanın telefonuyla), bölgesindeki açık çağrılar, "Hayvanı teslim aldım", "şu an müsait değilim" anahtarı ve profil güncelleme.

### 6.4 Belediye paneli

- Genel durum, bölge istatistikleri, mama ve su doldurma grafikleri.
- Tek satıra toplanmış arıza listesi ve fotoğraf görüntüleme.
- Kap ekleme, QR etiketi indirme, kedi/köpek ve sponsor bilgisi düzenleme.
- Personel yetkilendirme ve şifre sıfırlama bağlantısı oluşturma.
- Yardım çağrıları (dönem ve durum filtresi, geçmiş), veteriner onayı.
- Bağış sözleri ve **beklenen bağış tahmini** (bkz. [9. İş kuralları](#9-iş-kuralları)).
- Veri temizliği ve tek tuşla **veri yedeği**.

### 6.5 Bağış ve şeffaflık

- Mama (kg), kap (adet), destek (TL) ve veteriner masrafı (TL) için bağış sözü. Site ödeme almaz; belediye bağışçıyla iletişime geçer.
- Herkese açık **etki raporu**: kaç kez kap dolduruldu, kaç hayvan veterinere ulaştı, ne kadar bağış teslim alındı, bölgelere göre dağılım ve sponsorlar.

### 6.6 Kullanılabilirlik

- Telefona yüklenebilir site (PWA): "Ana ekrana ekle" ile uygulama gibi açılır.
- QR ile ilk kez gelen kişi bildirimden sonra ana sayfaya yönlendirilir ve karşılanır.
- Harita kütüphanesi yüklenemese de sayfaların geri kalanı çalışır; hatalar anlaşılır Türkçe mesajlarla gösterilir.
- Maskot ailesi: ekibin kedilerinden ve köpeğinden uyarlanan animasyonlu karakterler.

## 7. Kullanılan teknolojiler

| Katman | Seçim | Neden |
|---|---|---|
| Backend | Python 3, FastAPI, SQLAlchemy 2, Pydantic 2 | Ders şartı; otomatik API belgesi (`/docs`) |
| Veritabanı | PostgreSQL (testlerde SQLite) | Ders şartı; ücretsiz barındırma seçeneği |
| Frontend | HTML, CSS, JavaScript | Ders şartı; QR sayfası uygulama gerektirmeden açılır |
| Harita | Leaflet ve OpenStreetMap | Ücretsiz, lisans ücreti yok |
| Kimlik doğrulama | JWT, PBKDF2 ile şifre özeti | Şifre düz metin olarak saklanmaz |
| Test | pytest, Playwright | API ve tarayıcı testleri |
| Proje yönetimi | Jira (Scrum) | Ders şartı; sprint ve görev takibi |
| Sürüm kontrolü | Git, GitHub, GitHub Actions | Ders şartı; otomatik test |
| Yayın | Render | GitHub'dan otomatik dağıtım |
| Yardımcı araç | Claude | Ders kapsamında izinli; kod, test, belge ve tasarım desteği |

## 8. Mimari ve veritabanı

```mermaid
flowchart LR
    QR["QR etiketi"] --> TEL["Telefon: kap sayfası"]
    TEL --> API["FastAPI (50 uç)"]
    HARITA["Harita"] --> API
    GONULLU["Gönüllü ve veteriner sayfaları"] --> API
    PANEL["Belediye paneli"] --> API
    ETKI["Etki raporu"] --> API
    API --> DB[("PostgreSQL, 9 tablo")]
    GH["GitHub"] -->|"otomatik dağıtım"| API
    GH -->|"Actions: testler"| CI["79 test"]
```

| Tablo | Ne tutar? |
|---|---|
| `lokasyon` | Pilot bölgeler |
| `kap` | Kap kodu, bölge, tür (mama/su), kimin için (kedi/köpek/ortak), konum, sponsor |
| `kullanici` | Gönüllü ve belediye hesapları, takip edilen bölge |
| `bildirim` | Dolu, boş, doldurdum, kırık, kirli bildirimleri |
| `foto` | Arıza fotoğrafları (küçültülmüş, konum bilgisi silinmiş) |
| `bagis` | Bağış sözleri ve durumları |
| `veteriner` | Gönüllü veterinerler, çalışma saatleri, izinler |
| `yardim_cagrisi` | Hasta/yaralı hayvan çağrıları |
| `yardim_olay` | Çağrıların değiştirilemeyen kayıt geçmişi |

Şemanın tamamı `db/schema.sql` dosyasındadır.

## 9. İş kuralları

**Veri doğruluğu ve çakışma önleme**

- Aynı cihaz aynı kabın aynı içeriği için 10 dakikada bir bildirim yapabilir.
- Aynı durum 30 dakika içinde ikinci kez kaydedilmez.
- 24 saatten eski "dolu" bilgisi "bilinmiyor" sayılır; 48 saattir bildirim almayan kap "kritik" olur.
- Tek kişinin fotoğrafsız arıza bildirimi doğrulanmış sayılmaz. İki farklı kişi bildirirse ya da fotoğraf eklenirse arıza öncelikli olur.
- Aynı hayvan için ikinci yardım çağrısı açılmaz. Son 6 saatte 150 metre içinde açılmış bir çağrı varsa yeni bildirim ona eklenir; biri "acil" derse çağrı acile yükselir.
- Çağrı üstlenme tek bir koşullu güncellemeyle yapılır. İki gönüllü aynı anda basarsa yalnızca biri kazanır.
- Aynı telefonla ikinci veteriner, çift tıklamayla ikinci bağış ve aynı noktaya aynı türde ikinci kap kaydedilemez.

**Beklenen bağış tahmini (fire payı)**

Her bağış sözü gerçekleşmez. Bir sözün gelme olasılığı şöyle hesaplanır:

- **Geçmiş oran:** O türdeki geçmiş sözlerin teslim oranı kullanılır. Veri azken oran aşırı oynamasın diye Bayes düzeltmesi uygulanır: `oran = (teslim + 3) / (teslim + iptal + 5)`. Başlangıç varsayımı %60'tır.
- **Yaş çarpanı:** Eski sözler daha az ağırlık alır. 15–30 gün ×0,75, 31–60 gün ×0,5, daha eski ×0,25.
- **Beklenen miktar:** Σ miktar × olasılık.
- **%80 aralık:** Beklenen ± 1,28 × standart sapma. Her söz ya gelir ya gelmez kabul edilir; varyans Σ miktar² × p × (1 − p) ile hesaplanır.

**Veri birikimini önleme**

90 günden eski doluluk bildirimleri ve çözülmüş arızalar silinir; çözülmüş arıza fotoğrafları 30 gün sonra silinir. Her kabın son doldurulma kaydı korunur.

## 10. Güvenlik ve kişisel veriler

- Şifreler PBKDF2 ile özetlenir; şifre sıfırlama bağlantıları 1 saat geçerlidir ve bir kez kullanılabilir.
- IP adresi saklanmaz; aynı kişiyi tanımak için geri döndürülemez bir özet (cihaz izi) tutulur.
- Fotoğraflardaki konum bilgisi (EXIF) silinir.
- Telefon numaraları:
  - Veteriner telefonu yalnızca giriş yapmış gönüllülere gösterilir. Veteriner ayrıca izin verirse herkese açılır.
  - Çağrıyı açanın telefonunu yalnızca çağrıyı üstlenen gönüllü, hayvanın götürüldüğü veteriner ve belediye görür.
- Etki raporu ve veteriner tedavi geçmişi kişisel bilgi içermez.
- KVKK aydınlatma metni `/kvkk` adresindedir ve telefon ya da konum isteyen her formda bağlantısı vardır.
- Gizli bilgiler (veritabanı adresi, JWT anahtarı, yönetici şifresi) kodda değil, sunucunun ortam değişkenlerinde tutulur.

## 11. Ekip ve görev dağılımı

| Üye | Rol | Sorumlu olduğu alan |
|---|---|---|
| Mısra Mansuroğlu | Lider, test, sunum | Jira ve GitHub düzeni, testler, yayına alma, rapor ve sunum |
| Uğur | Backend | FastAPI servisleri, giriş ve yetki, iş kuralları |
| Nihal | Veritabanı | Şema, örnek veri, rapor sorguları, QR betiği |
| Esmanur | Frontend | QR sayfası, harita, panel ekranları |

Uygulamanın büyük bölümü lider tarafından Claude yardımıyla yazıldı. Jira'daki her görevde, görevi kimin uyguladığı ve sunumda kimin anlatacağı yorum olarak belirtilmiştir.

## 12. Sprintler ve Jira

Proje Jira'da Scrum yöntemiyle, dört sprintte yürütüldü. Toplam 67 görev açıldı.

| Sprint | Odak | Örnek görevler |
|---|---|---|
| 1 – Analiz ve kurulum | Gereksinimler, şema, iskelet | PK-1 – PK-6 |
| 2 – Temel akış | QR → bildirim → veritabanı | PK-7 – PK-12 |
| 3 – Roller ve panel | Giriş, yetki, belediye paneli | PK-13 – PK-18 |
| 4 – Tamamlama ve büyüme | Harita, test, yayın, veteriner ağı, bağış, etki raporu | PK-19 – PK-67 |

Açık kalan görevler: PK-5 (ekran taslakları), PK-24 (rapor ve sunum videosu), PK-34 (rapor sorguları), PK-37 (CSV indirme), PK-38 (durum grafiği).

## 13. Git ve GitHub kullanımı

- Her commit mesajı Jira görev numarasıyla başlar (`PK-58 …`). Jira–GitHub bağlantısı sayesinde commit'ler ilgili görevin altında görünür.
- `main` dalı her zaman çalışır durumdadır; Render her gönderimde siteyi otomatik günceller.
- GitHub Actions:
  - **Testler:** Her gönderimde ve pull request'te 79 test çalışır.
  - **Siteyi uyanık tut:** 10 dakikada bir sağlık kontrolü yaparak ücretsiz sunucunun uyumasını önler.
- Ekip üyeleri depoya ortak çalışan olarak eklidir ve kendi görevlerini kendi commit'leriyle gönderir.

## 14. Test ve kalite

- **79 otomatik test** (pytest): bildirim kuralları, yetkiler, çakışma önleme, bağış tahmini, veteriner saatleri, çağrı geçmişi, yedek.
- **Tarayıcı testleri** (Playwright): QR akışı, panel, gönüllü ve veteriner sayfaları, telefon ve masaüstü görünümü.
- Her değişiklik canlı sitede ayrıca kontrol edildi.

## 15. Maliyet ve gelir modeli

**Maliyet kalemleri**

| Kalem | Pilot | Gerçek kullanım |
|---|---|---|
| Sunucu ve veritabanı | Ücretsiz plan | Aylık ücretli plan |
| QR etiket baskısı | Kap başına laminasyonlu etiket | Yıllık yenileme |
| Alan adı | Yok | Yıllık |
| Bakım ve geliştirme | Ekip emeği | Belediye ya da hizmet sağlayıcı |

**Gelir ve sürdürülebilirlik**

- Belediyelere yıllık abonelik.
- Mama markalarının kap sponsorluğu (QR sayfasında ve etki raporunda görünürlük).
- Kurumsal sosyal etki raporu.
- Gönüllü bağışları.
- Belediyenin boşa yapılan saha ziyaretlerinden tasarrufu.

> Fiyat ve pazar büyüklüğü rakamları sunumda kullanılmadan önce ayrıca araştırılmalıdır.

## 16. SWOT analizi

| | Olumlu | Olumsuz |
|---|---|---|
| **İç** | **Güçlü yanlar**<br>• Uygulama indirmeden QR ile çalışır<br>• Belediye, gönüllü ve veterineri aynı veride buluşturur<br>• Çakışma önleme ve doğrulama kuralları hazır<br>• İstatistiksel bağış tahmini<br>• 77 test, açık API ve belgeler | **Zayıf yanlar**<br>• Gerçek ödeme altyapısı yok<br>• Ücretsiz sunucu ve veritabanı<br>• Tek belediye için kurulu<br>• Gelir modeli henüz denenmedi |
| **Dış** | **Fırsatlar**<br>• Belediyelerin ölçülebilir hizmet ihtiyacı<br>• Mama markası sponsorluğu<br>• Kurumların sosyal etki raporları<br>• Kısırlaştırma ve aşı takibine genişleme<br>• Başka şehirlere taşınabilirlik | **Tehditler**<br>• Belediye bütçe ve yönetim değişiklikleri<br>• Kişisel veri sorumluluğu<br>• Sahte çağrı ve bağış sözü<br>• Veteriner yönlendirmesinde sorumluluk<br>• Büyük bir oyuncunun ücretsiz benzeri |

## 17. Büyüme yol haritası

| Aşama | Ne olur? |
|---|---|
| **1× – Bugün** | Bir belediye, dört pilot bölge, ücretsiz araç |
| **10× – Belediyeye satılan ürün** | Birden çok belediyenin kendi verisini gördüğü yapı, yıllık abonelik, etki raporu ile tanıtım |
| **100× – Çok taraflı pazar** | Sponsorluk, markadan doğrudan mama bağışı, veteriner ağı, gerçek ödeme altyapısı |
| **1000× – Veri ve altyapı platformu** | Hayvan kimlik ve sağlık kaydı (kısırlaştırma, aşı), sahiplendirme, kapta ağırlık sensörü, ülke çapında açık API |

## 18. Riskler ve önlemler

| Risk | Etki | Önlem |
|---|---|---|
| Sahte ya da çok sayıda bildirim | Yanlış durum gösterilir | Cihaz başına süre sınırı, iki kişi doğrulaması, aynı hayvana tek çağrı |
| Ücretsiz sunucunun uyuması | QR okutan kişi bekler | GitHub Actions ile 10 dakikada bir uyandırma |
| Ücretsiz veritabanının süresinin dolması (19 Ocak 2027 civarı) | Veri kaybı | Panelden veri yedeği; süre dolmadan yeni veritabanı |
| QR etiketlerinin yıpranması | Okunamayan etiket | Laminasyonlu baskı, yılda bir yenileme |
| Kişisel veri sızıntısı | Hukuki sorumluluk | En az veri, rol bazlı görünürlük, KVKK metni, yedekte şifre ve cihaz izi yok |
| Ekip içi iş yükü dengesizliği | Gecikme | Jira'da haftalık takip, görevlerin yeniden dağıtılması |

## 19. Çalıştırma

```bash
git clone https://github.com/misramns25/patinokta-ekip.git
cd patinokta-ekip/backend
pip install -r requirements.txt

# Yerel deneme: SQLite ve örnek veriyle
export DATABASE_URL=sqlite:///./patikap.db
export ORNEK_VERI=true
uvicorn main:app --reload
# Tarayıcıda: http://localhost:8000

# Testler
pytest -q
```

Yayındaki sitede `DATABASE_URL`, `JWT_SECRET`, `YONETICI_EMAIL` ve `YONETICI_SIFRE` ortam değişkenleri Render panelinden verilir.

## 20. Teslim edilenler

- [x] Çalışan web sitesi: tanıtım sayfası, QR sayfası, harita, gönüllü, veteriner, bağış, etki raporu ve belediye paneli
- [x] GitHub deposu, `README.md` ve bu belge
- [x] Jira projesi: 4 sprint, 67 görev
- [x] Otomatik testler ve GitHub Actions
- [x] Sunum slaytları ve sene sonu raporu
- [ ] Rapordaki saha sonuçları ve sunum videosu (PK-24)
