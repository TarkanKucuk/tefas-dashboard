"""Portföy Optimizasyonu sayfası (docs/optimizasyon.html) için HTML/JS üretimi.

Model: Risk Eşitliği (equal risk contribution). Fonların son 1 yıllık günlük getirilerinden
Ledoit-Wolf ile düzeltilmiş kovaryans bulunur; her fonun toplam riske katkısını eşitleyen paylar
hesaplanır. Üst sınırı aşan pay sınıra çekilir, kalanı diğer fonlara orantılı dağıtılır.
Geçmiş getiri paylara girmez. Sonuç, eşit dağılımla yan yana ve seçim sırasıyla gösterilir; hiçbir sütun öne çıkarılmaz. Yatırım fonu, BYF ve emeklilik fonu sepetleri birbirine karışmaz.

Sayfa kendi verisini tarayıcıda fon kartı JSON'larından okur; burada hesap yapılmaz.
Adres: optimizasyon.html?tur=yat|byf|emk&kodlar=TTE,TTA,BGP"""

from __future__ import annotations

import uyari
from karsilastirma_sayfasi import SAYFA_STIL as ORTAK_STIL

SAYFA_STIL = ORTAK_STIL + """
.ks-secim { grid-template-columns:repeat(auto-fill,minmax(250px,1fr)); }
.op-tablo { width:100%; border-collapse:collapse; table-layout:fixed; margin-top:12px; }
.op-tablo th { color:var(--ink); font-size:15px; font-weight:600; text-align:center; vertical-align:bottom; padding:8px 6px; border-bottom:1px solid var(--line); }
.op-tablo th:first-child { width:46%; text-align:left; }
.op-tablo td { padding:13px 6px; border-bottom:1px solid var(--satir); text-align:center; color:var(--ink); font-size:22px; font-weight:600; }
.op-tablo td:first-child { text-align:left; font-size:16px; font-weight:400; }
.op-tablo a { color:var(--ink); font-weight:700; text-decoration:none; } .op-tablo a:hover { text-decoration:underline; }
.op-tablo small { display:block; color:var(--ink-dim); font-size:12.5px; line-height:1.4; margin-top:2px; }
.op-not { margin:14px 0 0; font-size:16px; line-height:1.55; }
@media (max-width:760px) {
    .ks-secim { grid-template-columns:minmax(0,1fr); }
}
"""

SAYFA_GOVDE = """
<div class="ks">
<div class="card">
    <h2>Fonları seçin</h2>
    <div class="alt">2 ile 5 arasında fon seçin. Fiyat oynaklığına göre hesaplanan ağırlıklar, eşit dağılımla yan yana gösterilir.</div>
    <div class="op-tur" id="op-tur">
        <button class="ks-btn" data-tur="yat">Yatırım Fonları</button>
        <button class="ks-btn" data-tur="byf">Borsa Yatırım Fonları</button>
        <button class="ks-btn" data-tur="emk">Emeklilik Fonları</button>
    </div>
    <div class="ks-secim" id="op-secim"></div>
    <div class="ks-mesaj" id="op-mesaj" role="status"></div>
</div>

<div class="card" id="op-sonuc" hidden>
    <h2>Hesaplama sonucu</h2>
    <table class="op-tablo"><thead><tr><th>Fon</th><th>Oynaklığa göre</th><th>Eşit dağılım</th></tr></thead><tbody id="op-liste"></tbody></table>
    <p class="op-not">Bu hesap yalnızca son 1 yılın fiyat oynaklığını kullanır. Getiriyi, ücreti ve kişisel durumunuzu dikkate almaz.</p>
</div>

<div class="card ks-dip">
    <b>Hesap nasıl yapılıyor?</b> Son 1 yılda fiyatı çok dalgalanan fonun ağırlığı daha düşük, az dalgalananın daha yüksek çıkar. İkiden fazla fonda, fonların birlikte ne kadar dalgalandığı da hesaba girer.
    Bir fonun ağırlığı %80’i geçmez. Geçmiş veriler geleceğin göstergesi değildir.
</div>
</div>
"""

SAYFA_JS = r"""
(function () {
const VERI = 'data/fon-kartlari/';
const EN_FAZLA = 5, EN_FAZLA_PAY = 0.8;
const SON_VERI = '__SON_VERI__';
const RENK = SERI;
const TURLER = { yat: ['_index.json', 'yatırım fonu'], byf: ['_byf_index.json', 'BYF'], emk: ['_emk_index.json', 'emeklilik fonu'] };
const $ = id => document.getElementById(id);
const kacir = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const tarih = iso => fTarih(iso);

const listeler = { yat: [], byf: [], emk: [] };
const secimler = { yat: [], byf: [], emk: [] };      // her tür kendi sepetini korur
let tur = 'yat';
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
        <div class="ust"><a class="kod" href="fon/${s.kod}/" title="Fon kartını aç">${kacir(etiket(s))}</a>
        ${s.cesit ? `<span class="tur">${kacir(s.cesit)}</span>` : ''}<button class="sil" data-kod="${s.kod}" aria-label="${kacir(etiket(s))} fonunu çıkar">×</button></div>
        <div class="ad">${kacir(fonAdi(s.ad))}</div></div>`).join('');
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
        kutu.innerHTML = sonuc.length ? sonuc.map(f => `<button type="button" data-kod="${f.kod}"><b>${kacir(etiket(f))}</b>${f.cesit ? ' · ' + kacir(f.cesit) : ''}${f.tasfiye ? ' · ' + f.tasfiye.toLocaleLowerCase('tr') : f.acik === false ? ' · işleme kapalı' : ''}<small>${kacir(fonAdi(f.ad))}</small></button>`).join('')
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
function sonucCiz() {
    const F = secili(), p = pencere(F);
    if (!p) { mesaj('Bu fonların ortak fiyat günleri hesap için yeterli değil.'); return false; }
    const k = kovaryans(p.R), sabit = F.filter((f, i) => !(k.S[i][i] > 0));
    if (sabit.length) { mesaj(`${sabit.map(etiket).join(', ')}: fiyatı son 1 yılda hiç değişmediği için hesap yapılamıyor.`); return false; }
    const w = yuvarla(sinirla(riskEsitligi(ledoitWolf(k)), EN_FAZLA_PAY), EN_FAZLA_PAY);
    // Seçim sırası korunur; iki sütun aynı yazı ve renkle yazılır, biri öne çıkmaz
    const esit = 100 / F.length;
    $('op-liste').innerHTML = F.map((f, i) => `<tr><td><a href="fon/${f.kod}/">${kacir(etiket(f))}</a><small>${kacir(fonAdi(f.ad))}</small></td>
        <td>%${Math.round(w[i] * 100)}</td><td>%${fSayi(esit, Number.isInteger(esit) ? 0 : 1)}</td></tr>`).join('');
    return true;
}
function yenile(uyari) {
    const F = secili();
    const q = new URLSearchParams({ tur });
    if (F.length) q.set('kodlar', F.map(f => f.kod).join(','));
    history.replaceState(null, '', '?' + q.toString().replace(/%2C/g, ','));
    document.querySelectorAll('#op-tur button').forEach(b => b.classList.toggle('active', b.dataset.tur === tur));
    secimCiz();
    mesaj(uyari || (F.length === 1 ? 'Hesap için en az bir fon daha ekleyin.' : ''));
    $('op-sonuc').hidden = F.length < 2 || !sonucCiz();
}

document.querySelectorAll('#op-tur button').forEach(b => b.onclick = () => { tur = b.dataset.tur; yenile(); });

const adres = new URLSearchParams(location.search);
if (TURLER[adres.get('tur')]) tur = adres.get('tur');
Promise.all(Object.keys(TURLER).map(t => fetch(VERI + TURLER[t][0]).then(r => r.ok ? r.json() : []).catch(() => []).then(d => {
    listeler[t] = d.map(f => {
        const bist = (f.bist || '').toUpperCase();
        return { kod: f.kod, ad: f.ad, bist, cesit: f.cesit, acik: f.acik, tasfiye: f.tasfiye, k: [sade(f.kod), sade(bist)].filter(Boolean), metin: sade([f.kod, bist, f.ad].join(' ')) };
    });
}))).then(() => {
    if (!listeler[tur].length) { yenile('Fon listesi yüklenemedi. Sayfayı yenileyin.'); return; }
    const kodlar = (adres.get('kodlar') || '').split(',').filter(k => k.trim());
    if (kodlar.length) ekle(kodlar.slice(0, EN_FAZLA)); else yenile();
});
})();
"""


def yaz(anchor, page_shell, page_header, yol="docs/optimizasyon.html"):
    govde = page_header("optimizasyon.html", "Portföy Optimizasyonu", anchor, alt="Seçtiğiniz fonların ağırlığını son 1 yılın oynaklığına göre hesaplar. Getiriyi hesaba katmaz.") + SAYFA_GOVDE + uyari.SPK_KUTU + f"<script>{SAYFA_JS.replace('__SON_VERI__', anchor.strftime('%Y-%m-%d'))}</script>"
    with open(yol, "w", encoding="utf-8") as f:
        f.write(page_shell("Portföy Optimizasyonu: Fon Ağırlığı Hesaplama | Kiyasso", "optimizasyon.html", govde, extra_style=SAYFA_STIL, pencere=uyari.pencere("agirlik")))
    print(f"Portföy Optimizasyonu sayfası oluşturuldu: {yol}")
