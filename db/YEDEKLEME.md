# Veritabanı Yedekleme ve Yenileme (PK-30)

Render'daki ücretsiz PostgreSQL veritabanı **oluşturulduktan 30 gün sonra sona erer** (patikap-db için yaklaşık 19 Ocak 2027). Saha denemesi verisi kaybolmasın diye düzenli yedek alınır, süre dolmadan yeni veritabanına taşınır.

> Bağlantı adreslerinde şifre bulunur. **Adresleri GitHub'a, Jira'ya ya da sohbetlere yazmayın.**

## Gerekenler

- Bilgisayarda PostgreSQL istemci araçları (`pg_dump`, `psql`). Windows'ta PostgreSQL kurulumuyla gelir.
- Render'da `patikap-db` → **Connect** → **External Database URL** (harici bağlantı adresi).

## 1. Yedek alma (haftada bir ve sunumdan önce)

```bash
pg_dump "<HARİCİ_ADRES>" --no-owner --no-privileges -f yedek_2027-01-10.sql
```

Dosyayı Google Drive gibi ekip klasöründe saklayın. Yedeği GitHub'a yüklemeyin (kişisel e-postalar ve şifre özetleri içerir).

## 2. Yeni veritabanına taşıma (süre dolmadan)

1. Render'da **New → Postgres**, plan **Free**, adı `patikap-db-2`.
2. Eski veritabanından son yedeği alın (adım 1).
3. Yedeği yeni veritabanına yükleyin:
   ```bash
   psql "<YENİ_HARİCİ_ADRES>" -f yedek_2027-01-10.sql
   ```
4. Render'da `patikap` web servisi → **Environment** → `DATABASE_URL` değerini yeni veritabanının **Internal Database URL**'i ile değiştirin, kaydedin. Servis kendini yeniden başlatır.
5. Sitede haritayı ve paneli kontrol edin; eski kayıtlar yerinde olmalı.
6. Her şey yolundaysa eski veritabanını silin.

> `render.yaml` dosyasındaki `fromDatabase: patikap-db` satırı eski veritabanını gösterir. Blueprint'i yeniden senkronlamadan önce burayı da `patikap-db-2` yapın.

## 3. Takvim

| Tarih | İş | Sorumlu |
|---|---|---|
| Her pazar | Yedek al | Nihal |
| Sunumdan 1 hafta önce | Yedek al, yeni veritabanına taşı | Nihal |
| Sunum günü sabahı | Siteyi aç (uykudan uyandır), haritayı kontrol et | Mısra |
