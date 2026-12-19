// Tüm sayfaların kullandığı ortak yardımcılar

const DURUMLAR = {
  dolu:       { renk: "#2f9e6b", etiket: "Dolu" },
  bos:        { renk: "#e8a317", etiket: "Boş" },
  ariza:      { renk: "#7a5230", etiket: "Kırık / kirli" },
  kritik:     { renk: "#d64545", etiket: "Kritik (son bildirim 48 saatten eski)" },
  bilinmiyor: { renk: "#8a959a", etiket: "Bilinmiyor" },
};

const TURLER = { mama: "Mama", su: "Su", mama_su: "Mama + su" };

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

async function apiGetir(yol, secenekler = {}) {
  const yanit = await fetch(yol, secenekler);
  let veri = null;
  try { veri = await yanit.json(); } catch { /* gövde yok */ }
  if (!yanit.ok) {
    const hata = new Error((veri && veri.detail) || `İstek başarısız (${yanit.status})`);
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
