// QR'dan açılan kap sayfası: /kap/HB-001
const kod = decodeURIComponent(location.pathname.split("/").filter(Boolean).pop() || "");

const DURUM_METNI = {
  dolu: "Kap dolu 🟢",
  bos: "Kap boş 🔴",
  bilinmiyor: "Durum bilinmiyor",
};
const ARIZA_METNI = { kirik: "kırık", kirli: "kirli" };

const $ = (id) => document.getElementById(id);
let secilenTur = null;

function mesajGoster(metin, hata = false) {
  const m = $("mesaj");
  m.textContent = metin;
  m.classList.toggle("hata", hata);
  m.hidden = false;
}

async function kapYukle() {
  const yanit = await fetch(`/api/kap/${encodeURIComponent(kod)}`);
  if (!yanit.ok) {
    $("kap-kod").textContent = "Kap bulunamadı";
    $("butonlar").hidden = true;
    $("durum-kutu").hidden = true;
    return;
  }
  const kap = await yanit.json();
  $("kap-kod").textContent = kap.kod;
  $("kap-yer").textContent = [kap.lokasyon, kap.aciklama, TURLER[kap.tur] + " kabı"].filter(Boolean).join(" · ");

  const kutu = $("durum-kutu");
  kutu.className = `durum durum-${kap.doluluk}`;
  $("durum-metin").textContent = DURUM_METNI[kap.doluluk];
  const satirlar = [];
  if (kap.son_guncelleme) satirlar.push(`Son bildirim: ${zamanMetni(kap.son_guncelleme)}`);
  if (kap.son_doldurulma) satirlar.push(`Son doldurulma: ${zamanMetni(kap.son_doldurulma)} 🥣`);
  $("durum-zaman").textContent = satirlar.join(" · ");

  // Kap boşsa "Ben doldurdum" butonu dikkat çeksin
  $("doldurdum").classList.toggle("vurgu", kap.doluluk === "bos");

  const uyari = $("ariza-uyari");
  if (kap.acik_arizalar.length) {
    const turler = [...new Set(kap.acik_arizalar.map((a) => ARIZA_METNI[a.tur]))].join(" ve ");
    uyari.textContent = `⚠️ Bu kap ${turler} olarak bildirildi, belediyeye iletildi.`;
    uyari.hidden = false;
  } else {
    uyari.hidden = true;
  }
}

async function bildirimGonder(tur, notMetni) {
  document.querySelectorAll(".btn").forEach((b) => (b.disabled = true));
  try {
    const yanit = await fetch(`/api/kap/${encodeURIComponent(kod)}/bildirim`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ tur, not_metni: notMetni || null }),
    });
    const veri = await yanit.json();
    if (yanit.status === 429) {
      mesajGoster("Bu kap için az önce bildirim yaptın. 10 dakika sonra tekrar deneyebilirsin.", true);
    } else if (!yanit.ok) {
      mesajGoster(veri.detail || "Bir hata oluştu, tekrar dene.", true);
    } else {
      mesajGoster(veri.mesaj);
      $("not-alani").hidden = true;
      await kapYukle();
    }
  } catch {
    mesajGoster("Bağlantı hatası. İnternetini kontrol edip tekrar dene.", true);
  } finally {
    document.querySelectorAll(".btn").forEach((b) => (b.disabled = false));
  }
}

document.querySelectorAll("[data-tur]").forEach((buton) => {
  buton.addEventListener("click", () => {
    document.querySelectorAll("[data-tur]").forEach((b) => b.classList.remove("secili"));
    buton.classList.add("secili");
    secilenTur = buton.dataset.tur;
    if (secilenTur === "kirik" || secilenTur === "kirli") {
      $("not-alani").hidden = false;   // arızada not sorulur
      $("not").focus();
    } else {
      $("not-alani").hidden = true;
      bildirimGonder(secilenTur);      // dolu/boş tek dokunuşla gider
    }
  });
});

$("gonder").addEventListener("click", () => bildirimGonder(secilenTur, $("not").value.trim()));

kapYukle();
