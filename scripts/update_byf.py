"""Borsa Yatırım Fonu (BYF) verilerini TEFAS'tan çeker, TEFAS kodlarını BIST kodlarıyla eşleştirir.

Ürettiği dosyalar (robot bunları "yayin" dalında saklar):
  byf_gecmis.parquet    günlük fiyat, pay sayısı, toplam değer ve borsa bülten fiyatı
  byf_dagilim.parquet   günlük varlık dağılımı (%), yatırım fonlarıyla aynı Türkçe başlıklar
  byf_bilgileri.parquet her BYF'nin adı, TEFAS fon türü, risk değeri, azami gider oranı, BIST kodu

Dosya yoksa TEFAS'ın izin verdiği en eski tarihten (5 yıl) başlar; varsa yalnızca son günleri yeniler.

BIST kodu eşleştirmesi:
  1) byf_bist_kodlari.csv (elle doğrulanmış liste, her zaman önceliklidir)
  2) daha önce otomatik bulunmuş kod (byf_bilgileri.parquet)
  3) yeni BYF: TradingView'deki boştaki BIST fon kodlarının kapanışları TEFAS'ın bülten fiyatıyla
     gün gün karşılaştırılır; yalnızca TEK bir kod tüm günlerde tutuyorsa kabul edilir.

NOT: TEFAS'ta T tarihli satırın bülten fiyatı, BIST'in bir ÖNCEKİ işlem günündeki kapanışıdır.
"""
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone

import pandas as pd
import requests
from pytefas import Crawler
from pytefas.schema import DIST_FIELDS

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stopaj_tablosu import TAX_CAT_EQUITY_HEAVY, TAX_CAT_OTHER, get_withholding_tax_rate  # noqa: E402
from update_portfoy import KOLON_MAP  # noqa: E402

GECMIS = "byf_gecmis.parquet"
DAGILIM = "byf_dagilim.parquet"
BILGI = "byf_bilgileri.parquet"
BIST_KODLARI = "byf_bist_kodlari.csv"

ILK_GUN = 5 * 365 - 3    # TEFAS 5 yıldan eski başlangıç tarihini reddediyor
GERI_GUN = 10            # her çalıştırmada yeniden çekilen gün (düzeltme / geç yayın için)
PARCA_GUN = 28 * 6       # ilk kurulumda her parçadan sonra kaydedilir, yarıda kalırsa oradan sürer
EN_AZ_GUN = 5            # otomatik eşleştirme için en az kaç gün fiyat tutmalı

API = "https://www.tefas.gov.tr/api/funds/"
UA = {"User-Agent": "Mozilla/5.0"}
ANAHTAR = ["Fon Kodu", "Tarih"]


def bugun():
    return pd.Timestamp((datetime.now(timezone.utc) + timedelta(hours=3)).date())


def oku(yol):
    return pd.read_parquet(yol) if os.path.exists(yol) else pd.DataFrame()


def yaz(df, yol):
    """Önce geçici dosyaya yazar; yarıda kesilirse eski dosya bozulmaz."""
    df.to_parquet(yol + ".tmp", index=False)
    os.replace(yol + ".tmp", yol)


def birlestir(eski, yeni):
    """Yeni satırlar aynı fon+gün için eskinin yerine geçer; yeni çekimde olmayan satırlar SİLİNMEZ."""
    d = pd.concat([eski, yeni], ignore_index=True) if len(eski) else yeni
    return d.drop_duplicates(ANAHTAR, keep="last").sort_values(ANAHTAR).reset_index(drop=True)


# ------------------------------------------------------------------ dönüştürme
def gecmis_donustur(df):
    df = df.rename(columns={
        "fund_code": "Fon Kodu", "date": "Tarih", "price": "Fiyat",
        "shares_outstanding": "Tedavüldeki Pay Sayısı", "portfolio_size": "Fon Toplam Değer",
        "exchange_bulletin_price": "Borsa Fiyatı",
    })[["Fon Kodu", "Tarih", "Fiyat", "Tedavüldeki Pay Sayısı", "Fon Toplam Değer", "Borsa Fiyatı"]].copy()
    df["Tarih"] = pd.to_datetime(df["Tarih"]).dt.normalize()
    for k in df.columns[2:]:
        df[k] = pd.to_numeric(df[k], errors="coerce").astype("float64")
    df.loc[df["Borsa Fiyatı"] <= 0, "Borsa Fiyatı"] = float("nan")
    return df[df["Fiyat"] > 0]  # TEFAS bazı günler fiyatı 0 yayınlamış (ör. OHY, 2024)


def dagilim_donustur(df):
    df = df.copy()
    sayisal = [c for c in df.columns if c.endswith("_pct")]
    df[sayisal] = df[sayisal].apply(pd.to_numeric, errors="coerce").fillna(0.0)
    df = df[df[sayisal].abs().sum(axis=1) > 0]  # tümü sıfır = henüz yayınlanmamış
    out = pd.DataFrame({"Fon Kodu": df["fund_code"],
                        "Tarih": pd.to_datetime(df["date"]).dt.normalize()})
    diger = df["other_pct"].copy()
    for kisa, uzun in DIST_FIELDS.items():
        if not uzun.endswith("_pct") or kisa == "d":
            continue
        if kisa in KOLON_MAP:
            out[KOLON_MAP[kisa]] = df[uzun].astype("float64")
        else:
            diger = diger + df[uzun]
    out["Diğer"] = diger.astype("float64")
    return out


# ------------------------------------------------------------------ geçmiş veriler
def gunluk_guncelle(yol, sutunlar, donustur, crawler, tur="BYF"):
    eski = oku(yol)
    son = bugun()
    bas = son - timedelta(days=ILK_GUN)
    if len(eski):
        bas = max(bas, eski["Tarih"].max() - timedelta(days=GERI_GUN))
    while bas <= son:
        bit = min(bas + timedelta(days=PARCA_GUN - 1), son)
        ham = crawler.fetch(start=bas, end=bit, kind=tur, columns=sutunlar)
        if not ham.empty:
            eski = birlestir(eski, donustur(ham))
            yaz(eski, yol)
        print(f"  {yol}: {bas.date()} - {bit.date()}: {len(ham)} satır")
        bas = bit + timedelta(days=1)
    if eski.empty:
        raise RuntimeError(f"{yol}: TEFAS'tan hiç veri gelmedi")
    return eski


# ------------------------------------------------------------------ fon bilgileri
def tefas_liste(uc, ek=None, deneme=4, tur="BYF"):
    for n in range(deneme):
        try:
            r = requests.post(API + uc, json={"fonTipi": tur, "dil": "TR", **(ek or {})},
                              headers={**UA, "Accept": "application/json"}, timeout=60)
            r.raise_for_status()
            liste = r.json().get("resultList")
            if liste:
                return pd.DataFrame(liste).drop_duplicates("fonKodu").set_index("fonKodu")
            print(f"  {uc}: boş yanıt")
        except Exception as e:
            print(f"  {uc}: {type(e).__name__}: {str(e)[:120]}")
        if n < deneme - 1:
            time.sleep(20)
    return pd.DataFrame()


def sayi(seri):
    return pd.to_numeric(seri.astype("string").str.replace(",", ".", regex=False), errors="coerce").astype("float64")


def risk_listesi(tur="BYF"):
    return tefas_liste("fonGetiriBazliBilgiGetir", {
        "islem": 1, "calismaTipi": 2, "getiriOrani": "1", "basSira": 1, "bitSira": 1000,
        **{f"donemGetiri{d}": "1" for d in ("1a", "3a", "6a", "1y", "yb", "3y", "5y")}}, tur=tur)


def bilgileri_cek():
    """TEFAS'taki tüm BYF'ler: ad, fon türü (TEFAS'ın kendi sınıflandırması), risk, azami gider oranı."""
    risk = risk_listesi()
    gider = tefas_liste("fonYonetimBazliBilgiGetir")
    ana = gider if len(gider) else risk
    if ana.empty:
        return pd.DataFrame()
    d = pd.DataFrame(index=ana.index.union(risk.index))
    for ad, kol in (("Fon Adı", "fonUnvan"), ("Fon Türü", "fonTurAciklama")):
        d[ad] = ana[kol].reindex(d.index)
        if kol in risk:
            d[ad] = d[ad].fillna(risk[kol].reindex(d.index))
        d[ad] = d[ad].str.split().str.join(" ")
    d["Risk Değeri"] = sayi(risk["riskDegeri"]).reindex(d.index) if "riskDegeri" in risk else float("nan")
    g = sayi(gider["fonTopGiderKesoran"]).reindex(d.index) if "fonTopGiderKesoran" in gider else float("nan")
    d["Azami Gider Oranı"] = g
    d.loc[d["Azami Gider Oranı"] <= 0, "Azami Gider Oranı"] = float("nan")  # TEFAS'ta 0 = girilmemiş
    d["Kurucu"] = d["Fon Adı"].str.extract(r"^(.*?PORTFÖY)\b", expand=False)
    return d.rename_axis("Fon Kodu").reset_index()


def stopaj_orani(ad):
    """Hisse senedi yoğun BYF: %0, diğer tüm BYF'ler genel fon oranı (GVK geçici 67; Garanti BBVA ve
    Yapı Kredi 2026 vergilendirme tabloları). TEFAS fon türü burada kullanılamaz: "Endeks Fon" içinde
    hem hisse senedi yoğun (ör. ZBY) hem TLREF (ör. ZTR) fonları var; nitelik unvanda yazıyor."""
    yogun = isinstance(ad, str) and "HİSSE SENEDİ YOĞUN" in ad
    return get_withholding_tax_rate(TAX_CAT_EQUITY_HEAVY if yogun else TAX_CAT_OTHER, bugun().date())


# ------------------------------------------------------------------ BIST kodu eşleştirme
def bist_fon_kodlari():
    """TradingView'de BIST'te listelenen fon kodları (BYF + diğer fonlar)."""
    kodlar = set()
    for metin in ("", "ETF", "BYF", "PORTFOY", "ENDEKS", "BORSA YATIRIM", "ALTIN", "KATILIM"):
        for bas in (0, 50):
            r = requests.get("https://symbol-search.tradingview.com/symbol_search/v3/", timeout=20,
                             params={"text": metin, "exchange": "BIST", "search_type": "funds", "start": bas, "lang": "en"},
                             headers={**UA, "Origin": "https://www.tradingview.com", "Referer": "https://www.tradingview.com/"})
            r.raise_for_status()
            kodlar |= {re.sub("<.*?>", "", s["symbol"]) for s in r.json().get("symbols", [])}
            time.sleep(0.2)
    return kodlar


def fiyat_uyumu(bulten, kapanis):
    """bulten: {gun: TEFAS bülten fiyatı}, kapanis: {gun: BIST kapanışı}. (tutan gün, karşılaştırılan gün)"""
    gunler = sorted(bulten)
    ciftler = [(kapanis[g0], bulten[g1]) for g0, g1 in zip(gunler, gunler[1:])
               if g0 in kapanis and pd.notna(bulten[g1])]
    return sum(abs(a - b) <= max(0.011, b * 1e-4) for a, b in ciftler), len(ciftler)


def kapanislar(kod):
    from update_piyasa_fiyatlari import kaynak_borsapy
    seri, _ = kaynak_borsapy([kod], None, None)
    return {pd.Timestamp(t): k for t, k in seri.get(kod, [])}


def bultenler(gecmis, kod):
    d = gecmis[(gecmis["Fon Kodu"] == kod) & (gecmis["Tarih"] >= gecmis["Tarih"].max() - timedelta(days=25))]
    return dict(zip(d["Tarih"], d["Borsa Fiyatı"]))


def bist_eslestir(gecmis, onceki):
    """{TEFAS kodu: (BIST kodu, kaynak)}"""
    elle = pd.read_csv(BIST_KODLARI, dtype=str, encoding="utf-8")
    eslesme = {t: (b, "liste") for t, b in zip(elle["TEFAS"].str.strip(), elle["BIST"].str.strip())}
    if len(onceki) and "BIST Kodu" in onceki:
        for t, b in zip(onceki["Fon Kodu"], onceki["BIST Kodu"]):
            if pd.notna(b) and t not in eslesme and b not in {v[0] for v in eslesme.values()}:
                eslesme[t] = (b, "otomatik")

    acik = [k for k in gecmis["Fon Kodu"].unique() if k not in eslesme]
    acik = [k for k in acik if sum(pd.notna(v) for v in bultenler(gecmis, k).values()) > EN_AZ_GUN]
    if not acik:
        return eslesme
    print(f"BIST kodu bilinmeyen BYF: {acik}")
    try:
        adaylar = sorted(bist_fon_kodlari() - {v[0] for v in eslesme.values()})
    except Exception as e:
        print(f"  BIST kod listesi alınamadı, sonraki çalıştırmada yeniden denenecek: {e}")
        return eslesme
    fiyatlar = {a: kapanislar(a) for a in adaylar}
    for k in acik:
        b = bultenler(gecmis, k)
        uyan = []
        for a in adaylar:
            tutan, toplam = fiyat_uyumu(b, fiyatlar[a])
            if toplam >= EN_AZ_GUN and tutan == toplam:
                uyan.append(a)
        if len(uyan) == 1 and uyan[0] not in {v[0] for v in eslesme.values()}:
            eslesme[k] = (uyan[0], "otomatik")
            print(f"  {k} -> {uyan[0]} (otomatik eşleşti)")
        else:
            print(f"::warning title=BYF eşleşmedi::{k} için BIST kodu bulunamadı (adaylar: {uyan}). "
                  f"{BIST_KODLARI} dosyasına elle eklenebilir.")
    return eslesme


def main():
    crawler = Crawler()
    print("BYF fiyat geçmişi...")
    gecmis = gunluk_guncelle(GECMIS, "info", gecmis_donustur, crawler)
    print("BYF varlık dağılımı...")
    gunluk_guncelle(DAGILIM, "breakdown", dagilim_donustur, crawler)

    print("BYF bilgileri...")
    onceki = oku(BILGI)
    bilgi = bilgileri_cek()
    if bilgi.empty:
        if onceki.empty:
            raise RuntimeError("BYF bilgileri alınamadı ve önceki kayıt da yok")
        print("UYARI: TEFAS'tan BYF bilgisi gelmedi, önceki kayıt kullanılıyor.")
        bilgi = onceki.drop(columns=["BIST Kodu", "BIST Kaynak"], errors="ignore")
    elif len(onceki):
        # Yeni çekimde eksik gelen fon ya da alanları önceki kayıttan tamamla
        e = onceki.set_index("Fon Kodu").drop(columns=["BIST Kodu", "BIST Kaynak"], errors="ignore")
        bilgi = bilgi.set_index("Fon Kodu").combine_first(e).reset_index()

    bilgi["Stopaj Oranı"] = bilgi["Fon Adı"].map(stopaj_orani)
    eslesme = bist_eslestir(gecmis, onceki)
    bilgi["BIST Kodu"] = bilgi["Fon Kodu"].map(lambda k: eslesme.get(k, (None, None))[0])
    bilgi["BIST Kaynak"] = bilgi["Fon Kodu"].map(lambda k: eslesme.get(k, (None, None))[1])
    yaz(bilgi, BILGI)

    fiyatli = set(gecmis["Fon Kodu"])
    print(f"✅ {len(bilgi)} BYF; fiyatı olan {len(fiyatli)}, BIST kodu bilinen {bilgi['BIST Kodu'].notna().sum()}. "
          f"Son veri günü: {gecmis['Tarih'].max().date()}")


if __name__ == "__main__":
    main()
