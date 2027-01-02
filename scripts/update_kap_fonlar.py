"""Yatırım fonlarının KAP'taki numaralarını toplar (fon kartındaki "Portföy Dağılım Raporları" bağlantısı için).

Çıktı: docs/data/kap_fonlar.json  (fon kartı bu dosyayı okur; robot "yayin" dalında saklar)
  {"tarih": "2026-12-16", "fonlar": {"BGP": "4028328c6cd92f59016d48acaafa5e75"}}

KAP'ın yatırım fonları listesi tüm numaraları tek sayfada verir; haftada bir kez yalnızca o sayfa okunur
(KAP sık istekte bağlantıyı kesiyor). Raporların kendisi alınmaz, kart yalnızca KAP'a bağlantı verir.
Hata olursa eldeki liste korunur, sonraki çalıştırmada yeniden denenir.
"""
import json
import os
import re
from datetime import datetime, timedelta, timezone

import pandas as pd
import requests

CIKTI = "docs/data/kap_fonlar.json"
GECMIS_PATH = "tefas_gecmis_veri.parquet"
URL = "https://www.kap.org.tr/tr/YatirimFonlari/YF"
YENILEME_GUN = 7
EN_AZ_ORAN = 0.8     # fonlarımızın bu kadarı bulunamazsa sayfa değişmiş/eksik gelmiş demektir


def oku():
    try:
        with open(CIKTI, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def numaralari_ayikla(html):
    """Sayfaya gömülü listeden {fon kodu: KAP numarası}."""
    return dict(re.findall(r'"fundCode":"([A-Z0-9]+)","fundOid":"(\w+)"', html.replace('\\"', '"')))


def main():
    bugun = (datetime.now(timezone.utc) + timedelta(hours=3)).strftime("%Y-%m-%d")
    eski = oku()
    sinir = (datetime.strptime(bugun, "%Y-%m-%d") - timedelta(days=YENILEME_GUN)).strftime("%Y-%m-%d")
    if eski.get("tarih", "") > sinir:
        print(f"KAP fon listesi güncel ({eski['tarih']}), istek atılmadı.")
        return
    kodlar = set(pd.read_parquet(GECMIS_PATH, columns=["Fon Kodu"])["Fon Kodu"].unique())
    r = requests.get(URL, timeout=90)
    r.raise_for_status()
    r.encoding = "utf-8"
    bulunan = {k: v for k, v in numaralari_ayikla(r.text).items() if k in kodlar}
    if len(bulunan) < EN_AZ_ORAN * len(kodlar):
        raise SystemExit(f"KAP listesi beklenenden eksik ({len(bulunan)}/{len(kodlar)}); eldeki liste korunuyor.")
    fonlar = {**eski.get("fonlar", {}), **bulunan}
    os.makedirs(os.path.dirname(CIKTI), exist_ok=True)
    with open(CIKTI + ".tmp", "w", encoding="utf-8") as f:
        json.dump({"tarih": bugun, "fonlar": dict(sorted(fonlar.items()))}, f, separators=(",", ":"))
    os.replace(CIKTI + ".tmp", CIKTI)
    print(f"KAP numarası: {len(bulunan)}/{len(kodlar)} yatırım fonu; "
          f"yeni: {len(set(bulunan) - set(eski.get('fonlar', {})))}")


if __name__ == "__main__":
    main()
