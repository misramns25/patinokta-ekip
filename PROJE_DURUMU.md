# PatiKap – Proje Durumu

> Son güncelleme: 20 Aralık 2026 · Ayrıntılı proje belgesi: [`patikap.md`](patikap.md)

## Kısa özet

Yazılım canlıda çalışıyor ve 77 otomatik testin hepsi geçiyor. Kalan işler ekip üyelerinin kendi görevleri, saha sonuçlarının rapora yazılması ve sunum videosudur.

## Bağlantılar

| Ne | Adres |
|---|---|
| Canlı site | <https://patikap.onrender.com> |
| QR sayfası örneği | <https://patikap.onrender.com/kap/HB-001> |
| Veteriner ve yardım çağrıları | <https://patikap.onrender.com/veteriner> |
| Etki raporu | <https://patikap.onrender.com/etki> |
| Belediye paneli | <https://patikap.onrender.com/panel> |
| API belgesi | <https://patikap.onrender.com/docs> |
| GitHub deposu | <https://github.com/misramns25/patinokta-ekip> |
| Jira (PK) | <https://misramns25.atlassian.net/jira/software/projects/PK/boards/34/backlog> |

## Sayılarla proje

| | |
|---|---|
| API uç noktası | 50 |
| Veritabanı tablosu | 9 |
| Web sayfası | 11 |
| Otomatik test | 77 |
| Jira görevi | 66 (61 tamamlandı) |

## Açık görevler

| Görev | Sorumlu | Yapılacak |
|---|---|---|
| PK-37 Bölge istatistiklerini CSV olarak indirme | Uğur | Örnek koddaki fonksiyonu `backend/routers/panel.py` dosyasına eklemek, testleri çalıştırmak, `PK-37 …` mesajıyla göndermek ve depoya yüklenen zip dosyasını silmek |
| PK-38 "Şu an durum" grafiği | Esmanur | Örnek dosyaları panele eklemek ve göndermek |
| PK-5 Ekran taslakları | Esmanur | Taslakları ya da ekran görüntülerini `ekip/` klasörüne eklemek |
| PK-34 Rapor sorguları | Nihal | `db/raporlar.sql` dosyasını eklemek |
| PK-24 Rapor ve sunum videosu | Mısra | Rapordaki saha boşluklarını doldurmak ve demo videosunu çekmek |

## Belediye panelinde yapılacaklar

- [ ] Sitedeki kapları kedi ya da köpek olarak işaretlemek (şu an "ortak" görünüyorlar).
- [ ] Gönüllü veterinerleri telefon ve çalışma saatleriyle eklemek.
- [ ] 19 Ocak 2027'den önce panelden veri yedeği almak ve yeni veritabanına geçmek.
