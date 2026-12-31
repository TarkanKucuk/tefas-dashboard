/* İngilizce site: docs/*.html ve docs/fon/<KOD>/ sayfalarının çevrilmiş kopyalarını docs/en/ altına yazar.
   Sözlük docs/en.js'dedir. Bütün sayfalar üretildikten sonra çalışır:  node scripts/ingilizce.mjs
   Türkçe sayfalara yalnızca "bu sayfanın İngilizcesi" bilgisini (hreflang) ekler, site haritasına /en/ adreslerini yazar. */
import fs from 'fs';
import '../docs/en.js';

const D = 'docs/', SITE = /^SITE = "(.+)"/m.exec(fs.readFileSync('scripts/bicim.py', 'utf8'))[1];
// Rehber ve sözlük metinleri iki dilde birlikte rehber.json'dadır (["Türkçe", "English"] çiftleri)
const REHBER = JSON.parse(fs.readFileSync('rehber.json', 'utf8')), CIFT = new Map();
(function topla(d) {
    if (Array.isArray(d) && d.length === 2 && d.every(x => typeof x === 'string')) CIFT.set(d[0], d[1]);
    else if (d && typeof d === 'object') Object.values(d).forEach(topla);
})(REHBER);
for (const s of [REHBER.rehber, REHBER.sozluk_sayfasi, ...REHBER.yazilar]) CIFT.set(s.ad[0] + ' | Kiyasso', s.ad[1] + ' | Kiyasso');
const REHBER_SAYFA = new Set(['rehber', 'sozluk', ...REHBER.yazilar.map(y => y.dosya)]);
let rehberde = false;
const SAYFALAR = ['index', 'hareketler', 'piyasa-gorunumu', 'fon-listeleme', 'kiyasso-skoru', 'yeni-fonlar', 'karsilastirma', 'optimizasyon',
    'hakkimizda', 'yontem', 'gizlilik', 'rehber', 'sozluk', ...REHBER.yazilar.map(y => y.dosya), 'favoriler', 'portfoyum', 'fon-karti', 'kap', '404'];
const oku = f => fs.readFileSync(D + f, 'utf8');
const coz = s => s.replace(/&nbsp;/g, '\u00a0').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#x27;|&#39;/g, "'").replace(/&amp;/g, '&');
const kac = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/\u00a0/g, '&nbsp;');
const cv = s => kac((rehberde && CIFT.get(coz(s).trim())) || cevirSabit(coz(s)));

// Betik ve stil dışında kalan metinleri ve öznitelikleri çevirir
function metinler(h) {
    return h.split(/(<script[\s\S]*?<\/script>|<style[\s\S]*?<\/style>|<!--[\s\S]*?-->)/).map((p, i) => i % 2 ? p : p
        .replace(/<option>([^<]+)<\/option>/g, (m, t) => `<option value="${t}">${t}</option>`)
        .replace(/>([^<>]*[^\s<>][^<>]*)</g, (m, t) => '>' + cv(t) + '<')
        .replace(/(\s(?:title|placeholder|aria-label|alt)=")([^"]+)"/g, (m, b, t) => b + cv(t) + '"')).join('');
}
// Ortak dosyalar (görünüm, betik, simge) sitenin kökünde; /en/ altından bir üst klasöre bakılır
const ortak = h => h.replace(/((?:href|src)=")((?:tema|fon-karti)\.(?:css|js)|manifest\.json|apple-touch-icon\.png|icon-192\.png|logo\.jpg)/g, '$1../$2')
    .replace(/(<script src="\.\.\/)tema\.js(\?v=\d+)?"/, (m, b, v) => `${b}en.js${v || ''}"></script>\n${m}`);
const diller = yol => `<link rel="alternate" hreflang="tr" href="${SITE}/${yol}">\n<link rel="alternate" hreflang="en" href="${SITE}/en/${yol}">\n<link rel="alternate" hreflang="x-default" href="${SITE}/${yol}">`;

const SPK = /<p class="spk">([\s\S]*?)<\/p>/, SPK_HEPSI = new RegExp(SPK.source, 'g');
function ingilizce(h, yol) {
    const tr = h;
    if (!h.includes('<html lang="tr">') || !/src="tema\.js/.test(h)) throw new Error(yol + ': beklenen sayfa iskeleti bulunamadı');
    h = metinler(ortak(h.replace('<html lang="tr">', '<html lang="en">')));
    h = h.replace(/(<meta name="description" content=")([^"]+)"/, (m, b, t) => b + cv(t) + '"');
    // Resmî SPK uyarısının çevirisi altına Türkçe aslı eklenir (en.js lang="tr" olan bölümü çevirmez)
    const asil = SPK.exec(tr); if (asil) h = h.replace(SPK_HEPSI, m => `${m}<p class="spk-asil">Official Turkish text</p><p class="spk" lang="tr">${asil[1]}</p>`);
    // Fon sayfalarının paylaşım bilgisi aşağıda ayrıca yazılır
    if (!yol.startsWith('fon/')) h = h.replace(/(<meta property="og:(?:title|description)" content=")([^"]+)"/g, (m, b, t) => b + cv(t) + '"').replace(`<meta property="og:url" content="${SITE}/`, `<meta property="og:url" content="${SITE}/en/`);
    return h.replace(`<link rel="canonical" href="${SITE}/`, `<link rel="canonical" href="${SITE}/en/`);
}
function yaz(yol, h) { fs.mkdirSync(D + yol.replace(/[^/]+$/, ''), { recursive: true }); fs.writeFileSync(D + yol, h); }
// Aranabilir sayfada (canonical'ı olan) iki dilin adresi birbirine bağlanır; yeniden çalıştırılırsa tekrar eklenmez
function bagla(h, yol) {
    const k = /<link rel="canonical"[^>]*>/;
    return k.test(h) ? h.replace(/<link rel="alternate" hreflang[^>]*>\n?/g, '').replace(k, m => m + '\n' + diller(yol)) : h;
}

fs.rmSync(D + 'en', { recursive: true, force: true });
let n = 0;
for (const ad of SAYFALAR) {
    if (!fs.existsSync(D + ad + '.html')) { console.log(`Uyarı: ${ad}.html yok, İngilizcesi yazılmadı`); continue; }
    cevirSayfa(ad);
    rehberde = REHBER_SAYFA.has(ad);
    const yol = ad === 'index' ? '' : ad, tr = oku(ad + '.html');
    let en = ingilizce(tr, ad);
    if (ad === '404') en = en.replace(`KOK_YOL + '">'`, `KOK_YOL + 'en/">'`);
    // Sözlük İngilizce sayfada İngilizce alfabeye göre dizilir
    if (ad === 'sozluk') en = en.replace(/<dl>([\s\S]*?)<\/dl>/, (m, ic) => '<dl>' + ic.match(/<dt>[\s\S]*?<\/dd>\n?/g).sort((a, b) => a.localeCompare(b, 'en')).join('') + '</dl>');
    yaz(`en/${ad}.html`, bagla(en, yol));
    const b = bagla(tr, yol); if (b !== tr) fs.writeFileSync(D + ad + '.html', b);
    n++;
}

// Eski adres (yalnızca GitHub Pages kopyası için; asıl sitede docs/_redirects yönlendirir)
for (const ad of ['kategori-ozeti']) yaz(`en/${ad}.html`, oku(ad + '.html').replace(`canonical" href="${SITE}/`, `canonical" href="${SITE}/en/`));

rehberde = false;

// "Fonu tanıyalım": Türkçe metin çıkarılır; yorumun İngilizcesi varsa çeviriden sonra yerine yazılır
const YORUM = fs.existsSync('fon_yorumlari_en.json') ? JSON.parse(fs.readFileSync('fon_yorumlari_en.json', 'utf8')) : {};
const TR_YORUM = fs.existsSync('fon_yorumlari.json') ? JSON.parse(fs.readFileSync('fon_yorumlari.json', 'utf8')) : {};
const yorumEn = kod => YORUM[kod] && TR_YORUM[kod] && YORUM[kod].tarih === TR_YORUM[kod].tarih ? YORUM[kod] : null;
const BOLUM = /<section class="card tani"[\s\S]*?<\/section>/, SABLON = BOLUM.exec(oku('fon-karti.html'));
if (!SABLON) throw new Error('fon-karti.html: "tani" bölümü bulunamadı');
function yorumYaz(h, y) {
    const madde = t => { const i = t.indexOf(': '); return i < 0 ? `<li><b>${kac(t)}</b></li>` : `<li><b>${kac(t.slice(0, i))}</b><span>${kac(t[i + 2].toUpperCase() + t.slice(i + 3))}</span></li>`; };
    const ic = { ozet: kac(y.ozet), strateji: y.strateji.map(t => `<p>${kac(t)}</p>`).join(''), iyi: y.iyi.map(madde).join(''), zor: y.zor.map(madde).join(''),
        kime: `<p class="on">${kac([y.not, y.yakin, y.uzak].filter(Boolean).join(' '))}</p>` };
    for (const k in ic) { const v = h.replace(new RegExp(`(id="tani-${k}">)(</)`), (m, a, b) => a + ic[k] + b); if (v === h) throw new Error('tani-' + k + ' yeri bulunamadı'); h = v; }
    return h.replace('id="tani" hidden', 'id="tani"');
}
cevirSayfa('fon');
for (const kod of fs.existsSync(D + 'fon') ? fs.readdirSync(D + 'fon') : []) {
    const yol = `fon/${kod}/`, tr = oku(yol + 'index.html'), yorum = yorumEn(kod);
    let en = ingilizce(tr.replace(BOLUM, () => yorum ? SABLON[0] : '').replace(/(<meta (?:name="description"|property="og:description") content=")[^"]*"/g, '$1"'), yol);
    if (yorum) en = yorumYaz(en, yorum);
    const al = (re) => (re.exec(en) || [])[1], deger = ad => al(new RegExp(`<dt>${ad.replace(/[()]/g, '\\$&')}</dt><dd>([^<]+)</dd>`));
    const yil = al(/<div class="h">1 year<\/div><div class="v[^"]*">([^<]+)</), risk = deger('Risk level'), ucret = deger('Management fee (annual)');
    const baslik = al(/<title>(.*?) \| Kiyasso<\/title>/) || kod;
    const bilgi = [yil && yil !== '—' && `1-year return ${yil}`, risk && `risk level ${risk.replace(/ /g, '')}`, ucret && `annual management fee ${ucret}`].filter(Boolean).join(', ');
    const acik = `${baslik}: ${yorum ? kac(yorum.ozet) + ' ' : ''}${bilgi ? bilgi[0].toUpperCase() + bilgi.slice(1) + '. ' : ''}${yorum ? '' : 'Latest price, return chart and asset allocation of this Turkish fund.'}`.trim();
    en = en.replace(/(<meta (?:name="description"|property="og:description") content=")[^"]*"/g, (m, b) => b + acik + '"')
        .replace(/(<meta property="og:url" content="[^"]*?)\/fon\//, '$1/en/fon/');
    yaz(`en/${yol}index.html`, bagla(en, yol));
    const b = bagla(tr, yol); if (b !== tr) fs.writeFileSync(D + yol + 'index.html', b);
    n++;
}

if (fs.existsSync(D + 'sitemap.xml')) {
    const h = oku('sitemap.xml').replace(/<url><loc>[^<]*\/en\/.*\n/g, '');
    const ek = [...h.matchAll(/<url><loc>.*\n/g)].map(m => m[0].replace(`<loc>${SITE}/`, `<loc>${SITE}/en/`)).join('');
    fs.writeFileSync(D + 'sitemap.xml', h.replace('</urlset>', ek + '</urlset>'));
}
const eksik = cevrilmeyenler().filter(s => !/Portföy|PORTFÖY|EYF|BYF|FONU|EMEKLİLİK| - .* \| Kiyasso/.test(s));
console.log(`[ingilizce] ${n} sayfa yazıldı, sözlükte olmayan ${eksik.length} metin`);
for (const s of eksik.slice(0, 40)) console.log('  - ' + s.slice(0, 300));
