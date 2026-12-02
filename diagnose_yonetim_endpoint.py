"""TEK SEFERLİK TEŞHİS: TEFAS'ın "Fon Karşılaştırma" sayfasının (ve ilgili
JS dosyalarının) kaynağını indirip, "Yönetim Ücreti" karşılaştırma
sekmesinin gerçekte hangi API uç noktasını (endpoint) kullandığını bulmaya
çalışır. borsapy'nin kullandığı 'BindComparisonManagementFees' artık 404
döndüğü için, doğru/güncel endpoint adını bu şekilde arıyoruz.

İşi bitince (endpoint bulunduktan / sonuç paylaşıldıktan sonra) bu dosyayı
ve ilgili workflow'u silebilirsin.
"""
import re
import httpx

BASE = "https://www.tefas.gov.tr"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9",
}

ARANACAK_KELIMELER = ["fee", "ucret", "ücret", "gider", "komisyon", "expense"]


def main():
    with httpx.Client(timeout=30.0, headers=HEADERS, verify=False, follow_redirects=True) as client:
        print("Ana sayfa indiriliyor: /FonKarsilastirma.aspx")
        r = client.get(f"{BASE}/FonKarsilastirma.aspx")
        print("  status:", r.status_code, "boyut:", len(r.text))
        html = r.text

        # 1) Sayfanın kendi içindeki inline <script> bloklarında /api/DB/ ara
        print("\n--- Ana sayfadaki inline script'lerde '/api/DB/' aramaları ---")
        for m in re.finditer(r".{0,60}/api/DB/[A-Za-z0-9_]+.{0,60}", html):
            print(" ", m.group(0).replace("\n", " ").strip())

        # 2) Sayfadaki tüm <script src="..."> referanslarını bul
        js_files = sorted(set(re.findall(r'<script[^>]+src=["\']([^"\']+)["\']', html)))
        print(f"\n--- Sayfada referans verilen {len(js_files)} js dosyası bulundu ---")
        for jf in js_files:
            print(" ", jf)

        # 3) Her js dosyasını indirip içinde ücret/gider ile ilgili kelime geçen
        #    ve /api/DB/ ile baslayan satirlari ara
        print("\n--- JS dosyalarında ücret/gider ile ilişkili API endpoint aramaları ---")
        bulunanlar = set()
        for jf in js_files:
            url = jf if jf.startswith("http") else (BASE + jf if jf.startswith("/") else f"{BASE}/{jf}")
            try:
                jr = client.get(url)
            except Exception as e:
                print(f"  [ATLANDI] {url} -> {e}")
                continue
            if jr.status_code != 200:
                continue
            content = jr.text
            # /api/DB/ ile başlayan tüm endpoint adlarını topla
            for ep in re.findall(r"/api/DB/[A-Za-z0-9_]+", content):
                bulunanlar.add(ep)
            # ücret/gider kelimesi geçen ve yakınında api/DB olan yerleri de göster
            for kw in ARANACAK_KELIMELER:
                for m in re.finditer(rf".{{0,80}}{kw}.{{0,80}}", content, flags=re.IGNORECASE):
                    cevre = m.group(0)
                    if "api" in cevre.lower() or "bind" in cevre.lower():
                        print(f"  [{jf}] ...{cevre.strip()}...")

        print(f"\n--- JS dosyalarında bulunan TÜM /api/DB/* endpoint adları ({len(bulunanlar)} adet) ---")
        for ep in sorted(bulunanlar):
            print(" ", ep)

        # 4) Bulunan her endpoint icin, 'fee' veya 'ucret' gecenleri ayrica vurgula
        print("\n--- Bunlardan isim olarak ücret/gider/fee ile ilgili olabilecekler ---")
        for ep in sorted(bulunanlar):
            low = ep.lower()
            if any(k in low for k in ["fee", "ucret", "gider", "expense", "komisyon", "cost"]):
                print("  >>>", ep)


if __name__ == "__main__":
    main()
