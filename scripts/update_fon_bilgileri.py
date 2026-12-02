import pandas as pd
from datetime import date
import os
import time

DATA_PATH = "fon_bilgileri.parquet"
MAPPING_PATH = "fon_kategori_eslestirme.xlsx"
RISK_DENEME = 3          # her fon tipi için en fazla kaç deneme
RISK_BEKLEME_SN = 20     # denemeler arası bekleme (TEFAS zaman aşımı/rate limit için)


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
    from stopaj_tablosu import classify_fund_tax_category, get_withholding_tax_rate
    from yonetim_ucreti import fetch_management_fees

    mapping = pd.read_excel(MAPPING_PATH)

    kayitlar = []
    for _, r in mapping.iterrows():
        kod = r["Fon Kodu"]
        semsiye = r.get("Şemsiye Fon Türü", "") or ""
        ad = r.get("Fon Adı", "") or ""

        tax_cat = classify_fund_tax_category(semsiye, ad)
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
    combined.to_parquet(DATA_PATH, index=False)
    print(f"fon_bilgileri.parquet güncellendi. {len(combined)} fon işlendi, "
          f"{combined['Risk_Degeri'].notna().sum()} fon için risk değeri, "
          f"{combined['Uygulanan_Yonetim_Ucreti_%'].notna().sum()} fon için yönetim ücreti bulundu.")


if __name__ == "__main__":
    main()
