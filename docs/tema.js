/* Bütün sayfaların ortak menüsü, fon araması ve açık/koyu görünüm seçimi.
   <head> içinde tema.css'ten sonra yüklenir; gövdenin başında ustMenu('sayfa.html') çağrılır. */
(function () {
const KOK = document.documentElement, ANAHTAR = 'fonlarca_tema';
try { if (localStorage.getItem(ANAHTAR) === 'koyu') KOK.dataset.tema = 'koyu'; } catch (e) {}
const koyu = KOK.dataset.tema === 'koyu';

/* --- dil: Türkçe sayfalar sitenin kökünde, İngilizceleri /en/ altında (docs/en.js, scripts/ingilizce.mjs) ---
   Ziyaretçi bir kez EN seçtiyse Türkçe adres de İngilizcesine gider; TR'ye basınca seçim geri alınır. */
const SITE_KOK = new URL('.', document.currentScript.src).href, EN = window.DIL === 'en', DIL_ANAHTAR = 'fonlarca_dil';
const digerDil = () => {
    const tam = location.href.split('#')[0], kok = SITE_KOK + (EN ? 'en/' : '');
    return tam.startsWith(kok) ? SITE_KOK + (EN ? '' : 'en/') + tam.slice(kok.length) : SITE_KOK + (EN ? '' : 'en/');
};
/* --- eski adresler: aynı sayfanın kiyasso.com'daki karşılığına gider --- */
const ESKI = ['tefas-dashboard.tarkankucuk.workers.dev', 'tarkankucuk.github.io', 'www.kiyasso.com'].includes(location.hostname);
if (ESKI) location.replace('https://kiyasso.com/' + (location.href.startsWith(SITE_KOK) ? location.href.slice(SITE_KOK.length) : ''));

try { if (!ESKI && !EN && !document.title.startsWith('Sayfa bulunamadı') && localStorage.getItem(DIL_ANAHTAR) === 'en') location.replace(digerDil()); } catch (e) {}

/* Grafikler için: renk('--ink') -> tema.css'teki değer; SERI -> sıralı seri renkleri (ilk 8'i renk körlüğüne göre sınanmış) */
const stil = {};
window.renk = ad => stil[ad] || (stil[ad] = getComputedStyle(KOK).getPropertyValue(ad).trim());
const TEMEL = koyu ? ['#338ced', '#e76624', '#00a888', '#d28e05', '#e24d8b', '#0aac23', '#9887ef', '#eb6263']
                   : ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647'];
const karis = (h, hedef, o) => '#' + [1, 3, 5].map(i => Math.round(parseInt(h.substr(i, 2), 16) * (1 - o) + hedef * o).toString(16).padStart(2, '0')).join('');
window.SERI = TEMEL.concat(TEMEL.map(h => karis(h, 0, .4)), TEMEL.map(h => karis(h, 255, .45)));
// Chart.js sayfaya hangi sırada yüklenirse yüklensin, ilk grafikten önce yazı tipi ve renkleri alsın
Object.defineProperty(window, 'Chart', { configurable: true, get: () => undefined, set(C) {
    Object.defineProperty(window, 'Chart', { value: C, writable: true, configurable: true });
    C.defaults.font.family = '"IBM Plex Sans","Segoe UI",Arial,sans-serif';
    C.defaults.color = renk('--ink-dim'); C.defaults.borderColor = renk('--satir');
} });

const IK = {
    ev: '<path d="M3 11l9-7 9 7M5 10v10h5v-6h4v6h5V10"/>', belge: '<path d="M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6"/>',
    hareket: '<path d="M3 17l6-6 4 4 8-9M15 6h6v6"/>', piyasa: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    fon: '<circle cx="12" cy="12" r="9"/><path d="M12 3v9l7 5"/>', byf: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M7 15l3-4 3 2 4-5"/>',
    emk: '<path d="M3 13a9 9 0 0 1 18 0zM12 13v6a2 2 0 0 0 4 0M12 4V3"/>', skor: '<circle cx="12" cy="9" r="6"/><path d="M9 14l-2 7 5-3 5 3-2-7"/>',
    yeni: '<path d="M12 5v14M5 12h14"/>', kars: '<path d="M12 4v16M5 8h14M5 8l-3 7h6zM19 8l-3 7h6zM8 20h8"/>',
    opt: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4"/><path d="M12 3v5M21 12h-5"/>',
    abd: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c5 6 5 12 0 18M12 3c-5 6-5 12 0 18"/>',
    arac: '<path d="M4 7h10M18 7h2M4 17h2M10 17h10"/><circle cx="16" cy="7" r="2"/><circle cx="8" cy="17" r="2"/>',
    yildiz: '<path d="m12 4 2.5 5.2 5.5.8-4 4 1 5.6-5-2.7-5 2.7 1-5.6-4-4 5.5-.8z"/>',
    canta: '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V4h6v3M3 12h18"/>', ok: '<path d="m6 9 6 6 6-6"/>',
    ara: '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/>', ay: '<path d="M20 14A8 8 0 1 1 10 4a6.5 6.5 0 0 0 10 10z"/>',
    gunes: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5 19 19M5 19l1.5-1.5M17.5 6.5 19 5"/>',
};
const ik = (ad, sinif = '') => `<svg class="ik ${sinif}" viewBox="0 0 24 24" aria-hidden="true">${IK[ad]}</svg>`;
window.ikon = ik;

/* --- ortak biçim (Python tarafı: scripts/bicim.py; ikisi birlikte değiştirilmeli) ---
   Yüzde "+%1,54", tarih "18 Ara 2026", BYF unvanında "BORSA YATIRIM FONU" -> "BYF". */
const AY_KISA = EN ? ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
                   : ['Oca', 'Şub', 'Mar', 'Nis', 'May', 'Haz', 'Tem', 'Ağu', 'Eyl', 'Eki', 'Kas', 'Ara'];
window.fSayi = (v, h = 2) => Number(v).toLocaleString('tr-TR', { minimumFractionDigits: h, maximumFractionDigits: h });
window.fYuzde = (v, h = 2) => v == null || isNaN(v) ? '—' : (v > 0 ? '+' : v < 0 ? '-' : '') + '%' + fSayi(Math.abs(v), h);
window.fTarih = t => {
    if (!t) return '—';
    const d = typeof t === 'string' ? t.slice(0, 10).split('-').map(Number) : [t.getFullYear(), t.getMonth() + 1, t.getDate()];
    return d[2] + ' ' + AY_KISA[d[1] - 1] + ' ' + d[0];
};
const BYF_RE = /\bBORSA\s+YATIRIM\s+FONU\b|\bBorsa\s+Yatırım\s+Fonu\b/gi;
window.byfKisalt = ad => String(ad || '').replace(BYF_RE, 'BYF').replace(/\bBYF\s*\(BYF\)/g, 'BYF');
const KISALTMA = new Set(['RE-PIE', 'BIST', 'BİST', 'HSYF', 'TLREF', 'TLREFK', 'HSBC', 'BBVA', 'ICBC', 'BYF']);
const KISA_KELIME = new Set('FON İŞ AK PAY GÜN YIL TEK KAR NAR GÜL BAL RAY PİL HAS ZEN CAN ADA ALA ATA ARK ARZ EGE ECE DIŞ KOÇ KOR KOZ NEV NİL ÇİP SKY SU ÜNİ YAZ TAÇ THE ONE'.split(' '));
const kucuk = s => s.replace(/İ/g, 'i').replace(/I/g, 'ı').toLocaleLowerCase('tr-TR');
/* Listelerde fon adı: 'İŞ PORTFÖY ALTIN FONU' -> 'İş Portföy Altın Fonu' (fon kartında özgün ad yazar) */
window.fonAdi = ad => byfKisalt(ad).split(/\s+/).filter(Boolean).map(w => {
    const y = w.replace(/^[().,']+|[().,']+$/g, '');
    if (y === 'VE' || y === 'İLE') return kucuk(w);
    if (KISALTMA.has(y) || /\d/.test(w) || !/[AEIİOÖUÜ]/.test(y)) return w;
    if (y.length <= 3 && !KISA_KELIME.has(y)) return w;
    let o = '', bas = true;
    for (const c of w) { o += bas ? c : kucuk(c); bas = '(-/.'.includes(c); }
    return o;
}).join(' ');

/* Menü: [ikon, ad, açıklama, adres]; adresi olmayan satır "Yakında" olarak görünür */
const MENU = {
    Piyasa: [['ev', 'Ana sayfa', 'Günün özeti', 'index.html'],
             ['hareket', 'Hareketler', 'En çok artan, azalan ve ilgi gören fonlar', 'hareketler.html'],
             ['piyasa', 'Piyasa görünümü', 'Getiri ve para akışı, fon türüne göre', 'piyasa-gorunumu.html']],
    Fonlar: [['fon', 'Yatırım fonları', 'Filtreleyin, sıralayın, inceleyin', 'fon-listeleme.html?tur=yat'],
             ['byf', 'Borsa yatırım fonları', 'Borsada işlem gören fonlar (BYF)', 'fon-listeleme.html?tur=byf'],
             ['emk', 'Emeklilik fonları', 'BES ve OKS fonları', 'fon-listeleme.html?tur=emk'],
             // Sayfası hazır olunca açılacak:
             // ['abd', 'ABD ETF’leri', 'Amerikan borsalarındaki fonlar', ''],
             ['skor', 'Kiyasso Skoru', 'Her kategorinin en iyi ve en kötü fonları', 'kategori-ozeti.html'],
             ['yeni', 'Yeni fonlar', 'Yeni açılan yatırım, borsa ve emeklilik fonları', 'yeni-fonlar.html']],
    Araçlar: [['kars', 'Fon karşılaştırma', '3 fona kadar yan yana inceleyin', 'karsilastirma.html'],
              ['opt', 'Portföy optimizasyonu', 'Fonlarınızın dağılım oranlarını görün', 'optimizasyon.html']],
};
const FAV = 'favoriler.html', PORT = 'portfoyum.html';

/* --- fon araması: kod ya da adın içindeki kelimeler. Üst menüde fonun sayfasını açar;
   `sec` verilirse (Favoriler sayfası) seçilen fonun kodu ona iletilir, `ekli(kod)` listede işaretlenir --- */
const kacis = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const sade = s => String(s || '').toLocaleLowerCase('tr').replace(/[ıçğöşü]/g, c => ({ ı: 'i', ç: 'c', ğ: 'g', ö: 'o', ş: 's', ü: 'u' }[c]));
let fonlar = null;
const al = yol => fetch('data/fon-kartlari/' + yol).then(r => r.ok ? r.json() : []).catch(() => []);
const yukle = () => fonlar || (fonlar = Promise.all([al('_index.json'), al('_byf_index.json'), al('_emk_index.json')]).then(l => {
    if (!l[0].length) fonlar = null;      // bağlantı koptuysa sonraki yazışta yeniden denenir
    return l.flatMap((liste, i) => liste.map(f => ({
        kod: f.kod, goster: f.bist || f.kod, ad: fonAdi(f.ad),
        not: i === 1 ? 'BYF' : i === 2 ? 'Emeklilik' : f.acik === false ? 'TEFAS’a kapalı' : '',
        k: [sade(f.bist || f.kod), sade(f.kod)], a: ' ' + sade(f.ad).replace(/[^a-z0-9&]+/g, ' ') })));
}));
window.fonArama = function (giris, sonuc, sec, ekli) {
    let sira = 0;
    async function ara() {
        const q = sade(giris.value).trim(), no = ++sira;
        if (!q) { sonuc.hidden = true; return; }
        const liste = await yukle();
        if (no !== sira) return;
        const kelime = q.split(/\s+/);
        const puan = f => f.k.includes(q) ? 0 : f.k.some(k => k.startsWith(q)) ? 1 : kelime.every(w => f.a.includes(' ' + w)) ? (f.not.startsWith('TEFAS') ? 3 : 2) : 9;
        const bulunan = liste.map(f => [puan(f), f]).filter(x => x[0] < 9).sort((a, b) => a[0] - b[0]).slice(0, 12);
        sonuc.innerHTML = bulunan.map(([, f], i) => `<a href="fon/${encodeURIComponent(f.kod)}/" data-kod="${kacis(f.kod)}" aria-selected="${i === 0}"><b>${kacis(f.goster)}</b>${f.not ? `<i>${f.not}</i>` : ''}${ekli && ekli(f.kod) ? '<i>Favorilerde</i>' : ''}<small>${kacis(f.ad)}</small></a>`).join('')
            || `<p>${liste.length ? 'Bu kod veya adda fon bulunamadı.' : 'Fon listesi yüklenemedi. Bağlantınızı kontrol edip yeniden deneyin.'}</p>`;
        sonuc.hidden = false;
    }
    giris.addEventListener('focus', () => { yukle(); if (giris.value) ara(); });
    giris.addEventListener('input', ara);
    giris.addEventListener('keydown', async e => {
        const s = [...sonuc.querySelectorAll('a')], i = s.findIndex(a => a.getAttribute('aria-selected') === 'true');
        if (e.key === 'Enter') {
            e.preventDefault();
            await ara();
            const hedef = sonuc.querySelectorAll('a')[Math.max(i, 0)];
            if (giris.value.trim() && hedef) { if (sec) sec(hedef.dataset.kod); else location.href = hedef.href; }
        } else if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && s.length) {
            e.preventDefault();
            const y = (i + (e.key === 'ArrowDown' ? 1 : -1) + s.length) % s.length;
            s.forEach((a, n) => a.setAttribute('aria-selected', n === y));
            s[y].scrollIntoView({ block: 'nearest' });
        }
    });
    if (sec) sonuc.addEventListener('click', e => { const a = e.target.closest('a'); if (a && !e.ctrlKey && !e.metaKey) { e.preventDefault(); sec(a.dataset.kod); } });
    document.addEventListener('click', e => { if (!giris.parentElement.contains(e.target)) sonuc.hidden = true; });
    document.addEventListener('keydown', e => { if (e.key === 'Escape') sonuc.hidden = true; });
};

window.ustMenu = function (etkin) {
    const sayfa = adres => adres.split('?')[0];
    const grup = etkin === 'fon-karti.html' ? 'Fonlar' : Object.keys(MENU).find(g => MENU[g].some(m => sayfa(m[3]) === etkin));
    // Fon listesinin üç satırı aynı sayfaya gider; hangisinde olduğumuzu ?tur= söyler
    const burasi = adres => sayfa(adres) === etkin
        && (!adres.includes('?') || (new URLSearchParams(location.search).get('tur') || 'yat') === adres.split('tur=')[1]);
    const icerik = g => MENU[g].map(([i, ad, acik, adres]) => {
        const ic = `${ik(i)}<span><b>${ad}${adres ? '' : '<em>Yakında</em>'}</b><small>${acik}</small></span>`;
        return adres ? `<a href="${adres}"${burasi(adres) ? ' aria-current="page"' : ''}>${ic}</a>` : `<div class="yakin">${ic}</div>`;
    }).join('');
    const bag = (adres, i, ad) => `<a class="ust-d${adres === etkin ? ' etkin' : ''}" href="${adres}" title="${ad}">${ik(i)}<span class="yz">${ad}</span></a>`;
    const alt = (g, i) => `<button type="button" data-grup="${g}" aria-expanded="false" class="${g === grup ? 'etkin' : ''}">${ik(i)}${g}</button>`;
    const altBag = (adres, i, ad) => `<a href="${adres}" class="${adres === etkin ? 'etkin' : ''}">${ik(i)}${ad}</a>`;
    const gorunum = koyu ? 'Açık görünüme geç' : 'Koyu görünüme geç';
    document.currentScript.insertAdjacentHTML('beforebegin', `
<header class="ust-bar"><div class="ust-ic">
  <a class="ust-logo" href="index.html" aria-label="Kiyasso ana sayfa"><svg class="ust-tam" aria-hidden="true" viewBox="-2 -106 531.2 137"><g transform="translate(-10.9 -104.35) scale(1.087)"><rect x="10" y="4" width="21" height="92" rx="5" fill="currentColor"/><path d="M81 15 L50 50 L81 85" fill="none" stroke="var(--altin)" stroke-width="22" stroke-linecap="round" stroke-linejoin="round"/></g><path d="M117.41 0V-74.38H136.45V0ZM107 -60.14V-74.38H136.45V-60.14ZM124.4 -83.29Q118.78 -83.29 116.11 -86.23Q113.44 -89.18 113.44 -93.7Q113.44 -98.22 116.11 -101.1Q118.78 -103.97 124.4 -103.97Q130.01 -103.97 132.62 -101.1Q135.22 -98.22 135.22 -93.7Q135.22 -89.18 132.62 -86.23Q130.01 -83.29 124.4 -83.29Z" fill="currentColor"/><path d="M153.18 29.32V13.01H167.15Q171.12 13.01 173.79 11.99Q176.47 10.96 178.25 8.7Q180.03 6.44 180.99 2.47L200.99 -74.38H219.21L197.15 6.58Q194.96 14.93 190.99 19.93Q187.01 24.93 180.78 27.12Q174.55 29.32 165.37 29.32ZM176.33 -1.64V-16.71H192.22V-1.64ZM169.89 -1.64 145.78 -74.38H164.96L187.84 -1.64Z" fill="currentColor"/><path d="M274.42 0V-22.05H271.27V-46.58Q271.27 -53.01 268.12 -56.16Q264.97 -59.32 258.4 -59.32Q254.97 -59.32 250.18 -59.18Q245.38 -59.04 240.52 -58.84Q235.66 -58.63 231.82 -58.36V-74.52Q234.97 -74.79 238.95 -75.07Q242.92 -75.34 247.1 -75.41Q251.27 -75.48 254.97 -75.48Q266.48 -75.48 274.08 -72.47Q281.68 -69.45 285.59 -63.01Q289.49 -56.58 289.49 -46.16V0ZM250.45 1.92Q242.37 1.92 236.27 -0.96Q230.18 -3.84 226.82 -9.18Q223.47 -14.52 223.47 -22.05Q223.47 -30.27 227.51 -35.48Q231.55 -40.68 238.88 -43.29Q246.21 -45.89 256.07 -45.89H273.33V-34.52H255.79Q249.22 -34.52 245.73 -31.3Q242.23 -28.08 242.23 -23.01Q242.23 -17.95 245.73 -14.79Q249.22 -11.64 255.79 -11.64Q259.77 -11.64 263.12 -13.08Q266.48 -14.52 268.74 -18.01Q271 -21.51 271.27 -27.53L275.93 -22.19Q275.25 -14.38 272.16 -9.04Q269.08 -3.7 263.67 -0.89Q258.26 1.92 250.45 1.92Z" fill="currentColor"/><path class="s1" d="M333.89 2.33Q318.55 2.33 309.85 -4.18Q301.15 -10.68 300.74 -22.19H317.86Q318.27 -18.36 322.11 -15.21Q325.95 -12.05 334.16 -12.05Q341.01 -12.05 345.05 -14.52Q349.1 -16.99 349.1 -21.23Q349.1 -24.93 346.01 -27.12Q342.93 -29.32 335.53 -30L328.96 -30.68Q316.49 -32.05 309.78 -37.81Q303.07 -43.56 303.07 -53.15Q303.07 -60.82 306.9 -66.03Q310.74 -71.23 317.52 -73.9Q324.3 -76.58 333.07 -76.58Q346.77 -76.58 355.26 -70.55Q363.75 -64.52 364.16 -52.88H347.04Q346.77 -56.71 343.21 -59.45Q339.64 -62.19 332.93 -62.19Q326.9 -62.19 323.62 -59.86Q320.33 -57.53 320.33 -53.84Q320.33 -50.27 323 -48.36Q325.67 -46.44 331.7 -45.75L338.27 -45.07Q351.42 -43.7 358.89 -37.81Q366.36 -31.92 366.36 -21.92Q366.36 -14.52 362.32 -9.11Q358.27 -3.7 351.01 -0.68Q343.75 2.33 333.89 2.33Z"/><path class="s2" d="M406.51 2.33Q391.16 2.33 382.47 -4.18Q373.77 -10.68 373.36 -22.19H390.48Q390.89 -18.36 394.73 -15.21Q398.56 -12.05 406.78 -12.05Q413.63 -12.05 417.67 -14.52Q421.71 -16.99 421.71 -21.23Q421.71 -24.93 418.63 -27.12Q415.55 -29.32 408.15 -30L401.58 -30.68Q389.11 -32.05 382.4 -37.81Q375.68 -43.56 375.68 -53.15Q375.68 -60.82 379.52 -66.03Q383.36 -71.23 390.14 -73.9Q396.92 -76.58 405.68 -76.58Q419.38 -76.58 427.88 -70.55Q436.37 -64.52 436.78 -52.88H419.66Q419.38 -56.71 415.82 -59.45Q412.26 -62.19 405.55 -62.19Q399.52 -62.19 396.23 -59.86Q392.95 -57.53 392.95 -53.84Q392.95 -50.27 395.62 -48.36Q398.29 -46.44 404.32 -45.75L410.89 -45.07Q424.04 -43.7 431.51 -37.81Q438.97 -31.92 438.97 -21.92Q438.97 -14.52 434.93 -9.11Q430.89 -3.7 423.63 -0.68Q416.37 2.33 406.51 2.33Z"/><path d="M486.66 2.6Q476.79 2.6 469.26 -0.55Q461.73 -3.7 456.52 -9.11Q451.32 -14.52 448.64 -21.37Q445.97 -28.22 445.97 -35.62V-38.49Q445.97 -46.16 448.78 -53.08Q451.59 -60 456.86 -65.41Q462.14 -70.82 469.67 -73.9Q477.21 -76.99 486.66 -76.99Q496.11 -76.99 503.64 -73.9Q511.18 -70.82 516.45 -65.41Q521.73 -60 524.47 -53.08Q527.21 -46.16 527.21 -38.49V-35.62Q527.21 -28.22 524.53 -21.37Q521.86 -14.52 516.66 -9.11Q511.45 -3.7 503.92 -0.55Q496.38 2.6 486.66 2.6ZM486.66 -13.7Q493.64 -13.7 498.44 -16.78Q503.23 -19.86 505.7 -25.14Q508.16 -30.41 508.16 -37.12Q508.16 -43.97 505.63 -49.25Q503.1 -54.52 498.23 -57.6Q493.37 -60.68 486.66 -60.68Q479.95 -60.68 475.08 -57.6Q470.22 -54.52 467.62 -49.25Q465.01 -43.97 465.01 -37.12Q465.01 -30.41 467.55 -25.14Q470.08 -19.86 474.88 -16.78Q479.67 -13.7 486.66 -13.7Z" fill="currentColor"/></svg><img src="${SITE_KOK}icon-192.png" alt=""></a>
  ${Object.keys(MENU).map(g => `<div class="ust-grup"><button type="button" class="ust-d${g === grup ? ' etkin' : ''}" data-grup="${g}" aria-expanded="false">${g}${ik('ok', 'ok')}</button></div>`).join('')}
  <div class="ust-ara">${ik('ara')}<input id="ust-ara" type="text" placeholder="Fon kodu veya adı" aria-label="Fon ara" autocomplete="off" spellcheck="false"><div class="ust-sonuc" id="ust-sonuc" hidden></div></div>
  ${bag(FAV, 'yildiz', 'Favoriler')}${bag(PORT, 'canta', 'Portföyüm')}
  <div class="ust-dil" role="group" aria-label="Dil / Language">${[['tr', 'TR', 'Türkçe'], ['en', 'EN', 'English']].map(([d, k, ad]) =>
        (d === 'en') === EN ? `<b aria-current="true">${k}</b>` : `<a href="${digerDil()}" data-dil="${d}" lang="${d}" title="${ad}">${k}</a>`).join('')}</div>
  <button type="button" class="ust-d" id="ust-tema" title="${gorunum}" aria-label="${gorunum}">${ik(koyu ? 'gunes' : 'ay')}</button>
</div></header>
<div class="alt-acilir" id="alt-acilir" hidden></div>
<nav class="alt-menu" aria-label="Menü">${alt('Piyasa', 'piyasa')}${alt('Fonlar', 'fon')}${alt('Araçlar', 'arac')}${altBag(FAV, 'yildiz', 'Favoriler')}${altBag(PORT, 'canta', 'Portföyüm')}</nav>`);

    // Logo: "s" harfleri ziyarette bir kez, sonra üzerine gelindiğinde yer değiştirir (hareketi kapatanlarda durur)
    const logo = document.querySelector('.ust-logo');
    const oynat = () => logo.classList.add('oyna');
    logo.addEventListener('mouseenter', oynat);
    logo.addEventListener('animationend', e => { if (e.animationName === 'logo-s2') logo.classList.remove('oyna'); });
    try { if (!sessionStorage.getItem('kiyasso_logo')) { sessionStorage.setItem('kiyasso_logo', '1'); oynat(); } } catch (e) {}

    // Her sayfanın altındaki bilgi bağlantıları (scripts/bilgi_sayfalari.py)
    document.addEventListener('DOMContentLoaded', () => {
        const s = document.querySelector('.sayfa');
        if (s) s.insertAdjacentHTML('beforeend', `<footer class="alt-bilgi"><nav aria-label="Site bilgileri">${[['rehber', 'Rehber'], ['sozluk', 'Sözlük'], ['hakkimizda', 'Hakkımızda'], ['yontem', 'Yöntem'], ['gizlilik', 'Gizlilik']]
            .map(([a, ad]) => `<a href="${a}.html"${etkin === a + '.html' ? ' aria-current="page"' : ''}>${ad}</a>`).join('')}</nav><span>Bilgi amaçlıdır, yatırım tavsiyesi değildir.</span></footer>`);
    });

    const altKutu = document.getElementById('alt-acilir');
    const giris = document.getElementById('ust-ara'), sonuc = document.getElementById('ust-sonuc');
    const kapat = () => {
        document.querySelectorAll('.ust-bar .acilir').forEach(a => a.remove());
        document.querySelectorAll('[data-grup]').forEach(b => b.setAttribute('aria-expanded', 'false'));
        altKutu.hidden = true;
    };
    document.querySelectorAll('[data-grup]').forEach(b => b.addEventListener('click', () => {
        const acikti = b.getAttribute('aria-expanded') === 'true';
        kapat();
        if (acikti) return;
        b.setAttribute('aria-expanded', 'true');
        const kutu = `<div class="acilir">${icerik(b.dataset.grup)}</div>`;
        if (b.closest('.alt-menu')) { altKutu.innerHTML = kutu; altKutu.hidden = false; }
        else b.insertAdjacentHTML('afterend', kutu);
    }));
    document.addEventListener('click', e => {
        if (!e.target.closest('[data-grup],.acilir')) kapat();
    });
    document.addEventListener('keydown', e => { if (e.key === 'Escape') kapat(); });
    window.addEventListener('pageshow', kapat);
    document.getElementById('ust-tema').addEventListener('click', () => {
        try { localStorage.setItem(ANAHTAR, koyu ? 'acik' : 'koyu'); } catch (e) {}
        location.reload();
    });

    document.querySelector('[data-dil]').addEventListener('click', e => {
        try { localStorage.setItem(DIL_ANAHTAR, e.currentTarget.dataset.dil); } catch (x) {}
        e.currentTarget.href = digerDil();      // adres, sayfada yapılan seçimlerle değişmiş olabilir (?tur=, ?kodlar=)
    });
    fonArama(giris, sonuc);
};
})();
