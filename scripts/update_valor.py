"""Yatırım fonlarının alış/satış valörünü (takas günü) ve işlem saatlerini TEFAS'tan toplar.

Çıktı: docs/data/valor.json  (fon kartı bu dosyayı okur; robot "yayin" dalında saklar)
  {"fonlar": {"AK3": {"alis": 1, "satis": 2, "bas": "09:00", "son": "17:45", "tarih": "2026-12-15"}}}
  alis/satis: iş günü sayısı (0 = aynı gün). null = TEFAS bu fon için valör yayınlamıyor
              (TEFAS'a kapalı fonların çoğu böyledir; hangisinin dolu olduğu ancak sorunca anlaşılır).
  tarih: fonun en son sorulduğu gün.

TEFAS bu bilgiyi yalnızca fon fon veriyor ve hızlı sorulunca bağlantıyı kesiyor. Bu yüzden her
çalıştırmada az sayıda fon, aralıklı olarak sorulur: önce hiç sorulmamışlar (büyük fondan küçüğe),
sonra bilgisi YENILEME_GUN'den eski olanlar. İkisi de yoksa TEFAS'a hiç istek atılmaz; yani liste
tamamlandıktan sonra yalnızca yeni fonlar ve 3 ayda bir yenileme için çalışır. Üst üste hata gelirse durulur; eldeki değerler hiçbir durumda silinmez.
"""
import json
import os
import time
from datetime import datetime, timedelta, timezone

import pandas as pd
import requests

CIKTI = "docs/data/valor.json"
ACIK_PATH = "tefas_acik_fonlar.parquet"
GECMIS_PATH = "tefas_gecmis_veri.parquet"
URL = "https://www.tefas.gov.tr/api/funds/fonProfilBilgiGetir"
HEADERS = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}

FON_SAYISI = 35      # çalıştırma başına (günde 3 çalıştırma -> ~970 fon yaklaşık 2 haftada,
                     # ardından ~1040 kapalı fon 2 haftada tamamlanır)
YENILEME_GUN = 90    # bilgisi bundan eski olan fon yeniden sorulur
BOS_ACIK_GUN = 7     # TEFAS'a açık ama valörü boş görünen fon bu kadar günde bir yeniden sorulur
BEKLEME_SN = 4       # iki istek arası
EN_FAZLA_HATA = 2    # üst üste bu kadar hata gelirse dur


def oku():
    try:
        with open(CIKTI, encoding="utf-8") as f:
            return json.load(f).get("fonlar", {})
    except (OSError, ValueError):
        return {}


def yaz(fonlar):
    os.makedirs(os.path.dirname(CIKTI), exist_ok=True)
    with open(CIKTI + ".tmp", "w", encoding="utf-8") as f:
        json.dump({"fonlar": dict(sorted(fonlar.items()))}, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(CIKTI + ".tmp", CIKTI)


def buyukluk_sirasi():
    """{fon kodu: son toplam değer} — yalnızca ilk turda hangi fonun önce sorulacağını belirler."""
    try:
        d = pd.read_parquet(GECMIS_PATH, columns=["Fon Kodu", "Tarih", "Fon Toplam Değer"])
        d = d[d["Tarih"] >= d["Tarih"].max() - pd.Timedelta(days=10)].sort_values("Tarih")
        return d.drop_duplicates("Fon Kodu", keep="last").set_index("Fon Kodu")["Fon Toplam Değer"].fillna(0).to_dict()
    except Exception as e:
        print(f"Fon büyüklükleri okunamadı, kod sırası kullanılacak: {e}")
        return {}


def siradakiler(acik, kapali, fonlar, buyukluk, bugun, adet=FON_SAYISI):
    """1. etap TEFAS'a açık fonlar, 2. etap kapalı fonlar (yalnızca açıklardan yer kalırsa).
    Her etapta önce hiç sorulmamışlar (büyükten küçüğe), sonra bilgisi eskiyenler."""
    def gun_once(n):
        return (datetime.strptime(bugun, "%Y-%m-%d") - timedelta(days=n)).strftime("%Y-%m-%d")
    sinir, bos_sinir = gun_once(YENILEME_GUN), gun_once(BOS_ACIK_GUN)

    def bekliyor(k, acik_mi):
        f = fonlar.get(k)
        if not f:
            return True
        # Kapalıyken boş gelen fon sonradan TEFAS'a açılırsa 90 gün beklenmez.
        return f["tarih"] <= (bos_sinir if acik_mi and f.get("alis") is None else sinir)

    def sirala(kodlar, acik_mi):
        return sorted((k for k in kodlar if bekliyor(k, acik_mi)),
                      key=lambda k: (fonlar.get(k, {}).get("tarih", ""), -buyukluk.get(k, 0), k))
    return (sirala(acik, True) + sirala(kapali, False))[:adet]


def fon_sor(kod):
    """TEFAS'ın fon profili; fon bulunamazsa None. Bağlantı/servis hatasında istisna fırlatır."""
    r = requests.post(URL, json={"fonKodu": kod, "dil": "TR"}, headers=HEADERS, timeout=30)
    r.raise_for_status()
    j = r.json()
    if j.get("errorMessage"):
        raise RuntimeError(str(j["errorMessage"])[:100])
    return next((x for x in j.get("resultList") or [] if x.get("fonKodu") == kod), None)


def main():
    bugun = (datetime.now(timezone.utc) + timedelta(hours=3)).strftime("%Y-%m-%d")
    acik = pd.read_parquet(ACIK_PATH)["Fon Kodu"].dropna().unique().tolist()
    fonlar = oku()
    buyukluk = buyukluk_sirasi()
    # Kapalı fonlar: son 10 günde fiyatı gelen ama TEFAS'a açık listesinde olmayanlar.
    kapali = sorted(set(buyukluk) - set(acik))
    sira = siradakiler(acik, kapali, fonlar, buyukluk, bugun)
    if not sira:
        print(f"Valör: {len(acik)} açık + {len(kapali)} kapalı fonun bilgisi güncel, TEFAS'a sorulmadı.")
        return

    hata = basarili = 0
    for i, kod in enumerate(sira):
        if i:
            time.sleep(BEKLEME_SN)
        try:
            p = fon_sor(kod)
        except Exception as e:
            hata += 1
            print(f"  {kod}: {type(e).__name__}: {str(e)[:120]}")
            if hata >= EN_FAZLA_HATA:
                print(f"::warning title=Valör bilgisi::TEFAS üst üste {hata} kez yanıt vermedi, kalanlar sonraki çalıştırmaya bırakıldı.")
                break
            continue
        hata = 0
        basarili += 1
        if p is None:   # boş yanıt: eski değer korunur, fon sıranın sonuna geçer
            fonlar[kod] = {"alis": None, "satis": None, "bas": None, "son": None, **fonlar.get(kod, {}), "tarih": bugun}
            continue
        fonlar[kod] = {"alis": p.get("fonGeriAlisValor"), "satis": p.get("fonSatisValor"),
                       "bas": p.get("basIsSaat"), "son": p.get("sonIsSaat"), "tarih": bugun}

    if basarili:
        yaz(fonlar)
    print(f"Valör: bu çalıştırmada {basarili}/{len(sira)} fon soruldu, hazır: açık {sum(k in fonlar for k in acik)}/{len(acik)}, "
          f"kapalı {sum(k in fonlar for k in kapali)}/{len(kapali)}")


if __name__ == "__main__":
    main()
