"""SPK uyarı metni, sayfa açılmadan önce çıkan uyarı penceresi ve skorun altındaki not.

Metin, SPK'nın III-37.1 sayılı Tebliği'nin EK/3'ündeki resmî metindir (https://mevzuat.spk.gov.tr/api/Mevzuat/File/130);
kelimesi değiştirilmez. İngilizce sayfada çevirisinin altına Türkçe aslını scripts/ingilizce.mjs ekler.
docs/fon-karti.html elle yazıldığı için aynı metinleri kendi içinde taşır; fon_sayfalari.py aynı olup olmadığını denetler."""

SPK_METNI = (
    "Burada yer alan yatırım bilgi, yorum ve tavsiyeleri yatırım danışmanlığı kapsamında değildir. "
    "Yatırım danışmanlığı hizmeti, yetkili kuruluşlar tarafından kişilerin risk ve getiri tercihleri dikkate alınarak kişiye özel sunulmaktadır. "
    "Burada yer alan yorum ve tavsiyeler ise genel niteliktedir. "
    "Bu tavsiyeler mali durumunuz ile risk ve getiri tercihlerinize uygun olmayabilir. "
    "Bu nedenle, sadece burada yer alan bilgilere dayanılarak yatırım kararı verilmesi beklentilerinize uygun sonuçlar doğurmayabilir.")

# Kutu sayfanın en altında, alt menünün (docs/tema.js: alt-bilgi) hemen üstünde durur
SPK_P = f'<p class="spk">{SPK_METNI}</p>'
SPK_KUTU = f'<section class="card spk-kutu" aria-label="Uyarı">{SPK_P}</section>'

# Tek satırlık not; skorun nasıl hesaplandığını anlatan bölüme gider. Tabloda her satıra değil, tablonun altına bir kez yazılır
SKOR_NOTU = '<a href="yontem.html#kiyasso-skoru">Geçmiş verilere dayanır, alım satım önerisi değildir.</a>'
SKOR_NOTU_P = f'<p class="skor-acik">{SKOR_NOTU}</p>'


def pencere(anahtar):
    """Sayfanın önüne açılan pencere. `anahtar` sayfaya özeldir: iki sayfanın onayı ayrı hatırlanır (docs/tema.js: uyariPenceresi)."""
    return f"""<div class="uyari-ort" id="uyari" role="dialog" aria-modal="true" aria-labelledby="uyari-bas" aria-describedby="uyari-metin" tabindex="-1" data-nosnippet hidden>
<div class="card uyari-ic"><h2 id="uyari-bas">Devam etmeden önce okuyun</h2><div id="uyari-metin" tabindex="0">{SPK_P}</div>
<div class="uyari-dug"><button type="button" id="uyari-tamam">Okudum, devam et</button><a href="index.html">Ana sayfaya dön</a></div></div></div>
<script>uyariPenceresi('{anahtar}')</script>"""
