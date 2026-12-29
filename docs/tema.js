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
try { if (!EN && !document.title.startsWith('Sayfa bulunamadı') && localStorage.getItem(DIL_ANAHTAR) === 'en') location.replace(digerDil()); } catch (e) {}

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
             ['skor', 'Fonlarca Skoru', 'Her kategorinin en iyi ve en kötü fonları', 'kategori-ozeti.html'],
             ['yeni', 'Yeni fonlar', 'Yeni açılan yatırım, borsa ve emeklilik fonları', 'yeni-fonlar.html']],
    Araçlar: [['kars', 'Fon karşılaştırma', '3 fona kadar yan yana inceleyin', 'karsilastirma.html'],
              ['opt', 'Portföy optimizasyonu', 'Fonlarınızın dağılım oranlarını görün', 'optimizasyon.html']],
};
const FAV = 'favoriler.html', PORT = 'portfoyum.html';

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
  <a class="ust-logo" href="index.html" aria-label="Fonlarca ana sayfa"><img src="${SITE_KOK}logo.jpg" alt=""><span>FONLARCA</span></a>
  ${Object.keys(MENU).map(g => `<div class="ust-grup"><button type="button" class="ust-d${g === grup ? ' etkin' : ''}" data-grup="${g}" aria-expanded="false">${g}${ik('ok', 'ok')}</button></div>`).join('')}
  <div class="ust-ara">${ik('ara')}<input id="ust-ara" type="text" placeholder="Fon kodu veya adı" aria-label="Fon ara" autocomplete="off" spellcheck="false"><div class="ust-sonuc" id="ust-sonuc" hidden></div></div>
  ${bag(FAV, 'yildiz', 'Favoriler')}${bag(PORT, 'canta', 'Portföyüm')}
  <div class="ust-dil" role="group" aria-label="Dil / Language">${[['tr', 'TR', 'Türkçe'], ['en', 'EN', 'English']].map(([d, k, ad]) =>
        (d === 'en') === EN ? `<b aria-current="true">${k}</b>` : `<a href="${digerDil()}" data-dil="${d}" lang="${d}" title="${ad}">${k}</a>`).join('')}</div>
  <button type="button" class="ust-d" id="ust-tema" title="${gorunum}" aria-label="${gorunum}">${ik(koyu ? 'gunes' : 'ay')}</button>
</div></header>
<div class="alt-acilir" id="alt-acilir" hidden></div>
<nav class="alt-menu" aria-label="Menü">${alt('Piyasa', 'piyasa')}${alt('Fonlar', 'fon')}${alt('Araçlar', 'arac')}${altBag(FAV, 'yildiz', 'Favoriler')}${altBag(PORT, 'canta', 'Portföyüm')}</nav>`);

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
        if (!e.target.closest('.ust-ara')) sonuc.hidden = true;
    });
    document.addEventListener('keydown', e => { if (e.key === 'Escape') { kapat(); sonuc.hidden = true; } });
    window.addEventListener('pageshow', kapat);
    document.getElementById('ust-tema').addEventListener('click', () => {
        try { localStorage.setItem(ANAHTAR, koyu ? 'acik' : 'koyu'); } catch (e) {}
        location.reload();
    });

    document.querySelector('[data-dil]').addEventListener('click', e => {
        try { localStorage.setItem(DIL_ANAHTAR, e.currentTarget.dataset.dil); } catch (x) {}
        e.currentTarget.href = digerDil();      // adres, sayfada yapılan seçimlerle değişmiş olabilir (?tur=, ?kodlar=)
    });

    /* --- fon araması: kod ya da adın içindeki kelimeler --- */
    const kacis = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
    const sade = s => String(s || '').toLocaleLowerCase('tr').replace(/[ıçğöşü]/g, c => ({ ı: 'i', ç: 'c', ğ: 'g', ö: 'o', ş: 's', ü: 'u' }[c]));
    let fonlar = null, sira = 0;
    const al = yol => fetch('data/fon-kartlari/' + yol).then(r => r.ok ? r.json() : []).catch(() => []);
    const yukle = () => fonlar || (fonlar = Promise.all([al('_index.json'), al('_byf_index.json'), al('_emk_index.json')]).then(l => {
        if (!l[0].length) fonlar = null;      // bağlantı koptuysa sonraki yazışta yeniden denenir
        return l.flatMap((liste, i) => liste.map(f => ({
            kod: f.kod, goster: f.bist || f.kod, ad: fonAdi(f.ad),
            not: i === 1 ? 'BYF' : i === 2 ? 'Emeklilik' : f.acik === false ? 'TEFAS’a kapalı' : '',
            k: [sade(f.bist || f.kod), sade(f.kod)], a: ' ' + sade(f.ad).replace(/[^a-z0-9&]+/g, ' ') })));
    }));
    async function ara() {
        const q = sade(giris.value).trim(), no = ++sira;
        if (!q) { sonuc.hidden = true; return; }
        const liste = await yukle();
        if (no !== sira) return;
        const kelime = q.split(/\s+/);
        const puan = f => f.k.includes(q) ? 0 : f.k.some(k => k.startsWith(q)) ? 1 : kelime.every(w => f.a.includes(' ' + w)) ? (f.not.startsWith('TEFAS') ? 3 : 2) : 9;
        const bulunan = liste.map(f => [puan(f), f]).filter(x => x[0] < 9).sort((a, b) => a[0] - b[0]).slice(0, 12);
        sonuc.innerHTML = bulunan.map(([, f], i) => `<a href="fon/${encodeURIComponent(f.kod)}/" aria-selected="${i === 0}"><b>${kacis(f.goster)}</b>${f.not ? `<i>${f.not}</i>` : ''}<small>${kacis(f.ad)}</small></a>`).join('')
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
            if (giris.value.trim() && hedef) location.href = hedef.href;
        } else if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && s.length) {
            e.preventDefault();
            const y = (i + (e.key === 'ArrowDown' ? 1 : -1) + s.length) % s.length;
            s.forEach((a, n) => a.setAttribute('aria-selected', n === y));
            s[y].scrollIntoView({ block: 'nearest' });
        }
    });
};
})();
