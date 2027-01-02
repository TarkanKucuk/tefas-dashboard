/* =========================================================================
   FON KARTI — gerçek veri sürümü
   Bu sayfa docs/data/fon-kartlari/{KOD}.json dosyalarını okuyup render eder.
   Fonun kodu: /fon/PBR/ sayfalarında window.FON_KODU (scripts/fon_sayfalari.py yazar),
   eski fon-karti.html?kod=PBR adresinde URL parametresi (yoksa PBR).
   ========================================================================= */
const DATA_BASE = "data/fon-kartlari";
// URL'deki kod: yatırım fonu kodu, BYF'nin TEFAS kodu ya da BYF'nin BIST kodu olabilir.
// BIST kodu gelirse veri yüklenirken TEFAS koduna çevrilir (dosyalar TEFAS koduyla).
let FUND_CODE = (window.FON_KODU || new URLSearchParams(location.search).get("kod") || "PBR").trim().toUpperCase();
let BYF_INDEX = [], EMK_INDEX = [];

const AY_KISA = ["Oca","Şub","Mar","Nis","May","Haz","Tem","Ağu","Eyl","Eki","Kas","Ara"];
const PERIOD_LABELS = {"1H":"Haftalık","1A":"Aylık","3A":"3 Aylık","6A":"6 Aylık","YB":"Yılbaşından İtibaren","1Y":"1 Yıllık","3Y":"3 Yıllık","5Y":"5 Yıllık"};
const PERIOD_MONTHS = {"1H":1,"1A":1,"3A":3,"6A":6,"YB":8,"1Y":12,"3Y":36,"5Y":60};
// Kiyasso Skoru ölçütleri (hesap: scripts/puanlama.py). [radar etiketi, ad, açıklama]
const SKOR_OLCUT = {
  RiskGetiri1Y: ["RİSKE GÖRE GETİRİ 1Y", "Riske göre getiri (1 yıl)", "TLREF faizine göre yıllık getiri; kötü aylar daha ağır sayılır"],
  RiskGetiri3Y: ["RİSKE GÖRE GETİRİ 3Y", "Riske göre getiri (3 yıl)", "Aynı hesap, son 36 ay"],
  Istikrar: ["İSTİKRAR", "İstikrar", "Son 3 yılda grubunun ortasındaki fonu geçtiği ayların oranı"],
  Getiri6A: ["6 AY GETİRİ", "Son 6 ay getirisi", ""],
  Dusus: ["DÜŞÜŞE DAYANIM", "En büyük düşüş", "Son 1 yılda zirveden dibe en büyük kayıp"],
  Ucret: ["ÜCRET", "Yıllık ücret", "Düşük ücret yüksek puan alır"],
};

/* ---------- format yardımcıları ---------- */
function trNum(v, decimals=2){
  if (v === null || v === undefined || isNaN(v)) return "—";
  return v.toLocaleString('tr-TR', {minimumFractionDigits:decimals, maximumFractionDigits:decimals});
}
function trInt(v){
  if (v === null || v === undefined || isNaN(v)) return "—";
  return Math.round(v).toLocaleString('tr-TR');
}
function trPct(v, decimals=2){
  if (v === null || v === undefined || isNaN(v)) return "—";
  return (v > 0 ? '+' : v < 0 ? '-' : '') + '%' + trNum(Math.abs(v), decimals);
}
function trBigMoney(v){
  if (v === null || v === undefined || isNaN(v)) return "—";
  const abs = Math.abs(v);
  if (abs >= 1e9) return trNum(v/1e9, 2) + " Mlr";
  if (abs >= 1e6) return trNum(v/1e6, 2) + " Mn";
  return trInt(v);
}
function trDate(iso){
  if (!iso) return "—";
  const [y,m,d] = iso.split("-");
  return `${+d} ${AY_KISA[m-1]} ${y}`;
}

/* Bar grafiklerin üzerine/yanına değer yazan hafif, tekrar kullanılabilir Chart.js eklentisi
   (harici kütüphane gerektirmiyor) — her chart'a ayrı, izole bir kopya olarak verilir. */
function makeValueLabelPlugin(formatter, color){
  return {
    id: 'valueLabel' + Math.random().toString(36).slice(2),
    afterDatasetsDraw(chart){
      const { ctx } = chart;
      const horizontal = chart.options.indexAxis === 'y';
      chart.data.datasets.forEach((ds, dsIndex) => {
        const meta = chart.getDatasetMeta(dsIndex);
        meta.data.forEach((bar, i) => {
          const value = ds.data[i];
          if (value == null) return;
          const label = formatter(value, i);
          if (label == null) return;
          ctx.save();
          ctx.fillStyle = color || renk('--ink');
          ctx.font = '600 11px -apple-system,Segoe UI,Arial,sans-serif';
          if (horizontal){
            ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
            ctx.fillText(label, bar.x + 8, bar.y);
          } else {
            ctx.textAlign = 'center'; ctx.textBaseline = 'bottom';
            ctx.fillText(label, bar.x, bar.y - 6);
          }
          ctx.restore();
        });
      });
    }
  };
}
const ALLOC_BAR_COLORS = SERI;

/* ---------- ana akış ---------- */
function kartGetir(kod){
  return fetch(`${DATA_BASE}/${kod}.json`).then(r => {
    if(!r.ok) throw new Error(`${kod}.json bulunamadı (HTTP ${r.status})`);
    return r.json();
  });
}
Promise.all([
  kartGetir(FUND_CODE).catch(() => null),
  fetch(`${DATA_BASE}/_benchmarks.json`).then(r => r.ok ? r.json() : {}).catch(()=>({})),
  fetch(`${DATA_BASE}/_index.json`).then(r => r.ok ? r.json() : []).catch(()=>([])),
  fetch(`${DATA_BASE}/_byf_index.json`).then(r => r.ok ? r.json() : []).catch(()=>([])),
  fetch(`${DATA_BASE}/_emk_index.json`).then(r => r.ok ? r.json() : []).catch(()=>([])),
  fetch('data/tufe.json').then(r => r.ok ? r.json() : {}).catch(()=>({})),
])
  .then(async ([data, benchmarks, index, byfIndex, emkIndex, tufe]) => {
    TUFE = (tufe && tufe.seri) || [];
    BYF_INDEX = byfIndex || [];
    EMK_INDEX = emkIndex || [];
    if (!data){
      // BIST koduyla gelinmiş olabilir (örn. ?kod=ZPX30) -> TEFAS koduna çevir
      const m = BYF_INDEX.find(f => (f.bist || '').toUpperCase() === FUND_CODE);
      if (!m) throw new Error(`${FUND_CODE}.json bulunamadı`);
      FUND_CODE = m.kod;
      data = await kartGetir(FUND_CODE);
    }
    renderCard(data, benchmarks, index);
  })
  .catch(err => {
    // Kendi sayfası olan fonda ad ve özet zaten yazılıdır; yalnızca grafiklerin gelmediği söylenir
    if (window.FON_KODU) document.getElementById('para-not').textContent = 'Grafikler yüklenemedi. Sayfayı yenileyip tekrar deneyin.';
    else document.getElementById('hdr-name').textContent = "Veri yüklenemedi";
    console.error(err);
  });

function renderCard(data, benchmarks, index){
  const isByf = data.tur === 'BYF', isEmk = data.tur === 'EMK';
  // Arama ve karşılaştırma listesi: yatırım fonları + BYF'ler + emeklilik fonları
  const tumListe = (index || []).concat(BYF_INDEX.map(f => ({kod:f.kod, ad:f.ad, bist:f.bist, byf:true})))
    .concat(EMK_INDEX.map(f => ({kod:f.kod, ad:f.ad, emk:true})));
  const gorunenKod = isByf ? (data.bist_kodu || data.fon_kodu) : (data.fon_kodu || FUND_CODE);
  renderFavToggle();
  document.getElementById('karsilastir-link').href = `karsilastirma?kodlar=${FUND_CODE}`;
  renderHeader(data);
  KART_TL = { getiriler: data.getiriler || {}, seri: data.fiyat_grafigi || [], baslik: isByf ? 'Borsa fiyatı grafiği' : 'Fiyat grafiği' };
  USD_KUR = ((benchmarks || {}).USD || []).filter(p => p.value > 0);
  renderReturns(data.getiriler || {});
  renderPriceChart(data.fiyat_grafigi || [], benchmarks || {}, gorunenKod, tumListe);
  renderMonthlyReturnsTable(data.fiyat_grafigi || []);
  paraSeciciKur();
  yatirsaydimKur();
  renderYorum(data.yorum, data, benchmarks || {});
  renderKiyas(data);
  renderAllocation(data.varlik_dagilimi || {});
  renderFlows(data.akislar || {});
  if (isByf) byfDuzeni(data);
  else {
    if (isEmk) emkDuzeni(data);
    renderScore(data.fonlarca_skoru, data.skor_gecmisi || [], isEmk);
  }
  wireTabs(data);
  wirePageTabs();
}

/* ---------- Kategorisindeki yeri ve benzer fonlar (scripts/benzer_fonlar.py) ---------- */
function renderKiyas(d){
  const k = d.kiyas || {}, s = d.fonlarca_skoru || {}, sira = k.sira || {};
  const satir = [['3 Ay', '3 aylık getiri'], ['1 Yıl', '1 yıllık getiri'], ['3 Yıl', '3 yıllık getiri']]
    .filter(([p]) => sira[p]).map(([p, ad]) => [ad, ...sira[p]]);
  if (satir.length && s.kategori_sirasi && s.kategori_fon_sayisi >= 5) satir.push(['Kiyasso Skoru', s.kategori_sirasi, s.kategori_fon_sayisi]);
  if (satir.length){
    const yer = document.getElementById('yer');
    yer.innerHTML = `<h3>Kategorisindeki yeri</h3><p>${kacis(k.kategori)}</p><p>1. sıra en yüksek olandır</p>` + satir.map(([ad, n, top]) =>
      `<div><span>${ad}</span><i aria-hidden="true"><b style="width:${Math.max(4, Math.round(100 * (top - n) / (top - 1)))}%"></b></i><strong>${n} / ${top}</strong></div>`).join('');
    yer.hidden = false;
  }
  if (!(k.benzer || []).length) return;
  const g = d.getiriler || {}, skorVar = k.benzer.some(f => f.skor != null);
  const bu = { kod: d.fon_kodu, bist: d.bist_kodu, '1 Yıl': g['1 Yıl'], '3 Yıl': g['3 Yıl'], risk: d.risk_degeri, skor: s.kategori_skoru, bu: true };
  const yuzde = v => `<td class="r ${v == null ? '' : v >= 0 ? 'pos' : 'neg'}">${trPct(v)}</td>`;
  document.getElementById('benzer-tablo').innerHTML =
    `<tr><th>Fon</th><th class="r">1 Yıl</th><th class="r u">3 Yıl</th><th class="r">Risk</th>${skorVar ? '<th class="r">Skor</th>' : ''}</tr>` +
    [bu, ...k.benzer].map(f => `<tr${f.bu ? ' class="bu"' : ''}><td>${f.bu ? `<b>${f.bist || f.kod}</b><span>Bu fon</span>` : `<a href="fon/${f.kod}/">${f.bist || f.kod}</a><span>${kacis(f.ad)}</span>`}</td>` +
      yuzde(f['1 Yıl']) + yuzde(f['3 Yıl']).replace('class="r', 'class="u r') + `<td class="r">${f.risk == null ? '—' : trInt(f.risk)}</td>` +
      (skorVar ? `<td class="r">${f.skor == null ? '—' : trNum(f.skor, 1)}</td>` : '') + '</tr>').join('');
  document.getElementById('benzer-skor-not').hidden = !skorVar;
  document.getElementById('benzer-kars').href = 'karsilastirma?kodlar=' + [bu, ...k.benzer].slice(0, 3).map(f => f.kod).join(',');   // o sayfa en fazla üç fon alır
  document.getElementById('benzer-kars').hidden = k.benzer.length < 2;
  document.getElementById('benzer').hidden = false;
}

/* ---------- Fonu tanıyalım: yorumu olan fonlarda görünür ----------
   Metinler fon_yorumlari.json'dan, üstteki üç görsel kartın güncel verisinden gelir.
   Madde "koşul: açıklama" biçimindeyse koşul kalın yazılır; "kime" metni "yakın." ve "uzak." cümlelerine
   ayrılır. Aynı ayırma scripts/fon_sayfalari.py'de de vardır; ikisi birlikte değiştirilmeli. */
const VARLIK_ADI = {
  'His.Sen.':'Türk hisseleri', 'Yab.His.Sen.':'Yabancı hisseler', 'BYF':'Borsa yatırım fonları', 'Yab.BYF':'Yabancı borsa yatırım fonları',
  'YF Kat.Pay.':'Yatırım fonları', 'GSYF':'Girişim sermayesi fonları', 'GYF':'Gayrimenkul fonları', 'Dev.Tah.':'Devlet tahvili', 'Haz.Bon.':'Hazine bonosu',
  'ÖS Tahvil':'Şirket tahvilleri', 'Fin.Bon.':'Finansman bonosu', 'VDMK':'Varlığa dayalı menkul kıymet', 'Kam.Dış Borç.':'Devlet eurobondu', 'ÖS Dış Borç.':'Şirket eurobondu',
  'Yab.ÖS Bor.':'Yabancı şirket tahvilleri', 'Yab.Kamu Borç.':'Yabancı devlet tahvilleri', 'Döv.Cins.Kam.İç Borç.':'Döviz cinsi devlet tahvili',
  'Ters Repo':'Ters repo', 'TPP':'Takasbank para piyasası', 'BPP':'Borsa para piyasası', 'Mevd.(TL)':'TL mevduat', 'Mevd.(Döviz)':'Döviz mevduatı', 'Mevd.(Altın)':'Altın mevduatı',
  'Kat.Hes.(TL)':'TL katılma hesabı', 'Kat.Hes.(Döviz)':'Döviz katılma hesabı', 'Kat.Hes.(Altın)':'Altın katılma hesabı', 'Vad.İşl.Nak.Tem.':'Vadeli işlem teminatı',
  'Kıy.Maden':'Kıymetli madenler', 'Kıy.Mad.Cins.BYF':'Kıymetli maden borsa fonları', 'Kıy.Mad.Cins.Kam.Borç.':'Altına dayalı devlet tahvili', 'Kıy.Mad.Cins.Kam.Kira Sert.':'Altına dayalı kira sertifikası',
  'Ö.S.Kira Sert.':'Şirket kira sertifikası', 'ÖS Y.Dışı Kira Sert.':'Şirket kira sertifikası (döviz)', 'Kam.Kira Sert. (TL)':'Kamu kira sertifikası (TL)', 'Kam.Kira Sert. (Döviz)':'Kamu kira sertifikası (döviz)',
  'Kam.Y.Dışı Kira Sert.':'Kamu kira sertifikası (yurt dışı)',
};
function taniMadde(t){
  const li = document.createElement('li'), i = t.indexOf(': ');
  if (i < 0) li.innerHTML = '<b></b>'; else li.innerHTML = '<b></b><span></span>';
  li.firstChild.textContent = i < 0 ? t : t.slice(0, i);
  if (i > 0) li.lastChild.textContent = t.slice(i + 2, i + 3).toLocaleUpperCase(window.DIL || 'tr') + t.slice(i + 3);
  return li;
}
function taniKime(kutu, m){
  if (m.yakin) return kimeYaz(kutu, m.not, m.yakin, m.uzak);      // İngilizcede üç parça ayrı yazılıdır
  const metin = m.kime;
  const cumle = metin.split(/(?<=\.)\s+(?=[A-ZÇĞİÖŞÜ“])/);
  const al = son => cumle.filter(c => c.endsWith(son)).join(' ');
  const yakin = al('yakın.'), uzak = al('uzak.');
  if (!yakin || !uzak){ kutu.innerHTML = '<p class="on"></p>'; kutu.firstChild.textContent = metin; return; }
  kimeYaz(kutu, cumle.filter(c => !c.endsWith('yakın.') && !c.endsWith('uzak.') && !/^Risk değeri 7 üzerinden \d(, yani en (düşük|yüksek) basamak)?\.$/.test(c)).join(' '), yakin, uzak);   // risk değeri üstte çizili
}
function kimeYaz(kutu, not, yakin, uzak){
  kutu.innerHTML = '<p class="on"></p><div class="kim-iki"><div class="ykn"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg><span></span></div>' +
    '<div class="uzk"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 7l10 10M17 7 7 17"/></svg><span></span></div></div>';
  kutu.querySelector('.on').textContent = not;
  kutu.querySelector('.ykn span').textContent = yakin; kutu.querySelector('.uzk span').textContent = uzak;
}
/* Tamamlanmış son 36 ay; ay = o ayın ilk fiyatından sonraki ayın ilk fiyatına (Aylık getiriler tablosuyla aynı hesap) */
function sonAylar(seri){
  const ilk = {};
  seri.filter(p => p.value > 0).slice().sort((a, b) => a.time < b.time ? -1 : 1).forEach(p => { const a = p.time.slice(0, 7); if (!(a in ilk)) ilk[a] = p.value; });
  const sonraki = a => { let [y, m] = a.split('-').map(Number); if (++m > 12){ m = 1; y++; } return y + '-' + String(m).padStart(2, '0'); };
  return Object.keys(ilk).filter(a => sonraki(a) in ilk).map(a => ({ ay: a, v: (ilk[sonraki(a)] / ilk[a] - 1) * 100 })).slice(-36);
}
function taniGorseller(y, d){
  const kutu = document.getElementById('tani-gor'), parca = [];
  const aylar = sonAylar(d.fiyat_grafigi || []);
  if (aylar.length >= 12){
    // Ölçek en az ±%10: sakin fonun çubukları kısa kalsın, oynaklık gözle karşılaştırılabilsin
    const ust = Math.max(4, ...aylar.map(a => a.v)), alt = Math.max(0, ...aylar.map(a => -a.v)), birim = 72 / Math.max(10, ust + alt), taban = Math.min(71, 72 - alt * birim);
    const ad = a => AY_KISA[+a.ay.slice(5) - 1] + ' ' + a.ay.slice(0, 4), arti = aylar.filter(a => a.v >= 0).length;
    const iyi = aylar.reduce((x, a) => a.v > x.v ? a : x), kotu = aylar.reduce((x, a) => a.v < x.v ? a : x);
    parca.push('<div><h3>Son ' + aylar.length + ' ayın seyri</h3><svg class="nabiz" viewBox="0 0 ' + aylar.length * 10 + ' 72" preserveAspectRatio="none" role="img" aria-label="Aylık getiriler: ' + arti + ' ay artı, ' + (aylar.length - arti) + ' ay eksi">' +
      aylar.map((a, i) => { const h = Math.max(1, Math.abs(a.v) * birim); return '<rect class="' + (a.v >= 0 ? 'art' : 'eks') + '" x="' + (i * 10 + 1.5) + '" width="7" y="' + (a.v >= 0 ? taban - h : taban).toFixed(1) + '" height="' + h.toFixed(1) + '"><title>' + ad(a) + ': ' + trPct(a.v, 1) + '</title></rect>'; }).join('') +
      '<line x1="0" x2="' + aylar.length * 10 + '" y1="' + taban.toFixed(1) + '" y2="' + taban.toFixed(1) + '"/></svg>' +
      '<p class="alt"><b>' + (arti === aylar.length ? 'Her ay artıda</b>' : arti + ' ay artı, ' + (aylar.length - arti) + ' ay eksi</b>') + '. En yüksek <span>' + trPct(iyi.v, 1) + '</span> (' + ad(iyi) + '), en düşük <span>' + trPct(kotu.v, 1) + '</span> (' + ad(kotu) + ')</p></div>');
  }
  const yazili = /üzerinden (\d)|paylarda (\d)/.exec(y.kime || ''), risk = d.risk_degeri || (yazili && +(yazili[1] || yazili[2]));
  if (risk){
    // İbre 1'de en solda, 7'de en sağda; renk sınırları 2-3 ve 5-6 arasında, ibre hep yazdığı düzeyin renginde durur
    const duzey = risk <= 2 ? ['dusuk', 'Düşük Riskli'] : risk <= 5 ? ['orta', 'Orta Riskli'] : ['yuksek', 'Yüksek Riskli'];
    parca.push('<div class="risk-k"><h3>Risk değeri</h3><svg class="ibre" viewBox="0 0 200 108" role="img" aria-label="Risk değeri 7 üzerinden ' + risk + '">' +
      '<path class="r1" d="M12.0 100.0A88 88 0 0 1 37.8 37.8"/><path class="r2" d="M37.8 37.8A88 88 0 0 1 162.2 37.8"/><path class="r3" d="M162.2 37.8A88 88 0 0 1 188.0 100.0"/>' +
      '<g transform="rotate(' + (risk - 1) * 30 + ' 100 100)"><line x1="100" y1="100" x2="26" y2="100"/></g><circle cx="100" cy="100" r="7.5"/></svg>' +
      '<p class="risk-s">' + risk + '/7</p><p class="risk-d ' + duzey[0] + '">' + duzey[1] + '</p></div>');
  }
  const pay = Object.entries((d.varlik_dagilimi || {}).son_tarihli || {}).filter(p => p[1] > 0).sort((a, b) => b[1] - a[1]);
  if (pay.length){
    const top = pay.reduce((t, p) => t + p[1], 0), ilk = pay.slice(0, 3), diger = top - ilk.reduce((t, p) => t + p[1], 0);
    const dilim = ilk.map(([k, v], i) => ({ ad: VARLIK_ADI[k] || k, v, r: [SERI[0], SERI[2], SERI[3]][i] })); if (diger >= .5) dilim.push({ ad: 'Diğer', v: diger, r: renk('--ink-dim') });
    parca.push('<div><h3>Para nerede?</h3><div class="pay" aria-hidden="true">' + dilim.map(p => '<i style="flex:' + p.v.toFixed(2) + ';background:' + p.r + '"></i>').join('') + '</div><ul class="pay-ad">' +
      dilim.map(p => '<li><i style="background:' + p.r + '"></i>' + p.ad + '<b>%' + trNum(p.v, p.v < 1 ? 1 : 0) + '</b></li>').join('') + '</ul></div>');
  }
  kutu.innerHTML = parca.join(''); kutu.hidden = !parca.length;
}
/* "Rakamlarla": yazıya konmayan, zamanla değişen sayılar. Her açılışta güncel veriden hesaplanır. */
const OLCUT = { BIST100: ['BIST 100', 'BIST 100 yükselen aylarda', 'BIST 100 düşen aylarda'], Altin: ['Gram altın', 'Altın yükselen aylarda', 'Altın düşen aylarda'],
  USD: ['Dolar', 'Dolar yükselen aylarda', 'Dolar düşen aylarda'], EUR: ['Avro', 'Avro yükselen aylarda', 'Avro düşen aylarda'], TLREF: ['TL gecelik faiz (TLREF)'] };
const ort = l => l.reduce((t, v) => t + v, 0) / l.length;
function ilinti(a, b){
  const x = ort(a), y = ort(b), t = f => a.reduce((s, _, i) => s + f(a[i] - x, b[i] - y), 0);
  return t((p, q) => p * q) / Math.sqrt(t(p => p * p) * t((p, q) => q * q));
}
/* Fonun son 36 ayda en çok birlikte hareket ettiği ölçüt; belirgin bir bağ yoksa null.
   Fonun t tarihli fiyatı borsa ve altının bir önceki kapanışını yansıtır; ölçüt o günden alınır. Döviz kuru aynı gündür. */
function yonVeren(seri, aylar, olcutler){
  const ilk = {}; let en = null;
  seri.forEach(p => { const a = p.time.slice(0, 7); if (p.value > 0 && (!(a in ilk) || p.time < ilk[a])) ilk[a] = p.time; });
  const sonrakiAy = a => { const y = +a.slice(0, 4), m = +a.slice(5); return m === 12 ? (y + 1) + '-01' : y + '-' + String(m + 1).padStart(2, '0'); };
  for (const k of ['BIST100', 'Altin', 'USD', 'EUR']){
    const l = olcutler[k] || [], onceki = k === 'BIST100' || k === 'Altin', o = {};
    const deger = t => { let d = null; for (const p of l){ if (onceki ? p.time >= t : p.time > t) break; d = p.value; } return d; };
    aylar.forEach(a => { const x = deger(ilk[a.ay]), y = deger(ilk[sonrakiAy(a.ay)]); if (x && y) o[a.ay] = (y / x - 1) * 100; });
    const ortak = aylar.filter(a => a.ay in o);
    if (ortak.length < 24) continue;
    const r = ilinti(ortak.map(a => a.v), ortak.map(a => o[a.ay]));
    const arti = ortak.filter(a => o[a.ay] > 0), eksi = ortak.filter(a => o[a.ay] < 0);
    if (r >= .6 && (!en || r > en.r) && arti.length >= 4 && eksi.length >= 4) en = { k, r, arti: [ort(arti.map(a => a.v)), ort(arti.map(a => o[a.ay]))], eksi: [ort(eksi.map(a => a.v)), ort(eksi.map(a => o[a.ay]))] };
  }
  return en;
}
function enBuyukGerileme(seri){
  const s = seri.filter(p => p.value > 0).slice().sort((a, b) => a.time < b.time ? -1 : 1); if (!s.length) return null;
  const son = s[s.length - 1].time, bas = (+son.slice(0, 4) - 3) + son.slice(4), l = s.filter(p => p.time >= bas);
  let tepe = l[0], en = { v: 0 };
  for (const p of l){ if (p.value > tepe.value) tepe = p; const v = (p.value / tepe.value - 1) * 100; if (v < en.v) en = { v, bas: tepe.time, son: p.time }; }
  return { ...en, tam: l[0].time <= (+son.slice(0, 4) - 3) + son.slice(4, 7) + '-31', ilk: l[0].time };
}
function taniRakamlar(d, olcutler){
  const kutu = document.getElementById('tani-rak'), aylar = sonAylar(d.fiyat_grafigi || []), k = d.karsilastirma || {};
  const g = enBuyukGerileme(d.fiyat_grafigi || []);
  if (aylar.length < 12 || !g){ kutu.hidden = true; return; }
  const donem = [['1Y', '1 yıl'], ['3Y', '3 yıl']].filter(p => k[p[0]] && k[p[0]].fon != null);
  const yon = yonVeren(d.fiyat_grafigi, aylar, olcutler);
  // Her dönem kendi ölçeğinde: çubuklar sıfır çizgisinden artı için sağa, eksi için sola uzar
  const cubuk = p => {
    const l = ['fon', 'BIST100', 'Altin', yon && yon.k === 'EUR' ? 'EUR' : 'USD', 'TLREF'].map(o => [o === 'fon' ? 'Bu fon' : OLCUT[o][0], k[p[0]][o], o === 'fon']).filter(x => x[1] != null);
    const alt = Math.min(0, ...l.map(x => x[1])), aralik = Math.max(0, ...l.map(x => x[1])) - alt || 1, sifir = -alt / aralik * 100;
    return '<div><h4>' + p[1] + '</h4><ul>' + l.map(([ad, v, bu]) => { const en = Math.max(.8, Math.abs(v) / aralik * 100);
      return '<li' + (bu ? ' class="bu"' : '') + '><span>' + ad + '</span><i style="--sifir:' + sifir.toFixed(1) + '%"><b class="' + (v < 0 ? 'eks' : 'art') + '" style="left:' + (v < 0 ? sifir - en : sifir).toFixed(1) + '%;width:' + en.toFixed(1) + '%"></b></i><strong>' + trPct(v, 1) + '</strong></li>'; }).join('') + '</ul></div>';
  };
  const tablo = donem.length ? '<h4 class="rak-b">Getiri kıyası</h4><div class="rak-g">' + donem.map(cubuk).join('') + '</div>' : '';
  const kalem = (ad, v, alt) => '<li><span>' + ad + '</span><b class="' + (v >= 0 ? 'pos' : 'neg') + '">' + (v === 0 ? 'Yok' : trPct(v, 1)) + '</b>' + (alt ? '<small>' + alt + '</small>' : '') + '</li>';
  const ay = t => AY_KISA[+t.slice(5, 7) - 1] + ' ' + t.slice(0, 4);
  if (g.v > -.05) g.v = 0;      // yuvarlanınca sıfır görünen gerileme "Yok" yazılır
  const l = [kalem(g.tam ? 'Son 3 yılda en büyük gerileme' : 'Kuruluşundan beri en büyük gerileme', g.v, g.v < 0 ? (ay(g.bas) === ay(g.son) ? ay(g.son) : ay(g.bas) + ' – ' + ay(g.son)) : '')];
  if (yon) for (const [a, i] of [['arti', 1], ['eksi', 2]]) l.push(kalem(OLCUT[yon.k][i] + ' ortalama', yon[a][0], OLCUT[yon.k][0] + ': ' + trPct(yon[a][1], 1)));
  else {
    const yil = aylar.slice(11).map((_, i) => ({ v: (aylar.slice(i, i + 12).reduce((c, a) => c * (1 + a.v / 100), 1) - 1) * 100, ad: ay(aylar[i].ay) + ' – ' + ay(aylar[i + 11].ay) }));
    if (yil.length >= 6) l.push(kalem('En iyi 12 ay', ...Object.values(yil.reduce((x, a) => a.v > x.v ? a : x))), kalem('En zayıf 12 ay', ...Object.values(yil.reduce((x, a) => a.v < x.v ? a : x))));
  }
  kutu.innerHTML = '<h3>Rakamlarla</h3>' + tablo + '<div class="rak-l"><h4 class="rak-b">Nasıl davrandı?</h4><ul>' + l.join('') + '</ul></div>';
  kutu.hidden = false;
}
function renderYorum(y, d, olcutler){
  const en = window.DIL === 'en', m = en ? (y || {}).en : y;      // İngilizce metinler fon_yorumlari_en.json'dan
  if (!m) return;
  document.getElementById('tani-ozet').textContent = m.ozet;
  document.getElementById('tani-strateji').replaceChildren(...m.strateji.map(t => { const e = document.createElement('p'); e.textContent = t; return e; }));
  for (const k of ['iyi', 'zor']) document.getElementById('tani-' + k).replaceChildren(...m[k].map(taniMadde));
  taniKime(document.getElementById('tani-kime'), m);
  taniGorseller(y, d);
  taniRakamlar(d, olcutler);
  document.getElementById('tani-not').textContent = `Yazı ${trDate(y.tarih)} tarihli; grafikler ve rakamlar her gün güncelleniyor. Dayanak: ${m.kaynak}, TEFAS varlık dağılımı ve fiyat geçmişi. ` +
    'Genel bilgi amaçlıdır, kişiye özel yatırım tavsiyesi değildir. Geçmişte görülen davranış gelecekte tekrarlanmayabilir.';
  document.getElementById('tani').hidden = false;
}

/* ---------- BYF kartı: yatırım fonu kartından farkları ---------- */
function byfDuzeni(d){
  document.getElementById('tab-skor').style.display = 'none';
  document.getElementById('spk-alt').hidden = true;     // BYF'ler puanlanmaz
  document.getElementById('tab-yatirimci').textContent = 'Fon değeri';
  document.getElementById('investors-card').style.display = 'none';
  document.getElementById('flows-row').classList.add('tek');
  document.getElementById('price-chart-title').textContent = 'Borsa fiyatı grafiği';
  document.getElementById('page-note').textContent =
    'Getiriler ve fiyat grafiği, TEFAS\'ın da kullandığı gibi borsa fiyatından hesaplanır. ' +
    'Prim/iskonto: borsa fiyatının fonun pay değerinden ne kadar yüksek (prim) ya da düşük (iskonto) olduğunu gösterir. ' +
    'Veriler TEFAS\'tan alınmaktadır.';
}

/* ---------- emeklilik fonu kartı ---------- */
function emkDuzeni(d){
  document.getElementById('page-note').textContent =
    'Getiriler fonun pay fiyatından hesaplanır; devlet katkısı ve emeklilik şirketinin sözleşme kesintileri dahil değildir. ' +
    'BEFAS (Bireysel Emeklilik Fon Alım Satım Platformu): burada işlem gören fonları başka emeklilik şirketlerinin müşterileri de alabilir. ' +
    'Veriler TEFAS\'tan alınmaktadır.';
}

/* Arama/karşılaştırma listesi yardımcıları — BYF'ler BIST koduyla gösterilir */
function secenekHtml(f){
  if (f.byf){
    const b = f.bist || f.kod;
    return `<option value="${b}">${b} · TEFAS: ${f.kod} — ${f.ad || ''}</option>`;
  }
  return `<option value="${f.kod}">${f.kod}${f.emk ? ' · BES' : ''} — ${f.ad || ''}</option>`;
}
function listedeBul(liste, yazilan){
  const k = yazilan.split(/[—·-]/)[0].trim().toUpperCase();
  if (!k) return null;
  return liste.find(f => f.kod.toUpperCase() === k)
      || liste.find(f => f.byf && (f.bist || '').toUpperCase() === k) || null;
}

/* ---------- sayfa ana sekmeleri ---------- */
function wirePageTabs(){
  document.querySelectorAll('#page-tabs .page-tab').forEach(btn=>{
    btn.addEventListener('click', ()=>{
      document.querySelectorAll('#page-tabs .page-tab').forEach(b=>b.classList.remove('active'));
      document.querySelectorAll('.page-panel').forEach(p=>p.classList.remove('active'));
      btn.classList.add('active');
      document.getElementById(btn.dataset.panel).classList.add('active');
    });
  });
}

/* ---------- header + stat şeridi ---------- */
document.querySelectorAll('[data-ikon]').forEach(e => e.insertAdjacentHTML('afterbegin', ikon(e.dataset.ikon)));

/* ---------- favoriler (cihaz-lokali, localStorage) ---------- */
const FAV_KEY = 'fonlarca_favoriler';
function getFavorites(){
  try { return JSON.parse(localStorage.getItem(FAV_KEY)) || []; }
  catch(e){ return []; }
}
function isFavorite(kod){ return getFavorites().includes(kod); }
function setFavoriteState(kod, on){
  let favs = getFavorites();
  if (on && !favs.includes(kod)) favs.push(kod);
  if (!on) favs = favs.filter(f => f !== kod);
  try { localStorage.setItem(FAV_KEY, JSON.stringify(favs)); } catch(e){}
}
function renderFavToggle(){
  const btn = document.getElementById('fav-toggle-btn');
  const on = isFavorite(FUND_CODE);
  btn.innerHTML = ikon('yildiz') + (on ? 'Favorilerde' : 'Favorilere ekle');
  btn.title = on ? 'Favorilerden çıkar' : '';
  btn.classList.toggle('active', on);
}
document.getElementById('fav-toggle-btn').addEventListener('click', () => {
  setFavoriteState(FUND_CODE, !isFavorite(FUND_CODE));
  renderFavToggle();
});

/* Temel bilgiler listesi: [ad, değer, (id), (ipucu)]; değeri hiç olmayan satır da "—" ile görünür */
const kacis = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function bilgiYaz(satirlar){
  document.getElementById('bilgiler').innerHTML = satirlar.map(([ad, deger, id]) =>
    `<div><dt>${ad}</dt><dd${id ? ` id="${id}"` : ''}>${deger == null ? '—' : deger}</dd></div>`).join('');
  const sk = document.getElementById('skor-git');
  if (sk) sk.addEventListener('click', () => { document.getElementById('tab-skor').click(); scrollTo(0, 0); });
}
function skorSatiri(d, ad){
  const s = d.fonlarca_skoru || {};
  const yazi = s.kategori_skoru != null ? trNum(s.kategori_skoru, 1) : s.durum === 'yeni' ? 'Yeni fon' : null;
  return [ad, yazi && `<button type="button" id="skor-git" title="Skorun ayrıntısını göster">${yazi}</button>`];
}
const durumSatiri = (ad, acik, evet, hayir) =>
  [ad, acik == null ? null : `<span class="nokta ${acik ? 'var' : 'yok'}"></span>${acik ? evet : hayir}`];
const yuzdeYaz = (v, hane) => v == null ? null : '%' + v.toLocaleString('tr-TR', {maximumFractionDigits: hane});
const paraYaz = v => v == null ? null : trBigMoney(v) + ' ₺';

function renderHeader(d){
  const kod = d.tur === 'BYF' ? (d.bist_kodu || d.fon_kodu) : (d.fon_kodu || FUND_CODE);
  const yaz = (id, t) => { document.getElementById(id).textContent = t; };
  const grup = d.tur === 'BYF' ? ['Borsa yatırım fonu', d.fon_turu] : d.tur === 'EMK' ? ['Emeklilik fonu', d.fon_cesidi] : ['Yatırım fonu', d.kategori];
  yaz('hdr-code', kod);
  yaz('hdr-tur', grup.filter(Boolean).map(x => '· ' + x).join(' '));
  yaz('hdr-durum', d.tasfiye ? d.tasfiye.etiket : '');
  yaz('hdr-name', byfKisalt(d.fon_adi) || '—');
  if (!window.FON_KODU) document.title = `${kod} — ${byfKisalt(d.fon_adi)} | Fon Kartı`;
  const seri = d.fiyat_grafigi || [], son = seri[seri.length - 1];
  const fiyat = d.tur === 'BYF' && d.borsa_fiyati != null ? d.borsa_fiyati : son && son.value;
  if (fiyat != null) yaz('hdr-fiyat', trNum(fiyat, d.tur === 'BYF' ? 2 : fiyat < 0.1 ? 6 : 4) + ' ₺');
  const g = (d.getiriler || {})['Günlük'], rozet = document.getElementById('hdr-gun');
  if (g != null){ rozet.textContent = trPct(g) + ' günlük'; rozet.className = 'score-badge ' + (g >= 0 ? 'good' : 'bad'); }
  yaz('hdr-tarih', (d.tur === 'BYF' ? 'Borsa fiyatı, ' : '') + trDate(son ? son.time : d.veri_tarihi));
  ["tt-investors","tt-totalvalue","tt-cashflow"].forEach(id => yaz(id, kod));
  const risk = d.risk_degeri != null ? `${trInt(d.risk_degeri)} / 7` : null;

  if (d.tur === 'BYF'){
    const p = d.prim_iskonto;
    bilgiYaz([
      ['TEFAS kodu', d.fon_kodu],
      ['Risk değeri', risk],
      ['Fon büyüklüğü', paraYaz(d.toplam_fon_degeri)],
      ['Fon pay değeri', d.pay_degeri != null ? trNum(d.pay_degeri, 4) + ' ₺' : null],
      ['Prim / iskonto', p == null ? null : p === 0 ? '%0,00' : `%${trNum(Math.abs(p), 2)} ${p > 0 ? 'prim' : 'iskonto'}`],
      ['Yönetim ücreti (yıllık)', yuzdeYaz(d.yonetim_ucreti, 3)],
      ['Stopaj', yuzdeYaz(d.stopaj_orani != null ? d.stopaj_orani * 100 : null, 1)],
      ['Fon türü', d.fon_turu && kacis(d.fon_turu)],
      ['Veri tarihi', trDate(d.veri_tarihi)],
    ]);
    return;
  }
  const emk = d.tur === 'EMK', yer = emk ? 'BEFAS' : 'TEFAS';
  bilgiYaz([
    ['Risk değeri', risk, 'stat-risk'],
    ['Fon büyüklüğü', paraYaz(d.toplam_fon_degeri)],
    ['Yatırımcı sayısı', d.yatirimci_sayisi != null ? trInt(d.yatirimci_sayisi) : null],
    ...(emk ? [
      ['Fon işletim gideri (yıllık)', yuzdeYaz(d.isletim_gideri, 3)],
      ['Fon türü', d.fon_turu && kacis(d.fon_turu)],
      ['Faiz içeriği', null, 'stat-faiz'],
      durumSatiri('BEFAS durumu', d.befas_acik, 'İşlem görüyor', 'İşlem görmüyor'),
    ] : [
      ['Yönetim ücreti (yıllık)', yuzdeYaz(d.yonetim_ucreti, 2)],
      ['Stopaj', d.stopaj_orani == null ? null : yuzdeYaz(d.stopaj_orani * 100, 1)
        + (d.stopaj_1yil_sifir && d.stopaj_orani ? '<small>1 yıldan fazla tutulursa %0</small>' : '')],
      ['Şemsiye türü', d.semsiye && kacis(d.semsiye)],
      durumSatiri('TEFAS durumu', d.tefas_acik, 'Alım satıma açık', 'Kapalı'),
      ...(d.tasfiye ? [[d.tasfiye.kaynak === 'SPK' ? 'Tasfiye kararı' : 'Tasfiye duyurusu', `${trDate(d.tasfiye.tarih)} (${d.tasfiye.kaynak})`]] : []),
    ]),
    ['Alış valörü', null, 'stat-valor-alis'],
    ['Satış valörü', null, 'stat-valor-satis'],
    [`${yer} işlem saatleri`, null, 'stat-islem-saati'],
    ['Veri tarihi', trDate(d.veri_tarihi)],
    skorSatiri(d, emk ? 'Kiyasso Skoru (grubunda)' : 'Kiyasso Skoru'),     // son satırda: hemen altında skorun notu durur
  ]);
  if (emk) renderValor(d.fon_kodu, d.befas_acik, 'BEFAS’ta');
  else { renderValor(d.fon_kodu || FUND_CODE, d.tefas_acik); renderKapRapor(d.fon_kodu || FUND_CODE); }
}

/* Alış/satış valörü ve işlem saatleri: robot her gün fonların bir bölümünü sorar (scripts/update_valor.py),
   bu yüzden kart JSON'undan ayrı bir dosyada durur ve kartın geri kalanını bekletmez. */
function renderValor(kod, acik, platform = 'TEFAS’ta'){
  const yaz = (id, txt, ipucu) => { const e = document.getElementById(id); e.textContent = txt; e.title = ipucu; };
  fetch('data/valor.json').then(r => r.ok ? r.json() : null).then(j => {
    const v = j && j.fonlar && j.fonlar[kod];
    const gun = n => n == null ? '—' : n === 0 ? 'Aynı gün' : `${n} iş günü`;
    const ipucu = n => !v ? 'Bu fonun valör bilgisi henüz alınmadı' : n == null ? 'TEFAS bu fon için valör yayınlamıyor'
      : acik === false ? `TEFAS’ta yayınlanan valör. Fon şu anda ${platform} alıma kapalı.`
      : 'TEFAS’taki valör. İşlem saati bittikten sonra verilen talimatlarda süre uzayabilir.';
    yaz('stat-valor-alis', gun(v && v.alis), ipucu(v && v.alis));
    yaz('stat-valor-satis', gun(v && v.satis), ipucu(v && v.satis));
    const saat = v && v.bas && v.son ? `${v.bas}–${v.son}` : '—';
    yaz('stat-islem-saati', saat, saat === '—' ? 'İşlem saati bilgisi yok' : `${platform} işlem başlama ve bitiş saati`);
    if (!document.getElementById('stat-faiz')) return;         // yalnızca emeklilik fonu kartı
    yaz('stat-faiz', (v && v.faiz) || '—', (v && v.faiz) || 'Bu bilgi henüz alınmadı');
    if (!v) return;
    const risk = document.getElementById('stat-risk');         // BEFAS dışı fonların riski yalnızca burada var
    if (v.risk && risk.textContent === '—') risk.textContent = `${v.risk} / 7`;
  }).catch(() => {});
}

/* KAP'ta yalnızca bu fonun Portföy Dağılım Raporlarını listeleyen sayfa (en yenisi üstte).
   Fonun KAP numarası scripts/update_kap_fonlar.py ile toplanır; numarası yoksa bağlantı görünmez. */
const KAP_RAPOR_KONUSU = '8aca490d502e34b801502e380044002b';   // KAP'ta "Portföy Dağılım Raporu" konusu
/* KAP bu adreste ya son rapordan geriye 30 günü ya da (yr) bir rapor yılının tamamını listeler.
   Yılın ilk aylarında yıllık liste boş/kısa kalacağı için 10 Nisan'a (Mart raporları) kadar yıl verilmez. */
function kapRaporYili(bugun = new Date()){
  return bugun >= new Date(bugun.getFullYear(), 3, 10) ? `&yr=${bugun.getFullYear()}` : '';
}
function renderKapRapor(kod){
  fetch('data/kap_fonlar.json').then(r => r.ok ? r.json() : null).then(j => {
    const no = j && j.fonlar && j.fonlar[kod];
    if (!no) return;
    const url = 'https://www.kap.org.tr/tr/bildirim-sorgu-sonuc?srcbar=Y&cmp=N&cat=3' +
      `&m=${no}&t=${kod}&s=${KAP_RAPOR_KONUSU}&st=${encodeURIComponent('Portföy Dağılım Raporu')}${kapRaporYili()}&kw=${kod}&slf=ALL`;
    // Ara sayfa (kap.html): telefonda KAP uygulaması bağlantıyı yakalayıp ana sayfasını açmasın diye
    const ara = 'kap?u=' + encodeURIComponent(url);
    document.querySelectorAll('.kap-rapor').forEach(a => { a.href = ara; a.hidden = false; });
  }).catch(() => {});
}

/* ---------- Grafik ve getiriler: TL / USD seçici ----------
   USD karşılığı: her günün fiyatı o günün (yoksa önceki en yakın günün) TCMB döviz alış kuruna bölünür.
   Kur verisinin başladığı günden önceki fiyatlar USD görünümünde yer almaz.
   Aylık tablonun kendi seçicisi vardır (aylikSeciciKur); ikisi birbirinden bağımsızdır. */
let PARA = 'TL', KART_TL = null, USD_KUR = [], TUFE = [];

/* Verilen gündeki fiyat düzeyi ("yatırsaydım" satırı için). TUFE: [["2020-12", 100], ...] -> o ayın sonundaki düzey.
   TÜFE ayda bir açıklandığı için ay içi günler oransal ilerler; açıklanmayan günlerde son ayın hızı sürüyor sayılır. */
let TUFE_HARITA = null;
function tufeDuzeyi(gun){
  if (!TUFE_HARITA) TUFE_HARITA = new Map(TUFE);
  const y = +gun.slice(0, 4), a = +gun.slice(5, 7), g = +gun.slice(8, 10);
  const ay = (yy, aa) => new Date(Date.UTC(yy, aa - 1, 1)).toISOString().slice(0, 7);
  const bas = TUFE_HARITA.get(ay(y, a - 1)), bit = TUFE_HARITA.get(ay(y, a));
  const pay = g / new Date(Date.UTC(y, a, 0)).getUTCDate();
  if (bas && bit) return bas * Math.pow(bit / bas, pay);
  const n = TUFE.length, [sonAy, son] = TUFE[n - 1];
  if (ay(y, a) <= sonAy) return null;                                   // verinin başlangıcından önce
  const gecen = (y - +sonAy.slice(0, 4)) * 12 + a - 1 - +sonAy.slice(5) + pay;
  return son * Math.pow(son / TUFE[n - 2][1], gecen);
}
function usdSerisi(seri){
  const out = [];
  let j = -1;
  for (const p of seri){
    while (j + 1 < USD_KUR.length && USD_KUR[j + 1].time <= p.time) j++;
    if (j < 0 || p.value == null) continue;
    out.push({ time: p.time, value: p.value / USD_KUR[j].value });
  }
  return out;
}
function paraSerisi(seri){ return PARA === 'USD' ? usdSerisi(seri) : seri; }

/* export_fon_kartlari.py'deki period_return ile aynı kural (takvim ayı/yılı; yılbaşı = yılın ilk kaydı) */
function donemBasi(pts, ay, gun){
  if (pts.length < 2) return null;
  const son = pts[pts.length - 1], d = new Date(son.time + 'T00:00:00Z');
  let geri;
  if (ay == null && gun == null){
    const yb = `${son.time.slice(0, 4)}-01-01`;
    if (new Date(pts[0].time) - new Date(yb) > 10 * 864e5) return null;
    geri = pts.find(p => p.time >= yb);
  } else {
    let c;
    if (gun) c = new Date(d.getTime() - gun * 864e5);
    else {
      const y = d.getUTCFullYear(), m = d.getUTCMonth() - ay;
      const ayinSonGunu = new Date(Date.UTC(y, m + 1, 0)).getUTCDate();
      c = new Date(Date.UTC(y, m, Math.min(d.getUTCDate(), ayinSonGunu)));
    }
    const kesim = c.toISOString().slice(0, 10);
    for (let i = pts.length - 1; i >= 0; i--) if (pts[i].time <= kesim){ geri = pts[i]; break; }
  }
  return geri && geri.value ? geri : null;
}
function donemGetirisi(pts, ay, gun){
  const geri = donemBasi(pts, ay, gun);
  return geri ? Math.round((pts[pts.length - 1].value / geri.value - 1) * 10000) / 100 : null;
}
function getirilerHesapla(pts){
  const n = pts.length;
  return {
    'Günlük': n >= 2 && pts[n-2].value ? (pts[n-1].value / pts[n-2].value - 1) * 100 : null,
    'Haftalık': donemGetirisi(pts, null, 7), 'Aylık': donemGetirisi(pts, 1), '3 Ay': donemGetirisi(pts, 3),
    '6 Ay': donemGetirisi(pts, 6), 'Yılbaşı': donemGetirisi(pts), '1 Yıl': donemGetirisi(pts, 12), '3 Yıl': donemGetirisi(pts, 36),
  };
}

function paraSeciciKur(){
  const kutu = document.getElementById('para-secici');
  if (!USD_KUR.length || !KART_TL.seri.length) kutu.style.display = 'none';
  else kutu.querySelectorAll('button').forEach(b => b.addEventListener('click', () => paraDegistir(b.dataset.para)));
  aylikSeciciKur();
}

/* ---------- Aylık getiriler: TL / USD / Reel seçici ----------
   Reel: (1 + ayın getirisi) / (1 + aynı ayın enflasyonu) - 1. Enflasyonu açıklanmayan aylar boş kalır. */
function aylikEnflasyon(ym){
  const i = TUFE.findIndex(t => t[0] === ym);
  return i > 0 ? TUFE[i][1] / TUFE[i - 1][1] - 1 : null;
}
function aylikSeciciKur(){
  const kutu = document.getElementById('aylik-secici'), usd = USD_KUR.length > 0, reel = TUFE.length > 1;
  if (!KART_TL.seri.length || (!usd && !reel)){ kutu.style.display = 'none'; return; }
  kutu.querySelector('[data-para="USD"]').hidden = !usd;
  kutu.querySelector('[data-para="REEL"]').hidden = !reel;
  kutu.querySelectorAll('button').forEach(b => b.addEventListener('click', () => {
    const p = b.dataset.para, not = document.getElementById('aylik-not');
    kutu.querySelectorAll('button').forEach(x => x.classList.toggle('active', x === b));
    document.getElementById('aylik-baslik').textContent = 'Aylık getiriler' + (p === 'USD' ? ' (USD)' : p === 'REEL' ? ' (reel)' : '');
    const ornek = renderMonthlyReturnsTable(p === 'USD' ? usdSerisi(KART_TL.seri) : KART_TL.seri, p === 'REEL');
    not.replaceChildren();
    const ekle = t => { const e = document.createElement('p'); e.textContent = t; not.append(e); };
    if (p === 'USD') ekle(usdNotu());
    if (p === 'REEL'){
      ekle('Reel getiri, fonun getirisinden enflasyonun etkisi çıkarıldığında kalan kısmı gösteriyor. Artıysa fon o ay enflasyonu geçmiş, eksiyse enflasyonun gerisinde kalmış oluyor.');
      ekle('Hesap: (1 + fonun aylık getirisi) ÷ (1 + aynı ayın enflasyonu) − 1');
      if (ornek) ekle(`Örnek, ${ayYil(ornek.ay)}: fonun getirisi ${trPct(ornek.getiri, 2)}, enflasyon ${trPct(ornek.enflasyon, 2)}, reel getiri ${trPct(ornek.reel, 2)}.`);
      ekle('Toplam sütunu, o yıl gösterilen ayların birleşik sonucu. Enflasyonu henüz açıklanmayan aylar boş kalıyor. Enflasyon: TÜİK tüketici fiyat endeksi (TÜFE), TCMB’den.');
    }
  }));
}
function usdNotu(){ return `USD karşılığı: fon fiyatı, aynı günün TCMB döviz alış kuruna bölünür (kur verisi ${trDate(USD_KUR[0].time)} tarihinden itibaren).`; }

function paraDegistir(para){
  if (para === PARA) return;
  PARA = para;
  document.querySelectorAll('#para-secici button').forEach(b => b.classList.toggle('active', b.dataset.para === para));
  const usd = para === 'USD';
  const seri = paraSerisi(KART_TL.seri);
  renderReturns(usd ? getirilerHesapla(seri) : KART_TL.getiriler);
  document.getElementById('price-chart-title').textContent = KART_TL.baslik + (usd ? ' (USD)' : '');
  document.getElementById('para-not').textContent = usd ? usdNotu() : '';
  // Grafik: fon ve karşılaştırmalar aynı para biriminde. USD görünümünde "USD" karşılaştırması anlamsız (düz çizgi).
  fundRawData = seri;
  const usdBtn = document.querySelector('#chart-mode-tabs .tab[data-bench="USD"]');
  if (usdBtn){
    usdBtn.style.display = usd ? 'none' : '';
    if (usd) { activeCompares = activeCompares.filter(c => !(c.type === 'bench' && c.key === 'USD')); usdBtn.classList.remove('active'); }
  }
  activeCompares.forEach(c => { c.rawSeries = paraSerisi(c.rawTL); });
  drawChart();
  zamanAraligiUygula(aktifZamanAraligi);
}

/* ---------- "Yatırsaydım" satırı ----------
   Hep TL üzerinden, seçili görünümden bağımsız. */
function ayYil(ym){ return new Date(ym + '-15T00:00:00Z').toLocaleDateString(window.DIL || 'tr', { month: 'long', year: 'numeric', timeZone: 'UTC' }); }
function yatirsaydimKur(){
  const kutu = document.getElementById('yatirsaydim'), seri = KART_TL.seri;
  const secim = document.getElementById('yat-donem'), tutar = document.getElementById('yat-tutar');
  let uygun = 0;
  [...secim.options].forEach(o => { const var_ = !!donemBasi(seri, +o.value); o.hidden = o.disabled = !var_; if (var_) uygun++; });
  if (!uygun) return;                                                    // üç aydan yeni fon
  if (secim.selectedOptions[0].disabled) secim.value = [...secim.options].filter(o => !o.disabled).pop().value;
  const yaz = () => {
    const n = +tutar.value.replace(/\D/g, ''), son = seri[seri.length - 1], bas = donemBasi(seri, +secim.value);
    const sonuc = document.getElementById('yat-sonuc'), enf = document.getElementById('yat-enf');
    if (!n){ sonuc.textContent = '—'; enf.textContent = 'Bir tutar yazın.'; return; }
    sonuc.textContent = trNum(n * son.value / bas.value, 0) + ' TL';
    const a = TUFE.length > 1 && tufeDuzeyi(bas.time), b = a && tufeDuzeyi(son.time);
    enf.textContent = a ? `Enflasyon kadar artsaydı ${trNum(n * b / a, 0)} TL olurdu.` : '';
  };
  tutar.addEventListener('input', () => {
    const r = tutar.value.replace(/\D/g, '').slice(0, 12);
    tutar.value = r ? trNum(+r, 0) : '';
    yaz();
  });
  secim.addEventListener('change', yaz);
  tutar.value = trNum(100000, 0);
  yaz();
  kutu.hidden = false;
}

/* ---------- getiri tablosu ---------- */
function renderReturns(getiriler){
  const order = ["Günlük","Haftalık","Aylık","3 Ay","6 Ay","Yılbaşı","1 Yıl","3 Yıl"];
  const box = document.getElementById("returns-table");
  box.innerHTML = "";
  order.forEach(key=>{
    const v = getiriler[key];
    const cell = document.createElement("div");
    cell.className = "cell";
    const valTxt = v==null ? "—" : trPct(v,2);
    const cls = v==null ? "" : (v>=0?"pos":"neg");
    cell.innerHTML = `<div class="h">${key}</div><div class="v ${cls}">${valTxt}</div>`;
    box.appendChild(cell);
  });
}

/* ---------- Aylık Getiriler tablosu ---------- */

/* reel: aylar o ayın enflasyonundan arındırılır; açıklamada örnek olacak son ayı döndürür */
function renderMonthlyReturnsTable(series, reel){
  const table = document.getElementById('monthly-returns-table');
  if (!series || !series.length){ table.innerHTML = ''; return; }

  // Temiz, sıralı fiyat noktaları
  const pts = series.filter(p => p.value != null && p.value > 0)
                    .map(p => ({ time: p.time, value: p.value }))
                    .sort((a,b) => a.time < b.time ? -1 : 1);
  if (pts.length < 2){ table.innerHTML = ''; return; }

  // Bir ayın "başlangıç fiyatı": o ayın 1'i veya SONRASINDAKİ ilk işlem günü.
  // (TEFAS 30 Haziran fiyatını 1 Temmuz'da yayınladığı için, Temmuz getirisi
  //  1 Temmuz -> 1 Ağustos arası fiyat değişimidir.)
  // ym: "YYYY-MM" -> o aya ait ilk noktanın fiyatı (yoksa null)
  function ayBasiFiyat(ym){
    // ym'nin ilk gününden itibaren ilk noktayı bul
    const p = pts.find(pt => pt.time.slice(0,7) === ym);
    return p ? p.value : null;
  }

  const anchorYear = parseInt(pts[pts.length-1].time.slice(0,4), 10);
  const years = [anchorYear, anchorYear-1, anchorYear-2, anchorYear-3];

  // Bir ayın getirisi: (bu ayın ilk işlem günü fiyatı) -> (sonraki ayın ilk işlem günü fiyatı)
  // İçinde bulunulan ay için sonraki ay henüz yoksa, elimizdeki EN SON fiyatı kullan
  // (ay-sonu-henüz-gelmedi durumu — "şimdiye kadarki" getiri gösterilir).
  const sonNokta = pts[pts.length-1];
  function ayGetirisi(year, month){ // month: 1-12
    const ym = `${year}-${String(month).padStart(2,'0')}`;
    const nextY = month === 12 ? year+1 : year;
    const nextM = month === 12 ? 1 : month+1;
    const nextYm = `${nextY}-${String(nextM).padStart(2,'0')}`;
    const bas = ayBasiFiyat(ym);
    if (bas == null) return null;
    let son = ayBasiFiyat(nextYm);
    if (son == null){
      // Sonraki ay verisi yok. Eğer bu ay serinin EN SON ayıysa (devam eden ay),
      // en güncel fiyatı kullan; değilse (arada kalan eksik ay) hesaplama.
      if (sonNokta.time.slice(0,7) === ym) son = sonNokta.value;
      else return null;
    }
    return (son / bas - 1) * 100;
  }

  // Yıl toplamı (YTD): o yılın ilk işlem gününden son veri gününe doğrudan getiri.
  // O yılın ilk noktası zaten 2 Ocak ya da sonrasındaki ilk iş günü olur.
  function yearTotal(year){
    const inYear = pts.filter(p => p.time.slice(0,4) === String(year));
    if (inYear.length < 2) return null;
    const first = inYear[0].value;
    const last = inYear[inYear.length-1].value;
    return (last / first - 1) * 100;
  }

  let ornek = null;
  // Reelde: enflasyonu açıklanmamış aylar ve fonun ay ortasında başladığı ilk ay (tam ay olmadığı için) boş kalır
  function ayReel(year, month){
    const ym = `${year}-${String(month).padStart(2,'0')}`, enf = aylikEnflasyon(ym), v = ayGetirisi(year, month);
    if (enf == null || v == null || (pts[0].time.slice(0,7) === ym && +pts[0].time.slice(8) > 7)) return null;
    const r = ((1 + v / 100) / (1 + enf) - 1) * 100;
    if (!ornek || ym > ornek.ay) ornek = { ay: ym, getiri: v, enflasyon: enf * 100, reel: r };
    return r;
  }
  function yilReel(year){
    const d = AY_KISA.map((_, i) => ayReel(year, i+1)).filter(v => v != null);
    return d.length ? (d.reduce((c, v) => c * (1 + v / 100), 1) - 1) * 100 : null;
  }

  const thead = `<tr><th>Yıl</th>${AY_KISA.map(a=>`<th>${a}</th>`).join('')}<th>Toplam</th></tr>`;
  const rows = years.map(year => {
    const cells = AY_KISA.map((_, i) => {
      const v = reel ? ayReel(year, i+1) : ayGetirisi(year, i+1);
      if (v == null) return `<td>-</td>`;
      return `<td class="${v>=0?'pos':'neg'}">${trNum(v,2)}</td>`;
    }).join('');
    const total = reel ? yilReel(year) : yearTotal(year);
    const totalCell = total == null
      ? `<td class="toplam">-</td>`
      : `<td class="toplam ${total>=0?'pos':'neg'}" style="background:transparent;">${trPct(total,2)}</td>`;
    return `<tr><td class="yil">${year}</td>${cells}${totalCell}</tr>`;
  }).join('');

  table.innerHTML = thead + rows;
  return ornek;
}

/* ---------- fiyat grafiği + çoklu benchmark / fon karşılaştırma ---------- */
const BENCH_NAMES = {USD:"USD", EUR:"EUR", BIST100:"BIST 100", TLREF:"TLREF", Altin:"Gram Altın"};
const BENCH_COLORS = {USD:SERI[1], EUR:SERI[6], BIST100:SERI[7], TLREF:SERI[5], Altin:SERI[3]};
const FUND_COLOR = renk('--blue');
const FUND_COMPARE_PALETTE = [SERI[0], SERI[4], SERI[2], SERI[9], SERI[13], SERI[14]];
const MAX_COMPARES = 6; // grafik okunaklı kalsın diye üst sınır

let priceChart, fundSeriesRef;
let fundRawData = [], benchmarksData = {}, currentFundCode = "", fundIndex = [];
let activeCompares = []; // [{type:'bench'|'fund', key, label, color, rawSeries, series}]
let plottedSeries = []; // çizilmiş TÜM seriler — temizlik hep buradan yapılır, activeCompares'tan bağımsız
let lastRebaseFromTime = null;
let aktifZamanAraligi = '1y';

function renderPriceChart(series, benchmarks, fundCode, index){
  fundRawData = series;
  benchmarksData = benchmarks;
  currentFundCode = fundCode;
  fundIndex = index;
  activeCompares = [];

  const datalist = document.getElementById('fund-compare-list');
  datalist.innerHTML = index
    .filter(f => f.kod !== FUND_CODE)
    .map(secenekHtml)
    .join('');

  priceChart = LightweightCharts.createChart(document.getElementById('price-chart'), {
    layout:{ background:{color:renk('--card')}, textColor:renk('--ink-dim') },
    grid:{ vertLines:{color:renk('--satir')}, horzLines:{color:renk('--satir')} },
    rightPriceScale:{ borderColor:renk('--line') },
    timeScale:{ borderColor:renk('--line') },
    crosshair:{ mode: LightweightCharts.CrosshairMode.Normal }, localization:{ locale:'tr-TR' },
    autoSize:true,
    handleScroll:true, handleScale:true,
  });
  // Grafik gerçek genişliğini ilk çizimden sonra alır; aralık o zaman yeniden uygulanmazsa "1 Yıl" eksik görünür
  priceChart.timeScale().subscribeSizeChange(() => setTimeout(() => zamanAraligiUygula(aktifZamanAraligi)));

  drawChart();

  // Grafiği kaydırdıkça/yakınlaştırdıkça, karşılaştırma modundaysa normalize
  // edilme noktasını o an ekranda görünen ilk güne göre yeniden hesapla.
  // NOT: kütüphanenin kendi "görünen aralık değişti" olayları bazı yönlerde
  // (özellikle sağa/bugüne doğru kaydırmada) güvenilir tetiklenmiyor — bu yüzden
  // olaya bağlı kalmak yerine düzenli aralıklarla doğrudan kontrol ediyoruz.
  setInterval(() => {
    if (activeCompares.length === 0 || !priceChart) return;
    const range = priceChart.timeScale().getVisibleRange();
    const from = range && range.from;
    if (from && from !== lastRebaseFromTime){
      lastRebaseFromTime = from;
      rebaseComparePct();
    }
  }, 200);

  const tooltip = document.getElementById('chart-tooltip');
  const container = document.getElementById('price-chart');
  priceChart.subscribeCrosshairMove(param => {
    if (!param.point || !param.time || param.point.x < 0 || param.point.y < 0) {
      tooltip.style.display = 'none';
      return;
    }
    const isPct = activeCompares.length > 0;
    const rows = [];
    if (fundSeriesRef && param.seriesData.has(fundSeriesRef)) {
      rows.push({label: fundCode, color: FUND_COLOR, value: param.seriesData.get(fundSeriesRef).value});
    }
    activeCompares.forEach(c => {
      if (c.series && param.seriesData.has(c.series)) {
        rows.push({label: c.label, color: c.color, value: param.seriesData.get(c.series).value});
      }
    });
    if (!rows.length){ tooltip.style.display = 'none'; return; }

    tooltip.innerHTML = `<div class="date">${trDate(param.time)}</div>` + rows.map(r =>
      `<div class="row"><span class="dot" style="background:${r.color}"></span>${r.label}: <b>${isPct ? trPct(r.value,2) : trNum(r.value, kucukFiyat() ? 6 : 4)}</b></div>`
    ).join('');
    tooltip.style.display = 'block';

    const cw = container.clientWidth, ch = container.clientHeight;
    let x = param.point.x + 14, y = param.point.y + 10;
    if (x + 170 > cw) x = param.point.x - 180;
    if (y + 20 * rows.length + 20 > ch) y = Math.max(4, param.point.y - (20*rows.length+30));
    tooltip.style.left = Math.max(4,x) + 'px';
    tooltip.style.top = Math.max(4,y) + 'px';
  });
}

function showFundCompareError(msg){
  document.getElementById('fund-compare-error').textContent = msg || '';
}

function nextFundColor(){
  const used = new Set(activeCompares.filter(c=>c.type==='fund').map(c=>c.color));
  return FUND_COMPARE_PALETTE.find(c => !used.has(c)) || FUND_COMPARE_PALETTE[0];
}

/* O an grafikte görünen ilk tarihi verir (fallback: fonun ilk günü) */
function getVisibleStartTime(){
  const range = priceChart && priceChart.timeScale().getVisibleRange();
  if (range && range.from) return range.from;
  return fundRawData.length ? fundRawData[0].time : null;
}

function pctFrom(rawSeries, startTime){
  const fromStart = rawSeries.filter(p => p.time >= startTime);
  const startPoint = fromStart[0] || rawSeries[rawSeries.length-1];
  const base = startPoint.value;
  return rawSeries.filter(p => p.time >= startPoint.time).map(p => ({ time:p.time, value:(p.value/base - 1) * 100 }));
}

/* Sadece VERİYİ günceller (seri objelerini silip yeniden yaratmaz) — kaydırma sırasında titremesin diye */
function rebaseComparePct(){
  if (!fundSeriesRef || activeCompares.length === 0) return;
  const startTime = getVisibleStartTime();
  fundSeriesRef.setData(pctFrom(fundRawData, startTime));
  activeCompares.forEach(c => { if (c.series) c.series.setData(pctFrom(c.rawSeries, startTime)); });
}

/* Tüm görünümü (fiyat serisi + tüm aktif karşılaştırmalar) sıfırdan çizer.
   Temizlik HER ZAMAN plottedSeries listesinden yapılır — activeCompares o an ne
   içeriyor olursa olsun (çağrılma sırasına bağlı kalmadan) önceki tüm çizgiler silinir. */
function kucukFiyat(){ return fundRawData.length > 0 && fundRawData[fundRawData.length-1].value < 1; }
function cokKucukFiyat(){ return fundRawData.length > 0 && fundRawData[fundRawData.length-1].value < 0.1; }

function drawChart(){
  plottedSeries.forEach(s => { try { priceChart.removeSeries(s); } catch(e){} });
  plottedSeries = [];
  fundSeriesRef = null;
  document.getElementById('clear-compare-btn').hidden = !activeCompares.length;
  lastRebaseFromTime = null; // sonraki poll turunda kesin yeniden hesaplansın

  if (activeCompares.length === 0){
    fundSeriesRef = priceChart.addAreaSeries({
      lineColor: FUND_COLOR, topColor:FUND_COLOR+'30', bottomColor:FUND_COLOR+'05', lineWidth:2,
      // Fiyatı 1 TL'nin altındaki fonlarda (çoğu emeklilik fonu) 2 hane yetmez
      ...(cokKucukFiyat() ? { priceFormat:{ type:'price', precision:6, minMove:0.000001 } }
        : kucukFiyat() ? { priceFormat:{ type:'price', precision:4, minMove:0.0001 } } : {}),
    });
    fundSeriesRef.setData(fundRawData);
    plottedSeries.push(fundSeriesRef);
    document.getElementById('chart-legend').style.display = 'none';
    return;
  }

  fundSeriesRef = priceChart.addLineSeries({ color: FUND_COLOR, lineWidth:2 });
  plottedSeries.push(fundSeriesRef);
  activeCompares.forEach(c => {
    c.series = priceChart.addLineSeries({ color: c.color, lineWidth:2 });
    plottedSeries.push(c.series);
  });

  rebaseComparePct(); // görünen aralığa göre normalize et (ilk kez tam geçmiş görünüyorsa fonun ilk günüyle aynı sonucu verir)
  renderLegend();
  zamanAraligiUygula(aktifZamanAraligi); // seçili zaman aralığını yeniden çizimde de koru
}

function zamanAraligiHesapla(anahtar){
  if (!fundRawData.length) return null;
  const to = fundRawData[fundRawData.length - 1].time;
  const toDate = new Date(to);
  let fromDate = new Date(toDate);
  switch(anahtar){
    case '1h': fromDate.setDate(fromDate.getDate() - 7); break;
    case '1a': fromDate.setMonth(fromDate.getMonth() - 1); break;
    case '3a': fromDate.setMonth(fromDate.getMonth() - 3); break;
    case '6a': fromDate.setMonth(fromDate.getMonth() - 6); break;
    case 'ybb': fromDate = new Date(Date.UTC(toDate.getUTCFullYear(), 0, 1)); break;
    case '1y': fromDate.setFullYear(fromDate.getFullYear() - 1); break;
    case '3y': fromDate.setFullYear(fromDate.getFullYear() - 3); break;
    case '5y': fromDate.setFullYear(fromDate.getFullYear() - 5); break;
    default: return null; // 'tumu'
  }
  // Fonun ilk verisinden daha geriye gitmeyelim
  const ilkTarih = new Date(fundRawData[0].time);
  if (fromDate < ilkTarih) fromDate = ilkTarih;
  return { from: fromDate.toISOString().slice(0, 10), to: to };
}

function zamanAraligiUygula(anahtar){
  aktifZamanAraligi = anahtar;
  document.querySelectorAll('#chart-range-tabs .tab').forEach(b =>
    b.classList.toggle('active', b.dataset.range === anahtar));
  if (!priceChart || !fundRawData.length) return;
  if (anahtar === 'tumu'){
    priceChart.timeScale().fitContent();
    return;
  }
  const aralik = zamanAraligiHesapla(anahtar);
  if (aralik) priceChart.timeScale().setVisibleRange(aralik);
}

document.querySelectorAll('#chart-range-tabs .tab[data-range]').forEach(btn => {
  btn.addEventListener('click', () => zamanAraligiUygula(btn.dataset.range));
});

function renderLegend(){
  const legend = document.getElementById('chart-legend');
  if (activeCompares.length === 0){ legend.style.display = 'none'; return; }
  legend.style.display = 'flex';
  const fundItem = `<span class="item"><span class="swatch" style="background:${FUND_COLOR}"></span>${currentFundCode} (%)</span>`;
  const cmpItems = activeCompares.map(c =>
    `<span class="item"><span class="swatch" style="background:${c.color}"></span>${c.label} (%)
      <button class="legend-remove" data-type="${c.type}" data-key="${c.key}" title="Kaldır">×</button>
    </span>`
  ).join('');
  legend.innerHTML = fundItem + cmpItems;
  legend.querySelectorAll('.legend-remove').forEach(btn=>{
    btn.addEventListener('click', ()=> removeCompare(btn.dataset.type, btn.dataset.key));
  });
}

function toggleBenchmark(key, btn){
  const existingIdx = activeCompares.findIndex(c => c.type==='bench' && c.key===key);
  if (existingIdx >= 0){
    activeCompares.splice(existingIdx, 1);
    btn.classList.remove('active');
    drawChart();
    return;
  }
  const series = benchmarksData[key];
  if (!series || !series.length){
    showFundCompareError(`${BENCH_NAMES[key]} için veri yok.`);
    return;
  }
  if (activeCompares.length >= MAX_COMPARES){
    showFundCompareError(`En fazla ${MAX_COMPARES} varlık aynı anda karşılaştırılabilir.`);
    return;
  }
  activeCompares.push({type:'bench', key, label: BENCH_NAMES[key], color: BENCH_COLORS[key], rawTL: series, rawSeries: paraSerisi(series), series:null});
  btn.classList.add('active');
  drawChart();
}

function removeCompare(type, key){
  const idx = activeCompares.findIndex(c => c.type===type && c.key===key);
  if (idx < 0) return;
  activeCompares.splice(idx, 1);
  if (type === 'bench'){
    const btn = document.querySelector(`#chart-mode-tabs .tab[data-bench="${key}"]`);
    if (btn) btn.classList.remove('active');
  }
  drawChart();
}

document.querySelectorAll('#chart-mode-tabs .tab[data-bench]').forEach(btn=>{
  btn.addEventListener('click', ()=>{
    showFundCompareError('');
    toggleBenchmark(btn.dataset.bench, btn);
  });
});

document.getElementById('clear-compare-btn').addEventListener('click', ()=>{
  showFundCompareError('');
  document.getElementById('fund-compare-input').value = '';
  document.querySelectorAll('#chart-mode-tabs .tab[data-bench]').forEach(b=>b.classList.remove('active'));
  activeCompares = [];
  drawChart();
});

/* Başka bir fonla karşılaştırma (birden fazla eklenebilir) */
function runFundCompare(){
  const raw = document.getElementById('fund-compare-input').value.trim();
  showFundCompareError('');
  if (!raw) return;
  const match = listedeBul(fundIndex, raw);
  if (!match){
    showFundCompareError('Bu kodda bir fon bulunamadı. Listeden seçmeyi deneyin.');
    return;
  }
  if (match.kod === FUND_CODE){
    showFundCompareError('Bu zaten görüntülediğiniz fon.');
    return;
  }
  if (activeCompares.some(c => c.type==='fund' && c.key===match.kod)){
    showFundCompareError('Bu fon zaten karşılaştırmada.');
    return;
  }
  if (activeCompares.length >= MAX_COMPARES){
    showFundCompareError(`En fazla ${MAX_COMPARES} varlık aynı anda karşılaştırılabilir.`);
    return;
  }
  fetch(`${DATA_BASE}/${match.kod}.json`)
    .then(r => { if(!r.ok) throw new Error('fon verisi bulunamadı'); return r.json(); })
    .then(otherData => {
      const series = otherData.fiyat_grafigi || [];
      if (!series.length){ showFundCompareError('Bu fon için karşılaştırılacak veri yok.'); return; }
      activeCompares.push({type:'fund', key: match.kod, label: (match.byf && match.bist) || match.kod, color: nextFundColor(), rawTL: series, rawSeries: paraSerisi(series), series:null});
      document.getElementById('fund-compare-input').value = '';
      drawChart();
    })
    .catch(() => showFundCompareError('Fon verisi yüklenemedi, tekrar deneyin.'));
}
document.getElementById('fund-compare-btn').addEventListener('click', runFundCompare);
document.getElementById('fund-compare-input').addEventListener('keydown', e=>{
  if (e.key === 'Enter'){ e.preventDefault(); runFundCompare(); }
});


/* ---------- varlık dağılımı ---------- */
let allocChangeChart, allocHistory;
function renderAllocation(alloc){
  const latest = alloc.son_tarihli || {};
  if (!Object.keys(latest).length){
    // Dağılım verisi hiç yok (örn. TEFAS'ın dağılım yayınlamadığı FUS/USDTR)
    document.getElementById('alloc-empty').style.display = '';
    document.getElementById('alloc-latest-card').style.display = 'none';
    document.getElementById('alloc-change-card').style.display = 'none';
  }
  const labels = Object.keys(latest);
  const values = Object.values(latest);
  const yuzdeEtiket = v => (v < 0 ? '-%' + trNum(Math.abs(v), 2) : '%' + trNum(v, 2));
  new Chart(document.getElementById('alloc-latest-chart'), {
    type:'bar',
    data:{ labels, datasets:[{
      data: values,
      backgroundColor: labels.map((l,i)=> latest[l] < 0 ? renk('--red') : ALLOC_BAR_COLORS[i % ALLOC_BAR_COLORS.length]),
      borderRadius:4, barPercentage:0.7,
    }] },
    options:{
      indexAxis:'y',
      layout:{padding:{right:40}},
      plugins:{legend:{display:false}, tooltip:{callbacks:{label:c=>yuzdeEtiket(c.raw)}}},
      scales:{ x:{display:false, grid:{display:false}},
               y:{ticks:{color:renk('--ink'), font:{size:11}}, grid:{display:false}} }
    },
    plugins:[makeValueLabelPlugin(yuzdeEtiket)]
  });

  allocHistory = alloc.gecmis || {tarihler:[], seriler:{}};
  const canvas = document.getElementById('alloc-change-chart');
  allocChangeChart = new Chart(canvas, {
    type:'line',
    data:{ labels:[], datasets:[] },
    options:{
      interaction:{ mode:'index', intersect:false },
      plugins:{
        legend:{position:'bottom', labels:{color:renk('--ink'), boxWidth:12, font:{size:10}}},
        tooltip:{ mode:'index', intersect:false, callbacks:{ label:c=>`${c.dataset.label}: %${trNum(c.raw,2)}` } },
      },
      scales:{
        x:{ticks:{color:renk('--ink-dim'), maxTicksLimit:8}, grid:{color:renk('--satir')}},
        y:{stacked:true, min:0, max:100, ticks:{color:renk('--ink-dim'), callback:v=>'%'+v}, grid:{color:renk('--satir')}}
      },
      elements:{point:{radius:0, hitRadius:12, hoverRadius:4}}
    }
  });
  updateAllocChange("1Y");
}
const STACK_COLORS = ALLOC_BAR_COLORS;
function updateAllocChange(period){
  const months = PERIOD_MONTHS[period] || 12;
  let tarihler = allocHistory.tarihler || [];
  const seriler = allocHistory.seriler || {};

  // Son güncellenmemiş (tümü null) günleri sondan kırp
  let lastValidIdx = tarihler.length - 1;
  while (lastValidIdx >= 0 && Object.keys(seriler).every(k => seriler[k][lastValidIdx] == null)) {
    lastValidIdx--;
  }
  tarihler = tarihler.slice(0, lastValidIdx + 1);
  if (tarihler.length === 0){ allocChangeChart.data.labels=[]; allocChangeChart.data.datasets=[]; allocChangeChart.update(); return; }

  // Gösterilecek pencere (yaklaşık gün sayısı, aylık ~21 iş günü)
  const windowDays = Math.min(tarihler.length, Math.round(months * 21));
  const startIdx = tarihler.length - windowDays;
  const slicedDates = tarihler.slice(startIdx);

  // En büyük 6 kategoriyi seç (pencere içi ortalamaya göre), gerisini "Diğer (toplam)" olarak topla
  const cats = Object.keys(seriler);
  const avg = cats.map(c => {
    const vals = seriler[c].slice(startIdx).filter(v=>v!=null);
    return {c, a: vals.length ? vals.reduce((s,v)=>s+v,0)/vals.length : 0};
  }).sort((a,b)=>b.a-a.a);
  const topCats = avg.slice(0,6).map(x=>x.c);
  const restCats = avg.slice(6).map(x=>x.c);

  const datasets = topCats.map((c,i) => ({
    label:c,
    data: slicedDates.map((_,i2)=> seriler[c][startIdx+i2] ?? 0),
    backgroundColor: STACK_COLORS[i % STACK_COLORS.length],
    fill:true, tension:0.25,
  }));
  if (restCats.length){
    datasets.push({
      label:"Diğer",
      data: slicedDates.map((_,i2)=> restCats.reduce((s,c)=> s + (seriler[c][startIdx+i2] || 0), 0)),
      backgroundColor: STACK_COLORS[6],
      fill:true, tension:0.25,
    });
  }
  allocChangeChart.data.labels = slicedDates;
  allocChangeChart.data.datasets = datasets;
  allocChangeChart.update();
}

/* ---------- yatırımcı / değer / nakit akışı ---------- */
let investorsChart, totalValueChart, flowsData;
function renderFlows(akislar){
  flowsData = akislar;
  investorsChart = makeBar('investors-chart', v=>trInt(v));
  totalValueChart = makeBar('totalvalue-chart', v=>trNum(v/1e9,2));
  updateFlows("1Y");
}
function makeBar(canvasId, fmt){
  return new Chart(document.getElementById(canvasId), {
    type:'bar',
    data:{ labels:[], datasets:[{data:[], backgroundColor:renk('--blue'), borderRadius:4, barPercentage:0.6}] },
    options:{
      layout:{padding:{top:22}},
      plugins:{legend:{display:false}, tooltip:{callbacks:{label:c=>fmt(c.raw)}}},
      scales:{ x:{ticks:{color:renk('--ink-dim'), font:{size:11}}, grid:{display:false}},
               y:{display:false, grid:{display:false}} }
    },
    plugins:[makeValueLabelPlugin(fmt)]
  });
}
function gunEtiket(iso){
  const [, m, d] = iso.split('-');
  return `${parseInt(d,10)} ${AY_KISA[parseInt(m,10)-1]}`;
}

function updateFlows(period){
  const gunluk = flowsData.gunluk || {gunler:[], yatirimci_sayisi:[], toplam_deger:[], net_nakit_akisi:[]};

  if (period === '1H' || period === '1A'){
    // Haftalık = son 7 gün, Aylık = son 30 gün — gün gün
    const n = period === '1H' ? 7 : 30;
    const gunler = gunluk.gunler || [];
    const start = Math.max(0, gunler.length - n);
    const labels = gunler.slice(start).map(gunEtiket);

    investorsChart.data.labels = labels;
    investorsChart.data.datasets[0].data = (gunluk.yatirimci_sayisi||[]).slice(start);
    investorsChart.update();

    totalValueChart.data.labels = labels;
    totalValueChart.data.datasets[0].data = (gunluk.toplam_deger||[]).slice(start);
    totalValueChart.update();

    renderCashflowList((gunluk.net_nakit_akisi||[]).slice(start), labels);
    return;
  }

  // Diğer dönemler: aylık seri (mevcut davranış)
  const months = PERIOD_MONTHS[period] || 12;
  const aylar = flowsData.aylar || [];
  const n = Math.min(aylar.length, months);
  const start = aylar.length - n;
  const labels = aylar.slice(start);

  investorsChart.data.labels = labels;
  investorsChart.data.datasets[0].data = (flowsData.yatirimci_sayisi||[]).slice(start);
  investorsChart.update();

  totalValueChart.data.labels = labels;
  totalValueChart.data.datasets[0].data = (flowsData.toplam_deger||[]).slice(start);
  totalValueChart.update();

  renderCashflowList((flowsData.net_nakit_akisi||[]).slice(start), labels);
}

/* Nakit Giriş/Çıkış — chart yerine, her ayı satır satır gösteren,
   büyüklüğü yatay çubukla ifade eden bir liste (fon akışı tabloları
   yaygın olarak bu şekilde sunulur — okunması chart'tan daha kolay). */
function renderCashflowList(values, labels){
  const box = document.getElementById('cashflow-list');
  const maxAbs = Math.max(1, ...values.filter(v=>v!=null).map(v=>Math.abs(v)));
  box.innerHTML = '';
  labels.forEach((ay, i) => {
    const v = values[i];
    const row = document.createElement('div');
    row.className = 'flow-row';
    if (v == null){
      row.innerHTML = `<div class="ay">${ay}</div><div class="bar-track"><div class="mid-line"></div></div><div class="val">—</div>`;
      box.appendChild(row); return;
    }
    const pct = Math.min(50, Math.abs(v) / maxAbs * 50);
    const cls = v >= 0 ? 'pos' : 'neg';
    row.innerHTML = `
      <div class="ay">${ay}</div>
      <div class="bar-track">
        <div class="mid-line"></div>
        <div class="bar-fill ${cls}" style="width:${pct}%;"></div>
      </div>
      <div class="val ${cls}">${v>=0?'+':''}${trBigMoney(v)} TL</div>`;
    box.appendChild(row);
  });
}

/* ---------- fonlarca skoru: gauge + radar ---------- */
function renderScore(skor, skorGecmisi, isEmk){
  const el = id => document.getElementById(id);
  skor = skor || {};
  el('score-sub').textContent = `${FUND_CODE} — ${el('hdr-name').textContent}`;
  const score = skor.kategori_skoru;
  if (isEmk) el('gauge-lbl').textContent = 'Grup Skoru';
  if (score == null){
    el('score-grid').style.display = 'none';
    el('skor-detay-card').style.display = 'none';
    el('score-history-card').style.display = 'none';
    el('skor-yeni').hidden = false;
    el('skor-yeni').textContent = skor.durum === 'yeni'
      ? 'Bu fonun 12 aylık geçmişi henüz dolmadı. Kısa bir dönem yanıltıcı olabileceği için Kiyasso Skoru, fon 12 ayını doldurunca hesaplanacak.'
      : isEmk ? 'Bu fon için yeterli sayıda benzer fon (en az 6) olmadığından Kiyasso Skoru hesaplanmıyor.'
      : 'Bu fon için Kiyasso Skoru hesaplanmıyor. Yalnızca TEFAS\'ta alım satıma açık fonlar puanlanır.';
    return;
  }
  document.querySelectorAll('.skor-not').forEach(n => { n.hidden = false; });
  el('gauge-num').textContent = trNum(score, 1);
  el('rank-txt').innerHTML = `${isEmk ? 'Grubunda' : 'Kategorisinde'} ${skor.kategori_fon_sayisi} fon içinde<br><b>${skor.kategori_sirasi}. sırada</b>`;

  const olcutler = Object.keys(SKOR_OLCUT), yuzde = v => v == null ? '—' : (v < 0 ? '-' : '') + '%' + trNum(Math.abs(v), 2);
  el('skor-detay').innerHTML = '<tr><th>Ölçüt</th><th>Fonun değeri</th><th>Puan</th><th>Ağırlık</th></tr>' + olcutler.map(k => {
    const p = skor.alt_skorlar[k];
    return `<tr><td>${SKOR_OLCUT[k][1]}<span class="acik">${SKOR_OLCUT[k][2]}</span></td><td>${yuzde(skor.degerler[k])}</td>` +
      `<td style="font-weight:700;">${p == null ? '—' : trNum(p, 1)}</td><td>%${skor.agirliklar[k]}</td></tr>`;
  }).join('');
  const eksik = olcutler.some(k => skor.alt_skorlar[k] == null);
  el('skor-bilgi').innerHTML = `Puan, fonun ${isEmk ? `<b>${skor.grup}</b> grubundaki` : 'kendi kategorisindeki'} fonlar arasındaki yerini gösterir (100 en üst sıradır).` +
    (eksik ? ' “—” olan ölçütün verisi henüz yok; ağırlığı diğerlerine dağıtılır.' : '') +
    `<br>Puana girmeyen bilgiler (son 1 yıl): oynaklık ${yuzde(skor.bilgi.Oynaklik)}, Sharpe oranı ${trNum(skor.bilgi.Sharpe)}.` +
    '<br>Skor geçmiş performansı özetler; gelecekteki getiriyi garanti etmez ve yatırım tavsiyesi değildir.';

  new Chart(document.getElementById('score-gauge'), {
    type:'doughnut',
    data:{ datasets:[{ data:[score||0, 100-(score||0)], backgroundColor:[renk('--blue'), renk('--line')], borderWidth:0 }] },
    options:{ cutout:'78%', circumference:360, rotation:-90, plugins:{legend:{display:false}, tooltip:{enabled:false}} }
  });

  const alt = skor.alt_skorlar || {};
  const keys = olcutler.filter(k => alt[k] != null);
  new Chart(document.getElementById('score-radar'), {
    type:'radar',
    data:{
      labels: keys.map(k=>SKOR_OLCUT[k][0]),
      datasets:[{
        data: keys.map(k=>alt[k]),
        backgroundColor:renk('--blue')+'33', borderColor:renk('--blue'), borderWidth:2,
        pointBackgroundColor:renk('--blue'), pointBorderColor:renk('--card'),
        pointRadius:5, pointHoverRadius:7,
      }]
    },
    options:{
      plugins:{ legend:{display:false}, tooltip:{callbacks:{label:c=> c.label + ': ' + trNum(c.raw,1)}} },
      scales:{ r:{ min:0, max:100, angleLines:{color:renk('--line')}, grid:{color:renk('--line')},
                   pointLabels:{color:renk('--ink'), font:{size:11, weight:'600'}}, ticks:{display:false} } }
    }
  });

  // Skor Geçmişi — TEFAS'a kapalı fonlarda (puanlanmadıkları için) hiç veri
  // gelmez; bu durumda kartı hiç göstermiyoruz ("hata var" izlenimi vermesin).
  const historyCard = el('score-history-card');
  if (!skorGecmisi || !skorGecmisi.length){
    historyCard.style.display = 'none';
    return;
  }
  historyCard.style.display = '';
  new Chart(document.getElementById('score-history-chart'), {
    type:'line',
    data:{
      labels: skorGecmisi.map(p => p.time),
      datasets:[{
        data: skorGecmisi.map(p => p.value),
        borderColor:renk('--blue'), backgroundColor:renk('--blue')+'1f',
        fill:true, tension:0.15, pointRadius:0, pointHoverRadius:5, pointHoverBackgroundColor:renk('--blue'),
        pointHoverBorderColor:renk('--card'), pointHoverBorderWidth:2, borderWidth:2,
      }]
    },
    options:{
      maintainAspectRatio:false,
      interaction:{ mode:'index', intersect:false },
      plugins:{ legend:{display:false}, tooltip:{callbacks:{label:c=> 'Skor: ' + trNum(c.raw,1)}} },
      scales:{
        x:{ ticks:{color:renk('--ink-dim'), maxRotation:0, autoSkip:true, font:{size:10}}, grid:{display:false} },
        y:{ min:0, max:100, ticks:{color:renk('--ink-dim'), font:{size:10}}, grid:{color:renk('--satir')} }
      }
    }
  });
}

/* ---------- sekme kablolaması ---------- */
function wireTabs(){
  document.querySelectorAll('.tabs').forEach(group=>{
    group.querySelectorAll('.tab').forEach(btn=>{
      btn.addEventListener('click', ()=>{
        group.querySelectorAll('.tab').forEach(b=>b.classList.remove('active'));
        btn.classList.add('active');
        const period = btn.dataset.period;
        const g = group.dataset.group;
        if (g==='compare') updateCompare(period);
        if (g==='alloc-change') updateAllocChange(period);
        if (g==='flows') updateFlows(period);
      });
    });
  });
}
