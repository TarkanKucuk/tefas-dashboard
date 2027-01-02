"""
Fon kartına iki bilgi ekler: fonun kategorisindeki yeri ve ona en çok benzeyen fonlar.
Kart dosyaları (docs/data/fon-kartlari/*.json) üretildikten sonra çalışır, her karta "kiyas" alanını yazar.

Kategorideki yer: TEFAS'ta/BEFAS'ta açık ve verisi güncel fonlar arasında 3 aylık, 1 ve 3 yıllık getiri sırası.
  Skor sırası buraya yazılmaz; kartta zaten vardır (fonlarca_skoru).

Benzerlik (0-1), yalnızca aynı kategori içinde, son bir yıla bakılarak:
  %40 haftalık getirilerin birlikte hareketi (korelasyon)
  %30 dalgalanma büyüklüğünün yakınlığı (küçük oynaklık / büyük oynaklık)
  %30 varlık dağılımının ortak kısmı
Getirinin yüksekliği ve skor benzerliğe girmez: liste "daha iyi fon" önerisi değildir.
Serbest fonlar yalnızca serbest fonların listesinde çıkar (herkes alamadığı için).
"""
import glob
import json
import os

import numpy as np
import pandas as pd

from bicim import okunur_ad

DIZIN = "docs/data/fon-kartlari"
DONEMLER = ["3 Ay", "1 Yıl", "3 Yıl"]
KAC_BENZER = 4
ESIK = 0.60            # bunun altındaki fon "benzer" sayılmaz
EN_AZ_FON = 5          # sıra yazılması için kategoride en az bu kadar fon
EN_AZ_HAFTA = 26       # benzerlik için en az bu kadar ortak hafta
GUNCEL_GUN = 7         # verisi bundan eski fon sıralamaya ve listeye girmez
HARIC = {"Özel"}       # tek kişiye/kuruma özel fonlar


def oku(yol):
    with open(yol, encoding="utf-8") as f:
        return json.load(f)


def kartlari_oku():
    kayit, seriler, dagilim = [], {}, {}
    for yol in glob.glob(os.path.join(DIZIN, "*.json")):
        kod = os.path.basename(yol)[:-5]
        if kod.startswith("_") or kod.endswith("-listeleme"):
            continue
        d = oku(yol)
        tur = d.get("tur") or "YAT"
        skor = d.get("fonlarca_skoru") or {}
        kayit.append({
            "kod": kod, "tur": tur,
            "kategori": d.get("kategori") if tur == "YAT" else (skor.get("grup") or d.get("fon_turu")),
            "acik": {"YAT": d.get("tefas_acik"), "EMK": d.get("befas_acik")}.get(tur, True) is not False,
            "tarih": d.get("veri_tarihi"), "ad": d.get("kisa_ad") or d.get("fon_adi") or "",
            "bist": d.get("bist_kodu"), "risk": d.get("risk_degeri"), "skor": skor.get("kategori_skoru"),
            **{p: (d.get("getiriler") or {}).get(p) for p in DONEMLER},
        })
        seriler[kod] = {p["time"]: p["value"] for p in (d.get("fiyat_grafigi") or [])[-270:] if p["value"]}
        dagilim[kod] = (d.get("varlik_dagilimi") or {}).get("son_tarihli") or {}
    return pd.DataFrame(kayit), seriler, dagilim


def haftalik(seriler):
    f = pd.DataFrame(seriler)
    f.index = pd.to_datetime(f.index)
    f = f.sort_index()
    f = f[f.index > f.index.max() - pd.Timedelta(days=371)]
    return f.resample("W-FRI").last().pct_change(fill_method=None).iloc[1:]


def ortak_dagilim(a, b):
    return sum(min(a[k], b[k]) for k in a if k in b and a[k] > 0 and b[k] > 0) / 100


def benzerler(kod, adaylar, kor, oyn, dagilim):
    out = []
    for k in adaylar:
        c = kor.at[kod, k] if k in kor.columns else np.nan
        if k == kod or pd.isna(c) or not oyn[kod] or not oyn[k]:
            continue
        s = 0.4 * max(c, 0) + 0.3 * min(oyn[kod], oyn[k]) / max(oyn[kod], oyn[k]) + 0.3 * ortak_dagilim(dagilim[kod], dagilim[k])
        if s >= ESIK:
            out.append((round(float(s), 3), k))
    return sorted(out, key=lambda x: (-x[0], x[1]))[:KAC_BENZER]


def hesapla():
    df, seriler, dagilim = kartlari_oku()
    df["guncel"] = pd.to_datetime(df["tarih"]) >= pd.to_datetime(df["tarih"]).max() - pd.Timedelta(days=GUNCEL_GUN)
    df["serbest"] = df["ad"].str.contains("SERBEST")
    df = df[df["kategori"].notna() & ~df["kategori"].isin(HARIC)]
    bilgi = df.set_index("kod")
    sonuc = {}
    for (tur, kat), g in df.groupby(["tur", "kategori"]):
        acik = g[g["acik"] & g["guncel"]]
        h = haftalik({k: seriler[k] for k in g["kod"]}) if len(g) > 1 else None
        kor = h.corr(min_periods=EN_AZ_HAFTA) if h is not None else None
        oyn = h.std() if h is not None else None
        siralar = {}
        for p in DONEMLER:
            v = acik.set_index("kod")[p].dropna()
            if len(v) >= EN_AZ_FON:
                siralar[p] = (v.rank(ascending=False, method="min").astype(int), len(v))
        for r in g.itertuples():
            k = {"kategori": kat}
            sira = {p: [int(s[r.kod]), n] for p, (s, n) in siralar.items() if r.kod in s.index}
            if sira:
                k["sira"] = sira
            if kor is not None:
                aday = acik if r.serbest else acik[~acik["serbest"]]
                b = benzerler(r.kod, aday["kod"], kor, oyn, dagilim)
                if b:
                    k["benzer"] = [{
                        "kod": x, "ad": okunur_ad(bilgi.at[x, "ad"]), **({"bist": bilgi.at[x, "bist"]} if tur == "BYF" and pd.notna(bilgi.at[x, "bist"]) else {}),
                        **{a: (None if pd.isna(bilgi.at[x, a]) else float(bilgi.at[x, a])) for a in ["1 Yıl", "3 Yıl", "risk", "skor"]}}
                        for _, x in b]
            if len(k) > 1:
                sonuc[r.kod] = k
    return sonuc, bilgi


def main():
    sonuc, bilgi = hesapla()
    for kod in bilgi.index:
        yol = os.path.join(DIZIN, f"{kod}.json")
        d = oku(yol)
        d.pop("kiyas", None)
        if kod in sonuc:
            d["kiyas"] = sonuc[kod]
        metin = json.dumps(d, ensure_ascii=False, allow_nan=False)   # önce metin: hata olursa kart dosyası bozulmaz
        with open(yol, "w", encoding="utf-8") as f:
            f.write(metin)
    print(f"[benzer] {sum('sira' in v for v in sonuc.values())} fona kategori sırası, "
          f"{sum('benzer' in v for v in sonuc.values())} fona benzer fon listesi yazıldı.")


if __name__ == "__main__":
    main()
