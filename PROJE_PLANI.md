# PatiKap – Proje Planı

> Programlama 2 dönem projesi · Proje başlangıç belgesi
> Bu belge projenin başında ekipçe üzerinde anlaşılan planı anlatır. Gerçekleşen durum için `README.md` ve `PROJE_DURUMU.md` dosyalarına bakın.

## 1. Proje künyesi

| Alan | Bilgi |
|---|---|
| Proje adı | PatiKap – QR Kodlu Sokak Hayvanı Mama ve Su Kabı Takip Sistemi |
| Ders | Programlama 2 |
| Paydaş kurum | Belediye (Veteriner İşleri / Park ve Bahçeler) |
| Pilot alan | İzmir, Buca – Hasanağa Bahçesi; sonra Alsancak, Konak, Bornova |
| Ekip lideri | Mısra Mansuroğlu |
| Ekip | Uğur (backend), Nihal (veritabanı), Esmanur (frontend) |
| Proje yönetimi | Jira, proje anahtarı **PK** |
| Kod deposu | GitHub |

## 2. Çözmek istediğimiz sorun

Hasanağa Bahçesi ve benzeri parklarda sokak hayvanları için QR'lı mama kapları var, ama kapların durumunu kimse bilmiyor:

- Boşalan kap fark edilmiyor, hayvanlar saatlerce mamasız kalıyor.
- Aynı kaba aynı gün birkaç gönüllü gidiyor, başka kaplar atlanıyor.
- Kırık veya kirli kaplar tesadüfen fark ediliyor.
- Belediye ile gönüllüler arasında ortak bir kanal yok.

Amacımız bir bilgi sistemi kurmak değil, bu koordinasyon sorununu çözmek.

## 3. Hedefler

1. Vatandaş kabın üzerindeki QR'ı okutup **uygulama indirmeden**, 10 saniyenin altında bildirim yapabilecek.
2. Bildirim türleri: **Dolu, Boş, Kırık, Kirli** ve kabı dolduran kişi için **Ben doldurdum**.
3. Herkes tüm kapların durumunu bir **haritada** renklerle görebilecek.
4. Belediye bir **panelden** boş, arızalı ve uzun süredir bildirim almayan kapları görecek, arızaları kapatacak, yeni kap ekleyecek.
5. Pilottan sonra başka bölgelere kolayca genişleyebilecek.

## 4. Kapsam

**Kapsamda:** QR sayfası, bildirim sistemi, herkese açık harita, belediye paneli, kap ekleme ve QR etiketi üretimi, giriş ve yetki, internette yayın.

**Kapsam dışı (gelecek çalışma):** mobil uygulama, sensörle otomatik doluluk ölçümü, SMS/anlık bildirim, ödeme ve bağış altyapısı.

## 5. Hedef kitle ve roller

| Rol | Kim | Yapabilecekleri |
|---|---|---|
| Anonim kullanıcı | Parkı kullanan her vatandaş | Kap durumunu görür, bildirim yapar, "Ben doldurdum" der |
| Gönüllü | Kayıtlı hayvanseverler | Yukarıdakilere ek olarak kendi geçmişini görür |
| Belediye personeli | Veteriner İşleri, Park ve Bahçeler | Kap ekler, QR indirir, arızaları kapatır, rapor alır |

## 6. Teknoloji seçimleri

| Katman | Seçim | Neden |
|---|---|---|
| Backend | Python, FastAPI | Ders şartı; otomatik API belgesi (`/docs`) |
| Veritabanı | PostgreSQL | Ders şartı; ücretsiz barındırma seçenekleri var |
| Frontend | HTML, CSS, JavaScript | Ders şartı; QR sayfası telefonda uygulama gerektirmeden açılır |
| Harita | Leaflet + OpenStreetMap | Ücretsiz, lisans ücreti yok |
| Proje yönetimi | Jira (Scrum) | Ders şartı; sprint ve görev takibi |
| Sürüm kontrolü | Git, GitHub | Ders şartı; Jira ile bağlanabilir |
| Yayın | Render | GitHub'dan otomatik dağıtım, ücretsiz plan |
| Yardımcı araçlar | Claude, ChatGPT | Ders kapsamında izinli; kod iskeleti ve hata ayıklama |

## 7. Planlanan sistem

### 7.1 Kullanıcı akışı

```mermaid
flowchart TD
    A(["Vatandaş kabın yanına gelir"]) --> B["QR kodu okutur"]
    B --> C["Kap sayfası açılır"]
    C --> D{"Ne bildiriyor?"}
    D -->|"Dolu / Boş"| E["Doluluk bildirimi"]
    D -->|"Kırık / Kirli"| F["Arıza bildirimi + not"]
    D -->|"Ben doldurdum"| G["Kap dolu olur"]
    E --> H[("Veritabanı")]
    F --> H
    G --> H
    H --> I["Harita ve panel güncellenir"]
    I --> J{"Arıza mı?"}
    J -->|"Evet"| K["Belediye onarır, 'çözüldü' der"]
    J -->|"Boş"| L["Gönüllü doldurur"]
```

### 7.2 Mimari

```mermaid
flowchart LR
    QR["QR etiketi"] --> TEL["Telefon<br/>kap sayfası"]
    TEL --> API["FastAPI"]
    HARITA["Harita"] --> API
    PANEL["Belediye paneli"] --> API
    API --> DB[("PostgreSQL")]
```

### 7.3 Veritabanı taslağı

| Tablo | Alanlar |
|---|---|
| lokasyon | id, ad, kod_on, enlem, boylam |
| kap | id, kod, lokasyon_id, aciklama, tur, enlem, boylam, aktif |
| kullanici | id, ad, email, sifre_hash, rol |
| bildirim | id, kap_id, kullanici_id, tur, not_metni, cihaz_izi, durum, tarih |

### 7.4 Planlanan iş kuralları

- Aynı cihaz aynı kaba 10 dakikada bir bildirim yapabilecek (spam koruması).
- 24 saatten eski "dolu" bilgisi "bilinmiyor" sayılacak.
- Uzun süre bildirim almayan kap "kritik" olarak işaretlenecek.
- Aynı arızayı iki farklı kişi bildirirse panelde öncelikli görünecek.

## 8. Ekip ve görev dağılımı

| Üye | Rol | Sorumluluk |
|---|---|---|
| Mısra Mansuroğlu | Lider, test, sunum | Jira, GitHub düzeni, PR onayı, testler, yayına alma, rapor ve sunum |
| Uğur | Backend | FastAPI servisleri, giriş ve yetki, iş kuralları |
| Nihal | Veritabanı | Şema, örnek veri, QR betiği, saha kurulumu |
| Esmanur | Frontend | QR sayfası, harita, belediye paneli ekranları |

## 9. Sprint planı (2'şer hafta)

### Sprint 1 – Analiz ve kurulum
| Görev | Açıklama | Sorumlu |
|---|---|---|
| PK-1 | Gereksinimleri ve kullanıcı rollerini belirle | Mısra |
| PK-2 | GitHub deposunu ve Jira–GitHub bağlantısını kur | Mısra |
| PK-3 | PostgreSQL şemasını oluştur | Nihal |
| PK-4 | Pilot bölge için örnek veri hazırla | Nihal |
| PK-5 | QR sayfası ve panel ekran taslaklarını çiz | Esmanur |
| PK-6 | FastAPI iskeletini kur, veritabanına bağla | Uğur |

### Sprint 2 – Temel akış (QR → bildirim → veritabanı)
| Görev | Açıklama | Sorumlu |
|---|---|---|
| PK-7 | Kap bilgisi servisi | Uğur |
| PK-8 | Bildirim kaydetme servisi | Uğur |
| PK-9 | kap.html'i mobil uyumlu butonlarla hazırla | Esmanur |
| PK-10 | kap.html'i API'ye bağla | Esmanur |
| PK-11 | QR üretim betiği | Nihal |
| PK-12 | Uçtan uca test | Mısra |

### Sprint 3 – Roller ve belediye paneli
| Görev | Açıklama | Sorumlu |
|---|---|---|
| PK-13 | Gönüllü kaydı ve JWT girişi | Uğur |
| PK-14 | Panel servislerine yetki kontrolü | Uğur |
| PK-15 | Giriş ve panel sayfaları | Esmanur |
| PK-16 | Panelde filtre ve arıza listesi | Esmanur |
| PK-17 | Arıza kapatma servisi | Uğur |
| PK-18 | "Doldurdum" kaydı ve durum hesabı | Nihal |

### Sprint 4 – Tamamlama ve yayına alma
| Görev | Açıklama | Sorumlu |
|---|---|---|
| PK-19 | Harita (Leaflet) | Esmanur |
| PK-20 | Spam ve eskime kuralları | Uğur |
| PK-21 | pytest ile API testleri | Mısra |
| PK-22 | Yayına alma (Render, HTTPS) | Mısra |
| PK-23 | QR etiketlerini bas, sahaya yerleştir | Nihal |
| PK-24 | Sene sonu raporu ve sunum | Mısra |

## 10. Çalışma kuralları

- `main` dalı her zaman çalışır durumda tutulacak.
- Her görev kendi dalında yapılacak: `feature/PK-<numara>-<kisa-ad>`.
- Her commit mesajı görev numarasıyla başlayacak: `PK-8 bildirim servisi eklendi`.
- Pull request'leri lider inceleyip birleştirecek.
- Herkes GitHub ve Jira'da aynı e-postayı kullanacak.
- Haftada bir kısa toplantıda sprint durumu konuşulacak.

## 11. Riskler ve önlemler

| Risk | Etki | Önlem |
|---|---|---|
| QR ile sahte/çok sayıda bildirim | Yanlış durum gösterilir | Cihaz başına 10 dk sınırı, iki kişi onayı ile öncelik |
| Ücretsiz sunucunun uykuya geçmesi | İlk açılış yavaş | Sunumdan önce siteyi uyandırmak; gerçek kullanımda ücretli plan |
| Ücretsiz veritabanının süresinin dolması | Veri kaybı | Sunum tarihine göre yeniden oluşturma, yedek alma |
| QR etiketlerinin yıpranması | Okunamayan etiket | Laminasyonlu baskı, yılda bir yenileme |
| Ekip içi iş yükü dengesizliği | Gecikme | Jira'da haftalık takip, görevlerin yeniden dağıtılması |

## 12. Başarı ölçütleri

- QR okutma ile bildirim tamamlanması 10 saniyenin altında.
- Bildirimler haritada ve panelde en geç 30 saniye içinde görünür.
- Otomatik testlerin tamamı geçer.
- Pilot alanda en az [hedef] kap ile saha denemesi yapılır.

## 13. Maliyet ve kazanç modeli (tahmini)

**Maliyet kalemleri:** QR etiket baskısı, sunucu ve veritabanı (pilotta ücretsiz plan), isteğe bağlı alan adı, geliştirme emeği, kırık kap değişimi.

**Kazanç ve sürdürülebilirlik:** belediyelere yıllık lisans, mama firmalarının kap sponsorluğu, gönüllülerden bağış, belediyeye boşa gidilen saha ziyaretlerinden tasarruf.

## 14. Teslim edilecekler

- Çalışan web sitesi (QR sayfası, harita, belediye paneli)
- GitHub deposu ve README.md
- Jira projesi (sprintler ve görevler)
- Sene sonu raporu: başlık, amaç, kullanılan teknolojiler, hedef kitle, maliyet
- Sunum ve demo videosu
