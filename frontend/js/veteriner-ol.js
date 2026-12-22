// PK-67: Gönüllü veterinerin başvurusu, girişi ve kendi sayfası
const $ = (id) => document.getElementById(id);
const ANAHTAR = "patikap_veteriner";
let token = "";
try { token = localStorage.getItem(ANAHTAR) || ""; } catch { /* depolama kapalı */ }
let kayit = null;

function tokenKaydet(t) {
  token = t;
  try { t ? localStorage.setItem(ANAHTAR, t) : localStorage.removeItem(ANAHTAR); } catch { /* depolama kapalı */ }
}
function yetkili(secenekler = {}) {
  return { ...secenekler, headers: { ...(secenekler.headers || {}), Authorization: `Bearer ${token}` } };
}
function yaz(id, metin, tur = "") { $(id).textContent = metin; $(id).className = `mesaj ${tur}`; }
async function api(yol, secenekler = {}) {
  try {
    return await apiGetir(yol, yetkili(secenekler));
  } catch (e) {
    if (e.status === 401) { cikis(); }
    throw e;
  }
}
const json = (govde, method = "POST") => ({ method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(govde) });

/* ---------- Bölgeler ---------- */
apiGetir("/api/lokasyonlar").then((liste) => {
  const secenek = liste.map((b) => `<option value="${b.id}">${esc(b.ad)}</option>`).join("");
  $("bolge").insertAdjacentHTML("beforeend", secenek);
  $("p-bolge").insertAdjacentHTML("beforeend", secenek);
  if (kayit) $("p-bolge").value = kayit.lokasyon_id ?? "";
}).catch(() => {});

/* ---------- Sekmeler ---------- */
function sekme(basvur) {
  $("giris-form").classList.toggle("gizli", basvur);
  $("basvur-form").classList.toggle("gizli", !basvur);
  $("sekme-giris").classList.toggle("aktif", !basvur);
  $("sekme-basvur").classList.toggle("aktif", basvur);
}
$("sekme-giris").onclick = () => sekme(false);
$("sekme-basvur").onclick = () => sekme(true);

/* ---------- Giriş ---------- */
$("giris-form").addEventListener("submit", async (o) => {
  o.preventDefault();
  $("g-gonder").disabled = true;
  try {
    const v = await apiGetir("/api/auth/giris", json({ email: $("g-email").value.trim(), sifre: $("g-sifre").value }));
    if (v.rol !== "veteriner") {
      yaz("g-mesaj", "Bu hesap bir veteriner hesabı değil. Gönüllüysen gönüllü girişini kullan.", "hata");
      return;
    }
    tokenKaydet(v.access_token);
    $("g-sifre").value = "";
    await iceriAc();
  } catch (e) {
    yaz("g-mesaj", e.message, "hata");
  } finally {
    $("g-gonder").disabled = false;
  }
});

/* ---------- Hesap açma ---------- */
$("basvur-form").addEventListener("submit", async (o) => {
  o.preventDefault();
  const ad = $("ad").value.trim(), email = $("email").value.trim(), sifre = $("sifre").value;
  if (ad.length < 2 || !email.includes("@") || sifre.length < 8) {
    return yaz("b-mesaj", "Adını, e-postanı ve en az 8 karakterli bir şifre yaz.", "hata");
  }
  $("b-gonder").disabled = true;
  try {
    const v = await apiGetir("/api/veteriner/hesap", json({
      ad, email, sifre,
      telefon: $("telefon").value.trim() || null, klinik: $("klinik").value.trim() || null,
      lokasyon_id: $("bolge").value ? Number($("bolge").value) : null, adres: $("adres").value.trim() || null,
      acilis: $("acilis").value || "09:00", kapanis: $("kapanis").value || "18:00",
      yirmi_dort_saat: $("yirmi-dort").checked, herkese_acik: $("herkese-acik").checked, izin: $("izin").checked,
    }));
    tokenKaydet(v.access_token);
    $("sifre").value = "";
    await iceriAc();
  } catch (e) {
    yaz("b-mesaj", e.message, "hata");
  } finally {
    $("b-gonder").disabled = false;
  }
});

/* ---------- Veteriner sayfası ---------- */
function cikis() {
  tokenKaydet("");
  kayit = null;
  $("iceri").classList.add("gizli");
  $("disari").classList.remove("gizli");
  $("cikis").classList.add("gizli");
}
$("cikis").onclick = cikis;

function durumYaz() {
  $("vet-ad").textContent = kayit.ad;
  let durum;
  if (!kayit.aktif) durum = "⏳ Başvurun belediyenin onayını bekliyor. Onaylanınca gönüllüler seni listede görecek.";
  else if (!kayit.musait) durum = "⏸️ Şu an müsait değilsin; listede “şu an kapalı” görünüyorsun.";
  else durum = kayit.su_an_acik ? "🟢 Listede “şu an açık” görünüyorsun." : `Listede görünüyorsun; çalışma saatin ${kayit.yirmi_dort_saat ? "7/24" : kayit.acilis + "–" + kayit.kapanis}.`;
  $("vet-durum").textContent = durum;
  $("musait").checked = kayit.musait;
  $("musait-yazi").textContent = kayit.musait ? "Şu an hayvan kabul edebilirim" : "Şu an hayvan kabul edemiyorum";
  $("t-30").textContent = kayit.teslim_30g;
  $("t-toplam").textContent = kayit.teslim_toplam;
}

function profilDoldur() {
  $("p-telefon").value = kayit.telefon || "";
  $("p-klinik").value = kayit.klinik || "";
  $("p-bolge").value = kayit.lokasyon_id ?? "";
  $("p-adres").value = kayit.adres || "";
  $("p-acilis").value = kayit.acilis;
  $("p-kapanis").value = kayit.kapanis;
  $("p-724").checked = kayit.yirmi_dort_saat;
  $("p-herkes").checked = kayit.herkese_acik;
}

function profilGovdesi(ek = {}) {
  return {
    telefon: $("p-telefon").value.trim(), klinik: $("p-klinik").value.trim() || null,
    lokasyon_id: $("p-bolge").value ? Number($("p-bolge").value) : null, adres: $("p-adres").value.trim() || null,
    acilis: $("p-acilis").value || "09:00", kapanis: $("p-kapanis").value || "18:00",
    yirmi_dort_saat: $("p-724").checked, herkese_acik: $("p-herkes").checked, musait: $("musait").checked, ...ek,
  };
}

$("profil-form").addEventListener("submit", async (o) => {
  o.preventDefault();
  try {
    kayit = await api("/api/veteriner/ben", json(profilGovdesi(), "PUT"));
    durumYaz();
    yaz("p-mesaj", "Kaydedildi.", "tamam");
  } catch (e) { yaz("p-mesaj", e.message, "hata"); }
});

$("musait").addEventListener("change", async () => {
  try {
    kayit = await api("/api/veteriner/ben", json(profilGovdesi(), "PUT"));
    durumYaz();
  } catch (e) {
    $("musait").checked = !$("musait").checked;
    yaz("p-mesaj", e.message, "hata");
  }
});

function cagriSatiri(c, bana) {
  const yer = c.enlem != null
    ? `<a href="https://www.google.com/maps/dir/?api=1&destination=${c.enlem},${c.boylam}" target="_blank" rel="noopener">📍 Konum</a>`
    : esc(c.bolge || "");
  const durum = { acik: "🔴 Gönüllü bekleniyor", ustlenildi: "🟡 Sana getiriliyor", tamamlandi: "✅ Teslim alındı", iptal: "✖️ Kapandı" }[c.durum] || c.durum;
  return `<li class="${c.aciliyet === "acil" ? "acil" : ""} ${bana && c.durum === "ustlenildi" ? "benim" : ""}">
    <div class="satir-ust"><b>${c.aciliyet === "acil" ? '<span class="etiket acil">🚨 Acil</span> ' : ""}${esc(c.aciklama)}</b>
      <small class="bos-durum">${zamanMetni(c.tarih)}</small></div>
    <div class="bos-durum">${yer}${c.bolge && c.enlem != null ? " · " + esc(c.bolge) : ""} · ${durum}${c.ustlenen ? ` · getiren: ${esc(c.ustlenen)}` : ""}${c.bildiren_sayisi > 1 ? ` · 👥 ${c.bildiren_sayisi}` : ""}</div>
    ${bana && c.iletisim ? `<div>Çağrıyı açan: <a href="tel:${esc(c.iletisim.replace(/\s/g, ""))}">${esc(c.iletisim)}</a></div>` : ""}
    ${bana && c.durum === "ustlenildi" ? `<div class="dugmeler"><button class="btn kucuk" type="button" data-teslim="${c.id}">✅ Hayvanı teslim aldım</button></div>` : ""}
  </li>`;
}

async function cagrilariYukle() {
  try {
    const liste = await api("/api/veteriner/cagrilar");
    const bana = liste.filter((c) => c.benim), acik = liste.filter((c) => !c.benim);
    $("t-yolda").textContent = bana.filter((c) => c.durum === "ustlenildi").length;
    $("bana-liste").innerHTML = bana.length ? bana.map((c) => cagriSatiri(c, true)).join("")
      : '<li class="bos-durum">Sana yönlendirilmiş bir çağrı yok.</li>';
    $("acik-liste").innerHTML = acik.length ? acik.map((c) => cagriSatiri(c, false)).join("")
      : '<li class="bos-durum">Bölgende gönüllü bekleyen çağrı yok. 😺</li>';
  } catch (e) { yaz("c-mesaj", e.message, "hata"); }
}

$("bana-liste").addEventListener("click", async (o) => {
  const b = o.target.closest("button[data-teslim]");
  if (!b) return;
  b.disabled = true;
  try {
    await api(`/api/veteriner/cagrilar/${b.dataset.teslim}/teslim-aldim`, { method: "POST" });
    yaz("c-mesaj", "Teşekkürler! Teslim kaydedildi, tedavi geçmişine eklendi.", "tamam");
    kayit = await api("/api/veteriner/ben");
    durumYaz();
  } catch (e) { yaz("c-mesaj", e.message, "hata"); }
  cagrilariYukle();
});

async function iceriAc() {
  try {
    kayit = await api("/api/veteriner/ben");
  } catch (e) {
    if (e.status === 403) { cikis(); yaz("g-mesaj", "Bu hesap bir veteriner hesabı değil.", "hata"); }
    else yaz("g-mesaj", e.message, "hata");
    return;
  }
  $("disari").classList.add("gizli");
  $("iceri").classList.remove("gizli");
  $("cikis").classList.remove("gizli");
  durumYaz();
  profilDoldur();
  cagrilariYukle();
}

if (token) iceriAc();
setInterval(() => { if (kayit) cagrilariYukle(); }, 30000);
