// PK-41: Belediye paneli – mama ve su doldurma grafikleri (ek kütüphane yok, HTML/CSS)
// Veri: GET /api/panel/doldurma?gun=14&lokasyon_id=…  ("Doldurdum" bildirimlerinden)
//  1) Bölgelere göre: her bölge için mama ve su çubuğu
//  2) Günlere göre: her gün için üst üste mama + su sütunu

const AY_KISA = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"];
function gunEtiketi(iso) {
  const [, ay, gun] = iso.split("-").map(Number);
  return `${gun} ${AY_KISA[ay - 1]}`;
}

function ozetMetni(v) {
  const mama = v.bolgeler.reduce((t, b) => t + b.mama, 0);
  const su = v.bolgeler.reduce((t, b) => t + b.su, 0);
  if (!mama && !su) return `Son ${v.gun_sayisi} günde hiç "doldurdum" bildirimi yok.`;
  const enCok = [...v.bolgeler].sort((a, b) => (b.mama + b.su) - (a.mama + a.su))[0];
  const enAz = [...v.bolgeler].sort((a, b) => (a.mama + a.su) - (b.mama + b.su))[0];
  let metin = `Son ${v.gun_sayisi} günde <b>${mama}</b> kez mama, <b>${su}</b> kez su dolduruldu. ` +
    `En çok doldurulan bölge: <b>${esc(enCok.bolge)}</b>.`;
  if (v.bolgeler.length > 1 && enAz.bolge !== enCok.bolge) {
    metin += ` En az ilgi gören: <b>${esc(enAz.bolge)}</b> (${enAz.mama + enAz.su} doldurma).`;
  }
  return metin;
}

function bolgeCubuklari(bolgeler) {
  const enBuyuk = Math.max(1, ...bolgeler.flatMap((b) => [b.mama, b.su]));
  const genislik = (n) => `${Math.round((n / enBuyuk) * 100)}%`;
  return bolgeler.map((b) => `
    <div class="dg-satir">
      <span class="dg-ad">${esc(b.bolge)}</span>
      <div class="dg-cubuklar">
        <div class="dg-cubuk-kutu"><div class="dg-cubuk mama" style="width:${genislik(b.mama)}"></div></div>
        <span class="dg-sayi">🍖 ${b.mama}</span>
        <div class="dg-cubuk-kutu"><div class="dg-cubuk su" style="width:${genislik(b.su)}"></div></div>
        <span class="dg-sayi">💧 ${b.su}</span>
      </div>
    </div>`).join("");
}

function gunlukSutunlar(gunluk) {
  const enBuyuk = Math.max(1, ...gunluk.map((g) => g.mama + g.su));
  const yukseklik = (n) => `${Math.round((n / enBuyuk) * 100)}%`;
  const etiketAraligi = gunluk.length > 14 ? 5 : 1;
  return `<div class="dg-sutunlar">` + gunluk.map((g, i) => `
    <div class="dg-gun" title="${gunEtiketi(g.gun)}: ${g.mama} mama, ${g.su} su">
      <span class="dg-gun-toplam">${g.mama + g.su || ""}</span>
      <div class="dg-yigin">
        <div class="dg-parca su" style="height:${yukseklik(g.su)}"></div>
        <div class="dg-parca mama" style="height:${yukseklik(g.mama)}"></div>
      </div>
      <span class="dg-gun-ad">${i % etiketAraligi === 0 || i === gunluk.length - 1 ? gunEtiketi(g.gun) : ""}</span>
    </div>`).join("") + `</div>`;
}

async function doldurmaGrafikleriYukle() {
  const kutu = document.getElementById("doldurma-grafik");
  if (!kutu) return;
  const gun = document.getElementById("dg-donem").value;
  const bolge = document.getElementById("dg-bolge").value;
  try {
    const v = await yetkiliApi(`/api/panel/doldurma?gun=${gun}` + (bolge ? `&lokasyon_id=${bolge}` : ""));
    document.getElementById("dg-ozet").innerHTML = ozetMetni(v);
    kutu.innerHTML = `
      <div class="dg-anahtar"><span><i class="dg-renk mama"></i>Mama</span><span><i class="dg-renk su"></i>Su</span></div>
      <div class="dg-iki">
        <div><h3>Bölgelere göre</h3>${bolgeCubuklari(v.bolgeler)}</div>
        <div><h3>Günlere göre</h3>${gunlukSutunlar(v.gunluk)}</div>
      </div>`;
  } catch {
    kutu.innerHTML = `<p class="bos-durum">Doldurma grafikleri yüklenemedi.</p>`;
  }
}

function doldurmaFiltreleriKur(bolgeListesi) {
  const secim = document.getElementById("dg-bolge");
  if (secim.options.length <= 1) {
    secim.innerHTML = `<option value="">Tüm bölgeler</option>` +
      bolgeListesi.map((b) => `<option value="${b.id}">${esc(b.ad)}</option>`).join("");
  }
  document.getElementById("dg-donem").onchange = doldurmaGrafikleriYukle;
  secim.onchange = doldurmaGrafikleriYukle;
}
