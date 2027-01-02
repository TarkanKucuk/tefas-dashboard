"""Arkasında mevduat ya da katılım bankası olan portföy yönetim şirketleri (yalnızca yatırım fonları için).

Liste banka_kurucular.csv dosyasındadır, elle güncellenir. Kullanıcı kararı (30 Aralık 2026):
yatırım bankaları (Aktif, Nurol), ICBC ve V Portföy listede yok; Yapı Kredi unvanı değişince çıkarılacak.
"""

import csv
import os

YOL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "banka_kurucular.csv")


def _ad(s):
    s = str(s or "").replace("i", "İ").replace("ı", "I").upper()
    return s.split(" PORTFÖY")[0].strip()


def banka_kuruculari():
    """{kurucu: banka}; dosya okunamazsa boş döner, sayfa üretimi durmaz."""
    try:
        with open(YOL, encoding="utf-8") as f:
            return {_ad(r["Kurucu"]): r["Banka"] for r in csv.DictReader(f)}
    except Exception as e:
        print(f"::warning title=Banka listesi okunamadı::{str(e)[:300]}")
        return {}


def banka_bul(kurucu, liste):
    return liste.get(_ad(kurucu))
