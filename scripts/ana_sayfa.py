"""Ana sayfa (docs/index.html): piyasa şeridi, günün hareketleri, para akışı, yüksek skorlu fonlar, araçlar.

Veriyi kendisi hesaplamaz; Hareketler, Piyasa Görünümü ve Fonlarca Skoru sayfalarının sonuçlarını özetler.
Bir bölümün verisi yoksa yalnızca o bölüm görünmez, sayfa yine üretilir.
"""

from html import escape

import pandas as pd

# Piyasa bülteni kartı. docs/bulten.html yayına girince True yapılır; o zamana kadar sayfada izi olmaz.
# Beklenen dosya docs/bulten/latest.json:
# {"tarih": "2027-01-11", "saat": "07:30", "cumle": "...", "haberler": [{"baslik": "...", "url": "https://..."}]}
BULTEN_ACIK = False

EN_AZ_BUYUKLUK = 10_000_000          # hareketler: içi boşalmış fonların anlamsız değişimleri listeye girmesin
SKOR_EN_AZ_BUYUKLUK = 500_000_000
AY_KISA = ("Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara")
TURLER = (("yat", "Yatırım"), ("byf", "BYF"), ("emk", "Emeklilik"))
PIYASA = (("BIST100", "BIST 100"), ("USD_Alis", "Dolar/TL"), ("EUR_Alis", "Euro/TL"), ("Altin_Gram", "Gram altın"))

# Fon adları bütünü büyük harfli gelir; okunur hale getirirken kısaltmalar korunur.
KISALTMA = {"RE-PIE", "BIST", "BİST", "HSYF", "TLREF", "TLREFK", "HSBC", "BBVA", "ICBC"}
KISA_KELIME = {"FON", "İŞ", "AK", "PAY", "GÜN", "YIL", "TEK", "KAR", "NAR", "GÜL", "BAL", "RAY", "PİL", "HAS", "ZEN",
               "CAN", "ADA", "ALA", "ATA", "ARK", "ARZ", "EGE", "ECE", "DIŞ", "KOÇ", "KOR", "KOZ", "NEV", "NİL", "ÇİP",
               "SKY", "SU", "ÜNİ", "YAZ", "TAÇ", "THE", "ONE"}


def _kucult(s):
    return s.replace("İ", "i").replace("I", "ı").lower()


def okunur_ad(ad):
    """'İŞ PORTFÖY ALTIN FONU' -> 'İş Portföy Altın Fonu' (yalnızca listeler için; fon kartında özgün ad yazar)."""
    def kelime(w):
        yalin = w.strip("().,'")
        if yalin in ("VE", "İLE"):
            return _kucult(w)
        if yalin in KISALTMA or any(c.isdigit() for c in w) or not any(c in "AEIİOÖUÜ" for c in yalin):
            return w
        if len(yalin) <= 3 and yalin not in KISA_KELIME:
            return w
        out, bas = "", True
        for c in w:
            out += c if bas else _kucult(c)
            bas = c in "(-/."
        return out
    return " ".join(kelime(w) for w in str(ad or "").split())


def _sayi(v, hane=2):
    return f"{v:,.{hane}f}".translate(str.maketrans(",.", ".,"))


def _yuzde(v):
    return ("+" if v > 0 else "-" if v < 0 else "") + "%" + _sayi(abs(v))


def _para(v):
    a = abs(v)
    return ("-" if v < 0 else "+") + (f"{_sayi(a / 1e9, 1)} mlr" if a >= 1e9 else f"{_sayi(a / 1e6, 0)} mn") + " ₺"


def _satir(kod, gorunen, kat, ad, deger):
    kat = f" <i>{escape(str(kat))}</i>" if kat and not pd.isna(kat) else ""
    ad = escape(okunur_ad(ad))
    return (f'<a class="sat" href="fon-karti.html?kod={escape(kod)}"><span class="m"><b>{escape(gorunen)}</b>{kat}'
            f'<small title="{ad}">{ad}</small></span>{deger}</a>')


def _piyasa(bench):
    if bench is None:
        return ""
    kutular = []
    for kolon, ad in PIYASA:
        if kolon not in bench:
            continue
        s = bench.set_index("Tarih")[kolon].dropna()
        if len(s) < 2:
            continue
        son, g = s.iloc[-1], (s.iloc[-1] / s.iloc[-2] - 1) * 100
        seri = s.tail(60)
        alt, fark = seri.min(), (seri.max() - seri.min()) or 1
        nokta = " ".join(f"{i / (len(seri) - 1) * 76:.1f},{30 - (v - alt) / fark * 28:.1f}" for i, v in enumerate(seri))
        renk = "green" if seri.iloc[-1] >= seri.iloc[0] else "red"
        t = s.index[-1]
        kutular.append(
            f'<div><span>{ad}<b>{_sayi(son, 0 if son >= 1000 else 2)}</b><small><em class="{"pos" if g >= 0 else "neg"}">{_yuzde(g)}</em>'
            f' {t.day} {AY_KISA[t.month - 1]}</small></span><svg width="76" height="32" viewBox="0 0 76 32" aria-hidden="true">'
            f'<polyline fill="none" stroke="var(--{renk})" stroke-width="1.6" points="{nokta}"/></svg></div>')
    return f'<div class="piyasa">{"".join(kutular)}</div>' if kutular else ""


def _hareketler(hareketler, buyukluk):
    dugme, panel = [], []
    for tur, etiket in TURLER:
        b = buyukluk.get(tur, {})
        uygun = [r for r in hareketler.get(tur) or [] if r["fiyat"] is not None and b.get(r["kod"], 0) >= EN_AZ_BUYUKLUK]
        if not uygun:
            continue
        uygun.sort(key=lambda r: r["fiyat"])

        def liste(sec, sinif, bos):
            return "".join(_satir(r["kod"], r.get("bist") or r["kod"], r["kat"], r["ad"],
                                  f'<span class="score-badge {sinif}">{_yuzde(r["fiyat"])}</span>') for r in sec) or f'<p class="bos">{bos}</p>'

        artan = [r for r in uygun[::-1][:5] if r["fiyat"] > 0]
        azalan = [r for r in uygun[:5] if r["fiyat"] < 0]
        ilk = not panel
        dugme.append(f'<button type="button" data-tur="{tur}"{" class=active" if ilk else ""}>{etiket}</button>')
        panel.append(f'<div class="ic2" data-tur="{tur}"{"" if ilk else " hidden"}>'
                     f'<div><h3>En çok artanlar</h3>{liste(artan, "good", "Bugün artan fon yok.")}</div>'
                     f'<div><h3>En çok azalanlar</h3>{liste(azalan, "bad", "Bugün azalan fon yok.")}</div></div>')
    if not panel:
        return ""
    return (f'<section class="card"><div class="kb"><h2>Günün hareketleri</h2><div class="seg" id="har-tur">{"".join(dugme)}</div></div>'
            f'<div id="har-panel">{"".join(panel)}</div>'
            '<p class="dip">Büyüklüğü 10 milyon TL’nin üzerindeki fonlar. <a class="baglan" id="har-tum" href="hareketler.html">Tüm hareketler</a></p></section>')


def _akis(piyasa, ay_adi):
    try:
        veri = piyasa["veri"]["acik"]["alt"]["ay"]
        toplam = piyasa["meta"]["toplam_ad"]
    except (KeyError, TypeError):
        return ""
    s = sorted(((r["ad"], r["akis_tl"]) for r in veri if r["ad"] != toplam and r["akis_tl"]), key=lambda x: -x[1])
    giren = [x for x in s[:4] if x[1] > 0]
    sec = giren + [x for x in s[-(8 - len(giren)):] if x[1] < 0]
    if not sec:
        return ""
    mx = max(abs(v) for _, v in sec)

    def satir(ad, v):
        cubuk = f'<i class="{"g" if v > 0 else "c"}" style="width:{max(2, abs(v) / mx * 100):.0f}%"></i>'
        return (f'<div class="ak"><span>{escape(ad)}</span><span class="cb"><span>{cubuk if v < 0 else ""}</span>'
                f'<span>{cubuk if v > 0 else ""}</span></span><b>{_para(v)}</b></div>')
    return (f'<section class="card"><div class="kb"><h2>Para nereye gidiyor?</h2><a class="baglan" href="piyasa-gorunumu.html">Tümünü gör</a></div>'
            f'<p class="alt">{ay_adi} ayında yatırım fonlarına giren ve çıkan para (tahmini)</p>{"".join(satir(*x) for x in sec)}</section>')


def _skor(puanli, buyukluk):
    tablo = dict(puanli or []).get("yat")
    if tablo is None:
        return ""
    t = tablo[tablo["TEFAS_Skoru"].notna()]
    b = buyukluk.get("yat", {})
    t = t[[b.get(k, 0) >= SKOR_EN_AZ_BUYUKLUK for k in t.index]].sort_values("TEFAS_Skoru", ascending=False).head(5)
    if t.empty:
        return ""
    satirlar = "".join(_satir(k, k, r["Grup"], r["Fon Adı"], f'<span class="sk">{_sayi(r["TEFAS_Skoru"], 1)}</span>') for k, r in t.iterrows())
    return ('<section class="card"><div class="kb"><h2>Fonlarca Skoru en yüksek fonlar</h2><a class="baglan" href="kategori-ozeti.html">Tüm kategoriler</a></div>'
            '<p class="alt">Her fon kendi kategorisiyle kıyaslanır. Büyüklüğü 500 milyon TL’nin üzerindeki yatırım fonları.</p>'
            f'{satirlar}</section>')


ARACLAR = """<nav class="araclar" aria-label="Araçlar">
<a class="card arac" href="karsilastirma.html" data-ikon="kars"><span><b>Fonları karşılaştırın</b><small>Üç fona kadar getiri, risk ve ücret yan yana</small></span></a>
<a class="card arac" href="optimizasyon.html" data-ikon="opt"><span><b>Dağılımınızı planlayın</b><small>Seçtiğiniz fonlar için dengeli oranlar</small></span></a>
<a class="card arac" href="portfoyum.html" data-ikon="canta"><span><b>Portföyünüzü izleyin</b><small>Veriler yalnızca sizin cihazınızda kalır</small></span></a>
</nav>"""

BULTEN = """<section class="card" id="bulten" hidden><div class="kb"><h2>Piyasa bülteni</h2><a class="baglan" href="bulten.html">Bültenin tamamı</a></div>
<p class="alt" id="bulten-zaman"></p><p class="cumle" id="bulten-cumle"></p><ul id="bulten-haber"></ul></section>
<script>
fetch('bulten/latest.json', { cache: 'no-cache' }).then(r => r.ok ? r.json() : null).then(b => {
    // Bülten hafta içi çıkar; dört günden eskiyse kart gösterilmez
    if (!b || !b.cumle || !(Date.now() - new Date(b.tarih + 'T00:00:00+03:00') < 4 * 864e5)) return;
    const el = id => document.getElementById(id);
    el('bulten-zaman').textContent = new Date(b.tarih + 'T12:00:00').toLocaleDateString('tr-TR', { day: 'numeric', month: 'long', weekday: 'long' }) + (b.saat ? ', saat ' + b.saat : '');
    el('bulten-cumle').textContent = b.cumle;
    (b.haberler || []).slice(0, 3).forEach(h => {
        const li = document.createElement('li'), guvenli = /^https:\\/\\//.test(h.url || ''), a = document.createElement(guvenli ? 'a' : 'span');
        a.textContent = h.baslik;
        if (guvenli) { a.href = h.url; a.target = '_blank'; a.rel = 'noopener'; }
        li.append(a); el('bulten-haber').append(li);
    });
    el('bulten').hidden = false;
}).catch(() => {});
</script>"""

JS = """<script>
// Hareketler eskiden bu adresteydi; kaydedilmiş ?tur= bağlantıları yeni sayfasına gitsin
if (/[?&]tur=/.test(location.search)) location.replace('hareketler.html' + location.search);
document.querySelectorAll('[data-ikon]').forEach(a => a.insertAdjacentHTML('afterbegin', ikon(a.dataset.ikon)));
document.querySelectorAll('#har-tur button').forEach(b => b.addEventListener('click', () => {
    document.querySelectorAll('#har-tur button').forEach(x => x.classList.toggle('active', x === b));
    document.querySelectorAll('#har-panel > div').forEach(p => p.hidden = p.dataset.tur !== b.dataset.tur);
    document.getElementById('har-tum').href = 'hareketler.html' + (b.dataset.tur === 'yat' ? '' : '?tur=' + b.dataset.tur);
}));
</script>"""

STIL = """
.sayfa .card { margin:0; padding:20px 22px; }
.kb { display:flex; justify-content:space-between; align-items:center; gap:8px 12px; margin-bottom:10px; flex-wrap:wrap; } .kb h2 { margin:0; }
.baglan { color:var(--blue); font-weight:500; font-size:14px; text-decoration:none; } .baglan:hover { text-decoration:underline; }
.alt, .dip { color:var(--ink-dim); font-size:14px; margin:-4px 0 10px; } .dip { margin:12px 0 0; font-size:13px; } .dip .baglan { font-size:13px; margin-left:4px; }
.piyasa { display:grid; grid-template-columns:repeat(4,1fr); background:var(--card); border:1px solid var(--line); border-radius:12px; margin-bottom:20px; }
.piyasa > div { padding:15px 20px; border-left:1px solid var(--line); display:flex; justify-content:space-between; align-items:center; gap:8px; } .piyasa > div:first-child { border-left:0; }
.piyasa span { color:var(--ink-dim); font-size:13.5px; } .piyasa b { display:block; color:var(--ink); font-size:20px; font-weight:600; } .piyasa small { font-size:13px; } .piyasa em { font-style:normal; }
.izgara { display:grid; grid-template-columns:minmax(0,1.55fr) minmax(0,1fr); gap:20px; margin-bottom:20px; } .izgara > :only-child { grid-column:1/-1; }
#bulten { margin-bottom:20px; } #bulten .cumle { font-size:17px; margin:0; } #bulten ul { margin:12px 0 0; padding:0; list-style:none; } #bulten li { padding:9px 0; border-top:1px solid var(--satir); }
#bulten li a { color:var(--ink); text-decoration:none; } #bulten li a:hover { color:var(--blue); text-decoration:underline; }
.ic2 { display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1fr); gap:26px; } .ic2 h3 { color:var(--ink-dim); font-weight:500; margin:0 0 4px; } .bos { color:var(--ink-dim); font-size:14px; }
.sat { display:flex; align-items:center; gap:12px; padding:10px 0; border-top:1px solid var(--satir); color:var(--ink); text-decoration:none; }
.sat .m { flex:1; min-width:0; } .sat b { color:var(--blue); font-weight:600; } .sat:hover b { text-decoration:underline; }
.sat i { font-style:normal; color:var(--ink-dim); font-size:13px; margin-left:6px; } .sat small { display:block; font-size:13.5px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.sk { min-width:48px; text-align:center; border-radius:6px; background:var(--ana-z); color:var(--blue); font-weight:600; padding:2px 8px; }
.ak { display:grid; grid-template-columns:minmax(90px,130px) 1fr 84px; gap:10px; align-items:center; padding:6px 0; font-size:14px; line-height:1.3; } .ak b { text-align:right; font-weight:600; white-space:nowrap; }
.cb { display:grid; grid-template-columns:1fr 1fr; height:16px; } .cb i { display:block; height:100%; border-radius:3px; } .cb .g { background:var(--green); } .cb .c { background:var(--red); margin-left:auto; }
.araclar { display:grid; gap:14px; align-content:stretch; }
.sayfa .arac { display:flex; gap:14px; align-items:center; color:var(--ink); text-decoration:none; } .arac:hover { border-color:var(--blue); } .arac svg.ik { width:24px; height:24px; color:var(--blue); }
.arac b { font-weight:600; font-size:16px; } .arac small { display:block; color:var(--ink-dim); font-size:14px; margin-top:2px; }
.yasal { color:var(--ink-dim); font-size:13px; margin:0; }
@media (max-width:1000px) { .izgara { grid-template-columns:minmax(0,1fr); } .piyasa { grid-template-columns:1fr 1fr; } .piyasa > div:nth-child(3) { border-left:0; } .piyasa > div:nth-child(n+3) { border-top:1px solid var(--line); } }
@media (max-width:820px) { .sayfa .card { padding:16px 14px; } .piyasa, .izgara, #bulten { margin-bottom:14px; } .izgara { gap:14px; } .araclar { gap:10px; } }
@media (max-width:640px) { .ic2 { grid-template-columns:minmax(0,1fr); gap:18px; } .piyasa svg { display:none; } .piyasa > div { padding:12px 14px; } .piyasa b { font-size:18px; } .kb .seg { width:100%; } }
"""


def yaz(anchor, page_shell, aylar, bench=None, hareketler=None, buyukluk=None, piyasa=None, puanli=None, fon_sayisi=None,
        yol="docs/index.html"):
    buyukluk = buyukluk or {}

    def bolum(f, *a):
        try:
            return f(*a)
        except Exception as e:
            print(f"::warning title=Ana sayfa bölümü üretilemedi ({f.__name__})::{str(e)[:300]}")
            return ""

    sayi = f" · {_sayi(fon_sayisi, 0)} fon izleniyor" if fon_sayisi else ""
    govde = f"""<div class="sayfa-bas"><h1>Günün fon piyasası</h1><p>{anchor.day} {aylar[anchor.month - 1]} {anchor.year} verileri{sayi}</p></div>
{bolum(_piyasa, bench)}
{BULTEN if BULTEN_ACIK else ''}
<div class="izgara">{bolum(_hareketler, hareketler or {}, buyukluk)}{bolum(_akis, piyasa, aylar[anchor.month - 1])}</div>
<div class="izgara">{bolum(_skor, puanli, buyukluk)}{ARACLAR}</div>
<p class="yasal">Bu sayfadaki bilgiler geçmiş verilerin özetidir, yatırım tavsiyesi değildir.</p>
{JS}"""
    with open(yol, "w", encoding="utf-8") as f:
        f.write(page_shell("FONLARCA — Günün fon piyasası", "index.html", govde, STIL))
    print(f"Ana sayfa oluşturuldu: {yol}")
