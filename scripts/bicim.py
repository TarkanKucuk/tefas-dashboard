"""Sitede sayı, yüzde, tarih ve fon adının tek biçimi.

Yüzde: "+%1,54", "-%0,22" (işaret önde, ondalık virgül). Tarih: "18 Ara 2026".
Fon adı: BYF unvanındaki "BORSA YATIRIM FONU" -> "BYF"; listelerde ad okunur harflerle yazılır.
Aynı kuralların tarayıcı tarafı docs/tema.js içindedir (fYuzde, fTarih, fonAdi); ikisi birlikte değiştirilmeli.
"""

import re

# Sitenin ana adresi (sonunda / yok). Alan adı değişince yalnızca burası değiştirilir.
SITE = "https://tefas-dashboard.tarkankucuk.workers.dev"

AY_KISA = ("Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara")

# Fon adları bütünü büyük harfli gelir; okunur hale getirirken kısaltmalar korunur.
KISALTMA = {"RE-PIE", "BIST", "BİST", "HSYF", "TLREF", "TLREFK", "HSBC", "BBVA", "ICBC", "BYF"}
KISA_KELIME = {"FON", "İŞ", "AK", "PAY", "GÜN", "YIL", "TEK", "KAR", "NAR", "GÜL", "BAL", "RAY", "PİL", "HAS", "ZEN",
               "CAN", "ADA", "ALA", "ATA", "ARK", "ARZ", "EGE", "ECE", "DIŞ", "KOÇ", "KOR", "KOZ", "NEV", "NİL", "ÇİP",
               "SKY", "SU", "ÜNİ", "YAZ", "TAÇ", "THE", "ONE"}

# Türkçe küçültmede "I" -> "ı" olur; yabancı adlar ve TEFAS'ın "İ" yerine "I" yazdığı kelimeler düzeltilir.
DUZELT = {"Allıanz": "Allianz", "Zurıch": "Zurich", "Fıntech": "Fintech", "Blockchaın": "Blockchain", "Trıve": "Trive",
          "Capıtal": "Capital", "Azımut": "Azimut", "Değışken": "Değişken", "Vadelı": "Vadeli", "Yönelık": "Yönelik",
          "Dövız": "Döviz", "Sepetı": "Sepeti", "S&p/Oıc": "S&P/OIC"}
_DUZELT = re.compile("|".join(map(re.escape, DUZELT)))

_BYF = re.compile(r"\bBORSA\s+YATIRIM\s+FONU\b|\bBorsa\s+Yatırım\s+Fonu\b", re.IGNORECASE)


def byf_kisalt(ad):
    """'... HİSSE SENEDİ YOĞUN BORSA YATIRIM FONU' -> '... HİSSE SENEDİ YOĞUN BYF'."""
    s = _BYF.sub("BYF", str(ad or ""))
    return re.sub(r"\bBYF\s*\(BYF\)", "BYF", s)


def _kucult(s):
    return s.replace("İ", "i").replace("I", "ı").lower()


def okunur_ad(ad):
    """'İŞ PORTFÖY ALTIN FONU' -> 'İş Portföy Altın Fonu' (listeler için; fon kartında özgün ad yazar)."""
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
    return _DUZELT.sub(lambda m: DUZELT[m[0]], " ".join(kelime(w) for w in byf_kisalt(ad).split()))


def sayi(v, hane=2):
    return f"{v:,.{hane}f}".translate(str.maketrans(",.", ".,"))


def yuzde(v, hane=2):
    if v is None or v != v:
        return "—"
    return ("+" if v > 0 else "-" if v < 0 else "") + "%" + sayi(abs(v), hane)


def tarih(t):
    """datetime/Timestamp/'2026-12-18' -> '18 Ara 2026'."""
    if t is None or t != t:
        return "—"
    if isinstance(t, str):
        y, a, g = (int(x) for x in t[:10].split("-"))
    else:
        y, a, g = t.year, t.month, t.day
    return f"{g} {AY_KISA[a - 1]} {y}"
