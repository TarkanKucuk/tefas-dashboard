"""Rehber yazıları ve sözlük sayfaları. Metinler iki dilde birlikte rehber.json'dadır:
her metin ["Türkçe", "English"] çiftidir. Türkçe sayfaları bu dosya, İngilizcelerini scripts/ingilizce.mjs yazar.

Yazı gövdesi bloklardan oluşur:
  ["h", çift]  başlık        ["p", çift, ...]  paragraflar      ["li", çift, ...]  maddeler
  ["a", adres, çift]  bağlantı        ["tb", [başlık çiftleri], [satır çiftleri], ...]  tablo
  ["risk", [önceki bloklar], [sonraki bloklar]]  risk değerine göre tipik düşüş tablosu (veriden hesaplanır)
Metinlere sık değişen rakam (vergi oranı, nitelikli yatırımcı tutarı) yazılmaz.
"""
import json
from html import escape

import pandas as pd

from bicim import sayi

with open("rehber.json", encoding="utf-8") as _f:
    VERI = json.load(_f)

EN_AZ_FON = 10      # bir risk değerinde bundan az fon varsa o satır yazılmaz

STIL = """
.rh-yol{margin:0 0 6px;font-size:14px;} .rh-yol a{color:var(--blue);text-decoration:none;} .rh-yol a:hover{text-decoration:underline;}
.rh-liste{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:14px;}
.yazi-sayfa>h2{margin-top:26px;} .rh-liste a.card{margin:0;} .rh-liste a{display:block;color:var(--ink);text-decoration:none;} .rh-liste a:hover b{text-decoration:underline;}
.rh-liste b{display:block;font-size:17px;font-weight:600;line-height:1.35;margin-bottom:6px;} .rh-liste span{font-size:14px;line-height:1.5;color:var(--ink-dim);}
.yazi-sayfa .rh-kaydir{overflow-x:auto;} .yazi-sayfa .rh-risk{max-width:380px;}
.yazi-sayfa dl{margin:0;} .yazi-sayfa dt{font-size:16px;font-weight:600;scroll-margin-top:90px;} .yazi-sayfa dd{margin:2px 0 18px;font-size:16px;line-height:1.6;}
.rh-diger{max-width:760px;margin-top:22px;} .rh-diger h2{margin:0 0 8px;font-size:17px;font-weight:600;} .rh-diger ul{margin:0;padding:0;list-style:none;}
.rh-diger li{margin:0 0 8px;font-size:15px;line-height:1.5;} .rh-diger a{color:var(--blue);}
"""


def _k(cift):
    return escape(cift[0], quote=False)


def risk_dususleri(yat):
    """{risk değeri: o gruptaki fonların son 1 yıldaki en büyük düşüşlerinin ortancası (%)}"""
    bilgi = pd.read_parquet("fon_bilgileri.parquet").drop_duplicates("Fon Kodu", keep="last").set_index("Fon Kodu")
    d = pd.DataFrame({"dusus": yat.loc[yat["Durum"] == "puanli", "Deger_Dusus"]})
    d["risk"] = pd.to_numeric(bilgi["Risk_Degeri"].reindex(d.index), errors="coerce")
    d = d.dropna()
    return {int(r): abs(float(g.median())) for r, g in d.groupby("risk")["dusus"] if 1 <= r <= 7 and len(g) >= EN_AZ_FON}


def _blok(b, risk):
    tur, *ic = b
    if tur == "h":
        return f"<h2>{_k(ic[0])}</h2>"
    if tur == "p":
        return "".join(f"<p>{_k(c)}</p>" for c in ic)
    if tur == "li":
        return "<ul>" + "".join(f"<li>{_k(c)}</li>" for c in ic) + "</ul>"
    if tur == "a":
        return f'<p><a href="{ic[0]}">{_k(ic[1])}</a></p>'
    if tur == "tb":
        return ('<div class="rh-kaydir"><table><tr>' + "".join(f"<th>{_k(c)}</th>" for c in ic[0]) + "</tr>"
                + "".join("<tr>" + "".join(f"<td>{_k(c)}</td>" for c in s) + "</tr>" for s in ic[1:]) + "</table></div>")
    if tur == "risk":
        if len(risk) < 5:       # veri eksikse bölümün tamamı atlanır
            return ""
        satir = "".join(f'<tr><td>{r}</td><td class="say">%{sayi(v, 1 if v >= 0.1 else 2)}</td></tr>' for r, v in sorted(risk.items()))
        return (_bloklar(ic[0], risk) + '<table class="rh-risk"><tr><th>Risk değeri</th><th class="say">En büyük düşüş (1 yıl)</th></tr>'
                + satir + "</table>" + _bloklar(ic[1], risk))
    raise ValueError(f"rehber.json: bilinmeyen blok {tur}")


def _bloklar(liste, risk):
    return "".join(_blok(b, risk) for b in liste)


def _bas(s, yol=""):
    return f'<div class="sayfa-bas">{yol}<h1>{_k(s["ad"])}</h1><p>{_k(s["alt"])}</p></div>\n'


def sayfa_listesi():
    """[(dosya adı, sayfa)]: rehber, sözlük ve yazılar"""
    return [("rehber", VERI["rehber"]), ("sozluk", VERI["sozluk_sayfasi"])] + [(y["dosya"], y) for y in VERI["yazilar"]]


def aciklamalar():
    return {f"{d}.html": s["aciklama"][0] for d, s in sayfa_listesi()}


def yaz(page_shell, yat):
    from bilgi_sayfalari import STIL as YAZI_STIL
    try:
        risk = risk_dususleri(yat)
    except Exception as e:
        print(f"::warning title=Rehberdeki risk tablosu hesaplanamadı::{str(e)[:200]}")
        risk = {}
    yol = '<p class="rh-yol"><a href="rehber.html">Rehber</a></p>'
    yazilar = VERI["yazilar"]
    govde = {
        "rehber": _bas(VERI["rehber"]) + '<div class="rh-liste">'
        + "".join(f'<a class="card" href="{d}.html"><b>{_k(s["ad"])}</b><span>{_k(s["alt"])}</span></a>'
                  for d, s in [(y["dosya"], y) for y in yazilar] + [("sozluk", VERI["sozluk_sayfasi"])]) + "</div>",
        "sozluk": _bas(VERI["sozluk_sayfasi"], yol) + '<article class="card yazi-sayfa"><dl>'
        + "".join(f"<dt>{_k(ad)}</dt><dd>{_k(tanim)}</dd>\n" for ad, tanim in VERI["sozluk"]) + "</dl></article>",
    }
    for i, y in enumerate(yazilar):
        diger = [yazilar[(i + n) % len(yazilar)] for n in (1, 2, 3)]
        govde[y["dosya"]] = (_bas(y, yol) + f'<article class="card yazi-sayfa">{_bloklar(y["govde"], risk)}</article>\n'
                             + '<nav class="rh-diger"><h2>Diğer yazılar</h2><ul>'
                             + "".join(f'<li><a href="{d["dosya"]}.html">{_k(d["ad"])}</a></li>' for d in diger)
                             + '<li><a href="sozluk.html">Terimler için sözlüğe bakın</a></li></ul></nav>')
    for d, s in sayfa_listesi():
        with open(f"docs/{d}.html", "w", encoding="utf-8") as f:
            f.write(page_shell(f"{escape(s['ad'][0])} | Fonlarca", f"{d}.html", govde[d], extra_style=YAZI_STIL + STIL))
    print(f"Rehber: {len(yazilar)} yazı, {len(VERI['sozluk'])} terim; risk tablosu {({r: round(v, 2) for r, v in risk.items()})}")
