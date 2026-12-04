"""TEK SEFERLİK TEST: Yerli hisse/BYF kapanışı için hangi ücretsiz kaynak GitHub Actions'tan çalışıyor?
Ayrıca Finnhub anahtarının (GitHub Secret) ABD hissesi için çalıştığını doğrular.
Hiçbir şeyi değiştirmez, sadece ekrana yazar. İşin bitince bu dosyayı ve test_hisse_kaynaklari.yml'i silebilirsin."""
import os, json, datetime as dt
import requests

YERLI = ["THYAO", "ASELS", "GARAN"]
BYF = ["ZPX30", "GLDTR"]          # BYF kodları örnek; bulunamazsa sorun değil
YABANCI = ["AAPL", "SPY"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}


def baslik(t):
    print("\n" + "=" * 70 + f"\n{t}\n" + "=" * 70)


def dene(ad, fn):
    try:
        fn()
    except Exception as e:
        print(f"  [{ad}] HATA: {type(e).__name__}: {str(e)[:300]}")


# ---------------------------------------------------------------- A) TradingView tarayıcı (resmi olmayan)
def tv(kolonlar):
    govde = {
        "columns": kolonlar,
        "filter": [{"left": "name", "operation": "in_range", "right": YERLI + BYF}],
        "range": [0, 50],
    }
    r = requests.post("https://scanner.tradingview.com/turkey/scan", json=govde, headers=UA, timeout=30)
    print(f"  HTTP {r.status_code} | kolonlar={kolonlar}")
    print("  " + r.text[:900].replace("\n", " "))


baslik("A) TradingView scanner (tek istekle tüm BIST)")
dene("TV temel", lambda: tv(["name", "description", "close", "change", "currency", "type"]))
dene("TV önceki kapanış", lambda: tv(["name", "close", "close[1]", "change"]))

# ---------------------------------------------------------------- B) borsapy 0.6.0
baslik("B) borsapy 0.6.0 Ticker.history")


def bp_test():
    import borsapy as bp
    for kod in YERLI[:2] + BYF[:1]:
        try:
            h = bp.Ticker(kod).history(period="1mo")
            print(f"  {kod}: kolonlar={list(h.columns)} satır={len(h)}")
            print(h.tail(4).to_string())
        except Exception as e:
            print(f"  {kod}: HATA {type(e).__name__}: {str(e)[:200]}")


dene("borsapy", bp_test)

# ---------------------------------------------------------------- C) İş Yatırım günlük kapanış
baslik("C) İş Yatırım HisseTekil")


def isy():
    bit = dt.date.today(); bas = bit - dt.timedelta(days=15)
    for kod in YERLI[:2] + BYF[:1]:
        url = ("https://www.isyatirim.com.tr/_layouts/15/Isyatirim.Website/Common/Data.aspx/HisseTekil"
               f"?hisse={kod}&startdate={bas.strftime('%d-%m-%Y')}&enddate={bit.strftime('%d-%m-%Y')}")
        r = requests.get(url, headers=UA, timeout=30)
        print(f"  {kod}: HTTP {r.status_code} | {r.headers.get('content-type')}")
        print("   ", r.text[:500].replace("\n", " "))


dene("İş Yatırım", isy)

# ---------------------------------------------------------------- D) Yahoo
baslik("D) Yahoo Finance chart (yedek)")


def yahoo():
    for kod in ["THYAO.IS", "ASELS.IS"]:
        r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{kod}?range=1mo&interval=1d",
                         headers=UA, timeout=30)
        print(f"  {kod}: HTTP {r.status_code}")
        if r.ok:
            j = r.json()["chart"]["result"][0]
            ts = j["timestamp"][-4:]; cl = j["indicators"]["quote"][0]["close"][-4:]
            print("   ", [(dt.datetime.utcfromtimestamp(t).date().isoformat(), c) for t, c in zip(ts, cl)])
        else:
            print("   ", r.text[:200])


dene("Yahoo", yahoo)

# ---------------------------------------------------------------- E) Finnhub (ABD)
baslik("E) Finnhub quote (ABD hisse/ETF)")
anahtar = os.environ.get("FINNHUB_API_KEY", "")
print("FINNHUB_API_KEY tanımlı mı:", bool(anahtar), "| uzunluk:", len(anahtar))


def finnhub():
    for s in YABANCI:
        r = requests.get("https://finnhub.io/api/v1/quote", params={"symbol": s, "token": anahtar}, timeout=30)
        print(f"  {s}: HTTP {r.status_code} | {r.text[:200]}")
        if r.ok and r.json().get("t"):
            print("    zaman damgası (UTC):", dt.datetime.utcfromtimestamp(r.json()["t"]).isoformat())


if anahtar:
    dene("Finnhub", finnhub)
