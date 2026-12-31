"""Hakkımızda, Yöntem ve Gizlilik sayfaları (bağlantıları her sayfanın altında: docs/tema.js, altBilgi).

Yöntem sayfasındaki ağırlıklar puanlama.py'den gelir; hesap değişirse sayfa kendiliğinden güncellenir.
Gizlilik sayfası sitenin GERÇEKTE yaptığını anlatır: yeni bir dış bağlantı, üyelik, reklam ya da ziyaret
ölçümü eklenirse metin aynı değişiklikte güncellenmeli. İngilizcesi docs/en.js sözlüğündedir.
"""
from html import escape

import puanlama

ILETISIM = "iletisim@kiyasso.com"           # yayımlanacak iletişim e-postası; boşken "İletişim" bölümü görünmez
GUNCELLEME = "29 Aralık 2026"      # Gizlilik metni son ne zaman değişti

STIL = """
.yazi-sayfa{max-width:760px;} .yazi-sayfa section{margin:0 0 26px;} .yazi-sayfa h2{margin:0 0 8px;font-size:19px;font-weight:600;}
.yazi-sayfa p{margin:0 0 10px;font-size:16px;line-height:1.65;} .yazi-sayfa ul{margin:0 0 10px;padding-left:20px;font-size:16px;line-height:1.6;} .yazi-sayfa li{margin-bottom:6px;}
.yazi-sayfa a{color:var(--blue);} .yazi-sayfa table{width:100%;border-collapse:collapse;font-size:15px;line-height:1.5;margin:4px 0 12px;}
.yazi-sayfa td,.yazi-sayfa th{text-align:left;vertical-align:top;padding:10px 12px 10px 0;border-bottom:1px solid var(--line);} .yazi-sayfa th{font-size:13px;font-weight:500;color:var(--ink-dim);}
.yazi-sayfa td:first-child{font-weight:600;min-width:9.5em;} .yazi-sayfa .say{text-align:right;padding-right:0;white-space:nowrap;}
"""

OLCUT = {
    "RiskGetiri1Y": ("Riske göre getiri (1 yıl)", "Fonun getirisi, para piyasası faizi TLREF ile kıyaslanıyor. Kötü aylar iyi aylardan daha ağır sayılıyor."),
    "RiskGetiri3Y": ("Riske göre getiri (3 yıl)", "Aynı hesap, son 36 ay için."),
    "Istikrar": ("İstikrar", "Son 36 ayın kaçında grubunun ortasındaki fondan iyi olduğu."),
    "Getiri6A": ("Son 6 ay getirisi", "Fonun son dönemdeki performansı."),
    "Dusus": ("En büyük düşüş", "Son bir yılda zirveden dibe en büyük kayıp. Az düşen fon yüksek puan alıyor."),
    "Ucret": ("Yıllık ücret", "Düşük ücretli fon yüksek puan alıyor."),
}


def _p(*metin):
    return "".join(f"<p>{escape(t, quote=False)}</p>" for t in metin)


def _li(*metin):
    return "<ul>" + "".join(f"<li>{escape(t, quote=False)}</li>" for t in metin) + "</ul>"


def _bolum(baslik, govde, kimlik=""):
    bas = f"<section id={kimlik}>" if kimlik else "<section>"
    return f"{bas}<h2>{escape(baslik, quote=False)}</h2>{govde}</section>"


def _iletisim():
    if not ILETISIM:
        return ""
    return _bolum("İletişim", _p("Soru, öneri ve hata bildirimleri için:") + f'<p><a href="mailto:{ILETISIM}">{ILETISIM}</a></p>')


def hakkimizda():
    return (
        _bolum("Kiyasso nedir?", _p(
            "Kiyasso; yatırım fonlarını, borsa yatırım fonlarını ve emeklilik fonlarını sade bir dille tanıtan bir bilgi sitesi.",
            "Amacımız, fon seçmeden önce sorulan temel soruları kolayca yanıtlamak: Bu fon neye yatırım yapıyor? Ne kadar riskli? Benzerlerine göre nerede duruyor?"))
        + _bolum("Neler bulabilirsiniz?", _li(
            "Her fonun fiyatı, getirisi, riski, ücreti ve varlık dağılımı",
            "Fonları kendi kategorisinde karşılaştıran Kiyasso Skoru",
            "Seçili fonlar için, stratejisini ve hangi koşullarda zorlanabileceğini anlatan yazılar",
            "Fon karşılaştırma, portföy takibi ve Portföy Optimizasyonu araçları"))
        + _bolum("Neler yapmıyoruz?", _li(
            "Fon alıp satmıyoruz, emir almıyoruz ve para kabul etmiyoruz.",
            "Kişiye özel yatırım tavsiyesi vermiyoruz. Skorlar, sıralamalar ve yazılar genel bilgi içindir.",
            "Skor ve sıralamaları elle değiştirmiyoruz; hepsi aynı hesapla belirleniyor."))
        + _bolum("Fon yazıları nasıl hazırlanıyor?", _p(
            "“Fonu tanıyalım” yazıları, fonların kamuya açık belgelerinden ve fiyat geçmişinden yararlanılarak yapay zekâ desteğiyle hazırlanıyor. Yazıların yanındaki rakamlar ve grafikler her gün güncelleniyor."))
        + _bolum("Önemli hatırlatma", _p(
            "Bu sitedeki bilgiler yatırım danışmanlığı kapsamında değildir. Geçmiş getiri, gelecekteki getirinin göstergesi değildir. Bir fonu almadan önce izahnamesini ve yatırımcı bilgi formunu okuyun, gerekirse yetkili bir kuruluşa danışın."))
        + _iletisim())


def yontem():
    w = puanlama.AGIRLIKLAR
    satir = "".join(f'<tr><td>{OLCUT[k][0]}</td><td>{OLCUT[k][1]}</td><td class="say">%{round(v * 100)}</td></tr>' for k, v in w.items())
    return (
        _bolum("Veriler nereden geliyor?", _p("Veriler iş günlerinde otomatik olarak güncelleniyor. Fon fiyatları bir gün önceki değerlere ait olabilir; her sayfada verinin tarihi yazıyor.")
               + "<table><tr><th>Bilgi</th><th>Kaynak</th></tr>"
               + "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in (
                   ("Fon fiyatı, büyüklüğü, yatırımcı sayısı ve varlık dağılımı", "TEFAS"),
                   ("Dolar ve euro kuru, BIST 100, TLREF", "TCMB"),
                   ("Enflasyon", "TÜİK tüketici fiyat endeksi (TÜFE), TCMB üzerinden"),
                   ("Fon belgeleri", "KAP ve fon kurucularının siteleri"),
                   ("Hisse, kripto ve altın fiyatları (Portföyüm sayfası)", "Piyasa verisi sağlayan siteler; günlük kapanış ya da gecikmeli fiyat"))) + "</table>")
        + _bolum("Getiriler nasıl hesaplanıyor?", _li(
            "Getiri, fonun iki tarih arasındaki fiyat değişimidir. Yönetim ücreti fiyatın içinde olduğu için ayrıca düşülmüyor.",
            "Stopaj düşülmüyor. Kâr payı ödeyen fonlarda ödenen paylar getiriye eklenmiyor.",
            "Borsa yatırım fonlarında borsadaki fiyat kullanılıyor.",
            "Dolar getirisinde fonun fiyatı, o günkü TCMB döviz alış kuruna bölünüyor.",
            "Reel getiri, getiriden enflasyonun etkisi çıkarıldığında kalan kısımdır."))
        + _bolum("Kiyasso Skoru nasıl hesaplanıyor?", _p(
            "Her fon yalnızca kendi kategorisindeki fonlarla kıyaslanıyor. Aşağıdaki her ölçütte fonun kategorisindeki yeri 0 ile 100 arasında puanlanıyor, sonra bu puanların ağırlıklı ortalaması alınıyor.")
               + f'<table><tr><th>Ölçüt</th><th>Neye bakılıyor?</th><th class="say">Ağırlık</th></tr>{satir}</table>'
               + _li("Yüksek skor, fonun bu ölçütlerde kategorisinin üst sıralarında olduğu anlamına gelir; gelecekte kazandıracağı anlamına gelmez.",
                     "Farklı kategorilerdeki iki fonun skoru birbiriyle karşılaştırılmamalı.",
                     f"{puanlama.EN_AZ_AY} aydan yeni fonlar puanlanmıyor.",
                     "Verisi eksik ölçütün ağırlığı diğer ölçütlere dağıtılıyor.",
                     "TEFAS’ta alım satıma kapalı fonlar puanlanmıyor.")
               + '<p><a href="kiyasso-skoru-nasil-okunur.html">Kiyasso Skoru nasıl okunuyor?</a></p>', "kiyasso-skoru")
        + _bolum("Benzer fonlar nasıl seçiliyor?", _p(
            "Aynı kategoride, son bir yılda fiyatı en benzer şekilde hareket eden, dalgalanması ve varlık dağılımı en yakın fonlar seçiliyor. Getirinin yüksekliği bu seçimi etkilemiyor."))
        + _bolum("Hata görürseniz", _p("Verileri kaynaktan geldiği gibi alıyor, belirgin kayıt hatalarını ayıklıyoruz. Yine de hata olabilir. İşlem yapmadan önce TEFAS’tan ya da aracı kurumunuzdan kontrol edin."))
        + _iletisim())


def gizlilik():
    return (
        _bolum("Kısaca", _li(
            "Üyelik yok; adınızı, e-postanızı ya da telefonunuzu istemiyoruz.",
            "Portföyünüz ve favorileriniz yalnızca sizin tarayıcınızda duruyor, bize gelmiyor.",
            "Reklam ve ziyaret ölçüm aracı kullanmıyoruz."))
        + _bolum("Tarayıcınızda saklananlar", _p(
            "Favori fonlarınız, Portföyüm sayfasına yazdıklarınız, dil ve görünüm seçiminiz tarayıcınızın yerel deposunda tutuluyor. Bunları biz göremiyoruz.",
            "Tarayıcı verilerini temizlediğinizde bu bilgiler silinir. Portföyüm sayfasındaki yedekleme ile bir kopyasını alabilirsiniz."))
        + _bolum("Başka hizmetlere giden bilgiler", _p(
            "Bir sayfayı açtığınızda tarayıcınız, sayfayı gösterebilmek için bazı hizmetlere bağlanıyor. Her internet sitesinde olduğu gibi bu hizmetler IP adresinizi, tarayıcı türünüzü ve bağlantı zamanını görebilir:")
               + _li("Sitenin barındırıldığı Cloudflare ve GitHub",
                     "Yazı tipi için Google Fonts",
                     "Grafik ve takvim araçları için cdnjs, jsDelivr ve unpkg")
               + _p("Bu hizmetler sayfayı çalıştırmak için kullanılıyor ve kendi gizlilik kurallarına tabidir. Portföy bilgileriniz bu hizmetlere gönderilmiyor."))
        + _bolum("Yalnızca siz isteyince gidenler", _li(
            "Portföyüm sayfasında, günlük listemizde olmayan bir sembol yazarsanız ya da kripto eklerseniz fiyatını bulmak için sembolün kodu sunucumuza gönderiliyor. Adet ve tutar gönderilmiyor.",
            "Bir hatırlatmayı Google Takvim’e eklemek isterseniz hatırlatmanın metni ve tarihi Google’a iletiliyor.",
            "KAP, TEFAS gibi dış bağlantılara tıkladığınızda o sitenin kuralları geçerli oluyor."))
        + _bolum("Bize yazarsanız", _p(
            "Bize e-posta gönderdiğinizde e-posta adresiniz ve mesajınız bize ulaşıyor. Bunları yalnızca size yanıt vermek ve bildirdiğiniz konuyla ilgilenmek için kullanıyoruz.",
            "Mesajlar Cloudflare üzerinden Gmail’deki posta kutumuza iletiliyor. Silinmesini isterseniz aynı adrese yazmanız yeterli."))
        + _bolum("Haklarınız", _p(
            "6698 sayılı Kişisel Verilerin Korunması Kanunu’nun 11. maddesi, kişisel verilerinizle ilgili bilgi alma, düzeltme ve silme isteme hakkı veriyor. Tarayıcınızda duran bilgileri tarayıcı ayarlarından istediğiniz an kendiniz silebilirsiniz."))
        + _bolum("Değişiklikler", _p(
            "İleride üyelik ya da reklam eklenirse bu sayfa önceden güncellenecek ve gerekiyorsa onayınız istenecek.", f"Son değişiklik: {GUNCELLEME}"))
        + _iletisim())


SAYFALAR = {
    "hakkimizda.html": ("Hakkımızda", "Kiyasso nedir, ne sunar, ne yapmaz?", hakkimizda),
    "yontem.html": ("Yöntem", "Verilerin kaynağı ve hesapların nasıl yapıldığı", yontem),
    "gizlilik.html": ("Gizlilik", "Hangi bilgiler nerede duruyor?", gizlilik),
}


def yaz(page_shell):
    for dosya, (ad, alt, govde) in SAYFALAR.items():
        html = f'<div class="sayfa-bas"><h1>{ad}</h1><p>{alt}</p></div>\n<article class="card yazi-sayfa">{govde()}</article>'
        with open(f"docs/{dosya}", "w", encoding="utf-8") as f:
            f.write(page_shell(f"{ad} | Kiyasso", dosya, html, extra_style=STIL))
    print("Hakkımızda, Yöntem ve Gizlilik sayfaları oluşturuldu.")
