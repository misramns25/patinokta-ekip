// PK-49: Bağış sayfası
const $ = (id) => document.getElementById(id);
const BIRIM = { mama: "kg", kap: "adet", para: "TL", veteriner: "TL" };
const VARSAYILAN = { mama: 5, kap: 1, para: 100, veteriner: 200 };
const sayi = new Intl.NumberFormat("tr-TR");

function seciliTur() {
  return document.querySelector('input[name="tur"]:checked').value;
}

document.querySelectorAll('input[name="tur"]').forEach((r) =>
  r.addEventListener("change", () => {
    const tur = seciliTur();
    $("birim").textContent = BIRIM[tur];
    $("miktar").value = VARSAYILAN[tur];
  })
);

async function ozetYukle() {
  try {
    const o = await apiGetir("/api/bagis/ozet");
    $("o-mama").textContent = sayi.format(o.mama_kg);
    $("o-kap").textContent = sayi.format(o.kap_adet);
    $("o-para").textContent = sayi.format(o.para_tl);
    $("o-vet").textContent = sayi.format(o.veteriner_tl);
    $("o-kisi").textContent = sayi.format(o.bagisci_sayisi);
  } catch { /* sayılar boş kalır */ }
}

async function bolgeleriYukle() {
  try {
    const bolgeler = await apiGetir("/api/lokasyonlar");
    $("bolge").insertAdjacentHTML("beforeend",
      bolgeler.map((b) => `<option value="${b.id}">${esc(b.ad)}</option>`).join(""));
  } catch { /* yalnızca "en çok ihtiyaç olan" seçeneği kalır */ }
}

$("bagis-form").addEventListener("submit", async (olay) => {
  olay.preventDefault();
  const mesaj = $("mesaj");
  const ad = $("ad").value.trim();
  const iletisim = $("iletisim").value.trim();
  const miktar = Number($("miktar").value);
  if (ad.length < 2 || iletisim.length < 5 || !Number.isInteger(miktar) || miktar < 1) {
    mesaj.textContent = "Adını, iletişim bilgini ve 1 veya daha büyük bir miktarı yaz.";
    mesaj.className = "mesaj hata";
    return;
  }
  $("gonder").disabled = true;
  try {
    const v = await apiGetir("/api/bagis", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        ad, iletisim, tur: seciliTur(), miktar,
        lokasyon_id: $("bolge").value ? Number($("bolge").value) : null,
        notu: $("notu").value.trim() || null,
      }),
    });
    mesaj.textContent = `😻 ${v.mesaj}`;
    mesaj.className = "mesaj tamam";
    $("bagis-form").reset();   // tür seçimi formun dışında, korunur
    $("birim").textContent = BIRIM[seciliTur()];
    $("miktar").value = VARSAYILAN[seciliTur()];
    ozetYukle();
  } catch (e) {
    mesaj.textContent = e.message;
    mesaj.className = "mesaj hata";
  } finally {
    $("gonder").disabled = false;
  }
});

// /bagis?tur=veteriner gibi bağlantılarla tür önceden seçilir
const istenenTur = new URLSearchParams(location.search).get("tur");
const turKutusu = istenenTur && document.querySelector(`input[name="tur"][value="${CSS.escape(istenenTur)}"]`);
if (turKutusu) { turKutusu.checked = true; turKutusu.dispatchEvent(new Event("change")); }

ozetYukle();
bolgeleriYukle();
