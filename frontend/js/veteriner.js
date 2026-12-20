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
    $("cagri-form").reset();
    konum = null;
    $("konum-durum").textContent = "";
    cagrilariYukle();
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
    dugmeler = `<button class="btn kucuk" data-islem="tamamla" data-id="${c.id}" type="button">✅ Veterinere teslim ettim</button>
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

async function cagrilariYukle() {
  if (!token) return;
  $("cagri-giris").classList.add("gizli");
  try {
    const liste = await apiGetir("/api/yardim", yetkili());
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
  buton.disabled = true;
  try {
    await apiGetir(`/api/yardim/${id}/${islem}`, yetkili({
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: islem === "ustlen" ? JSON.stringify({ veteriner_id: secim && secim.value ? Number(secim.value) : null }) : null,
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
    ? `<a class="btn kucuk" href="tel:${esc(v.telefon.replace(/\s/g, ""))}">📞 ${esc(v.telefon)}</a>` : "";
  return `<li class="${v.su_an_acik ? "" : "kapali-vet"}">
    <div class="satir-ust">
      <b>🩺 ${esc(v.ad)}</b>
      <span class="etiket ${v.su_an_acik ? "acik" : "kapali"}">${v.su_an_acik ? "Şu an açık" : "Şu an kapalı"}</span>
    </div>
    <div class="bos-durum">${[v.klinik, v.bolge, v.adres].filter(Boolean).map(esc).join(" · ")} · ${saat}</div>
    ${tel ? `<div class="dugmeler">${tel}</div>` : ""}
  </li>`;
}

async function veterinerleriYukle() {
  try {
    veterinerler = await apiGetir("/api/veterinerler", yetkili());
  } catch { veterinerler = []; }
  const goster = $("yalniz-acik").checked ? veterinerler.filter((v) => v.su_an_acik) : veterinerler;
  $("vet-liste").innerHTML = goster.length ? goster.map(vetSatiri).join("")
    : `<li class="bos-durum">${$("yalniz-acik").checked ? "Şu an açık gönüllü veteriner yok." : "Henüz gönüllü veteriner eklenmedi."}</li>`;
  $("vet-giris").classList.toggle("gizli", !!token || !veterinerler.length);
}
$("yalniz-acik").addEventListener("change", veterinerleriYukle);

(async () => {
  bolgeleriYukle();
  await veterinerleriYukle();
  cagrilariYukle();
  setInterval(() => { veterinerleriYukle(); cagrilariYukle(); }, 60000);
})();
