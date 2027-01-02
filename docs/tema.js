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
    emk: '<path d="M3 13a9 9 0 0 1 18 0zM12 13v6a2 2 0 0 0 4 0M12 4V3"/>', skor: '<path d="M4 18a9 9 0 1 1 16 0M12 15l4-5"/><circle cx="12" cy="15" r="1.5"/>',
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
             ['skor', 'Kiyasso Skoru', 'Fonların kendi kategorisindeki yeri', 'kiyasso-skoru.html'],
             ['yeni', 'Yeni fonlar', 'Yeni açılan yatırım, borsa ve emeklilik fonları', 'yeni-fonlar.html']],
    Araçlar: [['kars', 'Fon karşılaştırma', '3 fona kadar yan yana inceleyin', 'karsilastirma.html'],
              ['opt', 'Portföy Optimizasyonu', 'Fon ağırlıklarını oynaklığa göre hesaplayın', 'optimizasyon.html']],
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
        not: i === 1 ? 'BYF' : i === 2 ? 'Emeklilik' : f.tasfiye ? f.tasfiye : f.acik === false ? 'TEFAS’a kapalı' : '',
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
        const puan = f => f.k.includes(q) ? 0 : f.k.some(k => k.startsWith(q)) ? 1 : kelime.every(w => f.a.includes(' ' + w)) ? (/^TEFAS|^Tasfiye/.test(f.not) ? 3 : 2) : 9;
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

/* SPK uyarı penceresi (scripts/uyari.py). "Okudum" denene kadar sayfanın önünü tamamen kapatır; Esc ya da dışarı tıklamak geçmez.
   Onay sessionStorage'da durur: yalnızca bu ziyaret boyunca geçerlidir ve her sayfanın kendi anahtarı vardır.
   Sayfanın içeriği HTML'de olduğu gibi kalır, arama motorları okuyabilir. */
window.uyariPenceresi = function (anahtar) {
    const ad = 'kiyasso_uyari_' + anahtar, kutu = document.getElementById('uyari'), kok = document.documentElement;
    try { if (sessionStorage.getItem(ad)) return; } catch (e) {}
    const arka = kapali => { for (const e of document.body.children) if (e !== kutu && e.tagName !== 'SCRIPT') e.inert = kapali; };
    const izle = new MutationObserver(() => arka(true));     // sayfa yüklenirken eklenen bölümler de kapansın
    kutu.hidden = false; kok.classList.add('uyari-acik'); arka(true);
    izle.observe(document.body, { childList: true });
    kutu.focus();
    document.getElementById('uyari-tamam').addEventListener('click', () => {
        try { sessionStorage.setItem(ad, '1'); } catch (e) {}
        izle.disconnect(); kutu.hidden = true; kok.classList.remove('uyari-acik'); arka(false); scrollTo(0, 0);
    });
};

// Menü anahtarları dosya adıdır; bağlantılar uzantısız asıl adrese gider ki her tıklamada yönlendirme olmasın
const kisa = adres => adres.replace(/^index\.html/, './').replace('.html', '');

window.ustMenu = function (etkin) {
    const sayfa = adres => adres.split('?')[0];
    const grup = etkin === 'fon-karti.html' ? 'Fonlar' : Object.keys(MENU).find(g => MENU[g].some(m => sayfa(m[3]) === etkin));
    // Fon listesinin üç satırı aynı sayfaya gider; hangisinde olduğumuzu ?tur= söyler
    const burasi = adres => sayfa(adres) === etkin
        && (!adres.includes('?') || (new URLSearchParams(location.search).get('tur') || 'yat') === adres.split('tur=')[1]);
    const icerik = g => MENU[g].map(([i, ad, acik, adres]) => {
        const ic = `${ik(i)}<span><b>${ad}${adres ? '' : '<em>Yakında</em>'}</b><small>${acik}</small></span>`;
        return adres ? `<a href="${kisa(adres)}"${burasi(adres) ? ' aria-current="page"' : ''}>${ic}</a>` : `<div class="yakin">${ic}</div>`;
    }).join('');
    const bag = (adres, i, ad) => `<a class="ust-d${adres === etkin ? ' etkin' : ''}" href="${kisa(adres)}" title="${ad}">${ik(i)}<span class="yz">${ad}</span></a>`;
    const alt = (g, i) => `<button type="button" data-grup="${g}" aria-expanded="false" class="${g === grup ? 'etkin' : ''}">${ik(i)}${g}</button>`;
    const altBag = (adres, i, ad) => `<a href="${kisa(adres)}" class="${adres === etkin ? 'etkin' : ''}">${ik(i)}${ad}</a>`;
    const gorunum = koyu ? 'Açık görünüme geç' : 'Koyu görünüme geç';
    const LOGO = `<g transform="translate(-10.9 -104.35) scale(1.087)"><rect x="10" y="4" width="21" height="92" rx="5" fill="currentColor"/><path d="M81 15 L50 50 L81 85" fill="none" stroke="var(--altin)" stroke-width="22" stroke-linecap="round" stroke-linejoin="round"/></g><path d="M117.41 0V-74.38H136.45V0ZM107 -60.14V-74.38H136.45V-60.14ZM124.4 -83.29Q118.78 -83.29 116.11 -86.23Q113.44 -89.18 113.44 -93.7Q113.44 -98.22 116.11 -101.1Q118.78 -103.97 124.4 -103.97Q130.01 -103.97 132.62 -101.1Q135.22 -98.22 135.22 -93.7Q135.22 -89.18 132.62 -86.23Q130.01 -83.29 124.4 -83.29Z" fill="currentColor"/><path d="M153.18 29.32V13.01H167.15Q171.12 13.01 173.79 11.99Q176.47 10.96 178.25 8.7Q180.03 6.44 180.99 2.47L200.99 -74.38H219.21L197.15 6.58Q194.96 14.93 190.99 19.93Q187.01 24.93 180.78 27.12Q174.55 29.32 165.37 29.32ZM176.33 -1.64V-16.71H192.22V-1.64ZM169.89 -1.64 145.78 -74.38H164.96L187.84 -1.64Z" fill="currentColor"/><path d="M274.42 0V-22.05H271.27V-46.58Q271.27 -53.01 268.12 -56.16Q264.97 -59.32 258.4 -59.32Q254.97 -59.32 250.18 -59.18Q245.38 -59.04 240.52 -58.84Q235.66 -58.63 231.82 -58.36V-74.52Q234.97 -74.79 238.95 -75.07Q242.92 -75.34 247.1 -75.41Q251.27 -75.48 254.97 -75.48Q266.48 -75.48 274.08 -72.47Q281.68 -69.45 285.59 -63.01Q289.49 -56.58 289.49 -46.16V0ZM250.45 1.92Q242.37 1.92 236.27 -0.96Q230.18 -3.84 226.82 -9.18Q223.47 -14.52 223.47 -22.05Q223.47 -30.27 227.51 -35.48Q231.55 -40.68 238.88 -43.29Q246.21 -45.89 256.07 -45.89H273.33V-34.52H255.79Q249.22 -34.52 245.73 -31.3Q242.23 -28.08 242.23 -23.01Q242.23 -17.95 245.73 -14.79Q249.22 -11.64 255.79 -11.64Q259.77 -11.64 263.12 -13.08Q266.48 -14.52 268.74 -18.01Q271 -21.51 271.27 -27.53L275.93 -22.19Q275.25 -14.38 272.16 -9.04Q269.08 -3.7 263.67 -0.89Q258.26 1.92 250.45 1.92Z" fill="currentColor"/><path class="s1" d="M333.89 2.33Q318.55 2.33 309.85 -4.18Q301.15 -10.68 300.74 -22.19H317.86Q318.27 -18.36 322.11 -15.21Q325.95 -12.05 334.16 -12.05Q341.01 -12.05 345.05 -14.52Q349.1 -16.99 349.1 -21.23Q349.1 -24.93 346.01 -27.12Q342.93 -29.32 335.53 -30L328.96 -30.68Q316.49 -32.05 309.78 -37.81Q303.07 -43.56 303.07 -53.15Q303.07 -60.82 306.9 -66.03Q310.74 -71.23 317.52 -73.9Q324.3 -76.58 333.07 -76.58Q346.77 -76.58 355.26 -70.55Q363.75 -64.52 364.16 -52.88H347.04Q346.77 -56.71 343.21 -59.45Q339.64 -62.19 332.93 -62.19Q326.9 -62.19 323.62 -59.86Q320.33 -57.53 320.33 -53.84Q320.33 -50.27 323 -48.36Q325.67 -46.44 331.7 -45.75L338.27 -45.07Q351.42 -43.7 358.89 -37.81Q366.36 -31.92 366.36 -21.92Q366.36 -14.52 362.32 -9.11Q358.27 -3.7 351.01 -0.68Q343.75 2.33 333.89 2.33Z"/><path class="s2" d="M406.51 2.33Q391.16 2.33 382.47 -4.18Q373.77 -10.68 373.36 -22.19H390.48Q390.89 -18.36 394.73 -15.21Q398.56 -12.05 406.78 -12.05Q413.63 -12.05 417.67 -14.52Q421.71 -16.99 421.71 -21.23Q421.71 -24.93 418.63 -27.12Q415.55 -29.32 408.15 -30L401.58 -30.68Q389.11 -32.05 382.4 -37.81Q375.68 -43.56 375.68 -53.15Q375.68 -60.82 379.52 -66.03Q383.36 -71.23 390.14 -73.9Q396.92 -76.58 405.68 -76.58Q419.38 -76.58 427.88 -70.55Q436.37 -64.52 436.78 -52.88H419.66Q419.38 -56.71 415.82 -59.45Q412.26 -62.19 405.55 -62.19Q399.52 -62.19 396.23 -59.86Q392.95 -57.53 392.95 -53.84Q392.95 -50.27 395.62 -48.36Q398.29 -46.44 404.32 -45.75L410.89 -45.07Q424.04 -43.7 431.51 -37.81Q438.97 -31.92 438.97 -21.92Q438.97 -14.52 434.93 -9.11Q430.89 -3.7 423.63 -0.68Q416.37 2.33 406.51 2.33Z"/><path d="M486.66 2.6Q476.79 2.6 469.26 -0.55Q461.73 -3.7 456.52 -9.11Q451.32 -14.52 448.64 -21.37Q445.97 -28.22 445.97 -35.62V-38.49Q445.97 -46.16 448.78 -53.08Q451.59 -60 456.86 -65.41Q462.14 -70.82 469.67 -73.9Q477.21 -76.99 486.66 -76.99Q496.11 -76.99 503.64 -73.9Q511.18 -70.82 516.45 -65.41Q521.73 -60 524.47 -53.08Q527.21 -46.16 527.21 -38.49V-35.62Q527.21 -28.22 524.53 -21.37Q521.86 -14.52 516.66 -9.11Q511.45 -3.7 503.92 -0.55Q496.38 2.6 486.66 2.6ZM486.66 -13.7Q493.64 -13.7 498.44 -16.78Q503.23 -19.86 505.7 -25.14Q508.16 -30.41 508.16 -37.12Q508.16 -43.97 505.63 -49.25Q503.1 -54.52 498.23 -57.6Q493.37 -60.68 486.66 -60.68Q479.95 -60.68 475.08 -57.6Q470.22 -54.52 467.62 -49.25Q465.01 -43.97 465.01 -37.12Q465.01 -30.41 467.55 -25.14Q470.08 -19.86 474.88 -16.78Q479.67 -13.7 486.66 -13.7Z" fill="currentColor"/>`,
        MOTTO = ({tr:`<g transform="translate(0 87)"><path class="mo" style="--b:2.15s" d="M17 0.8Q12.6 0.8 9.4 -0.7Q6.2 -2.2 4.2 -4.7Q2.1 -7.2 1 -10.1Q0 -13 0 -15.7V-16.6Q0 -19.6 1.1 -22.5Q2.1 -25.4 4.2 -27.8Q6.4 -30.2 9.6 -31.6Q12.7 -33.1 17 -33.1Q21.2 -33.1 24.4 -31.6Q27.6 -30.2 29.7 -27.8Q31.8 -25.4 32.9 -22.5Q33.9 -19.6 33.9 -16.6V-15.7Q33.9 -13 32.9 -10.1Q31.9 -7.2 29.8 -4.7Q27.7 -2.2 24.5 -0.7Q21.3 0.8 17 0.8ZM17 -5Q19.5 -5 21.4 -5.9Q23.4 -6.7 24.8 -8.3Q26.1 -9.9 26.9 -11.9Q27.6 -13.9 27.6 -16.1Q27.6 -18.5 26.9 -20.6Q26.1 -22.6 24.8 -24.1Q23.4 -25.6 21.4 -26.4Q19.4 -27.2 17 -27.2Q14.5 -27.2 12.6 -26.4Q10.6 -25.6 9.2 -24.1Q7.8 -22.6 7.1 -20.6Q6.3 -18.5 6.3 -16.1Q6.3 -13.9 7.1 -11.9Q7.8 -9.9 9.2 -8.3Q10.6 -6.7 12.6 -5.9Q14.5 -5 17 -5ZM12.1 -35.3Q10.4 -35.3 9.5 -36.2Q8.6 -37.1 8.6 -38.6Q8.6 -40.1 9.5 -41Q10.4 -41.9 12.1 -41.9Q14 -41.9 14.8 -41Q15.7 -40.1 15.7 -38.6Q15.7 -37.1 14.8 -36.2Q14 -35.3 12.1 -35.3ZM21.8 -35.3Q20.1 -35.3 19.2 -36.2Q18.3 -37.1 18.3 -38.6Q18.3 -40.1 19.2 -41Q20.1 -41.9 21.8 -41.9Q23.6 -41.9 24.5 -41Q25.4 -40.1 25.4 -38.6Q25.4 -37.1 24.5 -36.2Q23.6 -35.3 21.8 -35.3ZM39.5 0V-23.9H44.3V-13.7H43.9Q43.9 -17.3 44.9 -19.8Q45.8 -22.2 47.8 -23.4Q49.7 -24.6 52.5 -24.6H52.8Q57.1 -24.6 59.3 -21.9Q61.5 -19.1 61.5 -13.7V0H55.3V-14.2Q55.3 -16.4 54.1 -17.8Q52.8 -19.1 50.6 -19.1Q48.4 -19.1 47 -17.8Q45.6 -16.4 45.6 -14V0ZM78.6 0.8Q75.5 0.8 73.2 -0.2Q71 -1.3 69.5 -3Q67.9 -4.8 67.2 -7Q66.4 -9.2 66.4 -11.5V-12.3Q66.4 -14.8 67.2 -17Q68 -19.2 69.5 -20.9Q71.1 -22.7 73.3 -23.7Q75.6 -24.7 78.6 -24.7Q81.7 -24.7 84.2 -23.5Q86.6 -22.3 88.1 -20.2Q89.6 -18 89.8 -15.1H83.8Q83.6 -17 82.3 -18.2Q80.9 -19.5 78.6 -19.5Q76.6 -19.5 75.2 -18.5Q73.9 -17.5 73.2 -15.8Q72.5 -14.1 72.5 -11.9Q72.5 -9.8 73.2 -8.1Q73.8 -6.4 75.2 -5.4Q76.5 -4.5 78.6 -4.5Q80.2 -4.5 81.4 -5Q82.5 -5.6 83.2 -6.6Q83.9 -7.6 84 -8.9H90Q89.8 -6 88.3 -3.8Q86.8 -1.6 84.3 -0.4Q81.8 0.8 78.6 0.8ZM105.6 0.8Q102.5 0.8 100.2 -0.2Q97.9 -1.3 96.3 -3.1Q94.8 -4.8 94.1 -7Q93.3 -9.2 93.3 -11.5V-12.4Q93.3 -14.8 94.1 -17Q94.8 -19.2 96.3 -20.9Q97.9 -22.7 100.1 -23.7Q102.4 -24.7 105.3 -24.7Q109.2 -24.7 111.8 -23.1Q114.4 -21.4 115.7 -18.6Q117.1 -15.8 117.1 -12.7V-10.5H95.9V-14.2H113.2L111.3 -12.4Q111.3 -14.7 110.7 -16.3Q110 -17.9 108.7 -18.8Q107.3 -19.7 105.3 -19.7Q103.3 -19.7 101.9 -18.8Q100.5 -17.8 99.7 -16.1Q99 -14.3 99 -11.9Q99 -9.7 99.7 -8Q100.4 -6.2 101.9 -5.2Q103.3 -4.2 105.6 -4.2Q107.8 -4.2 109.2 -5.1Q110.6 -6 111 -7.3H116.7Q116.1 -4.9 114.6 -3Q113.2 -1.2 110.8 -0.2Q108.5 0.8 105.6 0.8ZM148.4 0 140.4 -11.2H136.8L147 -23.9H153.4L144 -12.2L144.1 -15.2L155.3 0ZM131.7 0V-32.1H137.8V0ZM160 0V-23.9H166.1V0ZM156.6 -19.3V-23.9H166.1V-19.3ZM172.4 9.4V4.2H176.9Q178.2 4.2 179.1 3.9Q179.9 3.5 180.5 2.8Q181.1 2.1 181.4 0.8L187.8 -23.9H193.7L186.6 2.1Q185.9 4.8 184.6 6.4Q183.3 8 181.3 8.7Q179.3 9.4 176.4 9.4ZM179.9 -0.5V-5.4H185V-0.5ZM177.8 -0.5 170.1 -23.9H176.2L183.6 -0.5ZM212.4 0V-7.1H211.4V-15Q211.4 -17 210.3 -18.1Q209.3 -19.1 207.2 -19.1Q206.1 -19.1 204.6 -19Q203.1 -19 201.5 -18.9Q199.9 -18.8 198.7 -18.8V-23.9Q199.7 -24 201 -24.1Q202.2 -24.2 203.6 -24.2Q204.9 -24.3 206.1 -24.3Q209.8 -24.3 212.3 -23.3Q214.7 -22.3 216 -20.2Q217.2 -18.2 217.2 -14.8V0ZM204.7 0.6Q202.1 0.6 200.1 -0.3Q198.2 -1.2 197.1 -3Q196 -4.7 196 -7.1Q196 -9.7 197.3 -11.4Q198.6 -13.1 200.9 -13.9Q203.3 -14.8 206.5 -14.8H212V-11.1H206.4Q204.3 -11.1 203.2 -10.1Q202 -9 202 -7.4Q202 -5.8 203.2 -4.8Q204.3 -3.7 206.4 -3.7Q207.7 -3.7 208.8 -4.2Q209.8 -4.7 210.6 -5.8Q211.3 -6.9 211.4 -8.8L212.9 -7.1Q212.6 -4.6 211.7 -2.9Q210.7 -1.2 208.9 -0.3Q207.2 0.6 204.7 0.6ZM232.4 0.8Q227.5 0.8 224.7 -1.3Q221.9 -3.4 221.8 -7.1H227.3Q227.4 -5.9 228.7 -4.9Q229.9 -3.9 232.5 -3.9Q234.7 -3.9 236 -4.7Q237.3 -5.5 237.3 -6.8Q237.3 -8 236.3 -8.7Q235.4 -9.4 233 -9.6L230.9 -9.9Q226.9 -10.3 224.7 -12.2Q222.6 -14 222.6 -17.1Q222.6 -19.6 223.8 -21.2Q225 -22.9 227.2 -23.8Q229.4 -24.6 232.2 -24.6Q236.6 -24.6 239.3 -22.7Q242.1 -20.7 242.2 -17H236.7Q236.6 -18.2 235.4 -19.1Q234.3 -20 232.2 -20Q230.2 -20 229.2 -19.2Q228.1 -18.5 228.1 -17.3Q228.1 -16.2 228.9 -15.5Q229.8 -14.9 231.8 -14.7L233.9 -14.5Q238.1 -14 240.5 -12.2Q242.9 -10.3 242.9 -7Q242.9 -4.7 241.6 -2.9Q240.3 -1.2 238 -0.2Q235.6 0.8 232.4 0.8ZM249.8 7.3 245.1 5.5 249.5 -7.3 254.6 -5.4Z"/><path class="mo" style="--b:2.60s" d="M278 0.8Q273.1 0.8 270.2 -1.3Q267.4 -3.4 267.3 -7.1H272.8Q273 -5.9 274.2 -4.9Q275.4 -3.9 278.1 -3.9Q280.3 -3.9 281.6 -4.7Q282.9 -5.5 282.9 -6.8Q282.9 -8 281.9 -8.7Q280.9 -9.4 278.5 -9.6L276.4 -9.9Q272.4 -10.3 270.2 -12.2Q268.1 -14 268.1 -17.1Q268.1 -19.6 269.3 -21.2Q270.5 -22.9 272.7 -23.8Q274.9 -24.6 277.7 -24.6Q282.1 -24.6 284.9 -22.7Q287.6 -20.7 287.7 -17H282.2Q282.1 -18.2 281 -19.1Q279.8 -20 277.7 -20Q275.7 -20 274.7 -19.2Q273.6 -18.5 273.6 -17.3Q273.6 -16.2 274.5 -15.5Q275.3 -14.9 277.3 -14.7L279.4 -14.5Q283.6 -14 286 -12.2Q288.4 -10.3 288.4 -7Q288.4 -4.7 287.1 -2.9Q285.8 -1.2 283.5 -0.2Q281.1 0.8 278 0.8ZM305 0.8Q301.8 0.8 299.4 -0.2Q296.9 -1.2 295.3 -2.9Q293.6 -4.7 292.8 -6.9Q291.9 -9.1 291.9 -11.4V-12.4Q291.9 -14.8 292.8 -17.1Q293.7 -19.3 295.4 -21Q297.1 -22.8 299.5 -23.8Q301.9 -24.7 305 -24.7Q308 -24.7 310.4 -23.8Q312.9 -22.8 314.5 -21Q316.2 -19.3 317.1 -17.1Q318 -14.8 318 -12.4V-11.4Q318 -9.1 317.1 -6.9Q316.3 -4.7 314.6 -2.9Q312.9 -1.2 310.5 -0.2Q308.1 0.8 305 0.8ZM305 -4.4Q307.2 -4.4 308.8 -5.4Q310.3 -6.4 311.1 -8.1Q311.9 -9.8 311.9 -11.9Q311.9 -14.1 311.1 -15.8Q310.2 -17.5 308.7 -18.5Q307.1 -19.5 305 -19.5Q302.8 -19.5 301.2 -18.5Q299.7 -17.5 298.9 -15.8Q298 -14.1 298 -11.9Q298 -9.8 298.8 -8.1Q299.6 -6.4 301.2 -5.4Q302.7 -4.4 305 -4.4ZM323.4 0V-23.9H328.2V-13.7H327.8Q327.8 -17.3 328.7 -19.8Q329.7 -22.2 331.6 -23.4Q333.5 -24.6 336.4 -24.6H336.7Q340.9 -24.6 343.1 -21.9Q345.3 -19.1 345.3 -13.7V0H339.2V-14.2Q339.2 -16.4 338 -17.8Q336.7 -19.1 334.5 -19.1Q332.3 -19.1 330.9 -17.8Q329.5 -16.4 329.5 -14V0ZM351.9 0V-23.9H356.7V-13.8H356.6Q356.6 -18.9 358.8 -21.6Q361 -24.2 365.3 -24.2H366.2V-18.9H364.5Q361.4 -18.9 359.7 -17.2Q358 -15.6 358 -12.5V0ZM384.7 0V-7.1H383.7V-15Q383.7 -17 382.7 -18.1Q381.7 -19.1 379.6 -19.1Q378.5 -19.1 376.9 -19Q375.4 -19 373.8 -18.9Q372.3 -18.8 371.1 -18.8V-23.9Q372.1 -24 373.3 -24.1Q374.6 -24.2 376 -24.2Q377.3 -24.3 378.5 -24.3Q382.2 -24.3 384.6 -23.3Q387.1 -22.3 388.3 -20.2Q389.6 -18.2 389.6 -14.8V0ZM377 0.6Q374.4 0.6 372.5 -0.3Q370.5 -1.2 369.4 -3Q368.4 -4.7 368.4 -7.1Q368.4 -9.7 369.7 -11.4Q371 -13.1 373.3 -13.9Q375.7 -14.8 378.8 -14.8H384.4V-11.1H378.8Q376.6 -11.1 375.5 -10.1Q374.4 -9 374.4 -7.4Q374.4 -5.8 375.5 -4.8Q376.6 -3.7 378.8 -3.7Q380 -3.7 381.1 -4.2Q382.2 -4.7 382.9 -5.8Q383.6 -6.9 383.7 -8.8L385.2 -7.1Q385 -4.6 384 -2.9Q383 -1.2 381.3 -0.3Q379.5 0.6 377 0.6ZM422.4 0 414.4 -11.2H410.8L421 -23.9H427.4L418 -12.2L418.1 -15.2L429.3 0ZM405.6 0V-32.1H411.8V0ZM447.3 0V-7.1H446.3V-15Q446.3 -17 445.3 -18.1Q444.3 -19.1 442.1 -19.1Q441.1 -19.1 439.5 -19Q438 -19 436.4 -18.9Q434.8 -18.8 433.6 -18.8V-23.9Q434.6 -24 435.9 -24.1Q437.2 -24.2 438.5 -24.2Q439.9 -24.3 441.1 -24.3Q444.8 -24.3 447.2 -23.3Q449.6 -22.3 450.9 -20.2Q452.1 -18.2 452.1 -14.8V0ZM439.6 0.6Q437 0.6 435 -0.3Q433.1 -1.2 432 -3Q430.9 -4.7 430.9 -7.1Q430.9 -9.7 432.2 -11.4Q433.5 -13.1 435.9 -13.9Q438.2 -14.8 441.4 -14.8H446.9V-11.1H441.3Q439.2 -11.1 438.1 -10.1Q436.9 -9 436.9 -7.4Q436.9 -5.8 438.1 -4.8Q439.2 -3.7 441.3 -3.7Q442.6 -3.7 443.7 -4.2Q444.8 -4.7 445.5 -5.8Q446.2 -6.9 446.3 -8.8L447.8 -7.1Q447.6 -4.6 446.6 -2.9Q445.6 -1.2 443.8 -0.3Q442.1 0.6 439.6 0.6ZM458.7 0V-23.9H463.5V-13.8H463.4Q463.4 -18.9 465.6 -21.6Q467.8 -24.2 472.1 -24.2H473V-18.9H471.3Q468.2 -18.9 466.5 -17.2Q464.8 -15.6 464.8 -12.5V0ZM491.5 0V-7.1H490.5V-15Q490.5 -17 489.5 -18.1Q488.5 -19.1 486.4 -19.1Q485.3 -19.1 483.8 -19Q482.2 -19 480.6 -18.9Q479.1 -18.8 477.9 -18.8V-23.9Q478.9 -24 480.1 -24.1Q481.4 -24.2 482.8 -24.2Q484.1 -24.3 485.3 -24.3Q489 -24.3 491.4 -23.3Q493.9 -22.3 495.1 -20.2Q496.4 -18.2 496.4 -14.8V0ZM483.8 0.6Q481.2 0.6 479.3 -0.3Q477.3 -1.2 476.2 -3Q475.2 -4.7 475.2 -7.1Q475.2 -9.7 476.5 -11.4Q477.8 -13.1 480.1 -13.9Q482.5 -14.8 485.6 -14.8H491.2V-11.1H485.6Q483.4 -11.1 482.3 -10.1Q481.2 -9 481.2 -7.4Q481.2 -5.8 482.3 -4.8Q483.4 -3.7 485.6 -3.7Q486.8 -3.7 487.9 -4.2Q489 -4.7 489.7 -5.8Q490.4 -6.9 490.5 -8.8L492 -7.1Q491.8 -4.6 490.8 -2.9Q489.8 -1.2 488.1 -0.3Q486.4 0.6 483.8 0.6ZM502.9 0V-23.9H507.8V-13.8H507.7Q507.7 -18.9 509.9 -21.6Q512.1 -24.2 516.3 -24.2H517.2V-18.9H515.5Q512.5 -18.9 510.8 -17.2Q509.1 -15.6 509.1 -12.5V0ZM520.3 0V-7H527.2V0Z"/></g>`,en:`<g transform="translate(0 80)"><path class="mo" style="--b:2.15s" d="M12.9 0.7Q9.5 0.7 7 -0.6Q4.6 -1.8 3 -3.7Q1.5 -5.7 0.7 -8Q0 -10.3 0 -12.4V-13.2Q0 -15.5 0.8 -17.8Q1.5 -20.1 3.1 -22Q4.6 -23.9 7 -25Q9.5 -26.1 12.8 -26.1Q16.2 -26.1 18.8 -24.9Q21.3 -23.7 22.9 -21.4Q24.4 -19.2 24.7 -16.2H19.7Q19.4 -17.9 18.5 -19.1Q17.5 -20.3 16.1 -20.9Q14.6 -21.5 12.8 -21.5Q10.9 -21.5 9.4 -20.9Q8 -20.2 7 -19.1Q6 -17.9 5.5 -16.3Q5 -14.7 5 -12.7Q5 -10.9 5.5 -9.2Q6 -7.7 7 -6.5Q8 -5.2 9.5 -4.6Q11 -3.9 12.9 -3.9Q15.8 -3.9 17.8 -5.3Q19.7 -6.8 20.1 -9.3H25.1Q24.8 -6.6 23.3 -4.3Q21.8 -2 19.2 -0.7Q16.6 0.7 12.9 0.7ZM38 0.7Q35.5 0.7 33.6 -0.1Q31.7 -0.9 30.3 -2.3Q29 -3.7 28.3 -5.4Q27.7 -7.2 27.7 -9.1V-9.8Q27.7 -11.7 28.4 -13.5Q29.1 -15.2 30.4 -16.6Q31.8 -18 33.7 -18.8Q35.6 -19.6 38 -19.6Q40.4 -19.6 42.3 -18.8Q44.2 -18 45.6 -16.6Q46.9 -15.2 47.6 -13.5Q48.3 -11.7 48.3 -9.8V-9.1Q48.3 -7.2 47.6 -5.4Q46.9 -3.7 45.6 -2.3Q44.3 -0.9 42.4 -0.1Q40.5 0.7 38 0.7ZM38 -3.5Q39.8 -3.5 41 -4.3Q42.2 -5 42.8 -6.4Q43.5 -7.7 43.5 -9.4Q43.5 -11.2 42.8 -12.5Q42.2 -13.8 40.9 -14.6Q39.7 -15.4 38 -15.4Q36.3 -15.4 35 -14.6Q33.8 -13.8 33.2 -12.5Q32.5 -11.2 32.5 -9.4Q32.5 -7.7 33.1 -6.4Q33.8 -5 35 -4.3Q36.2 -3.5 38 -3.5ZM52.5 0V-18.9H56.4V-10.8H56Q56 -13.6 56.8 -15.6Q57.5 -17.5 58.9 -18.5Q60.4 -19.5 62.5 -19.5H62.7Q64.9 -19.5 66.4 -18.5Q67.8 -17.5 68.5 -15.6Q69.2 -13.6 69.2 -10.8H68Q68 -13.6 68.8 -15.6Q69.5 -17.5 71 -18.5Q72.4 -19.5 74.6 -19.5H74.8Q77 -19.5 78.4 -18.5Q79.9 -17.5 80.6 -15.6Q81.4 -13.6 81.4 -10.8V0H76.5V-11.2Q76.5 -13 75.6 -14.1Q74.7 -15.1 73.1 -15.1Q71.4 -15.1 70.4 -14Q69.4 -12.9 69.4 -11.1V0H64.5V-11.2Q64.5 -13 63.6 -14.1Q62.7 -15.1 61.1 -15.1Q59.4 -15.1 58.4 -14Q57.4 -12.9 57.4 -11.1V0ZM86.6 7V-18.9H90.4V-10.8L89.8 -10.8Q89.9 -13.7 91 -15.6Q92.1 -17.6 93.8 -18.5Q95.6 -19.5 97.8 -19.5Q99.8 -19.5 101.4 -18.8Q103 -18 104.2 -16.7Q105.4 -15.4 106 -13.6Q106.6 -11.9 106.6 -9.8V-9.1Q106.6 -7.1 106 -5.3Q105.4 -3.5 104.2 -2.2Q103.1 -0.9 101.5 -0.1Q99.8 0.6 97.8 0.6Q95.7 0.6 93.9 -0.3Q92.2 -1.1 91.1 -3Q90 -4.9 89.9 -7.8L91.4 -5.5V7ZM96.6 -3.4Q98.2 -3.4 99.3 -4.2Q100.5 -5 101.1 -6.3Q101.8 -7.7 101.8 -9.5Q101.8 -11.3 101.1 -12.6Q100.5 -13.9 99.3 -14.7Q98.2 -15.4 96.6 -15.4Q95.2 -15.4 94 -14.8Q92.8 -14.2 92 -12.9Q91.3 -11.7 91.3 -10V-8.6Q91.3 -7 92 -5.8Q92.8 -4.7 94 -4.1Q95.2 -3.4 96.6 -3.4ZM122.3 0V-5.6H121.5V-11.8Q121.5 -13.5 120.7 -14.3Q119.9 -15.1 118.3 -15.1Q117.4 -15.1 116.2 -15Q115 -15 113.7 -14.9Q112.5 -14.9 111.5 -14.8V-18.9Q112.3 -19 113.3 -19.1Q114.3 -19.1 115.4 -19.1Q116.5 -19.2 117.4 -19.2Q120.3 -19.2 122.2 -18.4Q124.2 -17.6 125.2 -16Q126.2 -14.4 126.2 -11.7V0ZM116.2 0.5Q114.2 0.5 112.6 -0.2Q111.1 -1 110.2 -2.3Q109.4 -3.7 109.4 -5.6Q109.4 -7.7 110.4 -9Q111.4 -10.3 113.3 -11Q115.2 -11.7 117.7 -11.7H122V-8.8H117.6Q115.9 -8.8 115 -8Q114.2 -7.1 114.2 -5.8Q114.2 -4.6 115 -3.8Q115.9 -3 117.6 -3Q118.6 -3 119.5 -3.3Q120.3 -3.7 120.9 -4.6Q121.5 -5.5 121.5 -7L122.7 -5.6Q122.5 -3.6 121.8 -2.3Q121 -0.9 119.6 -0.2Q118.2 0.5 116.2 0.5ZM131.3 0V-18.9H135.2V-10.9H135.1Q135.1 -15 136.8 -17.1Q138.5 -19.1 141.9 -19.1H142.6V-14.9H141.3Q138.9 -14.9 137.5 -13.6Q136.2 -12.3 136.2 -9.8V0ZM154.3 0.7Q151.9 0.7 150 -0.2Q148.2 -1 147 -2.4Q145.8 -3.8 145.2 -5.6Q144.6 -7.3 144.6 -9.1V-9.8Q144.6 -11.7 145.2 -13.4Q145.8 -15.2 147 -16.5Q148.2 -17.9 150 -18.7Q151.8 -19.6 154.1 -19.6Q157.2 -19.6 159.2 -18.2Q161.3 -16.9 162.3 -14.7Q163.4 -12.5 163.4 -10V-8.3H146.7V-11.2H160.4L158.9 -9.8Q158.9 -11.6 158.3 -12.9Q157.8 -14.2 156.8 -14.9Q155.7 -15.6 154.1 -15.6Q152.5 -15.6 151.4 -14.8Q150.3 -14.1 149.7 -12.7Q149.1 -11.3 149.1 -9.4Q149.1 -7.7 149.7 -6.3Q150.2 -4.9 151.4 -4.1Q152.5 -3.3 154.3 -3.3Q156.1 -3.3 157.2 -4Q158.3 -4.8 158.6 -5.8H163.1Q162.7 -3.9 161.5 -2.4Q160.3 -0.9 158.5 -0.1Q156.6 0.7 154.3 0.7ZM166.7 0V-5.6H172.1V0Z"/><path class="mo" style="--b:2.53s" d="M195.2 0.7Q191.6 0.7 189.2 -0.7Q186.7 -2 185.5 -4.5Q184.2 -7 184.2 -10.3V-25.4H189.1V-10Q189.1 -8.2 189.8 -6.8Q190.5 -5.4 191.9 -4.7Q193.2 -3.9 195.2 -3.9Q197.1 -3.9 198.4 -4.7Q199.7 -5.4 200.4 -6.8Q201.1 -8.1 201.1 -10V-25.4H206V-10.3Q206 -7 204.8 -4.5Q203.6 -2 201.1 -0.7Q198.7 0.7 195.2 0.7ZM211.4 0V-18.9H215.3V-10.8H214.9Q214.9 -13.7 215.7 -15.6Q216.4 -17.5 218 -18.5Q219.5 -19.5 221.7 -19.5H221.9Q225.3 -19.5 227.1 -17.3Q228.8 -15.1 228.8 -10.8V0H224V-11.2Q224 -13 223 -14.1Q222 -15.1 220.2 -15.1Q218.5 -15.1 217.4 -14Q216.3 -12.9 216.3 -11.1V0ZM241.8 0.6Q239.8 0.6 238.2 -0.1Q236.5 -0.8 235.3 -2.2Q234.1 -3.5 233.4 -5.2Q232.7 -7 232.7 -9.1V-9.8Q232.7 -11.8 233.4 -13.6Q234 -15.3 235.2 -16.7Q236.3 -18 238 -18.7Q239.7 -19.5 241.7 -19.5Q243.9 -19.5 245.6 -18.5Q247.3 -17.6 248.3 -15.7Q249.3 -13.7 249.4 -10.9L248 -12.5V-25.4H252.8V0H249V-8H249.8Q249.7 -5.2 248.6 -3.2Q247.6 -1.3 245.8 -0.3Q244 0.6 241.8 0.6ZM242.9 -3.4Q244.3 -3.4 245.5 -4.1Q246.7 -4.7 247.4 -6Q248.1 -7.2 248.1 -8.9V-10.3Q248.1 -11.9 247.4 -13.1Q246.6 -14.2 245.5 -14.8Q244.3 -15.4 242.9 -15.4Q241.3 -15.4 240.1 -14.7Q238.9 -13.9 238.2 -12.6Q237.6 -11.2 237.6 -9.4Q237.6 -7.6 238.3 -6.2Q238.9 -4.9 240.2 -4.2Q241.3 -3.4 242.9 -3.4ZM266.8 0.7Q264.3 0.7 262.5 -0.2Q260.7 -1 259.5 -2.4Q258.3 -3.8 257.6 -5.6Q257 -7.3 257 -9.1V-9.8Q257 -11.7 257.6 -13.4Q258.3 -15.2 259.5 -16.5Q260.7 -17.9 262.4 -18.7Q264.2 -19.6 266.5 -19.6Q269.6 -19.6 271.7 -18.2Q273.7 -16.9 274.8 -14.7Q275.8 -12.5 275.8 -10V-8.3H259.1V-11.2H272.8L271.3 -9.8Q271.3 -11.6 270.8 -12.9Q270.3 -14.2 269.2 -14.9Q268.1 -15.6 266.5 -15.6Q264.9 -15.6 263.8 -14.8Q262.7 -14.1 262.1 -12.7Q261.6 -11.3 261.6 -9.4Q261.6 -7.7 262.1 -6.3Q262.7 -4.9 263.8 -4.1Q265 -3.3 266.8 -3.3Q268.5 -3.3 269.6 -4Q270.8 -4.8 271.1 -5.8H275.5Q275.1 -3.9 273.9 -2.4Q272.7 -0.9 270.9 -0.1Q269.1 0.7 266.8 0.7ZM279.9 0V-18.9H283.7V-10.9H283.6Q283.6 -15 285.3 -17.1Q287.1 -19.1 290.4 -19.1H291.1V-14.9H289.8Q287.4 -14.9 286 -13.6Q284.7 -12.3 284.7 -9.8V0ZM301.2 0.6Q297.3 0.6 295.1 -1.1Q292.9 -2.7 292.8 -5.6H297.2Q297.3 -4.7 298.2 -3.9Q299.2 -3.1 301.3 -3.1Q303 -3.1 304.1 -3.7Q305.1 -4.3 305.1 -5.4Q305.1 -6.3 304.3 -6.9Q303.5 -7.5 301.6 -7.6L300 -7.8Q296.8 -8.1 295.1 -9.6Q293.4 -11.1 293.4 -13.5Q293.4 -15.4 294.4 -16.8Q295.4 -18.1 297.1 -18.8Q298.8 -19.4 301 -19.4Q304.5 -19.4 306.7 -17.9Q308.8 -16.4 308.9 -13.4H304.6Q304.5 -14.4 303.6 -15.1Q302.7 -15.8 301 -15.8Q299.5 -15.8 298.6 -15.2Q297.8 -14.6 297.8 -13.7Q297.8 -12.8 298.5 -12.3Q299.1 -11.8 300.7 -11.6L302.3 -11.4Q305.7 -11.1 307.6 -9.6Q309.5 -8.1 309.5 -5.6Q309.5 -3.7 308.4 -2.3Q307.4 -0.9 305.6 -0.2Q303.7 0.6 301.2 0.6ZM321.7 0.2Q319.1 0.2 317.4 -0.4Q315.7 -1.1 314.9 -2.7Q314 -4.3 314 -7.1L314.1 -24.2H318.6L318.6 -6.8Q318.6 -5.4 319.3 -4.6Q320.1 -3.9 321.4 -3.9H324.4V0.2ZM311 -15.3V-18.9H324.4V-15.3ZM339.9 0V-5.6H339.1V-11.8Q339.1 -13.5 338.3 -14.3Q337.5 -15.1 335.9 -15.1Q335 -15.1 333.8 -15Q332.5 -15 331.3 -14.9Q330.1 -14.9 329.1 -14.8V-18.9Q329.9 -19 330.9 -19.1Q331.9 -19.1 333 -19.1Q334 -19.2 335 -19.2Q337.9 -19.2 339.8 -18.4Q341.8 -17.6 342.8 -16Q343.8 -14.4 343.8 -11.7V0ZM333.8 0.5Q331.8 0.5 330.2 -0.2Q328.7 -1 327.8 -2.3Q327 -3.7 327 -5.6Q327 -7.7 328 -9Q329 -10.3 330.9 -11Q332.8 -11.7 335.3 -11.7H339.6V-8.8H335.2Q333.5 -8.8 332.6 -8Q331.7 -7.1 331.7 -5.8Q331.7 -4.6 332.6 -3.8Q333.5 -3 335.2 -3Q336.2 -3 337.1 -3.3Q337.9 -3.7 338.5 -4.6Q339.1 -5.5 339.1 -7L340.3 -5.6Q340.1 -3.6 339.4 -2.3Q338.6 -0.9 337.2 -0.2Q335.8 0.5 333.8 0.5ZM348.9 0V-18.9H352.8V-10.8H352.4Q352.4 -13.7 353.2 -15.6Q353.9 -17.5 355.4 -18.5Q357 -19.5 359.2 -19.5H359.4Q362.8 -19.5 364.6 -17.3Q366.3 -15.1 366.3 -10.8V0H361.5V-11.2Q361.5 -13 360.5 -14.1Q359.5 -15.1 357.7 -15.1Q356 -15.1 354.9 -14Q353.8 -12.9 353.8 -11.1V0ZM379.3 0.6Q377.3 0.6 375.6 -0.1Q374 -0.8 372.8 -2.2Q371.6 -3.5 370.9 -5.2Q370.2 -7 370.2 -9.1V-9.8Q370.2 -11.8 370.9 -13.6Q371.5 -15.3 372.7 -16.7Q373.8 -18 375.5 -18.7Q377.1 -19.5 379.2 -19.5Q381.4 -19.5 383.1 -18.5Q384.8 -17.6 385.8 -15.7Q386.8 -13.7 386.9 -10.9L385.5 -12.5V-25.4H390.3V0H386.5V-8H387.3Q387.2 -5.2 386.1 -3.2Q385 -1.3 383.3 -0.3Q381.5 0.6 379.3 0.6ZM380.4 -3.4Q381.8 -3.4 383 -4.1Q384.2 -4.7 384.9 -6Q385.6 -7.2 385.6 -8.9V-10.3Q385.6 -11.9 384.9 -13.1Q384.1 -14.2 383 -14.8Q381.8 -15.4 380.4 -15.4Q378.8 -15.4 377.6 -14.7Q376.4 -13.9 375.7 -12.6Q375.1 -11.2 375.1 -9.4Q375.1 -7.6 375.8 -6.2Q376.4 -4.9 377.6 -4.2Q378.9 -3.4 380.4 -3.4ZM395 0V-5.6H400.5V0Z"/><path class="mo" style="--b:2.91s" d="M413.1 0V-25.4H418.1V0ZM424 0V-18.9H427.8V-10.8H427.5Q427.5 -13.7 428.3 -15.6Q429 -17.5 430.5 -18.5Q432.1 -19.5 434.3 -19.5H434.5Q437.9 -19.5 439.6 -17.3Q441.4 -15.1 441.4 -10.8V0H436.5V-11.2Q436.5 -13 435.6 -14.1Q434.6 -15.1 432.8 -15.1Q431 -15.1 429.9 -14Q428.9 -12.9 428.9 -11.1V0ZM450.4 0 444.4 -18.9H449.4L455.1 0ZM451.8 0V-4H456.9V0ZM453.7 0 458.6 -18.9H463.2L458.1 0ZM475.3 0.7Q472.9 0.7 471.1 -0.2Q469.2 -1 468 -2.4Q466.8 -3.8 466.2 -5.6Q465.6 -7.3 465.6 -9.1V-9.8Q465.6 -11.7 466.2 -13.4Q466.8 -15.2 468 -16.5Q469.2 -17.9 471 -18.7Q472.8 -19.6 475.1 -19.6Q478.2 -19.6 480.2 -18.2Q482.3 -16.9 483.4 -14.7Q484.4 -12.5 484.4 -10V-8.3H467.7V-11.2H481.4L479.9 -9.8Q479.9 -11.6 479.4 -12.9Q478.8 -14.2 477.8 -14.9Q476.7 -15.6 475.1 -15.6Q473.5 -15.6 472.4 -14.8Q471.3 -14.1 470.7 -12.7Q470.1 -11.3 470.1 -9.4Q470.1 -7.7 470.7 -6.3Q471.3 -4.9 472.4 -4.1Q473.6 -3.3 475.3 -3.3Q477.1 -3.3 478.2 -4Q479.3 -4.8 479.6 -5.8H484.1Q483.7 -3.9 482.5 -2.4Q481.3 -0.9 479.5 -0.1Q477.7 0.7 475.3 0.7ZM495.3 0.6Q491.4 0.6 489.2 -1.1Q487 -2.7 486.9 -5.6H491.2Q491.3 -4.7 492.3 -3.9Q493.3 -3.1 495.4 -3.1Q497.1 -3.1 498.1 -3.7Q499.2 -4.3 499.2 -5.4Q499.2 -6.3 498.4 -6.9Q497.6 -7.5 495.7 -7.6L494.1 -7.8Q490.9 -8.1 489.2 -9.6Q487.5 -11.1 487.5 -13.5Q487.5 -15.4 488.4 -16.8Q489.4 -18.1 491.1 -18.8Q492.9 -19.4 495.1 -19.4Q498.6 -19.4 500.7 -17.9Q502.9 -16.4 503 -13.4H498.6Q498.6 -14.4 497.7 -15.1Q496.8 -15.8 495.1 -15.8Q493.5 -15.8 492.7 -15.2Q491.9 -14.6 491.9 -13.7Q491.9 -12.8 492.5 -12.3Q493.2 -11.8 494.7 -11.6L496.4 -11.4Q499.8 -11.1 501.6 -9.6Q503.6 -8.1 503.6 -5.6Q503.6 -3.7 502.5 -2.3Q501.5 -0.9 499.6 -0.2Q497.8 0.6 495.3 0.6ZM515.8 0.2Q513.1 0.2 511.5 -0.4Q509.8 -1.1 508.9 -2.7Q508.1 -4.3 508.1 -7.1L508.1 -24.2H512.7L512.6 -6.8Q512.6 -5.4 513.4 -4.6Q514.1 -3.9 515.5 -3.9H518.5V0.2ZM505.1 -15.3V-18.9H518.5V-15.3ZM521.8 0V-5.6H527.2V0Z"/></g>`})[EN ? 'en' : 'tr'];
    document.currentScript.insertAdjacentHTML('beforebegin', `
<header class="ust-bar"><div class="ust-ic">
  <a class="ust-logo" href="./" aria-label="Kiyasso ana sayfa"><svg class="ust-tam" aria-hidden="true" viewBox="-2 -106 531.2 204">${LOGO}${MOTTO}</svg><img src="${SITE_KOK}icon-192.png" alt=""></a>
  ${Object.keys(MENU).map(g => `<div class="ust-grup"><button type="button" class="ust-d${g === grup ? ' etkin' : ''}" data-grup="${g}" aria-expanded="false">${g}${ik('ok', 'ok')}</button></div>`).join('')}
  <div class="ust-ara">${ik('ara')}<input id="ust-ara" type="text" placeholder="Fon kodu veya adı" aria-label="Fon ara" autocomplete="off" spellcheck="false"><div class="ust-sonuc" id="ust-sonuc" hidden></div></div>
  ${bag(FAV, 'yildiz', 'Favoriler')}${bag(PORT, 'canta', 'Portföyüm')}
  <div class="ust-dil" role="group" aria-label="Dil / Language">${[['tr', 'TR', 'Türkçe'], ['en', 'EN', 'English']].map(([d, k, ad]) =>
        (d === 'en') === EN ? `<b aria-current="true">${k}</b>` : `<a href="${digerDil()}" data-dil="${d}" lang="${d}" title="${ad}">${k}</a>`).join('')}</div>
  <button type="button" class="ust-d" id="ust-tema" title="${gorunum}" aria-label="${gorunum}">${ik(koyu ? 'gunes' : 'ay')}</button>
</div></header>
<div class="alt-acilir" id="alt-acilir" hidden></div>
<nav class="alt-menu" aria-label="Menü">${alt('Piyasa', 'piyasa')}${alt('Fonlar', 'fon')}${alt('Araçlar', 'arac')}${altBag(FAV, 'yildiz', 'Favoriler')}${altBag(PORT, 'canta', 'Portföyüm')}</nav>`);

    // Logo: "s" harfleri ziyarette bir kez, sonra üzerine gelindiğinde yer değiştirir; motto ilk açılışta harflerin ardından belirir (hareketi kapatanlarda durur)
    const logo = document.querySelector('.ust-logo');
    const oynat = () => logo.classList.add('oyna');
    logo.addEventListener('mouseenter', oynat);
    logo.addEventListener('animationend', e => { if (e.animationName === 'logo-s2') logo.classList.remove('oyna'); });
    try { if (!sessionStorage.getItem('kiyasso_logo')) { sessionStorage.setItem('kiyasso_logo', '1'); logo.classList.add('ilk'); oynat(); } } catch (e) {}

    // Her sayfanın altındaki bilgi bağlantıları (scripts/bilgi_sayfalari.py)
    document.addEventListener('DOMContentLoaded', () => {
        const s = document.querySelector('.sayfa');
        if (s) s.insertAdjacentHTML('beforeend', `<footer class="alt-bilgi"><a class="alt-logo" href="./" aria-label="Kiyasso ana sayfa"><svg aria-hidden="true" viewBox="-2 -106 531.2 204">${LOGO}${MOTTO}</svg></a><nav aria-label="Site bilgileri">${[['rehber', 'Rehber'], ['sozluk', 'Sözlük'], ['hakkimizda', 'Hakkımızda'], ['yontem', 'Yöntem'], ['gizlilik', 'Gizlilik']]
            .map(([a, ad]) => `<a href="${a}"${etkin === a + '.html' ? ' aria-current="page"' : ''}>${ad}</a>`).join('')}</nav><span>Bilgi amaçlıdır, yatırım tavsiyesi değildir.</span></footer>`);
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
