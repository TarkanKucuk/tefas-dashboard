"""Emeklilik yatırım fonu (EMK) verilerini TEFAS'tan çeker. Ortak işler update_byf.py'den gelir.

Ürettiği dosyalar (robot bunları "yayin" dalında saklar):
  emk_gecmis.parquet    günlük fiyat, pay sayısı, toplam değer, yatırımcı sayısı
  emk_dagilim.parquet   günlük varlık dağılımı (%), yatırım fonlarıyla aynı Türkçe başlıklar
  emk_bilgileri.parquet her fonun adı, Fon Çeşidi, TEFAS fon türü, BEFAS durumu, risk, kesinti oranları

Dosya yoksa TEFAS'ın izin verdiği en eski tarihten (5 yıl) başlar; varsa yalnızca son günleri yeniler.

Fon Çeşidi (TEFAS'ta yok, site sahibinin kuralı):
  Devlet Katkısı : fon türü "Devlet Katkısı Fonu" ya da "Katılım Katkı Fonu"
  Zorunlu (OKS)  : unvanında OKS geçenler ve Başlangıç fonları (OKS'ye yeni girenlerin fonu)
  Gönüllü        : diğerleri
"""
import os
import sys

import pandas as pd
from pytefas import Crawler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from update_byf import dagilim_donustur, gunluk_guncelle, oku, risk_listesi, sayi, tefas_liste, yaz  # noqa: E402

GECMIS = "emk_gecmis.parquet"
DAGILIM = "emk_dagilim.parquet"
BILGI = "emk_bilgileri.parquet"
TUR = "EMK"

GONULLU, ZORUNLU, KATKI = "Gönüllü", "Zorunlu (OKS)", "Devlet Katkısı"
KATKI_TURLERI = {"Devlet Katkısı Fonu", "Katılım Katkı Fonu"}


def fon_cesidi(ad, tur):
    ad, tur = str(ad or ""), str(tur or "")
    if tur in KATKI_TURLERI:
        return KATKI
    if "OKS" in ad.replace(".", " ").split() or tur.startswith("Başlangıç"):
        return ZORUNLU
    return GONULLU


def gecmis_donustur(df):
    df = df.rename(columns={
        "fund_code": "Fon Kodu", "date": "Tarih", "price": "Fiyat",
        "shares_outstanding": "Tedavüldeki Pay Sayısı", "portfolio_size": "Fon Toplam Değer",
        "investor_count": "Kişi Sayısı",
    })[["Fon Kodu", "Tarih", "Fiyat", "Tedavüldeki Pay Sayısı", "Fon Toplam Değer", "Kişi Sayısı"]].copy()
    df["Tarih"] = pd.to_datetime(df["Tarih"]).dt.normalize()
    for k in df.columns[2:]:
        df[k] = pd.to_numeric(df[k], errors="coerce").astype("float64")
    return df[df["Fiyat"] > 0]


def bilgileri_cek():
    """TEFAS'taki tüm emeklilik fonları. Ana liste gelmezse boş döner (önceki kayıt kullanılır)."""
    ana = tefas_liste("fonYonetimBazliBilgiGetir", tur=TUR)
    if ana.empty:
        return pd.DataFrame()
    risk = risk_listesi(TUR)
    d = pd.DataFrame(index=ana.index)
    d["Fon Adı"] = ana["fonUnvan"].str.split().str.join(" ")
    d["Fon Türü"] = ana["fonTurAciklama"].str.split().str.join(" ")
    d["BEFAS"] = ana["tefasDurum"].astype("boolean")
    d["Risk Değeri"] = sayi(risk["riskDegeri"]).reindex(d.index) if "riskDegeri" in risk else float("nan")
    # Emeklilik fonlarında "fon işletim gideri kesintisi": yıllık uygulanan oran; toplam kesinti azami orandır.
    for ad, kol in (("Fon İşletim Gideri", "uygulananYu1Y"), ("Azami Toplam Kesinti", "fonTopGiderKesoran")):
        d[ad] = sayi(ana[kol]) if kol in ana else float("nan")
        d.loc[d[ad] <= 0, ad] = float("nan")  # TEFAS'ta 0 = girilmemiş
    d["Kurucu"] = d["Fon Adı"].str.extract(r"^(.*?A\.Ş)\b", expand=False) + "."
    return d.rename_axis("Fon Kodu").reset_index()


def main():
    crawler = Crawler()
    print("Emeklilik fonları fiyat geçmişi...")
    gecmis = gunluk_guncelle(GECMIS, "info", gecmis_donustur, crawler, TUR)
    print("Emeklilik fonları varlık dağılımı...")
    gunluk_guncelle(DAGILIM, "breakdown", dagilim_donustur, crawler, TUR)

    print("Emeklilik fonları bilgileri...")
    onceki = oku(BILGI)
    bilgi = bilgileri_cek()
    if bilgi.empty:
        if onceki.empty:
            raise RuntimeError("Emeklilik fonu bilgileri alınamadı ve önceki kayıt da yok")
        print("UYARI: TEFAS'tan emeklilik fonu bilgisi gelmedi, önceki kayıt kullanılıyor.")
        bilgi = onceki
    elif len(onceki):  # yeni çekimde eksik gelen fon ya da alanları önceki kayıttan tamamla
        bilgi = bilgi.set_index("Fon Kodu").combine_first(onceki.set_index("Fon Kodu")).reset_index()
    bilgi["Fon Çeşidi"] = [fon_cesidi(a, t) for a, t in zip(bilgi["Fon Adı"], bilgi["Fon Türü"])]
    yaz(bilgi, BILGI)

    print(f"✅ {len(bilgi)} emeklilik fonu {bilgi['Fon Çeşidi'].value_counts().to_dict()}; "
          f"BEFAS'ta işlem gören {int(bilgi['BEFAS'].fillna(False).sum())}. "
          f"Son veri günü: {gecmis['Tarih'].max().date()}, o gün fiyatı olan "
          f"{int((gecmis['Tarih'] == gecmis['Tarih'].max()).sum())}")


if __name__ == "__main__":
    main()
