"""Piyasa Görünümü sayfasının hesaplamaları: şemsiye fon türü / alt kategori bazında
para akışı (TL ve USD) ve fiyat hareketi (TL ve USD), takvim bazlı günlük/haftalık/aylık.

Bu modül SADECE hesaplama yapar (HTML üretmez, score_funds.py'yi import etmez). Girdisi
tefas_gecmis_veri.parquet'ten gelen DataFrame, eşleştirme tablosu, USD kuru serisi ve (opsiyonel)
TEFAS'ta işlem gören fon kodları kümesidir.

Yöntem
------
* Para akışı (fon, gün) = (Tedavüldeki pay sayısı[t] - pay sayısı[t-1]) x Fiyat[t].
  Toplam değerdeki (Fon Toplam Değer) değişim değil, pay sayısı değişimi kullanılır; çünkü
  toplam değer fiyat artışını da içerir, pay sayısı saf giriş/çıkışı verir. Bu bir TAHMİNDİR
  (TEFAS'ın resmi net akış verisi değildir). USD akışı = TL akışı / o günün USD kuru.
* Fiyat hareketi = dönem başı referans fiyatından son fiyata değişim. Grup getirisi, fonların
  dönem başı toplam değerine göre AĞIRLIKLI ortalamadır; medyan da ayrıca verilir.
  USD getirisi = (1 + TL getiri) x (USD_başlangıç / USD_son) - 1.
* Dönemler takvime göre: gün, bu hafta, geçen hafta, bu ay, geçen ay.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

SERI_GUN = 60            # günlük akış grafiğinde gösterilecek işlem günü sayısı
GERI_BAKIS_GUN = 110     # hesap için kullanılacak takvim günü (geçen ay + seri için yeterli)
MAKS_BOSLUK_GUN = 10     # bir fonun iki gözlemi arasında en fazla bu kadar gün olabilir
REF_FIYAT_TOLERANS = 6   # referans günü fonun verisinde yoksa en fazla kaç takvim günü geriye bakılır
MAKS_GETIRI = 5.0        # |dönem getirisi| bunu aşarsa (örn. %500) veri hatası sayılıp dışlanır
MIN_GETIRI = -0.95

DONEM_ETIKETLERI = {
    "gun": "Günlük",
    "hafta": "Bu hafta",
    "gecen_hafta": "Geçen hafta",
    "ay": "Bu ay",
    "gecen_ay": "Geçen ay",
}


def _islem_gunleri(h: pd.DataFrame) -> pd.DatetimeIndex:
    """Fon sayısı normalin yarısından az olan (eksik/yarım) günler işlem günü sayılmaz."""
    sayim = h.groupby("Tarih")["Fon Kodu"].nunique()
    esik = 0.6 * sayim.median()
    return pd.DatetimeIndex(sayim[sayim >= esik].index).sort_values()


def donemleri_belirle(gunler: pd.DatetimeIndex) -> dict:
    """Her dönem için (ref_tarih, bitis_tarih, akış günleri) döndürür.

    ref_tarih: dönemden ÖNCEKİ son işlem günü (fiyat başlangıcı). Akış günleri: (ref, bitis]."""
    son = gunler[-1]

    def bul(bas, bit):
        # bas..bit (dahil) aralığındaki işlem günleri; ref = bas'tan önceki son işlem günü
        ic = gunler[(gunler >= bas) & (gunler <= bit)]
        onceki = gunler[gunler < bas]
        if len(ic) == 0 or len(onceki) == 0:
            return None
        return {"ref": onceki[-1], "bitis": ic[-1], "gunler": list(ic)}

    hafta_bas = (son - pd.Timedelta(days=son.dayofweek)).normalize()
    gecen_hafta_bas = hafta_bas - pd.Timedelta(days=7)
    ay_bas = son.replace(day=1).normalize()
    gecen_ay_bas = (ay_bas - pd.Timedelta(days=1)).replace(day=1)

    donemler = {
        "gun": bul(son, son),
        "hafta": bul(hafta_bas, son),
        "gecen_hafta": bul(gecen_hafta_bas, hafta_bas - pd.Timedelta(days=1)),
        "ay": bul(ay_bas, son),
        "gecen_ay": bul(gecen_ay_bas, ay_bas - pd.Timedelta(days=1)),
    }
    return {k: v for k, v in donemler.items() if v is not None}


def _usd_serisi(usd: pd.Series | None, gunler: pd.DatetimeIndex):
    """İşlem günlerine hizalı USD kuru (boşluklar ileri doldurulur). (seri, son_gercek_tarih)."""
    if usd is None or usd.dropna().empty:
        return None, None
    usd = usd.dropna().sort_index()
    son_gercek = usd.index.max()
    s = usd.reindex(usd.index.union(gunler)).sort_index().ffill().bfill().reindex(gunler)
    return s, son_gercek


def hesapla(hist: pd.DataFrame, mapping: pd.DataFrame, usd: pd.Series | None = None,
            acik_kodlar: set | None = None, getiri_kolon: str | None = None,
            toplam_ad: str = "Tüm Fonlar", kapsam_kodlari: dict | None = None) -> dict:
    """Ana hesap. Dönüş: sayfaya gömülecek JSON'lanabilir sözlük.

    getiri_kolon: fiyat hareketi için Fiyat yerine kullanılacak kolon (BYF'de "Borsa Fiyatı").
    Para akışı her zaman Fiyat (birim pay değeri) ile hesaplanır.
    kapsam_kodlari: açık/tüm yerine kullanılacak kapsamlar, {ad: fon kodu kümesi}."""
    kolonlar = ["Fon Kodu", "Tarih", "Fiyat", "Tedavüldeki Pay Sayısı", "Fon Toplam Değer"]
    h = hist[kolonlar + ([getiri_kolon] if getiri_kolon else [])].copy()
    h["gfiyat"] = h[getiri_kolon] if getiri_kolon else h["Fiyat"]
    h.loc[~(h["gfiyat"] > 0), "gfiyat"] = np.nan
    h["Tarih"] = pd.to_datetime(h["Tarih"]).dt.normalize()
    son_tarih = h["Tarih"].max()
    h = h[h["Tarih"] >= son_tarih - pd.Timedelta(days=GERI_BAKIS_GUN)]
    h = h.rename(columns={"Tedavüldeki Pay Sayısı": "pay", "Fon Toplam Değer": "ftd"})

    gunler = _islem_gunleri(h)
    h = h[h["Tarih"].isin(gunler)]
    h = h[(h["Fiyat"] > 0) & (h["pay"] > 0) & (h["ftd"] > 0)]
    h = h.drop_duplicates(subset=["Fon Kodu", "Tarih"], keep="last").sort_values(["Fon Kodu", "Tarih"])

    usd_g, usd_son_gercek = _usd_serisi(usd, gunler)

    # --- fon bazında günlük akış ---
    g = h.groupby("Fon Kodu")
    h["pay0"] = g["pay"].shift()
    h["t0"] = g["Tarih"].shift()
    gecerli = h["pay0"].notna() & ((h["Tarih"] - h["t0"]).dt.days <= MAKS_BOSLUK_GUN)
    h["akis_tl"] = np.where(gecerli, (h["pay"] - h["pay0"]) * h["Fiyat"], np.nan)
    if usd_g is not None:
        h["akis_usd"] = h["akis_tl"] / h["Tarih"].map(usd_g)
    else:
        h["akis_usd"] = np.nan

    # --- gruplama bilgisi ---
    m = mapping[["Fon Kodu", "Şemsiye Fon Türü", "Alt Kategori"]].drop_duplicates("Fon Kodu")
    h = h.merge(m, on="Fon Kodu", how="inner")
    h["acik"] = h["Fon Kodu"].isin(acik_kodlar) if acik_kodlar is not None else True

    # --- fiyat / ftd pivotları (referans için) ---
    fiyat = h.pivot(index="Tarih", columns="Fon Kodu", values="gfiyat").reindex(gunler)
    ftd = h.pivot(index="Tarih", columns="Fon Kodu", values="ftd").reindex(gunler)
    # referans değerleri: gün sayısı toleransı kadar ileri doldur (satır sayısı olarak yaklaşık)
    fiyat_ref = fiyat.ffill(limit=REF_FIYAT_TOLERANS)
    ftd_ref = ftd.ffill(limit=REF_FIYAT_TOLERANS)

    donemler = donemleri_belirle(gunler)
    kapsamlar = {"acik": h["acik"], "tum": pd.Series(True, index=h.index)}
    if kapsam_kodlari is not None:
        kapsamlar = {ad: h["Fon Kodu"].isin(kodlar) for ad, kodlar in kapsam_kodlari.items()}
    kirilimlar = {"semsiye": "Şemsiye Fon Türü", "alt": "Alt Kategori"}

    sonuc = {"veri": {}, "seri": {}}
    for kap_ad, kap_maske in kapsamlar.items():
        sonuc["veri"][kap_ad] = {}
        sonuc["seri"][kap_ad] = {}
        hk = h[kap_maske]
        for kir_ad, kir_kol in kirilimlar.items():
            sonuc["veri"][kap_ad][kir_ad] = {}
            fon_grup = hk.drop_duplicates("Fon Kodu").set_index("Fon Kodu")[kir_kol]

            for d_ad, d in donemler.items():
                ref, bit = d["ref"], d["bitis"]
                akis_d = hk[hk["Tarih"].isin(d["gunler"])].groupby(kir_kol)[["akis_tl", "akis_usd"]].sum(min_count=1)

                p0 = fiyat_ref.loc[ref]
                p1 = fiyat.loc[bit]
                w = ftd_ref.loc[ref]
                ftd_son = ftd.loc[bit]
                df = pd.DataFrame({"p0": p0, "p1": p1, "w": w, "ftd_son": ftd_son})
                df = df[df.index.isin(fon_grup.index)]
                df["grup"] = fon_grup.reindex(df.index)
                df["ret"] = df["p1"] / df["p0"] - 1
                gecerli_ret = df["ret"].between(MIN_GETIRI, MAKS_GETIRI) & df["w"].notna() & (df["w"] > 0)
                dr = df[gecerli_ret]

                satirlar = []
                kur_ref = usd_g.loc[ref] if usd_g is not None else np.nan
                kur_bit = usd_g.loc[bit] if usd_g is not None else np.nan
                k = kur_ref / kur_bit if usd_g is not None else np.nan

                def satir(ad, dg, akis_tl, akis_usd):
                    if dg.empty:
                        r_tl = med_tl = np.nan
                    else:
                        r_tl = float(np.average(dg["ret"], weights=dg["w"]))
                        med_tl = float(dg["ret"].median())
                    ftd0 = float(dg["w"].sum()) if not dg.empty else np.nan
                    return {
                        "ad": ad,
                        "n": int(len(dg)),
                        "ftd": float(df.loc[df["grup"] == ad, "ftd_son"].sum()) if ad != toplam_ad else float(df["ftd_son"].sum()),
                        "akis_tl": _f(akis_tl), "akis_usd": _f(akis_usd),
                        "akis_oran": _f(akis_tl / ftd0 * 100) if ftd0 and not np.isnan(ftd0) and akis_tl is not None and not np.isnan(akis_tl) else None,
                        "getiri_tl": _f(r_tl * 100),
                        "getiri_usd": _f(((1 + r_tl) * k - 1) * 100) if not np.isnan(k) else None,
                        "medyan_tl": _f(med_tl * 100),
                        "medyan_usd": _f(((1 + med_tl) * k - 1) * 100) if not np.isnan(k) else None,
                    }

                for grup in sorted(set(fon_grup.dropna())):
                    dg = dr[dr["grup"] == grup]
                    a = akis_d.loc[grup] if grup in akis_d.index else None
                    satirlar.append(satir(grup, dg, a["akis_tl"] if a is not None else np.nan,
                                          a["akis_usd"] if a is not None else np.nan))
                toplam_tl = akis_d["akis_tl"].sum(min_count=1) if not akis_d.empty else np.nan
                toplam_usd = akis_d["akis_usd"].sum(min_count=1) if not akis_d.empty else np.nan
                satirlar.append(satir(toplam_ad, dr, toplam_tl, toplam_usd))
                sonuc["veri"][kap_ad][kir_ad][d_ad] = satirlar

            # günlük seri (son SERI_GUN işlem günü)
            seri_gunleri = gunler[-SERI_GUN:]
            pv_tl = hk[hk["Tarih"].isin(seri_gunleri)].pivot_table(
                index="Tarih", columns=kir_kol, values="akis_tl", aggfunc="sum").reindex(seri_gunleri)
            pv_usd = hk[hk["Tarih"].isin(seri_gunleri)].pivot_table(
                index="Tarih", columns=kir_kol, values="akis_usd", aggfunc="sum").reindex(seri_gunleri)
            sonuc["seri"][kap_ad][kir_ad] = {
                "tarihler": [t.strftime("%Y-%m-%d") for t in seri_gunleri],
                "gruplar": {
                    c: {"tl": [_f(x) for x in pv_tl[c].tolist()],
                        "usd": [_f(x) for x in pv_usd[c].tolist()] if c in pv_usd else []}
                    for c in pv_tl.columns
                },
            }

    sonuc["meta"] = {
        "son_tarih": son_tarih.strftime("%Y-%m-%d"),
        "usd_son_tarih": usd_son_gercek.strftime("%Y-%m-%d") if usd_son_gercek is not None else None,
        "usd_var": usd_g is not None,
        "donemler": {
            k: {"etiket": DONEM_ETIKETLERI[k], "ref": d["ref"].strftime("%Y-%m-%d"),
                "bitis": d["bitis"].strftime("%Y-%m-%d"), "gun_sayisi": len(d["gunler"])}
            for k, d in donemler.items()
        },
        "acik_filtre_var": acik_kodlar is not None,
        "toplam_ad": toplam_ad,
    }
    return sonuc


def hesapla_byf(byf_hist: pd.DataFrame, byf_bilgi: pd.DataFrame, usd: pd.Series | None = None) -> dict:
    """BYF'ler için aynı hesap. Gruplama TEFAS'ın BYF fon türüne göredir (şemsiye/alt kategori
    yerine ikisi de "Fon Türü"). Fiyat hareketi borsa fiyatından, para akışı pay sayısı değişimi x
    birim pay değerinden hesaplanır. BYF'ler yatırım fonu verisinde yer almadığı için çift sayım olmaz."""
    m = byf_bilgi[["Fon Kodu", "Fon Türü"]].dropna().drop_duplicates("Fon Kodu")
    m = m.assign(**{"Şemsiye Fon Türü": m["Fon Türü"], "Alt Kategori": m["Fon Türü"]})
    return hesapla(byf_hist, m, usd, acik_kodlar=set(m["Fon Kodu"]),
                   getiri_kolon="Borsa Fiyatı", toplam_ad="Tüm BYF'ler")


EMK_KAPSAMLARI = {"gonullu": "Gönüllü", "oks": "Zorunlu (OKS)", "katki": "Devlet Katkısı"}


def hesapla_emk(emk_hist: pd.DataFrame, emk_bilgi: pd.DataFrame, usd: pd.Series | None = None) -> dict:
    """Emeklilik fonları için aynı hesap: "semsiye" kırılımı Fon Çeşidi, "alt" kırılımı TEFAS fon türü.
    Kapsamlar: tüm fonlar ve her Fon Çeşidi ayrı ayrı. Yatırım fonlarına eklenmez."""
    m = emk_bilgi[["Fon Kodu", "Fon Çeşidi", "Fon Türü"]].dropna().drop_duplicates("Fon Kodu")
    m = m.rename(columns={"Fon Çeşidi": "Şemsiye Fon Türü", "Fon Türü": "Alt Kategori"})
    kapsamlar = {"tum": set(m["Fon Kodu"])}
    for anahtar, cesit in EMK_KAPSAMLARI.items():
        kapsamlar[anahtar] = set(m.loc[m["Şemsiye Fon Türü"] == cesit, "Fon Kodu"])
    return hesapla(emk_hist, m, usd, toplam_ad="Toplam", kapsam_kodlari=kapsamlar)


def _f(x):
    """JSON'a güvenli float (NaN/inf -> None)."""
    if x is None:
        return None
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return None if (np.isnan(x) or np.isinf(x)) else round(x, 4)
