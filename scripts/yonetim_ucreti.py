"""TEFAS'tan fon yönetim ücreti / gider oranı verisini çeker.

Bu dosya, `borsapy` paketinin `borsapy.fund.management_fees()` /
`borsapy._providers.tefas.TEFASProvider.get_management_fees()` fonksiyonlarının
aynı mantıkla yeniden yazılmış, bağımsız bir sürümüdür
(https://github.com/saidsurucu/borsapy, Apache-2.0 lisanslı).

NEDEN AYRI BİR DOSYA?
----------------------
`scripts/stopaj_tablosu.py` dosyasındaki açıklamayla aynı sebep: borsapy'nin
PyPI'daki 0.6.0'dan SONRAKİ hiçbir sürümü şu an pip ile kurulamıyor (kendi
bağımlılığı olan tradingview-screener>=3.0.0 artık PyPI'dan çözülemiyor).
GitHub Actions'ta fiilen kurulan sürüm olan 0.6.0'da ise `management_fees()`
fonksiyonu hiç yok.

NOT (2. bulgu): borsapy'nin PyPI'daki 0.7.5-0.11.0 sürümlerindeki ESKİ
`get_management_fees()` kodu, TEFAS'ın ESKİ (`/api/DB/BindComparisonManagementFees`)
uç noktasını kullanıyordu — bu da artık 404 dönüyor, çünkü TEFAS 2025'te API'sini
tamamen yeniledi (yeni taban: `/api/funds/...`, JSON gövdeli, camelCase alan
adlarıyla). Bunu borsapy'nin GitHub'daki (henüz PyPI'a yayınlanmamış) GÜNCEL
ana koduna bakarak doğruladım: orada endpoint `fonYonetimBazliBilgiGetir`
olarak düzeltilmiş. Bu dosya, o güncel/doğru mantığı kullanıyor.

Sadece `httpx` (zaten kurulu) + `pandas` kullanıyor, borsapy'nin ağır
bağımlılıklarına ihtiyaç duymuyor.
"""

from __future__ import annotations

import time

import httpx
import pandas as pd

BASE_URL = "https://www.tefas.gov.tr/api/funds"

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
}

COLUMNS = [
    "fund_code", "name", "fund_category", "founder_code",
    "applied_fee", "prospectus_fee", "max_expense_ratio", "annual_return",
]


def _parse_turkish_decimal(value) -> float | None:
    """Türkçe ondalık ayracını (virgül) noktaya çevirip float'a çevirir."""
    if value is None:
        return None
    value = str(value).strip()
    if not value:
        return None
    try:
        return float(value.replace(",", "."))
    except (ValueError, TypeError):
        return None


def fetch_management_fees(
    fund_type: str = "YAT",
    founder: str | None = None,
    timeout: float = 60.0,
    max_retries: int = 4,
) -> pd.DataFrame:
    """TEFAS'tan tüm fonların yönetim ücreti/gider oranı verisini çeker.

    Args:
        fund_type: "YAT" (Yatırım Fonları, varsayılan) veya "EMK" (Emeklilik Fonları).
        founder: Kurucu şirket kodu ile filtreleme (örn. "AKP"). None ise tümü.
        timeout: HTTP isteği zaman aşımı (saniye).
        max_retries: Geçici hatalarda (ör. 429) kaç kez tekrar denensin.

    Returns:
        Kolonlar: fund_code, name, fund_category, founder_code,
        applied_fee, prospectus_fee, max_expense_ratio, annual_return.
        İstek başarısız olursa veya veri boşsa, bu kolonlara sahip boş bir
        DataFrame döner (script'i çökertmemek için).
    """
    url = f"{BASE_URL}/fonYonetimBazliBilgiGetir"
    payload = {"fonTipi": fund_type, "dil": "TR"}
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": DEFAULT_HEADERS["User-Agent"],
    }

    result_list = None
    son_hata = None
    with httpx.Client(timeout=timeout, headers=DEFAULT_HEADERS, verify=False) as client:
        for deneme in range(max_retries):
            if deneme > 0:
                # TEFAS ardışık isteklerde yavaşlıyor / 429 veriyor: uzun bekle
                bekleme = 20.0 if son_hata in ("rate_limit", "zaman_asimi") else 2.0 * deneme
                print(f"  [yonetim_ucreti] {bekleme:.0f}sn bekleyip tekrar deneniyor "
                      f"({deneme + 1}/{max_retries})...")
                time.sleep(bekleme)

            try:
                response = client.post(url, json=payload, headers=headers)
            except httpx.TimeoutException as e:
                son_hata = "zaman_asimi"
                print(f"  [yonetim_ucreti] Zaman aşımı: {e!r}")
                continue
            except httpx.TransportError as e:
                son_hata = "baglanti"
                print(f"  [yonetim_ucreti] Bağlantı hatası: {e!r}")
                continue

            if response.status_code == 429:
                son_hata = "rate_limit"
                print("  [yonetim_ucreti] TEFAS rate limit (429).")
                continue
            if response.status_code >= 500:
                son_hata = "sunucu"
                print(f"  [yonetim_ucreti] TEFAS sunucu hatası (HTTP {response.status_code}).")
                continue

            try:
                response.raise_for_status()
                data = response.json()
            except Exception as e:
                son_hata = "gecersiz_yanit"
                print(f"  [yonetim_ucreti] Geçersiz yanıt: {e!r}")
                continue

            if isinstance(data, dict):
                err_msg = data.get("errorMessage")
                if err_msg:
                    print(f"  [yonetim_ucreti] TEFAS hata döndürdü: {err_msg}")
                    return pd.DataFrame(columns=COLUMNS)
                result_list = data.get("resultList")
            else:
                result_list = data
            break
        else:
            print(f"  [yonetim_ucreti] {max_retries} denemenin hepsi başarısız (son hata: {son_hata}).")
            return pd.DataFrame(columns=COLUMNS)

    if not result_list:
        return pd.DataFrame(columns=COLUMNS)

    rows = []
    for fund in result_list:
        if founder and fund.get("kurucuKod", "") != founder:
            continue
        rows.append({
            "fund_code": fund.get("fonKodu", ""),
            "name": fund.get("fonUnvan", ""),
            "fund_category": fund.get("fonTurAciklama", ""),
            "founder_code": fund.get("kurucuKod", ""),
            "applied_fee": _parse_turkish_decimal(fund.get("uygulananYu1Y")),
            "prospectus_fee": _parse_turkish_decimal(fund.get("fonIcTuzukYu1G")),
            "max_expense_ratio": _parse_turkish_decimal(fund.get("fonTopGiderKesoran")),
            "annual_return": _parse_turkish_decimal(fund.get("yillikGetiri")),
        })

    return pd.DataFrame(rows, columns=COLUMNS)
