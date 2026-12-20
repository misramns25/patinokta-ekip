// QR'dan açılan kap sayfası: /kap/HB-001
// Mama ve su ayrı takip edilir: mama+su kabında iki ayrı durum ve iki buton satırı vardır.
const kod = decodeURIComponent(location.pathname.split("/").filter(Boolean).pop() || "");

const ICERIK = {
  mama: { simge: "🍖", ad: "Mama", doldur: "Mamayı doldurdum" },
  su:   { simge: "💧", ad: "Su",   doldur: "Suyu doldurdum" },
};
const DOLULUK_METNI = { dolu: "Dolu", bos: "Boş", bilinmiyor: "Bilinmiyor" };
const ARIZA_METNI = { kirik: "kırık", kirli: "kirli" };

const $ = (id) => document.getElementById(id);
let secilenTur = null;

function mesajGoster(metin, hata = false) {
  const m = $("mesaj");
  m.textContent = metin;
  m.classList.toggle("hata", hata);
  m.hidden = false;
}

// PK-28: Gönüllü giriş yaptıysa bildirim onun hesabına yazılır
function basliklar(ek = {}) {
  const token = gonulluToken();
  return token ? { ...ek, Authorization: `Bearer ${token}` } : ek;
}

function durumKutulari(kap) {
  $("durumlar").innerHTML = kap.icerikler.map((i) => {
    const bilgi = ICERIK[i.icerik];
    const satirlar = [];
    if (i.son_guncelleme) satirlar.push(`Son bildirim: ${zamanMetni(i.son_guncelleme)}`);
    if (i.son_doldurulma) satirlar.push(`Son doldurulma: ${zamanMetni(i.son_doldurulma)}`);
    return `<div class="durum durum-${i.doluluk}">
        ${kapSimge(i.doluluk, i.icerik)}
        <span class="durum-ad">${bilgi.ad}</span>
        <span class="durum-metin">${DOLULUK_METNI[i.doluluk]}</span>
        <small>${satirlar.join(" · ")}</small>
      </div>`;
  }).join("");
  $("durumlar").classList.toggle("iki", kap.icerikler.length > 1);
}

function butonSatirlari(kap) {
  $("icerik-satirlari").innerHTML = kap.icerikler.map((i) => {
    const bilgi = ICERIK[i.icerik];
    return `<div class="satir">
        <p class="satir-baslik">${bilgi.simge} ${bilgi.ad}</p>
        <div class="izgara">
          <button class="btn btn-dolu" data-tur="dolu" data-icerik="${i.icerik}">${kapSimge("dolu", i.icerik)}<span>Dolu</span></button>
          <button class="btn btn-bos" data-tur="bos" data-icerik="${i.icerik}">${kapSimge("bos", i.icerik)}<span>Boş</span></button>
        </div>
        <button class="btn btn-doldurdum ${i.doluluk === "bos" ? "vurgu" : ""}"
                data-tur="dolduruldu" data-icerik="${i.icerik}">${kapSimge("doldur", i.icerik, { acik: true })}<span>${bilgi.doldur}</span></button>
      </div>`;
  }).join("");
  $("icerik-satirlari").querySelectorAll("[data-tur]").forEach((b) => {
    b.addEventListener("click", () => {
      $("not-alani").hidden = true;
      seciliIsaretle(b);
      bildirimGonder(b.dataset.tur, null, b.dataset.icerik);   // doluluk tek dokunuşla gider
    });
  });
}

function seciliIsaretle(buton) {
  document.querySelectorAll("[data-tur]").forEach((b) => b.classList.remove("secili"));
  buton.classList.add("secili");
}

async function kapYukle() {
  let kap;
  try {
    kap = await apiGetir(`/api/kap/${encodeURIComponent(kod)}`);
  } catch {
    $("kap-kod").textContent = "Kap bulunamadı";
    $("butonlar").hidden = true;
    $("durumlar").hidden = true;
    return;
  }
  $("kap-kod").textContent = kap.kod;
  $("kap-yer").textContent = [kap.lokasyon, kap.aciklama, TURLER[kap.tur] + " kabı", HAYVANLAR[kap.hayvan]].filter(Boolean).join(" · ");
  if (kap.tur !== "su") $("kap-hayvan").textContent = HAYVAN_NOTU[kap.hayvan] || "";
  if (kap.sponsor) { $("kap-sponsor").textContent = `💛 Bu kap ${kap.sponsor} katkısıyla burada.`; $("kap-sponsor").hidden = false; }
  durumKutulari(kap);
  butonSatirlari(kap);

  const uyari = $("ariza-uyari");
  if (kap.acik_arizalar.length) {
    const turler = [...new Set(kap.acik_arizalar.map((a) => ARIZA_METNI[a.tur]))].join(" ve ");
    uyari.textContent = `⚠️ Bu kap ${turler} olarak bildirildi, belediyeye iletildi.`;
    uyari.hidden = false;
  } else {
    uyari.hidden = true;
  }
}

// PK-28: Kırık/kirli bildiriminden sonra seçilen fotoğrafı yükle (PK-25 servisi)
async function fotoGonder(bildirimId) {
  const dosya = $("foto").files[0];
  if (!dosya) return "";
  const form = new FormData();
  form.append("foto", dosya);
  const yanit = await fetch(`/api/kap/${encodeURIComponent(kod)}/bildirim/${bildirimId}/foto`, {
    method: "POST", headers: basliklar(), body: form,
  });
  if (yanit.ok) return " Fotoğraf da eklendi.";
  const veri = await yanit.json().catch(() => ({}));
  return ` Fotoğraf eklenemedi: ${veri.detail || "bilinmeyen hata"}.`;
}

async function bildirimGonder(tur, notMetni, icerik = null) {
  document.querySelectorAll(".btn").forEach((b) => (b.disabled = true));
  try {
    const yanit = await fetch(`/api/kap/${encodeURIComponent(kod)}/bildirim`, {
      method: "POST",
      headers: basliklar({ "Content-Type": "application/json" }),
      body: JSON.stringify({ tur, icerik, not_metni: notMetni || null }),
    });
    const veri = await yanit.json();
    if (yanit.status === 429) {
      mesajGoster("Bunu az önce bildirdin. 10 dakika sonra tekrar deneyebilirsin.", true);
    } else if (!yanit.ok) {
      mesajGoster(veri.detail || "Bir hata oluştu, tekrar dene.", true);
    } else {
      const fotoSonucu = (veri.kaydedildi && (tur === "kirik" || tur === "kirli")) ? await fotoGonder(veri.bildirim_id) : "";
      mesajGoster(veri.mesaj + fotoSonucu);
      $("not-alani").hidden = true;
      $("foto").value = "";
      await kapYukle();
      if (!gonulluToken()) anaSayfayaYonlendir();
    }
  } catch {
    mesajGoster("Bağlantı hatası. İnternetini kontrol edip tekrar dene.", true);
  } finally {
    document.querySelectorAll(".btn").forEach((b) => (b.disabled = false));
  }
}

// Arıza butonları: önce not ve fotoğraf sorulur
$("btn-kirik").insertAdjacentHTML("afterbegin", kapSimge("kirik"));
$("btn-kirli").insertAdjacentHTML("afterbegin", kapSimge("kirli"));
document.querySelectorAll(".btn-ariza").forEach((buton) => {
  buton.addEventListener("click", () => {
    seciliIsaretle(buton);
    secilenTur = buton.dataset.tur;
    $("not-alani").hidden = false;
    $("not").focus();
  });
});
$("gonder").addEventListener("click", () => bildirimGonder(secilenTur, $("not").value.trim()));

// Giriş yapmış gönüllüyü selamla
(async () => {
  if (!gonulluToken()) return;
  try {
    const ben = await apiGetir("/api/auth/ben", { headers: basliklar() });
    $("selam").textContent = `👋 ${ben.ad}`;
    $("gonullu-baglanti").textContent = "📋 Bildirimlerim";
    $("gonullu-baglanti").href = "/gonullu";
  } catch {
    gonulluTokenKaydet("");
  }
})();

kapYukle();

/* ---------- PK-65: QR ile gelen ve siteyi bilmeyen kişi, bildirimden sonra ana sayfaya ---------- */
let yonlendirmeSayaci = null;
function anaSayfayaYonlendir() {
  if (yonlendirmeSayaci) return;
  const hedef = `/?qr=${encodeURIComponent(kod)}`;
  $("hemen-git").href = hedef;
  $("sonra").hidden = false;
  let kalan = 5;
  $("geri-sayim").textContent = kalan;
  yonlendirmeSayaci = setInterval(() => {
    kalan -= 1;
    $("geri-sayim").textContent = kalan;
    if (kalan <= 0) {
      clearInterval(yonlendirmeSayaci);
      location.href = hedef;
    }
  }, 1000);
}
$("burada-kal").addEventListener("click", () => {
  clearInterval(yonlendirmeSayaci);
  $("sonra").hidden = true;
});
