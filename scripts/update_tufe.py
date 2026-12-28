"""Aylık enflasyonu (TÜFE) alır -> docs/data/tufe.json. Fon kartındaki "Reel" görünüm ve "yatırsaydım" satırı kullanır.

Kaynak: TCMB'nin herkese açık "Tüketici Fiyatları" sayfası (TÜİK verisi; ay başına yıllık ve aylık % değişim).
TÜİK bir ayın enflasyonunu ertesi ayın 3'ü civarında açıklar. Bu yüzden sayfa yalnızca beklenen ay
dosyada yoksa, günde bir kez okunur; diğer günlerde hiç istek atılmaz.
Dosya: {"son": "2026-11", "seri": [["2020-12", 100.0], ...]} -> seri, o ayın SONUNDAKİ fiyat düzeyi (2020 sonu = 100).
Sayfa okunamaz ya da sayılar birbirini tutmazsa eldeki dosyaya dokunulmaz.
"""
import json
import os
import re
import sys
from datetime import date

import requests

ADRES = ("https://www.tcmb.gov.tr/wps/wcm/connect/TR/TCMB+TR/Main+Menu/Istatistikler/"
         "Enflasyon+Verileri/Tuketici+Fiyatlari")
YOL = "docs/data/tufe.json"
ILK_AY = "2020-12"   # fon fiyatları 2021 başından itibaren var


def onceki_ay(ay):
    y, a = int(ay[:4]), int(ay[5:])
    return f"{y - 1}-12" if a == 1 else f"{y}-{a - 1:02d}"


def beklenen_ay(bugun):
    """Bugün açıklanmış olması gereken son ay (ayın 3'ünden önce bir ay geriden)."""
    ay = onceki_ay(f"{bugun:%Y-%m}")
    return ay if bugun.day >= 3 else onceki_ay(ay)


def tabloyu_oku(html):
    metin = re.sub(r"\s+", " ", re.sub(r"<[^>]*>", " ", html).replace("&nbsp;", " "))
    satirlar = re.findall(r"\b(\d{2})-(20\d{2}) (-?\d+(?:[.,]\d+)?) (-?\d+(?:[.,]\d+)?)", metin)
    return {f"{y}-{a}": (float(yil.replace(",", ".")), float(ay.replace(",", "."))) for a, y, yil, ay in satirlar}


def seriye_cevir(tablo):
    son = max(tablo)
    aylar = [son]
    while aylar[-1] != ILK_AY:
        aylar.append(onceki_ay(aylar[-1]))
    aylar.reverse()
    eksik = [a for a in aylar if a not in tablo]
    if eksik:
        raise ValueError(f"tabloda eksik ay var: {eksik[:5]}")
    duzey = {ILK_AY: 100.0}
    for a in aylar[1:]:
        duzey[a] = duzey[onceki_ay(a)] * (1 + tablo[a][1] / 100)
    # Denetim: 12 aylık değişimlerin çarpımı, tablodaki yıllık oranla uyuşmalı
    for a in aylar[12:]:
        yillik = (duzey[a] / duzey[f"{int(a[:4]) - 1}{a[4:]}"] - 1) * 100
        if abs(yillik - tablo[a][0]) > 0.3:
            raise ValueError(f"{a}: aylıklardan yıllık {yillik:.2f}, tabloda {tablo[a][0]:.2f}")
    return {"son": son, "seri": [[a, round(duzey[a], 4)] for a in aylar]}


def main():
    eski = {}
    if os.path.exists(YOL):
        with open(YOL, encoding="utf-8") as f:
            eski = json.load(f)
    beklenen = beklenen_ay(date.today())
    if eski.get("son", "") >= beklenen:
        print(f"Enflasyon güncel: {eski['son']}")
        return
    try:
        r = requests.get(ADRES, timeout=60)
        r.raise_for_status()
        yeni = seriye_cevir(tabloyu_oku(r.text))
    except Exception as e:
        print(f"Uyarı: enflasyon alınamadı, eldeki dosya ({eski.get('son', 'yok')}) kullanılacak: {e}")
        return
    if yeni["son"] <= eski.get("son", ""):
        print(f"{beklenen} enflasyonu henüz açıklanmamış; son ay {eski['son']}")
        return
    os.makedirs(os.path.dirname(YOL), exist_ok=True)
    with open(YOL, "w", encoding="utf-8") as f:
        json.dump(yeni, f)
    print(f"Enflasyon güncellendi: son ay {yeni['son']}, {len(yeni['seri'])} ay")


if __name__ == "__main__":
    sys.exit(main())
