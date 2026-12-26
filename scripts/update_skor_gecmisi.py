"""
Fonlarca Skoru + sıra GEÇMİŞ ARŞİVİ: yatırım fonları (skor_gecmisi.parquet) ve
emeklilik fonları (emk_skor_gecmisi.parquet).

Her iş günü için, o gün "bugünmüş" gibi hesaplanmış skor ve sıraları biriktirir (hesap: puanlama.py).
- Arşiv varsa yalnızca son günden sonraki günler eklenir.
- Arşiv eski yöntemle hesaplanmışsa (puanlama.SURUM değişmişse) içindeki bütün günler yeni
  yöntemle baştan hesaplanır; yoksa grafikte yapay bir sıçrama görünürdü.
- Arşiv hiç yoksa ILK_GUN'den bugüne kadarki günler hesaplanır.

Yaklaşıklıklar: geçmiş günlerde de BUGÜNKÜ açık fon listesi, kategoriler ve ücretler kullanılır
(o günkü değerler elimizde yok).
"""
import os
import traceback

import pandas as pd

import puanlama
import score_funds as sf

YAT_YOL = "skor_gecmisi.parquet"
EMK_YOL = "emk_skor_gecmisi.parquet"
ILK_GUN = pd.Timestamp("2026-08-04")  # yatırım fonu arşivinin başladığı gün


def guncelle(yol, veri, grup, ucret):
    gunler = list(veri.gunler)
    mevcut = None
    if os.path.exists(yol):
        mevcut = pd.read_parquet(yol)
        mevcut["Tarih"] = pd.to_datetime(mevcut["Tarih"]).dt.normalize()
        if mevcut.empty:
            mevcut = None
    if mevcut is None:
        hedef = [t for t in gunler if t >= ILK_GUN]
    elif "Yöntem" not in mevcut.columns or (mevcut["Yöntem"] != puanlama.SURUM).any():
        print(f"[{yol}] eski yöntemle hesaplanmış; bütün günler yeni yöntemle baştan hesaplanıyor.")
        hedef = [t for t in gunler if t >= mevcut["Tarih"].min()]
        mevcut = None
    else:
        hedef = [t for t in gunler if t > mevcut["Tarih"].max()]
    if not hedef:
        print(f"[{yol}] arşiv güncel.")
        return

    parcalar = [] if mevcut is None else [mevcut]
    for t in hedef:
        r = puanlama.puanla(veri, grup, ucret, t)
        r = r[r["TEFAS_Skoru"].notna()]
        if r.empty:
            continue
        parcalar.append(pd.DataFrame({
            "Fon Kodu": r.index, "Tarih": pd.Timestamp(t).normalize(), "Alt Kategori": r["Grup"].values,
            "Kategori Skoru": r["TEFAS_Skoru"].values, "Sıra No": r["Kategori_Sırası"].astype(int).values,
            "Yöntem": puanlama.SURUM,
        }))
    if not parcalar:
        print(f"[{yol}] puanlanacak fon bulunamadı.")
        return
    d = pd.concat(parcalar, ignore_index=True).drop_duplicates(subset=["Fon Kodu", "Tarih"], keep="last")
    d = d.sort_values(["Tarih", "Alt Kategori", "Sıra No"]).reset_index(drop=True)
    d.to_parquet(yol, index=False)
    print(f"✅ [{yol}] {len(hedef)} gün hesaplandı; toplam {len(d)} satır, {d['Tarih'].nunique()} gün, "
          f"{d['Fon Kodu'].nunique()} fon.")


def main():
    guncelle(YAT_YOL, *puanlama.yatirim_girdileri(acik_kodlar=sf.load_acik_fon_kodlari()))
    try:
        guncelle(EMK_YOL, *puanlama.emeklilik_girdileri())
    except Exception as e:
        traceback.print_exc()
        print(f"::warning title=Emeklilik skor geçmişi güncellenemedi::{str(e)[:300]}")


if __name__ == "__main__":
    main()
