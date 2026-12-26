"""Portföyüm sayfası için hisse/BYF/ETF kapanış fiyatlarını çeker ve
docs/data/piyasa_fiyatlari.json dosyasına yazar.

- Sembol listesi: portfoy_semboller.txt ([yerli] ve [yabanci] bölümleri)
- Yabancı (ABD) hisse/ETF: ad ve kapanış TradingView tarayıcısından tek istekle alınır; orada
  bulunamayan sembol için yedek Finnhub /quote (FINNHUB_API_KEY gerekir). Sadece resmi kapanış
  (16:00 New York) kabul edilir; seans sürerken veya after-market'te alınan fiyat KABUL EDİLMEZ,
  o sembolün önceki değeri korunur.
- Yerli BYF'ler bu betikte ÇEKİLMEZ: export_byf_kartlari.py TEFAS'taki borsa fiyatını aynı dosyaya yazar.
- Yerli hisse: günlük kapanış serisi veren kaynaklar sırayla denenir (YERLI_KAYNAKLARI:
  borsapy/TradingView -> Yahoo -> İş Yatırım; 4 Aralık 2026 canlı testinde ilk ikisi doğru ve aynı değerleri verdi);
  hisse adları TradingView tarayıcısından tek istekle alınır;
  "bir önceki iş günü kapanışı" = bugünden önceki son tamamlanmış seans (gün içinde çalışırsa bugünün
  yarım fiyatı alınmaz).
- Kripto: piyasa değeri en büyük KRIPTO_SAYISI kripto, tek istekle TradingView'den (USD, son 24 saatlik değişim).
- Altın: gram/çeyrek/yarım/tam/ata, borsapy (doviz.com piyasa fiyatı, TL).
- Bir sembol çekilemezse eski değeri silinmez (kendi tarihiyle birlikte korunur).
Bu betik hata verse bile günlük çalışmayı durdurmaz (adım continue-on-error ile çalışır).
"""
import json
import os
import re
import time
from datetime import datetime, timedelta, timezone

import requests

SEMBOL_DOSYASI = "portfoy_semboller.txt"
CIKTI = "docs/data/piyasa_fiyatlari.json"
KRIPTO_SAYISI = 150
ALTIN_TURLERI = {"gram": ("Gram altın", "gram-altin"), "ceyrek": ("Çeyrek altın", "ceyrek-altin"),
                 "yarim": ("Yarım altın", "yarim-altin"), "tam": ("Tam altın", "tam-altin"), "ata": ("Ata altın", "ata-altin")}
TR_UTC_FARKI = 3          # Türkiye UTC+3 (yıl boyu)
BIST_KAPANIS_SONRASI = (18, 30)   # bu saatten sonra bugünün kapanışı da kullanılabilir
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}


def simdi_tr():
    return datetime.now(timezone.utc) + timedelta(hours=TR_UTC_FARKI)


def uyari(baslik, mesaj):
    print(f"::warning title={baslik}::{str(mesaj)[:300]}")


# ----------------------------------------------------------------------------- sembol listesi
def oku_semboller(yol=SEMBOL_DOSYASI):
    """{'yerli': {kod: ad|None}, 'yabanci': {kod: ad|None}}"""
    sonuc = {"yerli": {}, "yabanci": {}}
    bolum = None
    if not os.path.exists(yol):
        return sonuc
    for ham in open(yol, encoding="utf-8"):
        satir = ham.strip()
        if not satir or satir.startswith("#"):
            continue
        m = re.fullmatch(r"\[(yerli|yabanci)\]", satir.lower())
        if m:
            bolum = m.group(1)
            continue
        if bolum is None:
            continue
        kod, _, ad = satir.partition(";")
        kod = kod.strip().upper().replace(".IS", "")
        if re.fullmatch(r"[A-Z0-9._-]{1,12}", kod):
            sonuc[bolum][kod] = ad.strip() or None
    return sonuc


def oku_eski(yol=CIKTI):
    try:
        with open(yol, encoding="utf-8") as f:
            o = json.load(f)
        return {k: o.get(k, {}) for k in ("yerli", "yabanci", "kripto", "altin")}
    except Exception:
        return {"yerli": {}, "yabanci": {}, "kripto": {}, "altin": {}}


# ----------------------------------------------------------------------------- yabancı: TradingView (ana kaynak)
def tv_kapanis_sec(d, simdi_ny):
    """d = [time, time[1], time[2], close, close[1], close[2]]. Son TAMAMLANMIŞ seansın kapanışı ve öncesi;
    süren (ya da TradingView'in erkenden açtığı, henüz başlamamış) seansın fiyatı alınmaz."""
    gun = [new_york_saati(t).date().isoformat() if t else None for t in d[:3]]
    kap, bugun = d[3:6], simdi_ny.date().isoformat()
    for i in (0, 1):
        if gun[i] and (gun[i] < bugun or (gun[i] == bugun and (simdi_ny.hour, simdi_ny.minute) >= (16, 20))):
            if kap[i] is None:
                return None
            return {"kapanis": float(kap[i]), "onceki": None if kap[i + 1] is None else float(kap[i + 1]), "tarih": gun[i]}
    return None


def tv_yabanci(semboller):
    """{kod: {ad, kapanis, onceki, tarih}}; alınamazsa boş sözlük (Finnhub yedeği devreye girer)."""
    try:
        r = requests.post("https://scanner.tradingview.com/america/scan", headers=UA, timeout=30, json={
            "columns": ["name", "description", "time", "time[1]", "time[2]", "close", "close[1]", "close[2]"],
            "filter": [{"left": "name", "operation": "in_range", "right": list(semboller)}],
            "range": [0, len(semboller) + 20],
        })
        r.raise_for_status()
        out = {}
        for x in r.json().get("data", []):
            kod, ad = x["d"][0], x["d"][1]
            k = tv_kapanis_sec(x["d"][2:], new_york_saati(time.time()))
            if k and kod in semboller and kod not in out:
                out[kod] = {"ad": semboller[kod] or ad or kod, **k}
        return out
    except Exception as e:
        print(f"  [TradingView ABD] alınamadı: {type(e).__name__}: {str(e)[:120]}")
        return {}


# ----------------------------------------------------------------------------- yabancı: Finnhub (yedek)
def finnhub_get(yol, params, anahtar, deneme=3):
    for d in range(deneme):
        r = requests.get("https://finnhub.io/api/v1/" + yol, params={**params, "token": anahtar}, timeout=30)
        if r.status_code == 429:
            time.sleep(20)
            continue
        r.raise_for_status()
        return r.json()
    raise RuntimeError("Finnhub 429 (istek sınırı)")


def new_york_saati(ts):
    """Unix zaman damgasını New York yerel saatine çevirir (yaz/kış saati dahil)."""
    from zoneinfo import ZoneInfo
    return datetime.fromtimestamp(ts, timezone.utc).astimezone(ZoneInfo("America/New_York"))


def finnhub_kapanis_degerlendir(q):
    """Finnhub /quote yanıtından resmi kapanışı çıkarır.
    Dönüş: (kapanis, onceki, tarih_iso) ya da (None, None, neden)"""
    if not q or not q.get("t") or not q.get("c"):
        return None, None, "boş yanıt"
    ny = new_york_saati(q["t"])
    sure = ny.hour * 60 + ny.minute
    if ny.weekday() < 5 and 9 * 60 + 30 <= sure < 16 * 60:
        return None, None, f"seans sürüyor ({ny:%H:%M} NY)"
    if sure > 16 * 60 + 10 and ny.weekday() < 5:
        return None, None, f"after-market işlem zamanı ({ny:%H:%M} NY)"
    onceki = q.get("pc") if q.get("pc") else None
    return float(q["c"]), (float(onceki) if onceki else None), ny.date().isoformat()


def yabanci_cek(semboller, eski, anahtar):
    sonuc, hatalar = tv_yabanci(semboller), []
    print(f"Yabancı: TradingView {len(sonuc)}/{len(semboller)}")
    for kod, ad in semboller.items():
        if kod in sonuc:
            continue
        onceki_kayit = eski.get(kod)
        try:
            if not anahtar:
                raise RuntimeError("TradingView'de yok, yedek için FINNHUB_API_KEY tanımlı değil")
            q = finnhub_get("quote", {"symbol": kod}, anahtar)
            kap, onc, tarih = finnhub_kapanis_degerlendir(q)
            if kap is None:
                raise RuntimeError(tarih)
            isim = ad or (onceki_kayit or {}).get("ad")
            if not isim or isim == kod:
                try:
                    p = finnhub_get("stock/profile2", {"symbol": kod}, anahtar)
                    isim = (p or {}).get("name") or kod
                except Exception:
                    isim = kod
            sonuc[kod] = {"ad": isim, "kapanis": kap, "onceki": onc, "tarih": tarih}
        except Exception as e:
            hatalar.append(f"{kod}: {e}")
            if onceki_kayit:
                sonuc[kod] = onceki_kayit  # eski değeri koru
        time.sleep(0.25)
    return sonuc, hatalar


# ----------------------------------------------------------------------------- yerli: kaynaklar
def _tarih_parse(v):
    if v is None:
        return None
    s = str(v).strip()
    m = re.search(r"/Date\((\d+)", s)
    if m:
        return (datetime.fromtimestamp(int(m.group(1)) / 1000, timezone.utc) + timedelta(hours=TR_UTC_FARKI)).date().isoformat()
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d", "%d-%m-%Y", "%d.%m.%Y", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(s[:19] if "T" in s or " " in s else s, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def kaynak_isyatirim(kodlar, bas, bit):
    """İş Yatırım günlük hisse kapanışları. {kod: [(tarih_iso, kapanis), ...]}"""
    out = {}
    for kod in kodlar:
        url = ("https://www.isyatirim.com.tr/_layouts/15/Isyatirim.Website/Common/Data.aspx/HisseTekil"
               f"?hisse={kod}&startdate={bas.strftime('%d-%m-%Y')}&enddate={bit.strftime('%d-%m-%Y')}")
        try:
            r = requests.get(url, headers=UA, timeout=30)
            r.raise_for_status()
            satirlar = r.json().get("value") or []
            seri = []
            for x in satirlar:
                t = _tarih_parse(x.get("HGDG_TARIH"))
                k = x.get("HGDG_KAPANIS")
                if t and k not in (None, "", 0):
                    seri.append((t, float(k)))
            if seri:
                out[kod] = sorted(seri)
        except Exception as e:
            print(f"  [İş Yatırım] {kod}: {type(e).__name__}: {str(e)[:120]}")
        time.sleep(0.3)
    return out, {}


def kaynak_yahoo(kodlar, bas, bit):
    out = {}
    for kod in kodlar:
        try:
            r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{kod}.IS?range=1mo&interval=1d", headers=UA, timeout=30)
            r.raise_for_status()
            j = r.json()["chart"]["result"][0]
            seri = []
            for ts, cl in zip(j["timestamp"], j["indicators"]["quote"][0]["close"]):
                if cl is not None:
                    t = (datetime.fromtimestamp(ts, timezone.utc) + timedelta(hours=TR_UTC_FARKI)).date().isoformat()
                    seri.append((t, float(cl)))
            if seri:
                out[kod] = sorted(seri)
        except Exception as e:
            print(f"  [Yahoo] {kod}: {type(e).__name__}: {str(e)[:120]}")
        time.sleep(0.3)
    return out, {}


def kaynak_borsapy(kodlar, bas, bit):
    out = {}
    try:
        import borsapy as bp
    except Exception as e:
        print(f"  [borsapy] kurulamadı: {e}")
        return out, {}
    for kod in kodlar:
        try:
            h = bp.Ticker(kod).history(period="1mo")
            seri = [(_tarih_parse(str(idx)[:10]), float(v)) for idx, v in h["Close"].items() if v == v]
            seri = [x for x in seri if x[0]]
            if seri:
                out[kod] = sorted(seri)
        except Exception as e:
            print(f"  [borsapy] {kod}: {type(e).__name__}: {str(e)[:120]}")
    return out, {}


# Canlı test (4 Ara 2026): borsapy ve Yahoo aynı kapanışları verdi, BYF'leri de kapsıyor (ZPX30 gibi).
# İş Yatırım hisse fiyatını 4 haneye kadar (düzeltilmiş fiyat olabilir) veriyor ve BYF'leri bilmiyor; son çare.
YERLI_KAYNAKLARI = [("borsapy", kaynak_borsapy), ("Yahoo", kaynak_yahoo), ("İş Yatırım", kaynak_isyatirim)]


def tv_isimleri(kodlar):
    """Hisse adlarını TradingView tarayıcısından tek istekle alır. Başarısız olursa boş sözlük (sorun değil)."""
    try:
        r = requests.post("https://scanner.tradingview.com/turkey/scan", headers=UA, timeout=30, json={
            "columns": ["name", "description"],
            "filter": [{"left": "name", "operation": "in_range", "right": list(kodlar)}],
            "range": [0, max(len(kodlar), 1) + 20],
        })
        r.raise_for_status()
        out = {}
        for x in r.json().get("data", []):
            kod, ad = x["d"][0], x["d"][1]
            if kod and ad:
                out[kod] = ad
        return out
    except Exception as e:
        print(f"  [TradingView adları] alınamadı: {type(e).__name__}: {str(e)[:120]}")
        return {}


def son_iki_kapanis(seri, simdi):
    """Son TAMAMLANMIŞ seansın kapanışı ve ondan önceki kapanış. Gün içinde (BIST kapanışından önce)
    çalışırsa bugünün yarım fiyatı hariç tutulur."""
    bugun = simdi.date()
    kapanis_sonrasi = (simdi.hour, simdi.minute) >= BIST_KAPANIS_SONRASI
    son_gecerli = bugun if kapanis_sonrasi else bugun - timedelta(days=1)
    gecerli = [x for x in seri if x[0] <= son_gecerli.isoformat()]
    if not gecerli:
        return None
    s = gecerli[-1]
    o = gecerli[-2] if len(gecerli) > 1 else None
    return {"kapanis": s[1], "tarih": s[0], "onceki": o[1] if o else None, "onceki_tarih": o[0] if o else None}


def yerli_cek(semboller, eski, simdi):
    bit = simdi.date()
    bas = bit - timedelta(days=20)
    sonuc, kalan = {}, list(semboller)
    for ad_kaynak, fn in YERLI_KAYNAKLARI:
        if not kalan:
            break
        print(f"Yerli kaynak deneniyor: {ad_kaynak} ({len(kalan)} sembol)")
        try:
            seriler, isimler = fn(kalan, bas, bit)
        except Exception as e:
            print(f"  [{ad_kaynak}] kaynak hatası: {e}")
            continue
        for kod in list(kalan):
            seri = seriler.get(kod)
            r = son_iki_kapanis(seri, simdi) if seri else None
            if r:
                isim = semboller.get(kod) or isimler.get(kod) or (eski.get(kod) or {}).get("ad") or kod
                sonuc[kod] = {"ad": isim, **r}
                kalan.remove(kod)
    # Adı bilinmeyenler (kod olarak kalanlar) için TradingView'den ad al
    adsiz = [k for k, v in sonuc.items() if v.get("ad") in (None, "", k)]
    if adsiz:
        for kod, ad in tv_isimleri(adsiz).items():
            if kod in adsiz:
                sonuc[kod]["ad"] = ad
    hatalar = [f"{k}: hiçbir kaynaktan fiyat alınamadı" for k in kalan]
    for kod in kalan:  # eski değeri koru
        if eski.get(kod):
            sonuc[kod] = eski[kod]
    return sonuc, hatalar


# ----------------------------------------------------------------------------- kripto ve altın
def kripto_cek(eski, simdi):
    """{kod: {ad, kapanis (USD), onceki (24 saat önce), tarih, saat}}; alınamazsa eski liste korunur."""
    try:
        r = requests.post("https://scanner.tradingview.com/coin/scan", headers=UA, timeout=30, json={
            "columns": ["base_currency", "base_currency_desc", "close", "24h_close_change|5"],
            "sort": {"sortBy": "crypto_total_rank", "sortOrder": "asc"}, "range": [0, KRIPTO_SAYISI]})
        r.raise_for_status()
        out = {}
        for x in r.json().get("data", []):
            kod, ad, fiyat, degisim = x["d"]
            if not fiyat or kod in out or not re.fullmatch(r"[A-Z0-9][A-Z0-9.\-]{0,11}", kod or ""):
                continue
            out[kod] = {"ad": ad or kod, "kapanis": fiyat,
                        "onceki": fiyat / (1 + degisim / 100) if degisim is not None and degisim > -100 else None,
                        "tarih": simdi.strftime("%Y-%m-%d"), "saat": simdi.strftime("%H:%M")}
        if len(out) < 50:
            raise RuntimeError(f"yalnızca {len(out)} kripto geldi")
        return out, []
    except Exception as e:
        return eski, [f"{type(e).__name__}: {str(e)[:120]}"]


def altin_cek(eski, simdi):
    """{tür: {ad, kapanis (TL), onceki, tarih}}; alınamayan türün eski değeri korunur."""
    import borsapy as bp
    out, hatalar = {}, []
    for tur, (ad, kod) in ALTIN_TURLERI.items():
        try:
            h = bp.FX(kod).history(start=(simdi - timedelta(days=12)).strftime("%Y-%m-%d"), end=simdi.strftime("%Y-%m-%d"))
            s = h["Close"].dropna()
            out[tur] = {"ad": ad, "kapanis": round(float(s.iloc[-1]), 2),
                        "onceki": round(float(s.iloc[-2]), 2) if len(s) > 1 else None, "tarih": s.index[-1].strftime("%Y-%m-%d")}
        except Exception as e:
            hatalar.append(f"{ad}: {type(e).__name__}: {str(e)[:80]}")
            if tur in eski:
                out[tur] = eski[tur]
        time.sleep(0.5)
    return out, hatalar


# ----------------------------------------------------------------------------- ana akış
def en_yeni_tarih(d):
    t = [v.get("tarih") for v in d.values() if v.get("tarih")]
    return max(t) if t else None


def main():
    simdi = simdi_tr()
    semboller = oku_semboller()
    eski = oku_eski()
    print(f"Semboller: yerli {len(semboller['yerli'])}, yabancı {len(semboller['yabanci'])}")

    yerli, yerli_hata = yerli_cek(semboller["yerli"], eski["yerli"], simdi) if semboller["yerli"] else ({}, [])

    # TEFAS'tan yazılmış BYF fiyatları korunur (export_byf_kartlari.py bu betikten sonra tazeler)
    yerli = {**{k: v for k, v in eski["yerli"].items() if v.get("kaynak") == "TEFAS"}, **yerli}

    anahtar = os.environ.get("FINNHUB_API_KEY", "")
    if semboller["yabanci"]:
        yabanci, yabanci_hata = yabanci_cek(semboller["yabanci"], eski["yabanci"], anahtar)
    else:
        yabanci, yabanci_hata = {}, []
    kripto, kripto_hata = kripto_cek(eski["kripto"], simdi)
    altin, altin_hata = altin_cek(eski["altin"], simdi)

    for ad, h in (("Yerli hisse", yerli_hata), ("Yabancı hisse", yabanci_hata), ("Kripto", kripto_hata), ("Altın", altin_hata)):
        if h:
            print(f"{ad}: {len(h)} sembolde sorun: " + "; ".join(h[:15]))
            uyari(f"{ad} fiyatı alınamayan semboller", f"{len(h)} sembol: " + "; ".join(h[:6]))

    bos_mu = not (yerli or yabanci or kripto or altin)
    if bos_mu and eski["yerli"] == {} and eski["yabanci"] == {}:
        print("Hiç fiyat alınamadı ve eski veri yok; dosya yazılmadı.")
        return

    cikti = {
        "guncelleme": simdi.strftime("%d.%m.%Y %H:%M"),
        "yerli_meta": {"tarih": en_yeni_tarih(yerli), "guncelleme": simdi.strftime("%d.%m.%Y %H:%M")},
        "yabanci_meta": {"tarih": en_yeni_tarih(yabanci), "guncelleme": simdi.strftime("%d.%m.%Y %H:%M")},
        "yerli": yerli,
        "yabanci": yabanci,
        "kripto": kripto,
        "altin": altin,
    }
    os.makedirs(os.path.dirname(CIKTI), exist_ok=True)
    with open(CIKTI, "w", encoding="utf-8") as f:
        json.dump(cikti, f, ensure_ascii=False, separators=(",", ":"))
    print(f"Yazıldı: {CIKTI} | yerli {len(yerli)}/{len(semboller['yerli'])} | yabancı {len(yabanci)}/{len(semboller['yabanci'])} | kripto {len(kripto)} | altın {len(altin)}/{len(ALTIN_TURLERI)}")


if __name__ == "__main__":
    main()
