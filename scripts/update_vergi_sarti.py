"""Yeni ya da unvanı değişen yatırım fonlarının KAP bilgi formunda (yoksa izahnamesinde)
"%51 hisse" şartını arar.

Şartı yazan fonlarda kartta "1 yıldan fazla tutulursa %0" görünür (kural: kap_bilgi_formu.py).
  vergi_sarti.json            elle doğrulanmış başlangıç listesi (main dalında)
  docs/data/vergi_sarti.json  robotun okuduğu yeni/unvanı değişen fonlar (yayin dalında saklanır)
Kayıt: {"KOD": {"unvan": "...", "sart": true | false | null, "belge": "...", "tarih": "2026-12-26"}}
  sart null: belge okunmadı (başlangıçta portföyüne bakılarak elenenler) ya da metni okunamadı (uyarı verilir).
Yeni fon yoksa KAP'a hiç istek atılmaz. Okunamayan fon sonraki çalıştırmada yeniden denenir.
"""
import json
import os
import re
import time
from datetime import datetime, timedelta, timezone

import pandas as pd

import kap_bilgi_formu as kap

BASLANGIC = "vergi_sarti.json"
CIKTI = "docs/data/vergi_sarti.json"
EN_FAZLA = 8        # bir çalıştırmada okunacak fon


def _oku(yol):
    try:
        with open(yol, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def kayitlar():
    """Başlangıç listesi + robotun okudukları (robotun kaydı daha yenidir)."""
    return {**_oku(BASLANGIC), **_oku(CIKTI)}


def sade(unvan):
    return re.sub(r"[\W_]+", "", str(unvan)).upper()


def sartli_fonlar():
    """Bilgi formunda %51 hisse şartı yazan fonların kodları."""
    return {k for k, v in kayitlar().items() if v.get("sart")}


def hisse_yogun_mu(unvan):
    return bool(re.search(r"YO[ĞG]UN|HSYF", str(unvan)))


def main():
    acik = pd.read_parquet("tefas_acik_fonlar.parquet").set_index("Fon Kodu")["Fon Unvanı"]
    eski = kayitlar()
    # Hisse senedi yoğun fonlarda stopaj zaten %0: formlarını okumaya gerek yok
    okunacak = [k for k, u in acik.items() if not hisse_yogun_mu(u) and sade(eski.get(k, {}).get("unvan", "")) != sade(u)]
    if not okunacak:
        print("Vergi şartı: yeni ya da unvanı değişen fon yok, KAP'a istek atılmadı.")
        return
    print(f"Vergi şartı: {len(okunacak)} yeni/unvanı değişen fon: {', '.join(okunacak[:30])}")
    bugun = (datetime.now(timezone.utc) + timedelta(hours=3)).strftime("%Y-%m-%d")
    adresler = kap.adresleri_getir()
    yeni = _oku(CIKTI)
    for kod in okunacak[:EN_FAZLA]:
        if kod not in adresler:
            print(f"  {kod}: KAP listesinde yok, sonra yeniden denenecek")
            continue
        time.sleep(kap.BEKLEME_SN)
        try:
            b = kap.sarti_ara(adresler[kod])
        except Exception as e:
            print(f"::warning title=KAP belgesi okunamadı::{kod}: {type(e).__name__} {str(e)[:150]}")
            continue
        if b["sart"] is None:
            print(f"::warning title=%51 şartı elle bakılmalı::{kod} {acik[kod]}: {'; '.join(b['notlar'])[:300]}")
        else:
            print(f"  {kod}: " + (f"ŞART VAR: {b['cumle'][:200]}" if b["sart"] else "şart yok"))
        yeni[kod] = {"unvan": acik[kod], "sart": b["sart"], "belge": b["belge"], "tarih": bugun}
    os.makedirs(os.path.dirname(CIKTI), exist_ok=True)
    with open(CIKTI + ".tmp", "w", encoding="utf-8") as f:
        json.dump(dict(sorted(yeni.items())), f, ensure_ascii=False, indent=1)
    os.replace(CIKTI + ".tmp", CIKTI)


if __name__ == "__main__":
    main()
