"""TEK SEFERLİK TEST: Yeni TCMB EVDS3 adresine gerçek istek atar ve sonucu gösterir.
İşin bitince bu dosyayı ve test_evds3.yml'i silebilirsin."""
import os, sys
sys.path.insert(0, "scripts")
import pandas as pd
import update_benchmarks as ub

key = os.environ.get("EVDS_API_KEY", "")
print("EVDS_API_KEY tanımlı mı:", bool(key), "| uzunluk:", len(key))

bitis = pd.Timestamp.today().normalize()
baslangic = bitis - pd.Timedelta(days=20)

# 1) Ham istek: ne döndü?
url = (ub.EVDS3_BASE_URL + f"series={'-'.join(ub.EVDS_SERIES)}"
       f"&startDate={baslangic.strftime('%d-%m-%Y')}&endDate={bitis.strftime('%d-%m-%Y')}&type=json")
r = ub._evds_istek(url, key)
print("HTTP durum:", r.status_code, "| content-type:", r.headers.get("content-type"))
print("Gövdenin ilk 600 karakteri:\n", r.text[:600])

# 2) Fonksiyonun ürettiği tablo
print("\n--- fetch_evds_usd_eur_bist sonucu ---")
df = ub.fetch_evds_usd_eur_bist(baslangic, bitis)
print("Satır:", len(df))
print(df.to_string())
