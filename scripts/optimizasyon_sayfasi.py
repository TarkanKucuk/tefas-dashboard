"""Portföy Optimizasyonu sayfası (docs/optimizasyon.html) için HTML/JS üretimi.

Model: Risk Eşitliği (equal risk contribution). Fonların son 1 yıllık günlük getirilerinden
Ledoit-Wolf ile düzeltilmiş kovaryans bulunur; her fonun toplam riske katkısını eşitleyen paylar
hesaplanır. Üst sınırı aşan pay sınıra çekilir, kalanı diğer fonlara orantılı dağıtılır.
Geçmiş getiri paylara girmez. Yatırım fonu, BYF ve emeklilik fonu sepetleri birbirine karışmaz.

Sayfa kendi verisini tarayıcıda fon kartı JSON'larından okur; burada hesap yapılmaz.
Adres: optimizasyon.html?tur=yat|byf|emk&kodlar=TTE,TTA,BGP&sinir=50"""

from __future__ import annotations

from karsilastirma_sayfasi import SAYFA_STIL as ORTAK_STIL

SAYFA_STIL = ORTAK_STIL + """
.ks-secim { grid-template-columns:repeat(auto-fill,minmax(250px,1fr)); }
.op-tur { display:flex; flex-wrap:wrap; gap:8px; margin-bottom:16px; }
.op-tur .ks-btn { font-size:14px; padding:9px 16px; }
.op-tablo { width:100%; border-collapse:collapse; font-size:14px; }
.op-tablo th, .op-tablo td { text-align:right; padding:9px 10px; border-bottom:1px solid #1c1e26; }
.op-tablo th { color:var(--ink-dim); font-size:12.5px; font-weight:600; }
.op-tablo th:first-child, .op-tablo td:first-child { text-align:left; }
.op-tablo th.grup { text-align:center; color:var(--ink); border-bottom:0; padding-bottom:2px; }
.op-tablo .yeni { background:rgba(63,182,171,.09); }
.op-tablo td.yeni.pay { font-weight:800; font-size:15.5px; }
.op-tablo td a { color:var(--ink); font-weight:700; text-decoration:none; }
.op-tablo td a:hover { text-decoration:underline; }
.op-tablo td small { display:block; color:var(--ink-dim); font-size:11.5px; margin-top:2px; }
.op-bar { margin-bottom:12px; }
.op-bar .b { font-size:12.5px; color:var(--ink-dim); margin-bottom:4px; }
.op-bar .s { display:flex; height:26px; border-radius:6px; overflow:hidden; background:var(--panel); }
.op-bar .s span { min-width:0; overflow:hidden; white-space:nowrap; text-align:center; font-size:11.5px; line-height:26px; font-weight:700; color:#12141a; }
.op-cift { display:grid; grid-template-columns:repeat(auto-fit,minmax(280px,1fr)); gap:4px 26px; }
.op-cift h3 { margin:0 0 8px; font-size:14px; color:var(--ink); }
.op-not { margin:0; padding-left:18px; color:#e8c26a; font-size:13px; line-height:1.6; }
@media (max-width:760px) {
    .ks-secim { grid-template-columns:minmax(0,1fr); }
    .op-tablo th, .op-tablo td { padding:8px 5px; }
    .op-tablo { font-size:13px; }
}
"""

SAYFA_GOVDE = """
<div class="ks">
<div class="card">
    <h2>Fonları seçin</h2>
    <div class="alt">2 ile 5 arasında fon seçin. Her fon türü kendi içinde hesaplanır.</div>
    <div class="op-tur" id="op-tur">
        <button class="ks-btn" data-tur="yat">Yatırım Fonları</button>
        <button class="ks-btn" data-tur="byf">Borsa Yatırım Fonları (BYF)</button>
        <button class="ks-btn" data-tur="emk">Emeklilik Fonları</button>
    </div>
    <div class="ks-secim" id="op-secim"></div>
    <div class="ks-mesaj" id="op-mesaj" role="status"></div>
    <div class="ks-arac" id="op-sinir" style="margin:16px 0 0;">
        <span class="et">Bir fonun en fazla payı:</span>
        <button class="ks-btn" data-sinir="40">%40</button><button class="ks-btn" data-sinir="50">%50</button>
        <button class="ks-btn" data-sinir="60">%60</button><button class="ks-btn" data-sinir="80">%80</button>
        <button class="ks-btn" data-sinir="100">Sınır yok</button>
    </div>
</div>

<div id="op-sonuc" hidden>
    <div class="card"><h2>Dağılım</h2>
        <div class="alt"><b>Pay:</b> paranın yüzde kaçı o fonda. <b>Risk:</b> portföydeki dalgalanmanın yüzde kaçı o fondan geliyor.</div>
        <table class="op-tablo" id="op-dagilim"></table>
        <ul class="op-not" id="op-not" style="margin-top:12px;" hidden></ul>
    </div>

    <div class="card"><h2>Para ve risk nerede?</h2>
        <div class="alt">Alttaki çubukta renkler ne kadar eşitse risk o kadar dengeli dağılmıştır.</div>
        <div class="op-cift" id="op-barlar"></div></div>

    <div class="card"><h2>Bu dağılımlar son 1 yılda ne yapardı?</h2>
        <div class="alt" id="op-donem"></div>
        <table class="op-tablo" id="op-ozet"></table></div>
</div>

<div class="card ks-dip">
    <b>Nasıl çalışır?</b><br>
    • <b>Risk Eşitliği</b> modeli parayı değil riski eşit bölmeye çalışır. Dalgalı fon daha az, sakin fon daha çok pay alır.<br>
    • Fonların birlikte hareket edip etmediğine de bakar: diğerlerinden farklı davranan fonun payı artabilir.<br>
    • Fonların geçmişte ne kadar kazandırdığı payları <b>etkilemez</b>. Model en çok kazandıracak dağılımı aramaz, kötü bir fonu da ayıklamaz.<br>
    • Hesap son 1 yılın günlük fiyatlarıyla yapılır, bu yüzden en az 1 yıllık geçmişi olan fonlar seçilebilir. Vergi ve işlem masrafı dahil değildir.<br>
    • BYF'lerde borsa fiyatı, diğer fonlarda açıklanan pay fiyatı kullanılır.<br>
    • Fonların dalgalanması ve birbirleriyle ilişkisi zamanla değişir. Geçmiş veriler geleceğin göstergesi değildir. <b>Bu sayfa yatırım tavsiyesi değildir.</b>
</div>
</div>
"""

SAYFA_JS = r"""
(function () {
const VERI = 'data/fon-kartlari/';
const EN_FAZLA = 5;
const SON_VERI = '__SON_VERI__';
const RENK = ['#5b9bd5', '#f2b134', '#79c26a', '#e07ac8', '#4fb8a0'];
const TURLER = { yat: ['_index.json', 'yatırım fonu'], byf: ['_byf_index.json', 'BYF'], emk: ['_emk_index.json', 'emeklilik fonu'] };
const $ = id => document.getElementById(id);
const kacir = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const sayi = (v, h) => v.toLocaleString('tr-TR', { minimumFractionDigits: h, maximumFractionDigits: h });
const yuzde = (v, h = 1) => { const m = sayi(Math.abs(v * 100), h); return (v < 0 && /[1-9]/.test(m) ? '-%' : '%') + m; };
const tarih = iso => iso.split('-').reverse().join('.');

const listeler = { yat: [], byf: [], emk: [] };
const secimler = { yat: [], byf: [], emk: [] };      // her tür kendi sepetini korur
let tur = 'yat', sinirSecimi = null;                 // null: fon sayısına göre kendiliğinden
const secili = () => secimler[tur];
const etiket = s => s.bist || s.kod;

/* ---------- fiyat serileri ---------- */
function ayGeri(iso, ay) {
    const [y, m, g] = iso.split('-').map(Number);
    const son = new Date(Date.UTC(y, m - ay, 0)).getUTCDate();
    return new Date(Date.UTC(y, m - 1 - ay, Math.min(g, son))).toISOString().slice(0, 10);
}
const gunFarki = (a, b) => (new Date(b) - new Date(a)) / 864e5;
// puanlama.py'deki _temiz_getiri ile aynı düşünce: %40'ı aşıp 10 iş günü içinde geri dönen hareket kayıt hatasıdır
function getiriler(f) {
    const yakin = (a, b) => Math.abs(a / b - 1) < 0.25;
    return f.slice(1).map((v, k) => {
        const i = k + 1, r = v / f[i - 1] - 1;
        if (Math.abs(r) <= 0.4) return r;
        const hata = f.slice(i + 1, i + 11).some(x => yakin(x, f[i - 1])) || f.slice(Math.max(0, i - 11), i - 1).some(x => yakin(x, v));
        return hata ? 0 : r;
    });
}
// Seçilen fonların ortak günlerindeki son 1 yıl: {bas, son, R: fon başına günlük getiriler}
function pencere(fonlar) {
    const harita = fonlar.map(f => new Map(f.seri.map(p => [p.time, p.value])));
    const gunler = fonlar[0].seri.map(p => p.time).filter(t => harita.every(h => h.has(t)));
    const son = gunler[gunler.length - 1];
    if (!son) return null;
    const hedef = ayGeri(son, 12);
    let i = gunler.length - 1;
    while (i > 0 && gunler[i] > hedef) i--;
    const w = gunler.slice(i);
    if (w.length < 200) return null;
    const on = Math.max(0, i - 12);    // kayıt hatası kontrolü pencerenin biraz öncesini de görsün
    return { bas: w[0], son, R: harita.map(h => getiriler(gunler.slice(on).map(t => h.get(t))).slice(i - on)) };
}

/* ---------- Risk Eşitliği ---------- */
function kovaryans(R) {
    const n = R[0].length, X = R.map(r => { const o = r.reduce((a, b) => a + b, 0) / n; return r.map(v => v - o); });
    return { X, n, S: X.map(a => X.map(b => a.reduce((t, v, k) => t + v * b[k], 0) / (n - 1))) };
}
// Ledoit-Wolf (2004): kovaryansı ölçekli birim matrise doğru, verinin gerektirdiği kadar çeker
function ledoitWolf({ X, n, S }) {
    const p = S.length, ort = S.reduce((t, s, i) => t + s[i], 0) / p;
    let d2 = 0, b2 = 0;
    S.forEach((s, i) => s.forEach((v, j) => { d2 += (v - (i === j ? ort : 0)) ** 2; }));
    if (!(d2 > 0)) return S;
    for (let k = 0; k < n; k++) for (let i = 0; i < p; i++) for (let j = 0; j < p; j++) b2 += (X[i][k] * X[j][k] - S[i][j]) ** 2;
    const d = Math.min(b2 / (n * n), d2) / d2;
    return S.map((s, i) => s.map((v, j) => (1 - d) * v + (i === j ? d * ort : 0)));
}
const carp = (S, w) => S.map(s => s.reduce((t, v, j) => t + v * w[j], 0));
function riskEsitligi(S) {
    let w = S.map((s, i) => 1 / Math.sqrt(s[i]));
    for (let t = 0; t < 2000; t++) {
        const m = carp(S, w), y = w.map((v, i) => Math.max(Math.sqrt(v / Math.max(m[i], 1e-12)), 1e-9));
        const fark = Math.max(...y.map((v, i) => Math.abs(v / w[i] - 1)));
        w = y;
        if (fark < 1e-10) break;
    }
    const top = w.reduce((a, b) => a + b, 0);
    return w.map(v => v / top);
}
// Sınırı aşan fon sınırda kalır; artan pay diğer fonlara model oranlarıyla dağıtılır
function sinirla(v, ust) {
    const dolu = v.map(() => false);
    let w = v.slice();
    while (w.some(x => x > ust + 1e-9)) {
        w.forEach((x, i) => { if (x > ust + 1e-9) dolu[i] = true; });
        const kalan = 1 - ust * dolu.filter(Boolean).length, top = v.reduce((t, x, i) => t + (dolu[i] ? 0 : x), 0);
        w = v.map((x, i) => dolu[i] ? ust : x / top * kalan);
    }
    return w;
}
// Tam yüzdeye yuvarlar; toplam 100 kalır, her fon en az %1 alır, sınır aşılmaz
function yuvarla(w, ust) {
    const y = w.map(x => Math.max(1, Math.floor(x * 100 + 1e-9))), tavan = Math.round(ust * 100);
    let fark = 100 - y.reduce((a, b) => a + b, 0);
    while (fark) {
        const a = Math.sign(fark);
        const uygun = w.map((x, i) => i).filter(i => a > 0 ? y[i] < tavan : y[i] > 1);
        const i = uygun.reduce((p, q) => a * (w[q] * 100 - y[q]) > a * (w[p] * 100 - y[p]) ? q : p);
        y[i] += a; fark -= a;
    }
    return y.map(x => x / 100);
}
function olc(w, R, S) {                // sepet yıl başında bu paylarla alınıp tutulsaydı
    const m = carp(S, w), v = w.reduce((t, x, i) => t + x * m[i], 0);
    const deger = w.slice();
    let tepe = 1, dusus = 0, top = 1;
    for (let k = 0; k < R[0].length; k++) {
        top = 0;
        for (let i = 0; i < w.length; i++) { deger[i] *= 1 + R[i][k]; top += deger[i]; }
        tepe = Math.max(tepe, top); dusus = Math.min(dusus, top / tepe - 1);
    }
    return { w, risk: w.map((x, i) => v > 0 ? x * m[i] / v : 1 / w.length), oynaklik: Math.sqrt(v * 252), dusus, getiri: top - 1 };
}

/* ---------- fon seçimi ---------- */
const sade = s => (s || '').toLocaleLowerCase('tr').replace(/[çğıöşüâî]/g, c => ({ 'ç': 'c', 'ğ': 'g', 'ı': 'i', 'ö': 'o', 'ş': 's', 'ü': 'u', 'â': 'a', 'î': 'i' }[c]));
function ara(metin) {
    const q = sade(metin).trim(), soz = q.split(/\s+/).filter(Boolean);
    if (!q) return [];
    const puan = f => f.k.includes(q) ? 0 : f.k.some(k => k.startsWith(q)) ? 1 : 2;
    return listeler[tur].filter(f => !secili().some(s => s.kod === f.kod) && soz.every(s => f.metin.includes(s)))
        .map(f => [puan(f), f]).sort((a, b) => a[0] - b[0]).slice(0, 40).map(x => x[1]);
}
const kodBul = k => { k = k.trim().toUpperCase(); return listeler[tur].find(f => f.kod === k) || listeler[tur].find(f => f.bist === k); };
const mesaj = t => { $('op-mesaj').textContent = t || ''; };

async function ekle(kodlar) {
    const hedef = tur, sepet = secimler[hedef], sorun = [];
    const fonlar = [...new Set(kodlar.map(k => { const f = kodBul(k); if (!f) sorun.push(`${k}: bu türde böyle bir fon bulunamadı.`); return f; }).filter(Boolean))];
    const veriler = await Promise.all(fonlar.map(f => fetch(VERI + f.kod + '.json').then(r => r.ok ? r.json() : null).catch(() => null)));
    const seriler = veriler.map(v => ((v || {}).fiyat_grafigi || []).filter(p => p.value > 0));
    fonlar.forEach((f, i) => {
        const s = seriler[i], ad = etiket(f);
        if (s.length < 2) { sorun.push(`${ad}: fiyat verisi bulunamadı.`); return; }
        const son = s[s.length - 1].time;
        if (gunFarki(son, SON_VERI) > 15) { sorun.push(`${ad}: fiyatı ${tarih(son)} tarihinden beri güncellenmediği için eklenemiyor.`); return; }
        if (s[0].time > ayGeri(son, 12)) { sorun.push(`${ad}: ilk fiyatı ${tarih(s[0].time)}. Hesap için en az 1 yıllık geçmiş gerekiyor.`); return; }
        if (getiriler(s.filter(p => p.time >= ayGeri(son, 13)).map(p => p.value)).some(r => Math.abs(r) > 0.4)) {
            sorun.push(`${ad}: son 1 yılda fiyatında olağan dışı bir sıçrama var (pay bölünmesi, kâr dağıtımı veya büyük bir kayıp olabilir). Güvenilir hesap yapılamadığı için eklenemiyor.`); return;
        }
        if (sepet.length >= EN_FAZLA || sepet.some(x => x.kod === f.kod)) return;
        sepet.push({ kod: f.kod, bist: f.bist, ad: f.ad, cesit: f.cesit, seri: s, renk: RENK.find(r => !sepet.some(x => x.renk === r)) });
    });
    if (tur === hedef) yenile(sorun.join(' '));
}
function secimCiz() {
    const kutu = $('op-secim'), S = secili();
    kutu.innerHTML = S.map(s => `<div class="ks-yuva" style="--renk:${s.renk}">
        <div class="ust"><a class="kod" href="fon-karti.html?kod=${s.kod}" title="Fon kartını aç">${kacir(etiket(s))}</a>
        ${s.cesit ? `<span class="tur">${kacir(s.cesit)}</span>` : ''}<button class="sil" data-kod="${s.kod}" aria-label="${kacir(etiket(s))} fonunu çıkar">×</button></div>
        <div class="ad">${kacir(s.ad)}</div></div>`).join('');
    kutu.querySelectorAll('.sil').forEach(b => b.onclick = () => { secimler[tur] = secili().filter(s => s.kod !== b.dataset.kod); yenile(); });
    if (S.length < EN_FAZLA) {
        const y = document.createElement('div');
        y.className = 'ks-yuva';
        y.style.setProperty('--renk', 'var(--line)');
        y.innerHTML = `<label for="op-ara">${S.length + 1}. ${TURLER[tur][1]}${S.length >= 2 ? ' (isteğe bağlı)' : ''}</label>
            <input id="op-ara" type="text" autocomplete="off" placeholder="Fon kodu veya adı yazın…"><div class="ks-liste" hidden></div>`;
        kutu.appendChild(y);
        aramaKur(y.querySelector('input'), y.querySelector('.ks-liste'));
    }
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
        kutu.innerHTML = sonuc.length ? sonuc.map(f => `<button type="button" data-kod="${f.kod}"><b>${kacir(etiket(f))}</b>${f.cesit ? ' · ' + kacir(f.cesit) : ''}${f.acik === false ? ' · işleme kapalı' : ''}<small>${kacir(f.ad)}</small></button>`).join('')
            : `<div class="yok">Eşleşen ${TURLER[tur][1]} yok.</div>`;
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

/* ---------- sonuç ---------- */
// Sınır fon sayısıyla uyuşmalı: 2 fonda %50 her zaman yarı yarıya sonuç verir
const sinirUygun = (s, n) => s * n > 100;
function sinir() {
    const n = Math.max(2, secili().length);
    return sinirSecimi && sinirUygun(sinirSecimi, n) ? sinirSecimi : n === 2 ? 80 : 50;
}
function sonucCiz() {
    const F = secili(), p = pencere(F);
    if (!p) { mesaj('Bu fonların ortak fiyat günleri hesap için yeterli değil.'); return false; }
    const k = kovaryans(p.R), sabit = F.filter((f, i) => !(k.S[i][i] > 0));
    if (sabit.length) { mesaj(`${sabit.map(etiket).join(', ')}: fiyatı son 1 yılda hiç değişmediği için hesap yapılamıyor.`); return false; }
    const ust = sinir() / 100, model = riskEsitligi(ledoitWolf(k));
    const esit = olc(F.map(() => 1 / F.length), p.R, k.S), yeni = olc(yuvarla(sinirla(model, ust), ust), p.R, k.S);

    const oynak = i => Math.sqrt(k.S[i][i] * 252), tam = v => yuzde(v, 0);
    const sira = F.map((f, i) => i).sort((a, b) => yeni.w[b] - yeni.w[a]);
    $('op-dagilim').innerHTML = `<tr><th></th><th class="grup" colspan="2">Eşit dağılım</th><th class="grup yeni" colspan="2">Risk Eşitliği</th></tr>
        <tr><th>Fon</th><th>Pay</th><th>Risk</th><th class="yeni">Pay</th><th class="yeni">Risk</th></tr>` + sira.map(i =>
        `<tr><td><span class="ks-nokta" style="background:${F[i].renk}"></span><a href="fon-karti.html?kod=${F[i].kod}">${kacir(etiket(F[i]))}</a><small>Dalgalanma ${yuzde(oynak(i))}</small></td>
        <td>${tam(esit.w[i])}</td><td>${tam(esit.risk[i])}</td><td class="yeni pay">${tam(yeni.w[i])}</td><td class="yeni">${tam(yeni.risk[i])}</td></tr>`).join('');

    const cubuk = (ad, d) => `<div class="op-bar"><div class="b">${ad}</div><div class="s">${sira.map(i => {
        const v = Math.max(0, d[i]);
        return `<span style="width:${v * 100}%;background:${F[i].renk}" title="${kacir(etiket(F[i]))}: ${tam(d[i])}">${v >= 0.14 ? kacir(etiket(F[i])) : ''}</span>`; }).join('')}</div></div>`;
    $('op-barlar').innerHTML = `<div><h3>Eşit dağılım</h3>${cubuk('Para', esit.w)}${cubuk('Risk', esit.risk)}</div><div><h3>Risk Eşitliği</h3>${cubuk('Para', yeni.w)}${cubuk('Risk', yeni.risk)}</div>`;

    $('op-donem').textContent = `${tarih(p.bas)} – ${tarih(p.son)}. Paylar da aynı dönemin verisiyle hesaplandığı için bu sonuçlar geleceğe dair bir tahmin değildir.`;
    $('op-ozet').innerHTML = '<tr><th></th><th>Eşit dağılım</th><th class="yeni">Risk Eşitliği</th></tr>' + [
        ['Dalgalanma (yıllık)', 'düşük olması daha sakin', 'oynaklik'], ['En büyük düşüş', 'tepeden dibe kayıp', 'dusus'], ['Getiri', 'son 1 yıl', 'getiri'],
    ].map(([ad, not, a]) => `<tr><td>${ad}<small>${not}</small></td><td>${yuzde(esit[a])}</td><td class="yeni">${yuzde(yeni[a])}</td></tr>`).join('');

    const not = [], enOynak = Math.max(...F.map((f, i) => oynak(i)));
    const sakin = F.map((f, i) => i).filter(i => oynak(i) < 0.05 && oynak(i) < enOynak / 3), sakinPay = sakin.reduce((t, i) => t + yeni.w[i], 0);
    if (sakin.length && sakin.length < F.length && sakinPay >= 0.5)
        not.push(`Paranın ${tam(sakinPay)} kadarı ${sakin.map(i => kacir(etiket(F[i]))).join(' ve ')} fonuna gitti, çünkü fiyatı diğerlerine göre çok az dalgalanıyor. Bu, riski düşürür ama yükselen piyasada geride kalmaya yol açabilir.`);
    const sinirda = F.filter((f, i) => model[i] > ust + 1e-9);
    if (sinirda.length) not.push(`${sinirda.map(f => kacir(etiket(f))).join(' ve ')} ${tam(ust)} sınırına takıldı.`);
    const neden = [sinirda.length && 'pay sınırı', sakin.length && 'modelin çok sakin fonlara temkinli pay vermesi'].filter(Boolean);
    if (neden.length && Math.max(...yeni.risk) - Math.min(...yeni.risk) > 0.1)
        not.push(`Risk payları tam eşit çıkmadı. Nedeni: ${neden.join(' ve ')}.`);
    if (new Set(F.map(f => f.cesit)).size > 1)
        not.push('Seçtiğiniz emeklilik fonlarının çeşidi farklı (gönüllü, OKS, devlet katkısı). Bunlar aynı sözleşmede birlikte tutulamayabilir.');
    $('op-not').hidden = !not.length;
    $('op-not').innerHTML = not.map(t => `<li>${t}</li>`).join('');
    return true;
}
function yenile(uyari) {
    const F = secili(), n = Math.max(2, F.length), s = sinir();
    const q = new URLSearchParams({ tur });
    if (F.length) q.set('kodlar', F.map(f => f.kod).join(','));
    if (sinirSecimi) q.set('sinir', sinirSecimi);
    history.replaceState(null, '', '?' + q.toString().replace(/%2C/g, ','));
    document.querySelectorAll('#op-tur button').forEach(b => b.classList.toggle('active', b.dataset.tur === tur));
    document.querySelectorAll('#op-sinir button').forEach(b => {
        b.classList.toggle('active', +b.dataset.sinir === s);
        b.hidden = !sinirUygun(+b.dataset.sinir, n);
    });
    secimCiz();
    mesaj(uyari || (F.length === 1 ? 'Hesap için en az bir fon daha ekleyin.' : ''));
    $('op-sonuc').hidden = F.length < 2 || !sonucCiz();
}

document.querySelectorAll('#op-tur button').forEach(b => b.onclick = () => { tur = b.dataset.tur; yenile(); });
document.querySelectorAll('#op-sinir button').forEach(b => b.onclick = () => { sinirSecimi = +b.dataset.sinir; yenile(); });

const adres = new URLSearchParams(location.search);
if (TURLER[adres.get('tur')]) tur = adres.get('tur');
if ([40, 50, 60, 80, 100].includes(+adres.get('sinir'))) sinirSecimi = +adres.get('sinir');
Promise.all(Object.keys(TURLER).map(t => fetch(VERI + TURLER[t][0]).then(r => r.ok ? r.json() : []).catch(() => []).then(d => {
    listeler[t] = d.map(f => {
        const bist = (f.bist || '').toUpperCase();
        return { kod: f.kod, ad: f.ad, bist, cesit: f.cesit, acik: f.acik, k: [sade(f.kod), sade(bist)].filter(Boolean), metin: sade([f.kod, bist, f.ad].join(' ')) };
    });
}))).then(() => {
    if (!listeler[tur].length) { yenile('Fon listesi yüklenemedi. Sayfayı yenileyin.'); return; }
    const kodlar = (adres.get('kodlar') || '').split(',').filter(k => k.trim());
    if (kodlar.length) ekle(kodlar.slice(0, EN_FAZLA)); else yenile();
});
})();
"""


def yaz(anchor, page_shell, page_header, yol="docs/optimizasyon.html"):
    govde = page_header("optimizasyon.html", "Portföy Optimizasyonu", anchor) + SAYFA_GOVDE + f"<script>{SAYFA_JS.replace('__SON_VERI__', anchor.strftime('%Y-%m-%d'))}</script>"
    with open(yol, "w", encoding="utf-8") as f:
        f.write(page_shell("FONLARCA — Portföy Optimizasyonu", "optimizasyon.html", govde, extra_style=SAYFA_STIL))
    print(f"Portföy Optimizasyonu sayfası oluşturuldu: {yol}")
