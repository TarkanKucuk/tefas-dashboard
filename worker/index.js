// FONLARCA fiyat sorgusu (Cloudflare Worker)
// GET /api/fiyat?tip=yerli|yabanci|kripto&kod=THYAO
//  - Kripto (USD, son 24 saatlik değişim): TradingView, yedek Finnhub (BINANCE:<KOD>USDT)
//  - Ana kaynak TradingView tarayıcısı: ad + son TAMAMLANMIŞ seansın resmi kapanışı (seans tarihiyle)
//  - Yedek: yabanci -> Finnhub /quote (FINNHUB_API_KEY Cloudflare "Secret" olarak tanımlı olmalı), yerli -> Yahoo
//  - Yerli BYF'ler buraya gelmez: fiyatları TEFAS'tan, data/piyasa_fiyatlari.json içinde (scripts/export_byf_kartlari.py)
// Dönen: {kod, ad, kapanis, onceki, tarih, onceki_tarih, kaynak}  (tarih: YYYY-MM-DD, bilinmiyorsa null)
// Diğer tüm istekler (sayfalar, veriler) doğrudan statik dosya olarak sunulur.

const TR_UTC = 3;                 // Türkiye UTC+3
const BIST_KAPANIS = [18, 30];    // bu saatten sonra bugünün kapanışı da geçerli
const NY_KAPANIS = [16, 20];      // resmi kapanış 16:00; TradingView verisi 15 dk gecikmeli
const UA = { 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36' };
const ONBELLEK_SN = 300;
// Sitenin GitHub Pages kopyasında Worker yok; oradaki Portföyüm sayfası fiyatı buradan sorar.
const IZINLI_SITELER = ['https://tarkankucuk.github.io'];

const json = (obj, status = 200, ek = {}) => new Response(JSON.stringify(obj), {
  status,
  headers: { 'content-type': 'application/json; charset=utf-8', 'access-control-allow-origin': '*', ...ek },
});

// ---------------------------------------------------------------- zaman yardımcıları
const NY = new Intl.DateTimeFormat('en-US', {
  timeZone: 'America/New_York', hourCycle: 'h23',
  year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', weekday: 'short',
});
export function nyParcalar(ts) {
  const p = {};
  for (const x of NY.formatToParts(new Date(ts * 1000))) p[x.type] = x.value;
  return { tarih: `${p.year}-${p.month}-${p.day}`, dk: Number(p.hour) * 60 + Number(p.minute), hiciGunu: ['Sat', 'Sun'].includes(p.weekday) };
}
export function trSimdi(ms = Date.now()) {
  const d = new Date(ms + TR_UTC * 3600 * 1000);
  return { tarih: d.toISOString().slice(0, 10), dk: d.getUTCHours() * 60 + d.getUTCMinutes(), haftaSonu: [0, 6].includes(d.getUTCDay()) };
}
const gunEkle = (iso, n) => { const d = new Date(iso + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };

// ---------------------------------------------------------------- yabancı: Finnhub (yedek)
// Finnhub /quote: c = son işlem (regüler seans), pc = bir önceki kapanış, t = son işlem zamanı (unix)
export function finnhubKapanis(q) {
  if (!q || !q.t || !q.c) return { hata: 'Finnhub boş yanıt döndürdü (kod yanlış olabilir)' };
  const ny = nyParcalar(q.t);
  if (!ny.hiciGunu && ny.dk >= 9 * 60 + 30 && ny.dk < 16 * 60) {
    // ABD seansı sürüyor: bugünün fiyatı kapanış değil -> son tamamlanmış kapanış (pc)
    if (!q.pc) return { hata: 'ABD seansı sürüyor, önceki kapanış bulunamadı' };
    return { kapanis: q.pc, onceki: null, tarih: null, bilgi: 'ABD seansı sürüyor; son tamamlanmış kapanış gösteriliyor' };
  }
  if (!ny.hiciGunu && ny.dk > 16 * 60 + 10) return { hata: 'After-market zamanı; resmi kapanış seans sonrası güncellenecek' };
  return { kapanis: q.c, onceki: q.pc || null, tarih: ny.tarih };
}

async function yabanciFiyat(kod, env) {
  if (!env.FINNHUB_API_KEY) return { durum: 503, govde: { hata: 'FINNHUB_API_KEY tanımlı değil (Cloudflare → Settings → Variables and Secrets)' } };
  const f = (yol) => fetch(`https://finnhub.io/api/v1/${yol}&token=${env.FINNHUB_API_KEY}`, { headers: UA });
  const [rq, rp] = await Promise.all([f(`quote?symbol=${encodeURIComponent(kod)}`), f(`stock/profile2?symbol=${encodeURIComponent(kod)}`).catch(() => null)]);
  if (rq.status === 429) return { durum: 429, govde: { hata: 'Finnhub istek sınırı doldu, biraz sonra tekrar deneyin' } };
  if (!rq.ok) return { durum: 502, govde: { hata: `Finnhub hata ${rq.status}` } };
  const k = finnhubKapanis(await rq.json());
  if (k.hata) return { durum: 404, govde: { hata: k.hata } };
  let ad = kod;
  try { if (rp && rp.ok) ad = (await rp.json()).name || kod; } catch (e) { /* ad zorunlu değil */ }
  return { durum: 200, govde: { kod, ad, kapanis: k.kapanis, onceki: k.onceki, tarih: k.tarih, bilgi: k.bilgi || null, kaynak: 'Finnhub' } };
}

// ---------------------------------------------------------------- yerli: Yahoo (yedek)
// Seri: [[YYYY-MM-DD, kapanış], ...]. Son TAMAMLANMIŞ seansın kapanışı + ondan önceki kapanış.
export function sonIkiKapanis(seri, simdi) {
  const sonGecerli = simdi.dk >= BIST_KAPANIS[0] * 60 + BIST_KAPANIS[1] ? simdi.tarih : gunEkle(simdi.tarih, -1);
  const g = seri.filter(x => x[0] <= sonGecerli);
  if (!g.length) return null;
  const s = g[g.length - 1], o = g.length > 1 ? g[g.length - 2] : null;
  return { kapanis: s[1], tarih: s[0], onceki: o ? o[1] : null, onceki_tarih: o ? o[0] : null };
}

async function yahooYerli(kod) {
  const r = await fetch(`https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(kod)}.IS?range=1mo&interval=1d`, { headers: UA });
  if (!r.ok) throw new Error('Yahoo ' + r.status);
  const j = (await r.json()).chart.result[0];
  const cl = j.indicators.quote[0].close;
  const seri = [];
  j.timestamp.forEach((ts, i) => { if (cl[i] != null) seri.push([new Date((ts + TR_UTC * 3600) * 1000).toISOString().slice(0, 10), cl[i]]); });
  seri.sort((a, b) => (a[0] < b[0] ? -1 : 1));
  return { seri, ad: j.meta && (j.meta.longName || j.meta.shortName) || null };
}

// ---------------------------------------------------------------- TradingView tarayıcısı (ana kaynak)
// d = [ad, time, time[1], time[2], close, close[1], close[2]]; ilk bar seans sürüyorsa yarım, bazen de
// henüz başlamamış seansa ait olabilir -> tamamlanmamışsa bir önceki bara geçilir.
const isoGun = (tip, ts) => ts == null ? null : (tip === 'yerli' ? trSimdi(ts * 1000).tarih : nyParcalar(ts).tarih);
export function tarayiciKapanis(tip, d, ms = Date.now()) {
  const simdi = tip === 'yerli' ? trSimdi(ms) : nyParcalar(ms / 1000);
  const [sa, dk] = tip === 'yerli' ? BIST_KAPANIS : NY_KAPANIS;
  const t = d.slice(1, 4).map(x => isoGun(tip, x)), c = d.slice(4, 7);
  const bitti = i => t[i] && (t[i] < simdi.tarih || (t[i] === simdi.tarih && simdi.dk >= sa * 60 + dk));
  const i = [0, 1].find(bitti);
  if (i === undefined || c[i] == null) return null;
  return { kapanis: c[i], tarih: t[i], onceki: c[i + 1] ?? null, onceki_tarih: c[i + 1] != null ? t[i + 1] ?? null : null };
}
async function tarayiciFiyat(tip, kod) {
  const r = await fetch(`https://scanner.tradingview.com/${tip === 'yerli' ? 'turkey' : 'america'}/scan`, {
    method: 'POST', headers: { ...UA, 'content-type': 'application/json' },
    body: JSON.stringify({ columns: ['description', 'time', 'time[1]', 'time[2]', 'close', 'close[1]', 'close[2]'], filter: [{ left: 'name', operation: 'in_range', right: [kod] }], range: [0, 5] }),
  });
  if (!r.ok) throw new Error('TradingView ' + r.status);
  const x = ((await r.json()).data || [])[0];
  const k = x && tarayiciKapanis(tip, x.d);
  return k ? { kod, ad: x.d[0] || kod, ...k, kaynak: 'TradingView' } : null;
}

// ---------------------------------------------------------------- kripto (7/24 işlem görür; anlık fiyat)
const KRIPTO_SIRA = 300;          // yalnızca piyasa değeri en büyük bu kadar kripto (aynı kodlu küçük coin'ler karışmasın)
export function kriptoSonuc(kod, ad, fiyat, degisim, kaynak, ms = Date.now()) {
  const s = trSimdi(ms), iki = n => String(n).padStart(2, '0');
  return { kod, ad: ad || kod, kapanis: fiyat, onceki: degisim != null && degisim > -100 ? fiyat / (1 + degisim / 100) : null,
    tarih: s.tarih, saat: iki(Math.floor(s.dk / 60)) + ':' + iki(s.dk % 60), kaynak };
}
async function kriptoFiyat(kod, env) {
  let bilinmiyor = false;
  try {
    const r = await fetch('https://scanner.tradingview.com/coin/scan', {
      method: 'POST', headers: { ...UA, 'content-type': 'application/json' },
      body: JSON.stringify({ columns: ['base_currency_desc', 'close', '24h_close_change|5', 'crypto_total_rank'],
        filter: [{ left: 'base_currency', operation: 'equal', right: kod }], sort: { sortBy: 'crypto_total_rank', sortOrder: 'asc' }, range: [0, 1] }),
    });
    if (r.ok) {
      const x = ((await r.json()).data || [])[0];
      if (x && x.d[1] > 0 && x.d[3] && x.d[3] <= KRIPTO_SIRA) return { durum: 200, govde: kriptoSonuc(kod, x.d[0], x.d[1], x.d[2], 'TradingView') };
      bilinmiyor = true;
    }
  } catch (e) { /* yedeğe geç */ }
  if (!bilinmiyor && env.FINNHUB_API_KEY) {
    const r = await fetch(`https://finnhub.io/api/v1/quote?symbol=${encodeURIComponent('BINANCE:' + kod + 'USDT')}&token=${env.FINNHUB_API_KEY}`, { headers: UA });
    const q = r.ok ? await r.json() : null;
    if (q && q.c > 0) return { durum: 200, govde: kriptoSonuc(kod, null, q.c, q.pc > 0 ? (q.c / q.pc - 1) * 100 : null, 'Finnhub') };
  }
  return { durum: 404, govde: { hata: `${kod} bulunamadı (en büyük ${KRIPTO_SIRA} kripto desteklenir)` } };
}

async function yerliFiyat(kod) {
  const y = await yahooYerli(kod).catch(() => null);
  const sonuc = y && sonIkiKapanis(y.seri, trSimdi());
  if (!sonuc) return { durum: 404, govde: { hata: `${kod} için Borsa İstanbul fiyatı bulunamadı (kod yanlış olabilir)` } };
  return { durum: 200, govde: { kod, ad: y.ad || kod, ...sonuc, kaynak: 'Yahoo' } };
}

// ---------------------------------------------------------------- yönlendirme
export async function fiyatIstegi(request, env, ctx) {
  const url = new URL(request.url);
  const site = request.headers.get('sec-fetch-site');
  if (site === 'cross-site' && !IZINLI_SITELER.includes(request.headers.get('origin'))) return json({ hata: 'İzin verilmeyen istek' }, 403);
  const tip = url.searchParams.get('tip');
  const kod = (url.searchParams.get('kod') || '').trim().toUpperCase().replace(/\.IS$/, '');
  if (!['yerli', 'yabanci', 'kripto'].includes(tip) || !/^[A-Z0-9][A-Z0-9.\-]{0,11}$/.test(kod)) return json({ hata: 'Geçersiz tip veya kod' }, 400);

  const anahtar = new Request(`${url.origin}/api/fiyat?tip=${tip}&kod=${encodeURIComponent(kod)}`);
  const onbellek = typeof caches !== 'undefined' ? caches.default : null;
  if (onbellek) { const hit = await onbellek.match(anahtar); if (hit) return hit; }

  let s;
  try {
    const tv = tip === 'kripto' ? null : await tarayiciFiyat(tip, kod).catch(() => null);
    s = tip === 'kripto' ? await kriptoFiyat(kod, env) : tv ? { durum: 200, govde: tv } : (tip === 'yerli' ? await yerliFiyat(kod) : await yabanciFiyat(kod, env));
  }
  catch (e) { s = { durum: 502, govde: { hata: 'Kaynak hatası: ' + String(e.message || e).slice(0, 120) } }; }
  const yanit = json(s.govde, s.durum, { 'cache-control': s.durum === 200 ? `public, max-age=${ONBELLEK_SN}` : 'no-store' });
  if (onbellek && s.durum === 200 && ctx && ctx.waitUntil) ctx.waitUntil(onbellek.put(anahtar, yanit.clone()));
  return yanit;
}

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    if (url.pathname === '/api/fiyat') return fiyatIstegi(request, env, ctx);
    return env.ASSETS.fetch(request);
  },
};
