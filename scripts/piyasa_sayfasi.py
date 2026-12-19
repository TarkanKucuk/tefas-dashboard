"""Piyasa Görünümü sayfası (docs/piyasa-gorunumu.html) için HTML/JS üretimi.

Hesaplama piyasa_hesap.py'de yapılır; bu modül sadece sonucu sayfaya gömer. score_funds.py
import döngüsü olmasın diye page_shell / page_header fonksiyonları parametre olarak verilir."""

from __future__ import annotations

import json

SAYFA_STIL = """
.pg-kontrol { display:flex; flex-wrap:wrap; gap:18px 28px; align-items:flex-start; }
.pg-grup { display:flex; flex-direction:column; gap:6px; }
.pg-grup > label { font-size:12px; color:var(--ink-dim); }
.seg { display:flex; gap:0; border:1px solid var(--line); border-radius:8px; overflow:hidden; }
.seg button { background:var(--panel); color:var(--ink-dim); border:0; padding:7px 14px; font-size:13px;
              font-weight:600; cursor:pointer; white-space:nowrap; border-right:1px solid var(--line); }
.seg button:last-child { border-right:0; }
@media (max-width: 600px) { .pg-grup { max-width:100%; } .seg button { white-space:normal; padding:7px 9px; } }
.seg button.active { background:var(--blue); color:white; }
.donem-tabs { display:flex; gap:6px; overflow-x:auto; -webkit-overflow-scrolling:touch; padding-bottom:2px; margin-top:4px; }
.donem-tab { padding:8px 16px; border-radius:8px; font-size:13px; font-weight:600; cursor:pointer; flex-shrink:0;
             background:var(--panel); color:var(--ink-dim); border:1px solid var(--line); text-align:center; }
.donem-tab small { display:block; font-weight:400; font-size:11px; opacity:.8; margin-top:2px; }
.donem-tab.active { background:var(--blue); color:white; border-color:var(--blue); }
.ozet-kartlar { display:grid; grid-template-columns:repeat(auto-fit,minmax(190px,1fr)); gap:12px; margin-bottom:18px; }
.ozet { background:var(--panel); border:1px solid var(--line); border-radius:10px; padding:12px 14px; }
.ozet .e { font-size:12px; color:var(--ink-dim); margin-bottom:4px; }
.ozet .d { font-size:20px; font-weight:700; }
.ozet .a { font-size:12px; color:var(--ink-dim); margin-top:3px; }
.pg-card h2 { margin:0 0 4px 0; color:var(--teal-bright); font-size:18px; }
.pg-card .alt { color:var(--ink-dim); font-size:12px; margin-bottom:12px; }
.pg-grid { display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1fr); gap:20px; align-items:start; }
@media (max-width: 900px) { .pg-grid { grid-template-columns:minmax(0,1fr); } }
.chart-kutu { position:relative; width:100%; }
table.pg { width:100%; border-collapse:collapse; font-size:13px; }
table.pg th { text-align:right; color:var(--ink-dim); font-weight:500; padding:5px 8px; border-bottom:1px solid var(--line); white-space:nowrap; }
table.pg th:first-child, table.pg td:first-child { text-align:left; }
table.pg td { text-align:right; padding:6px 8px; border-bottom:1px solid #1c1e26; white-space:nowrap; }
table.pg tr.toplam td { font-weight:700; border-top:1px solid var(--line); background:rgba(255,255,255,0.03); }
.tablo-sar { overflow-x:auto; }
.isi td.h { text-align:center; font-weight:600; min-width:84px; }
.uyari { background:rgba(224,170,60,0.12); border:1px solid rgba(224,170,60,0.45); color:#e8c26a; border-radius:8px;
         padding:9px 12px; font-size:12.5px; margin-bottom:14px; display:none; }
.dipnot { color:var(--ink-dim); font-size:12px; line-height:1.55; }
"""

SAYFA_JS = r"""
const VERI_YAT = __PIYASA_JSON__;
const VERI_BYF = __BYF_JSON__;
const VERI_EMK = __EMK_JSON__;
let VERI = VERI_YAT;
let META = VERI.meta;
let TOPLAM = META.toplam_ad || 'Tüm Fonlar';
// "X Şemsiye Fonu" -> "X" (grafik etiketleri mobilde kesilmesin)
function kisa(a) { return a.replace(/ Şemsiye Fonu$/, ''); }
Object.values(VERI.veri).forEach(k => Object.values(k).forEach(kir => Object.values(kir).forEach(rows => rows.forEach(r => { r.ad = kisa(r.ad); }))));
Object.values(VERI.seri).forEach(k => Object.values(k).forEach(sr => {
    const yeni = {}; Object.keys(sr.gruplar).forEach(ad => { yeni[kisa(ad)] = sr.gruplar[ad]; }); sr.gruplar = yeni;
}));
const DURUM = { tur: 'yat', kirilim: 'semsiye', kapsam: META.acik_filtre_var ? 'acik' : 'tum', para: 'tl', donem: 'gun',
                cesit: 'tum', ekirilim: 'semsiye' };
let yukluTur = 'yat';
// Emeklilikte kapsam = Fon Çeşidi; tek çeşit seçiliyken kırılım hep fon türüdür.
function kirilim() {
    if (DURUM.tur === 'byf') return 'semsiye';
    if (DURUM.tur === 'emk') return DURUM.cesit === 'tum' ? DURUM.ekirilim : 'alt';
    return DURUM.kirilim;
}
function kapsam() {
    if (DURUM.tur === 'byf') return META.acik_filtre_var ? 'acik' : 'tum';
    return DURUM.tur === 'emk' ? DURUM.cesit : DURUM.kapsam;
}
// Yatırım Fonları <-> BYF <-> Emeklilik geçişi: veri setini değiştirir, anlamsız seçimleri gizler.
function turUygula() {
    const byf = DURUM.tur === 'byf', emk = DURUM.tur === 'emk';
    el('ekirilim-grup').style.display = (emk && DURUM.cesit === 'tum') ? '' : 'none';
    if (DURUM.tur === yukluTur) return;
    VERI = byf ? VERI_BYF : (emk ? VERI_EMK : VERI_YAT); META = VERI.meta; TOPLAM = META.toplam_ad || 'Tüm Fonlar';
    if (!META.donemler[DURUM.donem]) DURUM.donem = 'gun';
    el('kirilim-grup').style.display = (byf || emk) ? 'none' : '';
    el('cesit-grup').style.display = emk ? '' : 'none';
    el('kapsam-grup').style.display = (byf || emk || !META.acik_filtre_var) ? 'none' : '';
    el('byf-not').style.display = byf ? '' : 'none';
    el('byf-dipnot').style.display = byf ? '' : 'none';
    el('emk-not').style.display = emk ? '' : 'none';
    el('emk-dipnot').style.display = emk ? '' : 'none';
    const u = new URL(location.href);
    if (DURUM.tur !== 'yat') u.searchParams.set('tur', DURUM.tur); else u.searchParams.delete('tur');
    history.replaceState(null, '', u);
    yukluTur = DURUM.tur;
}
function grupBasligi() {
    if (DURUM.tur === 'yat') return 'Kategori';
    return DURUM.tur === 'emk' && kirilim() === 'semsiye' ? 'Fon çeşidi' : 'Fon türü';
}
// Özet kartındaki ad: "tüm fonlar", "gönüllü" ...
function kapsamAdi() {
    if (DURUM.tur === 'byf') return 'tüm BYF\'ler';
    if (DURUM.tur === 'yat') return 'tüm fonlar';
    return {tum: 'tüm emeklilik fonları', gonullu: 'gönüllü', oks: 'zorunlu (OKS)', katki: 'devlet katkısı'}[DURUM.cesit];
}
const DONEM_SIRASI = ['gun', 'hafta', 'ay', 'gecen_hafta', 'gecen_ay'];
let akisGrafik = null, getiriGrafik = null, seriGrafik = null;
const RENKLER = ['#4a7fe0','#3fb6ab','#e0a33c','#e05a5a','#9a6fe0','#4cbb6d','#e07fb0','#7fb8e0','#c4d14a','#e08a4a',
                 '#5ac8c8','#a0a6b4','#d96f6f','#6f9ae0','#8ed16f','#d1a24a','#b07fe0','#4ab0a0','#e0c74a','#d14a8a',
                 '#4a8fd1','#9ad14a','#d1704a','#7a7fe0','#d1d14a'];

function el(id) { return document.getElementById(id); }
function tr(v, d) { return v.toLocaleString('tr-TR', {minimumFractionDigits: d, maximumFractionDigits: d}); }
function fmtPara(v) {
    if (v == null) return '—';
    if (v === 0) return '0';
    const usd = DURUM.para === 'usd', s = usd ? '$' : '₺', a = Math.abs(v), isaret = v < 0 ? '−' : '+';
    if (a >= 1e9) return isaret + tr(a / 1e9, 2) + ' mlr ' + s;
    if (a >= 1e6) return isaret + tr(a / 1e6, 1) + ' mn ' + s;
    if (a >= 1e3) return isaret + tr(a / 1e3, 0) + ' bin ' + s;
    return isaret + tr(a, 0) + ' ' + s;
}
function fmtBuyukluk(v) {
    if (v == null) return '—';
    return v >= 1e12 ? tr(v / 1e12, 2) + ' tr ₺' : tr(v / 1e9, 1) + ' mlr ₺';
}
function fmtYuzde(v, d) {
    if (v == null) return '—';
    return (v >= 0 ? '+' : '−') + '%' + tr(Math.abs(v), d == null ? 2 : d);
}
function sinif(v) { return v == null ? '' : (v >= 0 ? 'pos' : 'neg'); }
function tarihTR(s) {
    const a = s.split('-'); const ay = ['Oca','Şub','Mar','Nis','May','Haz','Tem','Ağu','Eyl','Eki','Kas','Ara'];
    return parseInt(a[2], 10) + ' ' + ay[parseInt(a[1], 10) - 1];
}
function tarihTRYil(s) { return tarihTR(s) + ' ' + s.split('-')[0]; }

function satirlar(donem) {
    const d = VERI.veri[kapsam()][kirilim()][donem || DURUM.donem] || [];
    return d;
}
function akisDeger(r) { return DURUM.para === 'usd' ? r.akis_usd : r.akis_tl; }
function getiriDeger(r) { return DURUM.para === 'usd' ? r.getiri_usd : r.getiri_tl; }
function medyanDeger(r) { return DURUM.para === 'usd' ? r.medyan_usd : r.medyan_tl; }
function toplamSatiri(rows) { return rows.find(r => r.ad === TOPLAM); }
function grupSatirlari(rows) { return rows.filter(r => r.ad !== TOPLAM); }

function donemEtiketleriniYaz() {
    const kap = el('donem-tabs'); kap.innerHTML = '';
    DONEM_SIRASI.forEach(k => {
        const m = META.donemler[k]; if (!m) return;
        const aralik = (k === 'gun') ? tarihTR(m.bitis)
            : tarihTR(m.ref) + ' → ' + tarihTR(m.bitis);
        const b = document.createElement('div');
        b.className = 'donem-tab' + (k === DURUM.donem ? ' active' : '');
        b.innerHTML = m.etiket + '<small>' + aralik + '</small>';
        b.onclick = () => { DURUM.donem = k; guncelle(); };
        kap.appendChild(b);
    });
}

function ozetKartlari(rows) {
    const t = toplamSatiri(rows), g = grupSatirlari(rows).filter(r => akisDeger(r) != null);
    const enGiris = g.slice().sort((a, b) => akisDeger(b) - akisDeger(a))[0];
    const enCikis = g.slice().sort((a, b) => akisDeger(a) - akisDeger(b))[0];
    const m = META.donemler[DURUM.donem];
    const kart = (e, d, a, cls) => '<div class="ozet"><div class="e">' + e + '</div><div class="d ' + (cls || '') + '">' + d +
                                   '</div><div class="a">' + (a || '') + '</div></div>';
    let h = '';
    h += kart('Net para akışı (' + kapsamAdi() + ')', fmtPara(t && akisDeger(t)), t && t.akis_oran != null ? 'dönem başı büyüklüğün ' + fmtYuzde(t.akis_oran) : '', sinif(t && akisDeger(t)));
    h += kart('Fiyat hareketi (ağırlıklı)', fmtYuzde(t && getiriDeger(t)), t && medyanDeger(t) != null ? 'medyan ' + fmtYuzde(medyanDeger(t)) : '', sinif(t && getiriDeger(t)));
    // Giriş/çıkış olmayan dönemde (BYF'lerde sık) 0'lık rastgele bir grup adı gösterilmez
    if (enGiris) h += akisDeger(enGiris) > 0 ? kart('En çok giriş', fmtPara(akisDeger(enGiris)), enGiris.ad, 'pos') : kart('En çok giriş', '—', 'giriş yok');
    if (enCikis) h += akisDeger(enCikis) < 0 ? kart('En çok çıkış', fmtPara(akisDeger(enCikis)), enCikis.ad, 'neg') : kart('En çok çıkış', '—', 'çıkış yok');
    h += kart(DURUM.tur === 'byf' ? 'BYF sayısı' : 'Fon sayısı', t ? String(t.n) : '—', m.gun_sayisi + ' işlem günü');
    el('ozet-kartlar').innerHTML = h;
}

function yatayBar(canvasId, eski, etiketler, degerler, fmt) {
    if (eski) eski.destroy();
    const kutu = el(canvasId).parentElement;
    kutu.style.height = Math.max(160, etiketler.length * 28 + 50) + 'px';
    return new Chart(el(canvasId), {
        type: 'bar',
        data: { labels: etiketler, datasets: [{ data: degerler,
            backgroundColor: degerler.map(v => v == null ? '#555' : (v >= 0 ? 'rgba(76,187,109,0.8)' : 'rgba(224,90,90,0.8)')),
            borderRadius: 3 }] },
        options: { indexAxis: 'y', responsive: true, maintainAspectRatio: false,
            plugins: { legend: { display: false }, tooltip: { callbacks: { label: c => fmt(c.parsed.x) } } },
            scales: { x: { ticks: { color: '#9aa0ac', callback: v => fmt(v) }, grid: { color: '#2a2d37' } },
                      y: { ticks: { color: '#eef0f4', font: { size: 11 } }, grid: { display: false } } } }
    });
}

function akisBolumu(rows) {
    const g = grupSatirlari(rows).filter(r => akisDeger(r) != null).sort((a, b) => akisDeger(b) - akisDeger(a));
    akisGrafik = yatayBar('akis-chart', akisGrafik, g.map(r => r.ad), g.map(akisDeger), fmtPara);
    let h = '<tr><th>' + grupBasligi() + '</th><th>Net akış</th><th>Büyüklüğe oranı</th><th>Fon büyüklüğü</th><th>Fon</th></tr>';
    const t = toplamSatiri(rows);
    if (t) h += satirAkis(t, true);
    g.forEach(r => { h += satirAkis(r, false); });
    el('akis-tablo').innerHTML = h;
}
function satirAkis(r, toplam) {
    return '<tr class="' + (toplam ? 'toplam' : '') + '"><td>' + r.ad + '</td><td class="' + sinif(akisDeger(r)) + '">' + fmtPara(akisDeger(r)) +
           '</td><td class="' + sinif(r.akis_oran) + '">' + fmtYuzde(r.akis_oran) + '</td><td>' + fmtBuyukluk(r.ftd) + '</td><td>' + r.n + '</td></tr>';
}

function getiriBolumu(rows) {
    const g = grupSatirlari(rows).filter(r => getiriDeger(r) != null).sort((a, b) => getiriDeger(b) - getiriDeger(a));
    getiriGrafik = yatayBar('getiri-chart', getiriGrafik, g.map(r => r.ad), g.map(getiriDeger), v => fmtYuzde(v));
    let h = '<tr><th>' + grupBasligi() + '</th><th>Ağırlıklı</th><th>Medyan</th><th>Fon</th></tr>';
    const t = toplamSatiri(rows);
    const sat = (r, toplam) => '<tr class="' + (toplam ? 'toplam' : '') + '"><td>' + r.ad + '</td><td class="' + sinif(getiriDeger(r)) + '">' +
        fmtYuzde(getiriDeger(r)) + '</td><td class="' + sinif(medyanDeger(r)) + '">' + fmtYuzde(medyanDeger(r)) + '</td><td>' + r.n + '</td></tr>';
    if (t) h += sat(t, true);
    g.forEach(r => { h += sat(r, false); });
    el('getiri-tablo').innerHTML = h;
}

function isiHaritasi() {
    const gruplar = grupSatirlari(satirlar('gun')).map(r => r.ad);
    const donemler = DONEM_SIRASI.filter(k => META.donemler[k]);
    let h = '<tr><th>' + grupBasligi() + '</th>' + donemler.map(k => '<th style="text-align:center">' + META.donemler[k].etiket + '</th>').join('') + '</tr>';
    const renk = v => {
        if (v == null) return 'transparent';
        const a = Math.min(Math.abs(v) / 5, 1) * 0.65 + 0.08;
        return v >= 0 ? 'rgba(76,187,109,' + a + ')' : 'rgba(224,90,90,' + a + ')';
    };
    const tum = [TOPLAM].concat(gruplar);
    tum.forEach(ad => {
        h += '<tr class="' + (ad === TOPLAM ? 'toplam' : '') + '"><td>' + ad + '</td>';
        donemler.forEach(k => {
            const r = satirlar(k).find(x => x.ad === ad); const v = r ? getiriDeger(r) : null;
            h += '<td class="h" style="background:' + renk(v) + '">' + fmtYuzde(v) + '</td>';
        });
        h += '</tr>';
    });
    el('isi-tablo').innerHTML = h;
}

function seriBolumu() {
    const s = VERI.seri[kapsam()][kirilim()];
    const anahtar = DURUM.para === 'usd' ? 'usd' : 'tl';
    const adlar = Object.keys(s.gruplar);
    const toplamlar = s.tarihler.map((_, i) => adlar.reduce((a, ad) => a + (s.gruplar[ad][anahtar][i] || 0), 0));
    const datasets = adlar.map((ad, i) => ({ type: 'bar', label: ad, data: s.gruplar[ad][anahtar], stack: 'a',
        backgroundColor: RENKLER[i % RENKLER.length], borderWidth: 0, order: 2 }));
    datasets.push({ type: 'line', label: 'Net toplam', data: toplamlar, borderColor: '#ffffff', backgroundColor: '#ffffff',
        borderWidth: 2, pointRadius: 2, tension: 0.2, order: 1 });
    if (seriGrafik) seriGrafik.destroy();
    seriGrafik = new Chart(el('seri-chart'), {
        data: { labels: s.tarihler.map(tarihTR), datasets: datasets },
        options: { responsive: true, maintainAspectRatio: false, interaction: { mode: 'index', intersect: false },
            plugins: { legend: { position: 'bottom', labels: { color: '#9aa0ac', boxWidth: 12, font: { size: 11 } } },
                       tooltip: { callbacks: { label: c => c.dataset.label + ': ' + fmtPara(c.parsed.y) },
                                  filter: i => i.parsed.y != null && Math.abs(i.parsed.y) > 0 } },
            scales: { x: { stacked: true, ticks: { color: '#9aa0ac', maxRotation: 60, autoSkip: true }, grid: { display: false } },
                      y: { stacked: true, ticks: { color: '#9aa0ac', callback: v => fmtPara(v).replace('+', '') }, grid: { color: '#2a2d37' } } } }
    });
}

function uyariler() {
    const u = el('uyari'); let metin = '';
    if (!META.usd_var) {
        metin = 'USD kuru verisi bulunamadığı için USD değerleri gösterilemiyor.';
    } else if (DURUM.para === 'usd' && META.usd_son_tarih) {
        const fark = (new Date(META.son_tarih) - new Date(META.usd_son_tarih)) / 86400000;
        if (fark > 3) metin = 'USD kuru en son ' + tarihTRYil(META.usd_son_tarih) + ' tarihine kadar güncel; sonraki günler için son kur sabit kabul edildi. ' +
                              'USD değerleri bu yüzden yaklaşıktır.';
    }
    if (DURUM.tur === 'yat' && DURUM.kapsam === 'tum') metin += (metin ? ' ' : '') + 'Kapalı fonlar (tasfiye/alım-satıma kapalı) dahil: büyük çıkışlar çoğunlukla bu fonlardan gelebilir.';
    u.textContent = metin; u.style.display = metin ? 'block' : 'none';
}

function segDurumlari() {
    document.querySelectorAll('.seg').forEach(seg => {
        const anahtar = seg.dataset.k;
        seg.querySelectorAll('button').forEach(b => b.classList.toggle('active', b.dataset.v === DURUM[anahtar]));
    });
}

function guncelle() {
    turUygula(); segDurumlari(); donemEtiketleriniYaz(); uyariler();
    const rows = satirlar();
    el('kirilim-adi').textContent = DURUM.tur !== 'yat' ? (kirilim() === 'semsiye' && DURUM.tur === 'emk' ? 'Fon çeşidi' : 'TEFAS fon türü') : (DURUM.kirilim === 'semsiye' ? 'Şemsiye fon türü' : 'Alt kategori');
    ozetKartlari(rows); akisBolumu(rows); getiriBolumu(rows); isiHaritasi(); seriBolumu();
}

document.querySelectorAll('.seg').forEach(seg => {
    seg.querySelectorAll('button').forEach(b => {
        b.onclick = () => { DURUM[seg.dataset.k] = b.dataset.v; guncelle(); };
    });
});
if (!META.acik_filtre_var) { const g = el('kapsam-grup'); if (g) g.style.display = 'none'; }
// Verisi olmayan seçenek gizlenir; ikisi de yoksa seçim hiç görünmez
const VAR_OLAN = { byf: !!VERI_BYF, emk: !!VERI_EMK };
Object.keys(VAR_OLAN).forEach(t => { if (!VAR_OLAN[t]) document.querySelector('#tur-grup [data-v=' + t + ']').style.display = 'none'; });
if (!VERI_BYF && !VERI_EMK) el('tur-grup').style.display = 'none';
const ilkTur = new URLSearchParams(location.search).get('tur');
if (VAR_OLAN[ilkTur]) DURUM.tur = ilkTur;
guncelle();
"""

SAYFA_GOVDE = """
{header}

<div class="card">
    <div class="pg-kontrol">
        <div class="pg-grup" id="tur-grup"><label>Fon grubu</label>
            <div class="seg" data-k="tur">
                <button data-v="yat">Yatırım Fonları</button><button data-v="byf">Borsa Yatırım Fonları (BYF)</button><button data-v="emk">Emeklilik Fonları</button>
            </div></div>
        <div class="pg-grup" id="cesit-grup" style="display:none;"><label>Fon çeşidi</label>
            <div class="seg" data-k="cesit">
                <button data-v="tum">Tümü</button><button data-v="gonullu">Gönüllü</button><button data-v="oks">Zorunlu (OKS)</button><button data-v="katki">Devlet Katkısı</button>
            </div></div>
        <div class="pg-grup" id="ekirilim-grup" style="display:none;"><label>Kırılım</label>
            <div class="seg" data-k="ekirilim">
                <button data-v="semsiye">Fon çeşidi</button><button data-v="alt">Fon türü</button>
            </div></div>
        <div class="pg-grup" id="kirilim-grup"><label>Kırılım</label>
            <div class="seg" data-k="kirilim">
                <button data-v="semsiye">Şemsiye fon türü</button><button data-v="alt">Alt kategori</button>
            </div></div>
        <div class="pg-grup" id="kapsam-grup"><label>Fon kapsamı</label>
            <div class="seg" data-k="kapsam">
                <button data-v="acik">TEFAS'ta işlem gören</button><button data-v="tum">Tüm fonlar</button>
            </div></div>
        <div class="pg-grup"><label>Para birimi</label>
            <div class="seg" data-k="para"><button data-v="tl">TL (₺)</button><button data-v="usd">USD ($)</button></div></div>
    </div>
    <div class="dipnot" id="byf-not" style="display:none; margin-top:12px;">BYF'ler TEFAS'ın fon türlerine göre gruplanır.
        Fiyat hareketi borsa fiyatından hesaplanır. BYF'ler yatırım fonlarından ayrı tutulur; iki grup birbirine eklenmez.</div>
    <div class="dipnot" id="emk-not" style="display:none; margin-top:12px;">BEFAS'ta işlem görmeyen emeklilik fonları da dahildir.
        Emeklilik fonları yatırım fonlarından ayrı tutulur; gruplar birbirine eklenmez.</div>
    <div class="pg-grup" style="margin-top:16px;"><label>Dönem (takvime göre)</label>
        <div class="donem-tabs" id="donem-tabs"></div></div>
</div>

<div class="uyari" id="uyari"></div>
<div class="ozet-kartlar" id="ozet-kartlar"></div>

<div class="pg-grid">
    <div class="card pg-card">
        <h2>Para akışı</h2>
        <div class="alt"><span id="kirilim-adi"></span> bazında net giriş/çıkış (tahmini)</div>
        <div class="chart-kutu"><canvas id="akis-chart"></canvas></div>
        <div class="tablo-sar" style="margin-top:12px;"><table class="pg" id="akis-tablo"></table></div>
    </div>
    <div class="card pg-card">
        <h2>Fiyat hareketi</h2>
        <div class="alt">Fon büyüklüğüne göre ağırlıklı ortalama getiri; medyan ayrıca gösterilir</div>
        <div class="chart-kutu"><canvas id="getiri-chart"></canvas></div>
        <div class="tablo-sar" style="margin-top:12px;"><table class="pg" id="getiri-tablo"></table></div>
    </div>
</div>

<div class="card pg-card">
    <h2>Fiyat hareketi — dönem karşılaştırması</h2>
    <div class="alt">Seçili kırılım ve para birimine göre, tüm dönemler yan yana</div>
    <div class="tablo-sar"><table class="pg isi" id="isi-tablo"></table></div>
</div>

<div class="card pg-card">
    <h2>Günlük net para akışı — son 60 işlem günü</h2>
    <div class="alt">Çubuklar kategorilere göre, beyaz çizgi net toplam. Alttaki isimlere tıklayarak kategorileri gizleyebilirsiniz.</div>
    <div class="chart-kutu" style="height:380px;"><canvas id="seri-chart"></canvas></div>
</div>

<div class="card">
    <div class="dipnot">
        <b>Nasıl hesaplanıyor?</b><br>
        • <b>Para akışı</b> = (tedavüldeki pay sayısındaki değişim) × fiyat. Toplam değerdeki (fon büyüklüğü) değişim kullanılmaz, çünkü o fiyat artışını da içerir.
        Bu bir <u>tahmindir</u>; TEFAS'ın resmi net akış verisi değildir. USD akışı, TL akışının o günkü USD kuruna bölünmesiyle bulunur.<br>
        • <b>Fiyat hareketi</b> = dönem başı fiyatından son fiyata değişim. Kategori değeri, fonların dönem başı büyüklüğüne göre ağırlıklı ortalamadır.
        USD getirisi = (1 + TL getiri) × (başlangıç kuru ÷ son kur) − 1.<br>
        • <b>Dönemler takvime göredir:</b> Günlük = son işlem günü; Bu hafta = pazartesiden bugüne; Bu ay = ayın başından bugüne. Dönem başı referansı, dönemden önceki son işlem gününün kapanışıdır.
        Haftanın/ayın ilk günlerinde dönem kısa olacağından "Geçen hafta" / "Geçen ay" sekmeleri tam dönemleri gösterir.<br>
        • Yeni kurulan veya bir önceki gün verisi bulunmayan fonların akışı hesaba katılmaz.
        <span id="byf-dipnot" style="display:none;"><br>• <b>BYF'lerde</b> fiyat hareketi, TEFAS'ın da kullandığı gibi borsa fiyatından hesaplanır (borsa fiyatı olmayan BYF'ler fiyat hareketine katılmaz).
        Para akışı yine tedavüldeki pay sayısındaki değişim × birim pay değeridir. BYF'lerde pay oluşturma/geri alma büyük bloklar hâlinde yapıldığı için günlük akışlar
        dalgalı görünebilir.</span>
        <span id="emk-dipnot" style="display:none;"><br>• <b>Emeklilik fonlarında</b> para akışı; katkı paylarını, devlet katkısını, sistemden çıkışları ve katılımcıların fonlar arası geçişlerini
        birlikte içerir. Bir fon türünden çıkan para başka bir emeklilik fonuna geçmiş olabilir.</span>
    </div>
</div>

<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>
<script>
{js}
</script>
"""


def yaz(anchor, sonuc: dict, page_shell, page_header, yol="docs/piyasa-gorunumu.html", byf_sonuc: dict | None = None,
        emk_sonuc: dict | None = None):
    """HTML dosyasını yazar. page_shell/page_header score_funds.py'den gelir.
    byf_sonuc / emk_sonuc verilirse sayfada ilgili fon grubu seçimi çıkar (gruplar ayrı tutulur)."""
    veri_json = json.dumps(sonuc, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    byf_json = json.dumps(byf_sonuc, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    emk_json = json.dumps(emk_sonuc, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    js = SAYFA_JS.replace("__PIYASA_JSON__", veri_json).replace("__BYF_JSON__", byf_json).replace("__EMK_JSON__", emk_json)
    govde = SAYFA_GOVDE.replace("{header}", page_header("piyasa-gorunumu.html", "Piyasa Görünümü", anchor)).replace("{js}", js)
    html = page_shell("FONLARCA — Piyasa Görünümü", "piyasa-gorunumu.html", govde, extra_style=SAYFA_STIL)
    with open(yol, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Piyasa Görünümü sayfası oluşturuldu: {yol}")
