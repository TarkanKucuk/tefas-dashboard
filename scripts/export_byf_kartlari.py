"""
scripts/export_byf_kartlari.py

Borsa yatırım fonları (BYF) için fon kartı JSON'larını üretir:
  docs/data/fon-kartlari/{TEFAS_KODU}.json   (yatırım fonu kartlarıyla aynı klasör;
                                               BYF ve yatırım fonu kodları çakışmıyor)
  docs/data/fon-kartlari/_byf_index.json     (BYF listesi: TEFAS kodu, BIST kodu, ad, tür)
  docs/data/fon-kartlari/byf-listeleme.json  (Fon Listeleme sayfasının BYF görünümü)
  docs/data/piyasa_fiyatlari.json            (Portföyüm: yerli bölümüne BYF kapanışları eklenir)

BYF listesi bilerek ayrı bir dosyada tutuluyor: _index.json'u okuyan sayfalar
(Portföyüm, Kategori Özeti, En Son Eklenen Fonlar...) BYF'leri görmesin diye.

Kaynaklar (scripts/update_byf.py üretir):
  byf_gecmis.parquet    (Fon Kodu, Tarih, Fiyat [pay değeri], Tedavüldeki Pay Sayısı,
                         Fon Toplam Değer, Borsa Fiyatı)
  byf_dagilim.parquet   (Fon Kodu, Tarih, varlık kategorileri %)
  byf_bilgileri.parquet (Fon Kodu, Fon Adı, Fon Türü, Risk Değeri, Azami Gider Oranı,
                         Kurucu, Stopaj Oranı, BIST Kodu, BIST Kaynak)
  benchmarklar.parquet  (karşılaştırma tablosu için)
  byf_yonetim_ucretleri.csv (repoda sabit liste: BIST kodu -> yıllık fon yönetim ücreti %.
                         TEFAS BYF'ler için yönetim ücreti yayınlamıyor; yalnızca içtüzükteki
                         azami toplam gider oranını veriyor. Bu yüzden kartta TEFAS'ın azami
                         oranı yerine bu listedeki fiili yönetim ücreti gösterilir. Yeni bir BYF
                         eklendiğinde ücreti kurucunun sitesinden bulunup listeye eklenmeli;
                         listede olmayan BYF için iş akışında uyarı çıkar.)

Getiriler ve fiyat grafiği BORSA FİYATINDAN hesaplanır — TEFAS da BYF getirilerini
borsa fiyatından hesaplıyor. Pay değeri (Fiyat) yalnızca prim/iskonto ve nakit
akışı hesabında kullanılır.
"""

import json
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from export_fon_kartlari import (  # noqa: E402
    build_allocation,
    build_compare_table,
    build_flows_history,
    build_price_history,
    build_returns_table,
    kisalt_unvan,
)

GECMIS_PATH = "byf_gecmis.parquet"
DAGILIM_PATH = "byf_dagilim.parquet"
BILGI_PATH = "byf_bilgileri.parquet"
BENCHMARK_PATH = "benchmarklar.parquet"
YONETIM_UCRETI_PATH = "byf_yonetim_ucretleri.csv"
OUT_DIR = "docs/data/fon-kartlari"
PIYASA_PATH = "docs/data/piyasa_fiyatlari.json"


def _sayi(v, hane=None):
    if v is None or pd.isna(v):
        return None
    return round(float(v), hane) if hane is not None else float(v)


def yonetim_ucretleri():
    """BIST kodu -> yıllık fon yönetim ücreti (%)."""
    if not os.path.exists(YONETIM_UCRETI_PATH):
        print(f"::warning title=BYF yönetim ücretleri::{YONETIM_UCRETI_PATH} bulunamadı")
        return {}
    u = pd.read_csv(YONETIM_UCRETI_PATH, dtype={"BIST": str})
    return dict(zip(u["BIST"].str.strip(), pd.to_numeric(u["Yonetim_Ucreti_Yillik_%"], errors="coerce")))


def portfoy_kapanisi(borsa, islem_gunleri):
    """Portföyüm için son iki BIST kapanışı. TEFAS'ta T tarihli satırın borsa fiyatı, BIST'in bir
    ÖNCEKİ işlem günündeki kapanışıdır; tarihler buna göre bir işlem günü geri alınır."""
    def bist_gunu(t):
        onceki = islem_gunleri[islem_gunleri < t]
        return onceki[-1].strftime("%Y-%m-%d") if len(onceki) else None

    s, o = borsa.iloc[-1], (borsa.iloc[-2] if len(borsa) > 1 else None)
    return {
        "kapanis": float(s["Fiyat"]), "tarih": bist_gunu(s["Tarih"]),
        "onceki": None if o is None else float(o["Fiyat"]),
        "onceki_tarih": None if o is None else bist_gunu(o["Tarih"]),
        "kaynak": "TEFAS",
    }


def portfoy_fiyatlarina_ekle(fiyatlar):
    """BYF kapanışlarını Portföyüm'ün okuduğu dosyaya yazar (dosyadaki diğer hisselere dokunmaz)."""
    try:
        with open(PIYASA_PATH, encoding="utf-8") as f:
            p = json.load(f)
    except (OSError, ValueError) as e:
        print(f"::warning title=BYF fiyatları Portföyüm'e yazılamadı::{PIYASA_PATH}: {e}")
        return
    p["yerli"] = {**p.get("yerli", {}), **fiyatlar}
    with open(PIYASA_PATH, "w", encoding="utf-8") as f:
        json.dump(p, f, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    print(f"[byf-kart] {len(fiyatlar)} BYF kapanışı -> {PIYASA_PATH}")


def main():
    if not os.path.exists(GECMIS_PATH) or not os.path.exists(BILGI_PATH):
        print(f"[byf-kart] {GECMIS_PATH} veya {BILGI_PATH} yok, BYF kartları üretilmedi.")
        return

    gecmis = pd.read_parquet(GECMIS_PATH)
    gecmis["Tarih"] = pd.to_datetime(gecmis["Tarih"]).dt.normalize()
    gecmis = gecmis.sort_values(["Fon Kodu", "Tarih"])

    bilgi = pd.read_parquet(BILGI_PATH).set_index("Fon Kodu")
    ucretler = yonetim_ucretleri()
    ucretsiz = []
    portfoy_fiyat = {}
    islem_gunleri = pd.DatetimeIndex(sorted(gecmis["Tarih"].unique()))

    dagilim = None
    if os.path.exists(DAGILIM_PATH):
        dagilim = pd.read_parquet(DAGILIM_PATH)
        dagilim["Tarih"] = pd.to_datetime(dagilim["Tarih"]).dt.normalize()

    bench_df = None
    if os.path.exists(BENCHMARK_PATH):
        bench_df = pd.read_parquet(BENCHMARK_PATH)
        bench_df["Tarih"] = pd.to_datetime(bench_df["Tarih"]).dt.normalize()
        bench_df = bench_df.sort_values("Tarih").reset_index(drop=True)

    os.makedirs(OUT_DIR, exist_ok=True)
    index_list = []
    listeleme_list = []

    for kod, g in gecmis.groupby("Fon Kodu"):
        # Getiri/grafik serisi: borsa fiyatı. build_* fonksiyonları "Fiyat" kolonunu
        # okuduğu için borsa fiyatı o isimle veriliyor.
        borsa = g[g["Borsa Fiyatı"] > 0][["Tarih", "Borsa Fiyatı"]].rename(
            columns={"Borsa Fiyatı": "Fiyat"}).reset_index(drop=True)
        if borsa.empty:
            continue  # borsa fiyatı henüz yayınlanmamış BYF: kart yok

        # Nakit akışı / toplam değer serisi: pay değeri (Fiyat). BYF'lerde yatırımcı
        # sayısı yayınlanmıyor; fonksiyon kolonu beklediği için boş veriliyor.
        akis_df = g[g["Fiyat"] > 0].copy()
        akis_df["Kişi Sayısı"] = float("nan")
        akislar = build_flows_history(akis_df)
        for anahtar in ("yatirimci_sayisi",):
            akislar.pop(anahtar, None)
            akislar["gunluk"].pop(anahtar, None)

        b = bilgi.loc[kod] if kod in bilgi.index else None
        bist = None if b is None or pd.isna(b.get("BIST Kodu")) else str(b.get("BIST Kodu"))
        ad = None if b is None else kisalt_unvan(b.get("Fon Adı"))
        fon_turu = None if b is None else b.get("Fon Türü")

        son = g.iloc[-1]
        nav = _sayi(son["Fiyat"]) if son["Fiyat"] > 0 else None
        borsa_fiyati = float(borsa["Fiyat"].iloc[-1])
        prim = None
        if nav and borsa["Tarih"].iloc[-1] == son["Tarih"]:
            prim = round((borsa_fiyati / nav - 1) * 100, 2)

        fon_dagilim = None
        if dagilim is not None:
            fd = dagilim[dagilim["Fon Kodu"] == kod]
            if not fd.empty:
                fon_dagilim = build_allocation(fd)

        if bist and pd.isna(ucretler.get(bist, float("nan"))):
            ucretsiz.append(bist)

        card = {
            "tur": "BYF",
            "fon_kodu": kod,
            "bist_kodu": bist,
            "fon_adi": ad,
            "fon_turu": fon_turu,
            "kurucu": None if b is None else b.get("Kurucu"),
            "veri_tarihi": g["Tarih"].max().strftime("%Y-%m-%d"),

            "toplam_fon_degeri": _sayi(son["Fon Toplam Değer"], 2),
            "borsa_fiyati": borsa_fiyati,
            "pay_degeri": nav,
            "prim_iskonto": prim,

            "risk_degeri": None if b is None else _sayi(b.get("Risk Değeri")),
            "stopaj_orani": None if b is None else _sayi(b.get("Stopaj Oranı")),
            "yonetim_ucreti": _sayi(ucretler.get(bist), 3),

            "getiriler": build_returns_table(borsa),
            "fiyat_grafigi": build_price_history(borsa),
            "karsilastirma": build_compare_table(borsa, bench_df),
            "akislar": akislar,
            "varlik_dagilimi": fon_dagilim,

            "fonlarca_skoru": None,
            "skor_gecmisi": [],
        }

        with open(os.path.join(OUT_DIR, f"{kod}.json"), "w", encoding="utf-8") as f:
            json.dump(card, f, ensure_ascii=False, default=str, allow_nan=False)

        if bist:
            portfoy_fiyat[bist] = {"ad": ad or bist, **portfoy_kapanisi(borsa, islem_gunleri)}

        index_list.append({"kod": kod, "bist": bist, "ad": ad, "tur": fon_turu})
        # Fon Listeleme: yatırım fonu listesiyle aynı alan adları (kategori = TEFAS
        # fon türü, pys = kurucu) — sayfadaki filtre/sıralama kodu ortak kalsın diye.
        listeleme_list.append({
            "kod": kod,
            "bist": bist,
            "byf": True,
            "ad": ad,
            "kategori": fon_turu,
            "pys": card["kurucu"],
            "risk": None if card["risk_degeri"] is None else int(card["risk_degeri"]),
            "ucret": card["yonetim_ucreti"], "stopaj": card["stopaj_orani"],   # hazır filtreler
            "getiriler": card["getiriler"],
        })

    with open(os.path.join(OUT_DIR, "_byf_index.json"), "w", encoding="utf-8") as f:
        json.dump(index_list, f, ensure_ascii=False)

    with open(os.path.join(OUT_DIR, "byf-listeleme.json"), "w", encoding="utf-8") as f:
        json.dump(listeleme_list, f, ensure_ascii=False, allow_nan=False)

    print(f"[byf-kart] {len(index_list)} BYF için kart JSON'u üretildi -> {OUT_DIR}/")
    portfoy_fiyatlarina_ekle(portfoy_fiyat)
    if ucretsiz:
        print(f"::warning title=BYF yönetim ücreti eksik::{', '.join(sorted(ucretsiz))} için "
              f"{YONETIM_UCRETI_PATH} listesinde yönetim ücreti yok; kurucunun sitesinden bulunup eklenmeli.")


if __name__ == "__main__":
    main()
