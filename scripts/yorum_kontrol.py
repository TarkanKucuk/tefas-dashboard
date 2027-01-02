"""
Fon yorumlarından hangilerinin yenilenmesi gerektiğini listeler: python scripts/yorum_kontrol.py

"Fonu tanıyalım" yazıları (fon_yorumlari.json) kalıcı bilgi taşır; getiri ve dağılım rakamları kartta hesaplanır.
Bu yüzden yazı ancak fonun kendisi değişince eskir. Robot her çalışmada yazının yazıldığı günkü durumu bugünle
karşılaştırır ve sonucu yorum_takip.json'a yazar; yazıya kendisi dokunmaz.

Listeye girme sebepleri:
  unvan / kategori / risk / ücret değişti, TEFAS'ta alım satıma kapandı, kartı üretilmiyor  -> BEKLEME gün sürerse
  ana varlığı değişti  -> son iki ayın ikisinde de sınırı aşarsa (KAYMA puan; Değişken fonlarda KAYMA_DEGISKEN)
  İngilizcesi eksik ya da eski  -> hemen

Yazı yenilenince "tarih" değiştiği için karşılaştırma yeni durumdan başlar. İnceleyip yazıyı değiştirmeye gerek
görülmezse yoruma "kontrol": "YYYY-AA-GG" yazmak aynı işi görür (karttaki yazı tarihi değişmez).
"""
import json
import os
from datetime import date, timedelta

KART = "docs/data/fon-kartlari"
CIKTI = "yorum_takip.json"
KAYMA, KAYMA_DEGISKEN = 25, 40
BEKLEME = 7                 # tek günlük veri aksaklığı listeye fon sokmasın
UCRET_FARKI = 0.5           # puan

# Aynı işi gören varlıklar tek sınıfta: ters repodan mevduata geçiş fonun karakterini değiştirmez.
SINIFLAR = {
    "Türk hisseleri": ["His.Sen."],
    "Yabancı hisseler": ["Yab.His.Sen."],
    "TL faiz ve kira sertifikası": ["Dev.Tah.", "Haz.Bon.", "ÖS Tahvil", "Fin.Bon.", "VDMK", "Ters Repo", "TPP", "BPP", "Mevd.(TL)",
                                    "Kat.Hes.(TL)", "Ö.S.Kira Sert.", "Kam.Kira Sert. (TL)", "BİST Tah.İşl.Paz.Alım"],
    "Döviz faiz ve kira sertifikası": ["Kam.Dış Borç.", "ÖS Dış Borç.", "Yab.ÖS Bor.", "Yab.Kamu Borç.", "Döv.Cins.Kam.İç Borç.", "Mevd.(Döviz)",
                                       "Kat.Hes.(Döviz)", "ÖS Y.Dışı Kira Sert.", "Kam.Kira Sert. (Döviz)", "Kam.Y.Dışı Kira Sert."],
    "Altın ve kıymetli maden": ["Kıy.Maden", "Kıy.Mad.Cins.BYF", "Kıy.Mad.Cins.Kam.Borç.", "Kıy.Mad.Cins.Kam.Kira Sert.", "Mevd.(Altın)", "Kat.Hes.(Altın)"],
}   # Fonlar, BYF'ler ve vadeli işlem teminatı sayılmaz: neye dayandıkları dağılımdan anlaşılmıyor


def oku(yol, yoksa):
    try:
        with open(yol, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return yoksa


def ortalama(gecmis, bas, son):
    """[bas, son) aralığında sınıfların ortalama payı; veri azsa None."""
    gunler = [i for i, t in enumerate((gecmis or {}).get("tarihler") or []) if bas <= t < son]
    if len(gunler) < 10:
        return None
    seri = gecmis["seriler"]
    return {s: round(sum((seri[k][i] or 0) for k in kalemler if k in seri for i in gunler) / len(gunler), 1)
            for s, kalemler in SINIFLAR.items()}


def kayma(once, simdi, sinir):
    """Fonun ana karakterini değiştiren kayma varsa açıklaması, yoksa None."""
    ana = max(once, key=once.get)
    artan = [s for s in once if simdi[s] - once[s] >= sinir]
    azalan = [s for s in once if once[s] - simdi[s] >= sinir]
    # Ana sınıfın tek başına artması (fon payından doğrudan altına geçiş gibi) karakter değişikliği sayılmaz
    if any(s != ana for s in artan) or (artan and azalan):
        return ", ".join(f"{s} %{once[s]:.0f} → %{simdi[s]:.0f}" for s in dict.fromkeys(artan + azalan))
    return None


def durum(kart):
    return {"unvan": kart.get("fon_adi"), "kategori": kart.get("kategori"), "risk": kart.get("risk_degeri"),
            "ucret": kart.get("yonetim_ucreti"), "acik": bool(kart.get("tefas_acik"))}


def farklar(once, simdi):
    f = {}
    for alan, ad in (("unvan", "Unvan"), ("kategori", "Kategori"), ("risk", "Risk değeri")):
        a, b = once.get(alan), simdi.get(alan)
        if a is not None and b is not None and a != b:
            f[alan] = f"{ad} değişti: {a} → {b}"
    a, b = once.get("ucret"), simdi.get("ucret")
    if a is not None and b is not None and abs(a - b) >= UCRET_FARKI:
        f["ucret"] = f"Yönetim ücreti değişti: %{a} → %{b}"
    if once.get("acik") and not simdi["acik"]:
        f["acik"] = "TEFAS'ta alım satıma kapandı"
    return f


def main(bugun=None):
    bugun = bugun or date.today().isoformat()
    yorumlar, en, takip = oku("fon_yorumlari.json", {}), oku("fon_yorumlari_en.json", {}), oku(CIKTI, {})
    eski, yeni, liste = takip.get("fonlar") or {}, {}, []
    gun = lambda n: (date.fromisoformat(bugun) - timedelta(days=n)).isoformat()
    for kod, y in yorumlar.items():
        surum = max(y["tarih"], y.get("kontrol") or "")
        kart = oku(f"{KART}/{kod}.json", None)
        k = eski.get(kod)
        gecmis = ((kart or {}).get("varlik_dagilimi") or {}).get("gecmis")
        if not k or k["surum"] != surum:
            if not kart:
                continue                    # ilk durumu bilinmeyen fon, kartı üretilince takibe alınır
            k = {"surum": surum, "ilk": durum(kart), "dagilim": ortalama(gecmis, gun(60), gun(-1)), "gorulme": {}}
        f = farklar(k["ilk"], durum(kart)) if kart else {"kart": "Fonun kartı artık üretilmiyor (kapanmış ya da birleşmiş olabilir)"}
        k["gorulme"] = {a: k["gorulme"].get(a, bugun) for a in f}
        sebepler = [m for a, m in f.items() if k["gorulme"][a] <= gun(BEKLEME)]
        if kart and k["dagilim"]:
            sinir = KAYMA_DEGISKEN if "Değişken" in f"{kart.get('semsiye')} {kart.get('kategori')}" else KAYMA
            aylar = [ortalama(gecmis, gun(60), gun(30)), ortalama(gecmis, gun(30), gun(-1))]
            if all(aylar) and all(kayma(k["dagilim"], a, sinir) for a in aylar):
                sebepler.append("Ana varlığı değişti: " + kayma(k["dagilim"], aylar[1], sinir))
        if (en.get(kod) or {}).get("tarih") != y["tarih"]:
            sebepler.append("İngilizcesi eksik ya da eski")
        yeni[kod] = k
        if sebepler:
            liste.append({"kod": kod, "yatirimci": (kart or {}).get("yatirimci_sayisi"), "yazi_tarihi": y["tarih"], "sebepler": sebepler})
    liste.sort(key=lambda x: -(x["yatirimci"] or 0))
    with open(CIKTI, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"tarih": bugun, "yenilenecek": liste, "fonlar": yeni}, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"[yorum kontrol] {len(yeni)} yorum izleniyor, yenilenmesi gereken: {len(liste)}")
    for x in liste:
        print(f"  {x['kod']} ({x['yazi_tarihi']}): " + "; ".join(x["sebepler"]))
    if liste:
        print(f"::notice title=Yenilenmesi gereken fon yorumu: {len(liste)}::" + ", ".join(x["kod"] for x in liste))


if __name__ == "__main__":
    main()
