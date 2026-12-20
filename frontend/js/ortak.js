// Tüm sayfaların kullandığı ortak yardımcılar

const DURUMLAR = {
  dolu:       { renk: "#1E9C97", etiket: "Dolu" },
  bos:        { renk: "#e8a317", etiket: "Boş" },
  ariza:      { renk: "#7a5230", etiket: "Kırık / kirli" },
  kritik:     { renk: "#d64545", etiket: "Kritik (son bildirim 48 saatten eski)" },
  bilinmiyor: { renk: "#8a959a", etiket: "Bilinmiyor" },
};

const TURLER = { mama: "Mama", su: "Su", mama_su: "Mama + su" };
// PK-56: Kap kimin için? Kedi ve köpek mamaları birbirinin yerine geçmez.
const HAYVANLAR = { kedi: "🐱 Kedi", kopek: "🐶 Köpek", ortak: "🐱🐶 Ortak" };
const HAYVAN_NOTU = {
  kedi: "Bu kap kediler için: lütfen kedi maması koy. Köpek maması kedilere yetmez (taurin eksik).",
  kopek: "Bu kap köpekler için: lütfen köpek maması koy. Kedi maması köpeklere ağır gelir.",
  ortak: "Bu kabı kedi ve köpekler birlikte kullanıyor; mümkünse yakına ayrı kedi ve köpek kabı istemek için belediyeye bildir.",
};

// API'den gelen kullanıcı metnini HTML'e güvenle yazmak için (XSS koruması)
function esc(metin) {
  return String(metin ?? "").replace(/[&<>"']/g, (c) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
  ));
}

// API tarihleri UTC'dir ama sonlarında "Z" yoktur
function tarihCoz(iso) {
  if (!iso) return null;
  return new Date(/[zZ]|[+-]\d\d:\d\d$/.test(iso) ? iso : iso + "Z");
}

function zamanMetni(iso) {
  const t = tarihCoz(iso);
  if (!t) return "hiç bildirim yok";
  const dk = Math.round((Date.now() - t.getTime()) / 60000);
  if (dk < 1) return "az önce";
  if (dk < 60) return `${dk} dakika önce`;
  const saat = Math.round(dk / 60);
  if (saat < 24) return `${saat} saat önce`;
  return `${Math.round(saat / 24)} gün önce`;
}

// Sunucu hatasını kullanıcının anlayacağı tek cümleye çevirir (422'de detail bir listedir)
const ALAN_ADLARI = { email: "E-posta", sifre: "Şifre", ad: "Ad", iletisim: "İletişim bilgisi", miktar: "Miktar",
  tur: "Tür", aciklama: "Açıklama", notu: "Not", lokasyon_id: "Bölge" };
function hataMetni(veri, durum) {
  const d = veri && veri.detail;
  if (typeof d === "string") return d;
  if (Array.isArray(d) && d.length) {
    const alan = ALAN_ADLARI[d[0].loc?.[d[0].loc.length - 1]] || "Bir alan";
    return `${alan} geçerli değil, lütfen kontrol edin.`;
  }
  if (durum >= 500) return "Sunucuda bir sorun oluştu, biraz sonra tekrar deneyin.";
  if (durum === 0) return "İnternet bağlantısı yok gibi görünüyor.";
  return `İstek başarısız (${durum})`;
}

async function apiGetir(yol, secenekler = {}) {
  let yanit;
  try {
    yanit = await fetch(yol, secenekler);
  } catch {
    const hata = new Error(hataMetni(null, 0));
    hata.status = 0;
    throw hata;
  }
  let veri = null;
  try { veri = await yanit.json(); } catch { /* gövde yok */ }
  if (!yanit.ok) {
    const hata = new Error(hataMetni(veri, yanit.status));
    hata.status = yanit.status;
    throw hata;
  }
  return veri;
}

// PK-28: Gönüllü oturumu tarayıcıda hatırlanır (gizli sekmede/kapalı depolamada sessizce çalışmaz)
const GONULLU_ANAHTAR = "patikap_gonullu";
function gonulluToken() {
  try { return localStorage.getItem(GONULLU_ANAHTAR) || ""; } catch { return ""; }
}
function gonulluTokenKaydet(token) {
  try {
    if (token) localStorage.setItem(GONULLU_ANAHTAR, token);
    else localStorage.removeItem(GONULLU_ANAHTAR);
  } catch { /* depolama kapalı */ }
}

// PK-35: Mama kabı çizimleri (butonlarda ve durum kutularında)
// kapSimge("dolu", "mama")  → içi mama dolu kap
// durum: dolu | bos | doldur | kirik | kirli | bilinmiyor   içerik: mama | su
function kapSimge(durum, icerik = "mama", { acik = false } = {}) {
  const govde = durum === "bilinmiyor" ? "#B9ADA0" : (acik ? "#F6EFE4" : "#8A5A35");
  const kenar = durum === "bilinmiyor" ? "#CFC5BA" : (acik ? "#FFFFFF" : "#A8714A");
  const pati = acik ? "#11706B" : "#F6EFE4";
  const mama = '<path d="M8 17 C12 5 52 5 56 17 Z" fill="#C99A62"/>' +
    '<g fill="#8A5A35"><circle cx="20" cy="12" r="2.2"/><circle cx="28" cy="9" r="2.2"/><circle cx="36" cy="10.5" r="2.2"/><circle cx="44" cy="12.5" r="2.2"/><circle cx="31" cy="14" r="2"/></g>';
  const su = '<path d="M7 17 C14 11 50 11 57 17 Z" fill="#4FC6BD"/><path d="M20 14.5 C25 13 30 13 34 13.6" stroke="#E6FAF8" stroke-width="1.6" fill="none" stroke-linecap="round"/>';
  const dusen = icerik === "su"
    ? '<g fill="#4FC6BD"><path d="M24 1 C26 4 27 5.5 24 7 C21 5.5 22 4 24 1 Z"/><path d="M40 0 C42 3 43 4.5 40 6 C37 4.5 38 3 40 0 Z"/></g>'
    : '<g fill="#C99A62"><circle cx="24" cy="4" r="2"/><circle cx="33" cy="2" r="2"/><circle cx="41" cy="5" r="2"/></g>';
  let ic = "", ust = "";
  if (durum === "dolu") ic = icerik === "su" ? su : mama;
  if (durum === "doldur") { ic = icerik === "su" ? su : mama; ust = dusen; }
  if (durum === "kirik") ust = '<path d="M33 15 L29 22 L35 27 L30 34" stroke="#F6EFE4" stroke-width="2.6" fill="none" stroke-linejoin="round" stroke-linecap="round"/>';
  if (durum === "kirli") ust = '<g fill="#4B3A22" opacity=".75"><circle cx="17" cy="25" r="2.6"/><circle cx="44" cy="29" r="3.2"/><circle cx="36" cy="22" r="1.8"/><circle cx="10" cy="17" r="1.8"/></g>' +
    '<g stroke="#8A7A5A" stroke-width="1.6" fill="none" stroke-linecap="round"><path d="M22 10 C20 7 24 5 22 2"/><path d="M32 10 C30 7 34 5 32 2"/><path d="M42 10 C40 7 44 5 42 2"/></g>';
  const yukseklik = (durum === "doldur" || durum === "kirli") ? "0 0 64 44" : "0 4 64 40";
  return `<svg class="kap-simge" viewBox="${yukseklik}" aria-hidden="true" focusable="false">` +
    ic +
    `<rect x="2" y="15" width="60" height="5" rx="2.5" fill="${kenar}"/>` +
    `<path d="M4 18 H60 C58 31 47 38 32 38 C17 38 6 31 4 18 Z" fill="${govde}"/>` +
    `<rect x="20" y="37" width="24" height="5" rx="2" fill="${govde}"/>` +
    `<g fill="${pati}" opacity=".9"><ellipse cx="32" cy="30" rx="3.6" ry="2.9"/><circle cx="27.8" cy="25.8" r="1.5"/><circle cx="32" cy="24.4" r="1.5"/><circle cx="36.2" cy="25.8" r="1.5"/></g>` +
    ust + `</svg>`;
}

// Harita kütüphanesi (Leaflet) yüklenemezse sayfanın geri kalanı çalışmaya devam etsin
function haritaKullanilabilir(kutuId) {
  if (typeof L !== "undefined") return true;
  const kutu = document.getElementById(kutuId);
  if (kutu) kutu.innerHTML = '<p class="harita-yok">Harita şu an yüklenemedi. Liste ve diğer bölümler çalışıyor; sayfayı yenileyerek tekrar deneyebilirsin.</p>';
  return false;
}

// PK-64: Telefona yüklenebilir site (PWA). Desteklemeyen tarayıcıda sessizce atlanır.
if ("serviceWorker" in navigator && location.protocol === "https:") {
  window.addEventListener("load", () => navigator.serviceWorker.register("/sw.js").catch(() => {}));
}
