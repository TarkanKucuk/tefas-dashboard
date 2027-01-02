import pandas as pd
import os
import ssl
from datetime import datetime, timedelta

import requests
import urllib3

DATA_PATH = "benchmarklar.parquet"
# İlk çalıştırmada (dosya hiç yoksa) kaç yıl geriye gidilsin
ILK_CALISTIRMA_YIL = 3
# Tablo bu tarihten başlamalı (fon kartındaki 5 yıllık grafik ve USD görünümü için).
# Daha geç başlıyorsa eksik geçmiş bir kerelik, yıl yıl tamamlanır.
GECMIS_BASLANGIC = pd.Timestamp("2021-01-01")
# Her çalıştırmada, son dolu tarihten kaç gün geriye gidip yeniden kontrol edilsin
YENIDEN_KONTROL_GUN = 10

# TCMB EVDS, 2026'da yenilendi: eski adres (evds2.tcmb.gov.tr/service/evds) artık veri yerine
# EVDS web arayüzünün HTML'ini döndürüyor. Yeni adres (EVDS3) ve anahtar "key" HTTP başlığında.
# borsapy 0.6.0'ın evds_download'u eski adresi kullandığı için 21 Kasım 2026'dan beri
# USD/EUR/BIST100/TLREF sessizce boş geliyordu; bu yüzden doğrudan EVDS3'e istek atıyoruz.
EVDS3_BASE_URL = "https://evds3.tcmb.gov.tr/igmevdsms-dis/"

EVDS_SERIES = ["TP.DK.USD.A.YTL", "TP.DK.EUR.A.YTL", "TP.MK.F.BILESIK", "TP.BISTTLREF.KAPANIS"]
EVDS_COLUMN_MAP = {
    "TP.DK.USD.A.YTL": "USD_Alis",
    "TP.DK.EUR.A.YTL": "EUR_Alis",
    "TP.MK.F.BILESIK": "BIST100",
    "TP.BISTTLREF.KAPANIS": "TLREF_Endeks",
}
EVDS_KOLONLARI = list(EVDS_COLUMN_MAP.values())
TUM_KOLONLAR = ["Tarih"] + EVDS_KOLONLARI + ["Altin_Gram"]
# NOT: TLREF_Endeks, "1 Aylık Mevduat" ile birebir aynı şey değil — BIST TLREF Endeksi,
# gecelik referans faizin (TLREF) günden güne bileşik büyümesini gösteren resmi bir endeks.
# Mevduata yakın, güvenli bir TL nakit alternatifi olarak karşılaştırma amacıyla kullanılıyor.


class _LegacySSLAdapter(requests.adapters.HTTPAdapter):
    """TCMB sunucusu eski TLS yeniden-müzakere (renegotiation) kullanıyor; OpenSSL 3 (GitHub
    runner'ları) bunu varsayılan olarak reddediyor. `evds` kütüphanesindeki gibi
    OP_LEGACY_SERVER_CONNECT ile izin veriyoruz."""

    def init_poolmanager(self, connections, maxsize, block=False, **pool_kwargs):
        ctx = ssl.create_default_context(ssl.Purpose.SERVER_AUTH)
        ctx.options |= 0x4  # OP_LEGACY_SERVER_CONNECT
        pool_kwargs["ssl_context"] = ctx
        self.poolmanager = urllib3.poolmanager.PoolManager(
            num_pools=connections, maxsize=maxsize, block=block, **pool_kwargs
        )


def _evds_session(legacy_ssl=True):
    s = requests.Session()
    if legacy_ssl:
        s.mount("https://", _LegacySSLAdapter())
    return s


def _evds_istek(url, api_key, timeout=60):
    """EVDS3'e GET isteği atar. Önce eski-TLS uyumlu oturumla, SSL hatası olursa
    varsayılan oturumla dener. Başarılıysa Response döndürür."""
    headers = {"key": api_key, "Accept": "application/json"}
    son_hata = None
    for legacy in (True, False):
        try:
            with _evds_session(legacy) as s:
                return s.get(url, headers=headers, timeout=timeout, allow_redirects=False)
        except requests.exceptions.SSLError as e:
            son_hata = e
            continue
    raise son_hata


def fetch_evds_usd_eur_bist(start, end):
    api_key = os.environ.get("EVDS_API_KEY")
    if not api_key:
        raise RuntimeError("EVDS_API_KEY ortam değişkeni bulunamadı (GitHub Secrets'a eklenmiş mi?).")

    url = (
        EVDS3_BASE_URL
        + f"series={'-'.join(EVDS_SERIES)}"
        + f"&startDate={start.strftime('%d-%m-%Y')}"
        + f"&endDate={end.strftime('%d-%m-%Y')}"
        + "&type=json"
    )
    r = _evds_istek(url, api_key)

    if r.status_code in (301, 302, 303, 307, 308):
        raise RuntimeError(f"EVDS3 yönlendirme döndürdü (HTTP {r.status_code}) -> "
                           f"{r.headers.get('Location')}. Adres değişmiş olabilir.")
    if r.status_code != 200:
        raise RuntimeError(f"EVDS3 HTTP {r.status_code} döndürdü (403 ise API anahtarı geçersiz/yetkisiz "
                           f"olabilir). Gövde: {r.text[:200]!r}")
    if "json" not in r.headers.get("content-type", "").lower():
        raise RuntimeError(f"EVDS3 JSON yerine {r.headers.get('content-type')!r} döndürdü "
                           f"(adres değişmiş olabilir). Gövde: {r.text[:200]!r}")

    items = r.json().get("items", [])
    cols = ["Tarih"] + EVDS_KOLONLARI
    if not items:
        return pd.DataFrame(columns=cols)

    df = pd.DataFrame(items)
    # EVDS yanıtında seri adlarındaki noktalar alt çizgiye çevrilir (TP.DK.USD.A.YTL -> TP_DK_USD_A_YTL)
    rename = {s.replace(".", "_"): hedef for s, hedef in EVDS_COLUMN_MAP.items()}
    rename.update(EVDS_COLUMN_MAP)  # her ihtimale karşı noktalı hâli de karşıla
    df = df.rename(columns=rename)
    if "Tarih" not in df.columns:
        raise RuntimeError(f"EVDS3 yanıtında 'Tarih' kolonu yok. Kolonlar: {list(df.columns)}")
    # Yanıttaki tarih GG-AA-YYYY biçiminde
    df["Tarih"] = pd.to_datetime(df["Tarih"], format="%d-%m-%Y", errors="coerce").dt.normalize()
    df = df.dropna(subset=["Tarih"])
    for c in EVDS_KOLONLARI:
        df[c] = pd.to_numeric(df[c], errors="coerce") if c in df.columns else float("nan")
    return df[cols]


def fetch_gold(start, end):
    import borsapy as bp
    gold = bp.FX("gram-altin")
    df = gold.history(start=start.strftime("%Y-%m-%d"), end=end.strftime("%Y-%m-%d"))
    if df.empty:
        return pd.DataFrame(columns=["Tarih", "Altin_Gram"])
    df = df.reset_index()
    df = df.rename(columns={df.columns[0]: "Tarih", "Close": "Altin_Gram"})
    df["Tarih"] = pd.to_datetime(df["Tarih"]).dt.normalize()
    return df[["Tarih", "Altin_Gram"]]


def baslangic_tarihi_hesapla(hist, bugun):
    """Çekime başlanacak tarihi bulur.

    Eskiden sadece tablodaki EN SON tarih (altın her gün güncellendiği için hep güncel) baz
    alınıyordu; EVDS kaynağı 10 günden uzun süre kesilirse boşluk bir daha asla doldurulmuyordu.
    Şimdi her kaynak için kendi son DOLU tarihine bakılıyor, en eskisinden başlanıyor."""
    if hist.empty:
        return bugun - timedelta(days=365 * ILK_CALISTIRMA_YIL)

    adaylar = []
    for kolonlar in (EVDS_KOLONLARI, ["Altin_Gram"]):
        kolonlar = [c for c in kolonlar if c in hist.columns]
        dolu = hist[hist[kolonlar].notna().any(axis=1)] if kolonlar else hist.iloc[0:0]
        if dolu.empty:
            return bugun - timedelta(days=365 * ILK_CALISTIRMA_YIL)
        adaylar.append(dolu["Tarih"].max())
    return min(adaylar) - timedelta(days=YENIDEN_KONTROL_GUN)


def kaydet(new, hist):
    """Yeni çekimde dolu gelen değerler eskinin üzerine yazar; bir kaynak boş/başarısız gelirse
    eski değerler SİLİNMEZ (combine_first)."""
    new = new.drop_duplicates(subset=["Tarih"], keep="last").set_index("Tarih")
    old = hist.drop_duplicates(subset=["Tarih"], keep="last").set_index("Tarih")
    combined = new.combine_first(old)
    for c in TUM_KOLONLAR[1:]:
        if c not in combined.columns:
            combined[c] = float("nan")
    combined = combined[TUM_KOLONLAR[1:]].astype("float64").sort_index().reset_index()
    combined.to_parquet(DATA_PATH, index=False)
    return combined


def gecmisi_tamamla(hist):
    """USD (ve diğer seriler) GECMIS_BASLANGIC'tan geç başlıyorsa eksik kısmı yıl yıl çeker.
    Hata olursa eldekiler korunur, sonraki çalıştırmada yeniden denenir."""
    dolu = hist.loc[hist["USD_Alis"].notna(), "Tarih"] if "USD_Alis" in hist.columns else pd.Series(dtype="datetime64[ns]")
    if dolu.empty or dolu.min() <= GECMIS_BASLANGIC + timedelta(days=7):
        return hist
    bitis = dolu.min() - timedelta(days=1)
    print(f"Geçmiş tamamlanıyor: {GECMIS_BASLANGIC.date()} -> {bitis.date()}")
    parcalar = []
    bas = GECMIS_BASLANGIC
    try:
        while bas <= bitis:
            son = min(bas + pd.DateOffset(years=1) - timedelta(days=1), bitis)
            e = fetch_evds_usd_eur_bist(bas, son)
            try:
                g = fetch_gold(bas, son)
            except Exception as ex:
                print("Geçmiş altın verisi çekilemedi:", ex)
                g = pd.DataFrame(columns=["Tarih", "Altin_Gram"])
            parcalar.append(pd.merge(e, g, on="Tarih", how="outer"))
            print(f"  {bas.date()} - {son.date()}: {len(e)} EVDS satırı")
            bas = son + timedelta(days=1)
    except Exception as ex:
        print(f"::warning title=Geçmiş kur verisi tamamlanamadı::{str(ex)[:300]}")
        return hist
    return kaydet(pd.concat(parcalar, ignore_index=True), hist)


def main():
    if os.path.exists(DATA_PATH):
        hist = pd.read_parquet(DATA_PATH)
        hist["Tarih"] = pd.to_datetime(hist["Tarih"]).dt.normalize()
    else:
        hist = pd.DataFrame(columns=TUM_KOLONLAR)
    if not hist.empty:
        hist = gecmisi_tamamla(hist)

    end = pd.Timestamp(datetime.today().date())
    start = baslangic_tarihi_hesapla(hist, end)
    # TLREF gibi gecikmeli yayınlanan serilerin yayınlandıklarında otomatik yakalanabilmesi için
    # her seferinde son dolu tarihin YENIDEN_KONTROL_GUN gün öncesinden başlanır.
    if start > end:
        print("Zaten güncel, yeni veri çekilmeyecek.")
        return
    print(f"Veri çekim aralığı: {start.date()} -> {end.date()}")

    try:
        evds_df = fetch_evds_usd_eur_bist(start, end)
        print(f"EVDS: {len(evds_df)} satır alındı.")
    except Exception as e:
        print("EVDS (USD/EUR/BIST100/TLREF) verisi çekilemedi:", e)
        print(f"::warning title=EVDS verisi çekilemedi::{str(e)[:300]}")
        evds_df = pd.DataFrame(columns=["Tarih"] + EVDS_KOLONLARI)
    try:
        gold_df = fetch_gold(start, end)
    except Exception as e:
        print("Altın verisi çekilemedi:", e)
        print(f"::warning title=Altın verisi çekilemedi::{str(e)[:300]}")
        gold_df = pd.DataFrame(columns=["Tarih", "Altin_Gram"])

    new = pd.merge(evds_df, gold_df, on="Tarih", how="outer")
    if new.empty:
        print("Bu aralıkta yeni veri yok (hafta sonu/tatil olabilir).")
        return

    combined = kaydet(new, hist)

    son = {c: combined.loc[combined[c].notna(), "Tarih"].max() for c in TUM_KOLONLAR[1:]}
    print(f"Güncellendi. Toplam satır: {len(combined)}")
    print("Her kaynağın son dolu tarihi:", {k: (v.date() if pd.notna(v) else None) for k, v in son.items()})


if __name__ == "__main__":
    main()
