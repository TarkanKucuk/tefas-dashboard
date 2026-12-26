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
// Fonlarca Skoru ölçütleri (hesap: scripts/puanlama.py). [radar etiketi, ad, açıklama]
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
function tierColor(v){ return v===null||v===undefined ? renk('--ink-dim') : v>=80 ? renk('--green') : v>=50 ? renk('--amber') : renk('--red'); }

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
])
  .then(async ([data, benchmarks, index, byfIndex, emkIndex]) => {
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
  document.getElementById('karsilastir-link').href = `karsilastirma.html?kodlar=${FUND_CODE}`;
  renderHeader(data);
  KART_TL = { getiriler: data.getiriler || {}, seri: data.fiyat_grafigi || [], baslik: isByf ? 'Borsa fiyatı grafiği' : 'Fiyat grafiği' };
  USD_KUR = ((benchmarks || {}).USD || []).filter(p => p.value > 0);
  renderReturns(data.getiriler || {});
  renderPriceChart(data.fiyat_grafigi || [], benchmarks || {}, gorunenKod, tumListe);
  renderMonthlyReturnsTable(data.fiyat_grafigi || []);
  paraSeciciKur();
  renderYorum(data.yorum);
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

/* ---------- Fonu tanıyalım: yorumu olan fonlarda görünür ---------- */
function renderYorum(y){
  if (!y) return;
  const yaz = (id, dizi, etiket) => document.getElementById(id).replaceChildren(...(dizi || []).map(t => {
    const e = document.createElement(etiket); e.textContent = t; return e;
  }));
  document.getElementById('tani-ozet').textContent = y.ozet;
  yaz('tani-strateji', y.strateji, 'p'); yaz('tani-iyi', y.iyi, 'li'); yaz('tani-zor', y.zor, 'li');
  document.getElementById('tani-kime').textContent = y.kime;
  document.getElementById('tani-not').textContent = `${trDate(y.tarih)} tarihinde yazıldı. Dayanak: ${y.kaynak}, TEFAS varlık dağılımı ve fiyat geçmişi. ` +
    'Genel bilgi amaçlıdır, kişiye özel yatırım tavsiyesi değildir. Geçmişte görülen davranış gelecekte tekrarlanmayabilir.';
  document.getElementById('tani').hidden = false;
}

/* ---------- BYF kartı: yatırım fonu kartından farkları ---------- */
function byfDuzeni(d){
  document.getElementById('tab-skor').style.display = 'none';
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
  return [ad, yazi && `<button type="button" id="skor-git" title="Skorun ayrıntısını göster" style="color:${tierColor(s.kategori_skoru)}">${yazi}</button>`];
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
    skorSatiri(d, emk ? 'Fonlarca Skoru (grubunda)' : 'Fonlarca Skoru'),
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
    ]),
    ['Alış valörü', null, 'stat-valor-alis'],
    ['Satış valörü', null, 'stat-valor-satis'],
    [`${yer} işlem saatleri`, null, 'stat-islem-saati'],
    ['Veri tarihi', trDate(d.veri_tarihi)],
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
    const ara = 'kap.html?u=' + encodeURIComponent(url);
    document.querySelectorAll('.kap-rapor').forEach(a => { a.href = ara; a.hidden = false; });
  }).catch(() => {});
}

/* ---------- TL / USD seçici ----------
   USD karşılığı: her günün fiyatı o günün (yoksa önceki en yakın günün) TCMB döviz alış kuruna bölünür.
   Kur verisinin başladığı günden önceki fiyatlar USD görünümünde yer almaz. */
let PARA = 'TL', KART_TL = null, USD_KUR = [];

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
function donemGetirisi(pts, ay, gun){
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
  if (!geri || !geri.value) return null;
  return Math.round((son.value / geri.value - 1) * 10000) / 100;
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
  if (!USD_KUR.length || !KART_TL.seri.length){ kutu.style.display = 'none'; return; }
  kutu.querySelectorAll('button').forEach(b => b.addEventListener('click', () => paraDegistir(b.dataset.para)));
}

function paraDegistir(para){
  if (para === PARA) return;
  PARA = para;
  document.querySelectorAll('#para-secici button').forEach(b => b.classList.toggle('active', b.dataset.para === para));
  const usd = para === 'USD';
  const seri = paraSerisi(KART_TL.seri);
  renderReturns(usd ? getirilerHesapla(seri) : KART_TL.getiriler);
  renderMonthlyReturnsTable(seri);
  document.getElementById('price-chart-title').textContent = KART_TL.baslik + (usd ? ' (USD)' : '');
  document.getElementById('aylik-baslik').textContent = 'Aylık getiriler' + (usd ? ' (USD)' : '');
  document.getElementById('para-not').textContent = usd
    ? `USD karşılığı: fon fiyatı, aynı günün TCMB döviz alış kuruna bölünür (kur verisi ${trDate(USD_KUR[0].time)} tarihinden itibaren).`
    : '';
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

function renderMonthlyReturnsTable(series){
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

  const thead = `<tr><th>Yıl</th>${AY_KISA.map(a=>`<th>${a}</th>`).join('')}<th>Toplam</th></tr>`;
  const rows = years.map(year => {
    const cells = AY_KISA.map((_, i) => {
      const v = ayGetirisi(year, i+1);
      if (v == null) return `<td>-</td>`;
      return `<td class="${v>=0?'pos':'neg'}">${trNum(v,2)}</td>`;
    }).join('');
    const total = yearTotal(year);
    const totalCell = total == null
      ? `<td class="toplam">-</td>`
      : `<td class="toplam ${total>=0?'pos':'neg'}" style="background:transparent;">${trPct(total,2)}</td>`;
    return `<tr><td class="yil">${year}</td>${cells}${totalCell}</tr>`;
  }).join('');

  table.innerHTML = thead + rows;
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
      ? 'Bu fonun 12 aylık geçmişi henüz dolmadı. Kısa bir dönem yanıltıcı olabileceği için Fonlarca Skoru, fon 12 ayını doldurunca hesaplanacak.'
      : isEmk ? 'Bu fon için yeterli sayıda benzer fon (en az 6) olmadığından Fonlarca Skoru hesaplanmıyor.'
      : 'Bu fon için Fonlarca Skoru hesaplanmıyor. Yalnızca TEFAS\'ta alım satıma açık fonlar puanlanır.';
    return;
  }
  el('gauge-num').textContent = trNum(score, 1);
  el('rank-txt').innerHTML = `${isEmk ? 'Grubunda' : 'Kategorisinde'} ${skor.kategori_fon_sayisi} fon içinde<br><b>${skor.kategori_sirasi}. sırada</b>`;

  const olcutler = Object.keys(SKOR_OLCUT), yuzde = v => v == null ? '—' : (v < 0 ? '-' : '') + '%' + trNum(Math.abs(v), 2);
  el('skor-detay').innerHTML = '<tr><th>Ölçüt</th><th>Fonun değeri</th><th>Puan</th><th>Ağırlık</th></tr>' + olcutler.map(k => {
    const p = skor.alt_skorlar[k];
    return `<tr><td>${SKOR_OLCUT[k][1]}<span class="acik">${SKOR_OLCUT[k][2]}</span></td><td>${yuzde(skor.degerler[k])}</td>` +
      `<td style="color:${tierColor(p)};font-weight:700;">${p == null ? '—' : trNum(p, 1)}</td><td>%${skor.agirliklar[k]}</td></tr>`;
  }).join('');
  const eksik = olcutler.some(k => skor.alt_skorlar[k] == null);
  el('skor-bilgi').innerHTML = `Puan, fonun ${isEmk ? `<b>${skor.grup}</b> grubundaki` : 'kendi kategorisindeki'} fonlar arasındaki yerini gösterir (100 = en iyi).` +
    (eksik ? ' “—” olan ölçütün verisi henüz yok; ağırlığı diğerlerine dağıtılır.' : '') +
    `<br>Puana girmeyen bilgiler (son 1 yıl): oynaklık ${yuzde(skor.bilgi.Oynaklik)}, Sharpe oranı ${trNum(skor.bilgi.Sharpe)}.` +
    '<br>Skor geçmiş performansı özetler; gelecekteki getiriyi garanti etmez ve yatırım tavsiyesi değildir.';

  new Chart(document.getElementById('score-gauge'), {
    type:'doughnut',
    data:{ datasets:[{ data:[score||0, 100-(score||0)], backgroundColor:[tierColor(score), renk('--line')], borderWidth:0 }] },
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
        pointBackgroundColor: keys.map(k=>tierColor(alt[k])), pointBorderColor:renk('--card'),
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
