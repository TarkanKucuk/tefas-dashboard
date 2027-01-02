"""Emeklilik yatırım fonları için fon kartı JSON'larını üretir:
  docs/data/fon-kartlari/{KOD}.json       (yatırım fonu kartlarıyla aynı klasör; kodlar çakışmıyor)
  docs/data/fon-kartlari/_emk_index.json  (arama listesi: kod, ad, Fon Çeşidi, fon türü, BEFAS durumu)
  docs/data/fon-kartlari/emk-listeleme.json  (Fon Listeleme sayfasının emeklilik görünümü)

Liste bilerek ayrı dosyada: _index.json'u okuyan sayfalar (Portföyüm, Kategori Özeti...) emeklilik
fonlarını görmesin. Portföyüm ayrıca _emk_index.json'a bakıp bu fonların eklenmesini engeller.

Kaynaklar: emk_gecmis / emk_dagilim / emk_bilgileri.parquet (scripts/update_emk.py) ve benchmarklar.parquet.
Valör, işlem saatleri, faiz içeriği ve BEFAS dışı fonların riski kartta data/valor.json'dan okunur.
"""
import json
import os
import re
import sys
import traceback

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from export_fon_kartlari import (  # noqa: E402
    build_allocation,
    build_compare_table,
    build_flows_history,
    build_price_history,
    build_returns_table,
    skor_gecmisi_oku,
)
import puanlama  # noqa: E402

GECMIS_PATH = "emk_gecmis.parquet"
DAGILIM_PATH = "emk_dagilim.parquet"
BILGI_PATH = "emk_bilgileri.parquet"
BENCHMARK_PATH = "benchmarklar.parquet"
OUT_DIR = "docs/data/fon-kartlari"
VALOR_PATH = "docs/data/valor.json"

# TEFAS bir AgeSA fonunun şirket adını ters yazmış; şirket filtresinde iki ayrı şirket görünmesin.
KURUCU_DUZELT = {"AGESA EMEKLİLİK VE HAYAT A.Ş.": "AGESA HAYAT VE EMEKLİLİK A.Ş."}


def _sayi(v, hane=None):
    if v is None or pd.isna(v):
        return None
    return round(float(v), hane) if hane is not None else float(v)


# Yalnızca genel sözcükler ("HAYAT", "EMEKLİLİK"...) atılınca karışacak ya da anlamı kaybolacak
# şirketler: iki ayrı Allianz var; "KATILIM" tek başına fon türü sanılır.
SIRKET_KISA = {
    "ALLIANZ YAŞAM VE EMEKLİLİK": "ALLIANZ YAŞAM",
    "ALLIANZ HAYAT VE EMEKLİLİK": "ALLIANZ HAYAT",
    "ANADOLU HAYAT EMEKLİLİK": "ANADOLU HAYAT",
    "TÜRKİYE HAYAT VE EMEKLİLİK": "TÜRKİYE HAYAT",
    "KATILIM EMEKLİLİK VE HAYAT": "KATILIM EMEKLİLİK",
}


def kisa_ad(ad):
    """Tablolar için kısa ad:
    'AGESA HAYAT VE EMEKLİLİK A.Ş. BİRİNCİ PARA PİYASASI EMEKLİLİK YATIRIM FONU'
    -> 'AGESA BİRİNCİ PARA PİYASASI EYF'"""
    m = re.match(r"^(.*?)\s+A\.Ş\.?\s*(.+?)(?:\s+EMEKLİLİK YATIRIM FONU|\s+EYF)?$", ad)
    if not m:
        return ad
    sirket = SIRKET_KISA.get(m.group(1)) or re.sub(
        r"(\s+(SAĞLIK|HAYAT|YAŞAM|SİGORTA|EMEKLİLİK|VE))+$", "", m.group(1))
    return f"{sirket} {m.group(2)} EYF"


def valor_riskleri():
    """BEFAS dışı fonların riski TEFAS listesinde yok; valör adımının fon fon topladığı değerler."""
    try:
        with open(VALOR_PATH, encoding="utf-8") as f:
            return {k: v.get("risk") for k, v in json.load(f).get("fonlar", {}).items()}
    except (OSError, ValueError):
        return {}


def oku(yol):
    d = pd.read_parquet(yol)
    d["Tarih"] = pd.to_datetime(d["Tarih"]).dt.normalize()
    return d


def main():
    if not os.path.exists(GECMIS_PATH) or not os.path.exists(BILGI_PATH):
        print(f"[emk-kart] {GECMIS_PATH} veya {BILGI_PATH} yok, emeklilik fonu kartları üretilmedi.")
        return

    gecmis = oku(GECMIS_PATH).sort_values(["Fon Kodu", "Tarih"])
    # Artık yayınlanmayan (kapanmış/birleşmiş) fonlara kart üretilmez.
    son_gun = gecmis["Tarih"].max()
    bilgi = pd.read_parquet(BILGI_PATH).set_index("Fon Kodu")
    dagilim = dict(list(oku(DAGILIM_PATH).groupby("Fon Kodu"))) if os.path.exists(DAGILIM_PATH) else {}
    bench_df = None
    if os.path.exists(BENCHMARK_PATH):
        bench_df = oku(BENCHMARK_PATH).sort_values("Tarih").reset_index(drop=True)

    os.makedirs(OUT_DIR, exist_ok=True)
    index_list = []
    listeleme_list = []
    ek_risk = valor_riskleri()
    skor_gecmisi = skor_gecmisi_oku("emk_skor_gecmisi.parquet")
    try:
        skorlar = puanlama.puanla(*puanlama.emeklilik_girdileri(gecmis, bench_df))
    except Exception as e:
        traceback.print_exc()
        print(f"::warning title=Emeklilik fonları puanlanamadı, kartlar skorsuz::{str(e)[:300]}")
        skorlar = pd.DataFrame()
    for kod, g in gecmis.groupby("Fon Kodu"):
        if kod not in bilgi.index or g["Tarih"].max() < son_gun - pd.Timedelta(days=30):
            continue
        g = g.reset_index(drop=True)
        b, son = bilgi.loc[kod], g.iloc[-1]
        acik = None if pd.isna(b["BEFAS"]) else bool(b["BEFAS"])
        card = {
            "tur": "EMK",
            "fon_kodu": kod,
            "fon_adi": b["Fon Adı"],
            "kisa_ad": kisa_ad(b["Fon Adı"]),
            "fon_cesidi": b["Fon Çeşidi"],
            "fon_turu": b["Fon Türü"],
            "kurucu": None if pd.isna(b["Kurucu"]) else b["Kurucu"],
            "befas_acik": acik,
            "veri_tarihi": son["Tarih"].strftime("%Y-%m-%d"),

            "toplam_fon_degeri": _sayi(son["Fon Toplam Değer"], 2),
            "yatirimci_sayisi": None if pd.isna(son["Kişi Sayısı"]) else int(son["Kişi Sayısı"]),
            "risk_degeri": _sayi(b["Risk Değeri"]),
            "isletim_gideri": _sayi(b["Fon İşletim Gideri"], 3),

            "getiriler": build_returns_table(g),
            # Emeklilik fonu fiyatları çok küçük (ör. 0,072861): 4 hane yetmiyor
            "fiyat_grafigi": build_price_history(g, hane=6),
            "karsilastirma": build_compare_table(g, bench_df),
            "akislar": build_flows_history(g),
            "varlik_dagilimi": build_allocation(dagilim[kod]) if kod in dagilim else None,

            "fonlarca_skoru": puanlama.kart_skoru(skorlar.loc[kod] if kod in skorlar.index else None),
            "skor_gecmisi": skor_gecmisi.get(kod, []),
        }
        with open(os.path.join(OUT_DIR, f"{kod}.json"), "w", encoding="utf-8") as f:
            json.dump(card, f, ensure_ascii=False, allow_nan=False)
        index_list.append({"kod": kod, "ad": card["fon_adi"], "cesit": card["fon_cesidi"],
                           "tur": card["fon_turu"], "acik": acik})
        # Yatırım fonu listesiyle aynı alan adları (kategori = fon türü, pys = emeklilik şirketi)
        risk = card["risk_degeri"] if card["risk_degeri"] is not None else ek_risk.get(kod)
        listeleme_list.append({
            "kod": kod, "ad": card["kisa_ad"], "cesit": card["fon_cesidi"], "kategori": card["fon_turu"],
            "pys": KURUCU_DUZELT.get(card["kurucu"], card["kurucu"]), "acik": acik,
            "risk": int(risk) if risk else None, "gider": card["isletim_gideri"],
            "getiriler": card["getiriler"],
            "skor": (card["fonlarca_skoru"] or {}).get("kategori_skoru"),
            "sira": (card["fonlarca_skoru"] or {}).get("kategori_sirasi"),
            "grup": (card["fonlarca_skoru"] or {}).get("grup"),
            "yeni": (card["fonlarca_skoru"] or {}).get("durum") == "yeni",
        })

    with open(os.path.join(OUT_DIR, "emk-listeleme.json"), "w", encoding="utf-8") as f:
        json.dump(listeleme_list, f, ensure_ascii=False, allow_nan=False)
    with open(os.path.join(OUT_DIR, "_emk_index.json"), "w", encoding="utf-8") as f:
        json.dump(index_list, f, ensure_ascii=False)
    print(f"[emk-kart] {len(index_list)} emeklilik fonu için kart JSON'u üretildi -> {OUT_DIR}/")


if __name__ == "__main__":
    main()
