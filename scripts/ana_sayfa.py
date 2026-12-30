"""Ana sayfa (docs/index.html): fon türlerinin toplamları, günün hareketleri, yükselen/düşen fon sayısı, yüksek skorlu fonlar, araçlar.

Veriyi kendisi hesaplamaz; Hareketler ve Kiyasso Skoru sayfalarının sonuçlarını özetler.
Bir bölümün verisi yoksa yalnızca o bölüm görünmez, sayfa yine üretilir.
"""

from html import escape

import pandas as pd

from bicim import AY_KISA, okunur_ad, sayi as _sayi, yuzde as _yuzde

# Piyasa bülteni kartı. docs/bulten.html yayına girince True yapılır; o zamana kadar sayfada izi olmaz.
# Beklenen dosya docs/bulten/latest.json:
# {"tarih": "2027-01-11", "saat": "07:30", "cumle": "...", "haberler": [{"baslik": "...", "url": "https://..."}]}
BULTEN_ACIK = False

EN_AZ_BUYUKLUK = 10_000_000          # hareketler: içi boşalmış fonların anlamsız değişimleri listeye girmesin
SKOR_EN_AZ_BUYUKLUK = 500_000_000
TURLER = (("yat", "Yatırım"), ("byf", "BYF"), ("emk", "Emeklilik"))
PIYASA = (("BIST100", "BIST 100"), ("USD_Alis", "Dolar/TL"), ("EUR_Alis", "Euro/TL"), ("Altin_Gram", "Gram altın"))


def _satir(kod, gorunen, kat, ad, deger):
    kat = f" <i>{escape(str(kat))}</i>" if kat and not pd.isna(kat) else ""
    ad = escape(okunur_ad(ad))
    return (f'<a class="sat" href="fon/{escape(kod)}/"><span class="m"><b>{escape(gorunen)}</b>{kat}'
            f'<small title="{ad}">{ad}</small></span>{deger}</a>')


def piyasa_seridi(bench):
    """BIST 100, dolar, euro ve gram altın; Piyasa Görünümü sayfasının başında durur."""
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
            f'<div><span>{ad} <small>{t.day} {AY_KISA[t.month - 1]}</small><strong><b>{_sayi(son, 0 if son >= 1000 else 2)}</b><em class="{"pos" if g >= 0 else "neg"}">{_yuzde(g)}</em></strong></span>'
            f'<svg width="60" height="25" viewBox="0 0 76 32" aria-hidden="true">'
            f'<polyline fill="none" stroke="var(--{renk})" stroke-width="1.6" points="{nokta}"/></svg></div>')
    return f'<div class="piyasa">{"".join(kutular)}</div>' if kutular else ""


def _tutar(v):
    return f"{_sayi(v / 1e12, 2)} trilyon TL" if v >= 1e12 else f"{_sayi(v / 1e9, 0)} milyar TL"


def _toplamlar(toplam):
    kutular = []
    for tur, ad in (("yat", "Yatırım fonları"), ("byf", "Borsa yatırım fonları"), ("emk", "Emeklilik fonları")):
        o = toplam.get(tur)
        if not o or not o["adet"]:
            continue
        acik = f' <small>{_sayi(o["acik"], 0)} fon alım satıma açık</small>' if o.get("acik") else ""
        adres = "piyasa-gorunumu.html" + ("" if tur == "yat" else f"?tur={tur}")
        kutular.append(f'<a href="{adres}"><span>{ad}<strong><b>{_tutar(o["tutar"])}</b><em>{_sayi(o["adet"], 0)} fon</em>{acik}</strong></span></a>')
    return f'<div class="piyasa uc">{"".join(kutular)}</div>' if kutular else ""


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


DONEMLER = (("gunluk", "Gün"), ("haftalik", "Hafta"), ("aylik", "Ay"))
DONEM_ADI = {"gunluk": "günlük", "haftalik": "haftalık", "aylik": "aylık"}
TUR_ADI = {"yat": "yatırım fonunun", "byf": "BYF’nin", "emk": "emeklilik fonunun"}
SIRA_YARICAP = (62, 74, 86, 98, 110)          # yarım dairede 5 sıra, toplam 100 nokta (her nokta %1)
SIRA_NOKTA = (14, 17, 20, 23, 26)


def _noktalar():
    """Yarım dairedeki 100 noktanın yerleri; soldan sağa (açıya göre) sıralı."""
    from math import cos, pi, sin
    n = []
    for r, adet in zip(SIRA_YARICAP, SIRA_NOKTA):
        for k in range(adet):
            a = pi - pi * k / (adet - 1)
            n.append((-a, r, 120 + r * cos(a), 118 - r * sin(a)))
    return [(x, y) for _, _, x, y in sorted(n)]


def _yuzdeler(sayilar):
    """Sayıları toplamı tam 100 olan yüzdelere böler (en büyük kalan yöntemi)."""
    t = sum(sayilar)
    ham = [v * 100 / t for v in sayilar]
    tam = [int(h) for h in ham]
    for i in sorted(range(len(ham)), key=lambda i: tam[i] - ham[i])[:100 - sum(tam)]:
        tam[i] += 1
    return tam


def _yarim_daire(artan, azalan, sabit):
    yuzde = _yuzdeler([artan, sabit, azalan])
    renk = ["var(--green)"] * yuzde[0] + ["var(--ink-dim)"] * yuzde[1] + ["var(--red)"] * yuzde[2]
    soluk = ' opacity=".35"'
    daire = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.7" fill="{c}"{soluk if c == "var(--ink-dim)" else ""}/>'
                    for (x, y), c in zip(_noktalar(), renk))
    ust, ad = (yuzde[0], "Yükselen") if artan >= azalan else (yuzde[2], "Düşen")
    return (f'<svg class="yd" viewBox="0 0 240 126" role="img" aria-label="%{ust} {ad.lower()}">{daire}'
            f'<text x="120" y="98" text-anchor="middle" class="yd-b">%{ust}</text>'
            f'<text x="120" y="116" text-anchor="middle" class="yd-k">{ad}</text></svg>')


def _genislik(donem):
    """Yükselen / düşen fon sayısı: tür (Yatırım, BYF, Emeklilik) ve dönem (gün, hafta, ay) seçmeli."""
    tur_dugme, don_dugme, panel = [], [], []
    for tur, etiket in TURLER:
        for d, d_ad in DONEMLER:
            kayit = [r["fiyat"] for r in (donem.get(tur) or {}).get(d) or [] if r.get("fiyat") is not None]
            if not kayit:
                continue
            artan = sum(v > 0 for v in kayit)
            azalan = sum(v < 0 for v in kayit)
            sabit = len(kayit) - artan - azalan
            yuzde = _yuzdeler([artan, sabit, azalan])
            ilk = not panel
            if not any(f'data-tur="{tur}"' in b for b in tur_dugme):
                tur_dugme.append(f'<button type="button" data-tur="{tur}"{" class=active" if ilk else ""}>{etiket}</button>')
            if not any(f'data-don="{d}"' in b for b in don_dugme):
                don_dugme.append(f'<button type="button" data-don="{d}"{" class=active" if ilk else ""}>{d_ad}</button>')
            lej = (f'<span><i class="g"></i>Yükselen <b>{_sayi(artan, 0)}</b> (%{yuzde[0]})</span>'
                   f'<span><i class="c"></i>Düşen <b>{_sayi(azalan, 0)}</b> (%{yuzde[2]})</span>'
                   + (f'<span><i class="s"></i>Değişmeyen <b>{_sayi(sabit, 0)}</b> (%{yuzde[1]})</span>' if sabit else ""))
            panel.append(f'<div data-tur="{tur}" data-don="{d}"{"" if ilk else " hidden"}>{_yarim_daire(artan, azalan, sabit)}'
                         f'<p class="yd-lej">{lej}</p><p class="dip">{_sayi(len(kayit), 0)} {TUR_ADI[tur]} {DONEM_ADI[d]} '
                         f'fiyat değişimine göre.</p></div>')
    if not panel:
        return ""
    return (f'<section class="card" id="gen"><div class="kb"><h2>Yükselen / düşen fon sayısı</h2></div>'
            f'<div class="gen-sec"><div class="seg" id="gen-tur">{"".join(tur_dugme)}</div>'
            f'<div class="seg" id="gen-don">{"".join(don_dugme)}</div></div>'
            f'<div id="gen-panel">{"".join(panel)}</div></section>')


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
    return ('<section class="card"><div class="kb"><h2>Kiyasso Skoru en yüksek fonlar</h2><a class="baglan" href="kategori-ozeti.html">Tüm kategoriler</a></div>'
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
// Yükselen / düşen: tür ve dönem birlikte seçilir; o tür için o dönem yoksa ilk var olan gösterilir
document.querySelectorAll('#gen-tur button, #gen-don button').forEach(b => b.addEventListener('click', () => {
    const grup = b.parentElement;
    grup.querySelectorAll('button').forEach(x => x.classList.toggle('active', x === b));
    const tur = document.querySelector('#gen-tur .active').dataset.tur, don = document.querySelector('#gen-don .active').dataset.don;
    const paneller = [...document.querySelectorAll('#gen-panel > div')];
    const sec = paneller.find(p => p.dataset.tur === tur && p.dataset.don === don) || paneller.find(p => p.dataset.tur === tur);
    paneller.forEach(p => p.hidden = p !== sec);
}));
</script>"""

SERIT_STIL = """
.piyasa { display:grid; grid-template-columns:repeat(4,1fr); background:var(--card); border:1px solid var(--line); border-radius:12px; margin-bottom:20px; }
.piyasa > * { padding:9px 18px; border-left:1px solid var(--line); display:flex; justify-content:space-between; align-items:center; gap:8px; color:inherit; text-decoration:none; } .piyasa > *:first-child { border-left:0; }
.piyasa span { color:var(--ink-dim); font-size:13px; } .piyasa strong { display:flex; align-items:baseline; gap:8px; } .piyasa b { color:var(--ink); font-size:18px; font-weight:600; } .piyasa small { font-size:12px; margin-left:3px; } .piyasa em { font-style:normal; font-size:13px; }
.piyasa.uc { grid-template-columns:repeat(3,1fr); } .piyasa.uc small { margin-left:0; } .piyasa.uc strong { flex-wrap:wrap; column-gap:8px; row-gap:0; } .piyasa.uc small, .piyasa.uc em { font-weight:400; } .piyasa a:hover b { color:var(--blue); text-decoration:underline; }
@media (max-width:1000px) { .piyasa:not(.uc) { grid-template-columns:1fr 1fr; } .piyasa:not(.uc) > :nth-child(3) { border-left:0; } .piyasa:not(.uc) > :nth-child(n+3) { border-top:1px solid var(--line); } }
@media (max-width:820px) { .piyasa { margin-bottom:14px; } }
@media (max-width:640px) { .piyasa:not(.uc) { grid-template-columns:repeat(4,auto); } .piyasa svg, .piyasa small { display:none; } .piyasa > * { padding:8px 4px; justify-content:center; text-align:center; } .piyasa:not(.uc) > :nth-child(3) { border-left:1px solid var(--line); } .piyasa:not(.uc) > :nth-child(n+3) { border-top:0; } .piyasa span { font-size:12px; white-space:nowrap; } .piyasa strong { display:block; } .piyasa b { display:block; font-size:15.5px; line-height:1.3; } .piyasa em { font-size:12px; } .piyasa.uc { grid-template-columns:repeat(3,auto); } .piyasa.uc b { font-size:14.5px; } }
"""

STIL = SERIT_STIL + """
.sayfa .card { margin:0; padding:20px 22px; }
.kb { display:flex; justify-content:space-between; align-items:center; gap:8px 12px; margin-bottom:10px; flex-wrap:wrap; } .kb h2 { margin:0; }
.baglan { color:var(--blue); font-weight:500; font-size:14px; text-decoration:none; } .baglan:hover { text-decoration:underline; }
.alt, .dip { color:var(--ink-dim); font-size:14px; margin:-4px 0 10px; } .dip { margin:12px 0 0; font-size:13px; } .dip .baglan { font-size:13px; margin-left:4px; }
.izgara { display:grid; grid-template-columns:minmax(0,1.55fr) minmax(0,1fr); gap:20px; margin-bottom:20px; } .izgara > :only-child { grid-column:1/-1; }
#bulten { margin-bottom:20px; } #bulten .cumle { font-size:17px; margin:0; } #bulten ul { margin:12px 0 0; padding:0; list-style:none; } #bulten li { padding:9px 0; border-top:1px solid var(--satir); }
#bulten li a { color:var(--ink); text-decoration:none; } #bulten li a:hover { color:var(--blue); text-decoration:underline; }
.ic2 { display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1fr); gap:26px; } .ic2 h3 { color:var(--ink-dim); font-weight:500; margin:0 0 4px; } .bos { color:var(--ink-dim); font-size:14px; }
.sat { display:flex; align-items:center; gap:12px; padding:10px 0; border-top:1px solid var(--satir); color:var(--ink); text-decoration:none; }
.sat .m { flex:1; min-width:0; } .sat b { color:var(--blue); font-weight:600; } .sat:hover b { text-decoration:underline; }
.sat i { font-style:normal; color:var(--ink-dim); font-size:13px; margin-left:6px; } .sat small { display:block; font-size:13.5px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.sk { min-width:48px; text-align:center; border-radius:6px; background:var(--ana-z); color:var(--blue); font-weight:600; padding:2px 8px; }
.gen-sec { display:flex; justify-content:space-between; gap:8px; flex-wrap:wrap; margin-bottom:6px; }
.yd { display:block; width:100%; max-width:340px; margin:4px auto 0; } .yd-b { font-size:24px; font-weight:600; fill:var(--ink); } .yd-k { font-size:12px; fill:var(--ink-dim); }
.yd-lej { display:flex; justify-content:center; gap:6px 18px; flex-wrap:wrap; margin:10px 0 0; font-size:14px; color:var(--ink-dim); } .yd-lej b { color:var(--ink); font-weight:600; }
.yd-lej i { display:inline-block; width:9px; height:9px; border-radius:50%; margin-right:6px; } .yd-lej .g { background:var(--green); } .yd-lej .c { background:var(--red); } .yd-lej .s { background:var(--ink-dim); opacity:.35; }
#gen .dip { text-align:center; }
.araclar { display:grid; gap:14px; align-content:stretch; }
.sayfa .arac { display:flex; gap:14px; align-items:center; color:var(--ink); text-decoration:none; } .arac:hover { border-color:var(--blue); } .arac svg.ik { width:24px; height:24px; color:var(--blue); }
.arac b { font-weight:600; font-size:16px; } .arac small { display:block; color:var(--ink-dim); font-size:14px; margin-top:2px; }
.yasal { color:var(--ink-dim); font-size:13px; margin:0; }
@media (max-width:1000px) { .izgara { grid-template-columns:minmax(0,1fr); } }
@media (max-width:820px) { .sayfa .card { padding:16px 14px; } .izgara, #bulten { margin-bottom:14px; } .izgara { gap:14px; } .araclar { gap:10px; } }
@media (max-width:640px) { .ic2 { grid-template-columns:minmax(0,1fr); gap:18px; } .kb .seg { width:100%; } }
"""


def yaz(anchor, page_shell, aylar, toplam=None, hareketler=None, buyukluk=None, puanli=None,
        yol="docs/index.html"):
    buyukluk = buyukluk or {}

    def bolum(f, *a):
        try:
            return f(*a)
        except Exception as e:
            print(f"::warning title=Ana sayfa bölümü üretilemedi ({f.__name__})::{str(e)[:300]}")
            return ""

    govde = f"""<div class="sayfa-bas"><h1>Günün fon piyasası</h1><p>{anchor.day} {aylar[anchor.month - 1]} {anchor.year} verileri</p></div>
{bolum(_toplamlar, toplam or {})}
{BULTEN if BULTEN_ACIK else ''}
<div class="izgara">{bolum(_hareketler, hareketler or {}, buyukluk)}{bolum(_genislik, (hareketler or {}).get('donem') or {})}</div>
<div class="izgara">{bolum(_skor, puanli, buyukluk)}{ARACLAR}</div>
<p class="yasal">Toplam tutar, bazı fonlar başka fonlara yatırım yaptığı için bir miktar çift sayım içerir.</p>
<p class="yasal">Bu sayfadaki bilgiler geçmiş verilerin özetidir, yatırım tavsiyesi değildir.</p>
{JS}"""
    with open(yol, "w", encoding="utf-8") as f:
        f.write(page_shell("Kiyasso — Günün fon piyasası", "index.html", govde, STIL))
    print(f"Ana sayfa oluşturuldu: {yol}")
