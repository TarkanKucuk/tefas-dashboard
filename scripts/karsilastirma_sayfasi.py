"""Fon Karşılaştırma sayfası (docs/karsilastirma.html) için HTML/JS üretimi.

Sayfa kendi verisini tarayıcıda, fon kartlarının kullandığı JSON dosyalarından okur
(docs/data/fon-kartlari/*.json, docs/data/valor.json); burada hesap yapılmaz. score_funds.py
import döngüsü olmasın diye page_shell / page_header fonksiyonları parametre olarak verilir.
Seçilen fonlar adreste durur: karsilastirma.html?kodlar=TTE,BGP,AAJ"""

from __future__ import annotations

import json

SAYFA_STIL = """
.ks-secim { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:12px; }
.ks-yuva { position:relative; background:var(--panel); border:1px solid var(--line); border-top:3px solid var(--renk);
           border-radius:10px; padding:12px 14px; min-height:104px; }
.ks-yuva .ust { display:flex; align-items:center; gap:8px; }
.ks-yuva .kod { font-size:19px; font-weight:800; color:var(--ink); text-decoration:none; }
.ks-yuva .kod:hover { text-decoration:underline; }
.ks-yuva .tur { font-size:11px; font-weight:600; color:var(--ink-dim); border:1px solid var(--line); border-radius:20px; padding:2px 9px; }
.ks-yuva .sil { margin-left:auto; background:transparent; border:0; color:var(--ink-dim); font-size:22px; line-height:1; cursor:pointer; padding:4px 6px; }
.ks-yuva .sil:hover { color:var(--red); }
.ks-yuva .ad { font-size:12.5px; line-height:1.4; color:var(--ink-dim); margin-top:6px; }
.ks-yuva label { display:block; font-size:12px; color:var(--ink-dim); margin-bottom:7px; }
.ks-yuva input { width:100%; background:var(--card); border:1px solid var(--line); color:var(--ink); border-radius:8px; padding:10px 12px; font-size:14px; }
.ks-yuva input::placeholder { color:var(--ink-dim); }
.ks-liste { position:absolute; left:0; right:0; top:100%; margin-top:4px; z-index:30; max-height:300px; overflow-y:auto; background:#1c1e26;
            border:1px solid var(--line); border-radius:10px; box-shadow:0 8px 24px rgba(0,0,0,.45); }
.ks-liste button { display:block; width:100%; text-align:left; background:transparent; border:0; border-bottom:1px solid var(--line);
                   color:var(--ink); padding:9px 12px; font-size:13px; cursor:pointer; font-family:inherit; }
.ks-liste button:hover, .ks-liste button.sec { background:rgba(74,127,224,.25); }
.ks-liste small { display:block; color:var(--ink-dim); font-size:11.5px; margin-top:2px; line-height:1.35; }
.ks-liste .yok { padding:11px 12px; color:var(--ink-dim); font-size:13px; }
.ks-mesaj { color:#e8c26a; font-size:13px; margin-top:10px; }
.ks-mesaj:empty { display:none; }
.ks-ornek { display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin-top:14px; font-size:13px; color:var(--ink-dim); }
.ks-ornek button, .ks-btn { background:var(--panel); border:1px solid var(--line); color:var(--ink-dim); border-radius:8px; padding:7px 13px;
                            font-size:12.5px; font-weight:600; cursor:pointer; font-family:inherit; white-space:nowrap; }
.ks-ornek button { color:var(--ink); }
.ks-btn.active { background:var(--blue); border-color:var(--blue); color:#fff; }
.ks-uyari { background:rgba(224,170,60,.12); border:1px solid rgba(224,170,60,.45); color:#e8c26a; border-radius:10px; padding:11px 14px;
            font-size:13px; line-height:1.5; margin-bottom:18px; }
.ks h2 { margin:0 0 4px; color:var(--teal-bright); font-size:18px; }
.ks .alt { color:var(--ink-dim); font-size:12.5px; line-height:1.5; margin-bottom:12px; }
.ks-arac { display:flex; flex-wrap:wrap; gap:6px; margin-bottom:12px; align-items:center; }
.ks-arac .bosluk { flex:1; }
.ks-arac .et { font-size:12px; color:var(--ink-dim); margin-right:2px; }
.ks-buyume { display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:10px; margin-bottom:12px; }
.ks-buyume > div { background:var(--panel); border-left:3px solid var(--renk); border-radius:8px; padding:9px 12px; }
.ks-buyume .k { font-size:12px; color:var(--ink-dim); }
.ks-buyume .v { font-size:18px; font-weight:700; margin-top:2px; }
.ks-buyume .p { font-size:12px; }
#ks-grafik { height:340px; }
.ks-tablo { width:100%; border-collapse:collapse; font-size:13.5px; table-layout:fixed; }
.ks-tablo th { text-align:right; padding:8px 10px; border-bottom:1px solid var(--line); font-size:14px; font-weight:800; }
.ks-tablo th:first-child { width:34%; }
.ks-tablo th i { display:inline-block; width:9px; height:9px; border-radius:50%; background:var(--renk); margin-right:6px; }
.ks-tablo td { text-align:right; padding:9px 10px; border-bottom:1px solid #1c1e26; overflow-wrap:anywhere; }
.ks-tablo td:first-child { text-align:left; color:var(--ink-dim); }
.ks-tablo td:first-child small { display:block; font-size:11.5px; opacity:.8; line-height:1.35; margin-top:2px; }
.ks-tablo .iyi { display:inline-block; background:rgba(63,182,171,.2); box-shadow:0 0 0 1px rgba(63,182,171,.55); border-radius:6px; padding:2px 7px; margin:-2px -7px -2px 0; font-weight:700; }
.ks-bar { margin-bottom:12px; }
.ks-bar .b { font-size:12.5px; font-weight:700; margin-bottom:4px; }
.ks-bar .s { display:flex; height:22px; border-radius:6px; overflow:hidden; background:var(--panel); }
.ks-bar .s span { min-width:0; border-right:1px solid var(--card); }
.ks-nokta { display:inline-block; width:10px; height:10px; border-radius:3px; margin-right:7px; }
.ks-cift { display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:12px; }
.ks-cift > div { background:var(--panel); border:1px solid var(--line); border-radius:10px; padding:13px 15px; }
.ks-cift .c { font-size:13px; font-weight:700; margin-bottom:9px; }
.ks-cift .r { display:flex; justify-content:space-between; gap:10px; font-size:13px; padding:3px 0; color:var(--ink-dim); }
.ks-cift .r b { color:var(--ink); text-align:right; }
.ks-dip { color:var(--ink-dim); font-size:12.5px; line-height:1.6; }
[hidden] { display:none !important; }
@media (max-width:760px) {
    .ks-secim { grid-template-columns:minmax(0,1fr); }
    .ks-yuva { min-height:0; }
    .ks-yuva input { font-size:16px; }
    #ks-grafik { height:270px; }
    .ks-arac .bosluk { display:none; }
    .ks-tablo, .ks-tablo tbody { display:block; }
    .ks-tablo tr { display:grid; grid-template-columns:repeat(var(--n),minmax(0,1fr)); border-bottom:1px solid #1c1e26; padding:7px 0; }
    .ks-tablo th, .ks-tablo td { border:0; text-align:center; padding:3px 4px; }
    .ks-tablo th:first-child { display:none; }
    .ks-tablo td:first-child { grid-column:1/-1; text-align:center; font-size:12px; }
    .ks-tablo .iyi { margin:-2px 0; }
}
"""

SAYFA_GOVDE = """
<div class="ks">
<div class="card">
    <h2>Fonları seçin</h2>
    <div class="alt">En fazla 3 fon. Yatırım fonu, borsa yatırım fonu (BYF) ve emeklilik fonu birlikte karşılaştırılabilir.</div>
    <div class="ks-secim" id="ks-secim"></div>
    <div class="ks-mesaj" id="ks-mesaj" role="status"></div>
    <div class="ks-ornek" id="ks-ornek" hidden></div>
</div>

<div id="ks-sonuc" hidden>
    <div class="ks-uyari" id="ks-uyari" hidden></div>

    <div class="card">
        <h2 id="ks-grafik-baslik"></h2>
        <div class="alt" id="ks-grafik-alt"></div>
        <div class="ks-arac" id="ks-donem">
            <button class="ks-btn" data-ay="1">1 Ay</button><button class="ks-btn" data-ay="3">3 Ay</button>
            <button class="ks-btn" data-ay="6">6 Ay</button><button class="ks-btn" data-ay="yb">Yılbaşı</button>
            <button class="ks-btn active" data-ay="12">1 Yıl</button><button class="ks-btn" data-ay="36">3 Yıl</button>
            <button class="ks-btn" data-ay="60">5 Yıl</button>
            <span class="bosluk"></span>
            <span id="ks-para"><span class="et">Para birimi:</span>
            <button class="ks-btn active" data-para="TL">TL</button> <button class="ks-btn" data-para="USD">USD</button></span>
        </div>
        <div class="ks-buyume" id="ks-buyume"></div>
        <div id="ks-grafik"></div>
        <div class="ks-arac" id="ks-olcut" style="margin:12px 0 0;"><span class="et">Grafiğe ekle:</span></div>
    </div>

    <div class="card"><h2 id="ks-getiri-baslik">Getiriler</h2>
        <div class="alt">Çerçeveli değer, o satırdaki en iyi sonuçtur.</div>
        <table class="ks-tablo" id="ks-getiri"></table></div>

    <div class="card"><h2>Risk — son 1 yıl</h2>
        <div class="alt">TL fiyatlarla hesaplanır. Geçmişi yaklaşık 10 aydan kısa olan fonlarda gösterilmez.</div>
        <table class="ks-tablo" id="ks-risk"></table></div>

    <div class="card"><h2>Maliyet ve alım satım</h2>
        <div class="alt">“—” olan bilgiler TEFAS’ta yayınlanmıyor ya da henüz alınmadı. İşlemden önce güncel koşulları aracı kurumunuzdan kontrol edin.</div>
        <table class="ks-tablo" id="ks-maliyet"></table></div>

    <div class="card"><h2>Büyüklük ve yatırımcı ilgisi</h2>
        <div class="alt">Para girişi, tedavüldeki pay sayısındaki değişimden bulunan bir tahmindir.</div>
        <table class="ks-tablo" id="ks-buyukluk"></table></div>

    <div class="card"><h2>Varlık dağılımı</h2>
        <div class="alt">Fonların son açıklanan dağılımı (%).</div>
        <div id="ks-barlar"></div>
        <table class="ks-tablo" id="ks-dagilim"></table></div>

    <div class="card" id="ks-benzerlik-kart"><h2>Fonlar birbirine ne kadar benziyor?</h2>
        <div class="alt">Çok benzeyen iki fonu birlikte tutmak riski az dağıtır. Birlikte hareket, son 1 yılın haftalık getirilerinden hesaplanır.</div>
        <div class="ks-cift" id="ks-benzerlik"></div></div>

    <div class="card ks-dip">
        <b>Nasıl okunur?</b><br>
        • <b>Dalgalanma:</b> günlük getirilerin yıllık oynaklığı. Yüksekse fonun fiyatı daha sert iner çıkar.<br>
        • <b>En büyük düşüş:</b> fiyatın gördüğü bir tepeden sonraki en derin kayıp.<br>
        • <b>Sharpe oranı:</b> TLREF (gecelik faiz) üzerindeki getirinin dalgalanmaya oranı. Yüksek olması, alınan riske göre daha iyi getiri demektir;
        eksi olması fonun TLREF'in altında kaldığını gösterir.<br>
        • <b>Birlikte hareket (korelasyon):</b> 1'e yakınsa fonlar aynı yönde hareket eder, 0'a yakınsa ilişkileri zayıftır, eksi ise ters yönde hareket ederler.<br>
        • <b>Dağılım benzerliği:</b> varlık sınıflarının ortak yüzdesi. Aynı hisseleri tuttukları anlamına gelmez.<br>
        • BYF getirileri borsa fiyatından, diğer fonlarınki açıklanan pay fiyatından hesaplanır.<br>
    • Grafikteki yüzdeler, fiyat yuvarlaması nedeniyle tablodan 0,01 puan kadar farklı olabilir.<br>
        • Geçmiş getiri gelecekteki getirinin göstergesi değildir. Bu sayfa yatırım tavsiyesi değildir. Veriler TEFAS'tan alınır.
    </div>
</div>
</div>
"""

SAYFA_JS = r"""
(function () {
const VERI = 'data/fon-kartlari/';
const EN_FAZLA = 3, ANAPARA = 100000;
const RENK = ['#4a7fe0', '#f2b134', '#e05ac0'];
const OLCUT = { BIST100: ['BIST 100', '#8fa3b8'], TLREF: ['TLREF', '#4fb8a0'], Altin: ['Gram Altın', '#c9a35b'], USD: ['USD', '#a58ad1'] };
const VARLIK_RENK = ['#5b9bd5', '#f2b134', '#79c26a', '#a58ad1', '#e0806b', '#4fb8a0', '#e05ac0', '#9b8cff', '#5dd5d0', '#ff8c42', '#8d99ae', '#c9a35b'];
const ORNEK = [['Altın: yatırım fonu / BYF / emeklilik', __ORNEK__]];
const $ = id => document.getElementById(id);
const kacir = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const yokMu = v => v == null || Number.isNaN(v);

let liste = [], olcutler = {}, valor = {};
let secili = [];                       // [{kod, veri, renk}]
let para = 'TL', donem = '12', ekOlcut = new Set();
let grafik = null;

/* ---------- biçim ---------- */
const sayi = (v, h = 2) => v.toLocaleString('tr-TR', { minimumFractionDigits: h, maximumFractionDigits: h });
const yuzde = v => (v < 0 ? '-%' : '%') + sayi(Math.abs(v));
const oran = v => '%' + v.toLocaleString('tr-TR', { maximumFractionDigits: 3 });
const tarih = iso => iso ? iso.split('-').reverse().join('.') : '—';
function buyukPara(v) {
    const a = Math.abs(v), i = v < 0 ? '-' : '';
    return i + (a >= 1e9 ? sayi(a / 1e9) + ' Mlr' : a >= 1e6 ? sayi(a / 1e6) + ' Mn' : sayi(a, 0)) + ' TL';
}
const etiket = v => v.tur === 'BYF' ? (v.bist_kodu || v.fon_kodu) : v.fon_kodu;
const turAdi = v => v.tur === 'BYF' ? 'BYF' : v.tur === 'EMK' ? 'Emeklilik' : 'Yatırım Fonu';

/* ---------- seri hesapları ---------- */
// Her günün fiyatı o günün (yoksa önceki en yakın günün) TCMB döviz alış kuruna bölünür — fon kartıyla aynı kural
function usdSerisi(seri) {
    const kur = olcutler.USD || [], out = [];
    let j = -1;
    for (const p of seri) {
        while (j + 1 < kur.length && kur[j + 1].time <= p.time) j++;
        if (j >= 0) out.push({ time: p.time, value: p.value / kur[j].value });
    }
    return out;
}
const temiz = seri => (seri || []).filter(p => p.value > 0);
const paraSerisi = seri => para === 'USD' ? usdSerisi(temiz(seri)) : temiz(seri);
function oncekiNokta(pts, gun) {       // gun ya da öncesindeki son kayıt
    let a = 0, b = pts.length - 1, r = null;
    while (a <= b) { const m = (a + b) >> 1; if (pts[m].time <= gun) { r = pts[m]; a = m + 1; } else b = m - 1; }
    return r;
}
function ayGeri(iso, ay) {
    const [y, m, g] = iso.split('-').map(Number);
    const son = new Date(Date.UTC(y, m - ay, 0)).getUTCDate();
    return new Date(Date.UTC(y, m - 1 - ay, Math.min(g, son))).toISOString().slice(0, 10);
}
const gunFarki = (a, b) => (new Date(b) - new Date(a)) / 864e5;
// export_fon_kartlari.py'deki period_return ile aynı kural
function donemGetirisi(pts, ay) {
    if (pts.length < 2) return null;
    const son = pts[pts.length - 1];
    const bas = ay === 'yb' ? yilBasi(pts, son.time.slice(0, 4)) : oncekiNokta(pts, ayGeri(son.time, ay));
    return bas ? (son.value / bas.value - 1) * 100 : null;
}
function yilBasi(pts, yil) {           // yılın ilk kaydı; fon yıl içinde başladıysa yok
    if (gunFarki(pts[0].time, yil + '-01-01') < -10) return null;
    return pts.find(p => p.time >= yil + '-01-01') || null;
}
function yilGetirisi(pts, yil) {
    if (pts.length < 2) return null;
    const bas = yilBasi(pts, String(yil)), son = oncekiNokta(pts, yil + '-12-31');
    return bas && son && son.time > bas.time ? (son.value / bas.value - 1) * 100 : null;
}
// score_funds.py'deki StdDev_1Y / Sharpe_1Y ile aynı formül (365 gün, 252 iş günü, risksiz oran = TLREF)
function riskHesapla(seri) {
    const pts = temiz(seri);
    if (pts.length < 100) return {};
    const son = pts[pts.length - 1].time;
    if (gunFarki(pts[0].time, son) < 300) return {};
    const w = pts.filter(p => gunFarki(p.time, son) <= 365);
    const g = w.slice(1).map((p, i) => p.value / w[i].value - 1);
    if (g.length < 100) return {};
    const ort = g.reduce((a, b) => a + b, 0) / g.length;
    const oynak = Math.sqrt(g.reduce((s, x) => s + (x - ort) ** 2, 0) / (g.length - 1)) * Math.sqrt(252);
    const tl = olcutler.TLREF || [], t1 = oncekiNokta(tl, son), t0 = oncekiNokta(tl, ayGeri(son, 12));
    const faiz = t0 && t1 ? (t1.value / t0.value - 1) * 100 : null;
    let tepe = 0, dusus = 0;
    w.forEach(p => { tepe = Math.max(tepe, p.value); dusus = Math.min(dusus, p.value / tepe - 1); });
    // Son 12 tam ay: ayın ilk kaydından sonraki ayın ilk kaydına (fon kartındaki Aylık Getiriler kuralı)
    const ilk = {};
    pts.forEach(p => { const k = p.time.slice(0, 7); if (!ilk[k]) ilk[k] = p.value; });
    const ay = Object.keys(ilk).sort().slice(-13), aylik = ay.slice(1).map((k, i) => (ilk[k] / ilk[ay[i]] - 1) * 100);
    const tam = aylik.length === 12;
    return {
        oynaklik: oynak * 100, dusus: dusus * 100,
        sharpe: oynak > 0 && faiz != null ? ((1 + ort) ** 252 - 1 - faiz / 100) / oynak : null,
        enKotu: tam ? Math.min(...aylik) : null, enIyi: tam ? Math.max(...aylik) : null,
        artida: tam ? aylik.filter(x => x > 0).length : null,
    };
}
// Haftalık getiri: BYF (borsa kapanışı) ile diğer fonların fiyat tarihi arasındaki 1 günlük kaymanın etkisini azaltır
function haftalik(seri) {
    const h = {};
    temiz(seri).forEach(p => { h[Math.floor((new Date(p.time) / 864e5 + 3) / 7)] = p.value; });
    return h;
}
function korelasyon(a, b) {
    const x = haftalik(a), y = haftalik(b);
    const ort = Object.keys(x).filter(k => k in y).map(Number).sort((p, q) => p - q).slice(-53);
    if (ort.length < 27) return null;
    const gx = [], gy = [];
    for (let i = 1; i < ort.length; i++) { gx.push(x[ort[i]] / x[ort[i - 1]] - 1); gy.push(y[ort[i]] / y[ort[i - 1]] - 1); }
    const m = d => d.reduce((s, v) => s + v, 0) / d.length, mx = m(gx), my = m(gy);
    let xy = 0, xx = 0, yy = 0;
    gx.forEach((v, i) => { xy += (v - mx) * (gy[i] - my); xx += (v - mx) ** 2; yy += (gy[i] - my) ** 2; });
    return xx && yy ? xy / Math.sqrt(xx * yy) : null;
}

/* ---------- fon seçimi ---------- */
const sade = s => (s || '').toLocaleLowerCase('tr').replace(/[çğıöşüâî]/g, c => ({ 'ç': 'c', 'ğ': 'g', 'ı': 'i', 'ö': 'o', 'ş': 's', 'ü': 'u', 'â': 'a', 'î': 'i' }[c]));
function ara(metin) {
    const q = sade(metin).trim(), soz = q.split(/\s+/).filter(Boolean);
    if (!q) return [];
    const puan = f => f.k.some(k => k === q) ? 0 : f.k.some(k => k.startsWith(q)) ? 1 : 2;
    return liste.filter(f => !secili.some(s => s.kod === f.kod) && soz.every(s => f.metin.includes(s)))
        .map(f => [puan(f), f]).sort((a, b) => a[0] - b[0]).slice(0, 40).map(x => x[1]);
}
function kodBul(kod) {
    const k = kod.trim().toUpperCase();
    return liste.find(f => f.kod === k) || liste.find(f => f.bist === k);
}
const mesaj = t => { $('ks-mesaj').textContent = t || ''; };

async function ekle(kodlar) {
    mesaj('');
    const hata = [];
    const yeni = [...new Set(kodlar.map(k => { const f = kodBul(k); if (!f) hata.push(k); return f && f.kod; }).filter(Boolean))]
        .filter(k => !secili.some(s => s.kod === k));
    const veriler = await Promise.all(yeni.map(k => fetch(VERI + k + '.json').then(r => r.ok ? r.json() : null).catch(() => null)));
    veriler.forEach((v, i) => {
        if (!v || temiz(v.fiyat_grafigi).length < 2) { hata.push(yeni[i]); return; }
        if (secili.length >= EN_FAZLA || secili.some(s => s.kod === yeni[i])) return;
        secili.push({ kod: yeni[i], veri: v, renk: RENK.find(r => !secili.some(s => s.renk === r)) });
    });
    if (hata.length) mesaj('Bu fonun verisi bulunamadı: ' + hata.join(', '));
    yenile();
}
function cikar(kod) { secili = secili.filter(s => s.kod !== kod); mesaj(''); yenile(); }

function secimCiz() {
    const kutu = $('ks-secim');
    kutu.innerHTML = secili.map(s => `<div class="ks-yuva" style="--renk:${s.renk}">
        <div class="ust"><a class="kod" href="fon-karti.html?kod=${s.kod}" title="Fon kartını aç">${kacir(etiket(s.veri))}</a>
        <span class="tur">${turAdi(s.veri)}</span><button class="sil" data-kod="${s.kod}" aria-label="${kacir(etiket(s.veri))} fonunu çıkar">×</button></div>
        <div class="ad">${kacir(s.veri.fon_adi)}</div></div>`).join('');
    kutu.querySelectorAll('.sil').forEach(b => b.onclick = () => cikar(b.dataset.kod));
    if (secili.length < EN_FAZLA) {
        const y = document.createElement('div');
        y.className = 'ks-yuva';
        y.style.setProperty('--renk', 'var(--line)');
        y.innerHTML = `<label for="ks-ara">${secili.length + 1}. fon${secili.length === 2 ? ' (isteğe bağlı)' : ''}</label>
            <input id="ks-ara" type="text" autocomplete="off" placeholder="Fon kodu veya adı yazın…"><div class="ks-liste" hidden></div>`;
        kutu.appendChild(y);
        aramaKur(y.querySelector('input'), y.querySelector('.ks-liste'));
    }
    $('ks-ornek').hidden = secili.length > 0;
}
function aramaKur(girdi, kutu) {
    let sonuc = [], sec = 0;
    const isaretle = () => kutu.querySelectorAll('button').forEach((b, i) => {
        b.classList.toggle('sec', i === sec);
        if (i === sec) b.scrollIntoView({ block: 'nearest' });
    });
    function ciz() {
        sonuc = ara(girdi.value); sec = 0;
        kutu.hidden = !girdi.value.trim();
        kutu.innerHTML = sonuc.length ? sonuc.map(f => `<button type="button" data-kod="${f.kod}"><b>${kacir(f.bist || f.kod)}</b> · ${f.tur}${f.acik === false ? ' · işleme kapalı' : ''}<small>${kacir(f.ad)}</small></button>`).join('')
            : '<div class="yok">Eşleşen fon yok.</div>';
        isaretle();
    }
    girdi.oninput = ciz;
    girdi.onfocus = () => { if (girdi.value.trim()) ciz(); };
    girdi.onblur = () => setTimeout(() => { kutu.hidden = true; }, 200);
    kutu.onpointerdown = e => { if (e.pointerType === 'mouse') e.preventDefault(); };   // tıklarken girdi odağı kaybolmasın
    kutu.onclick = e => { const b = e.target.closest('button'); if (b) ekle([b.dataset.kod]); };
    girdi.onkeydown = e => {
        if (e.key === 'ArrowDown' && sonuc.length) { sec = Math.min(sec + 1, sonuc.length - 1); isaretle(); e.preventDefault(); }
        else if (e.key === 'ArrowUp' && sonuc.length) { sec = Math.max(sec - 1, 0); isaretle(); e.preventDefault(); }
        else if (e.key === 'Enter' && sonuc.length) { e.preventDefault(); ekle([sonuc[sec].kod]); }
        else if (e.key === 'Escape') kutu.hidden = true;
    };
}

/* ---------- tablolar ----------
   satır: {ad, not, deger:[...], yaz: v=>metin, iyi:'yuksek'|'dusuk'|null, isaret: true ise artı/eksi renklendirilir} */
function tablo(id, satirlar, bas = '') {
    const el = $(id);
    el.style.setProperty('--n', secili.length);
    el.innerHTML = `<tr><th>${bas}</th>${secili.map(s => `<th style="--renk:${s.renk}"><i></i>${kacir(etiket(s.veri))}</th>`).join('')}</tr>` +
        satirlar.filter(r => r.deger.some(v => !yokMu(v))).map(r => {
            const dolu = r.deger.filter(v => !yokMu(v));
            const enIyi = !r.iyi || dolu.length < 2 ? null : r.iyi === 'yuksek' ? Math.max(...dolu) : Math.min(...dolu);
            const metinler = r.deger.map(v => yokMu(v) ? '—' : r.yaz ? r.yaz(v) : kacir(v));
            // Ekranda aynı görünen değerlerden biri öne çıkarılmaz
            const enIyiMetin = enIyi == null ? null : r.yaz(enIyi);
            const tek = metinler.filter(m => m === enIyiMetin).length === 1;
            return `<tr><td>${r.ad}${r.not ? `<small>${r.not}</small>` : ''}</td>` + r.deger.map((v, i) => {
                const cls = r.isaret && !yokMu(v) ? (v >= 0 ? 'pos' : 'neg') : '';
                return `<td class="${cls}">${tek && metinler[i] === enIyiMetin ? `<span class="iyi">${metinler[i]}</span>` : metinler[i]}</td>`;
            }).join('') + '</tr>';
        }).join('');
}
const topla = (d, n) => { const x = (d || []).slice(-n).filter(v => !yokMu(v)); return x.length ? x.reduce((a, b) => a + b, 0) : null; };

function tablolarCiz() {
    const V = secili.map(s => s.veri), al = f => V.map(f);
    const seri = V.map(v => paraSerisi(v.fiyat_grafigi));
    const getiri = (ad, f) => ({ ad, deger: seri.map(f), yaz: yuzde, iyi: 'yuksek', isaret: true });
    // TL'de fon kartındaki hazır değerler kullanılır (grafik fiyatları yuvarlanmış olduğundan 0,01 fark edebiliyor)
    const donemli = (ad, hazir, ay) => ({ ...getiri(ad, s => donemGetirisi(s, ay)),
        ...(para === 'TL' ? { deger: V.map(hazir) } : {}) });
    const g = k => v => (v.getiriler || {})[k];
    const buYil = Math.max(...V.map(v => +temiz(v.fiyat_grafigi).slice(-1)[0].time.slice(0, 4)));
    $('ks-getiri-baslik').textContent = 'Getiriler' + (para === 'USD' ? ' (USD)' : '');
    tablo('ks-getiri', [
        donemli('1 ay', g('Aylık'), 1), donemli('3 ay', g('3 Ay'), 3), donemli('6 ay', g('6 Ay'), 6),
        donemli('Yılbaşından beri', g('Yılbaşı'), 'yb'), donemli('1 yıl', g('1 Yıl'), 12), donemli('3 yıl', g('3 Yıl'), 36),
        donemli('5 yıl', v => ((v.karsilastirma || {})['5Y'] || {}).fon, 60),
        ...[1, 2, 3, 4, 5].map(n => getiri(`${buYil - n} yılı`, s => yilGetirisi(s, buYil - n))),
    ]);

    const R = V.map(v => riskHesapla(v.fiyat_grafigi));
    tablo('ks-risk', [
        { ad: 'TEFAS risk değeri', not: '1 en düşük, 7 en yüksek', deger: V.map((v, i) => v.risk_degeri != null ? v.risk_degeri : (valor[secili[i].kod] || {}).risk), yaz: v => sayi(+v, 0) + '/7' },
        { ad: 'Dalgalanma (yıllık)', not: 'düşük olması daha sakin', deger: R.map(r => r.oynaklik), yaz: yuzde, iyi: 'dusuk' },
        { ad: 'En büyük düşüş', not: 'tepeden dibe kayıp', deger: R.map(r => r.dusus), yaz: yuzde, iyi: 'yuksek' },
        { ad: 'Sharpe oranı', not: 'riske göre getiri', deger: R.map(r => r.sharpe), yaz: v => sayi(v), iyi: 'yuksek' },
        { ad: 'En kötü ay', deger: R.map(r => r.enKotu), yaz: yuzde, iyi: 'yuksek', isaret: true },
        { ad: 'En iyi ay', deger: R.map(r => r.enIyi), yaz: yuzde, iyi: 'yuksek', isaret: true },
        { ad: 'Artıda kapanan ay', not: 'son 12 tam ay', deger: R.map(r => r.artida), yaz: v => `${v}/12`, iyi: 'yuksek' },
    ]);

    const ayniTur = new Set(V.map(turAdi)).size === 1;
    const gun = n => n === 0 ? 'Aynı gün' : `${n} iş günü`;
    const vl = secili.map(s => valor[s.kod] || {});
    const durum = (v, p) => v === true ? `${p} açık` : v === false ? `${p} kapalı` : null;
    tablo('ks-maliyet', [
        { ad: 'Yıllık ücret', not: V.some(v => v.tur === 'EMK') ? 'emeklilik fonunda fon işletim gideri, diğerlerinde yönetim ücreti' : 'yönetim ücreti',
          deger: al(v => v.tur === 'EMK' ? v.isletim_gideri : v.yonetim_ucreti), yaz: oran, iyi: ayniTur ? 'dusuk' : null },
        { ad: 'Kazançtan stopaj', deger: al(v => v.tur === 'EMK' ? 'BES kuralları' : v.stopaj_orani == null ? null : oran(v.stopaj_orani * 100)) },
        { ad: 'Nereden alınır?', deger: al(v => v.tur === 'BYF' ? 'Borsa (hisse gibi)' : v.tur === 'EMK' ? durum(v.befas_acik, 'BEFAS’a') : durum(v.tefas_acik, 'TEFAS’a')) },
        { ad: 'Alış valörü', not: 'emirden fon payına', deger: vl.map(v => v.alis), yaz: gun },
        { ad: 'Satış valörü', not: 'emirden paraya', deger: vl.map(v => v.satis), yaz: gun },
        { ad: 'İşlem saatleri', deger: vl.map(v => v.bas && v.son ? `${v.bas}–${v.son}` : null) },
        { ad: 'Prim / iskonto', not: 'borsa fiyatının pay değerinden farkı', deger: al(v => v.tur === 'BYF' ? v.prim_iskonto : null), yaz: yuzde },
    ]);

    // Skorlar yalnızca aynı grupta puanlanan fonlar arasında kıyaslanabilir
    const skorGrubu = v => v.fonlarca_skoru ? (v.tur || 'YAT') + v.fonlarca_skoru.grup : null;
    const ayniKategori = V.every(v => skorGrubu(v) && skorGrubu(v) === skorGrubu(V[0]));
    const ak = v => v.akislar || {};
    tablo('ks-buyukluk', [
        { ad: 'Tür / kategori', deger: al(v => v.kategori || v.fon_turu) },
        { ad: 'Emeklilik fonu çeşidi', deger: al(v => v.fon_cesidi) },
        { ad: 'Toplam fon değeri', deger: al(v => v.toplam_fon_degeri), yaz: buyukPara },
        { ad: 'Yatırımcı sayısı', deger: al(v => v.yatirimci_sayisi), yaz: v => sayi(v, 0) },
        { ad: 'Net para girişi', not: 'son 3 ay, bu ay dahil', deger: al(v => topla(ak(v).net_nakit_akisi, 3)), yaz: buyukPara, isaret: true },
        { ad: 'Net para girişi', not: 'son 12 ay, bu ay dahil', deger: al(v => topla(ak(v).net_nakit_akisi, 12)), yaz: buyukPara, isaret: true },
        { ad: 'Fonlarca skoru', not: 'kendi grubundaki fonlar arasında, 100 üzerinden', deger: al(v => v.fonlarca_skoru ? v.fonlarca_skoru.kategori_skoru : null), yaz: v => sayi(v, 1), iyi: ayniKategori ? 'yuksek' : null },
        { ad: 'Veri tarihi', deger: al(v => tarih(v.veri_tarihi)) },
    ]);
}

function dagilimCiz() {
    const D = secili.map(s => (s.veri.varlik_dagilimi || {}).son_tarihli || {});
    const enCok = k => Math.max(...D.map(d => Math.abs(d[k] || 0)));
    const adlar = [...new Set(D.flatMap(d => Object.keys(d)))].sort((a, b) => enCok(b) - enCok(a));
    const renk = k => VARLIK_RENK[adlar.indexOf(k) % VARLIK_RENK.length];
    $('ks-barlar').innerHTML = secili.map((s, i) => {
        const arti = adlar.filter(k => D[i][k] > 0), top = arti.reduce((t, k) => t + D[i][k], 0);
        return `<div class="ks-bar"><div class="b">${kacir(etiket(s.veri))}</div><div class="s">${arti.map(k =>
            `<span style="width:${D[i][k] / top * 100}%;background:${renk(k)}" title="${kacir(k)}: ${yuzde(D[i][k])}"></span>`).join('')}</div>${top ? '' : '<small>Dağılım bilgisi yok</small>'}</div>`;
    }).join('');
    tablo('ks-dagilim', adlar.map(k => ({ ad: `<span class="ks-nokta" style="background:${renk(k)}"></span>${kacir(k)}`, deger: D.map(d => d[k]), yaz: yuzde })));
}

function benzerlikCiz() {
    const kart = [];
    for (let i = 0; i < secili.length; i++) for (let j = i + 1; j < secili.length; j++) {
        const a = secili[i].veri, b = secili[j].veri;
        const c = korelasyon(a.fiyat_grafigi, b.fiyat_grafigi);
        const x = (a.varlik_dagilimi || {}).son_tarihli || {}, y = (b.varlik_dagilimi || {}).son_tarihli || {};
        const var_ = Object.keys(x).length && Object.keys(y).length;
        const ortak = Object.keys(x).reduce((t, k) => t + Math.max(0, Math.min(x[k], y[k] || 0)), 0);
        const soz = c == null ? 'yeterli ortak geçmiş yok' : c >= 0.8 ? 'çok benzer' : c >= 0.5 ? 'benzer' : c >= 0.2 ? 'az benzer' : c > -0.2 ? 'ilişki zayıf' : 'ters yönlü';
        kart.push(`<div><div class="c">${kacir(etiket(a))} ↔ ${kacir(etiket(b))}</div>
            <div class="r"><span>Birlikte hareket</span><b>${c == null ? '' : sayi(c) + ' · '}${soz}</b></div>
            <div class="r"><span>Dağılım benzerliği</span><b>${var_ ? '%' + sayi(ortak, 0) : '—'}</b></div></div>`);
    }
    $('ks-benzerlik-kart').hidden = !kart.length;
    $('ks-benzerlik').innerHTML = kart.join('');
}

/* ---------- grafik ---------- */
function grafikCiz() {
    const seriler = secili.map(s => ({ ad: etiket(s.veri), renk: s.renk, pts: paraSerisi(s.veri.fiyat_grafigi), fon: true }))
        .concat([...ekOlcut].filter(k => !(para === 'USD' && k === 'USD')).map(k => ({ ad: OLCUT[k][0], renk: OLCUT[k][1], pts: paraSerisi(olcutler[k] || []) })))
        .filter(s => s.pts.length > 1);
    const fonlar = seriler.filter(s => s.fon);
    if (!fonlar.length) return;
    // Hepsi aynı gün başlar ve biter: en son başlayan ve verisi en erken biten fon belirler
    const son = fonlar.map(s => s.pts[s.pts.length - 1].time).sort()[0];
    const istenen = donem === 'yb' ? son.slice(0, 4) + '-01-01' : ayGeri(son, +donem);
    const gec = fonlar.reduce((a, s) => s.pts[0].time > a.pts[0].time ? s : a);
    const kisa = gec.pts[0].time > istenen && gunFarki(istenen, gec.pts[0].time) > 10;
    const bas = gec.pts[0].time > istenen ? gec.pts[0].time : istenen;
    const anapara = sayi(ANAPARA, 0) + ' ' + para;
    $('ks-grafik-baslik').textContent = `${anapara} ne oldu?`;
    $('ks-grafik-alt').textContent = `${tarih(bas)} – ${tarih(son)} arasında her fona ${anapara} yatırılsaydı.` +
        (kisa ? ` ${gec.ad} fonunun ${para === 'USD' ? 'USD karşılığı ' : ''}verisi bu tarihte başladığı için karşılaştırma buradan başlıyor.` : '');
    seriler.forEach(s => {
        const ilk = donem === 'yb' && !kisa ? s.pts.find(p => p.time >= bas) : oncekiNokta(s.pts, bas) || s.pts[0];
        s.cizim = s.pts.filter(p => p.time >= ilk.time && p.time <= son).map(p => ({ time: p.time, value: p.value / ilk.value * ANAPARA }));
    });
    $('ks-buyume').innerHTML = seriler.filter(s => s.cizim.length).map(s => {
        const v = s.cizim[s.cizim.length - 1].value, y = (v / ANAPARA - 1) * 100;
        return `<div style="--renk:${s.renk}"><div class="k">${kacir(s.ad)}</div><div class="v">${sayi(v, 0)} ${para}</div><div class="p ${y >= 0 ? 'pos' : 'neg'}">${yuzde(y)}</div></div>`;
    }).join('');
    if (grafik) { grafik.remove(); grafik = null; }
    if (!window.LightweightCharts) { $('ks-grafik').textContent = 'Grafik yüklenemedi.'; return; }
    const tl = v => Math.round(v).toLocaleString('tr-TR');
    grafik = LightweightCharts.createChart($('ks-grafik'), {
        layout: { background: { color: '#0b0c11' }, textColor: '#9aa0ac' }, grid: { vertLines: { color: '#1c1e26' }, horzLines: { color: '#1c1e26' } },
        rightPriceScale: { borderColor: '#2a2d36' }, timeScale: { borderColor: '#2a2d36' }, localization: { locale: 'tr-TR', priceFormatter: tl },
        autoSize: true, handleScroll: false, handleScale: false,
    });
    seriler.forEach(s => grafik.addLineSeries({ color: s.renk, lineWidth: s.fon ? 2 : 1, lineStyle: s.fon ? 0 : 2, priceLineVisible: false }).setData(s.cizim));
    grafik.timeScale().fitContent();
}

/* ---------- sayfa ---------- */
function yenile() {
    const adres = secili.length ? '?kodlar=' + secili.map(s => s.kod).join(',') : location.pathname;
    history.replaceState(null, '', adres);
    secimCiz();
    $('ks-sonuc').hidden = !secili.length;
    if (secili.length === 1) mesaj('Karşılaştırmak için en az bir fon daha ekleyin.');
    if (!secili.length) return;
    const emk = secili.filter(s => s.veri.tur === 'EMK').length;
    $('ks-uyari').hidden = !(emk && emk < secili.length);
    $('ks-uyari').textContent = 'Emeklilik fonları ile diğer fonları karşılaştırıyorsunuz. Emeklilik fonu getirilerine devlet katkısı ve sözleşme kesintileri dahil değildir; ' +
        'para çekme koşulları ve vergisi de farklıdır. Yatırım fonu ve BYF getirileri stopajdan öncedir.';
    tablolarCiz(); dagilimCiz(); benzerlikCiz(); grafikCiz();
}
const sec = (kap, nitelik, deger) => document.querySelectorAll(`#${kap} [data-${nitelik}]`).forEach(b => b.classList.toggle('active', b.dataset[nitelik] === deger));
document.querySelectorAll('#ks-donem [data-ay]').forEach(b => b.onclick = () => { donem = b.dataset.ay; sec('ks-donem', 'ay', donem); grafikCiz(); });
document.querySelectorAll('#ks-para [data-para]').forEach(b => b.onclick = () => {
    para = b.dataset.para; sec('ks-para', 'para', para);
    document.querySelector('[data-olcut="USD"]').hidden = para === 'USD';
    tablolarCiz(); grafikCiz();
});
Object.keys(OLCUT).forEach(k => {
    const b = document.createElement('button');
    b.className = 'ks-btn'; b.dataset.olcut = k; b.textContent = OLCUT[k][0];
    b.onclick = () => { ekOlcut.has(k) ? ekOlcut.delete(k) : ekOlcut.add(k); b.classList.toggle('active', ekOlcut.has(k)); grafikCiz(); };
    $('ks-olcut').appendChild(b);
});

const al = (yol, bos) => fetch(yol).then(r => r.ok ? r.json() : bos).catch(() => bos);
Promise.all([al(VERI + '_index.json', []), al(VERI + '_byf_index.json', []), al(VERI + '_emk_index.json', []),
             al(VERI + '_benchmarks.json', {}), al('data/valor.json', {})]).then(([yat, byf, emk, olc, val]) => {
    const yap = (f, tur) => {
        const bist = (f.bist || '').toUpperCase();
        return { kod: f.kod, ad: f.ad, bist, tur, acik: f.acik, k: [sade(f.kod), sade(bist)].filter(Boolean), metin: sade([f.kod, bist, f.ad, tur].join(' ')) };
    };
    liste = yat.map(f => yap(f, 'Yatırım Fonu')).concat(byf.map(f => yap(f, 'BYF')), emk.map(f => yap(f, 'Emeklilik')));
    olcutler = olc || {}; valor = (val && val.fonlar) || {};
    if (!(olcutler.USD || []).length) $('ks-para').hidden = true;
    if (!liste.length) { mesaj('Fon listesi yüklenemedi. Sayfayı yenileyin.'); return; }
    ORNEK.filter(o => o[1].length > 1 && o[1].every(kodBul)).forEach(o => {
        const b = document.createElement('button');
        b.textContent = o[0]; b.onclick = () => ekle(o[1]);
        $('ks-ornek').append('Örnek: ', b);
    });
    const kodlar = (new URLSearchParams(location.search).get('kodlar') || '').split(',').filter(k => k.trim());
    if (kodlar.length) ekle(kodlar.slice(0, EN_FAZLA)); else yenile();
});
})();
"""

# Boş sayfadaki örnek düğmesi; fonlardan biri listeden çıkarsa düğme kendiliğinden gizlenir
ORNEK_KODLAR = ["TTA", "ZGD", "BGL"]


def yaz(anchor, page_shell, page_header, yol="docs/karsilastirma.html"):
    js = SAYFA_JS.replace("__ORNEK__", json.dumps(ORNEK_KODLAR))
    govde = (page_header("karsilastirma.html", "Fon Karşılaştırma", anchor) + SAYFA_GOVDE + f"<script>{js}</script>")
    html = page_shell("FONLARCA — Fon Karşılaştırma", "karsilastirma.html", govde, extra_style=SAYFA_STIL,
                      extra_head='<script src="https://unpkg.com/lightweight-charts@4.1.3/dist/'
                                 'lightweight-charts.standalone.production.js"></script>')
    with open(yol, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Fon Karşılaştırma sayfası oluşturuldu: {yol}")
