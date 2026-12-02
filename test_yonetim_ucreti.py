"""TEK SEFERLİK TEST: yonetim_ucreti.py'nin gerçek TEFAS API'sinden doğru
veri çekip çekmediğini doğrular. İşini bitirince (sonucu paylaştıktan
sonra) bu dosyayı ve ilgili workflow'u silebilirsin."""
import sys
sys.path.insert(0, "scripts")

from yonetim_ucreti import fetch_management_fees

print("YAT (yatırım fonları) için yönetim ücreti verisi çekiliyor...")
df = fetch_management_fees(fund_type="YAT")
print(f"Toplam satır: {len(df)}")
print()
print("Kolonlar:", list(df.columns))
print()
if not df.empty:
    print("İlk 5 satır:")
    print(df.head().to_string())
    print()
    for kod in ["ALE", "HVZ", "TTE", "IJH"]:
        eslesme = df[df["fund_code"] == kod]
        if not eslesme.empty:
            print(f"--- {kod} ---")
            print(eslesme.to_string())
        else:
            print(f"--- {kod}: BULUNAMADI ---")
    print()
    bos_oran = df["applied_fee"].isna().mean()
    print(f"applied_fee boş oranı: {bos_oran:.1%}")
else:
    print("UYARI: DataFrame tamamen boş geldi. TEFAS isteği başarısız olmuş olabilir.")
