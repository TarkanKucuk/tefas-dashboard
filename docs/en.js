/* İngilizce sayfalar (/en/) için sözlük ve çevirici.
   Sayfaların kendisi ve hesapları Türkçe sürümle aynıdır; yalnızca ekrana yazılan metin çevrilir.
   - Sayfa içindeki sabit metinleri scripts/ingilizce.mjs, yayından önce bu sözlükle çevirir (Google da görür).
   - Tarayıcıda sonradan yazılanları (tablo, menü, grafik) aşağıdaki izleyici çevirir.
   Yeni bir Türkçe metin eklendiğinde SOZLUK'e satırı da eklenmeli; karşılığı olmayan metin Türkçe kalır ve
   tarayıcı konsolunda cevrilmeyenler() ile listelenir.
   Satır biçimi:  Türkçe => English     # = sayı, ¤ = herhangi bir metin (o da çevrilir), #1 / ¤2 = sırayla değil numarayla,
   başına "@portfoyum " yazılan satır yalnızca o sayfada geçerlidir. */
(function (g) {
const SOZLUK = `
Sayfa bulunamadı => Page not found
Sayfa bulunamadı | Kiyasso => Page not found | Kiyasso
Adres değişmiş ya da yanlış yazılmış olabilir. Yukarıdaki kutudan fon arayabilir veya => The address may have changed or been mistyped. You can search for a fund in the box above or return to the
ana sayfaya => home page
dönebilirsiniz. => .
Ana sayfa => Home
Günün özeti => Today at a glance
Hareketler => Movers
En çok artan, azalan ve ilgi gören fonlar => Top gainers, losers and most popular funds
Piyasa görünümü => Market overview
Getiri ve para akışı, fon türüne göre => Returns and money flows by fund type
Yatırım fonları => Mutual funds
Filtreleyin, sıralayın, inceleyin => Filter, sort and explore
Borsa yatırım fonları => Exchange-traded funds
Borsada işlem gören fonlar (BYF) => Funds traded on Borsa Istanbul (ETFs)
Emeklilik fonları => Pension funds
BES ve OKS fonları => Private pension and auto-enrolment funds
Kiyasso Skoru => Kiyasso Score
Fonların kendi kategorisindeki yeri => Where funds stand in their own category
Yeni fonlar => New funds
Yeni açılan yatırım, borsa ve emeklilik fonları => Newly launched mutual, exchange-traded and pension funds
Fon karşılaştırma => Compare funds
# fona kadar yan yana inceleyin => View up to # funds side by side
Portföy Optimizasyonu => Portfolio Optimization
Fon ağırlıklarını oynaklığa göre hesaplayın => Calculate fund weights by volatility
Piyasa => Market
Fonlar => Funds
Araçlar => Tools
Favoriler => Favourites
Portföyüm => My portfolio
Yakında => Coming soon
Açık görünüme geç => Switch to light mode
Koyu görünüme geç => Switch to dark mode
Kiyasso ana sayfa => Kiyasso home
Fon kodu veya adı => Fund code or name
Fon ara => Search funds
Menü => Menu
Emeklilik => Pension
BYF => ETF
TEFAS’a kapalı => Not on TEFAS
Bu kod veya adda fon bulunamadı. => No fund found with this code or name.
Fon listesi yüklenemedi. Bağlantınızı kontrol edip yeniden deneyin. => The fund list could not be loaded. Check your connection and try again.
Son güncelleme: ¤ => Last updated: ¤
Bu sayfadaki bilgiler geçmiş verilerin özetidir, yatırım tavsiyesi değildir. => This page summarises historical data and is not investment advice.
Yatırım tavsiyesi değildir. => Not investment advice.

Yatırım, borsa yatırım ve emeklilik fonlarında günün özeti: en çok yükselenler, düşenler ve ilgi görenler. => Daily summary of Turkish mutual, exchange-traded and pension funds: top gainers, losers and most popular funds.
Fonlarda günlük, haftalık ve aylık hareketler: en çok artan, azalan ve yatırımcı çeken fonlar. => Daily, weekly and monthly fund moves in Türkiye: top gainers, losers and funds attracting the most investors.
Fon türlerine göre getiri ve para akışı: hangi fon türü kazandırdı, para hangi türe girdi? => Returns and money flows by fund type: which types gained, and where did the money go?
Bütün yatırım fonları, borsa yatırım fonları ve emeklilik fonları: getiriye, riske ve ücrete göre filtreleyin. => All Turkish mutual funds, ETFs and pension funds: filter by return, risk and fee.
Kiyasso Skoru: fonların geçmiş verilerle kendi kategorisindeki yeri. => Kiyasso Score: where funds stand in their own category, based on past data.
Yeni açılan yatırım fonları, borsa yatırım fonları ve emeklilik fonları. => Newly launched Turkish mutual funds, ETFs and pension funds.
En fazla 3 fonu getiri, risk, ücret ve varlık dağılımına göre yan yana karşılaştırın. => Compare up to 3 funds side by side by return, risk, fee and asset allocation.
Seçtiğiniz fonların ağırlığını son # yılın oynaklığına göre hesaplar. Getiriyi hesaba katmaz. => Calculates weights for your selected funds based on #-year volatility. Returns are not considered.

Kiyasso — Favorilerim => Kiyasso — My favourites
Favorilerim => My favourites
Henüz favori fon eklemediniz. Yukarıdaki kutuya fonun kodunu ya da adını yazarak ekleyebilirsiniz. => You have no favourite funds yet. Type a fund code or name in the box above to add one.
Fon ekleyin: kod veya ad yazın => Add a fund: type a code or name
Favorilere fon ekleyin => Add a fund to favourites
¤ favorilerinize eklendi. => ¤ added to your favourites.
¤ zaten favorilerinizde. => ¤ is already in your favourites.
Tarayıcınız kayda izin vermediği için fon eklenemedi. => The fund could not be added because your browser does not allow saving.
Günlük => Daily
Haftalık => Weekly
Aylık => Monthly
# Aylık => #-month
# aylık => #-month
YBB => YTD
Yıllık => 1-year
# Yıllık => #-year
Yılbaşı => YTD
Yılbaşından itibaren => Year to date
Yılbaşından İtibaren => Year to date
Yılbaşından beri => Year to date
Nakit Giriş/Çıkış (Net TL) => Net flow (TL)
Yatırımcı Sayısı Değişimi (Adet) => Change in investors
Borsa yatırım fonları (BYF) için TEFAS yatırımcı sayısı yayınlamıyor. => TEFAS does not publish investor numbers for exchange-traded funds (ETFs).
Bu liste sadece bu cihazda/tarayıcıda saklanır — başka bir cihazda görünmez. => This list is stored only on this device and browser. It does not appear on other devices.
Mlr => bn
mlr => bn
Mn => m
bin => k
mlr ₺ => bn ₺
# Yıl => # years
# yıl => # years
1 Yıl => 1 year
1 yıl => 1 year
# Ay => # months
# ay => # months
1 Ay => 1 month
1 ay => 1 month
1 Hafta => 1 week
# Hafta => # week
# Gün => # days
# gün => # days
1 Gün => 1 day
Kod => Code
Fon Adı => Fund name
Veri yüklenemedi => Data could not be loaded
Kaldır => Remove
Veri yok => No data
Yükleniyor… => Loading…

Fonun KAP’taki portföy dağılım raporları => The fund's portfolio reports on KAP (Public Disclosure Platform)
Fon kodu => Fund code
Grafikte karşılaştırılacak fon => Fund to compare on the chart
Fon Kartı => Fund profile
¤ — ¤ | Fon Kartı => ¤ — ¤ | Fund profile
Karşılaştır => Compare
Karşılaştır: => Compare with:
KAP raporları => KAP reports
Genel bilgi => Overview
Varlık dağılımı => Asset allocation
Yatırımcı ve değer => Investors and size
Fon değeri => Fund size
Fiyat grafiği => Price chart
Borsa fiyatı grafiği => Market price chart
BIST # => BIST #
Gram altın => Gold (gram)
Gram Altın => Gold (gram)
Altın => Gold
Ekle => Add
Temizle => Clear
Temel bilgiler => Key facts
Aylık getiriler => Monthly returns
Portföy dağılım raporları (KAP) => Portfolio reports (KAP)
Portföy Dağılım Raporu => Portfolio report
Portföy Dağılım Raporları => Portfolio reports
Fonun KAP’ta yayınlanan raporları yeni sekmede açılır => The fund's reports published on KAP open in a new tab (in Turkish)
TEFAS bu fon için varlık dağılımı bilgisi yayınlamıyor. => TEFAS does not publish an asset allocation for this fund.
Son varlık dağılımı => Latest asset allocation
Varlık dağılımının değişimi => Asset allocation over time
Fon => Fund
yatırımcı sayısı => number of investors
toplam değeri (milyar TL) => total value (TL billion)
para giriş çıkışı (net) => net money flow
Kategori Skoru => Category score
Güçlü (≥#) => Strong (≥#)
Orta (#–#) => Average (#–#)
Zayıf (<#) => Weak (<#)
Skor nasıl oluştu? => What makes up the score?
Skor geçmişi => Score history
Veriler TEFAS'tan alınmaktadır. Geçmiş getiriler gelecekteki getiriyi garanti etmez; bu sayfadaki bilgiler yatırım tavsiyesi değildir. => Data comes from TEFAS, the Turkish fund trading platform. Past returns do not guarantee future returns; the information on this page is not investment advice.
Riske göre getiri (# yıl) => Risk-adjusted return (# years)
Riske göre getiri (1 yıl) => Risk-adjusted return (1 year)
RİSKE GÖRE GETİRİ #Y => RISK-ADJUSTED RETURN #Y
İSTİKRAR => CONSISTENCY
İstikrar => Consistency
# AY GETİRİ => #-MONTH RETURN
Son # ay getirisi => Last #-month return
# aylık getiri => #-month return
DÜŞÜŞE DAYANIM => RESILIENCE
En büyük düşüş => Largest fall
ÜCRET => FEE
Ücret => Fee
TLREF faizine göre yıllık getiri; kötü aylar daha ağır sayılır => Yearly return relative to the TLREF interest rate; bad months weigh more
Aynı hesap, son # ay => Same calculation, last # months
Son # yılda grubunun ortasındaki fonu geçtiği ayların oranı => Share of months in the last # years in which it beat the median fund of its group
Son 1 yılda grubunun ortasındaki fonu geçtiği ayların oranı => Share of months in the last year in which it beat the median fund of its group
Son # yılda zirveden dibe en büyük kayıp => Largest peak-to-trough loss in the last # years
Son 1 yılda zirveden dibe en büyük kayıp => Largest peak-to-trough loss in the last year
Düşük ücret yüksek puan alır => A lower fee earns a higher score
Grafikler yüklenemedi. Sayfayı yenileyip tekrar deneyin. => Charts could not be loaded. Refresh the page and try again.
Getiriler ve fiyat grafiği, TEFAS'ın da kullandığı gibi borsa fiyatından hesaplanır. Prim/iskonto: borsa fiyatının fonun pay değerinden ne kadar yüksek (prim) ya da düşük (iskonto) olduğunu gösterir. Veriler TEFAS'tan alınmaktadır. => Returns and the price chart are based on the market price, as TEFAS does. Premium/discount shows how far the market price is above (premium) or below (discount) the fund's net asset value. Data comes from TEFAS.
Getiriler fonun pay fiyatından hesaplanır; devlet katkısı ve emeklilik şirketinin sözleşme kesintileri dahil değildir. BEFAS (Bireysel Emeklilik Fon Alım Satım Platformu): burada işlem gören fonları başka emeklilik şirketlerinin müşterileri de alabilir. Veriler TEFAS'tan alınmaktadır. => Returns are based on the fund's unit price and exclude the state contribution and the pension company's contract charges. BEFAS is the pension fund trading platform: funds traded there can also be bought by customers of other pension companies. Data comes from TEFAS.
Favorilerde => In favourites
Favorilere ekle => Add to favourites
Favorilerden çıkar => Remove from favourites
Borsa yatırım fonu => Exchange-traded fund
Emeklilik fonu => Pension fund
Yatırım fonu => Mutual fund
Yatırım Fonu => Mutual fund
· Borsa yatırım fonu · ¤ => · Exchange-traded fund · ¤
· Emeklilik fonu · ¤ => · Pension fund · ¤
· Yatırım fonu · ¤ => · Mutual fund · ¤
günlük => daily
¤ günlük => ¤ daily
Borsa fiyatı, ¤ => Market price, ¤
Borsa fiyatı => Market price
Risk değeri => Risk level
Risk Değeri => Risk level
Fon Risk Değeri => Risk level
Fon büyüklüğü => Fund size
Yatırımcı sayısı => Investors
Yatırımcı Sayısı => Investors
Fon pay değeri => Net asset value per unit
Prim/iskonto => Premium/discount
Prim / iskonto => Premium / discount
Yönetim ücreti (yıllık) => Management fee (annual)
Yönetim Ücreti (Yıllık) => Management fee (annual)
Yönetim ücreti => Management fee
Fon işletim gideri (yıllık) => Fund operating expense (annual)
İşletim Gideri (Yıllık) => Operating expense (annual)
Faiz içeriği => Interest content
Stopaj => Withholding tax
Stopaj % => Withholding tax %
#% · # yıldan fazla tutulursa #% => #% · #3% if held for more than #2 year
· # yıldan fazla tutulursa #% => · #2% if held for more than # year
Şemsiye türü => Umbrella type
Fon türü => Fund type
Fon Türü => Fund type
Fon çeşidi => Plan type
Fon Çeşidi => Plan type
Fon Çeşidi: => Plan type:
Veri tarihi => Data date
Alım satıma açık => Open for trading
Kurucu => Founder
Emeklilik şirketi => Pension company
Emeklilik Şirketi => Pension company
İşlem gördüğü yer => Where it trades
Alış valörü => Settlement when buying
Satış valörü => Settlement when selling
İşlem saatleri => Trading hours
¤ işlem saatleri => ¤ trading hours
Bu fonun valör bilgisi henüz alınmadı => Settlement details for this fund have not been collected yet
TEFAS bu fon için valör yayınlamıyor => TEFAS does not publish settlement times for this fund
TEFAS’ta yayınlanan valör. Fon şu anda ¤ alıma kapalı. => Settlement time published on TEFAS. The fund is currently closed to purchases on ¤.
TEFAS’taki valör. İşlem saati bittikten sonra verilen talimatlarda süre uzayabilir. => Settlement time on TEFAS. Orders placed after trading hours may take longer.
İşlem saati bilgisi yok => No trading hours available
¤ işlem başlama ve bitiş saati => ¤ opening and closing time
Bu bilgi henüz alınmadı => Not collected yet
Aynı gün => Same day
# iş günü => # business days
1 iş günü => 1 business day
Aynı iş günü => Same business day
USD karşılığı: fon fiyatı, aynı günün TCMB döviz alış kuruna bölünür (kur verisi ¤ tarihinden itibaren). => USD value: the fund price divided by that day's Central Bank (TCMB) buying rate (exchange rate data from ¤).
Yıl => Year
Toplam => Total
¤ için veri yok. => No data for ¤.
En fazla ¤ varlık aynı anda karşılaştırılabilir. => Up to ¤ assets can be compared at the same time.
Bu kodda bir fon bulunamadı. Listeden seçmeyi deneyin. => No fund with this code. Try choosing from the list.
Bu zaten görüntülediğiniz fon. => This is the fund you are viewing.
Bu fon zaten karşılaştırmada. => This fund is already in the comparison.
¤ fon verisi bulunamadı => ¤ fund data not found
Bu fon için karşılaştırılacak veri yok. => There is no data to compare for this fund.
Fon verisi yüklenemedi, tekrar deneyin. => Fund data could not be loaded, please try again.
Bu fonun # aylık geçmişi henüz dolmadı. Kısa bir dönem yanıltıcı olabileceği için Kiyasso Skoru, fon # ayını doldurunca hesaplanacak. => This fund does not have # months of history yet. Because a short period can be misleading, the Kiyasso Score will be calculated once the fund completes # months.
Bu fon için yeterli sayıda benzer fon (en az #) olmadığından Kiyasso Skoru hesaplanmıyor. => There are not enough similar funds (at least #) to calculate a Kiyasso Score for this fund.
Bu fon için Kiyasso Skoru hesaplanmıyor. Yalnızca TEFAS'ta alım satıma açık fonlar puanlanır. => No Kiyasso Score is calculated for this fund. Only funds open for trading on TEFAS are scored.
Kategorisinde # fon içinde => Out of # funds in its category
Grubunda # fon içinde => Out of # funds in its group
Skorun ayrıntısını göster => Show score details
TEFAS durumu => TEFAS status
BEFAS durumu => BEFAS status
TEFAS işlem saatleri => TEFAS trading hours
BEFAS işlem saatleri => BEFAS trading hours
TEFAS’ta işlem başlama ve bitiş saati => Opening and closing time on TEFAS
BEFAS’ta işlem başlama ve bitiş saati => Opening and closing time on BEFAS
TEFAS kodu => TEFAS code
#% iskonto => #% discount
#% prim => #% premium
Fiyat grafiği (USD) => Price chart (USD)
Borsa fiyatı grafiği (USD) => Market price chart (USD)
Aylık getiriler (USD) => Monthly returns (USD)
Reel => Real
Enflasyondan arındırılmış => Adjusted for inflation
Aylık getiriler (reel) => Monthly returns (real)
Grafik ve getiriler bu para birimiyle gösterilir => The chart and returns are shown in this currency
Aylık tablo bu seçime göre gösterilir => The monthly table follows this choice
Reel getiri, fonun getirisinden enflasyonun etkisi çıkarıldığında kalan kısmı gösteriyor. Artıysa fon o ay enflasyonu geçmiş, eksiyse enflasyonun gerisinde kalmış oluyor. => The real return is what is left of the fund’s return once the effect of inflation is removed. If it is positive, the fund beat inflation that month; if negative, it fell behind.
Hesap: (1 + fonun aylık getirisi) ÷ (1 + aynı ayın enflasyonu) − 1 => Calculation: (1 + the fund’s monthly return) ÷ (1 + the same month’s inflation) − 1
Örnek, ¤: fonun getirisi ¤, enflasyon ¤, reel getiri ¤. => Example, ¤: fund return ¤, inflation ¤, real return ¤.
Toplam sütunu, o yıl gösterilen ayların birleşik sonucu. Enflasyonu henüz açıklanmayan aylar boş kalıyor. Enflasyon: TÜİK tüketici fiyat endeksi (TÜFE), TCMB’den. => The Total column compounds the months shown for that year. Months whose inflation has not been published yet are left blank. Inflation: TurkStat consumer price index (CPI), via the Central Bank (TCMB).
Enflasyonu henüz açıklanmayan günler için son ayın hızı varsayılıyor. => For days whose inflation has not been published yet, the last month’s pace is assumed.
Kategorisindeki yeri => Rank in its category
1. sıra en yüksek olandır => 1 is the highest
3 aylık getiri => 3-month return
1 yıllık getiri => 1-year return
3 yıllık getiri => 3-year return
Benzer fonlar => Similar funds
İlk ikisiyle karşılaştır => Compare with the first two
Aynı kategoride, son bir yılda fiyatı en benzer şekilde hareket eden ve varlık dağılımı en yakın fonlar. Getirisi yüksek olanlar öne alınmıyor; yatırım tavsiyesi değildir. => Funds in the same category whose price moved most alike over the last year and whose asset mix is closest. Higher returns are not put first; this is not investment advice.
Rehber => Guides
Kiyasso Skoru nasıl okunuyor? => How do you read the Kiyasso Score?
Sözlük => Glossary
Hakkımızda => About
Yöntem => Methodology
Gizlilik => Privacy
Hakkımızda | Kiyasso => About | Kiyasso
Yöntem | Kiyasso => Methodology | Kiyasso
Gizlilik | Kiyasso => Privacy | Kiyasso
Kiyasso nedir, ne sunar, ne yapmaz? => What Kiyasso is, what it offers and what it does not do
Verilerin kaynağı ve hesapların nasıl yapıldığı => Where the data comes from and how the figures are calculated
Hangi bilgiler nerede duruyor? => Which information is kept where
Kiyasso hakkında: site ne sunuyor, fon yazıları nasıl hazırlanıyor, neler yapılmıyor. => About Kiyasso: what the site offers, how the fund articles are prepared and what we do not do.
Kiyasso’daki verilerin kaynağı, getirilerin ve Kiyasso Skoru’nun nasıl hesaplandığı. => The data sources behind Kiyasso and how returns and the Kiyasso Score are calculated.
Kiyasso’nun hangi bilgileri sakladığı, hangilerini saklamadığı ve kullandığı dış hizmetler. => Which information Kiyasso keeps, which it does not, and the outside services it uses.
Bilgi amaçlıdır, yatırım tavsiyesi değildir. => For information only; not investment advice.
Hazır filtreler => Quick filters
Düşük riskli => Low risk
Düşük ücretli => Low fee
Enflasyonu geçen => Beat inflation
Stopajı %0 => 0% withholding tax
Doları geçen => Beat the dollar
Banka fonları => Bank-backed funds
Serbestler hariç => Exclude hedge funds
1 yıl sonra stopajsız => 0% withholding after 1 year
Son # yıldaki getirisi, dolar kurundaki artıştan (%#) yüksek olan fonlar. => Funds whose #-year return is higher than the rise in the US dollar rate (#%).
Kurucusu bir mevduat veya katılım bankasının grubunda olan fonlar. => Funds whose founder belongs to the group of a deposit or participation bank.
Yalnızca nitelikli yatırımcı koşulunu sağlayanların alabildiği serbest fonlar listeden çıkarıldı. => Hedge funds, which only investors who meet the qualified investor requirement can buy, are left out of the list.
Belgesinde en az %# BIST hissesi tutma şartı olan fonlar. # yıldan fazla tutulursa kazancından stopaj kesilmiyor. => Funds whose documents require at least #% in BIST shares. No withholding tax is charged on gains if held for more than # year.
Yıllık Ücret => Annual Fee
Risk değeri 1 veya 2 olan fonlar. => Funds with a risk rating of 1 or 2.
Yıllık ücreti %1 veya daha az olan fonlar. => Funds with an annual fee of 1% or less.
Faizsiz finans ilkelerine göre yönetilen katılım fonları. => Islamic (participation) funds managed according to interest-free finance principles.
Son # yıldaki getirisi, açıklanan son yıllık enflasyondan (%#) yüksek olan fonlar. => Funds whose #-year return is higher than the latest published annual inflation (#%).
Kazancından stopaj kesilmeyen fonlar. => Funds whose gains are not subject to withholding tax.
# fon bulundu. Bu bir süzme aracıdır, öneri değildir. => # funds found. This is a filter, not a recommendation.
Kiyasso nedir? => What is Kiyasso?
Kiyasso; yatırım fonlarını, borsa yatırım fonlarını ve emeklilik fonlarını sade bir dille tanıtan bir bilgi sitesi. => Kiyasso is an information site that explains Turkish mutual funds, exchange-traded funds and pension funds in plain language.
Amacımız, fon seçmeden önce sorulan temel soruları kolayca yanıtlamak: Bu fon neye yatırım yapıyor? Ne kadar riskli? Benzerlerine göre nerede duruyor? => We want to make it easy to answer the basic questions people ask before choosing a fund: What does it invest in? How risky is it? How does it compare with similar funds?
Neler bulabilirsiniz? => What can you find here?
Her fonun fiyatı, getirisi, riski, ücreti ve varlık dağılımı => The price, return, risk, fee and asset allocation of every fund
Fonları kendi kategorisinde karşılaştıran Kiyasso Skoru => The Kiyasso Score, which compares funds within their own category
Seçili fonlar için, stratejisini ve hangi koşullarda zorlanabileceğini anlatan yazılar => For selected funds, articles on their strategy and the conditions in which they may struggle
Fon karşılaştırma, portföy takibi ve Portföy Optimizasyonu araçları => Fund comparison, portfolio tracking and Portfolio Optimization tools
Neler yapmıyoruz? => What do we not do?
Fon alıp satmıyoruz, emir almıyoruz ve para kabul etmiyoruz. => We do not buy or sell funds, take orders or accept money.
Kişiye özel yatırım tavsiyesi vermiyoruz. Skorlar, sıralamalar ve yazılar genel bilgi içindir. => We do not give personal investment advice. Scores, rankings and articles are general information.
Skor ve sıralamaları elle değiştirmiyoruz; hepsi aynı hesapla belirleniyor. => We do not alter scores or rankings by hand; they all come from the same calculation.
Fon yazıları nasıl hazırlanıyor? => How are the fund articles prepared?
“Fonu tanıyalım” yazıları, fonların kamuya açık belgelerinden ve fiyat geçmişinden yararlanılarak yapay zekâ desteğiyle hazırlanıyor. Yazıların yanındaki rakamlar ve grafikler her gün güncelleniyor. => The “Get to know the fund” articles are prepared with the help of artificial intelligence, using the funds’ public documents and price history. The figures and charts beside them are updated daily.
Önemli hatırlatma => Important reminder
Bu sitedeki bilgiler yatırım danışmanlığı kapsamında değildir. Geçmiş getiri, gelecekteki getirinin göstergesi değildir. Bir fonu almadan önce izahnamesini ve yatırımcı bilgi formunu okuyun, gerekirse yetkili bir kuruluşa danışın. => The information on this site is not investment advisory. Past returns do not indicate future returns. Before buying a fund, read its prospectus and investor information form and, if needed, consult a licensed institution.
İletişim => Contact
Soru, öneri ve hata bildirimleri için: => For questions, suggestions and error reports:
Veriler nereden geliyor? => Where does the data come from?
Veriler iş günlerinde otomatik olarak güncelleniyor. Fon fiyatları bir gün önceki değerlere ait olabilir; her sayfada verinin tarihi yazıyor. => The data is updated automatically on business days. Fund prices may reflect the previous day’s values; every page shows the date of its data.
Kaynak => Source
Bilgi => Information
Enflasyon => Inflation
Fon fiyatı, büyüklüğü, yatırımcı sayısı ve varlık dağılımı => Fund price, size, number of investors and asset allocation
Dolar ve euro kuru, BIST 100, TLREF => Dollar and euro rates, BIST 100, TLREF
TÜİK tüketici fiyat endeksi (TÜFE), TCMB üzerinden => TurkStat consumer price index (CPI), via the Central Bank (TCMB)
Fon belgeleri => Fund documents
KAP ve fon kurucularının siteleri => KAP (Public Disclosure Platform) and the fund founders’ websites
Hisse, kripto ve altın fiyatları (Portföyüm sayfası) => Share, crypto and gold prices (My portfolio page)
Piyasa verisi sağlayan siteler; günlük kapanış ya da gecikmeli fiyat => Market data sites; daily close or delayed price
Getiriler nasıl hesaplanıyor? => How are returns calculated?
Getiri, fonun iki tarih arasındaki fiyat değişimidir. Yönetim ücreti fiyatın içinde olduğu için ayrıca düşülmüyor. => A return is the change in the fund’s price between two dates. The management fee is already reflected in the price, so it is not deducted again.
Stopaj düşülmüyor. Kâr payı ödeyen fonlarda ödenen paylar getiriye eklenmiyor. => Withholding tax is not deducted. For funds that pay out dividends, the payouts are not added to the return.
Borsa yatırım fonlarında borsadaki fiyat kullanılıyor. => For exchange-traded funds, the exchange price is used.
Dolar getirisinde fonun fiyatı, o günkü TCMB döviz alış kuruna bölünüyor. => For dollar returns, the fund’s price is divided by that day’s Central Bank (TCMB) buying rate.
Reel getiri, getiriden enflasyonun etkisi çıkarıldığında kalan kısımdır. => The real return is what is left once the effect of inflation is removed.
Her fon yalnızca kendi kategorisindeki fonlarla kıyaslanıyor. Aşağıdaki her ölçütte fonun kategorisindeki yeri 0 ile 100 arasında puanlanıyor, sonra bu puanların ağırlıklı ortalaması alınıyor. => Each fund is compared only with funds in its own category. For every measure below, the fund’s place in its category is scored from 0 to 100, and the weighted average of these scores is taken.
Neye bakılıyor? => What does it look at?
Fonun getirisi, para piyasası faizi TLREF ile kıyaslanıyor. Kötü aylar iyi aylardan daha ağır sayılıyor. => The fund’s return is compared with TLREF, the money market rate. Bad months weigh more than good ones.
Aynı hesap, son 36 ay için. => The same calculation for the last 36 months.
Son 36 ayın kaçında grubunun ortasındaki fondan iyi olduğu. => In how many of the last 36 months it beat the middle fund of its group.
Fonun son dönemdeki performansı. => The fund’s recent performance.
Son bir yılda zirveden dibe en büyük kayıp. Az düşen fon yüksek puan alıyor. => The largest peak-to-trough loss of the last year. Funds that fell less score higher.
Düşük ücretli fon yüksek puan alıyor. => Funds with lower fees score higher.
Yüksek skor, fonun bu ölçütlerde kategorisinin üst sıralarında olduğu anlamına gelir; gelecekte kazandıracağı anlamına gelmez. => A high score means the fund ranks near the top of its category on these criteria; it does not mean it will make money in the future.
Farklı kategorilerdeki iki fonun skoru birbiriyle karşılaştırılmamalı. => Scores of two funds in different categories should not be compared.
12 aydan yeni fonlar puanlanmıyor. => Funds with less than 12 months of history are not scored.
Verisi eksik ölçütün ağırlığı diğer ölçütlere dağıtılıyor. => If a measure has no data, its weight is shared among the others.
TEFAS’ta alım satıma kapalı fonlar puanlanmıyor. => Funds closed to trading on TEFAS are not scored.
Benzer fonlar nasıl seçiliyor? => How are similar funds chosen?
Aynı kategoride, son bir yılda fiyatı en benzer şekilde hareket eden, dalgalanması ve varlık dağılımı en yakın fonlar seçiliyor. Getirinin yüksekliği bu seçimi etkilemiyor. => We pick funds in the same category whose price moved most alike over the last year and whose volatility and asset mix are closest. How high the return is does not affect the choice.
Hata görürseniz => If you spot an error
Verileri kaynaktan geldiği gibi alıyor, belirgin kayıt hatalarını ayıklıyoruz. Yine de hata olabilir. İşlem yapmadan önce TEFAS’tan ya da aracı kurumunuzdan kontrol edin. => We take the data as it comes from the source and filter out obvious recording errors. Mistakes are still possible. Check with TEFAS or your broker before you trade.
Kısaca => In short
İletişim => Contact
Soru, öneri ve hata bildirimleri için: => For questions, suggestions and error reports:
Bize yazarsanız => If you write to us
Bize e-posta gönderdiğinizde e-posta adresiniz ve mesajınız bize ulaşıyor. Bunları yalnızca size yanıt vermek ve bildirdiğiniz konuyla ilgilenmek için kullanıyoruz. => When you send us an e-mail, we receive your e-mail address and your message. We use them only to reply to you and to look into the matter you raised.
Mesajlar Cloudflare üzerinden Gmail’deki posta kutumuza iletiliyor. Silinmesini isterseniz aynı adrese yazmanız yeterli. => Messages are forwarded through Cloudflare to our Gmail inbox. If you want them deleted, just write to the same address.
Üyelik yok; adınızı, e-postanızı ya da telefonunuzu istemiyoruz. => There is no sign-up; we do not ask for your name, e-mail or phone number.
Portföyünüz ve favorileriniz yalnızca sizin tarayıcınızda duruyor, bize gelmiyor. => Your portfolio and favourites stay only in your browser and are not sent to us.
Reklam ve ziyaret ölçüm aracı kullanmıyoruz. => We use no advertising or visitor tracking tools.
Tarayıcınızda saklananlar => What is stored in your browser
Favori fonlarınız, Portföyüm sayfasına yazdıklarınız, dil ve görünüm seçiminiz tarayıcınızın yerel deposunda tutuluyor. Bunları biz göremiyoruz. => Your favourite funds, what you enter on the My portfolio page and your language and display choices are kept in your browser’s local storage. We cannot see them.
Tarayıcı verilerini temizlediğinizde bu bilgiler silinir. Portföyüm sayfasındaki yedekleme ile bir kopyasını alabilirsiniz. => Clearing your browser data deletes them. You can keep a copy with the backup option on the My portfolio page.
Başka hizmetlere giden bilgiler => Information that reaches other services
Bir sayfayı açtığınızda tarayıcınız, sayfayı gösterebilmek için bazı hizmetlere bağlanıyor. Her internet sitesinde olduğu gibi bu hizmetler IP adresinizi, tarayıcı türünüzü ve bağlantı zamanını görebilir: => When you open a page, your browser connects to some services in order to display it. As with any website, these services can see your IP address, browser type and time of connection:
Sitenin barındırıldığı Cloudflare ve GitHub => Cloudflare and GitHub, which host the site
Yazı tipi için Google Fonts => Google Fonts, for the typeface
Grafik ve takvim araçları için cdnjs, jsDelivr ve unpkg => cdnjs, jsDelivr and unpkg, for the chart and calendar tools
Bu hizmetler sayfayı çalıştırmak için kullanılıyor ve kendi gizlilik kurallarına tabidir. Portföy bilgileriniz bu hizmetlere gönderilmiyor. => These services are used to run the page and have their own privacy rules. Your portfolio details are not sent to them.
Yalnızca siz isteyince gidenler => Sent only when you ask
Portföyüm sayfasında, günlük listemizde olmayan bir sembol yazarsanız ya da kripto eklerseniz fiyatını bulmak için sembolün kodu sunucumuza gönderiliyor. Adet ve tutar gönderilmiyor. => On the My portfolio page, if you enter a symbol that is not on our daily list or add a cryptocurrency, the symbol’s code is sent to our server to look up its price. Quantities and amounts are not sent.
Bir hatırlatmayı Google Takvim’e eklemek isterseniz hatırlatmanın metni ve tarihi Google’a iletiliyor. => If you choose to add a reminder to Google Calendar, its text and date are passed to Google.
KAP, TEFAS gibi dış bağlantılara tıkladığınızda o sitenin kuralları geçerli oluyor. => When you follow outside links such as KAP or TEFAS, that site’s rules apply.
Haklarınız => Your rights
6698 sayılı Kişisel Verilerin Korunması Kanunu’nun 11. maddesi, kişisel verilerinizle ilgili bilgi alma, düzeltme ve silme isteme hakkı veriyor. Tarayıcınızda duran bilgileri tarayıcı ayarlarından istediğiniz an kendiniz silebilirsiniz. => Article 11 of Türkiye’s Personal Data Protection Law No. 6698 gives you the right to request information about your personal data and to have it corrected or deleted. You can delete what is stored in your browser at any time from your browser settings.
Değişiklikler => Changes
İleride üyelik ya da reklam eklenirse bu sayfa önceden güncellenecek ve gerekiyorsa onayınız istenecek. => If sign-up or advertising is added in the future, this page will be updated beforehand and your consent will be requested where required.
Son değişiklik: 29 Aralık 2026 => Last changed: 29 December 2026
3 ay önce => 3 months ago,
6 ay önce => 6 months ago,
1 yıl önce => 1 year ago,
3 yıl önce => 3 years ago,
5 yıl önce => 5 years ago,
Ne kadar önce => How long ago
Yatırılan tutar (TL) => Amount invested (TL)
yatırsaydım bugün => invested would be worth
olurdu. => today.
Bir tutar yazın. => Enter an amount.
Enflasyon kadar artsaydı # TL olurdu. => Keeping up with inflation would have taken it to # TL.
Stopaj düşülmemiştir. Geçmiş getiri geleceği göstermez. => Before withholding tax. Past returns do not indicate future results.
Kiyasso Skoru (grubunda) => Kiyasso Score (in its group)
Kiyasso Skoru (kategorisinde) => Kiyasso Score (in its category)
1 yıldan fazla tutulursa #% => #% if held for more than 1 year
BES · ¤ => Pension · ¤
#. sırada => Ranked #
Ölçüt => Criterion
Fonun değeri => Fund's value
Puan => Score
Ağırlık => Weight
Puan, fonun => The score shows where the fund stands in the
grubundaki fonlar arasındaki yerini gösterir (# en üst sıradır). => group (# is the top rank).
Puan, fonun kendi kategorisindeki fonlar arasındaki yerini gösterir (# en üst sıradır). => The score shows where the fund stands among similar funds (# is the top rank).
Puan, fonun kendi kategorisindeki fonlar arasındaki yerini gösterir (# en üst sıradır). “—” olan ölçütün verisi henüz yok; ağırlığı diğerlerine dağıtılır. => The score shows where the fund stands among similar funds (# is the top rank). Criteria marked “—” have no data yet; their weight is shared among the others.
“—” olan ölçütün verisi henüz yok; ağırlığı diğerlerine dağıtılır. => Criteria marked “—” have no data yet; their weight is shared among the others.
Puana girmeyen bilgiler (son # yıl): oynaklık ¤, Sharpe oranı ¤. => Not part of the score (last year): volatility ¤, Sharpe ratio ¤.
Skor: # => Score: #
Skor => Score
En son => Latest
Diğer => Other

Dev.Tah. => Government bonds
His.Sen. => Turkish equities
Yab.His.Sen. => Foreign equities
Yab.BYF => Foreign ETFs
YF Kat.Pay. => Mutual fund units
GSYF => Venture capital funds
GYF => Real estate funds
Gir.Ser.Yatırımları => Venture capital investments
G.Menk.Sert. => Real estate certificates
Haz.Bon. => Treasury bills
ÖS Tahvil => Corporate bonds
Fin.Bon. => Commercial paper
VDMK => Asset-backed securities
Kam.Dış Borç. => Government eurobonds
ÖS Dış Borç. => Corporate eurobonds
Yab.ÖS Bor. => Foreign corporate bonds
Yab.Kamu Borç. => Foreign government bonds
Döv.Cins.Kam.İç Borç. => FX-denominated government bonds
Repo => Repo
Ters Repo => Reverse repo
TPP => Takasbank money market
BPP => Exchange money market
BİST Tah.İşl.Paz.Alım => BIST committed deals (buy)
BİST Tah.İşl.Paz.Satım => BIST committed deals (sell)
Mevd.(TL) => TL deposits
Mevd.(Döviz) => FX deposits
Mevd.(Altın) => Gold deposits
Kat.Hes.(TL) => TL participation accounts
Kat.Hes.(Döviz) => FX participation accounts
Kat.Hes.(Altın) => Gold participation accounts
Vad.İşl.Nak.Tem. => Futures cash collateral
Kıy.Maden => Precious metals
Kıy.Mad.Cins.BYF => Precious metal ETFs
Kıy.Mad.Cins.Kam.Borç. => Gold-backed government bonds
Kıy.Mad.Cins.Kam.Kira Sert. => Gold-backed government sukuk
Ö.S.Kira Sert. => Corporate sukuk
ÖS Y.Dışı Kira Sert. => Corporate sukuk (foreign)
Kam.Kira Sert. (TL) => Government sukuk (TL)
Kam.Kira Sert. (Döviz) => Government sukuk (FX)
Kam.Y.Dışı Kira Sert. => Government sukuk (foreign)

gg/aa/yyyy => dd/mm/yyyy
gg.aa.yyyy => dd.mm.yyyy
# aylık geçmişi dolmadığı için henüz puanlanmıyor => Not scored yet because it has less than # months of history
Kiyasso — Fonlar => Kiyasso — Funds
Yatırım Fonları => Mutual funds
Borsa Yatırım Fonları => Exchange-traded funds
Emeklilik Fonları => Pension funds
Tümü => All
Gönüllü => Voluntary
Zorunlu (OKS) => Auto-enrolment (OKS)
Devlet Katkısı => State contribution
TEFAS İşlem Durumu => TEFAS status
BEFAS İşlem Durumu => BEFAS status
Açık => Open
Kapalı => Closed
İşlem görüyor => Traded
İşlem görmüyor => Not traded
Portföy Yönetim Şirketi => Asset manager
Şemsiye Fon Türü => Umbrella type
Şemsiye fon türü => Umbrella type
Kategori => Category
İki Tarih Arası Getiri — Başlangıç => Return between two dates — start
İki Tarih Arası Getiri (%) => Return between two dates (%)
Bitiş => End
Hesapla => Calculate
← Normal Görünüme Dön => ← Back to normal view
Listeleme Ayarları — gösterilecek kolonlar => List settings — columns to show
Sıra No => No.
Grup Sırası => Group rank
Fon Türü (TEFAS) => Fund type (TEFAS)
Fon Türü (TEFAS): => Fund type (TEFAS):
BYF getirileri, TEFAS’ın da kullandığı gibi borsa fiyatından hesaplanır. => ETF returns are based on the market price, as TEFAS does.
“Kapalı” işaretli fonlar BEFAS’ta işlem görmüyor. Grup skoru ve sırası benzer fonlar arasındadır (grup adı: sıranın üzerine gelin ya da fon kartına bakın). => Funds marked “Closed” are not traded on BEFAS. Group score and rank are among similar funds (for the group name, hover over the rank or open the fund profile).
Yeni fon => New fund
Yeni => New
Filtreye uyan fon bulunamadı. => No funds match the filter.
« İlk => « First
‹ Önceki => ‹ Previous
Sonraki › => Next ›
Son » => Last »
#–# / # fon (Sayfa #/#) => #–# of # funds (page #/#)
Fon Kodu => Fund code
BIST Kodu => BIST code
TEFAS Kodu => TEFAS code
Grup Skoru => Group score
BEFAS’ta işlem görmüyor => Not traded on BEFAS
zorunlu (OKS) => auto-enrolment (OKS)
Dil / Language => Language
# fon (Sayfa # / #) => # funds (page # / #)
# fon (Sayfa #/#) => # funds (page #/#)
Lütfen başlangıç ve bitiş tarihlerini seçin. => Please choose the start and end dates.
Başlangıç tarihi bitiş tarihinden sonra olamaz. => The start date cannot be after the end date.
Filtreye uyan fon yok — önce filtreleri gevşetin. => No funds match the filter. Relax the filters first.
Hesaplanıyor… #/# => Calculating… #/#
Hesaplanıyor… #/# (bu işlem filtredeki fon sayısına göre biraz sürebilir) => Calculating… #/# (this may take a while depending on how many funds are in the filter)
Hesaplanıyor… => Calculating…
# fon için ¤ arası getiri hesaplandı. => Returns calculated for # funds between ¤.
Fon listesi yüklenemedi. => The fund list could not be loaded.

Kiyasso — Hareketler => Kiyasso — Movers
Bu sayfadaki hesaplamalar yalnızca TEFAS'a açık (alım-satıma açık) fonları baz alır. => Figures on this page cover only funds open for trading on TEFAS.
BYF fiyat hareketleri, TEFAS'ın da kullandığı gibi borsa fiyatından hesaplanır. TEFAS, BYF'ler için yatırımcı sayısı yayınlamadığından bu bölüm gösterilmez. => ETF price moves are based on the market price, as TEFAS does. Investor numbers are not shown because TEFAS does not publish them for ETFs.
BEFAS'ta işlem görmeyen emeklilik fonları da dahildir. Para akışı tahminidir: katkı payları, devlet katkısı, çıkışlar ve fonlar arası geçişler birlikte görünür. => Pension funds not traded on BEFAS are included. Money flow is an estimate: contributions, the state contribution, withdrawals and switches between funds appear together.
Kategori: => Category:
Tüm Kategoriler => All categories
Tüm kategoriler => All categories
Fiyat Hareketleri => Price moves
Fiyat Hareketleri (%) => Price moves (%)
Değişim => Change
Değişim (%) => Change (%)
Yatırımcı Sayısı Hareketleri => Investor number moves
Kişi => People
Para Akışı Hareketleri (TL) => Money flow moves (TL)
Tüm Fon Türleri => All fund types
▲ En Çok Artan # => ▲ Top # gainers
▼ En Çok Azalan # => ▼ Top # losers
▲ En Çok Yükselen # => ▲ Top # risers
▼ En Çok Düşen # => ▼ Top # fallers
Grup => Group
Tutarlılık => Consistency

BIST Endeks => BIST index
Bankacılık => Banking
Borçlanma Araçları => Debt instruments
Borçlanma Araçları (TL) => Debt instruments (TL)
Değişken => Flexible
Diğer Katılım => Other Islamic
Diğer Serbest => Other hedge funds
Döviz EUR ve Diğer => FX: EUR and other
Döviz USD => FX: USD
Emtia => Commodities
Eurobond ve Yabancı Tahvil => Eurobonds and foreign bonds
Fon Sepeti => Fund of funds
Gümüş => Silver
Hisse Senedi => Equity
Kira Sertifikası => Lease certificates (sukuk)
Kısa Vade => Short term
Kıymetli Madenler => Precious metals
Mutlak Get. & İst. Arb. => Absolute return & stat. arb.
Orta-Küçük Şirketler => Mid and small caps
Para Piyasası => Money market
Teknoloji Temalı => Technology
Tematik => Thematic
Temettü => Dividend
Yabancı => Foreign
Çoklu Varlık => Multi-asset
Özel => Private
Özel Sektör Borçlanma Araçları => Corporate debt instruments
Altın ve Kıymetli Maden => Gold and precious metals
Döviz Borçlanma => FX debt instruments
Karma => Mixed
Katılım => Islamic
Serbest => Hedge funds
Değişken – Atak/Dinamik => Flexible – growth
Değişken – Dengeli => Flexible – balanced
Değişken – Temkinli => Flexible – cautious
Değişken – Diğer => Flexible – other
OKS Değişken – Agresif => OKS flexible – aggressive
OKS Değişken – Atak/Dinamik => OKS flexible – growth
OKS Değişken – Dengeli => OKS flexible – balanced
OKS Değişken – Temkinli => OKS flexible – cautious
Altın Fonu => Gold fund
Gümüş Fonu => Silver fund
Hisse Senedi Yoğun => Equity-intensive
Yabancı Fon => Foreign fund
Hisse Senedi Fonu => Equity fund
Endeks Fon => Index fund
Katılım Fonu => Islamic fund
Fon Sepeti Fonu => Fund of funds
Değişken Fon => Flexible fund
Karma Fon => Mixed fund
Borçlanma Araçları Fonu => Debt instruments fund
Başlangıç Fonu => Initial fund
Başlangıç Katılım Fonu => Initial Islamic fund
Devlet Katkısı Fonu => State contribution fund
Katılım Katkı Fonu => Islamic state contribution fund
Katılım Standart Fon => Islamic standard fund
OKS Katılım Standart Fon => OKS Islamic standard fund
OKS Standart Fon => OKS standard fund
Standart Fon => Standard fund
Para Piyasası Fonu => Money market fund
Altın Katılım Fonu => Islamic gold fund
Katılım Hisse Senedi Fonu => Islamic equity fund
Katılım Değişken Fon => Islamic flexible fund
Kamu Yabancı Para (Döviz) Cinsinden Borçlanma Araç => Government FX debt instruments
Özel Sektör Borçlanma Araçları Fonu => Corporate debt fund
Kira Sertifikasi Katılım Fonu => Sukuk fund
Dış Borçlanma Araçları Fonu => Eurobond fund
Merkezi Alacağın Devri Fonu => Assigned receivables fund
Yaşam Döngüsü/Hedef Fon => Life-cycle / target fund
Kamu Borçlanma Araçları Fonu => Government debt fund
¤ Şemsiye Fonu => ¤

Kiyasso — Günün fon piyasası => Kiyasso — Turkish fund market today
Günün fon piyasası => Turkish fund market today
#% yükselen => #% up
#% düşen => #% down
¤ verileri => Data for ¤
# trilyon TL => TL #tn
#bn TL => TL #bn
# fon alım satıma açık => # open for trading
Toplam tutar, bazı fonlar başka fonlara yatırım yaptığı için bir miktar çift sayım içerir. => Total amounts include some double counting because certain funds invest in other funds.
Dolar/TL => USD/TL
Euro/TL => EUR/TL
Günün hareketleri => Today's movers
Yatırım => Mutual
En çok artanlar => Top gainers
En çok azalanlar => Top losers
Büyüklüğü # milyon TL’nin üzerindeki fonlar. => Funds larger than TL # million.
Tüm hareketler => All movers
Yükselen / düşen fon sayısı => Funds up / down
Gün => Day
Hafta => Week
Ay => Month
Yükselen => Up
Düşen => Down
Değişmeyen => Unchanged
# yatırım fonunun günlük fiyat değişimine göre. => Based on the daily price change of # mutual funds.
# yatırım fonunun haftalık fiyat değişimine göre. => Based on the weekly price change of # mutual funds.
# yatırım fonunun aylık fiyat değişimine göre. => Based on the monthly price change of # mutual funds.
# BYF’nin günlük fiyat değişimine göre. => Based on the daily price change of # ETFs.
# BYF’nin haftalık fiyat değişimine göre. => Based on the weekly price change of # ETFs.
# BYF’nin aylık fiyat değişimine göre. => Based on the monthly price change of # ETFs.
# emeklilik fonunun günlük fiyat değişimine göre. => Based on the daily price change of # pension funds.
# emeklilik fonunun haftalık fiyat değişimine göre. => Based on the weekly price change of # pension funds.
# emeklilik fonunun aylık fiyat değişimine göre. => Based on the monthly price change of # pension funds.
Her fon kendi kategorisiyle kıyaslanır. Büyüklüğü # milyon TL’nin üzerindeki yatırım fonları. => Each fund is compared with its own category. Mutual funds larger than TL # million.
Fonları karşılaştırın => Compare funds
Üç fona kadar getiri, risk ve ücret yan yana => Return, risk and fee side by side for up to three funds
Fon ağırlıklarını oynaklığa göre hesaplayın. => Calculate fund weights by volatility.
Portföyünüzü izleyin => Track your portfolio
Veriler yalnızca sizin cihazınızda kalır => Your data stays on your device

KAP Portföy Dağılım Raporları => KAP portfolio reports
KAP – Portföy Dağılım Raporları => KAP – Portfolio reports
KAP açılıyor… => Opening KAP…
Rapora dokununca KAP uygulaması açılırsa: bağlantıyı kopyalayın, tarayıcının adres çubuğuna yapıştırın. => If tapping the report opens the KAP app: copy the link and paste it into your browser's address bar.
Bağlantıyı kopyala => Copy link
Geçersiz bağlantı. => Invalid link.
Kopyalandı ✓ => Copied ✓
Şimdi adres çubuğuna dokunup yapıştırın ve açın. => Now tap the address bar, paste and open.
Bağlantıyı buradan kopyalayın: => Copy the link from here:

Fon kartını aç => Open fund profile
Fon kodu veya adı yazın… => Type a fund code or name…
Kiyasso — Fon Karşılaştırma => Kiyasso — Compare funds
Fon Karşılaştırma => Compare funds
Fonları seçin => Choose funds
En fazla # fon. Yatırım fonu, borsa yatırım fonu (BYF) ve emeklilik fonu birlikte karşılaştırılabilir. => Up to # funds. Mutual funds, exchange-traded funds (ETFs) and pension funds can be compared together.
Para birimi: => Currency:
Grafiğe ekle: => Add to chart:
Getiriler => Returns
Çerçeveli değer, o satırdaki en iyi sonuçtur. => The framed value is the best result in that row.
Risk — son # yıl => Risk — last year
TL fiyatlarla hesaplanır. Geçmişi yaklaşık # aydan kısa olan fonlarda gösterilmez. => Calculated from TL prices. Not shown for funds with less than about # months of history.
Maliyet ve alım satım => Costs and trading
“—” olan bilgiler TEFAS’ta yayınlanmıyor ya da henüz alınmadı. İşlemden önce güncel koşulları aracı kurumunuzdan kontrol edin. => Items marked “—” are not published on TEFAS or have not been collected yet. Check current terms with your broker before trading.
Büyüklük ve yatırımcı ilgisi => Size and investor interest
Para girişi, tedavüldeki pay sayısındaki değişimden bulunan bir tahmindir. => Money flow is an estimate based on the change in units outstanding.
Fonların son açıklanan dağılımı (%). => Latest published allocation of the funds (%).
Fonlar birbirine ne kadar benziyor? => How similar are the funds?
Çok benzeyen iki fonu birlikte tutmak riski az dağıtır. Birlikte hareket, son # yılın haftalık getirilerinden hesaplanır. => Holding two very similar funds spreads risk very little. Correlation is calculated from weekly returns over the last year.
Nasıl okunur? => How to read this
Dalgalanma: => Volatility:
günlük getirilerin yıllık oynaklığı. Yüksekse fonun fiyatı daha sert iner çıkar. => annualised volatility of daily returns. The higher it is, the more sharply the price moves.
En büyük düşüş: => Largest fall:
fiyatın gördüğü bir tepeden sonraki en derin kayıp. => the deepest loss after a price peak.
Sharpe oranı: => Sharpe ratio:
TLREF (gecelik faiz) üzerindeki getirinin dalgalanmaya oranı. Yüksek olması, alınan riske göre daha iyi getiri demektir; eksi olması fonun TLREF'in altında kaldığını gösterir. => return above TLREF (the Turkish overnight rate) divided by volatility. Higher means a better return for the risk taken; negative means the fund returned less than TLREF.
Birlikte hareket (korelasyon): => Correlation:
#'e yakınsa fonlar aynı yönde hareket eder, #'a yakınsa ilişkileri zayıftır, eksi ise ters yönde hareket ederler. => close to #, the funds move in the same direction; close to #, they are weakly related; negative, they move in opposite directions.
Dağılım benzerliği: => Allocation similarity:
varlık sınıflarının ortak yüzdesi. Aynı hisseleri tuttukları anlamına gelmez. => the shared percentage of asset classes. It does not mean they hold the same shares.
• BYF getirileri borsa fiyatından, diğer fonlarınki açıklanan pay fiyatından hesaplanır. => • ETF returns are based on the market price; other funds use the published unit price.
• Grafikteki yüzdeler, fiyat yuvarlaması nedeniyle tablodan # puan kadar farklı olabilir. => • Percentages on the chart may differ from the table by up to # points because of price rounding.
• Geçmiş getiri gelecekteki getirinin göstergesi değildir. Bu sayfa yatırım tavsiyesi değildir. Veriler TEFAS'tan alınır. => • Past returns are not an indicator of future returns. This page is not investment advice. Data comes from TEFAS.
Bu fonun verisi bulunamadı: ¤ => No data found for this fund: ¤
Eşleşen fon yok. => No matching fund.
¤ yılı => Year ¤
TEFAS risk değeri => TEFAS risk level
# en düşük, # en yüksek => # lowest, # highest
Dalgalanma (yıllık) => Volatility (annual)
düşük olması daha sakin => lower means calmer
tepeden dibe kayıp => peak-to-trough loss
Sharpe oranı => Sharpe ratio
riske göre getiri => return for the risk taken
En kötü ay => Worst month
En iyi ay => Best month
Artıda kapanan ay => Positive months
son # tam ay => last # full months
¤ iş günü => ¤ business days
¤ açık => ¤ open
¤ kapalı => ¤ closed
Yıllık ücret => Annual fee
emeklilik fonunda fon işletim gideri, diğerlerinde yönetim ücreti => operating expense for pension funds, management fee for others
yönetim ücreti => management fee
Kazançtan stopaj => Withholding tax on gains
BES kuralları => Pension system rules
(# yıldan fazla tutulursa #%) => (#2% if held for more than # year)
Nereden alınır? => Where to buy
emirden fon payına => from order to fund units
emirden paraya => from order to cash
Borsa (hisse gibi) => Exchange (like a share)
TEFAS’a açık => Open on TEFAS
TEFAS’a açık değil => Not open on TEFAS
BEFAS’a açık => Open on BEFAS
BEFAS’a kapalı => Not open on BEFAS
son # ay, bu ay dahil => last # months, including this month
¤ ne oldu? => What happened to ¤?
¤ fonunu çıkar => Remove ¤
#. fon => Fund #
#. fon (isteğe bağlı) => Fund # (optional)
#. yatırım fonu => Mutual fund #
#. yatırım fonu (isteğe bağlı) => Mutual fund # (optional)
#. BYF => ETF #
#. BYF (isteğe bağlı) => ETF # (optional)
#. emeklilik fonu => Pension fund #
#. emeklilik fonu (isteğe bağlı) => Pension fund # (optional)
işleme kapalı => closed to trading
Tasfiyede => In liquidation
tasfiyede => in liquidation
Tasfiye kararı => Liquidation decision
Tasfiye duyurusu => Liquidation notice
Tasfiye edildi => Liquidated
tasfiye edildi => liquidated
#% (# yıldan fazla tutulursa #%) => #% (#3% if held for more than #2 year)
Borsa => Exchange
borsa fiyatının pay değerinden farkı => difference between market price and net asset value
Tür / kategori => Type / category
Emeklilik fonu çeşidi => Pension plan type
Toplam fon değeri => Total fund value
Net para girişi => Net inflow
kendi grubundaki fonlar arasında, # üzerinden => among funds in its group, out of #
yeterli ortak geçmiş yok => not enough shared history
çok benzer => very similar
az benzer => slightly similar
benzer => similar
orta => moderate
ilişki zayıf => weakly related
ters yönlü => opposite direction
Birlikte hareket => Correlation
Dağılım benzerliği => Allocation similarity
¤ – ¤ arasında her fona ¤ yatırılsaydı. => If ¤3 had been invested in each fund between ¤1 and ¤2.
¤ – ¤ arasında her fona ¤ yatırılsaydı. ¤ => If ¤3 had been invested in each fund between ¤1 and ¤2. ¤4
¤ fonunun ¤verisi bu tarihte başladığı için karşılaştırma buradan başlıyor. => The comparison starts here because ¤1 data begins on this date.
Grafik yüklenemedi. => The chart could not be loaded.
Karşılaştırmak için en az bir fon daha ekleyin. => Add at least one more fund to compare.
Emeklilik fonları ile diğer fonları karşılaştırıyorsunuz. Emeklilik fonu getirilerine devlet katkısı ve sözleşme kesintileri dahil değildir; para çekme koşulları ve vergisi de farklıdır. Yatırım fonu ve BYF getirileri stopajdan öncedir. => You are comparing pension funds with other funds. Pension fund returns exclude the state contribution and contract charges; withdrawal terms and taxes also differ. Mutual fund and ETF returns are before withholding tax.
Fon listesi yüklenemedi. Sayfayı yenileyin. => The fund list could not be loaded. Refresh the page.
Örnek: => Example:
Altın: yatırım fonu / BYF / emeklilik => Gold: mutual fund / ETF / pension

Kiyasso Skoru — Fon kategorilerine göre => Kiyasso Score — By fund category
Kiyasso Skoru nasıl hesaplanıyor? => How is the Kiyasso Score calculated?
Her fon yalnızca kendi grubundaki fonlarla kıyaslanır; #'e yakın skor, grubunun üst sıralarında olduğunu gösterir. Ağırlıklar: riske göre düzeltilmiş getiri #% (# yıl #% # yıl #%), istikrar #% son # ay getirisi #% en büyük düşüş #% ücret #% => Each fund is compared only with funds in its own group; a score close to # means it is near the top of its group. Weights: risk-adjusted return #% (# year #%, # years #%), consistency #%, last #-month return #%, largest fall #%, fee #%.
Her fon yalnızca kendi grubundaki fonlarla kıyaslanır; #'e yakın skor, grubunun üst sıralarında olduğunu gösterir. Ağırlıklar: riske göre düzeltilmiş getiri #% (# yıl #%, # yıl #%), istikrar #%, son # ay getirisi #%, en büyük düşüş #%, ücret #%. => Each fund is compared only with funds in its own group; a score close to # means it is near the top of its group. Weights: risk-adjusted return #% (# year #%, # years #%), consistency #%, last #-month return #%, largest fall #%, fee #%.
# aylık geçmişi dolmamış fonlar puanlanmaz. Emeklilik fonları benzer fon türlerine ve değişken fonlarda risk düzeyine göre gruplanır; OKS değişken fonları ayrı tutulur. => Funds with less than # months of history are not scored. Pension funds are grouped by similar fund types and, for flexible funds, by risk level; OKS flexible funds are kept separate.
Skor geçmiş performansı özetler; gelecekteki getiriyi garanti etmez ve yatırım tavsiyesi değildir. => The score summarises past performance; it does not guarantee future returns and is not investment advice.
(# fon) => (# funds)
# fon => # funds
Skoru en yüksek # => # highest scores
Skoru en düşük # => # lowest scores

Portföy Optimizasyonu: Fon Ağırlığı Hesaplama | Kiyasso => Portfolio Optimization: Fund Weight Calculation | Kiyasso
# ile # arasında fon seçin. Fiyat oynaklığına göre hesaplanan ağırlıklar, eşit dağılımla yan yana gösterilir. => Choose between # and # funds. The weights calculated from price volatility are shown next to an equal split.
Hesap nasıl yapılıyor? => How is this calculated?
Burada yer alan yatırım bilgi, yorum ve tavsiyeleri yatırım danışmanlığı kapsamında değildir. Yatırım danışmanlığı hizmeti, yetkili kuruluşlar tarafından kişilerin risk ve getiri tercihleri dikkate alınarak kişiye özel sunulmaktadır. Burada yer alan yorum ve tavsiyeler ise genel niteliktedir. Bu tavsiyeler mali durumunuz ile risk ve getiri tercihlerinize uygun olmayabilir. Bu nedenle, sadece burada yer alan bilgilere dayanılarak yatırım kararı verilmesi beklentilerinize uygun sonuçlar doğurmayabilir. => The investment information, comments and recommendations here are not part of investment advisory services. Investment advisory services are provided by authorised institutions and tailored to the individual, taking into account their risk and return preferences. The comments and recommendations here are general in nature. These recommendations may not suit your financial situation or your risk and return preferences. For this reason, making an investment decision based solely on the information here may not produce results that match your expectations.
Son # yılda fiyatı çok dalgalanan fonun ağırlığı daha düşük, az dalgalananın daha yüksek çıkar. İkiden fazla fonda, fonların birlikte ne kadar dalgalandığı da hesaba girer. Bir fonun ağırlığı #%’i geçmez. Geçmiş veriler geleceğin göstergesi değildir. => Funds whose price moved a lot over the past year get a lower weight; those that moved less get a higher one. With more than two funds, how much they move together also counts. No fund's weight goes above #2%. Past data does not predict the future.
Hesaplama sonucu => Calculation result
Oynaklığa göre => By volatility
Eşit dağılım => Equal split
Bu hesap yalnızca son # yılın fiyat oynaklığını kullanır. Getiriyi, ücreti ve kişisel durumunuzu dikkate almaz. => This calculation uses only price volatility over the past year. It does not consider returns, fees or your personal circumstances.
Fonların kendi kategorisindeki yerini görün. => See where funds stand in their own category.
Kiyasso Skoru sayfası => Kiyasso Score page
Kiyasso Skoru sayfasına gidin => Go to the Kiyasso Score page
Geçmiş verilere dayanır, alım satım önerisi değildir. => Based on past data; not buy or sell advice.
Devam etmeden önce okuyun => Please read before you continue
Okudum, devam et => I have read this, continue
Ana sayfaya dön => Back to the home page
Uyarı => Notice
yatırım fonu => mutual fund
emeklilik fonu => pension fund
¤: bu türde böyle bir fon bulunamadı. => ¤: no such fund of this type.
¤: fiyat verisi bulunamadı. => ¤: no price data found.
¤: fiyatı ¤ tarihinden beri güncellenmediği için eklenemiyor. => ¤: cannot be added because its price has not been updated since ¤.
¤: ilk fiyatı ¤. Hesap için en az # yıllık geçmiş gerekiyor. => ¤: first price on ¤. The calculation needs at least # year of history.
¤: son # yılda fiyatında olağan dışı bir sıçrama var (pay bölünmesi, kâr dağıtımı veya büyük bir kayıp olabilir). Güvenilir hesap yapılamadığı için eklenemiyor. => ¤: its price made an unusual jump in the last year (possibly a unit split, a distribution or a large loss). It cannot be added because a reliable calculation is not possible.
Eşleşen ¤ yok. => No matching ¤.
Bu fonların ortak fiyat günleri hesap için yeterli değil. => These funds do not share enough price dates for the calculation.
¤: fiyatı son # yılda hiç değişmediği için hesap yapılamıyor. => ¤: cannot be calculated because its price has not changed in the last year.
Hesap için en az bir fon daha ekleyin. => Add at least one more fund to calculate.

Kiyasso — Piyasa Görünümü => Kiyasso — Market overview
Piyasa Görünümü => Market overview
Fon grubu => Fund group
Kırılım => Breakdown
Alt kategori => Sub-category
Alt Kategori => Sub-category
Fon kapsamı => Funds covered
TEFAS'ta işlem gören => Traded on TEFAS
Tüm fonlar => All funds
Tüm Fonlar => All funds
Tüm BYF'ler => All ETFs
tüm fonlar => all funds
tüm BYF'ler => all ETFs
tüm emeklilik fonları => all pension funds
gönüllü => voluntary
devlet katkısı => state contribution
Para birimi => Currency
BYF'ler TEFAS'ın fon türlerine göre gruplanır. Fiyat hareketi borsa fiyatından hesaplanır. BYF'ler yatırım fonlarından ayrı tutulur; iki grup birbirine eklenmez. => ETFs are grouped by TEFAS fund type. Price moves are based on the market price. ETFs are kept separate from mutual funds; the two groups are not added together.
BEFAS'ta işlem görmeyen emeklilik fonları da dahildir. Emeklilik fonları yatırım fonlarından ayrı tutulur; gruplar birbirine eklenmez. => Pension funds not traded on BEFAS are included. Pension funds are kept separate from mutual funds; the groups are not added together.
Dönem (takvime göre) => Period (calendar)
Bu hafta => This week
Bu ay => This month
Geçen hafta => Last week
Geçen ay => Last month
Para akışı => Money flow
bazında net giriş/çıkış (tahmini) => – net inflow/outflow (estimate)
¤ bazında net giriş/çıkış (tahmini) => Net inflow/outflow by ¤ (estimate)
Fiyat hareketi => Price move
Fon büyüklüğüne göre ağırlıklı ortalama getiri; medyan ayrıca gösterilir => Average return weighted by fund size; the median is shown separately
Fiyat hareketi — dönem karşılaştırması => Price move — comparison of periods
Seçili kırılım ve para birimine göre, tüm dönemler yan yana => All periods side by side for the selected breakdown and currency
Günlük net para akışı — son # işlem günü => Daily net money flow — last # trading days
Çubuklar kategorilere göre, çizgi net toplam. Alttaki isimlere tıklayarak kategorileri gizleyebilirsiniz. => Bars show categories, the line shows the net total. Click the names below to hide categories.
Nasıl hesaplanıyor? => How is this calculated?
= (tedavüldeki pay sayısındaki değişim) × fiyat. Toplam değerdeki (fon büyüklüğü) değişim kullanılmaz, çünkü o fiyat artışını da içerir. Bu bir => = (change in units outstanding) × price. The change in total value (fund size) is not used because it also includes price gains. This is an
tahmindir => estimate
; TEFAS'ın resmi net akış verisi değildir. USD akışı, TL akışının o günkü USD kuruna bölünmesiyle bulunur. => , not official TEFAS flow data. The USD flow is the TL flow divided by that day's USD rate.
= dönem başı fiyatından son fiyata değişim. Kategori değeri, fonların dönem başı büyüklüğüne göre ağırlıklı ortalamadır. USD getirisi = (# + TL getiri) × (başlangıç kuru ÷ son kur) − #. => = change from the starting price to the latest price. The category figure is an average weighted by fund size at the start of the period. USD return = (# + TL return) × (starting rate ÷ latest rate) − #.
Dönemler takvime göredir: => Periods follow the calendar:
Günlük = son işlem günü; Bu hafta = pazartesiden bugüne; Bu ay = ayın başından bugüne. Dönem başı referansı, dönemden önceki son işlem gününün kapanışıdır. Haftanın/ayın ilk günlerinde dönem kısa olacağından "Geçen hafta" / "Geçen ay" sekmeleri tam dönemleri gösterir. => Daily = last trading day; This week = Monday to today; This month = start of the month to today. The reference is the close of the last trading day before the period. As periods are short early in the week or month, the "Last week" and "Last month" tabs show full periods.
• Yeni kurulan veya bir önceki gün verisi bulunmayan fonların akışı hesaba katılmaz. => • Flows of new funds, or funds with no data for the previous day, are not counted.
BYF'lerde => For ETFs,
fiyat hareketi, TEFAS'ın da kullandığı gibi borsa fiyatından hesaplanır (borsa fiyatı olmayan BYF'ler fiyat hareketine katılmaz). Para akışı yine tedavüldeki pay sayısındaki değişim × birim pay değeridir. BYF'lerde pay oluşturma/geri alma büyük bloklar hâlinde yapıldığı için günlük akışlar dalgalı görünebilir. => price moves are based on the market price, as TEFAS does (ETFs without a market price are left out). Money flow is again the change in units outstanding × net asset value per unit. Because ETF units are created and redeemed in large blocks, daily flows may look uneven.
Emeklilik fonlarında => For pension funds,
para akışı; katkı paylarını, devlet katkısını, sistemden çıkışları ve katılımcıların fonlar arası geçişlerini birlikte içerir. Bir fon türünden çıkan para başka bir emeklilik fonuna geçmiş olabilir. => money flow includes contributions, the state contribution, withdrawals and participants' switches between funds. Money leaving one fund type may have moved to another pension fund.
Net para akışı (¤) => Net money flow (¤)
dönem başı büyüklüğün ¤ => ¤ of size at the start of the period
Fiyat hareketi (ağırlıklı) => Price move (weighted)
En çok giriş => Largest inflow
giriş yok => no inflow
En çok çıkış => Largest outflow
çıkış yok => no outflow
BYF sayısı => Number of ETFs
Fon sayısı => Number of funds
# işlem günü => # trading days
1 işlem günü => 1 trading day
Net akış => Net flow
Büyüklüğe oranı => Share of size
Fon büyüklüğü (¤) => Fund size (¤)
Ağırlıklı => Weighted
Medyan => Median
medyan ¤ => median ¤
Net toplam => Net total
USD kuru verisi bulunamadığı için USD değerleri gösterilemiyor. => USD values cannot be shown because exchange rate data is missing.
USD kuru en son ¤ tarihine kadar güncel; sonraki günler için son kur sabit kabul edildi. USD değerleri bu yüzden yaklaşıktır. => The USD rate is up to date only until ¤; the last rate is used for later days, so USD values are approximate.
Kapalı fonlar (tasfiye/alım-satıma kapalı) dahil: büyük çıkışlar çoğunlukla bu fonlardan gelebilir. => Includes closed funds (in liquidation or closed to trading): large outflows may mostly come from these.
TEFAS fon türü => TEFAS fund type

Fon ekle (kod veya isim)… => Add a fund (code or name)…
Takvimden seç => Choose from calendar
Vade gününü takvime ekle (iPhone, Outlook, Mac, Google) => Add the maturity date to your calendar (iPhone, Outlook, Mac, Google)
Google Takvim'de aç => Open in Google Calendar
Kiyasso — Portföyüm => Kiyasso — My portfolio
Toplam Portföy => Total portfolio
Toplam değer => Total value
bugün => today
Dolar karşılığı => Value in USD
Euro karşılığı => Value in EUR
Günlük değişim: fiyat hareketleri ve faiz tahakkuku (kriptoda son # saat); kur etkisi hariç. => Daily change: price moves and accrued interest (last # hours for crypto), excluding exchange rate effects.
Para birimi, kripto ve altın => Currency, crypto and gold
Henüz varlık eklenmedi. => No assets added yet.
Varlık sınıfına göre dağılım => Allocation by asset class
Para birimi, kripto ve altın dağılımı => Allocation by currency, crypto and gold
TL varlıklar ve altın · günlük kazanç/kayıp => TL assets and gold · daily gain/loss
TL cinsi varlığınız ya da altınınız yok. => You have no TL assets or gold.
Günlük toplam => Daily total
YP (döviz) varlıklar ve kripto · günlük kazanç/kayıp => Foreign currency assets and crypto · daily gain/loss
Döviz cinsi varlığınız ya da kriptonuz yok. => You have no foreign currency assets or crypto.
Mevduat => Deposits
Yerli Hisse / BYF => Turkish shares / ETFs
Yerli Hisse/BYF => Turkish shares/ETFs
Yabancı Hisse / ETF => Foreign shares / ETFs
Yabancı Hisse/ETF => Foreign shares/ETFs
Tahvil / Bono => Bonds / bills
Tahvil/Bono => Bonds/bills
Kripto => Crypto
Portföyünüz boş. Yukarıdan bir fon arayıp ekleyebilirsiniz. => Your portfolio is empty. Search for a fund above to add it.
Portföyün Güncel Değeri => Current portfolio value
Bir Önceki Güne Göre Değişim => Change from the previous day
Bir Önceki Güne Göre Değişim (%) => Change from the previous day (%)
Fon Bazında Günlük Kazanç/Kayıp => Daily gain/loss by fund
Portföyün Son Tarihli Varlık Dağılımı => Latest asset allocation of the portfolio
Portföyün Son Tarihli Risk Derecesi => Latest risk level of the portfolio
Vadesiz => Demand
hesap ve nakit için yalnızca tutarı ve para cinsini girin (TL, USD ya da EUR); faiz hesaplanmaz. => account or cash: enter only the amount and currency (TL, USD or EUR); no interest is calculated.
Vadeli => Time
hesapta ana para, para cinsi, yıllık brüt faiz ve vade tarihlerini girin; faiz, stopaj ve vade sonu bakiyesi otomatik hesaplanır (ana para × faiz × gün / #). Stopaj oranı, hesabın açılış tarihine ve vadesine göre otomatik seçilir; farklıysa "Stopaj %" kutusuna kendiniz yazabilirsiniz. => deposit: enter the principal, currency, gross annual interest and dates; interest, withholding tax and the balance at maturity are calculated automatically (principal × rate × days / #). The withholding tax rate is chosen from the opening date and term; if yours differs, type it in the "Withholding tax %" box.
+ Mevduat ekle => + Add deposit
Şu üç bilgiden herhangi ikisini girmeniz yeter, üçüncüsü hesaplanır: nominal (adet), ödediğiniz toplam tutar (aracı kurumun işlem onayında yazan tutar), ortalama maliyet (# nominal başına fiyat, örn. #). Kuponlu tahvilde yıllık kupon oranını ve kupon sıklığını da girin. Hesaplar, vadeye kadar elde tutulacağı varsayımıyla yapılır; "tahakkuk değeri", maliyetten vade sonuna doğrusal ilerleyen değerdir (piyasa fiyatı değildir). Stopaj oranı alış tarihine göre seçilir, farklıysa kendiniz yazabilirsiniz. => Enter any two of these three and the third is calculated: nominal (quantity), total amount paid (as on your broker's confirmation), average cost (price per # nominal, e.g. #). For coupon bonds, also enter the annual coupon rate and frequency. Calculations assume you hold to maturity; the "accrued value" moves in a straight line from cost to maturity (it is not a market price). The withholding tax rate is chosen from the purchase date; you can type a different one.
+ Tahvil / bono ekle => + Add bond / bill
Hisse kodunu ve adedi girin. Kapanış, bir önceki iş gününün Borsa İstanbul kapanış fiyatıdır. Ortalama maliyet (birim alış fiyatı) isteğe bağlıdır; girerseniz kâr/zarar hesaplanır. => Enter the ticker and quantity. The close is the Borsa Istanbul closing price of the previous business day. Average cost (purchase price per share) is optional; if you enter it, profit/loss is calculated.
+ Hisse / BYF ekle => + Add share / ETF
Hisse kodunu ve adedi girin. Kapanış, son tamamlanan ABD seansının resmi kapanış fiyatıdır (after-market değil). Ortalama maliyet ($) isteğe bağlıdır; girerseniz kâr/zarar hesaplanır. TL karşılığı güncel TCMB döviz alış kuruyla bulunur. => Enter the ticker and quantity. The close is the official closing price of the last completed US session (not after-market). Average cost ($) is optional; if you enter it, profit/loss is calculated. The TL value uses the current Central Bank (TCMB) buying rate.
+ Hisse / ETF ekle => + Add share / ETF
Kripto kodunu (BTC, ETH gibi) ve miktarı girin; ondalık için virgül kullanın, örneğin # Ortalama maliyet (# birimin alış fiyatı) isteğe bağlıdır; TL ya da USD olarak girebilirsiniz. Fiyatlar dolar cinsindendir, TL karşılığı TCMB döviz alış kuruyla bulunur; alım satım yaptığınız platformun fiyatından biraz farklı olabilir. Vergi hesaba katılmaz. => Enter the crypto code (such as BTC or ETH) and amount; use a point for decimals, for example #. Average cost (purchase price of # unit) is optional; you can enter it in TL or USD. Prices are in US dollars and the TL value uses the Central Bank (TCMB) buying rate; they may differ slightly from the platform you trade on. Taxes are not included.
Kripto kodunu (BTC, ETH gibi) ve miktarı girin; ondalık için virgül kullanın, örneğin #. Ortalama maliyet (# birimin alış fiyatı) isteğe bağlıdır; TL ya da USD olarak girebilirsiniz. Fiyatlar dolar cinsindendir, TL karşılığı TCMB döviz alış kuruyla bulunur; alım satım yaptığınız platformun fiyatından biraz farklı olabilir. Vergi hesaba katılmaz. => Enter the crypto code (such as BTC or ETH) and amount; use a point for decimals, for example #. Average cost (purchase price of # unit) is optional; you can enter it in TL or USD. Prices are in US dollars and the TL value uses the Central Bank (TCMB) buying rate; they may differ slightly from the platform you trade on. Taxes are not included.
+ Kripto ekle => + Add crypto
Altının türünü seçin; gram altında gramı, çeyrek, yarım, tam ve ata altında adedi girin. Ortalama maliyet (# gramın ya da # adedin alış fiyatı) isteğe bağlıdır; girerseniz kâr/zarar hesaplanır. Fiyatlar piyasa göstergesidir; kuyumcunun ya da bankanın alış fiyatı bundan farklı olabilir. => Choose the type of gold; enter grams for gram gold and the number of coins for quarter, half, full and Ata coins. Average cost (purchase price of # gram or # coin) is optional; if you enter it, profit/loss is calculated. Prices are market indications; a jeweller's or bank's buying price may differ.
+ Altın ekle => + Add gold
Yedekleme => Backup
Fon, mevduat, tahvil, hisse, kripto ve altın bilgileriniz yalnızca bu cihazda, bu tarayıcıda saklanır; başka bir cihazda görünmez ve tarayıcı verisi silinirse kaybolur. Yedek dosyası alıp başka cihaza veya tarayıcıya yükleyebilirsiniz. Favori fonlarınız da yedeğe eklenir. => Your fund, deposit, bond, share, crypto and gold details are stored only in this browser on this device; they do not appear on other devices and are lost if browser data is cleared. You can save a backup file and load it on another device or browser. Your favourite funds are included too.
⬇ Yedek al => ⬇ Save backup
⬆ Yedekten yükle => ⬆ Load backup
Bu portföy sadece bu cihazda/tarayıcıda saklanır — başka bir cihazda görünmez. Fon Fiyatı, Risk Değeri ve Varlık Dağılımı bilgileri günlük olarak güncellenir; siz sadece Fon Pay Adedi'ni giriyorsunuz. => This portfolio is stored only on this device and browser; it does not appear on other devices. Fund price, risk level and asset allocation are updated daily; you only enter the number of units.
Fon Fiyatı => Fund price
Fon Pay Adedi => Units held
Günlük Değişim (%) => Daily change (%)
Toplam Değer (TL) => Total value (TL)
Toplam Değer (USD) => Total value (USD)
Toplam Değer (EUR) => Total value (EUR)
Portföy İçindeki Ağırlığı (%) => Weight in portfolio (%)
Düşük Riskli => Low risk
Orta Riskli => Medium risk
Yüksek Riskli => High risk
Emeklilik fonları portföye eklenemez: ¤ => Pension funds cannot be added to the portfolio: ¤
Bu fonu kartındaki “Favorilere ekle” düğmesiyle favorilerinize ekleyebilirsiniz. => You can add this fund to your favourites with the “Add to favourites” button on its profile.
Bu fon zaten portföyünüzde bulunuyor: ¤ => This fund is already in your portfolio: ¤
Canlı fiyat sorgusu bu adreste çalışmıyor => Live price lookup does not work at this address
Fiyat alınamadı => Price unavailable
Fiyat alınamadı (bağlantı hatası) => Price unavailable (connection error)
Gram => Gram
gram => grams
adet => pcs
Çeyrek => Quarter coin
Yarım => Half coin
Tam => Full coin
Ata => Ata coin
Çeyrek altın => Quarter coin
Yarım altın => Half coin
Tam altın => Full coin
Ata altın => Ata coin
Takvime ekle => Add to calendar
Tür => Type
Tutar / Ana Para => Amount / principal
Para => Currency
Faiz (% yıllık) => Interest (% per year)
Vade Başlangıç => Start date
Vade Bitiş => Maturity date
@portfoyum Gün => Days
Brüt Faiz => Gross interest
Net Faiz => Net interest
Vade Sonu Net Bakiye => Net balance at maturity
Güncel Değer => Current value
Kalan Gün => Days left
Hatırlatıcı => Reminder
Ad / ISIN => Name / ISIN
Nominal / Adet => Nominal / quantity
Ödenen Tutar => Amount paid
Ort. Maliyet (# nom.) => Avg. cost (per # nom.)
Ort. Maliyet (₺) => Avg. cost (₺)
Ort. Maliyet ($) => Avg. cost ($)
Ort. Maliyet => Avg. cost
Alış Tarihi => Purchase date
Vade Tarihi => Maturity date
Kupon % (yıllık) => Coupon % (annual)
Kupon Sıklığı => Coupon frequency
Vadeye Kalan Gün => Days to maturity
Brüt Kazanç => Gross gain
Net Kazanç => Net gain
Vade Sonu Net Geri Dönüş => Net proceeds at maturity
Net Yıllık Basit % => Net annual simple %
Net Yıllık Bileşik % => Net annual compound %
Tahakkuk Değeri => Accrued value
İskontolu bono => Discount bill
Kuponlu tahvil => Coupon bond
örn. TRB#T# => e.g. TRB#T#
örn. # => e.g. #
otomatik => automatic
#% (otomatik) => #% (automatic)
Hisse Kodu => Ticker
Hisse Adı => Name
Adet => Quantity
Önceki İş Günü Kapanış (₺) => Previous close (₺)
Önceki İş Günü Kapanış ($) => Previous close ($)
Toplam Değer (₺) => Total value (₺)
Toplam Değer ($) => Total value ($)
Günlük Kâr/Zarar (₺) => Daily profit/loss (₺)
Günlük Kâr/Zarar ($) => Daily profit/loss ($)
Maliyet Toplamı (₺) => Total cost (₺)
Maliyet Toplamı ($) => Total cost ($)
Maliyet Toplamı => Total cost
Kâr/Zarar (₺) => Profit/loss (₺)
Kâr/Zarar ($) => Profit/loss ($)
Kâr/Zarar (%) => Profit/loss (%)
Kâr/Zarar => Profit/loss
isteğe bağlı => optional
Kripto Kodu => Crypto code
Kripto Adı => Name
Miktar => Amount
Maliyet Para => Cost currency
Fiyat ($) => Price ($)
Fiyat (₺) => Price (₺)
Fiyat => Price
Son # Saat (%) => Last # hours (%)
Son # Saat Kâr/Zarar ($) => Last #-hour profit/loss ($)
Gram / Adet => Grams / pieces
Henüz kayıt yok. Aşağıdaki düğmeyle ekleyebilirsiniz. => Nothing here yet. Use the button below to add one.
Vade doldu => Matured
Fiyat aranıyor… => Looking up price…
Fiyat bulunamadı => Price not found
Vadesiz ¤ => Demand ¤
Vadeli ana para ¤ => Time deposit principal ¤
Ana para ¤ => Principal ¤
Net faiz ¤ => Net interest ¤
Vade sonu net ¤ => Net at maturity ¤
Vade sonu ¤ => At maturity ¤
Ödenen ¤ => Paid ¤
Net kazanç ¤ => Net gain ¤
Tahakkuk değeri => Accrued value
hesaplanan: # => calculated: #
Günlük kayıt: ¤ kapanışı (son güncelleme: ¤). => Daily record: close of ¤ (last updated: ¤).
Günlük kayıt: ¤ kapanışı. => Daily record: close of ¤.
Günlük kayıtta olmayan semboller yazıldığı anda sorgulanır; fiyatın tarihi satırda görünür. => Symbols not in the daily record are looked up as you type them; the price date is shown in the row.
Günlük kayıtta olmayan semboller yazıldığı anda sorgulanır; fiyatın tarihi satırda görünür. (Tarihi görünmeyen fiyatlar, seans saatlerine göre hesaplanmış son tamamlanmış kapanıştır.) => Symbols not in the daily record are looked up as you type them; the price date is shown in the row. (Prices without a date are the last completed close according to session hours.)
Uyarı: # sembol için fiyat bulunamadı. Kodu kontrol edin. => Warning: no price found for # symbol(s). Check the code.
Uyarı: # kripto için fiyat bulunamadı. Kodu kontrol edin; piyasa değeri en büyük # kripto desteklenir. => Warning: no price found for # crypto asset(s). Check the code; the # largest by market value are supported.
Günlük ¤ => Daily ¤
Kâr/zarar ¤ => Profit/loss ¤
Son # saat ¤ => Last # hours ¤
(≈ ¤ => (≈ ¤
Maliyeti ¤ girilenlerde kâr/zarar ¤ => Profit/loss where the cost is in ¤: ¤
¤ kuru yok => no ¤ rate
¤ kuru bulunamadığı için bu para cinsindeki varlıklar toplama katılamadı. => Assets in ¤ are not included in the total because the exchange rate is missing.
Kurlar (TCMB döviz alış, ¤): 1 USD = # ₺ · 1 EUR = # ₺. Fonlar, TEFAS son fiyatıyla (unvanında DÖVİZ geçen fonlar USD, avro/euro yazanlar EUR olarak gösterilir); vadeli mevduat ve tahvil, bugüne kadar tahakkuk eden net faizle değerlenir. => Exchange rates (Central Bank TCMB buying, ¤): 1 USD = #2 ₺ · 1 EUR = #4 ₺. Funds are valued at the latest TEFAS price (funds with DÖVİZ in their name are shown as USD, those with avro/euro as EUR); time deposits and bonds are valued with net interest accrued to date.
¤ bulunamadı (en büyük # kripto desteklenir) => ¤ not found (the # largest crypto assets are supported)
¤ için Borsa İstanbul fiyatı bulunamadı (kod yanlış olabilir) => No Borsa Istanbul price found for ¤ (the code may be wrong)
Finnhub boş yanıt döndürdü (kod yanlış olabilir) => No price returned (the code may be wrong)
ABD seansı sürüyor, önceki kapanış bulunamadı => US session in progress, previous close not found
After-market zamanı; resmi kapanış seans sonrası güncellenecek => After-market hours; the official close will be updated later
Geçersiz tip veya kod => Invalid type or code
Finnhub istek sınırı doldu, biraz sonra tekrar deneyin => Too many price requests, please try again shortly
Güncel değer => Current value
Toplam: => Total:
Tarihi gg.aa.yyyy biçiminde yazın (örn. #) => Enter the date as dd.mm.yyyy (e.g. #)
Vadeli mevduat vadesi: ¤ => Time deposit matures: ¤
Vade bitişi: ¤. Ana para ¤, faiz ¤, vade sonu net bakiye ¤. (Kiyasso Portföyüm) => Maturity: ¤. Principal ¤, interest ¤, net balance at maturity ¤. (Kiyasso My portfolio)
¤ kupon ödemesi => ¤ coupon payment
¤ vadesi => ¤ maturity
Brüt kupon ≈ ¤ (stopaj öncesi). (Kiyasso Portföyüm) => Gross coupon ≈ ¤ (before withholding tax). (Kiyasso My portfolio)
Vade: ¤. Nominal ¤, vade sonu net geri dönüş ≈ ¤. (Kiyasso Portföyüm) => Maturity: ¤. Nominal ¤, net proceeds at maturity ≈ ¤. (Kiyasso My portfolio)
Önce satırı doldurun => Fill in the row first
Vade geçmiş => Already matured
Bu cihazdaki mevcut portföy bilgilerinin üzerine yazılacak. Devam edilsin mi? => This will overwrite the portfolio stored on this device. Continue?
Bu dosya geçerli bir Kiyasso yedeği değil. => This is not a valid Kiyasso backup file.

Kiyasso — Yeni Fonlar => Kiyasso — New funds
Yeni Fonlar => New funds
Yatırım Fonları (#) => Mutual funds (#)
Borsa Yatırım Fonları (#) => Exchange-traded funds (#)
Emeklilik Fonları (EYF) (#) => Pension funds (#)
Son # günde TEFAS’a açılan yatırım fonları => Mutual funds opened on TEFAS in the last # days
Son # ayda açılan borsa yatırım fonları => Exchange-traded funds launched in the last # months
Son # ayda açılan emeklilik fonları => Pension funds launched in the last # months
İlk İşlem Tarihi => First trading date

Fonu tanıyalım => Get to know the fund
Strateji => Strategy
Hangi koşullarda avantajlı olabilir? => When might it do well?
Hangi koşullarda zorlanabilir? => When might it struggle?
Kimlerin beklentisine yakın? => Whose expectations is it close to?
Son # ayın seyri => The last # months
Aylık getiriler: # ay artı, # ay eksi => Monthly returns: # up, # down
# ay artı, # ay eksi => # months up, # down
Her ay artıda => Up every month
. En yüksek => . Highest
(¤), en düşük => (¤), lowest
Risk değeri # üzerinden # => Risk level #2 out of #1
Para nerede? => Where is the money?
Rakamlarla => In figures
Getiri kıyası => Returns compared
Bu fon => This fund
Dolar => US dollar
Avro => Euro
TL gecelik faiz (TLREF) => TL overnight rate (TLREF)
Nasıl davrandı? => How did it behave?
Son 3 yılda en büyük gerileme => Largest fall in the last 3 years
Kuruluşundan beri en büyük gerileme => Largest fall since launch
BIST 100 yükselen aylarda ortalama => Average in months when the BIST 100 rose
BIST 100 düşen aylarda ortalama => Average in months when the BIST 100 fell
Altın yükselen aylarda ortalama => Average in months when gold rose
Altın düşen aylarda ortalama => Average in months when gold fell
Dolar yükselen aylarda ortalama => Average in months when the dollar rose
Dolar düşen aylarda ortalama => Average in months when the dollar fell
Avro yükselen aylarda ortalama => Average in months when the euro rose
Avro düşen aylarda ortalama => Average in months when the euro fell
Yok => None
En iyi 12 ay => Best 12 months
En zayıf 12 ay => Weakest 12 months
Yazı ¤ tarihli; grafikler ve rakamlar her gün güncelleniyor. Dayanak: ¤, TEFAS varlık dağılımı ve fiyat geçmişi. Genel bilgi amaçlıdır, kişiye özel yatırım tavsiyesi değildir. Geçmişte görülen davranış gelecekte tekrarlanmayabilir. => Text dated ¤; the charts and figures are updated every day. Sources: ¤, TEFAS asset allocation data and price history. For general information only; this is not personal investment advice. Past behaviour may not be repeated in the future.
Türk hisseleri => Turkish stocks
Yabancı hisseler => Foreign stocks
Yabancı borsa yatırım fonları => Foreign exchange-traded funds
Girişim sermayesi fonları => Venture capital funds
Gayrimenkul fonları => Real estate funds
Devlet tahvili => Government bonds
Hazine bonosu => Treasury bills
Şirket tahvilleri => Corporate bonds
Finansman bonosu => Commercial paper
Varlığa dayalı menkul kıymet => Asset-backed securities
Devlet eurobondu => Government eurobonds
Şirket eurobondu => Corporate eurobonds
Yabancı şirket tahvilleri => Foreign corporate bonds
Yabancı devlet tahvilleri => Foreign government bonds
Döviz cinsi devlet tahvili => Foreign currency government bonds
Ters repo => Reverse repo
Takasbank para piyasası => Takasbank money market
Borsa para piyasası => Exchange money market
TL mevduat => TL deposits
Döviz mevduatı => Foreign currency deposits
Altın mevduatı => Gold deposits
TL katılma hesabı => TL participation accounts
Döviz katılma hesabı => Foreign currency participation accounts
Altın katılma hesabı => Gold participation accounts
Vadeli işlem teminatı => Futures margin
Kıymetli madenler => Precious metals
Kıymetli maden borsa fonları => Precious metal ETFs
Altına dayalı devlet tahvili => Gold-linked government bonds
Altına dayalı kira sertifikası => Gold-linked lease certificates
Şirket kira sertifikası => Corporate lease certificates
Şirket kira sertifikası (döviz) => Corporate lease certificates (FX)
Kamu kira sertifikası (TL) => Government lease certificates (TL)
Kamu kira sertifikası (döviz) => Government lease certificates (FX)
Kamu kira sertifikası (yurt dışı) => Government lease certificates (abroad)
`;

/* ---------------------------------------------------------------- sayı, yüzde, tarih */
const AY = { Oca: 'Jan', Şub: 'Feb', Mar: 'Mar', Nis: 'Apr', May: 'May', Haz: 'Jun', Tem: 'Jul', Ağu: 'Aug', Eyl: 'Sep', Eki: 'Oct', Kas: 'Nov', Ara: 'Dec',
    Ocak: 'January', Şubat: 'February', Mart: 'March', Nisan: 'April', Mayıs: 'May', Haziran: 'June', Temmuz: 'July', Ağustos: 'August', Eylül: 'September', Ekim: 'October', Kasım: 'November', Aralık: 'December' };
const AYLAR = Object.keys(AY).sort((a, b) => b.length - a.length).join('|');
const GUN_AY = new RegExp('(\\d{1,2}) (' + AYLAR + ')(?![\\p{L}])', 'gu'), AY_YIL = new RegExp('(^|[^\\p{L}])(' + AYLAR + ') (\\d{4})', 'gu');
const SAYI = /\d+(?:[.,]\d+)*/g, S = '(\\d+(?:[.,]\\d+)*)';
// Yalnızca Türkçe olabilecek ondalıklar (44,02 / 1.234,5 / 0,0361); 1.234 gibi belirsiz sayılara dokunmaz
const ONDALIK = /(?<![\d.,])(\d{1,3}(?:\.\d{3})+|\d+),(\d{1,2}|\d{4,})(?!\d|,\d)/g;
function bicim(s) {
    s = s.replace(ONDALIK, (m, a, b) => a.replace(/\./g, ',') + '.' + b)
        .replace(/([+\-−]?)%\s?(\d+(?:[.,]\d+)*)/g, '$1$2%')
        .replace(/(\d) ?(?:Mlr|mlr|milyar)(?![\p{L}])/gu, '$1bn').replace(/(\d) ?(?:Mn|mn)(?![\p{L}])/gu, '$1m')
        .replace(/(\d) bin(?= [₺$]|$)/g, '$1k').replace(/(\d) (?:tr|trilyon)(?= [₺$]|$)/g, '$1tn');
    return s.replace(GUN_AY, (m, g, a) => g + ' ' + AY[a]).replace(AY_YIL, (m, o, a, y) => o + AY[a] + ' ' + y);
}
/* Sayfanın sabit metninde bütün sayılar Türkçe yazılıdır: 1.234 -> 1,234 (yalnızca ingilizce.mjs kullanır) */
const sabitSayi = s => s.replace(ONDALIK, (m, a, b) => a.replace(/\./g, ',') + '.' + b)
    .replace(/(?<![\d.,])(\d{1,3}),(\d{3})(?!\d|[.,]\d)/g, '$1.$2§').replace(/(?<![\d.,])\d{1,3}(?:\.\d{3})+(?!\d|[.,]\d|§)/g, m => m.replace(/\./g, ',')).replace(/§/g, '');

/* ---------------------------------------------------------------- sözlük */
const tam = new Map(), kalip = [], ham = new Map();
let sayfaAdi = '';
const kacir = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const bosluk = s => s.replace(/\s+/g, ' ').trim();
const anahtar = s => bicim(s).replace(/([+\-−]?)%\s?#/g, '$1#%').replace(SAYI, '#');
function kur() {
    tam.clear(); kalip.length = 0; ham.clear(); sonuc.clear();
    for (const a in AY) { tam.set(a, AY[a]); sonuc.add(AY[a]); }                   // aylık tablo başlıkları
    for (let satir of SOZLUK.split('\n')) {
        const i = satir.indexOf(' => ');
        if (i < 0) continue;
        let tr = satir.slice(0, i), en = satir.slice(i + 4);
        if (tr[0] === '@') { const j = tr.indexOf(' '); if (tr.slice(1, j) !== sayfaAdi) continue; tr = tr.slice(j + 1); }
        tr = bosluk(tr);
        sonuc.add(en.replace(/([#¤])\d/g, '$1').replace(SAYI, '#'));
        if (/\d/.test(tr) && !tr.includes('#')) ham.set(bicim(tr), en);       // "1 yıl" gibi sayısı belli satırlar, "# yıl"dan önce gelir
        if (tr.includes('¤')) kalip.push([new RegExp('^' + kacir(anahtar(tr)).replace(/#/g, S).replace(/¤/g, '(.+?)') + '$', 'u'), en, [...anahtar(tr)].filter(c => c === '#' || c === '¤')]);
        else if (!/\d/.test(tr) || tr.includes('#') || !tam.has(anahtar(tr))) tam.set(anahtar(tr), en);
    }
}
function doldur(en, sayilar, metinler) {
    let a = 0, b = 0;
    return en.replace(/([#¤])(\d?)/g, (m, t, n) => { const l = t === '#' ? sayilar : metinler, i = n ? n - 1 : t === '#' ? a++ : b++; return l[i] == null ? '' : l[i]; });
}
const onbellek = new Map(), eksik = new Set(), sonuc = new Set();   // sonuc: sözlüğün İngilizce tarafı (çevrilmiş metin yeniden görülürse eksik sayılmaz)
function parca(k) {                                       // kırpılmış tek metin -> İngilizcesi ya da null
    const h = ham.get(k); if (h != null) return h;
    const en = tam.get(k.replace(SAYI, '#')); if (en != null) return doldur(en, k.match(SAYI) || [], []);
    for (const [re, e, tur] of kalip) {
        const m = re.exec(k); if (!m) continue;
        const n = [], t = []; tur.forEach((c, i) => c === '#' ? n.push(m[i + 1]) : t.push(cevir(m[i + 1])));
        return doldur(e, n, t);
    }
    return null;
}
function cevir(s) {
    if (s == null) return s;
    s = String(s);
    let o = onbellek.get(s); if (o !== undefined) return o;
    const bas = /^\s*/.exec(s)[0], son = s.length > bas.length ? /\s*$/.exec(s)[0] : '';
    const k = bicim(bosluk(s));
    let y = k && parca(k);
    if (y == null && k.startsWith('· ')) { const c = cevir(k.slice(2)); if (c !== k.slice(2)) y = '· ' + c; }
    if (y == null && / [▲▼]$/.test(k)) { const c = parca(k.slice(0, -2)); if (c != null) y = c + k.slice(-2); }   // sıralama oku
    if (y == null && / · | — |: |\n/.test(k)) {           // "Altın · 12 Ara 2026", "Kategori: Altın" gibi birleşik metinler
        let oldu = false;
        const p = k.split(/( · | — |: )/).map((x, i) => { if (i % 2 || !x) return x; const c = parca(x); if (c != null) oldu = true; return c == null ? x : c; }).join('');
        if (oldu) y = p;
    }
    if (y == null) { y = k; if (!sonuc.has(k.replace(SAYI, '#')) && /\p{Ll}{2}|[ÇĞİÖŞÜçğıöşü]/u.test(k.replace(/(\d+ )?[A-Z][a-z]{2,8} \d{4}|^\d+ [A-Z][a-z]{2,8}$/g, ''))) eksik.add(k); }
    o = k === '' ? s : bas + y + son;
    if (onbellek.size > 20000) onbellek.clear();
    onbellek.set(s, o);
    return o;
}
g.cevir = cevir;
g.cevirSabit = s => cevir(sabitSayi(s));
g.cevirSayfa = ad => { sayfaAdi = ad; kur(); onbellek.clear(); };
g.cevrilmeyenler = () => [...eksik];
if (typeof document === 'undefined') { g.cevirSayfa(''); return; }

/* ---------------------------------------------------------------- tarayıcı */
g.DIL = 'en';
const KOK = new URL('.', document.currentScript.src).href;
g.cevirSayfa((location.pathname.split('/').pop() || 'index').replace('.html', ''));
// Veri dosyaları iki dilde ortaktır ve sitenin kökündedir
const eskiFetch = g.fetch;
g.fetch = (yol, ayar) => eskiFetch.call(g, typeof yol === 'string' && /^(data|api)\//.test(yol) ? KOK + yol : yol, ayar);
const yerel = (nesne, ad, dil) => { const f = nesne[ad]; nesne[ad] = function (l, a) { return f.call(this, /^tr/.test(l || '') ? dil : l, a); }; };
yerel(Number.prototype, 'toLocaleString', 'en-US');
for (const ad of ['toLocaleString', 'toLocaleDateString', 'toLocaleTimeString']) yerel(Date.prototype, ad, 'en-GB');
for (const ad of ['alert', 'confirm']) { const f = g[ad].bind(g); g[ad] = m => f(String(m).split('\n').map(cevir).join('\n')); }
// Grafiklerin yazıları (Chart.js, Lightweight Charts) tuvale çizilir
const tuval = CanvasRenderingContext2D.prototype;
for (const ad of ['fillText', 'strokeText', 'measureText']) { const f = tuval[ad]; tuval[ad] = function (m, ...k) { return f.call(this, cevir(m), ...k); }; }

const OZNITELIK = ['placeholder', 'title', 'aria-label', 'alt'], ATLA = { SCRIPT: 1, STYLE: 1, NOSCRIPT: 1, TEXTAREA: 1 };
function metin(n) {
    const p = n.parentNode; if (!p || ATLA[p.nodeName] || p.lang === 'tr') return;      // resmî SPK metninin Türkçe aslı olduğu gibi kalır
    const y = cevir(n.data);
    if (y === n.data) return;
    // <option>Gönüllü</option>: değeri yazısından geliyorsa çeviriden önce sabitlenir, filtreler bozulmasın
    if (p.nodeName === 'OPTION' && !p.hasAttribute('value')) p.setAttribute('value', p.text);
    n.data = y;
}
function oznitelik(e) { for (const a of OZNITELIK) { const v = e.getAttribute(a); if (v) { const y = cevir(v); if (y !== v) e.setAttribute(a, y); } } }
function gez(d) {
    if (d.nodeType === 3) return metin(d);
    if (d.nodeType !== 1 || ATLA[d.nodeName]) return;
    oznitelik(d);
    for (let c = d.firstChild; c; c = c.nextSibling) gez(c);
}
new MutationObserver(l => {
    for (const m of l) {
        if (m.type === 'childList') m.addedNodes.forEach(gez);
        else if (m.type === 'characterData') metin(m.target);
        else oznitelik(m.target);
    }
}).observe(document.documentElement, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: OZNITELIK });
})(typeof window === 'undefined' ? globalThis : window);
