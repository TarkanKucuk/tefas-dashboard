"""KAP'taki Yatırımcı Bilgi Formu'nu okur ve formda "%51 hisse" şartının yazıp yazmadığını bulur.

Vergi kuralı (GVK geçici 67; GİB rehberi, 2026): portföyünün en az %51'i sürekli olarak Borsa İstanbul'da
işlem gören hisselerden oluşan fonların bir yıldan fazla tutulan paylarında stopaj kesilmez
(TEFAS'ta işlem görmeyen serbest fonlar hariç). Fonun bu şartı kendi belgesinde yazmış olması gerekir.
"""
import io
import re
import time

import requests

KAP = "https://www.kap.org.tr"
LISTE_URL = KAP + "/tr/YatirimFonlari/YF"
BELIRSIZ = "[elle bakılmalı] "
BEKLEME_SN = 8      # KAP sık istekte bağlantıyı kesiyor
_HARF = str.maketrans("çğıöşüâîûİÇĞIÖŞÜÂÎÛ", "cgiosuaiuicgiosuaiu")


def _al(url, **kw):
    r = requests.get(url, timeout=90, **kw)
    r.raise_for_status()
    return r


def fon_adresleri(html):
    """KAP fon listesinden {fon kodu: fonun KAP sayfası}."""
    cift = re.findall(r'"fundCode":"([A-Z0-9]+)","fundName":"([^"]+)"', html.replace('\\"', '"'))
    return {k: f"{KAP}/tr/fon-bilgileri/ozet/"
               + re.sub(r"[^a-z0-9]+", "-", f"{k} {ad}".translate(_HARF).lower()).strip("-") for k, ad in cift}


def adresleri_getir():
    r = _al(LISTE_URL)
    r.encoding = "utf-8"
    return fon_adresleri(r.text)


def belge_baglantisi(html, ad):
    """Fon sayfasındaki güncel belgenin ("Yatırımcı Bilgi Formu", "Güncel İzahname") bağlantısı (yoksa None)."""
    for adres, ic in re.findall(r'<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', html, re.S):
        if ad in ic and "/file/download/" in adres:
            return adres if adres.startswith("http") else KAP + adres
    return None


def pdf_metni(veri):
    import pypdf
    return re.sub(r"\s+", " ", " ".join(s.extract_text() or "" for s in pypdf.PdfReader(io.BytesIO(veri)).pages))


def sart_cumleleri(metin):
    """Formda %51'den söz eden cümleler: (fonun kendi şartı olanlar, genel vergi açıklaması olanlar)."""
    kendi, genel = [], []
    for m in re.finditer(r"(?:%\s*51|(?<![\d.,])51\s*%|yüzde\s+51)(?![.,]?\d)", metin, re.I):
        bas = max(metin.rfind(". ", 0, m.start()) + 2, m.start() - 300)
        son = metin.find(". ", m.end())
        c = metin[bas:min(son + 1 if son > 0 else len(metin), m.end() + 350)].strip()
        k = c.lower().replace("i̇", "i")
        yer = metin[max(0, m.start() - 160):m.end() + 160].lower().replace("i̇", "i")
        # "...%51'i BIST'te işlem gören paylardan": oran ile borsa arasında "yabancı" ya da "en fazla" geçmemeli
        ara = re.search(r"51.{0,110}?(?:b[iı]st|borsa)|(?:b[iı]st|borsa).{0,110}?51", yer)
        if re.search(r"yıldan\s+(?:fazla|uzun)|oluşan\s+yatırım\s+fonlar", k):
            genel.append(c)
        elif ara and not re.search(r"sürekli|devamlı", k):
            genel.append(BELIRSIZ + c)     # alt sınır var ama "sürekli" denmiyor: elle bakılır
        elif ara and re.search(r"pay|hisse", k + yer) and not re.search(r"yabancı|en fazla|azami", ara[0]):
            kendi.append(c)
        else:
            genel.append(c)
    return kendi, genel


def sarti_ara(sayfa):
    """Önce bilgi formuna, orada yazmıyorsa izahnameye bakar.
    Dönüş: {"sart": True/False/None (belge okunamadı), "belge", "cumle", "notlar"}"""
    r = _al(sayfa)
    r.encoding = "utf-8"
    okunan, notlar = None, []
    for ad in ("Yatırımcı Bilgi Formu", "Güncel İzahname"):
        belge = belge_baglantisi(r.text, ad)
        if not belge:
            notlar.append(f"{ad}: yok")
            continue
        time.sleep(BEKLEME_SN)
        metin = pdf_metni(_al(belge).content)
        if len(metin) < 3000:     # görüntü belgede yalnızca sayfa altı damgaları okunur
            notlar.append(f"{ad}: metni okunamadı (görüntü olabilir)")
            continue
        kendi, genel = sart_cumleleri(metin)
        if kendi:
            return {"sart": True, "belge": belge, "cumle": kendi[0], "notlar": notlar}
        okunan = belge
        notlar += [f"{ad}: {c}" for c in genel]
    # İzahname okunamadıysa "şart yok" denemez
    eksik = not okunan or any(BELIRSIZ in n or n.startswith(("Güncel İzahname: metni", "Güncel İzahname: yok")) for n in notlar)
    return {"sart": None if eksik else False,
            "belge": okunan, "cumle": None, "notlar": notlar}
