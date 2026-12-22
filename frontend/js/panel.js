// Belediye paneli
const $ = (id) => document.getElementById(id);
let token = sessionStorage.getItem("patikap_token") || "";
let bolgeler = [];
let secimHaritasi = null, isaret = null, secilenKonum = null;

const ARIZA_ADI = { kirik: "⚠️ Kırık", kirli: "🧽 Kirli" };

function yetkili(secenekler = {}) {
  return { ...secenekler, headers: { ...(secenekler.headers || {}), Authorization: `Bearer ${token}` } };
}

// Oturum düşerse girişe dön
async function yetkiliApi(yol, secenekler = {}) {
  try {
    return await apiGetir(yol, yetkili(secenekler));
  } catch (e) {
    if (e.status === 401 || e.status === 403) cikisYap("Oturum süresi doldu, tekrar giriş yapın.");
    throw e;
  }
}

function rozet(durum) {
  const r = DURUMLAR[durum];
  return `<span class="rozet" style="background:${r.renk}">${r.etiket.split(" (")[0]}</span>`;
}

/* ---------- GİRİŞ / ÇIKIŞ ---------- */
$("giris-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  $("giris-mesaj").textContent = "";
  try {
    const veri = await apiGetir("/api/auth/giris", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: $("email").value.trim(), sifre: $("sifre").value }),
    });
    if (veri.rol !== "belediye") {
      $("giris-mesaj").textContent = "Bu panel yalnızca belediye personeline açık.";
      return;
    }
    token = veri.access_token;
    sessionStorage.setItem("patikap_token", token);
    $("sifre").value = "";
    panelAc();
  } catch (err) {
    $("giris-mesaj").textContent = err.message || "E-posta veya şifre hatalı.";
  }
});

function cikisYap(mesaj = "") {
  token = "";
  sessionStorage.removeItem("patikap_token");
  $("panel").classList.add("gizli");
  $("cikis").classList.add("gizli");
  $("giris-kart").classList.remove("gizli");
  $("giris-mesaj").textContent = mesaj;
}
$("cikis").addEventListener("click", () => cikisYap());

async function panelAc() {
  $("giris-kart").classList.add("gizli");
  $("panel").classList.remove("gizli");
  $("cikis").classList.remove("gizli");
  try {
    await raporYukle();            // token geçersizse burada girişe döner
  } catch { return; }
  if (!bolgeler.length) {
    bolgeler = await apiGetir("/api/lokasyonlar");
    $("bolge").innerHTML = bolgeler.map((b) => `<option value="${b.id}">${esc(b.ad)} (${esc(b.kod_on)})</option>`).join("");
  }
  doldurmaFiltreleriKur(bolgeler);
  doldurmaGrafikleriYukle();
  haritaKur();
  arizalariYukle();
  listeYukle();
  personelYukle();
  bagislariYukle();
  veterinerleriYukle();
  yardimlariYukle();
}

/* ---------- RAPOR ---------- */
async function raporYukle() {
  const v = await yetkiliApi("/api/panel/rapor");
  const kutular = [
    ["Toplam kap", v.toplam_kap], ["Dolu", v.dolu], ["Boş", v.bos], ["Mama bitmiş", v.mama_bos],
    ["Su bitmiş", v.su_bos], ["Bilinmiyor", v.bilinmiyor],
    ["Açık arıza", v.acik_ariza], ["Kritik", v.kritik], ["Son 24 saat bildirim", v.bildirim_24s],
  ];
  $("rapor").innerHTML = kutular.map(([ad, s]) => `<div class="sayi"><strong>${s}</strong><span>${ad}</span></div>`).join("");
  bolgeRaporuYukle();
}

/* ---------- PK-36: BÖLGE İSTATİSTİKLERİ ---------- */
async function bolgeRaporuYukle() {
  const govde = $("bolge-raporu");
  try {
    const satirlar = await yetkiliApi("/api/panel/bolgeler");
    const vurgu = (n) => (n > 0 ? `<b class="dikkat">${n}</b>` : n);
    govde.innerHTML = satirlar.map((b) => `<tr>
        <td><b>${esc(b.bolge)}</b></td><td>${b.kap_sayisi}</td><td>${b.dolu}</td><td>${vurgu(b.bos)}</td>
        <td>${vurgu(b.mama_bos)}</td><td>${vurgu(b.su_bos)}</td><td>${vurgu(b.acik_ariza)}</td><td>${vurgu(b.kritik)}</td>
        <td>${b.bildirim_7g}</td><td>${b.doldurma_7g}</td><td>${b.son_bildirim ? zamanMetni(b.son_bildirim) : "–"}</td>
      </tr>`).join("");
  } catch {
    govde.innerHTML = `<tr><td colspan="11" class="bos-durum">Bölge istatistikleri yüklenemedi.</td></tr>`;
  }
}

/* ---------- ARIZALAR ---------- */
async function arizalariYukle() {
  const govde = $("arizalar");
  try {
    const liste = await yetkiliApi("/api/panel/arizalar");
    if (!liste.length) {
      govde.innerHTML = `<tr><td colspan="6" class="bos-durum">Açık arıza yok 🎉</td></tr>`;
      return;
    }
    govde.innerHTML = liste.map((a) => `
      <tr class="${a.oncelikli ? "oncelikli" : ""}">
        <td><b>${esc(a.kap_kod)}</b></td>
        <td>${esc(a.lokasyon)}<br><small>${esc(a.kap_aciklama)}</small></td>
        <td>${ARIZA_ADI[a.tur] || esc(a.tur)}<br><small>${a.bildiren_sayisi} kişi bildirdi</small>${!a.oncelikli && !a.foto_var ? `<br><small class="dogrulanmadi">Doğrulanmadı: tek kişi, fotoğrafsız</small>` : ""}</td>
        <td>${esc(a.not_metni) || "–"}${a.foto_idler.length ? `<br><button class="btn kucuk ikincil" data-foto="${a.foto_idler[0]}">📷 Fotoğrafı gör</button>` : ""}</td>
        <td>${zamanMetni(a.tarih)}</td>
        <td><button class="btn kucuk" data-coz="${a.id}">Çözüldü</button></td>
      </tr>`).join("");
    govde.querySelectorAll("[data-coz]").forEach((b) => (b.onclick = () => arizaCoz(b.dataset.coz, b)));
    govde.querySelectorAll("[data-foto]").forEach((b) => (b.onclick = () => fotoAc(b.dataset.foto)));
  } catch {
    govde.innerHTML = `<tr><td colspan="6">Arızalar alınamadı.</td></tr>`;
  }
}

// Fotoğraf yetki gerektirdiği için <img src> ile değil, token'la indirilip açılır (PK-25)
async function fotoAc(id) {
  // PK-43: Fotoğraf yeni sekmede değil sayfa içinde açılır (tarayıcı açılır pencereyi engellemesin)
  try {
    const yanit = await fetch(`/api/bildirim/${id}/foto`, yetkili());
    if (!yanit.ok) throw new Error();
    const adres = URL.createObjectURL(await yanit.blob());
    $("foto-buyuk").src = adres;
    $("foto-pencere").showModal();
  } catch {
    $("ariza-mesaj").textContent = "Fotoğraf açılamadı.";
    $("ariza-mesaj").className = "mesaj hata";
  }
}
$("foto-kapat").addEventListener("click", () => $("foto-pencere").close());
$("foto-pencere").addEventListener("close", () => URL.revokeObjectURL($("foto-buyuk").src));

async function arizaCoz(id, buton) {
  buton.disabled = true;
  try {
    const v = await yetkiliApi(`/api/bildirim/${id}/coz`, { method: "PATCH" });
    $("ariza-mesaj").textContent = v.mesaj;
    $("ariza-mesaj").className = "mesaj tamam";
    arizalariYukle(); raporYukle(); listeYukle();
  } catch (e) {
    $("ariza-mesaj").textContent = e.message;
    $("ariza-mesaj").className = "mesaj hata";
    buton.disabled = false;
  }
}

/* ---------- HARİTADAN KONUM SEÇME ---------- */
function haritaKur() {
  if (secimHaritasi || !haritaKullanilabilir("secim-harita")) return;
  secimHaritasi = L.map("secim-harita");
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19, attribution: "© OpenStreetMap katkıda bulunanlar",
  }).addTo(secimHaritasi);
  bolgeyeOdaklan();
  secimHaritasi.on("click", (e) => {
    secilenKonum = e.latlng;
    $("konum").value = `${e.latlng.lat.toFixed(6)}, ${e.latlng.lng.toFixed(6)}`;
    if (isaret) isaret.setLatLng(e.latlng);
    else isaret = L.marker(e.latlng).addTo(secimHaritasi);
  });
}

function bolgeyeOdaklan() {
  const b = bolgeler.find((x) => x.id === Number($("bolge").value));
  if (secimHaritasi && b && b.enlem != null) secimHaritasi.setView([b.enlem, b.boylam], 17);
}
$("bolge").addEventListener("change", bolgeyeOdaklan);

/* ---------- KAP EKLE ---------- */
$("ekle").addEventListener("click", async () => {
  const m = $("ekle-mesaj");
  const aciklama = $("aciklama").value.trim();
  if (aciklama.length < 2 || !secilenKonum) {
    m.textContent = "Bir açıklama yazın ve haritada kabın yerine tıklayın.";
    m.className = "mesaj hata";
    return;
  }
  $("ekle").disabled = true;
  try {
    const kap = await yetkiliApi("/api/kap", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        lokasyon_id: Number($("bolge").value), aciklama, tur: $("tur").value, hayvan: $("hayvan").value,
        enlem: secilenKonum.lat, boylam: secilenKonum.lng,
      }),
    });
    m.innerHTML = `${esc(kap.kod)} eklendi. <a href="/api/kap/${encodeURIComponent(kap.kod)}/qr" target="_blank">QR etiketini indir</a>`;
    m.className = "mesaj tamam";
    $("aciklama").value = "";
    listeYukle(); raporYukle();
  } catch (e) {
    m.textContent = `Kaydedilemedi: ${e.message}`;
    m.className = "mesaj hata";
  } finally {
    $("ekle").disabled = false;
  }
});

/* ---------- KAP LİSTESİ ---------- */
// PK-40: Mama ve su için ayrı son doldurulma
const ICERIK_SIMGE = { mama: "🍖", su: "💧" };
function icerikDoldurma(k) {
  if (!k.icerikler || !k.icerikler.length) return k.son_doldurulma ? zamanMetni(k.son_doldurulma) : "–";
  return k.icerikler.map((i) =>
    `${ICERIK_SIMGE[i.icerik]} ${i.son_doldurulma ? zamanMetni(i.son_doldurulma) : "hiç doldurulmadı"}`).join("<br>");
}

async function listeYukle() {
  const govde = $("liste");
  try {
    const kaplar = await apiGetir("/api/kaplar");
    govde.innerHTML = kaplar.map((k) => `
      <tr>
        <td><a href="/kap/${encodeURIComponent(k.kod)}" target="_blank"><b>${esc(k.kod)}</b></a></td>
        <td>${esc(k.lokasyon)}<br><small>${esc(k.aciklama)}</small></td>
        <td>${TURLER[k.tur]}<br><button class="bag sponsor-dugme" type="button" data-sponsor="${esc(k.kod)}" data-ad="${esc(k.sponsor || "")}">${k.sponsor ? "💛 " + esc(k.sponsor) : "+ sponsor"}</button><br><select class="hayvan-sec" data-kod="${esc(k.kod)}" aria-label="${esc(k.kod)} kimin için">${
          Object.entries(HAYVANLAR).map(([d, a]) => `<option value="${d}" ${k.hayvan === d ? "selected" : ""}>${a}</option>`).join("")}</select></td>
        <td>${rozet(k.durum)}${k.mama ? `<br><small>🍖 ${DURUMLAR[k.mama].etiket}</small>` : ""}${k.su ? `<br><small>💧 ${DURUMLAR[k.su].etiket}</small>` : ""}${k.acik_ariza_sayisi && !k.ariza_dogrulandi ? `<br><small class="dogrulanmadi">Arıza bildirimi doğrulanmadı</small>` : ""}</td>
        <td>${zamanMetni(k.son_bildirim)}</td>
        <td>${icerikDoldurma(k)}</td>
        <td><a href="/api/kap/${encodeURIComponent(k.kod)}/qr" target="_blank">QR</a></td>
        <td><button class="btn kucuk ikincil" data-kaldir="${esc(k.kod)}">Kaldır</button></td>
      </tr>`).join("");
    govde.querySelectorAll("[data-kaldir]").forEach((b) => (b.onclick = () => kapKaldir(b.dataset.kaldir)));
  } catch {
    govde.innerHTML = `<tr><td colspan="8">Liste alınamadı.</td></tr>`;
  }
}

// PK-29: Deneme ya da sökülen kabı kaldır (geçmiş bildirimler saklanır)
async function kapKaldir(kod) {
  if (!confirm(`${kod} kaldırılsın mı? Harita ve listeden çıkar, geçmiş bildirimleri saklanır.`)) return;
  try {
    const v = await yetkiliApi(`/api/kap/${encodeURIComponent(kod)}/pasif`, { method: "PATCH" });
    $("liste-mesaj").textContent = v.mesaj;
    $("liste-mesaj").className = "mesaj tamam";
    listeYukle(); raporYukle();
  } catch (e) {
    $("liste-mesaj").textContent = e.message;
    $("liste-mesaj").className = "mesaj hata";
  }
}

/* ---------- PK-39: BELEDİYE PERSONELİ ---------- */
async function personelYukle() {
  try {
    const kisiler = await yetkiliApi("/api/panel/personel");
    $("personel-liste").innerHTML = kisiler.map((k) => `<li><b>${esc(k.ad)}</b> · ${esc(k.email)}</li>`).join("");
  } catch { /* liste gelmezse boş kalır */ }
}

async function personelEkle() {
  const email = $("personel-email").value.trim();
  if (!email) return;
  try {
    const k = await yetkiliApi("/api/panel/personel", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, rol: "belediye" }),
    });
    $("personel-mesaj").textContent = `${k.ad} artık belediye personeli. Bir sonraki girişinde paneli açabilir.`;
    $("personel-mesaj").className = "mesaj tamam";
    $("personel-email").value = "";
    personelYukle();
  } catch (e) {
    $("personel-mesaj").textContent = e.message;
    $("personel-mesaj").className = "mesaj hata";
  }
}
$("personel-ekle").addEventListener("click", personelEkle);

// PK-42: Şifresini unutan kişi için sıfırlama bağlantısı
async function sifreBaglantisiOlustur() {
  const email = $("personel-email").value.trim();
  if (!email) {
    $("personel-mesaj").textContent = "Önce kişinin e-postasını yazın.";
    $("personel-mesaj").className = "mesaj hata";
    return;
  }
  try {
    const v = await yetkiliApi("/api/panel/sifre-baglantisi", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email }),
    });
    $("personel-mesaj").textContent = `${v.ad} için bağlantı hazır (${v.gecerlilik}).`;
    $("personel-mesaj").className = "mesaj tamam";
    $("baglanti").value = v.baglanti;
    $("baglanti-kutu").classList.remove("gizli");
  } catch (e) {
    $("personel-mesaj").textContent = e.message;
    $("personel-mesaj").className = "mesaj hata";
  }
}
$("sifre-baglanti").addEventListener("click", sifreBaglantisiOlustur);
$("baglanti-kopyala").addEventListener("click", async () => {
  try { await navigator.clipboard.writeText($("baglanti").value); $("baglanti-kopyala").textContent = "Kopyalandı"; }
  catch { $("baglanti").select(); }
});

/* ---------- PK-40: VERİ TEMİZLİĞİ ---------- */
async function veriTemizle() {
  if (!confirm("90 günden eski doluluk bildirimleri ve çözülmüş arızalar, 30 günden eski çözülmüş arıza fotoğrafları silinecek. Açık arızalar ve son doldurulma kayıtları korunur. Devam edilsin mi?")) return;
  try {
    const s = await yetkiliApi("/api/panel/temizlik", { method: "POST" });
    $("temizlik-mesaj").textContent = `Silinen: ${s.silinen_doluluk} doluluk bildirimi, ${s.silinen_ariza} eski arıza, ${s.silinen_foto} fotoğraf.`;
    $("temizlik-mesaj").className = "mesaj tamam";
    raporYukle();
  } catch (e) {
    $("temizlik-mesaj").textContent = e.message;
    $("temizlik-mesaj").className = "mesaj hata";
  }
}
$("temizle").addEventListener("click", veriTemizle);

if (token) panelAc();

/* ---------- PK-49: BAĞIŞLAR ---------- */
const BAGIS_BIRIM = { mama: "kg mama", kap: "adet kap", para: "TL destek", veteriner: "TL veteriner" };
const BAGIS_DURUM = { bekliyor: "Bekliyor", teslim_alindi: "Teslim alındı", iptal: "İptal" };

const TAHMIN_ADI = { mama: "🥣 Mama", kap: "🐾 Kap", para: "💛 Destek", veteriner: "🩺 Veteriner" };
const sayiTR = new Intl.NumberFormat("tr-TR");

async function bagisTahminiYukle() {
  try {
    const liste = await yetkiliApi("/api/panel/bagis-tahmini");
    $("bagis-tahmin").innerHTML = liste.map((t) => `
      <div class="tahmin-kart">
        <b>${TAHMIN_ADI[t.tur] || esc(t.tur)}</b>
        <strong>≈ ${sayiTR.format(t.beklenen)} ${esc(t.birim)}</strong>
        <small>${t.bekleyen_soz ? `${sayiTR.format(t.alt)}–${sayiTR.format(t.ust)} ${esc(t.birim)} arası (%80)` : "Bekleyen söz yok"}</small>
        <small>Söz verilen: ${sayiTR.format(t.soz_toplami)} ${esc(t.birim)} (${t.bekleyen_soz} söz)</small>
        <small>Gelme olasılığı: %${Math.round(t.gerceklesme_orani * 100)} · geçmiş ${t.gecmis_teslim} teslim / ${t.gecmis_iptal} iptal</small>
      </div>`).join("");
  } catch { /* tahmin gelmezse boş kalır */ }
}

async function bagislariYukle() {
  bagisTahminiYukle();
  try {
    const liste = await yetkiliApi("/api/panel/bagislar");
    $("bagis-liste").innerHTML = liste.length ? liste.map((b) => `
      <tr>
        <td>${esc(new Date(b.tarih + "Z").toLocaleDateString("tr-TR"))}</td>
        <td>${esc(b.ad)}</td>
        <td>${esc(b.iletisim)}</td>
        <td><b>${b.miktar}</b> ${BAGIS_BIRIM[b.tur] || esc(b.tur)}</td>
        <td>${esc(b.bolge || "En çok ihtiyaç olan")}</td>
        <td>${esc(b.notu || "")}</td>
        <td>${BAGIS_DURUM[b.durum] || esc(b.durum)}</td>
        <td>${b.durum === "bekliyor" ? `
          <button class="btn kucuk" type="button" data-bagis="${b.id}" data-durum="teslim_alindi">Teslim alındı</button>
          <button class="btn kucuk ikincil" type="button" data-bagis="${b.id}" data-durum="iptal">İptal</button>` : ""}</td>
      </tr>`).join("") : `<tr><td colspan="8" class="bos-durum">Henüz bağış sözü yok.</td></tr>`;
  } catch (e) {
    $("bagis-mesaj").textContent = e.message;
    $("bagis-mesaj").className = "mesaj hata";
  }
}

$("bagis-liste").addEventListener("click", async (olay) => {
  const buton = olay.target.closest("button[data-bagis]");
  if (!buton) return;
  buton.disabled = true;
  try {
    await yetkiliApi(`/api/panel/bagislar/${buton.dataset.bagis}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ durum: buton.dataset.durum }),
    });
    bagislariYukle();
  } catch (e) {
    $("bagis-mesaj").textContent = e.message;
    $("bagis-mesaj").className = "mesaj hata";
    buton.disabled = false;
  }
});

/* ---------- PK-52: VETERİNERLER ---------- */
let vetDuzenlenen = null;
let panelVetler = [];

async function veterinerleriYukle() {
  if (!$("vet-bolge").options.length) {
    $("vet-bolge").innerHTML = '<option value="">Bölge yok</option>' +
      bolgeler.map((b) => `<option value="${b.id}">${esc(b.ad)}</option>`).join("");
  }
  try {
    panelVetler = await yetkiliApi("/api/panel/veterinerler");
    $("vet-liste").innerHTML = panelVetler.length ? panelVetler.map((v) => `
      <tr class="${v.aktif ? "" : "soluk-satir"}">
        <td><b>${esc(v.ad)}</b><br><small>${esc(v.klinik || "")}</small><br><small>${v.hesap_bagli ? "🔑 hesabı var" : v.email ? "✉️ " + esc(v.email) + " · hesap açmadı" : "hesap yok"}</small></td>
        <td>${esc(v.telefon || "–")}${v.telefon ? `<br><small>${v.herkese_acik ? "herkese açık" : "yalnızca gönüllüler"}</small>` : ""}<br><small>🐾 ${v.teslim_toplam} teslim</small></td>
        <td>${esc(v.bolge || "–")}</td>
        <td>${v.yirmi_dort_saat ? "7/24" : `${v.acilis}–${v.kapanis}`}</td>
        <td>${v.basvuru ? "🆕 Başvuru – onay bekliyor" : !v.aktif ? "Listede değil" : !v.musait ? "⏸️ Müsait değil" : v.su_an_acik ? "🟢 Açık" : "Kapalı"}</td>
        <td><button class="btn kucuk ${v.basvuru ? "" : "ikincil"}" type="button" data-vet-duzenle="${v.id}">${v.basvuru ? "İncele ve onayla" : "Düzenle"}</button>
          <button class="btn kucuk tehlike" type="button" data-vet-sil="${v.id}">${v.basvuru ? "Reddet" : "Sil"}</button></td>
      </tr>`).join("") : '<tr><td colspan="6" class="bos-durum">Henüz veteriner yok. Yukarıdan ekleyin.</td></tr>';
  } catch (e) {
    $("vet-mesaj").textContent = e.message;
    $("vet-mesaj").className = "mesaj hata";
  }
}

function vetFormu(v = null) {
  vetDuzenlenen = v ? v.id : null;
  $("vet-ad").value = v?.ad || "";
  $("vet-klinik").value = v?.klinik || "";
  $("vet-telefon").value = v?.telefon || "";
  $("vet-email").value = v?.email || "";
  $("vet-bolge").value = v?.lokasyon_id ?? "";
  $("vet-adres").value = v?.adres || "";
  $("vet-acilis").value = v?.acilis || "09:00";
  $("vet-kapanis").value = v?.kapanis || "18:00";
  $("vet-724").checked = !!v?.yirmi_dort_saat;
  $("vet-aktif").checked = v ? v.aktif : true;
  $("vet-herkes").checked = !!v?.herkese_acik;
  $("vet-kaydet").textContent = v ? (v.basvuru ? "Onayla ve kaydet" : "Değişiklikleri kaydet") : "Veteriner ekle";
  if (v && v.basvuru) $("vet-aktif").checked = true;
  $("vet-vazgec").classList.toggle("gizli", !v);
}

$("vet-liste").addEventListener("click", async (olay) => {
  const sil = olay.target.closest("button[data-vet-sil]");
  if (sil) {
    const v = panelVetler.find((x) => x.id === Number(sil.dataset.vetSil));
    if (!v || !confirm(`${v.ad} listeden tamamen silinsin mi? Bu geri alınamaz.`)) return;
    try {
      const sonuc = await yetkiliApi(`/api/panel/veterinerler/${v.id}`, { method: "DELETE" });
      $("vet-mesaj").textContent = sonuc.mesaj;
      $("vet-mesaj").className = "mesaj tamam";
      if (vetDuzenlenen === v.id) vetFormu();
      veterinerleriYukle();
    } catch (e) {
      $("vet-mesaj").textContent = e.message;
      $("vet-mesaj").className = "mesaj hata";
    }
    return;
  }
  const b = olay.target.closest("button[data-vet-duzenle]");
  if (!b) return;
  vetFormu(panelVetler.find((v) => v.id === Number(b.dataset.vetDuzenle)));
  $("vet-ad").scrollIntoView({ behavior: "smooth", block: "center" });
});
$("vet-vazgec").addEventListener("click", () => vetFormu());

$("vet-kaydet").addEventListener("click", async () => {
  const govde = {
    ad: $("vet-ad").value.trim(),
    klinik: $("vet-klinik").value.trim() || null,
    telefon: $("vet-telefon").value.trim() || null,
    email: $("vet-email").value.trim() || null,
    lokasyon_id: $("vet-bolge").value ? Number($("vet-bolge").value) : null,
    adres: $("vet-adres").value.trim() || null,
    acilis: $("vet-acilis").value || "09:00",
    kapanis: $("vet-kapanis").value || "18:00",
    yirmi_dort_saat: $("vet-724").checked,
    aktif: $("vet-aktif").checked,
    herkese_acik: $("vet-herkes").checked,
  };
  if (govde.ad.length < 2) {
    $("vet-mesaj").textContent = "Veterinerin adını yazın.";
    $("vet-mesaj").className = "mesaj hata";
    return;
  }
  try {
    await yetkiliApi(vetDuzenlenen ? `/api/panel/veterinerler/${vetDuzenlenen}` : "/api/panel/veterinerler", {
      method: vetDuzenlenen ? "PUT" : "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(govde),
    });
    $("vet-mesaj").textContent = vetDuzenlenen ? "Kaydedildi." : `${govde.ad} eklendi.`;
    $("vet-mesaj").className = "mesaj tamam";
    vetFormu();
    veterinerleriYukle();
  } catch (e) {
    $("vet-mesaj").textContent = e.message;
    $("vet-mesaj").className = "mesaj hata";
  }
});

/* ---------- PK-52: YARDIM ÇAĞRILARI ---------- */
const CAGRI_DURUM = { acik: "🔴 Bekliyor", ustlenildi: "🟡 Götürülüyor", tamamlandi: "✅ Veterinerde", iptal: "İptal" };

async function yardimlariYukle() {
  try {
    const liste = await yetkiliApi(`/api/panel/yardim?gun=${$("yardim-gun").value}${$("yardim-durum").value ? `&durum=${$("yardim-durum").value}` : ""}`);
    $("yardim-liste").innerHTML = liste.length ? liste.map((c) => `
      <tr class="${c.aciliyet === "acil" && c.durum === "acik" ? "oncelikli" : ""}">
        <td>${esc(zamanMetni(c.tarih))}</td>
        <td>${c.aciliyet === "acil" ? "🚨 " : ""}${esc(c.aciklama)}</td>
        <td>${c.enlem != null ? `<a href="https://www.google.com/maps?q=${c.enlem},${c.boylam}" target="_blank" rel="noopener">Konum</a>` : ""} ${esc(c.bolge || "")}</td>
        <td>${esc(c.iletisim || "–")}</td>
        <td>${c.bildiren_sayisi > 1 ? `👥 ${c.bildiren_sayisi}` : "1"}</td>
        <td>${CAGRI_DURUM[c.durum] || esc(c.durum)}${c.ustlenen ? `<br><small>${esc(c.ustlenen)}${c.veteriner ? " → " + esc(c.veteriner) : ""}</small>` : ""}</td>
        <td class="dugme-hucre"><button class="btn kucuk ikincil" type="button" data-cagri-gecmis="${c.id}">Geçmiş</button>
          ${["acik", "ustlenildi"].includes(c.durum) ? `<button class="btn kucuk ikincil" type="button" data-cagri-iptal="${c.id}">Kapat</button>` : ""}</td>
      </tr>
      <tr class="gecmis-satir gizli" id="gecmis-${c.id}"><td colspan="7"></td></tr>`).join("") : '<tr><td colspan="7" class="bos-durum">Bu dönemde yardım çağrısı yok.</td></tr>';
  } catch (e) {
    $("yardim-mesaj").textContent = e.message;
    $("yardim-mesaj").className = "mesaj hata";
  }
}

const OLAY_ADI = {
  acildi: "🆕 Çağrı açıldı", tekrar_bildirildi: "👥 Aynı hayvan tekrar bildirildi", ustlenildi: "🙋 Üstlendi",
  birakildi: "↩️ Bıraktı (tekrar açıldı)", tamamlandi: "✅ Veterinere teslim edildi", iptal: "✖️ Belediye kapattı",
};

async function gecmisGoster(id) {
  const satir = $(`gecmis-${id}`);
  if (!satir.classList.contains("gizli")) { satir.classList.add("gizli"); return; }
  try {
    const olaylar = await yetkiliApi(`/api/yardim/${id}/gecmis`);
    satir.firstElementChild.innerHTML = `<ol class="zaman-cizgisi">${olaylar.map((o) => `
      <li><b>${OLAY_ADI[o.olay] || esc(o.olay)}</b>${o.kim ? ` · ${esc(o.kim)}` : " · anonim"}${o.veteriner ? ` → ${esc(o.veteriner)}` : ""}
        <small>${esc(new Date(o.tarih + "Z").toLocaleString("tr-TR"))}</small></li>`).join("")}</ol>`;
    satir.classList.remove("gizli");
  } catch (e) {
    $("yardim-mesaj").textContent = e.message;
    $("yardim-mesaj").className = "mesaj hata";
  }
}
$("yardim-gun").addEventListener("change", yardimlariYukle);
$("yardim-durum").addEventListener("change", yardimlariYukle);

$("yardim-liste").addEventListener("click", async (olay) => {
  const g = olay.target.closest("button[data-cagri-gecmis]");
  if (g) return gecmisGoster(g.dataset.cagriGecmis);
  const b = olay.target.closest("button[data-cagri-iptal]");
  if (!b) return;
  b.disabled = true;
  try {
    await yetkiliApi(`/api/panel/yardim/${b.dataset.cagriIptal}/iptal`, { method: "POST" });
    yardimlariYukle();
  } catch (e) {
    $("yardim-mesaj").textContent = e.message;
    $("yardim-mesaj").className = "mesaj hata";
    b.disabled = false;
  }
});

/* ---------- PK-56: Kabın kimin için olduğunu değiştir ---------- */
$("liste").addEventListener("change", async (olay) => {
  const s = olay.target.closest("select.hayvan-sec");
  if (!s) return;
  s.disabled = true;
  try {
    await yetkiliApi(`/api/kap/${encodeURIComponent(s.dataset.kod)}/hayvan`, {
      method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ hayvan: s.value }),
    });
    $("liste-mesaj").textContent = `${s.dataset.kod}: ${HAYVANLAR[s.value]} olarak kaydedildi. Kabın QR sayfasındaki mama uyarısı da buna göre değişir.`;
    $("liste-mesaj").className = "mesaj tamam";
  } catch (e) {
    $("liste-mesaj").textContent = e.message;
    $("liste-mesaj").className = "mesaj hata";
  } finally {
    s.disabled = false;
  }
});

/* ---------- PK-61: Kap sponsoru ---------- */
$("liste").addEventListener("click", async (olay) => {
  const b = olay.target.closest("button[data-sponsor]");
  if (!b) return;
  const ad = prompt(`${b.dataset.sponsor} kabının sponsoru (kaldırmak için boş bırakın):`, b.dataset.ad);
  if (ad === null) return;
  try {
    await yetkiliApi(`/api/kap/${encodeURIComponent(b.dataset.sponsor)}/sponsor`, {
      method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ sponsor: ad.trim() || null }),
    });
    listeYukle();
  } catch (e) {
    $("liste-mesaj").textContent = e.message;
    $("liste-mesaj").className = "mesaj hata";
  }
});

/* ---------- PK-62: Veri yedeği ---------- */
$("yedek-indir").addEventListener("click", async () => {
  $("yedek-mesaj").textContent = "Yedek hazırlanıyor…";
  $("yedek-mesaj").className = "mesaj";
  try {
    const yanit = await fetch("/api/panel/yedek", yetkili());
    if (!yanit.ok) throw new Error(`Yedek alınamadı (${yanit.status})`);
    const ad = (yanit.headers.get("Content-Disposition") || "").match(/filename="([^"]+)"/)?.[1] || "patikap-yedek.json";
    const url = URL.createObjectURL(await yanit.blob());
    const a = Object.assign(document.createElement("a"), { href: url, download: ad });
    document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 5000);
    $("yedek-mesaj").textContent = `${ad} indirildi. Güvenli bir yerde saklayın; içinde e-posta ve telefonlar var.`;
    $("yedek-mesaj").className = "mesaj tamam";
  } catch (e) {
    $("yedek-mesaj").textContent = e.message;
    $("yedek-mesaj").className = "mesaj hata";
  }
});
