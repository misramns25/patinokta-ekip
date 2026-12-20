// PK-44: Gönüllü – yakınımdaki kaplar
// Giriş yapan gönüllü konumunu paylaşırsa en yakın kaplar mesafeye göre sıralanır,
// en yakın kap haritada öne çıkar. Konum paylaşılmazsa bölge seçerek o bölgenin kapları görülür.
// Konum yalnızca tarayıcıda kullanılır; sunucuya gönderilmez ve kaydedilmez.

const yakin = { harita: null, katman: null, ben: null, kaplar: [], bolgeler: [], konum: null };

// İki nokta arası kuş uçuşu mesafe (metre)
function mesafe(a, b) {
  const R = 6371000, r = Math.PI / 180;
  const dLat = (b.lat - a.lat) * r, dLng = (b.lng - a.lng) * r;
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin(dLng / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(h));
}
function mesafeMetni(m) {
  return m < 1000 ? `${Math.round(m / 10) * 10} m` : `${(m / 1000).toFixed(1)} km`;
}

// Gönüllünün ilgisini bekleyen kaplar: boş, bilgisi eski/yok, kritik ya da arızalı
const ILGI_BEKLEYEN = new Set(["bos", "bilinmiyor", "kritik", "ariza"]);
function neYapmali(k) {
  if (k.durum === "ariza") return "Arıza bildirildi, kontrol et";
  if (k.mama === "bos" && k.su === "bos") return "Mama ve su bitmiş, doldur";
  if (k.mama === "bos") return "Mama bitmiş, doldur";
  if (k.su === "bos") return "Su bitmiş, doldur";
  if (k.durum === "kritik") return "Uzun süredir kimse bakmadı, kontrol et";
  if (k.durum === "bilinmiyor") return "Güncel bilgi yok, kontrol et";
  return "Dolu görünüyor";
}

function yakinHaritaKur() {
  if (yakin.harita || !haritaKullanilabilir("yakin-harita")) return;
  yakin.harita = L.map("yakin-harita").setView([38.425, 27.175], 11);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19, attribution: "© OpenStreetMap katkıda bulunanlar",
  }).addTo(yakin.harita);
  yakin.katman = L.layerGroup().addTo(yakin.harita);
}

function yolTarifi(k) {
  return `https://www.google.com/maps/dir/?api=1&destination=${k.enlem},${k.boylam}&travelmode=walking`;
}

function yakinCiz() {
  const sadeceIlgi = document.getElementById("yakin-ilgi").checked;
  const bolge = document.getElementById("yakin-bolge").value;
  let liste = yakin.kaplar.filter((k) => k.enlem != null);
  if (bolge) liste = liste.filter((k) => String(k.lokasyon_id) === bolge);
  if (sadeceIlgi) liste = liste.filter((k) => ILGI_BEKLEYEN.has(k.durum));
  if (yakin.konum) {
    liste.forEach((k) => (k.uzaklik = mesafe(yakin.konum, { lat: k.enlem, lng: k.boylam })));
    liste.sort((a, b) => a.uzaklik - b.uzaklik);
  }

  if (yakin.katman) yakin.katman.clearLayers();
  if (yakin.katman) liste.forEach((k, i) => {
    const renk = DURUMLAR[k.durum].renk;
    const enYakin = yakin.konum && i === 0;
    L.circleMarker([k.enlem, k.boylam], {
      radius: enYakin ? 13 : 9, color: enYakin ? "#3A2417" : "#fff", weight: enYakin ? 4 : 2,
      fillColor: renk, fillOpacity: 0.95,
    }).bindPopup(`<b>${esc(k.kod)}</b>${enYakin ? " · en yakın" : ""}<br>${esc(k.aciklama || "")}<br>${neYapmali(k)}<br>` +
      `<a href="/kap/${encodeURIComponent(k.kod)}">Kap sayfası</a> · <a href="${yolTarifi(k)}" target="_blank" rel="noopener">Yol tarifi</a>`)
      .addTo(yakin.katman);
  });

  // Konum varsa sen + en yakın 3 kap, yoksa listedeki kaplar ekrana sığsın
  const noktalar = liste.slice(0, yakin.konum ? 3 : 10).map((k) => [k.enlem, k.boylam]);
  if (yakin.konum) noktalar.push([yakin.konum.lat, yakin.konum.lng]);
  if (noktalar.length) yakin.harita?.fitBounds(noktalar, { padding: [40, 40], maxZoom: 17 });
  if (yakin.ben) yakin.ben.bringToFront();

  const kutu = document.getElementById("yakin-liste");
  if (!liste.length) {
    kutu.innerHTML = `<p class="bos-durum">${sadeceIlgi ? "Burada ilgi bekleyen kap yok 🎉" : "Bu bölgede kap yok."}</p>`;
    return;
  }
  kutu.innerHTML = liste.slice(0, 10).map((k, i) => `
    <div class="yakin-kap ${ILGI_BEKLEYEN.has(k.durum) ? "ilgi" : ""}">
      <div class="yakin-ust">
        <span class="nokta" style="background:${DURUMLAR[k.durum].renk}"></span>
        <b>${esc(k.kod)}</b>
        ${yakin.konum && i === 0 ? `<span class="yakin-rozet">En yakın</span>` : ""}
        ${k.uzaklik != null && yakin.konum ? `<span class="yakin-mesafe">${mesafeMetni(k.uzaklik)}</span>` : ""}
      </div>
      <p class="yakin-yer">${esc(k.lokasyon)} · ${esc(k.aciklama || "")} · ${HAYVANLAR[k.hayvan] || ""}</p>
      <p class="yakin-durum">${k.mama ? `🍖 ${DURUMLAR[k.mama].etiket}` : ""} ${k.su ? `💧 ${DURUMLAR[k.su].etiket}` : ""}
        · <b>${neYapmali(k)}</b></p>
      <div class="yakin-dugmeler">
        <a class="btn kucuk" href="${yolTarifi(k)}" target="_blank" rel="noopener">🧭 Yol tarifi</a>
        <a class="btn kucuk ikincil" href="/kap/${encodeURIComponent(k.kod)}">Durumu bildir</a>
      </div>
    </div>`).join("");
}

function konumumuBul() {
  const durum = document.getElementById("yakin-durum");
  if (!navigator.geolocation) {
    durum.textContent = "Tarayıcın konum özelliğini desteklemiyor; aşağıdan bölge seç.";
    return;
  }
  durum.textContent = "Konumun alınıyor…";
  navigator.geolocation.getCurrentPosition((p) => {
    yakin.konum = { lat: p.coords.latitude, lng: p.coords.longitude };
    document.getElementById("yakin-bolge").value = "";
    if (yakin.ben) yakin.ben.remove();
    if (yakin.harita) yakin.ben = L.circleMarker([yakin.konum.lat, yakin.konum.lng], {
      radius: 8, color: "#fff", weight: 3, fillColor: "#2563eb", fillOpacity: 1,
    }).bindPopup("Buradasın").addTo(yakin.harita);
    durum.textContent = "Kaplar sana olan uzaklığa göre sıralandı. Konumun yalnızca bu sayfada kullanılır, kaydedilmez.";
    yakinCiz();
  }, () => {
    durum.textContent = "Konum izni verilmedi. Aşağıdan bulunduğun bölgeyi seçebilirsin.";
  }, { enableHighAccuracy: true, timeout: 10000, maximumAge: 60000 });
}

async function yakinKaplariAc() {
  yakinHaritaKur();
  try {
    const [kaplar, bolgeler] = await Promise.all([apiGetir("/api/kaplar"), apiGetir("/api/lokasyonlar")]);
    yakin.kaplar = kaplar;
    yakin.bolgeler = bolgeler;
    const secim = document.getElementById("yakin-bolge");
    secim.innerHTML = `<option value="">Tüm bölgeler</option>` +
      bolgeler.map((b) => `<option value="${b.id}">${esc(b.ad)}</option>`).join("");
    // PK-45: Takip edilen bölge
    const takip = document.getElementById("takip-bolge");
    takip.innerHTML = `<option value="">Seçilmedi</option>` +
      bolgeler.map((b) => `<option value="${b.id}">${esc(b.ad)}</option>`).join("");
    const takipId = (typeof gonulluBilgisi !== "undefined" && gonulluBilgisi) ? gonulluBilgisi.takip_lokasyon_id : null;
    if (takipId) {
      takip.value = String(takipId);
      secim.value = String(takipId);
      const b = bolgeler.find((x) => x.id === takipId);
      if (b && b.enlem != null) yakin.harita?.setView([b.enlem, b.boylam], 15);
    }
    bakilmayanlariGoster(takipId);
    yakinCiz();
    setTimeout(() => yakin.harita?.invalidateSize(), 50);   // gizli bölümden açılınca harita boyutunu düzelt
  } catch {
    document.getElementById("yakin-liste").innerHTML = `<p class="bos-durum">Kaplar yüklenemedi.</p>`;
  }
}

document.getElementById("yakin-konum").addEventListener("click", konumumuBul);
document.getElementById("yakin-bolge").addEventListener("change", (e) => {
  const b = yakin.bolgeler.find((x) => String(x.id) === e.target.value);
  if (b && b.enlem != null) yakin.harita?.setView([b.enlem, b.boylam], 15);
  yakinCiz();
});
document.getElementById("yakin-ilgi").addEventListener("change", yakinCiz);


// PK-45: Takip ettiğim bölge – seçim hesaba kaydedilir, her girişte önce bu bölge açılır
async function takipKaydet() {
  const deger = document.getElementById("takip-bolge").value;
  const mesaj = document.getElementById("takip-mesaj");
  try {
    const ben = await apiGetir("/api/auth/ben/takip", {
      method: "PUT",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${gonulluToken()}` },
      body: JSON.stringify({ lokasyon_id: deger ? Number(deger) : null }),
    });
    if (typeof gonulluBilgisi !== "undefined") gonulluBilgisi = ben;
    mesaj.textContent = deger ? "Kaydedildi" : "Takip bırakıldı";
    if (deger) {
      document.getElementById("yakin-bolge").value = deger;
      document.getElementById("yakin-bolge").dispatchEvent(new Event("change"));
    }
    bakilmayanlariGoster(ben.takip_lokasyon_id);
  } catch (e) {
    mesaj.textContent = e.message;
  }
}
document.getElementById("takip-bolge").addEventListener("change", takipKaydet);

// PK-45: "Bugün kimse bakmadı" – 24 saattir bildirim gelmeyen kaplar (takip bölgesinde ya da her yerde)
const BAKILMADI_SURE = 24 * 60 * 60 * 1000;
function bakilmayanlariGoster(takipId) {
  const kutu = document.getElementById("bakilmadi");
  const simdi = Date.now();
  const bakilmayan = yakin.kaplar.filter((k) =>
    (!takipId || k.lokasyon_id === takipId) &&
    (!k.son_bildirim || simdi - tarihCoz(k.son_bildirim).getTime() > BAKILMADI_SURE));
  if (!bakilmayan.length) {
    kutu.classList.add("gizli");
    return;
  }
  const yer = takipId ? `Takip ettiğin bölgede (${esc(yakin.bolgeler.find((b) => b.id === takipId)?.ad || "")})` : "Bütün bölgelerde";
  const kodlar = bakilmayan.slice(0, 5).map((k) => `<a href="/kap/${encodeURIComponent(k.kod)}">${esc(k.kod)}</a>`).join(", ");
  kutu.innerHTML = `⚠️ <b>${yer} ${bakilmayan.length} kaba 24 saattir kimse bakmadı:</b> ${kodlar}${bakilmayan.length > 5 ? "…" : ""}
    <button id="bakilmadi-goster" class="btn kucuk" type="button">Haritada göster</button>`;
  kutu.classList.remove("gizli");
  document.getElementById("bakilmadi-goster").onclick = () => {
    document.getElementById("yakin-ilgi").checked = true;
    if (takipId) document.getElementById("yakin-bolge").value = String(takipId);
    yakinCiz();
    document.getElementById("yakin-harita").scrollIntoView({ behavior: "smooth", block: "center" });
  };
}
