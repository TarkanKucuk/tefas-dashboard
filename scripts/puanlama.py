"""Fonlarca Skoru hesabı (2. yöntem) — yatırım fonları ve emeklilik fonları için ORTAK.

Her fon yalnızca kendi grubundaki fonlarla kıyaslanır: her ölçütte grup içi yüzdelik (0-100)
alınır, AGIRLIKLAR ile ortalanır. Yatırım fonlarında grup = Alt Kategori, emeklilikte emk_gruplari().

Ölçütler:
  RiskGetiri1Y / RiskGetiri3Y  Riske göre düzeltilmiş getiri (Morningstar MRAR yaklaşımı, gamma=2):
                    aylık getirilerin TLREF üstü kısmı; kötü aylar iyi aylardan daha ağır tartılır.
  Istikrar          Tamamlanmış son 36 takvim ayının kaçında grubunun ortancasını geçtiği
                    (takvim ayı: her gün kayan aylar bu ölçütü gereksiz yere oynatıyordu).
  Getiri6A          Son 6 ayın getirisi.
  Dusus             Son 12 aydaki en büyük düşüş (zirveden dibe).
  Ucret             Yıllık yönetim ücreti / fon işletim gideri (düşük olan iyi).

12 aylık geçmişi olmayan fon puanlanmaz ve diğerlerinin yüzdeliğini de etkilemez.
36 ayı dolmamış fonda (ya da ücreti bilinmeyende) eksik ölçütün ağırlığı diğerlerine dağıtılır.
Sharpe ve oynaklık puana GİRMEZ: getirisi TLREF'in altında kalan fonlarda Sharpe ters çalışır
(çok dalgalanan fon daha iyi görünür). Kartta yalnızca bilgi olarak gösterilirler.
"""
import numpy as np
import pandas as pd

SURUM = 2  # Hesap değişince artırılır: skor geçmişi arşivi yeni yöntemle baştan hesaplanır.

AGIRLIKLAR = {
    "RiskGetiri1Y": 0.35,
    "RiskGetiri3Y": 0.10,
    "Istikrar": 0.20,
    "Getiri6A": 0.20,
    "Dusus": 0.10,
    "Ucret": 0.05,
}
EN_AZ_AY = 12
GAMMA = 2
# Bu kadar gündür fiyatı gelmeyen fon puanlanmaz
EN_ESKI_FIYAT_GUN = 30


def bolunme_duzelt(df):
    """Pay bölünmesi/birleşmesinden önceki fiyat ve pay sayılarını bugünkü paya göre ölçekler (son fiyat değişmez).
    Yalnızca fiyatın ±%40'tan fazla oynadığı ve pay sayısının bunu ters yönde karşıladığı günler bölünme sayılır;
    pay sayısı değişmeden yaşanan çöküşler gerçek kayıptır, onlara dokunulmaz. Toplam değer en fazla %20 oynamış olmalı (_temiz_getiri'den sıkı)."""
    df = df.sort_values(["Fon Kodu", "Tarih"]).copy()
    grup = df["Fon Kodu"]
    fiyat_orani = df["Fiyat"] / df.groupby(grup)["Fiyat"].shift()
    pay = df.groupby(grup)["Tedavüldeki Pay Sayısı"].ffill()
    onceki = pay.groupby(grup).shift()
    pay_orani = (pay / onceki).where(onceki > 0)
    bolunme = ((fiyat_orani - 1).abs() > 0.4) & ((pay_orani - 1).abs() > 0.4) & ((fiyat_orani * pay_orani - 1).abs() < 0.2)
    if not bolunme.any():
        return df
    # Her satırın katsayısı: o tarihten SONRAKİ bölünmelerin fiyat oranlarının çarpımı
    oran = fiyat_orani.where(bolunme, 1.0)
    toplam = oran.groupby(grup).cumprod()
    kat = toplam.groupby(grup).transform("last") / toplam
    df["Fiyat"] = df["Fiyat"] * kat
    df["Tedavüldeki Pay Sayısı"] = df["Tedavüldeki Pay Sayısı"] / kat
    print(f"[bölünme] {int(bolunme.sum())} pay bölünmesi düzeltildi: {', '.join(sorted(grup[bolunme].unique()))}")
    return df


class FiyatVerisi:
    """Fiyatlardan, pay bölünmesi ve kayıt hatalarından arındırılmış günlük getiri endeksi."""

    def __init__(self, df, bench_df=None, kodlar=None):
        if kodlar is not None:
            df = df[df["Fon Kodu"].isin(kodlar)]
        df = df[df["Fiyat"] > 0]
        ham = df.pivot_table(index="Tarih", columns="Fon Kodu", values="Fiyat", aggfunc="last").sort_index()
        pay = df.pivot_table(index="Tarih", columns="Fon Kodu", values="Tedavüldeki Pay Sayısı",
                             aggfunc="last").reindex(index=ham.index, columns=ham.columns).ffill()
        fiyat = ham.ffill()
        self.gunler = ham.index
        self.ilk = ham.apply(lambda s: s.first_valid_index())
        # Her gün için fonun o güne kadarki son fiyat tarihi
        gun_no = pd.DataFrame(np.where(ham.notna(), np.arange(len(ham))[:, None], np.nan),
                              index=ham.index, columns=ham.columns).ffill()
        self._son_fiyat_no = gun_no
        self.getiri = _temiz_getiri(fiyat, pay)
        self.endeks = (1 + self.getiri.fillna(0)).cumprod().where(fiyat.notna())
        self.tlref = None
        if bench_df is not None and "TLREF_Endeks" in bench_df.columns:
            t = bench_df.set_index("Tarih")["TLREF_Endeks"].dropna().sort_index()
            if len(t):
                self.tlref = t.reindex(self.gunler.union(t.index)).ffill().reindex(self.gunler)

    def sira(self, tarih):
        """O tarihteki ya da önceki en yakın işlem gününün sıra numarası (-1: veri yok)."""
        return int(self.gunler.searchsorted(tarih, side="right")) - 1

    def aylik(self, i, ay, takvim=False):
        """i. günden geriye doğru `ay` adet aylık getiri ve aynı aylardaki TLREF getirisi.
        takvim=True: yalnızca tamamlanmış takvim ayları."""
        gun = self.gunler[i]
        if takvim:
            son_ay = gun.replace(day=1) - pd.Timedelta(days=1)
            yerler = [self.sira(son_ay - pd.offsets.MonthEnd(m)) for m in range(ay, -1, -1)]
        else:
            yerler = [self.sira(gun - pd.DateOffset(months=m)) for m in range(ay, -1, -1)]
        yerler = [y for y in yerler if y >= 0]
        q = self.endeks.iloc[yerler].pct_change(fill_method=None).iloc[1:]
        t = None if self.tlref is None else self.tlref.iloc[yerler].pct_change(fill_method=None).iloc[1:]
        return q, t


def _temiz_getiri(fiyat, pay):
    """Günlük getiri. ±%40'ı aşan hareket; pay bölünmesiyse ya da 10 iş günü içinde geri dönen
    kayıt hatasıysa sıfır sayılır. Diğerleri gerçek kayıp/kazançtır, korunur."""
    r = fiyat.pct_change(fill_method=None)
    for c in r.columns[(r.abs() > 0.4).any()]:
        s, y = fiyat[c], pay[c]
        for i in np.where(r[c].abs() > 0.4)[0]:
            bolunme = False
            if y.iloc[i - 1] > 0 and pd.notna(y.iloc[i]):
                pay_orani = y.iloc[i] / y.iloc[i - 1]
                bolunme = abs(s.iloc[i] / s.iloc[i - 1] * pay_orani - 1) < 0.4 and abs(pay_orani - 1) > 0.4
            geri_dondu = ((s.iloc[i + 1:i + 11] / s.iloc[i - 1] - 1).abs() < 0.25).any()
            duzelme = ((s.iloc[max(0, i - 11):i - 1] / s.iloc[i] - 1).abs() < 0.25).any()
            if bolunme or geri_dondu or duzelme:
                r.iat[i, r.columns.get_loc(c)] = 0.0
    return r


def _riske_gore_getiri(q, t, ay):
    """Yıllık, TLREF üstü, riske göre düzeltilmiş getiri (kesir). Ay sayısı eksikse boş."""
    fazla = 1 + q
    if t is not None and t.notna().all():
        fazla = fazla.div(1 + t, axis=0)
    return ((fazla ** -GAMMA).mean() ** (-12 / GAMMA) - 1).where(q.notna().sum() >= ay)


def yuzdelik(deger, grup, buyuk_iyi=True):
    """Grup içi yüzdelik (0-100). Grupta tek fon varsa 50."""
    g = deger.groupby(grup)
    p = g.rank(pct=True, ascending=buyuk_iyi) * 100
    return p.where(g.transform("count") >= 2, 50.0).where(deger.notna())


def puanla(veri, grup, ucret=None, tarih=None):
    """`grup`: fon kodu -> grup adı (puanlanacak fonlar). `tarih` verilirse o güne göre hesaplar.

    Dönüş (satır = fon kodu): Grup, Durum ('puanli' / 'yeni' / 'veri_yok'), ölçütlerin ham değeri
    (Deger_*), yüzdeliği (Skor_*), TEFAS_Skoru, Kategori_Sırası, Grup_Fon_Sayısı ve yalnızca
    bilgi için Sharpe_1Y / StdDev_1Y_%."""
    i = len(veri.gunler) - 1 if tarih is None else veri.sira(tarih)
    grup = grup[grup.notna()]
    grup = grup[~grup.index.duplicated()]
    res = pd.DataFrame({"Grup": grup})
    res.index.name = "Fon Kodu"
    kolonlar = [f"{o}_{k}" for k in AGIRLIKLAR for o in ("Deger", "Skor")] + ["Sharpe_1Y", "StdDev_1Y_%"]
    for k in kolonlar + ["TEFAS_Skoru", "Kategori_Sırası", "Grup_Fon_Sayısı"]:
        res[k] = np.nan
    res["Durum"] = "veri_yok"
    if i < 0:
        return res

    bugun = veri.gunler[i]
    son_no = veri._son_fiyat_no.iloc[i].reindex(res.index)
    en_eski = veri.sira(bugun - pd.Timedelta(days=EN_ESKI_FIYAT_GUN))
    guncel = res.index[son_no.notna() & (son_no > en_eski)]
    if not len(guncel):
        return res
    res.loc[guncel, "Durum"] = "yeni"

    q1, t1 = veri.aylik(i, 12)
    uygun = guncel[(q1[guncel].notna().sum() >= EN_AZ_AY).values]
    if not len(uygun):
        return res
    g = res.loc[uygun, "Grup"]
    q1 = q1[uygun]
    q3, t3 = veri.aylik(i, 36)
    q3 = q3[uygun]

    d = {}
    d["RiskGetiri1Y"] = _riske_gore_getiri(q1, t1, 12) * 100
    d["RiskGetiri3Y"] = _riske_gore_getiri(q3, t3, 36) * 100
    qt = veri.aylik(i, 36, takvim=True)[0][uygun]
    ortanca = qt.T.groupby(g).transform("median").T
    d["Istikrar"] = (qt > ortanca).astype(float).where(qt.notna()).mean() * 100
    alti_ay = veri.sira(bugun - pd.DateOffset(months=6))
    d["Getiri6A"] = (veri.endeks.iloc[i][uygun] / veri.endeks.iloc[alti_ay][uygun] - 1) * 100
    bir_yil = veri.sira(bugun - pd.DateOffset(months=12))
    pencere = veri.endeks.iloc[bir_yil:i + 1][uygun]
    d["Dusus"] = (pencere / pencere.cummax() - 1).min() * 100
    d["Ucret"] = (pd.Series(np.nan, index=uygun) if ucret is None
                  else pd.to_numeric(ucret[~ucret.index.duplicated()].reindex(uygun), errors="coerce"))

    skor = pd.DataFrame({k: yuzdelik(d[k], g, buyuk_iyi=(k != "Ucret")) for k in AGIRLIKLAR})
    w = pd.Series(AGIRLIKLAR)
    puan = ((skor * w).sum(axis=1) / (skor.notna() * w).sum(axis=1)).round(2)
    for k in AGIRLIKLAR:
        res.loc[uygun, f"Deger_{k}"] = d[k]
        res.loc[uygun, f"Skor_{k}"] = skor[k]
    res.loc[uygun, "TEFAS_Skoru"] = puan
    res.loc[uygun, "Durum"] = "puanli"
    res.loc[uygun, "Kategori_Sırası"] = puan.groupby(g).rank(ascending=False, method="min")
    res.loc[uygun, "Grup_Fon_Sayısı"] = g.groupby(g).transform("size")

    # Bilgi amaçlı (puana girmez)
    gunluk = veri.getiri.iloc[bir_yil + 1:i + 1][uygun]
    oynaklik = gunluk.std() * np.sqrt(252)
    res.loc[uygun, "StdDev_1Y_%"] = oynaklik * 100
    if veri.tlref is not None and pd.notna(veri.tlref.iloc[bir_yil]):
        risksiz = veri.tlref.iloc[i] / veri.tlref.iloc[bir_yil] - 1
        res.loc[uygun, "Sharpe_1Y"] = (((1 + gunluk.mean()) ** 252 - 1 - risksiz) / oynaklik).where(oynaklik > 0)
    return res


# ---------------------------------------------------------------------------
# Emeklilik fonları: karşılaştırma grupları
# ---------------------------------------------------------------------------
_EMK_BIRLESIK = {
    "Altın Fonu": "Altın ve Kıymetli Maden",
    "Altın Katılım Fonu": "Altın ve Kıymetli Maden",
    "Kıymetli Madenler": "Altın ve Kıymetli Maden",
    "Borçlanma Araçları Fonu": "Borçlanma Araçları (TL)",
    "Kamu Borçlanma Araçları Fonu": "Borçlanma Araçları (TL)",
    "Özel Sektör Borçlanma Araçları Fonu": "Borçlanma Araçları (TL)",
    "Hisse Senedi Fonu": "Hisse Senedi",
    "Katılım Hisse Senedi Fonu": "Hisse Senedi",
    "Endeks Fon": "Hisse Senedi",
    "Kira Sertifikasi Katılım Fonu": "Kira Sertifikası",
    "Para Piyasası Fonu": "Para Piyasası",
    "Fon Sepeti Fonu": "Fon Sepeti",
    "Karma Fon": "Karma",
}
EMK_EN_AZ_GRUP = 6  # EGM de karşılaştırma grubu için en az 6 fon arıyor


def _emk_grubu(tur, ad, cesit):
    ad = ad.upper()
    if "Değişken" in tur:
        oks = str(cesit).startswith("Zorunlu")
        if "TEMKİNLİ" in ad or "MUHAFAZAKAR" in ad:
            g = "Temkinli"
        elif "DENGELİ" in ad:
            g = "Dengeli"
        elif oks and "AGRESİF" in ad:
            g = "Agresif"
        elif any(s in ad for s in ("ATAK", "DİNAMİK", "BÜYÜME", "AGRESİF")):
            g = "Atak/Dinamik"
        else:
            g = "Diğer"
        return ("OKS " if oks else "") + "Değişken – " + g
    if tur.startswith("Dış Borçlanma") or tur.startswith("Kamu Yabancı Para"):
        return "Döviz Borçlanma"
    return _EMK_BIRLESIK.get(tur, tur)


def emk_gruplari(bilgi):
    """emk_bilgileri tablosu -> fon kodu: karşılaştırma grubu. 6 fondan küçük gruplar boş kalır."""
    g = pd.Series([_emk_grubu(t, a, c) for t, a, c in
                   zip(bilgi["Fon Türü"], bilgi["Fon Adı"], bilgi["Fon Çeşidi"])],
                  index=bilgi["Fon Kodu"].values)
    return g.where(g.map(g.value_counts()) >= EMK_EN_AZ_GRUP)


# ---------------------------------------------------------------------------
# Dosyalardan hazır hesap (sayfalar, kartlar ve skor geçmişi aynı girdiyi kullanır)
# ---------------------------------------------------------------------------
def _oku(yol):
    d = pd.read_parquet(yol)
    d["Tarih"] = pd.to_datetime(d["Tarih"]).dt.normalize()
    return d


def yatirim_girdileri(df=None, bench_df=None, acik_kodlar=None):
    """(FiyatVerisi, grup, ücret) — yalnızca TEFAS'a açık ve kategorisi belli yatırım fonları."""
    df = _oku("tefas_gecmis_veri.parquet") if df is None else df
    bench_df = _oku("benchmarklar.parquet") if bench_df is None else bench_df
    grup = (pd.read_excel("fon_kategori_eslestirme.xlsx").drop_duplicates("Fon Kodu")
            .set_index("Fon Kodu")["Alt Kategori"].dropna())
    if acik_kodlar is not None:
        grup = grup[grup.index.isin(acik_kodlar)]
    try:
        ucret = pd.read_parquet("fon_bilgileri.parquet").set_index("Fon Kodu")["Uygulanan_Yonetim_Ucreti_%"]
    except (OSError, KeyError) as e:
        print(f"::warning title=Yönetim ücretleri okunamadı, puana katılmıyor::{str(e)[:200]}")
        ucret = None
    grup = grup[grup.index.isin(df["Fon Kodu"].unique())]
    return FiyatVerisi(df, bench_df, set(grup.index)), grup, ucret


def emeklilik_girdileri(df=None, bench_df=None):
    """(FiyatVerisi, grup, ücret) — BEFAS'ta işlem görmeyenler dahil bütün emeklilik fonları."""
    df = _oku("emk_gecmis.parquet") if df is None else df
    bench_df = _oku("benchmarklar.parquet") if bench_df is None else bench_df
    bilgi = pd.read_parquet("emk_bilgileri.parquet").drop_duplicates("Fon Kodu")
    bilgi = bilgi[bilgi["Fon Kodu"].isin(df["Fon Kodu"].unique())]
    grup = emk_gruplari(bilgi).dropna()
    ucret = bilgi.set_index("Fon Kodu")["Fon İşletim Gideri"]
    return FiyatVerisi(df, bench_df, set(grup.index)), grup, ucret


def kart_skoru(satir):
    """Fon kartı JSON'undaki "fonlarca_skoru" alanı (satir: puanla() çıktısının bir satırı ya da None)."""
    if satir is None or satir["Durum"] == "veri_yok":
        return None

    def s(v, hane=1):
        return None if pd.isna(v) else round(float(v), hane)

    def tam(v):
        return None if pd.isna(v) else int(v)

    return {
        "grup": satir["Grup"],
        "durum": satir["Durum"],
        "kategori_skoru": s(satir["TEFAS_Skoru"]),
        "kategori_sirasi": tam(satir["Kategori_Sırası"]),
        "kategori_fon_sayisi": tam(satir["Grup_Fon_Sayısı"]),
        "alt_skorlar": {k: s(satir[f"Skor_{k}"]) for k in AGIRLIKLAR},
        "degerler": {k: s(satir[f"Deger_{k}"], 2) for k in AGIRLIKLAR},
        "agirliklar": {k: round(v * 100) for k, v in AGIRLIKLAR.items()},
        "bilgi": {"Sharpe": s(satir["Sharpe_1Y"], 2), "Oynaklik": s(satir["StdDev_1Y_%"], 2)},
    }
