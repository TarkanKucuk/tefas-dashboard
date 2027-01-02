import pandas as pd
from datetime import date
import os
import time

DATA_PATH = "fon_bilgileri.parquet"
MAPPING_PATH = "fon_kategori_eslestirme.xlsx"
RISK_DENEME = 3          # her fon tipi için en fazla kaç deneme
RISK_BEKLEME_SN = 20     # denemeler arası bekleme (TEFAS zaman aşımı/rate limit için)

KORUNACAK_KOLONLAR = [
    "Risk_Degeri",
    "Uygulanan_Yonetim_Ucreti_%", "Izahname_Yonetim_Ucreti_%",
    "Maks_Toplam_Gider_Orani_%", "Yillik_Getiri_borsapy_%",
]


def eski_degerleri_koru(combined, eski_df, kolonlar=KORUNACAK_KOLONLAR):
    """Yeni çekimde boş (NaN) gelen risk/yönetim ücreti değerlerini, önceki
    parquet'te o fon için dolu bir değer varsa ondan geri doldurur.

    Böylece TEFAS zaman aşımı/kesinti yüzünden bir kaynak tamamen veya kısmen
    boş gelse bile daha önce elde edilmiş değerler silinmez. Yeni çekimde dolu
    gelen değerler her zaman eskinin üzerine yazar (güncel veri önceliklidir).
    Dönüş: (doldurulmuş df, {kolon: geri doldurulan fon sayısı})
    """
    if eski_df is None or eski_df.empty or "Fon Kodu" not in eski_df.columns:
        return combined, {}

    eski = eski_df.drop_duplicates(subset=["Fon Kodu"], keep="last").set_index("Fon Kodu")
    out = combined.copy()
    doldurulan = {}
    for kol in kolonlar:
        if kol not in out.columns or kol not in eski.columns:
            continue
        eski_deger = out["Fon Kodu"].map(eski[kol])
        bos = out[kol].isna() & eski_deger.notna()
        if bos.any():
            out[kol] = out[kol].astype("float64")
            out.loc[bos, kol] = pd.to_numeric(eski_deger[bos], errors="coerce")
            doldurulan[kol] = int(bos.sum())
    return out, doldurulan


def eski_parquet_oku():
    """Mevcut fon_bilgileri.parquet'i okur; yoksa/bozuksa None döner."""
    if not os.path.exists(DATA_PATH):
        return None
    try:
        return pd.read_parquet(DATA_PATH)
    except Exception as e:
        print(f"UYARI: Mevcut {DATA_PATH} okunamadı, eski değerler korunamayacak: {e}")
        return None


def fetch_risk_values():
    """TEFAS'tan tüm fonların risk değerlerini çeker (1-7 arası)."""
    from tefasfon import get_returns

    risk_records = []
    fund_types = ["SEC", "PEN", "ETF", "RE", "VC"]

    for ft in fund_types:
        df = None
        for deneme in range(1, RISK_DENEME + 1):
            try:
                df = get_returns(fund_type=ft, basis="RB")
                break
            except Exception as e:
                print(f"  ❌ {ft} hata (deneme {deneme}/{RISK_DENEME}): {e}")
                if deneme < RISK_DENEME:
                    time.sleep(RISK_BEKLEME_SN)
        try:
            if df is not None and not df.empty and "riskDegeri" in df.columns:
                sub = df[["fonKodu", "riskDegeri"]].copy()
                sub = sub.rename(columns={"fonKodu": "Fon Kodu", "riskDegeri": "Risk_Degeri"})
                sub["Risk_Degeri"] = pd.to_numeric(sub["Risk_Degeri"], errors="coerce")
                risk_records.append(sub)
                print(f"  ✅ {ft}: {len(sub)} fon için risk değeri çekildi.")
            else:
                print(f"  ⚠️ {ft}: riskDegeri kolonu bulunamadı veya veri boş.")
        except Exception as e:
            print(f"  ❌ {ft} hata: {e}")

    if not risk_records:
        return pd.DataFrame(columns=["Fon Kodu", "Risk_Degeri"])

    combined = pd.concat(risk_records, ignore_index=True)
    combined = combined.drop_duplicates(subset=["Fon Kodu"], keep="last")
    return combined


def main():
    from stopaj_tablosu import TAX_CAT_EQUITY_HEAVY, classify_fund_tax_category, get_withholding_tax_rate
    from update_vergi_sarti import hisse_yogun_mu
    from yonetim_ucreti import fetch_management_fees

    eski_df = eski_parquet_oku()  # TEFAS boş dönerse eski değerleri korumak için

    mapping = pd.read_excel(MAPPING_PATH)

    # TEFAS'a açık fonların güncel resmî unvanı (şemsiyesi 'Serbest' olan hisse senedi yoğun fonlar için)
    try:
        acik_unvan = pd.read_parquet("tefas_acik_fonlar.parquet").set_index("Fon Kodu")["Fon Unvanı"].to_dict()
    except (OSError, KeyError) as e:
        print(f"::warning title=Açık fon listesi okunamadı, hisse yoğun serbest fonların stopajı yanlış çıkabilir::{str(e)[:150]}")
        acik_unvan = {}

    kayitlar = []
    for _, r in mapping.iterrows():
        kod = r["Fon Kodu"]
        semsiye = r.get("Şemsiye Fon Türü", "") or ""
        ad = r.get("Fon Adı", "") or ""

        tax_cat = classify_fund_tax_category(semsiye, ad)
        # Hisse senedi yoğun fonda stopaj %0; TEFAS'ta işlem görmeyen serbest fonlar 27.03.2026'dan beri bunun dışında
        if hisse_yogun_mu(acik_unvan.get(kod, "")):
            tax_cat = TAX_CAT_EQUITY_HEAVY
        stopaj = get_withholding_tax_rate(tax_cat, date.today(), None) if tax_cat else None

        kayitlar.append({
            "Fon Kodu": kod,
            "Vergi_Kategorisi": tax_cat,
            "Stopaj_Orani": stopaj,
        })

    stopaj_df = pd.DataFrame(kayitlar)

    # Yönetim ücreti (TEFAS'a ilk istek olarak atılıyor: risk çağrılarından sonra
    # TEFAS yavaşlayıp zaman aşımı verdiği için önce bunu çekiyoruz)
    try:
        fees_df = fetch_management_fees()
        if fees_df.empty:
            print("UYARI: TEFAS'tan yönetim ücreti verisi boş geldi (istek başarısız olmuş olabilir).")
        fees_df = fees_df.rename(columns={
            "fund_code": "Fon Kodu",
            "applied_fee": "Uygulanan_Yonetim_Ucreti_%",
            "prospectus_fee": "Izahname_Yonetim_Ucreti_%",
            "max_expense_ratio": "Maks_Toplam_Gider_Orani_%",
            "annual_return": "Yillik_Getiri_borsapy_%",
        })
        fees_df = fees_df[["Fon Kodu", "Uygulanan_Yonetim_Ucreti_%", "Izahname_Yonetim_Ucreti_%",
                            "Maks_Toplam_Gider_Orani_%", "Yillik_Getiri_borsapy_%"]]
    except Exception as e:
        print("Yönetim ücreti verisi çekilemedi:", e)
        fees_df = pd.DataFrame(columns=["Fon Kodu", "Uygulanan_Yonetim_Ucreti_%", "Izahname_Yonetim_Ucreti_%",
                                         "Maks_Toplam_Gider_Orani_%", "Yillik_Getiri_borsapy_%"])

    # --- RİSK DEĞERİNİ ÇEK ---
    print("TEFAS'tan risk değerleri çekiliyor...")
    risk_df = fetch_risk_values()
    print(f"Toplam {len(risk_df)} fon için risk değeri alındı.")

    # Tümünü birleştir
    combined = stopaj_df.merge(risk_df, on="Fon Kodu", how="left")
    combined = combined.merge(fees_df, on="Fon Kodu", how="left")

    combined, doldurulan = eski_degerleri_koru(combined, eski_df)
    if doldurulan:
        print("Yeni çekimde boş gelen değerler önceki kayıtlardan korundu: "
              + ", ".join(f"{k}: {v} fon" for k, v in doldurulan.items()))
    combined.to_parquet(DATA_PATH, index=False)
    print(f"fon_bilgileri.parquet güncellendi. {len(combined)} fon işlendi, "
          f"{combined['Risk_Degeri'].notna().sum()} fon için risk değeri, "
          f"{combined['Uygulanan_Yonetim_Ucreti_%'].notna().sum()} fon için yönetim ücreti bulundu.")


if __name__ == "__main__":
    main()
