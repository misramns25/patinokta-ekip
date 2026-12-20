// PK-52: Veteriner ve yardımlaşma ağı
const $ = (id) => document.getElementById(id);
const token = gonulluToken();
let konum = null;
let veterinerler = [];

function yetkili(secenekler = {}) {
  if (!token) return secenekler;
  return { ...secenekler, headers: { ...(secenekler.headers || {}), Authorization: `Bearer ${token}` } };
}

function mesajYaz(id, metin, tur) {
  $(id).textContent = metin;
  $(id).className = `mesaj ${tur}`;
}

function yolTarifi(enlem, boylam) {
  return `https://www.google.com/maps/dir/?api=1&destination=${enlem},${boylam}`;
}

/* ---------- Bölgeler ---------- */
async function bolgeleriYukle() {
  try {
    const bolgeler = await apiGetir("/api/lokasyonlar");
    $("cagri-bolge").insertAdjacentHTML("beforeend",
      bolgeler.map((b) => `<option value="${b.id}">${esc(b.ad)}</option>`).join(""));
  } catch { /* bölge listesi gelmezse konum kullanılabilir */ }
}

/* ---------- Konum ---------- */
$("konum-al").addEventListener("click", () => {
  if (!navigator.geolocation) {
    $("konum-durum").textContent = "Tarayıcın konum paylaşmayı desteklemiyor; bölge seç.";
    return;
  }
  $("konum-durum").textContent = "Konumun alınıyor…";
  navigator.geolocation.getCurrentPosition((p) => {
    konum = { enlem: +p.coords.latitude.toFixed(6), boylam: +p.coords.longitude.toFixed(6) };
    $("konum-durum").textContent = "📍 Konumun eklendi.";
  }, () => {
    $("konum-durum").textContent = "Konum alınamadı; listeden bölge seç.";
  }, { enableHighAccuracy: true, timeout: 10000 });
});

/* ---------- Çağrı aç ---------- */
$("cagri-form").addEventListener("submit", async (olay) => {
  olay.preventDefault();
  const aciklama = $("aciklama").value.trim();
  const bolge = $("cagri-bolge").value;
  if (aciklama.length < 5) return mesajYaz("cagri-mesaj", "Ne gördüğünü kısaca yaz (en az 5 harf).", "hata");
  if (!bolge && !konum) return mesajYaz("cagri-mesaj", "Konumunu paylaş ya da bir bölge seç.", "hata");
  $("cagri-gonder").disabled = true;
  try {
    const c = await apiGetir("/api/yardim", yetkili({
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        aciklama,
        aciliyet: document.querySelector('input[name="aciliyet"]:checked').value,
        lokasyon_id: bolge ? Number(bolge) : null,
        enlem: konum?.enlem ?? null, boylam: konum?.boylam ?? null,
        iletisim: $("cagri-iletisim").value.trim() || null,
      }),
    }));
    mesajYaz("cagri-mesaj", c.yeni
      ? "🙏 Çağrın gönüllülere iletildi. Acilse aşağıdaki açık veterinerlerden birini de arayabilirsin."
      : `🙏 Bu hayvan için az önce açılmış bir çağrı vardı; bildirimin ona eklendi (${c.bildiren_sayisi} kişi bildirdi).` +
        (c.durum === "ustlenildi" ? " Bir gönüllü zaten yolda." : ""), "tamam");
    cagriKaydet(c.id);
    $("cagri-form").reset();
    konum = null;
    $("konum-durum").textContent = "";
    cagrilariYukle();
    benimCagrilarim();
  } catch (e) {
    mesajYaz("cagri-mesaj", e.message, "hata");
  } finally {
    $("cagri-gonder").disabled = false;
  }
});

/* ---------- Çağrı listesi (gönüllü) ---------- */
function cagriSatiri(c) {
  const yer = c.enlem != null
    ? `<a href="${yolTarifi(c.enlem, c.boylam)}" target="_blank" rel="noopener">📍 Yol tarifi</a>`
    : esc(c.bolge || "");
  const vetSecenek = veterinerler.map((v) =>
    `<option value="${v.id}">${esc(v.ad)}${v.su_an_acik ? " · şu an açık" : " · kapalı"}</option>`).join("");
  let dugmeler = "";
  if (c.durum === "acik") {
    dugmeler = `<select data-vet="${c.id}" aria-label="Götüreceğin veteriner"><option value="">Veteriner seç (isteğe bağlı)</option>${vetSecenek}</select>
      <button class="btn kucuk" data-islem="ustlen" data-id="${c.id}" type="button">🙋‍♀️ Ben götürüyorum</button>`;
  } else if (c.benim) {
    dugmeler = `${c.veteriner ? "" : `<select data-teslim-vet="${c.id}" aria-label="Teslim ettiğin veteriner"><option value="">Hangi veterinere?</option>${vetSecenek}</select>`}
      <button class="btn kucuk" data-islem="tamamla" data-id="${c.id}" type="button">✅ Veterinere teslim ettim</button>
      <button class="btn kucuk ikincil" data-islem="birak" data-id="${c.id}" type="button">Başkası götürsün</button>`;
  }
  return `<li class="${c.aciliyet === "acil" ? "acil" : ""} ${c.benim ? "benim" : ""}">
    <div class="satir-ust">
      <b>${c.aciliyet === "acil" ? '<span class="etiket acil">🚨 Acil</span> ' : ""}${esc(c.aciklama)}</b>
      <small class="bos-durum">${zamanMetni(c.tarih)}${c.bildiren_sayisi > 1 ? ` · 👥 ${c.bildiren_sayisi} kişi bildirdi` : ""}</small>
    </div>
    <div class="bos-durum">${yer}${c.bolge && c.enlem != null ? ` · ${esc(c.bolge)}` : ""}
      ${c.durum === "ustlenildi" ? ` · <b>${esc(c.ustlenen || "Bir gönüllü")}</b> götürüyor${c.veteriner ? ` → ${esc(c.veteriner)}` : ""}` : ""}</div>
    ${c.benim && c.iletisim ? `<div>Çağrıyı açan: <a href="tel:${esc(c.iletisim.replace(/\s/g, ""))}">${esc(c.iletisim)}</a></div>` : ""}
    ${dugmeler ? `<div class="dugmeler">${dugmeler}</div>` : ""}
  </li>`;
}

/* ---------- PK-64: Yeni çağrı uyarısı (sayfa açıkken; telefon bildirimi olarak) ---------- */
const GORULEN = new Set();
let ilkYukleme = true;
function bildirimDurumu() {
  if (!token || !("Notification" in window)) return;
  const b = $("bildirim-ac");
  b.classList.remove("gizli");
  if (Notification.permission === "granted") { b.textContent = "🔔 Yeni çağrı uyarıları açık"; b.disabled = true; }
  if (Notification.permission === "denied") { b.textContent = "🔕 Bildirimler tarayıcıda kapalı"; b.disabled = true; }
}
$("bildirim-ac").addEventListener("click", async () => { await Notification.requestPermission(); bildirimDurumu(); });

async function yeniCagriUyarisi(liste) {
  const yeniler = liste.filter((c) => c.durum === "acik" && !GORULEN.has(c.id));
  liste.forEach((c) => GORULEN.add(c.id));
  if (ilkYukleme) { ilkYukleme = false; return; }
  if (!yeniler.length || !("Notification" in window) || Notification.permission !== "granted") return;
  for (const c of yeniler) {
    const baslik = c.aciliyet === "acil" ? "🚨 Acil yardım çağrısı" : "🩺 Yeni yardım çağrısı";
    const secenek = { body: `${c.aciklama}${c.bolge ? " · " + c.bolge : ""}`, icon: "/static/img/ikon-192.png",
      tag: `cagri-${c.id}`, data: { url: "/veteriner" } };
    try {
      const kayit = await navigator.serviceWorker?.getRegistration();
      if (kayit) kayit.showNotification(baslik, secenek); else new Notification(baslik, secenek);
    } catch { /* bildirim gösterilemedi */ }
  }
}

async function cagrilariYukle() {
  if (!token) return;
  $("cagri-giris").classList.add("gizli");
  try {
    const liste = await apiGetir("/api/yardim", yetkili());
    yeniCagriUyarisi(liste);
    $("cagri-liste").innerHTML = liste.length ? liste.map(cagriSatiri).join("")
      : '<li class="bos-durum">Şu an yardım bekleyen hayvan yok. 😺</li>';
  } catch (e) {
    if (e.status === 401) {
      gonulluTokenKaydet("");
      $("cagri-giris").classList.remove("gizli");
      return;
    }
    mesajYaz("liste-mesaj", e.message, "hata");
  }
}

$("cagri-liste").addEventListener("click", async (olay) => {
  const buton = olay.target.closest("button[data-islem]");
  if (!buton) return;
  const { islem, id } = buton.dataset;
  const secim = document.querySelector(`select[data-vet="${id}"]`);
  const teslimVet = document.querySelector(`select[data-teslim-vet="${id}"]`);
  buton.disabled = true;
  try {
    await apiGetir(`/api/yardim/${id}/${islem}`, yetkili({
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: islem === "ustlen" ? JSON.stringify({ veteriner_id: secim && secim.value ? Number(secim.value) : null })
        : islem === "tamamla" ? JSON.stringify({ veteriner_id: teslimVet && teslimVet.value ? Number(teslimVet.value) : null }) : null,
    }));
    mesajYaz("liste-mesaj", islem === "ustlen" ? "Teşekkürler! Çağrı senin üzerinde; diğer gönüllüler de bunu görüyor."
      : islem === "tamamla" ? "Harikasın! 😻 Çağrı kapatıldı." : "Çağrı tekrar açıldı, başka bir gönüllü üstlenebilir.", "tamam");
  } catch (e) {
    mesajYaz("liste-mesaj", e.message, "hata");
  }
  cagrilariYukle();
});

/* ---------- Veterinerler ---------- */
function vetSatiri(v) {
  const saat = v.yirmi_dort_saat ? "7/24 açık" : `${v.acilis}–${v.kapanis}`;
  const tel = v.telefon
    ? `<a class="btn kucuk" href="tel:${esc(v.telefon.replace(/\s/g, ""))}">📞 ${esc(v.telefon)}</a>`
    : `<small class="bos-durum">📞 Telefon gönüllülere açık · <a href="/gonullu">gönüllü girişi</a></small>`;
  const aktiflik = v.teslim_toplam
    ? `🐾 Son 30 günde <b>${v.teslim_30g}</b> · toplam <b>${v.teslim_toplam}</b> hayvan · son teslim ${zamanMetni(v.son_teslim)}`
    : "🐾 Henüz kayıtlı teslim yok";
  return `<li class="${v.su_an_acik ? "" : "kapali-vet"}">
    <div class="satir-ust">
      <b>🩺 ${esc(v.ad)}</b>
      <span class="etiket ${v.su_an_acik ? "acik" : "kapali"}">${v.su_an_acik ? "Şu an açık" : "Şu an kapalı"}</span>
    </div>
    <div class="bos-durum">${[v.klinik, v.bolge, v.adres].filter(Boolean).map(esc).join(" · ")} · ${saat}</div>
    <div class="vet-aktiflik">${aktiflik}</div>
    <div class="dugmeler">${tel}
      ${v.teslim_toplam ? `<button class="btn kucuk ikincil" type="button" data-tedavi="${v.id}">Tedavi geçmişi</button>` : ""}</div>
    <ol class="tedavi-liste gizli" id="tedavi-${v.id}"></ol>
  </li>`;
}

$("vet-liste").addEventListener("click", async (olay) => {
  const b = olay.target.closest("button[data-tedavi]");
  if (!b) return;
  const liste = $(`tedavi-${b.dataset.tedavi}`);
  if (!liste.classList.contains("gizli")) { liste.classList.add("gizli"); return; }
  try {
    const kayitlar = await apiGetir(`/api/veterinerler/${b.dataset.tedavi}/gecmis`);
    liste.innerHTML = kayitlar.map((k) =>
      `<li><small>${esc(new Date(k.tarih + "Z").toLocaleDateString("tr-TR"))}${k.bolge ? ` · ${esc(k.bolge)}` : ""}</small> ${esc(k.aciklama)}</li>`).join("");
    liste.classList.remove("gizli");
  } catch (e) { liste.innerHTML = `<li class="bos-durum">${esc(e.message)}</li>`; liste.classList.remove("gizli"); }
});

/* ---------- PK-59: Açtığım çağrılar (girişsiz de çalışır, bu tarayıcıda saklanır) ---------- */
const CAGRI_ANAHTAR = "patikap_cagrilarim";
function cagrilarim() {
  try { return JSON.parse(localStorage.getItem(CAGRI_ANAHTAR) || "[]"); } catch { return []; }
}
function cagriKaydet(id) {
  const liste = [id, ...cagrilarim().filter((x) => x !== id)].slice(0, 10);
  try { localStorage.setItem(CAGRI_ANAHTAR, JSON.stringify(liste)); } catch { /* depolama kapalı */ }
}
const DURUM_METNI = {
  acik: "🔴 Gönüllü bekleniyor", ustlenildi: "🟡 Bir gönüllü hayvanı götürüyor",
  tamamlandi: "✅ Veterinere ulaştı", iptal: "✖️ Kapatıldı",
};
async function benimCagrilarim() {
  const idler = cagrilarim();
  if (!idler.length) return;
  const durumlar = (await Promise.all(idler.map((id) => apiGetir(`/api/yardim/${id}/durum`).catch(() => null)))).filter(Boolean);
  if (!durumlar.length) return;
  $("benim-liste").innerHTML = durumlar.map((d) => `
    <li><div class="satir-ust"><b>${DURUM_METNI[d.durum] || esc(d.durum)}${d.veteriner ? ` · ${esc(d.veteriner)}` : ""}</b>
      <small class="bos-durum">açıldı ${zamanMetni(d.tarih)} · güncellendi ${zamanMetni(d.guncelleme)}</small></div>
      ${d.bildiren_sayisi > 1 ? `<small class="bos-durum">👥 ${d.bildiren_sayisi} kişi bildirdi</small>` : ""}</li>`).join("");
  $("benim-kart").classList.remove("gizli");
}

async function veterinerleriYukle() {
  try {
    veterinerler = await apiGetir("/api/veterinerler", yetkili());
  } catch { veterinerler = []; }
  const goster = $("yalniz-acik").checked ? veterinerler.filter((v) => v.su_an_acik) : veterinerler;
  $("vet-liste").innerHTML = goster.length ? goster.map(vetSatiri).join("")
    : `<li class="bos-durum">${$("yalniz-acik").checked ? "Şu an açık gönüllü veteriner yok." : "Henüz gönüllü veteriner eklenmedi."}</li>`;
}
$("yalniz-acik").addEventListener("change", veterinerleriYukle);

(async () => {
  bolgeleriYukle();
  benimCagrilarim();
  bildirimDurumu();
  await veterinerleriYukle();
  cagrilariYukle();
  setInterval(() => { veterinerleriYukle(); cagrilariYukle(); benimCagrilarim(); }, 30000);
})();
