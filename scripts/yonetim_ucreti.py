"""TEFAS'tan fon yönetim ücreti / gider oranı verisini çeker.

Bu dosya, `borsapy` paketinin `borsapy.fund.management_fees()` /
`borsapy._providers.tefas.TEFASProvider.get_management_fees()` fonksiyonlarının
aynı mantıkla yeniden yazılmış, bağımsız bir sürümüdür
(https://github.com/saidsurucu/borsapy, Apache-2.0 lisanslı).

NEDEN AYRI BİR DOSYA?
----------------------
`scripts/stopaj_tablosu.py` dosyasındaki açıklamayla aynı sebep: borsapy'nin
PyPI'daki 0.6.0'dan SONRAKİ hiçbir sürümü şu an pip ile kurulamıyor
(kendi bağımlılığı olan tradingview-screener>=3.0.0 artık PyPI'dan
çözülemiyor). GitHub Actions'ta fiilen kurulan sürüm olan 0.6.0'da ise
`management_fees()` fonksiyonu hiç yok (daha sonraki bir sürümde eklenmiş).
Bu yüzden script'teki `bp.management_fees()` çağrısı sessizce
"module 'borsapy' has no attribute 'management_fees'" hatasıyla
başarısız oluyor (try/except içinde olduğu için script çökmüyor ama
Yönetim ücreti sütunları hep boş kalıyor).

Bu fonksiyon TEFAS'ın "Fon Karşılaştırma" sayfasının kullandığı genel
(fon koduna özel olmayan, tüm fonları tek seferde döndüren)
BindComparisonManagementFees uç noktasına basit bir POST isteği atıyor.
Sadece `httpx` (zaten kurulu) + `pandas` kullanıyor, borsapy'nin ağır
bağımlılıklarına ihtiyaç duymuyor.
"""

from __future__ import annotations

import httpx
import pandas as pd

BASE_URL = "https://www.tefas.gov.tr/api/DB"

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
}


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
    timeout: float = 30.0,
) -> pd.DataFrame:
    """TEFAS'tan tüm fonların yönetim ücreti/gider oranı verisini çeker.

    Args:
        fund_type: "YAT" (Yatırım Fonları, varsayılan) veya "EMK" (Emeklilik Fonları).
        founder: Kurucu şirket kodu ile filtreleme (örn. "AKP"). None ise tümü.
        timeout: HTTP isteği zaman aşımı (saniye).

    Returns:
        Kolonlar: fund_code, name, fund_category, founder_code,
        applied_fee, prospectus_fee, max_expense_ratio, annual_return.
        İstek başarısız olursa veya veri boşsa, bu kolonlara sahip boş bir
        DataFrame döner (script'i çökertmemek için).
    """
    columns = [
        "fund_code", "name", "fund_category", "founder_code",
        "applied_fee", "prospectus_fee", "max_expense_ratio", "annual_return",
    ]

    url = f"{BASE_URL}/BindComparisonManagementFees"
    data = {
        "fontip": fund_type,
        "sfontur": "",
        "kurucukod": founder or "",
        "fongrup": "",
        "fonturkod": "",
        "fonunvantip": "",
        "islemdurum": "1",
    }
    headers = {
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "Origin": "https://www.tefas.gov.tr",
        "Referer": "https://www.tefas.gov.tr/FonKarsilastirma.aspx",
        "User-Agent": DEFAULT_HEADERS["User-Agent"],
        "X-Requested-With": "XMLHttpRequest",
    }

    try:
        with httpx.Client(timeout=timeout, headers=DEFAULT_HEADERS, verify=False) as client:
            response = client.post(url, data=data, headers=headers)
            response.raise_for_status()
            result = response.json()
    except Exception as e:
        print(f"  [yonetim_ucreti] TEFAS isteği başarısız: {e}")
        return pd.DataFrame(columns=columns)

    all_funds = result.get("data", []) if isinstance(result, dict) else result
    if not all_funds:
        return pd.DataFrame(columns=columns)

    rows = []
    for fund in all_funds:
        rows.append({
            "fund_code": fund.get("FONKODU", ""),
            "name": fund.get("FONUNVAN", ""),
            "fund_category": fund.get("FONTURACIKLAMA", ""),
            "founder_code": fund.get("KURUCUKODU", ""),
            "applied_fee": _parse_turkish_decimal(fund.get("UYGULANANYU1Y")),
            "prospectus_fee": _parse_turkish_decimal(fund.get("FONICTUZUKYU1G")),
            "max_expense_ratio": _parse_turkish_decimal(fund.get("FONTOPGIDERKESORAN")),
            "annual_return": fund.get("YILLIKGETIRI"),
        })

    return pd.DataFrame(rows, columns=columns)
