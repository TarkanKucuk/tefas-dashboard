"""Her fona kendi adresi: docs/fon/{KOD}/index.html (örn. /fon/TTA/) ve docs/sitemap.xml, docs/robots.txt.

Şablon docs/fon-karti.html'dir. Google'ın (ve sayfayı ilk açan kişinin) veri yüklenmeden görebilmesi için
fonun adı, fiyatı, getirileri, temel bilgileri ve varsa yorumu sayfanın içine yazılır; grafikleri ve
ayrıntıları docs/fon-karti.js her zamanki gibi tamamlar. Bütün kart JSON'ları üretildikten sonra çalışır.
"""

import glob
import json
import os
import re
import shutil
from html import escape

import uyari
from bicim import SITE, byf_kisalt, okunur_ad, sayi, tarih, yuzde
from rehber import sayfa_listesi as rehber_sayfalari

KART_DIR = "docs/data/fon-kartlari"
SABLON = "docs/fon-karti.html"
CIKTI = "docs/fon"
DONEMLER = ("Günlük", "Haftalık", "Aylık", "3 Ay", "6 Ay", "Yılbaşı", "1 Yıl", "3 Yıl")
# Site haritasına girecek diğer sayfalar (Favoriler ve Portföyüm kişiseldir, girmez)
SAYFALAR = ("", "hareketler", "piyasa-gorunumu", "fon-listeleme", "kiyasso-skoru", "yeni-fonlar",
            "karsilastirma", "optimizasyon", "hakkimizda", "yontem", "gizlilik", *(d for d, _ in rehber_sayfalari()))


def _kod(d):
    return d.get("bist_kodu") or d["fon_kodu"]


def _oran(v):
    """1.9 -> '%1,9' (sondaki sıfırlar yazılmaz)."""
    return "%" + sayi(v, 3).rstrip("0").rstrip(",")


def _tam(v):
    return sayi(v, 0)


def aciklama(d):
    """Arama sonuçlarında başlığın altında görünen cümle."""
    g, y = d.get("getiriler") or {}, d.get("yorum")
    parca = []
    if g.get("1 Yıl") is not None:
        parca.append(f"son 1 yıl getirisi {yuzde(g['1 Yıl'])}")
    if d.get("risk_degeri") is not None:
        parca.append(f"risk değeri {int(d['risk_degeri'])}/7")
    if d.get("yonetim_ucreti") is not None:
        parca.append(f"yıllık yönetim ücreti {_oran(d['yonetim_ucreti'])}")
    bilgi = ", ".join(parca)
    if y:
        return f"{_kod(d)}: {y['ozet']}" + (f" {bilgi[0].upper()}{bilgi[1:]}." if bilgi else "")
    return (f"{_kod(d)} ({okunur_ad(d['fon_adi'])})" + (f": {bilgi}." if bilgi else ".")
            + " Güncel fiyat, getiri grafiği ve varlık dağılımı.")


def _bilgiler(d):
    """'Temel bilgiler' listesinin sabit satırları; fon-karti.js aynı listeyi tamamlayarak yeniden yazar."""
    tur, t = d.get("tur"), d.get("tasfiye") or {}
    satir = [("Risk değeri", d.get("risk_degeri") is not None and f"{int(d['risk_degeri'])} / 7"),
             ("Fon büyüklüğü", d.get("toplam_fon_degeri") and _tam(d["toplam_fon_degeri"]) + " ₺"),
             ("Yatırımcı sayısı", d.get("yatirimci_sayisi") and _tam(d["yatirimci_sayisi"])),
             ("Yönetim ücreti (yıllık)", d.get("yonetim_ucreti") is not None and _oran(d["yonetim_ucreti"])),
             ("Fon işletim gideri (yıllık)", d.get("isletim_gideri") is not None and _oran(d["isletim_gideri"])),
             ("Stopaj", d.get("stopaj_orani") is not None and _oran(d["stopaj_orani"] * 100)
              + (" · 1 yıldan fazla tutulursa %0" if d.get("stopaj_1yil_sifir") and d["stopaj_orani"] else "")),
             ("Fon türü" if tur else "Şemsiye türü", d.get("fon_turu") if tur else d.get("semsiye")),
             ("Tasfiye kararı" if t.get("kaynak") == "SPK" else "Tasfiye duyurusu", t and f"{tarih(t['tarih'])} ({t['kaynak']})"),
             ("Veri tarihi", tarih(d.get("veri_tarihi")))]
    return "".join(f"<div><dt>{ad}</dt><dd>{escape(str(v))}</dd></div>" for ad, v in satir if v)


def _doldur(html, kimlik, icerik):
    """id'si verilen boş etiketin içini yazar; şablon değişip etiket bulunamazsa sessizce geçmez."""
    yeni, n = re.subn(rf'(<(\w+)[^>]*\bid="{kimlik}"[^>]*>)[^<]*(</\2>)', lambda m: m[1] + icerik + m[3], html)
    if n != 1:
        raise ValueError(f"{SABLON}: '{kimlik}' alanı {n} kez bulundu (1 olmalı)")
    return yeni


def sablon_hazirla():
    """Bütün fonlarda aynı olan değişiklikler: iki klasör yukarı bakan adresler, arama motoruna açık sayfa."""
    s = open(SABLON, encoding="utf-8").read()
    if uyari.SPK_METNI not in s or uyari.SKOR_NOTU not in s:
        raise ValueError(f"{SABLON}: SPK uyarısı ya da skor notu scripts/uyari.py ile aynı değil")
    for eski, yeni in (('<meta charset="UTF-8">', '<meta charset="UTF-8">\n<base href="../../">'),
                       ('<meta name="robots" content="noindex">\n', ""),
                       ("<title>Fon Kartı</title>", "<!--BAS-->")):
        if s.count(eski) != 1:
            raise ValueError(f"{SABLON}: '{eski}' bulunamadı")
        s = s.replace(eski, yeni)
    return s


def _madde(t):
    """"koşul: açıklama" maddesi; koşul kalın yazılır (docs/fon-karti.js: taniMadde ile aynı)."""
    kosul, ayrac, aciklama = t.partition(": ")
    if not ayrac:
        return f"<li><b>{escape(t)}</b></li>"
    ilk = {"i": "İ", "ı": "I"}.get(aciklama[:1], aciklama[:1].upper())
    return f"<li><b>{escape(kosul)}</b><span>{escape(ilk + aciklama[1:])}</span></li>"


def sayfa(sablon, d):
    kod, gorunen, tur = d["fon_kodu"], _kod(d), d.get("tur")
    ad, okunur = byf_kisalt(d["fon_adi"]), okunur_ad(d["fon_adi"])
    adres, acik = f"{SITE}/fon/{kod}/", escape(aciklama(d))
    baslik = escape(f"{gorunen} - {okunur} | Kiyasso")
    bas = (f'<title>{baslik}</title>\n<meta name="description" content="{acik}">\n<link rel="canonical" href="{adres}">\n'
           f'<meta property="og:title" content="{baslik}">\n<meta property="og:description" content="{acik}">\n'
           f'<meta property="og:url" content="{adres}">\n<meta property="og:type" content="website">\n'
           f'<meta property="og:site_name" content="Kiyasso">\n<meta property="og:image" content="{SITE}/icon-512.png">\n'
           f"<script>window.FON_KODU = {json.dumps(kod)};</script>")
    h = sablon.replace("<!--BAS-->", bas)

    grup = (["Borsa yatırım fonu", d.get("fon_turu")] if tur == "BYF" else
            ["Emeklilik fonu", d.get("fon_cesidi")] if tur == "EMK" else ["Yatırım fonu", d.get("kategori")])
    seri = d.get("fiyat_grafigi") or []
    fiyat = d.get("borsa_fiyati") if tur == "BYF" and d.get("borsa_fiyati") is not None else seri[-1]["value"] if seri else None
    h = _doldur(h, "hdr-code", escape(gorunen))
    h = _doldur(h, "hdr-tur", escape(" ".join("· " + x for x in grup if x)))
    h = _doldur(h, "hdr-durum", (d.get("tasfiye") or {}).get("etiket", ""))
    h = _doldur(h, "hdr-name", escape(ad))
    if fiyat is not None:
        h = _doldur(h, "hdr-fiyat", sayi(fiyat, 2 if tur == "BYF" else 6 if fiyat < 0.1 else 4) + " ₺")
    h = _doldur(h, "hdr-tarih", ("Borsa fiyatı, " if tur == "BYF" else "")
                + tarih(seri[-1]["time"] if seri else d.get("veri_tarihi")))
    g = d.get("getiriler") or {}
    h = _doldur(h, "returns-table", "".join(
        f'<div class="cell"><div class="h">{k}</div><div class="v{"" if g.get(k) is None else " pos" if g[k] >= 0 else " neg"}">'
        f"{yuzde(g.get(k))}</div></div>" for k in DONEMLER))
    h = _doldur(h, "bilgiler", _bilgiler(d))
    benzer = (d.get("kiyas") or {}).get("benzer")
    if benzer:       # Arama motoru da görsün; fon-karti.js tabloyu getirilerle yeniden yazar
        h = h.replace('id="benzer" hidden', 'id="benzer"')
        h = _doldur(h, "benzer-tablo", "".join(
            f'<tr><td><a href="fon/{f["kod"]}/">{f.get("bist") or f["kod"]}</a><span>{escape(f["ad"])}</span></td></tr>' for f in benzer))
    y = d.get("yorum")
    if y:
        h = h.replace('id="tani" hidden', 'id="tani"')
        h = _doldur(h, "tani-ozet", escape(y["ozet"]))
        h = _doldur(h, "tani-kime", f'<p class="on">{escape(y["kime"])}</p>')
        h = _doldur(h, "tani-strateji", "".join(f"<p>{escape(t)}</p>" for t in y["strateji"]))
        for alan in ("iyi", "zor"):
            h = _doldur(h, f"tani-{alan}", "".join(_madde(t) for t in y[alan]))
    return h


def main():
    sablon, harita, sayi_ = sablon_hazirla(), [], 0
    shutil.rmtree(CIKTI, ignore_errors=True)
    for yol in sorted(glob.glob(f"{KART_DIR}/*.json")):
        if os.path.basename(yol).startswith("_"):
            continue
        with open(yol, encoding="utf-8") as f:
            d = json.load(f)
        if not isinstance(d, dict) or not d.get("fon_kodu") or not d.get("fon_adi"):
            print(f"[fon sayfası] {yol}: kod ya da ad yok, atlandı")
            continue
        klasor = f"{CIKTI}/{d['fon_kodu']}"
        os.makedirs(klasor, exist_ok=True)
        with open(f"{klasor}/index.html", "w", encoding="utf-8", newline="\n") as f:
            f.write(sayfa(sablon, d))
        sayi_ += 1
        # TEFAS'a kapalı fonların sayfası vardır ama Google'a önce herkesin alabildiği fonlar bildirilir
        if d.get("tur") or d.get("tefas_acik"):
            harita.append((f"fon/{d['fon_kodu']}/", d.get("veri_tarihi")))
    if not sayi_:
        raise SystemExit("Hiç fon kartı bulunamadı, fon sayfaları üretilmedi.")

    gun = max(t for _, t in harita if t)
    satirlar = [(s, gun) for s in SAYFALAR] + harita
    with open("docs/sitemap.xml", "w", encoding="utf-8", newline="\n") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                + "".join(f"<url><loc>{SITE}/{y}</loc>" + (f"<lastmod>{t}</lastmod>" if t else "") + "</url>\n" for y, t in satirlar)
                + "</urlset>\n")
    with open("docs/robots.txt", "w", encoding="utf-8", newline="\n") as f:
        f.write(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
    print(f"[fon sayfası] {sayi_} sayfa, site haritasında {len(satirlar)} adres")


if __name__ == "__main__":
    main()
