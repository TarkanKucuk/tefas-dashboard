"""Tasfiyesine karar verilen yatırım fonları ("Tasfiyede" / "Tasfiye edildi" etiketi).

Liste tasfiye.csv dosyasındadır, elle güncellenir. Kullanıcı kararı (2 Ocak 2027): SPK'nın 17 Eylül 2026'da tasfiyesine
karar verdiği 131 fon (Bülten 2026/61) ve sonradan tasfiyeye alınanlar. Dayanak SPK bülteni ya da KAP tasfiye duyurusudur;
fiyatın kesilmesi ya da TEFAS'a kapalılık yetmez.
- Bülten 2026/61'de 56 ve 57. sıradaki fonların TEFAS verisi sitede yok; 59. sıradaki KSA'nın TEFAS adında "(TL)" eki var.
- Durum "bitti": fon ayrıca KAP'ın "Tasfiye Edilmiş Fonlar" listesinde. O liste tek başına yetmez, birleşen fonlar da orada (ör. GO3).
"""

import csv
import os

YOL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tasfiye.csv")


def tasfiye_listesi():
    """{fon kodu: {"tarih", "kaynak", "etiket"}}; dosya okunamazsa boş döner, sayfa üretimi durmaz."""
    try:
        with open(YOL, encoding="utf-8") as f:
            return {r["Kod"]: {"tarih": r["Tarih"], "kaynak": r["Kaynak"],
                               "etiket": "Tasfiye edildi" if r["Durum"] == "bitti" else "Tasfiyede"}
                    for r in csv.DictReader(f)}
    except Exception as e:
        print(f"::warning title=Tasfiye listesi okunamadı::{str(e)[:300]}")
        return {}
