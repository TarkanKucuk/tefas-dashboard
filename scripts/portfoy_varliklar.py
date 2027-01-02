"""Portföyüm sayfasına eklenen: mevduat, tahvil/bono, yerli hisse/BYF, yabancı hisse/ETF, kripto, altın
bölümleri ve "Toplam Portföy" özeti.

- Kullanıcının girdiği veriler yalnızca tarayıcıda (localStorage) saklanır.
- Hisse, kripto ve altın fiyatları docs/data/piyasa_fiyatlari.json dosyasından (günlük çalışma ile üretilir),
  kurlar docs/data/fon-kartlari/_benchmarks.json dosyasından (zaten var) okunur.
- Stopaj oranları aşağıdaki tablodan gelir. Mevzuat değişirse SADECE bu tabloyu güncellemek yeter.

score_funds.py -> write_portfoyum_page() içinden entegre_et(body) çağrılır.
"""
import json

# ----------------------------------------------------------------------------------------
# STOPAJ ORANLARI  (son doğrulama: 4 Aralık 2026)
#  - TL vadeli mevduat: Yapı Kredi'nin yayımladığı resmi stopaj tablosu (açılış/yenileme tarihine göre)
#  - Döviz mevduatı: 28.06.2023'ten itibaren tüm vadeler %25
#  - Devlet tahvili / hazine bonosu: 22.12.2021 - 31.12.2026 arasında iktisap edilenler %0
#    (süre 31.12.2026'ya uzatılmıştı; sonrası için yeni karar çıkarsa dibs_sifir listesine eklenir)
# ----------------------------------------------------------------------------------------
STOPAJ = {
    # Yeniden eskiye sıralı. "kisa": 6 aya kadar, "orta": 1 yıla kadar, "uzun": 1 yıldan uzun
    "mevduat_tl": [
        {"baslangic": "2025-07-09", "kisa": 0.175, "orta": 0.15, "uzun": 0.10},
        {"baslangic": "2025-02-01", "kisa": 0.15, "orta": 0.12, "uzun": 0.10},
        {"baslangic": "2024-11-01", "kisa": 0.10, "orta": 0.075, "uzun": 0.05},
        {"baslangic": "1900-01-01", "kisa": 0.075, "orta": 0.05, "uzun": 0.025},
    ],
    "mevduat_doviz": 0.25,
    "dibs_sifir": [{"baslangic": "2021-12-22", "bitis": "2026-12-31"}],
    "dibs_varsayilan": 0.10,
    "son_dogrulama": "2026-12-04",
}

CSS = """
<style>
/* Toplam Portföy özeti: solda ana değer, sağda para birimi kırılımı */
.vk-ozet { display:grid; grid-template-columns:minmax(0,1.15fr) minmax(0,1fr); background:var(--panel);
    border:1px solid var(--line); border-radius:12px; margin-bottom:16px; overflow:hidden; }
.vk-ana { padding:18px 20px; min-width:0; }
.vk-etiket { color:var(--ink-dim); font-size:12px; text-transform:uppercase; letter-spacing:.06em; font-weight:600; }
.vk-buyuk { font-size:34px; font-weight:700; line-height:1.15; margin:6px 0 10px; font-variant-numeric:tabular-nums;
    overflow-wrap:anywhere; }
.vk-buyuk .pb { font-size:22px; font-weight:600; color:var(--ink-dim); margin-left:4px; }
.vk-degisim { display:flex; align-items:center; flex-wrap:wrap; gap:8px; }
.vk-rozet { display:inline-flex; align-items:center; gap:6px; border-radius:999px; padding:4px 11px; font-size:14px;
    font-weight:600; font-variant-numeric:tabular-nums; background:var(--panel); color:var(--ink-dim); }
.vk-rozet.art { background:var(--green-z); color:var(--green); }
.vk-rozet.eks { background:var(--red-z); color:var(--red); }
.vk-degisim .ne { color:var(--ink-dim); font-size:13px; }
.vk-esdeger { display:flex; flex-wrap:wrap; gap:6px 18px; margin-top:14px; padding-top:12px; border-top:1px solid var(--line);
    color:var(--ink-dim); font-size:13px; }
.vk-esdeger b { color:var(--ink); font-weight:600; font-variant-numeric:tabular-nums; }
.vk-dipnot { color:var(--ink-dim); font-size:11px; margin-top:8px; opacity:.8; }
.vk-kirilim { padding:18px 20px; border-left:1px solid var(--line); min-width:0; }
.vk-pb-satir { display:grid; grid-template-columns:auto minmax(0,1fr) auto; align-items:center; gap:4px 10px; padding:9px 0;
    border-bottom:1px solid var(--line); }
.vk-pb-satir:last-child { border-bottom:none; padding-bottom:0; }
.vk-pb-kod { display:inline-flex; align-items:center; gap:7px; font-weight:600; font-size:14px; }
.vk-nokta { width:9px; height:9px; border-radius:50%; display:inline-block; }
.vk-pb-tutar { text-align:right; font-variant-numeric:tabular-nums; font-weight:600; font-size:14px; overflow-wrap:anywhere; }
.vk-pb-tutar small { display:block; color:var(--ink-dim); font-weight:400; font-size:12px; }
.vk-pb-yuzde { text-align:right; color:var(--ink-dim); font-size:13px; font-variant-numeric:tabular-nums; min-width:48px; }
.vk-pb-bar { grid-column:1 / -1; height:4px; background:var(--line); border-radius:2px; overflow:hidden; }
.vk-pb-bar span { display:block; height:100%; border-radius:2px; }
@media (max-width: 760px) {
    .vk-ozet { grid-template-columns:minmax(0,1fr); }
    .vk-kirilim { border-left:none; border-top:1px solid var(--line); }
    .vk-ana, .vk-kirilim { padding:16px; }
    .vk-buyuk { font-size:30px; }
}
.vk-cols { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:20px 16px; margin-top:8px; }
@media (max-width: 760px) { .vk-cols { grid-template-columns:minmax(0,1fr); } }
.vk-gt { display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:6px 12px; margin-top:10px;
    background:var(--panel); border:1px solid var(--line); border-radius:10px; padding:10px 14px; }
.vk-gt .e { color:var(--ink-dim); font-size:12px; text-transform:uppercase; letter-spacing:.05em; font-weight:600; }
.vk-gt .d { text-align:right; font-variant-numeric:tabular-nums; }
.vk-gt .d b { font-size:18px; }
.vk-gt .d small { display:block; color:var(--ink-dim); font-size:12px; margin-top:2px; }
.vk-chart-bos { height:260px; display:flex; align-items:center; justify-content:center; color:var(--ink-dim); font-size:13px;
    border:1px dashed var(--line); border-radius:10px; text-align:center; padding:0 12px; }
.vk-chart { position:relative; height:260px; }
.vk-in, .vk-sel { background:var(--panel); border:1px solid var(--line); color:var(--ink); border-radius:6px;
    padding:4px 6px; font-size:13px; font-family:inherit; }
.vk-in { width:96px; } .vk-in.w-s { width:70px; } .vk-in.w-m { width:120px; } .vk-in.w-l { width:150px; }
.vk-tw { position:relative; display:inline-flex; align-items:center; gap:3px; }
.vk-in.vk-tarih { width:92px; }
.vk-tk { font-size:12px; padding:3px 7px; }
.vk-in.vk-bad { border-color:var(--red); }
.vk-cal { background:none; border:none; cursor:pointer; padding:0 2px; color:var(--ink-dim); display:inline-flex; align-items:center; }
.vk-cal-i { position:absolute; right:0; bottom:0; width:1px; height:1px; opacity:0; pointer-events:none; border:0; padding:0; }
.vk-in:disabled { opacity:.35; }
.vk-table td, .vk-table th { white-space:nowrap; }
.vk-table td.n { text-align:right; font-variant-numeric:tabular-nums; }
.vk-btn { background:var(--blue); color:var(--ana-yazi); border:none; border-radius:8px; padding:8px 16px; font-weight:600;
    cursor:pointer; font-size:13px; margin-top:12px; }
.vk-btn.ghost { background:transparent; border:1px solid var(--line); color:var(--ink); }
.vk-x { background:transparent; border:1px solid var(--line); color:var(--red); border-radius:6px; padding:3px 10px; cursor:pointer; }
.vk-not { color:var(--ink-dim); font-size:13px; margin:2px 0 12px; line-height:1.5; }
.vk-alt { color:var(--ink-dim); font-size:13px; margin-top:12px; line-height:1.7; }
.vk-alt b { color:var(--ink); }
.vk-uyari { background:var(--amber-z); border:1px solid var(--amber-c); color:var(--amber); border-radius:8px;
    padding:8px 12px; font-size:13px; margin-top:10px; display:none; }
.vk-pos { color:var(--green); } .vk-neg { color:var(--red); }
.vk-bos { color:var(--ink-dim); padding:14px 0; font-size:14px; }
</style>
"""

HTML_UST = """
<div class="card" id="vk-toplam">
    <h2>Toplam Portföy</h2>
    <div class="vk-ozet">
        <div class="vk-ana">
            <div class="vk-etiket">Toplam değer</div>
            <div class="vk-buyuk" id="vk-t-tl">—</div>
            <div class="vk-degisim"><span class="vk-rozet" id="vk-t-gun">—</span><span class="ne">bugün</span></div>
            <div class="vk-esdeger">
                <span>Dolar karşılığı <b id="vk-t-usd">—</b></span>
                <span>Euro karşılığı <b id="vk-t-eur">—</b></span>
            </div>
            <div class="vk-dipnot">Günlük değişim: fiyat hareketleri ve faiz tahakkuku (kriptoda son 24 saat); kur etkisi hariç.</div>
        </div>
        <div class="vk-kirilim">
            <div class="vk-etiket" style="margin-bottom:4px;">Para birimi, kripto ve altın</div>
            <div id="vk-pb-liste"><div class="vk-bos">Henüz varlık eklenmedi.</div></div>
        </div>
    </div>
    <div class="vk-cols">
        <div><div style="color:var(--ink-dim); font-size:13px; margin-bottom:6px;">Varlık sınıfına göre dağılım</div><div class="vk-chart"><canvas id="vk-chart-sinif"></canvas></div></div>
        <div><div style="color:var(--ink-dim); font-size:13px; margin-bottom:6px;">Para birimi, kripto ve altın dağılımı</div><div class="vk-chart"><canvas id="vk-chart-para"></canvas></div></div>
        <div><div style="color:var(--ink-dim); font-size:13px; margin-bottom:6px;">TL varlıklar ve altın · günlük kazanç/kayıp</div>
            <div class="vk-chart" id="vk-kutu-gunluk-tl"><canvas id="vk-chart-gunluk-tl"></canvas></div>
            <div class="vk-chart-bos" id="vk-bos-gunluk-tl" style="display:none;">TL cinsi varlığınız ya da altınınız yok.</div>
            <div class="vk-gt"><span class="e">Günlük toplam</span><span class="d" id="vk-gt-tl">—</span></div></div>
        <div><div style="color:var(--ink-dim); font-size:13px; margin-bottom:6px;">YP (döviz) varlıklar ve kripto · günlük kazanç/kayıp</div>
            <div class="vk-chart" id="vk-kutu-gunluk-yp"><canvas id="vk-chart-gunluk-yp"></canvas></div>
            <div class="vk-chart-bos" id="vk-bos-gunluk-yp" style="display:none;">Döviz cinsi varlığınız ya da kriptonuz yok.</div>
            <div class="vk-gt"><span class="e">Günlük toplam</span><span class="d" id="vk-gt-yp">—</span></div></div>
    </div>
    <div class="vk-uyari" id="vk-uyari"></div>
    <div class="vk-alt" id="vk-kur-bilgi"></div>
</div>

<div class="period-tabs" id="vk-sekmeler">
    <button class="period-tab active" data-sek="fonlar">Fonlar</button>
    <button class="period-tab" data-sek="mevduat">Mevduat</button>
    <button class="period-tab" data-sek="altin">Altın</button>
    <button class="period-tab" data-sek="yerli">Yerli Hisse / BYF</button>
    <button class="period-tab" data-sek="yabanci">Yabancı Hisse / ETF</button>
    <button class="period-tab" data-sek="tahvil">Tahvil / Bono</button>
    <button class="period-tab" data-sek="kripto">Kripto</button>
</div>

<div id="sek-fonlar" class="vk-sek">
"""

HTML_ALT = """
</div><!-- /sek-fonlar -->

<div id="sek-mevduat" class="vk-sek" style="display:none;">
  <div class="card">
    <h2>Mevduat</h2>
    <p class="vk-not"><b>Vadesiz</b> hesap ve nakit için yalnızca tutarı ve para cinsini girin (TL, USD ya da EUR); faiz hesaplanmaz.
        <b>Vadeli</b> hesapta ana para, para cinsi, yıllık brüt faiz ve vade tarihlerini girin; faiz, stopaj ve vade sonu bakiyesi otomatik hesaplanır
        (ana para × faiz × gün / 365). Stopaj oranı, hesabın açılış tarihine ve vadesine göre otomatik seçilir;
        farklıysa "Stopaj %" kutusuna kendiniz yazabilirsiniz.</p>
    <div class="mini-table-wrap" style="overflow-x:auto;"><table class="mini vk-table" id="vk-tablo-mevduat"></table></div>
    <button class="vk-btn" data-ekle="mevduat">+ Mevduat ekle</button>
    <div class="vk-alt" id="vk-alt-mevduat"></div>
  </div>
</div>

<div id="sek-tahvil" class="vk-sek" style="display:none;">
  <div class="card">
    <h2>Tahvil / Bono</h2>
    <p class="vk-not">Şu üç bilgiden herhangi ikisini girmeniz yeter, üçüncüsü hesaplanır: nominal (adet), ödediğiniz toplam tutar (aracı kurumun işlem onayında yazan tutar), ortalama maliyet (100 nominal başına fiyat, örn. 96,8666).
        Kuponlu tahvilde yıllık kupon oranını ve kupon sıklığını da girin. Hesaplar, vadeye kadar elde tutulacağı varsayımıyla
        yapılır; "tahakkuk değeri", maliyetten vade sonuna doğrusal ilerleyen değerdir (piyasa fiyatı değildir).
        Stopaj oranı alış tarihine göre seçilir, farklıysa kendiniz yazabilirsiniz.</p>
    <div class="mini-table-wrap" style="overflow-x:auto;"><table class="mini vk-table" id="vk-tablo-tahvil"></table></div>
    <button class="vk-btn" data-ekle="tahvil">+ Tahvil / bono ekle</button>
    <div class="vk-alt" id="vk-alt-tahvil"></div>
  </div>
</div>

<div id="sek-yerli" class="vk-sek" style="display:none;">
  <div class="card">
    <h2>Yerli Hisse / BYF</h2>
    <p class="vk-not">Hisse kodunu ve adedi girin. Kapanış, bir önceki iş gününün Borsa İstanbul kapanış fiyatıdır.
        Ortalama maliyet (birim alış fiyatı) isteğe bağlıdır; girerseniz kâr/zarar hesaplanır.</p>
    <div class="mini-table-wrap" style="overflow-x:auto;"><table class="mini vk-table" id="vk-tablo-yerli"></table></div>
    <button class="vk-btn" data-ekle="yerli">+ Hisse / BYF ekle</button>
    <div class="vk-alt" id="vk-alt-yerli"></div>
    <datalist id="vk-dl-yerli"></datalist>
  </div>
</div>

<div id="sek-yabanci" class="vk-sek" style="display:none;">
  <div class="card">
    <h2>Yabancı Hisse / ETF</h2>
    <p class="vk-not">Hisse kodunu ve adedi girin. Kapanış, son tamamlanan ABD seansının resmi kapanış fiyatıdır (after-market değil).
        Ortalama maliyet ($) isteğe bağlıdır; girerseniz kâr/zarar hesaplanır. TL karşılığı güncel TCMB döviz alış kuruyla bulunur.</p>
    <div class="mini-table-wrap" style="overflow-x:auto;"><table class="mini vk-table" id="vk-tablo-yabanci"></table></div>
    <button class="vk-btn" data-ekle="yabanci">+ Hisse / ETF ekle</button>
    <div class="vk-alt" id="vk-alt-yabanci"></div>
    <datalist id="vk-dl-yabanci"></datalist>
  </div>
</div>

<div id="sek-kripto" class="vk-sek" style="display:none;">
  <div class="card">
    <h2>Kripto</h2>
    <p class="vk-not">Kripto kodunu (BTC, ETH gibi) ve miktarı girin; ondalık için virgül kullanın, örneğin 0,025.
        Ortalama maliyet (1 birimin alış fiyatı) isteğe bağlıdır; TL ya da USD olarak girebilirsiniz. Fiyatlar dolar cinsindendir,
        TL karşılığı TCMB döviz alış kuruyla bulunur; alım satım yaptığınız platformun fiyatından biraz farklı olabilir. Vergi hesaba katılmaz.</p>
    <div class="mini-table-wrap" style="overflow-x:auto;"><table class="mini vk-table" id="vk-tablo-kripto"></table></div>
    <button class="vk-btn" data-ekle="kripto">+ Kripto ekle</button>
    <div class="vk-alt" id="vk-alt-kripto"></div>
    <datalist id="vk-dl-kripto"></datalist>
  </div>
</div>

<div id="sek-altin" class="vk-sek" style="display:none;">
  <div class="card">
    <h2>Altın</h2>
    <p class="vk-not">Altının türünü seçin; gram altında gramı, çeyrek, yarım, tam ve ata altında adedi girin.
        Ortalama maliyet (1 gramın ya da 1 adedin alış fiyatı) isteğe bağlıdır; girerseniz kâr/zarar hesaplanır.
        Fiyatlar piyasa göstergesidir; kuyumcunun ya da bankanın alış fiyatı bundan farklı olabilir.</p>
    <div class="mini-table-wrap" style="overflow-x:auto;"><table class="mini vk-table" id="vk-tablo-altin"></table></div>
    <button class="vk-btn" data-ekle="altin">+ Altın ekle</button>
    <div class="vk-alt" id="vk-alt-altin"></div>
  </div>
</div>

<div class="card" id="vk-yedek">
    <h3 style="color:var(--ink); margin-top:0;">Yedekleme</h3>
    <p class="vk-not" style="margin-bottom:8px;">Fon, mevduat, tahvil, hisse, kripto ve altın bilgileriniz yalnızca bu cihazda, bu tarayıcıda saklanır; başka bir cihazda görünmez
        ve tarayıcı verisi silinirse kaybolur. Yedek dosyası alıp başka cihaza veya tarayıcıya yükleyebilirsiniz. Favori fonlarınız da yedeğe eklenir.</p>
    <button class="vk-btn ghost" id="vk-yedek-al" style="margin-top:0;">⬇ Yedek al</button>
    <button class="vk-btn ghost" id="vk-yedek-yukle" style="margin-top:0;">⬆ Yedekten yükle</button>
    <input type="file" id="vk-yedek-dosya" accept="application/json,.json" style="display:none;">
</div>
"""

JS = r"""
<script>
(function () {
'use strict';
const VK_KEY = 'fonlarca_varliklar_v1';
const FON_KEY = 'fonlarca_portfoy';
const FAV_KEY = 'fonlarca_favoriler';
const STOPAJ = __STOPAJ_JSON__;

// ============================================================ SAF HESAP FONKSİYONLARI
const H = {};
H.isoGun = d => d.toISOString().slice(0, 10);
H.ms = s => { const p = s.split('-').map(Number); return Date.UTC(p[0], p[1] - 1, p[2]); };
H.gunFarki = (a, b) => Math.round((H.ms(b) - H.ms(a)) / 86400000);
H.ayEkle = (s, n) => {
    const p = s.split('-').map(Number);
    const t = new Date(Date.UTC(p[0], p[1] - 1 + n, 1));
    const son = new Date(Date.UTC(t.getUTCFullYear(), t.getUTCMonth() + 1, 0)).getUTCDate();
    t.setUTCDate(Math.min(p[2], son));
    return H.isoGun(t);
};
H.yerelBugun = () => {
    const d = new Date();
    const z = n => (n < 10 ? '0' : '') + n;
    return d.getFullYear() + '-' + z(d.getMonth() + 1) + '-' + z(d.getDate());
};
H.sayi = v => {
    if (v == null) return null;
    if (typeof v === 'number') return isFinite(v) ? v : null;
    let s = String(v).trim().replace(/\s/g, '').replace(/[₺$€%]/g, '');
    if (!s) return null;
    if (s.indexOf(',') >= 0) s = s.replace(/\./g, '').replace(',', '.');
    else if (/^[1-9]\d{0,2}(\.\d{3})+$/.test(s))   // 1.250 = bin iki yüz elli, 0.125 = ondalık
        s = s.replace(/\./g, '');
    const n = Number(s);
    return isFinite(n) ? n : null;
};
H.tarihGecerli = s => typeof s === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(s) && !isNaN(H.ms(s));
H.tlye = (tutar, para, kur) => {
    if (tutar == null) return null;
    if (para === 'TL') return tutar;
    const k = kur && kur[para];
    return k ? tutar * k : null;
};

H.mevduatStopajOrani = (para, bas, bit) => {
    if (para !== 'TL') return STOPAJ.mevduat_doviz;
    const kat = bit <= H.ayEkle(bas, 6) ? 'kisa' : (bit <= H.ayEkle(bas, 12) ? 'orta' : 'uzun');
    for (const s of STOPAJ.mevduat_tl) if (bas >= s.baslangic) return s[kat];
    return STOPAJ.mevduat_tl[STOPAJ.mevduat_tl.length - 1][kat];
};
H.dibsStopajOrani = alis => {
    for (const r of STOPAJ.dibs_sifir) if (alis >= r.baslangic && alis <= r.bitis) return 0;
    return STOPAJ.dibs_varsayilan;
};

H.mevduatHesapla = (r, bugun) => {
    const ana = H.sayi(r.ana), faiz = H.sayi(r.faiz);
    if (r.tur === 'vadesiz') return ana > 0 ? { vadesiz: true, guncel: ana, gunlukNet: 0 } : null;   // eski kayıtlarda tur yok: vadeli
    if (!(ana > 0) || faiz == null || faiz < 0 || !H.tarihGecerli(r.bas) || !H.tarihGecerli(r.bit)) return null;
    const gun = H.gunFarki(r.bas, r.bit);
    if (gun <= 0) return null;
    const otomatik = H.mevduatStopajOrani(r.para, r.bas, r.bit);
    const elle = H.sayi(r.stopaj);
    const oran = elle != null ? Math.min(Math.max(elle, 0), 100) / 100 : otomatik;
    const brut = ana * faiz / 100 * gun / 365;
    const stopaj = brut * oran;
    const net = brut - stopaj;
    const gecen = Math.min(Math.max(H.gunFarki(r.bas, bugun), 0), gun);
    const netTah = ana * faiz / 100 * gecen / 365 * (1 - oran);
    return {
        gun, oran, otomatik, brut, stopaj, net,
        vadeSonu: ana + net,
        guncel: ana + netTah,
        kalan: Math.max(H.gunFarki(bugun, r.bit), 0),
        gunlukNet: (bugun > r.bas && bugun <= r.bit) ? ana * faiz / 100 / 365 * (1 - oran) : 0,
        bitti: bugun >= r.bit,
    };
};

H.kuponTarihleri = (alis, vade, sik) => {
    const adim = 12 / sik, out = [];
    for (let i = 0; i < 400; i++) {
        const t = H.ayEkle(vade, -adim * i);
        if (t <= alis) break;
        out.push(t);
    }
    return out.reverse();
};
// Nominal (adet), ödenen tutar, ort. maliyet (100 nominal başına fiyat): herhangi ikisi yeter, üçüncüsü türetilir.
H.tahvilTutarlar = r => {
    let nominal = H.sayi(r.nominal), odenen = H.sayi(r.odenen), maliyet = H.sayi(r.maliyet);
    const var_ = x => x != null && x > 0;
    if (!var_(nominal)) nominal = null; if (!var_(odenen)) odenen = null; if (!var_(maliyet)) maliyet = null;
    if (nominal != null && odenen != null) maliyet = odenen / nominal * 100;
    else if (nominal != null && maliyet != null) odenen = nominal * maliyet / 100;
    else if (odenen != null && maliyet != null) nominal = odenen / maliyet * 100;
    return { nominal, odenen, maliyet };
};
H.tahvilHesapla = (r, bugun) => {
    const tt = H.tahvilTutarlar(r), nominal = tt.nominal, odenen = tt.odenen;
    if (!(nominal > 0) || !(odenen > 0) || !H.tarihGecerli(r.alis) || !H.tarihGecerli(r.vade)) return null;
    const gun = H.gunFarki(r.alis, r.vade);
    if (gun <= 0) return null;
    const kuponlu = r.tur === 'kuponlu';
    let kuponlar = [], kuponTutar = 0;
    if (kuponlu) {
        const k = H.sayi(r.kupon), sik = Number(r.sik) || 2;
        if (k == null || k < 0) return null;
        kuponlar = H.kuponTarihleri(r.alis, r.vade, sik);
        kuponTutar = nominal * k / 100 / sik;
    }
    const toplamKupon = kuponlar.length * kuponTutar;
    const brutKazanc = nominal + toplamKupon - odenen;
    const otomatik = H.dibsStopajOrani(r.alis);
    const elle = H.sayi(r.stopaj);
    const oran = elle != null ? Math.min(Math.max(elle, 0), 100) / 100 : otomatik;
    const stopaj = Math.max(brutKazanc, 0) * oran;
    const net = brutKazanc - stopaj;
    const getiri = net / odenen;
    const gecen = Math.min(Math.max(H.gunFarki(r.alis, bugun), 0), gun);
    return {
        nominal, odenen, alisFiyat: odenen / nominal * 100, gun, oran, otomatik, kuponSayisi: kuponlar.length, toplamKupon,
        brutKazanc, stopaj, net,
        vadeSonuNet: nominal + toplamKupon - stopaj,
        basit: getiri * 365 / gun * 100,
        bilesik: (getiri > -1 ? (Math.pow(1 + getiri, 365 / gun) - 1) * 100 : null),
        guncel: odenen + net * gecen / gun,
        kalan: Math.max(H.gunFarki(bugun, r.vade), 0),
        gunlukNet: (bugun > r.alis && bugun <= r.vade) ? net / gun : 0,
        bitti: bugun >= r.vade,
    };
};

H.hisseHesapla = (r, f) => {
    const adet = H.sayi(r.adet);
    if (!(adet > 0)) return null;
    const kap = f && f.kapanis != null ? f.kapanis : null;
    const onc = f && f.onceki != null ? f.onceki : null;
    const maliyet = H.sayi(r.maliyet);
    const deger = kap != null ? adet * kap : null;
    const maliyetT = maliyet != null && maliyet > 0 ? adet * maliyet : null;
    const kz = (deger != null && maliyetT != null) ? deger - maliyetT : null;
    return {
        adet, kap, onc, deger,
        degisimPct: (kap != null && onc) ? (kap / onc - 1) * 100 : null,
        gunlukKz: (kap != null && onc != null) ? adet * (kap - onc) : null,
        maliyetT, kz, kzPct: (kz != null) ? kz / maliyetT * 100 : null,
    };
};

// Kripto: fiyat USD; maliyet TL ya da USD girilebilir, kâr/zarar maliyetin para biriminde hesaplanır.
H.kriptoHesapla = (r, f, kur) => {
    const h = H.hisseHesapla(r, f); if (!h) return null;
    h.maliyetPara = r.para === 'USD' ? 'USD' : 'TL';
    const d = h.maliyetPara === 'USD' ? h.deger : H.tlye(h.deger, 'USD', kur);
    h.kz = (d != null && h.maliyetT != null) ? d - h.maliyetT : null;
    h.kzPct = h.kz != null ? h.kz / h.maliyetT * 100 : null;
    return h;
};

// Toplam portföy. fon: {bugun, dun} (TL), kur: {USD, EUR} (1 birim = kaç TL)
H.toplamHesapla = (S, fon, kur, fiyat, bugun) => {
    const sinif = { fon: 0, mevduat: 0, tahvil: 0, yerli: 0, yabanci: 0, kripto: 0, altin: 0 };
    // Kripto ve altın, fiyatlandıkları para birimine karıştırılmaz; dağılımda kendi satırlarında görünür.
    const para = { TL: 0, USD: 0, EUR: 0, KRIPTO: 0, ALTIN: 0 };   // yerel para cinsinden (kripto ve altın: TL)
    const paraTL = { TL: 0, USD: 0, EUR: 0, KRIPTO: 0, ALTIN: 0 }; // TL karşılığı
    let gunluk = 0, eksik = [];
    // TL ve YP (döviz) varlıklar ayrı izlenir: değer ve günlük değişim, sınıf bazında, TL karşılığı.
    const bos = () => ({ fon: 0, mevduat: 0, tahvil: 0, yerli: 0, yabanci: 0, kripto: 0, altin: 0 });
    const grupSinif = { TL: bos(), YP: bos() }, grupGunluk = { TL: bos(), YP: bos() };
    const grp = pb => pb === 'TL' ? 'TL' : 'YP';
    const gEkle = (snf, tl, g) => { if (tl == null || isNaN(tl)) return; gunluk += tl; grupGunluk[g][snf] += tl; };
    const ekle = (snf, tutar, pb, kova) => {
        if (tutar == null) return;
        const tl = H.tlye(tutar, pb, kur);
        if (tl == null) { if (eksik.indexOf(pb) < 0) eksik.push(pb); return; }
        sinif[snf] += tl; para[kova || pb] += kova ? tl : tutar; paraTL[kova || pb] += tl; grupSinif[grp(pb)][snf] += tl;
    };
    if (fon) {
        // Döviz fonlarının (TL değeri) kısmı, kur varsa kendi para cinsinde gösterilir; toplam TL değişmez.
        let tlKalan = fon.bugun, ypDegisim = 0;
        ['USD', 'EUR'].forEach(pb => {
            const dv = fon.doviz && fon.doviz[pb];
            if (dv && dv.bugun > 0 && kur && kur[pb] > 0) {
                ekle('fon', dv.bugun / kur[pb], pb); tlKalan -= dv.bugun;
                ypDegisim += (dv.bugun - (dv.dun || 0)) || 0;
            }
        });
        ekle('fon', tlKalan, 'TL');
        gEkle('fon', ypDegisim, 'YP');
        gEkle('fon', ((fon.bugun - fon.dun) || 0) - ypDegisim, 'TL');
    }
    (S.mevduat || []).forEach(r => {
        const h = H.mevduatHesapla(r, bugun); if (!h) return;
        ekle('mevduat', h.guncel, r.para);
        gEkle('mevduat', H.tlye(h.gunlukNet, r.para, kur), grp(r.para));
    });
    (S.tahvil || []).forEach(r => {
        const h = H.tahvilHesapla(r, bugun); if (!h) return;
        ekle('tahvil', h.guncel, r.para);
        gEkle('tahvil', H.tlye(h.gunlukNet, r.para, kur), grp(r.para));
    });
    (S.yerli || []).forEach(r => {
        const h = H.hisseHesapla(r, fiyat && fiyat.yerli && fiyat.yerli[(r.kod || '').toUpperCase()]);
        if (!h) return;
        ekle('yerli', h.deger, 'TL');
        if (h.gunlukKz != null) gEkle('yerli', h.gunlukKz, 'TL');
    });
    (S.yabanci || []).forEach(r => {
        const h = H.hisseHesapla(r, fiyat && fiyat.yabanci && fiyat.yabanci[(r.kod || '').toUpperCase()]);
        if (!h) return;
        ekle('yabanci', h.deger, 'USD');
        gEkle('yabanci', H.tlye(h.gunlukKz, 'USD', kur), 'YP');
    });
    (S.kripto || []).forEach(r => {
        const h = H.kriptoHesapla(r, fiyat && fiyat.kripto && fiyat.kripto[(r.kod || '').toUpperCase()], kur);
        if (!h) return;
        ekle('kripto', h.deger, 'USD', 'KRIPTO');
        gEkle('kripto', H.tlye(h.gunlukKz, 'USD', kur), 'YP');
    });
    (S.altin || []).forEach(r => {
        const h = H.hisseHesapla(r, fiyat && fiyat.altin && fiyat.altin[r.tur]);
        if (!h) return;
        ekle('altin', h.deger, 'TL', 'ALTIN');
        gEkle('altin', h.gunlukKz, 'TL');
    });
    const toplamTL = Object.keys(sinif).reduce((t, k) => t + sinif[k], 0);
    const dun = toplamTL - gunluk;
    return {
        sinif, para, paraTL, toplamTL, gunluk, grupSinif, grupGunluk, eksik,
        toplamUSD: (kur && kur.USD) ? toplamTL / kur.USD : null,
        toplamEUR: (kur && kur.EUR) ? toplamTL / kur.EUR : null,
        gunlukPct: dun > 0 ? gunluk / dun * 100 : null,
    };
};

// ---- takvim hatırlatıcıları (.ics / Google Takvim)
H.gunEkle = (iso, n) => { const d = new Date(H.ms(iso) + n * 86400000); return d.getUTCFullYear() + '-' + String(d.getUTCMonth() + 1).padStart(2, '0') + '-' + String(d.getUTCDate()).padStart(2, '0'); };
H.icsKacis = t => String(t == null ? '' : t).replace(/\\/g, '\\\\').replace(/;/g, '\\;').replace(/,/g, '\\,').replace(/\r?\n/g, '\\n');
// olaylar: [{tarih:'YYYY-MM-DD', baslik, aciklama}] — tüm gün olayı; 1 gün önce 09:00 ve o gün 09:00 uyarısı
H.icsOlustur = (olaylar, damga) => {
    const k = s => s.replace(/-/g, '');
    const L = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Kiyasso//Portfoyum//TR', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH'];
    olaylar.forEach((o, i) => {
        L.push('BEGIN:VEVENT', 'UID:' + k(o.tarih) + '-' + i + '-' + Math.abs(H.icsKacis(o.baslik).length * 7919 + i) + '@fonlarca',
            'DTSTAMP:' + damga, 'DTSTART;VALUE=DATE:' + k(o.tarih), 'DTEND;VALUE=DATE:' + k(H.gunEkle(o.tarih, 1)),
            'SUMMARY:' + H.icsKacis(o.baslik), 'DESCRIPTION:' + H.icsKacis(o.aciklama || ''), 'TRANSP:TRANSPARENT',
            'BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:' + H.icsKacis(o.baslik), 'TRIGGER:-PT15H', 'END:VALARM',
            'BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:' + H.icsKacis(o.baslik), 'TRIGGER:PT9H', 'END:VALARM', 'END:VEVENT');
    });
    L.push('END:VCALENDAR');
    return L.join('\r\n') + '\r\n';
};
H.googleLink = o => 'https://calendar.google.com/calendar/render?action=TEMPLATE&text=' + encodeURIComponent(o.baslik) +
    '&dates=' + o.tarih.replace(/-/g, '') + '/' + H.gunEkle(o.tarih, 1).replace(/-/g, '') + '&details=' + encodeURIComponent(o.aciklama || '');
window.__VK_H = H;
if (!document.getElementById('vk-sekmeler')) return;   // (node testi: DOM yok)

// ============================================================ DURUM
const BOS = () => ({ mevduat: [], tahvil: [], yerli: [], yabanci: [], kripto: [], altin: [] });
let S = BOS();
let FON = null;            // {bugun, dun}  (mevcut fon bölümünden gelir)
let KUR = {};              // {USD, EUR}
let FIYAT = { yerli: {}, yabanci: {}, kripto: {}, altin: {} };
let FIYAT_META = {};
const LIVE = { yerli: {}, yabanci: {}, kripto: {}, altin: {} };           // canlı sorgu (Cloudflare Worker) sonuçları
const ARANIYOR = {}, HATA = {}, DENENDI = {};
// Kripto 7/24 işlem gördüğü için canlı fiyat öncelikli; günlük kayıt yalnızca yedek.
const fiyatBul = (sekme, kod) => sekme === 'kripto' ? (LIVE.kripto[kod] || FIYAT.kripto[kod]) : (FIYAT[sekme][kod] || LIVE[sekme][kod]);
const fiyatBirlesik = () => ({ yerli: Object.assign({}, LIVE.yerli, FIYAT.yerli), yabanci: Object.assign({}, LIVE.yabanci, FIYAT.yabanci),
    kripto: Object.assign({}, FIYAT.kripto, LIVE.kripto), altin: FIYAT.altin });

// Günlük kayıtta olmayan bir sembol yazılınca Worker'dan (/api/fiyat) anında sorgulanır.
// GitHub Pages'te Worker olmadığı için istek Cloudflare'deki kopyaya gönderilir (yalnızca sembol kodu gider).
const API_KOK = location.hostname.endsWith('.github.io') ? 'https://kiyasso.com/' : '';
function canliAra(sekme, kod) {
    const k = sekme + ':' + kod;
    if (DENENDI[k]) return;
    DENENDI[k] = true; ARANIYOR[k] = true;
    const bitir = () => { delete ARANIYOR[k]; hesaplariGuncelle(sekme); ozetGuncelle(); setTimeout(() => { delete DENENDI[k]; }, 30000); };
    fetch(API_KOK + 'api/fiyat?tip=' + sekme + '&kod=' + encodeURIComponent(kod))
        .then(r => r.json().then(j => ({ ok: r.ok, st: r.status, j: j })).catch(() => ({ ok: false, st: r.status, j: null })))
        .then(x => {
            if (x.ok && x.j && x.j.kapanis != null) LIVE[sekme][kod] = Object.assign({}, x.j, { canli: true });
            else HATA[k] = (x.j && x.j.hata) ? x.j.hata : (x.st === 404 ? 'Canlı fiyat sorgusu bu adreste çalışmıyor' : 'Fiyat alınamadı');
            bitir();
        })
        .catch(() => { HATA[k] = 'Fiyat alınamadı (bağlantı hatası)'; bitir(); });
}
const BUGUN = H.yerelBugun();

function yukle() {
    try {
        const o = JSON.parse(localStorage.getItem(VK_KEY));
        if (o && typeof o === 'object') { const b = BOS(); Object.keys(b).forEach(k => { if (Array.isArray(o[k])) b[k] = o[k]; }); S = b; }
    } catch (e) { S = BOS(); }
}
function kaydet() { try { localStorage.setItem(VK_KEY, JSON.stringify(S)); } catch (e) {} }
const yeniId = () => Math.random().toString(36).slice(2, 10);

const VARSAYILAN = {
    mevduat: () => ({ id: yeniId(), tur: 'vadeli', ana: '', para: 'TL', faiz: '', bas: '', bit: '', stopaj: '' }),
    tahvil: () => ({ id: yeniId(), tur: 'iskontolu', ad: '', para: 'TL', nominal: '', odenen: '', maliyet: '', alis: '', vade: '', kupon: '', sik: '2', stopaj: '' }),
    yerli: () => ({ id: yeniId(), kod: '', adet: '', maliyet: '' }),
    yabanci: () => ({ id: yeniId(), kod: '', adet: '', maliyet: '' }),
    kripto: () => ({ id: yeniId(), kod: '', adet: '', para: 'TL', maliyet: '' }),
    altin: () => ({ id: yeniId(), tur: 'gram', adet: '', maliyet: '' }),
};

// ============================================================ BİÇİMLEME
const SEMBOL = { TL: ' ₺', USD: ' $', EUR: ' €' };
function fmt(v, d) {
    if (v == null || isNaN(v)) return '—';
    d = d == null ? 2 : d;
    return v.toLocaleString('tr-TR', { minimumFractionDigits: d, maximumFractionDigits: d });
}
const para = (v, pb, d) => (v == null || isNaN(v)) ? '—' : fmt(v, d) + (SEMBOL[pb] || '');
const isaretli = (v, pb, d) => (v == null || isNaN(v)) ? '—' : (v > 0 ? '+' : '') + para(v, pb, d);
// 1'in altındaki kripto fiyatlarında anlamlı 4 hane gösterilir (0,000003154 gibi)
const fiyatFmt = v => v == null ? '—' : v >= 1 || v <= 0 ? fmt(v, 2) : v.toLocaleString('tr-TR', { maximumSignificantDigits: 4, maximumFractionDigits: 14 });
function renkli(v, metin) { if (v == null || isNaN(v)) return '—'; return '<span class="' + (v >= 0 ? 'vk-pos' : 'vk-neg') + '">' + metin + '</span>'; }
function kapat(s) { return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;'); }
const trTarih = s => { if (!s) return ''; const p = s.split('-'); return p[2] + '.' + p[1] + '.' + p[0]; };

// ============================================================ TABLO İSKELETLERİ
const SAYISAL = ['ana', 'faiz', 'stopaj', 'nominal', 'odenen', 'kupon', 'adet', 'maliyet'];
const tarihInp = (f, v) => '<span class="vk-tw"><input class="vk-in vk-tarih" data-f="' + f + '" type="text" inputmode="numeric" maxlength="10" placeholder="gg.aa.yyyy" value="' + kapat(trTarih(v)) + '"><button type="button" class="vk-cal" data-cal="1" tabindex="-1" title="Takvimden seç" aria-label="Takvimden seç"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M9 3v4M15 3v4"/></svg></button><input type="date" class="vk-cal-i" tabindex="-1" aria-hidden="true"></span>';
function tarihCoz(t) {
    t = String(t || '').trim(); if (!t) return '';
    let m = t.match(/^(\d{1,2})[.\/\-](\d{1,2})[.\/\-](\d{4})$/) || t.match(/^(\d{2})(\d{2})(\d{4})$/);
    if (!m) return null;
    const g = +m[1], a = +m[2], y = +m[3];
    if (y < 1990 || y > 2100 || a < 1 || a > 12 || g < 1) return null;
    if (g > new Date(Date.UTC(y, a, 0)).getUTCDate()) return null;
    return y + '-' + String(a).padStart(2, '0') + '-' + String(g).padStart(2, '0');
}
// Tutarlar iki dilde de Türkçe yazımla saklanır (1.250,5); İngilizce sayfada 1,250.5 yazılır ve öyle gösterilir
const EN = window.DIL === 'en';
const girdiGoster = (f, v) => { const n = EN && SAYISAL.indexOf(f) >= 0 ? H.sayi(v) : null; return n == null ? v : n.toLocaleString('en-US', { maximumFractionDigits: 14 }); };
const girdiAl = (f, v) => { if (!EN || SAYISAL.indexOf(f) < 0) return v; const n = Number(v.replace(/[\s,₺$€%]/g, '')); return !v.trim() || isNaN(n) ? v : n.toLocaleString('tr-TR-u-nu-latn', { maximumFractionDigits: 14, useGrouping: false }).replace('.', ','); };
const inp = (f, v, cls, ph, tip) => tip === 'date' ? tarihInp(f, v) : '<input class="vk-in ' + (cls || '') + '" data-f="' + f + '" type="' + (tip || 'text') + '" value="' + kapat(girdiGoster(f, v)) + '"' + (ph ? ' placeholder="' + ph + '"' : '') + (tip === 'date' ? '' : ' inputmode="' + (SAYISAL.indexOf(f) >= 0 ? 'decimal' : 'text') + '"') + '>';
const ALTIN_TUR = [['gram', 'Gram'], ['ceyrek', 'Çeyrek'], ['yarim', 'Yarım'], ['tam', 'Tam'], ['ata', 'Ata']];
const paraSec = (v, liste) => '<select class="vk-sel" data-f="para">' + (liste || ['TL', 'USD', 'EUR']).map(p => '<option value="' + p + '"' + (v === p ? ' selected' : '') + '>' + p + '</option>').join('') + '</select>';
const c = k => '<td class="n" data-h="' + k + '">—</td>';
const sil = '<td><button class="vk-x" data-sil="1">Kaldır</button></td>';
const takvim = '<td><button class="vk-x vk-tk" data-takvim="ics" title="Vade gününü takvime ekle (iPhone, Outlook, Mac, Google)">Takvime ekle</button> <button class="vk-x vk-tk" data-takvim="g" title="Google Takvim\'de aç">Google</button></td>';

const TABLOLAR = {
    mevduat: {
        baslik: ['Tür', 'Tutar / Ana Para', 'Para', 'Faiz (% yıllık)', 'Vade Başlangıç', 'Vade Bitiş', 'Stopaj %', 'Gün', 'Brüt Faiz', 'Stopaj', 'Net Faiz', 'Vade Sonu Net Bakiye', 'Güncel Değer', 'Kalan Gün', 'Hatırlatıcı', ''],
        satir: r => '<td><select class="vk-sel" data-f="tur"><option value="vadeli">Vadeli</option><option value="vadesiz"' + (r.tur === 'vadesiz' ? ' selected' : '') + '>Vadesiz</option></select></td>' +
            '<td>' + inp('ana', r.ana, 'w-m', '0') + '</td><td>' + paraSec(r.para) + '</td>' + (r.tur === 'vadesiz'
            ? '<td>—</td>'.repeat(4) + '<td class="n">—</td>'.repeat(5) + c('guncel') + '<td class="n">—</td><td>—</td>' + sil : '<td>' + inp('faiz', r.faiz, 'w-s', '0') + '</td>' +
            '<td>' + inp('bas', r.bas, '', '', 'date') + '</td><td>' + inp('bit', r.bit, '', '', 'date') + '</td>' +
            '<td>' + inp('stopaj', r.stopaj, 'w-s', 'otomatik') + '</td>' + c('gun') + c('brut') + c('stopaj') + c('net') + c('vadeSonu') + c('guncel') + c('kalan') + takvim + sil),
    },
    tahvil: {
        baslik: ['Tür', 'Ad / ISIN', 'Para', 'Nominal / Adet', 'Ödenen Tutar', 'Ort. Maliyet (100 nom.)', 'Alış Tarihi', 'Vade Tarihi', 'Kupon % (yıllık)', 'Kupon Sıklığı', 'Stopaj %',
            'Vadeye Kalan Gün', 'Brüt Kazanç', 'Stopaj', 'Net Kazanç', 'Vade Sonu Net Geri Dönüş', 'Net Yıllık Basit %', 'Net Yıllık Bileşik %', 'Tahakkuk Değeri', 'Hatırlatıcı', ''],
        satir: r => '<td><select class="vk-sel" data-f="tur"><option value="iskontolu"' + (r.tur === 'iskontolu' ? ' selected' : '') + '>İskontolu bono</option><option value="kuponlu"' + (r.tur === 'kuponlu' ? ' selected' : '') + '>Kuponlu tahvil</option></select></td>' +
            '<td>' + inp('ad', r.ad, 'w-l', 'örn. TRB170327T15') + '</td><td>' + paraSec(r.para) + '</td>' +
            '<td>' + inp('nominal', r.nominal, 'w-m', '0') + '</td><td>' + inp('odenen', r.odenen, 'w-m', '0') + '</td><td>' + inp('maliyet', r.maliyet, 'w-m', 'örn. 96,8666') + '</td>' +
            '<td>' + inp('alis', r.alis, '', '', 'date') + '</td><td>' + inp('vade', r.vade, '', '', 'date') + '</td>' +
            '<td>' + inp('kupon', r.kupon, 'w-s', '0').replace('<input', '<input' + (r.tur === 'kuponlu' ? '' : ' disabled')) + '</td>' +
            '<td><select class="vk-sel" data-f="sik"' + (r.tur === 'kuponlu' ? '' : ' disabled') + '><option value="2"' + (String(r.sik) === '2' ? ' selected' : '') + '>6 aylık</option><option value="4"' + (String(r.sik) === '4' ? ' selected' : '') + '>3 aylık</option></select></td>' +
            '<td>' + inp('stopaj', r.stopaj, 'w-s', 'otomatik') + '</td>' +
            c('kalan') + c('brutKazanc') + c('stopaj') + c('net') + c('vadeSonuNet') + c('basit') + c('bilesik') + c('guncel') + takvim + sil,
    },
    yerli: {
        baslik: ['Hisse Kodu', 'Hisse Adı', 'Adet', 'Ort. Maliyet (₺)', 'Önceki İş Günü Kapanış (₺)', 'Toplam Değer (₺)', 'Günlük Değişim (%)', 'Günlük Kâr/Zarar (₺)', 'Maliyet Toplamı (₺)', 'Kâr/Zarar (₺)', 'Kâr/Zarar (%)', ''],
        satir: r => '<td>' + inp('kod', r.kod, 'w-s', 'THYAO').replace('<input', '<input list="vk-dl-yerli" autocomplete="off" style="text-transform:uppercase"') + '</td>' +
            '<td data-h="ad" style="white-space:normal; min-width:150px;">—</td><td>' + inp('adet', r.adet, '', '0') + '</td><td>' + inp('maliyet', r.maliyet, '', 'isteğe bağlı') + '</td>' +
            c('kap') + c('deger') + c('degisim') + c('gunlukKz') + c('maliyetT') + c('kz') + c('kzPct') + sil,
    },
    yabanci: {
        baslik: ['Hisse Kodu', 'Hisse Adı', 'Adet', 'Ort. Maliyet ($)', 'Önceki İş Günü Kapanış ($)', 'Toplam Değer ($)', 'Toplam Değer (₺)', 'Günlük Değişim (%)', 'Günlük Kâr/Zarar ($)', 'Maliyet Toplamı ($)', 'Kâr/Zarar ($)', 'Kâr/Zarar (%)', ''],
        satir: r => '<td>' + inp('kod', r.kod, 'w-s', 'AAPL').replace('<input', '<input list="vk-dl-yabanci" autocomplete="off" style="text-transform:uppercase"') + '</td>' +
            '<td data-h="ad" style="white-space:normal; min-width:150px;">—</td><td>' + inp('adet', r.adet, '', '0') + '</td><td>' + inp('maliyet', r.maliyet, '', 'isteğe bağlı') + '</td>' +
            c('kap') + c('deger') + c('degerTL') + c('degisim') + c('gunlukKz') + c('maliyetT') + c('kz') + c('kzPct') + sil,
    },
    kripto: {
        baslik: ['Kripto Kodu', 'Kripto Adı', 'Miktar', 'Maliyet Para', 'Ort. Maliyet', 'Fiyat ($)', 'Toplam Değer ($)', 'Toplam Değer (₺)', 'Son 24 Saat (%)', 'Son 24 Saat Kâr/Zarar ($)', 'Maliyet Toplamı', 'Kâr/Zarar', 'Kâr/Zarar (%)', ''],
        satir: r => '<td>' + inp('kod', r.kod, 'w-s', 'BTC').replace('<input', '<input list="vk-dl-kripto" autocomplete="off" style="text-transform:uppercase"') + '</td>' +
            '<td data-h="ad" style="white-space:normal; min-width:110px;">—</td><td>' + inp('adet', r.adet, '', '0,025') + '</td><td>' + paraSec(r.para, ['TL', 'USD']) + '</td><td>' + inp('maliyet', r.maliyet, '', 'isteğe bağlı') + '</td>' +
            c('kap') + c('deger') + c('degerTL') + c('degisim') + c('gunlukKz') + c('maliyetT') + c('kz') + c('kzPct') + sil,
    },
    altin: {
        baslik: ['Tür', 'Gram / Adet', 'Ort. Maliyet (₺)', 'Fiyat (₺)', 'Toplam Değer (₺)', 'Günlük Değişim (%)', 'Günlük Kâr/Zarar (₺)', 'Maliyet Toplamı (₺)', 'Kâr/Zarar (₺)', 'Kâr/Zarar (%)', ''],
        satir: r => '<td><select class="vk-sel" data-f="tur">' + ALTIN_TUR.map(t => '<option value="' + t[0] + '"' + (r.tur === t[0] ? ' selected' : '') + '>' + t[1] + '</option>').join('') + '</select></td>' +
            '<td>' + inp('adet', r.adet, '', '0') + ' <span data-h="birim" style="color:var(--ink-dim)"></span></td><td>' + inp('maliyet', r.maliyet, '', 'isteğe bağlı') + '</td>' +
            c('kap') + c('deger') + c('degisim') + c('gunlukKz') + c('maliyetT') + c('kz') + c('kzPct') + sil,
    },
};

function tabloCiz(sekme) {
    const T = TABLOLAR[sekme], el = document.getElementById('vk-tablo-' + sekme);
    if (!S[sekme].length) { el.innerHTML = ''; document.getElementById('vk-alt-' + sekme).innerHTML = '<div class="vk-bos">Henüz kayıt yok. Aşağıdaki düğmeyle ekleyebilirsiniz.</div>'; return; }
    el.innerHTML = '<thead><tr>' + T.baslik.map(b => '<th>' + b + '</th>').join('') + '</tr></thead><tbody>' +
        S[sekme].map(r => '<tr data-id="' + r.id + '">' + T.satir(r) + '</tr>').join('') + '</tbody>';
    hesaplariGuncelle(sekme);
}

const set = (tr, k, html) => { const e = tr.querySelector('[data-h="' + k + '"]'); if (e) e.innerHTML = html; };

function hesaplariGuncelle(sekme) {
    const el = document.getElementById('vk-tablo-' + sekme);
    const alt = document.getElementById('vk-alt-' + sekme);
    const toplam = { TL: {}, USD: {}, EUR: {} };
    const topla = (pb, k, v) => { if (v != null && !isNaN(v)) toplam[pb][k] = (toplam[pb][k] || 0) + v; };
    let eksikFiyat = 0, canliVar = false;

    S[sekme].forEach(r => {
        const tr = el.querySelector('tr[data-id="' + r.id + '"]'); if (!tr) return;
        if (sekme === 'mevduat') {
            const h = H.mevduatHesapla(r, BUGUN), pb = r.para;
            const st = tr.querySelector('[data-f="stopaj"]');
            if (r.tur === 'vadesiz') {
                set(tr, 'guncel', h ? para(h.guncel, pb) : '—');
                if (h) { topla(pb, 'vadesiz', h.guncel); topla(pb, 'guncel', h.guncel); }
            } else if (h) {
                st.placeholder = '%' + fmt(h.otomatik * 100, 1) + ' (otomatik)';
                set(tr, 'gun', h.gun); set(tr, 'brut', para(h.brut, pb)); set(tr, 'stopaj', para(h.stopaj, pb) + ' <span style="color:var(--ink-dim)">(%' + fmt(h.oran * 100, 1) + ')</span>');
                set(tr, 'net', para(h.net, pb)); set(tr, 'vadeSonu', '<b>' + para(h.vadeSonu, pb) + '</b>'); set(tr, 'guncel', para(h.guncel, pb));
                set(tr, 'kalan', h.bitti ? 'Vade doldu' : h.kalan);
                ['ana', 'brut', 'stopaj', 'net', 'vadeSonu', 'guncel'].forEach(k => topla(pb, k, k === 'ana' ? H.sayi(r.ana) : h[k]));
            } else ['gun', 'brut', 'stopaj', 'net', 'vadeSonu', 'guncel', 'kalan'].forEach(k => set(tr, k, '—'));
        } else if (sekme === 'tahvil') {
            const h = H.tahvilHesapla(r, BUGUN), pb = r.para;
            const st = tr.querySelector('[data-f="stopaj"]');
            if (h) {
                st.placeholder = '%' + fmt(h.otomatik * 100, 1) + ' (otomatik)';
                set(tr, 'kalan', h.bitti ? 'Vade doldu' : h.kalan);
                set(tr, 'brutKazanc', para(h.brutKazanc, pb)); set(tr, 'stopaj', para(h.stopaj, pb) + ' <span style="color:var(--ink-dim)">(%' + fmt(h.oran * 100, 1) + ')</span>');
                set(tr, 'net', para(h.net, pb)); set(tr, 'vadeSonuNet', '<b>' + para(h.vadeSonuNet, pb) + '</b>');
                set(tr, 'basit', '%' + fmt(h.basit, 2)); set(tr, 'bilesik', h.bilesik == null ? '—' : '%' + fmt(h.bilesik, 2)); set(tr, 'guncel', para(h.guncel, pb));
                topla(pb, 'odenen', h.odenen); topla(pb, 'net', h.net); topla(pb, 'vadeSonuNet', h.vadeSonuNet); topla(pb, 'guncel', h.guncel);
            } else ['kalan', 'brutKazanc', 'stopaj', 'net', 'vadeSonuNet', 'basit', 'bilesik', 'guncel'].forEach(k => set(tr, k, '—'));
            // boş bırakılan alan, girilen ikisinden hesaplanıp ipucu olarak gösterilir
            const tt = H.tahvilTutarlar(r);
            [['nominal', tt.nominal, 2], ['odenen', tt.odenen, 2], ['maliyet', tt.maliyet, 4]].forEach(a => {
                const el = tr.querySelector('[data-f="' + a[0] + '"]'); if (!el) return;
                el.placeholder = (!el.value && a[1] != null) ? 'hesaplanan: ' + fmt(a[1], a[2]) : (a[0] === 'maliyet' ? 'örn. 96,8666' : '0');
            });
        } else {
            const altin = sekme === 'altin', kripto = sekme === 'kripto';
            const kod = altin ? r.tur : (r.kod || '').trim().toUpperCase();
            const f = kod ? fiyatBul(sekme, kod) : null;
            const pb = sekme === 'yerli' || altin ? 'TL' : 'USD';
            if (altin) set(tr, 'birim', r.tur === 'gram' ? 'gram' : 'adet');
            else if (kod && (!f || (kripto && !f.canli))) canliAra(sekme, kod);
            const k = sekme + ':' + kod;
            const durum = ARANIYOR[k] ? 'Fiyat aranıyor…' : (HATA[k] || 'Fiyat bulunamadı');
            set(tr, 'ad', f ? kapat(f.ad || kod) : (kod ? '<span style="color:var(--ink-dim)">' + kapat(durum) + '</span>' : '—'));
            const h = kripto ? H.kriptoHesapla(r, f, KUR) : H.hisseHesapla(r, f);
            const mpb = kripto && h ? h.maliyetPara : pb, ek$ = kripto ? SEMBOL[mpb] : '';
            if (f && f.canli) canliVar = true;
            if (kod && !f && !ARANIYOR[k]) eksikFiyat++;
            if (h && f && h.kap != null) {
                set(tr, 'kap', fiyatFmt(h.kap) + (f.tarih ? ' <span style="color:var(--ink-dim); font-size:11px;">' + fTarih(f.tarih) + (f.saat ? ' ' + f.saat : '') + '</span>' : ''));
                set(tr, 'deger', '<b>' + fmt(h.deger, 2) + '</b>');
                if (pb === 'USD') set(tr, 'degerTL', para(H.tlye(h.deger, 'USD', KUR), 'TL', 0));
                set(tr, 'degisim', h.degisimPct == null ? '—' : renkli(h.degisimPct, fYuzde(h.degisimPct, 2)));
                set(tr, 'gunlukKz', h.gunlukKz == null ? '—' : renkli(h.gunlukKz, (h.gunlukKz > 0 ? '+' : '') + fmt(h.gunlukKz, 2)));
                topla(pb, 'deger', h.deger); topla(pb, 'gunlukKz', h.gunlukKz);
            } else ['kap', 'deger', 'degerTL', 'degisim', 'gunlukKz'].forEach(k => set(tr, k, '—'));
            set(tr, 'maliyetT', h && h.maliyetT != null ? fmt(h.maliyetT, 2) + ek$ : '—');
            set(tr, 'kz', h && h.kz != null ? renkli(h.kz, (h.kz > 0 ? '+' : '') + fmt(h.kz, 2) + ek$) : '—');
            set(tr, 'kzPct', h && h.kzPct != null ? renkli(h.kzPct, fYuzde(h.kzPct, 2)) : '—');
            if (h && h.kz != null) { topla(mpb, 'kz', h.kz); topla(mpb, 'kzMaliyet', h.maliyetT); }
        }
    });

    // Bölüm altı özeti (para cinsine göre)
    const satirlar = [];
    ['TL', 'USD', 'EUR'].forEach(pb => {
        const t = toplam[pb]; if (!Object.keys(t).length) return;
        let s = '<b>' + pb + ':</b> ';
        if (sekme === 'mevduat') s += (t.vadesiz != null ? 'Vadesiz ' + para(t.vadesiz, pb) + ' · ' : '') + (t.ana == null ? '' : (t.vadesiz != null ? 'Vadeli ana para ' : 'Ana para ') + para(t.ana, pb) + ' · Net faiz ' + para(t.net, pb) + ' · Vade sonu ' + para(t.vadeSonu, pb) + ' · ') + 'Güncel değer <b>' + para(t.guncel, pb) + '</b>';
        else if (sekme === 'tahvil') s += 'Ödenen ' + para(t.odenen, pb) + ' · Net kazanç ' + para(t.net, pb) + ' · Vade sonu net ' + para(t.vadeSonuNet, pb) + ' · Tahakkuk değeri <b>' + para(t.guncel, pb) + '</b>';
        else {
            const p = [];
            if (t.deger != null) p.push('Toplam değer <b>' + para(t.deger, pb) + '</b>' + (sekme === 'kripto' && KUR.USD ? ' (≈ ' + para(t.deger * KUR.USD, 'TL', 0) + ')' : ''));
            if (t.gunlukKz != null) p.push((sekme === 'kripto' ? 'Son 24 saat ' : 'Günlük ') + isaretli(t.gunlukKz, pb));
            if (t.kz != null) p.push((sekme === 'kripto' ? 'Maliyeti ' + pb + ' girilenlerde kâr/zarar ' : 'Kâr/zarar ') + isaretli(t.kz, pb) + (t.kzMaliyet ? ' (' + fYuzde(t.kz / t.kzMaliyet * 100, 2) + ')' : ''));
            if (!p.length) return;
            s += p.join(' · ');
        }
        satirlar.push(s);
    });
    let ek = '';
    if (sekme === 'yerli' || sekme === 'yabanci') {
        const m = FIYAT_META[sekme];
        if (m && m.tarih) ek = '<br>Günlük kayıt: ' + fTarih(m.tarih) + ' kapanışı' + (m.guncelleme ? ' (son güncelleme: ' + m.guncelleme + ')' : '') + '.';
        if (canliVar) ek += '<br>Günlük kayıtta olmayan semboller yazıldığı anda sorgulanır; fiyatın tarihi satırda görünür.' + (sekme === 'yabanci' ? '' : ' (Tarihi görünmeyen fiyatlar, seans saatlerine göre hesaplanmış son tamamlanmış kapanıştır.)');
        if (eksikFiyat) ek += '<br>Uyarı: ' + eksikFiyat + ' sembol için fiyat bulunamadı. Kodu kontrol edin.';
    }
    if (sekme === 'kripto' && eksikFiyat) ek = '<br>Uyarı: ' + eksikFiyat + ' kripto için fiyat bulunamadı. Kodu kontrol edin; piyasa değeri en büyük 300 kripto desteklenir.';
    alt.innerHTML = satirlar.join('<br>') + ek;
}

// ============================================================ TOPLAM KARTI
let chSinif = null, chPara = null;
const chGunluk = { TL: null, YP: null };
const RENK = SERI;
const PB_RENK = { TL: SERI[0], USD: SERI[1], EUR: SERI[2], KRIPTO: SERI[3], ALTIN: SERI[4] };
// Kripto ve altın iki pasta grafikte de aynı renkte görünsün
const SINIF_RENK = { fon: SERI[0], mevduat: SERI[1], tahvil: SERI[2], kripto: SERI[3], altin: SERI[4], yerli: SERI[5], yabanci: SERI[6] };
const PB_AD = { TL: 'TL', USD: 'USD', EUR: 'EUR', KRIPTO: 'Kripto', ALTIN: 'Altın' };

function pasta(mevcut, canvasId, etiketler, degerler, toplamTL, renkler) {
    if (mevcut) mevcut.destroy();
    if (typeof Chart === 'undefined') return null;
    return new Chart(document.getElementById(canvasId), {
        type: 'doughnut',
        data: { labels: etiketler, datasets: [{ data: degerler, backgroundColor: renkler || RENK, borderColor: renk('--card'), borderWidth: 2 }] },
        options: {
            maintainAspectRatio: false, cutout: '58%',
            plugins: {
                legend: { position: 'bottom', labels: { color: renk('--ink'), boxWidth: 12, font: { size: 11 } } },
                tooltip: { callbacks: { label: x => ' ' + x.label + ': ' + fmt(x.raw, 0) + ' ₺ (%' + fmt(x.raw / toplamTL * 100, 1) + ')' } },
            },
        },
    });
}

// Varlık sınıflarına göre günlük kazanç/kayıp (TL): artı yeşil, eksi kırmızı çubuk.
// yuzde: sınıfın dünkü değerine göre değişim (dün = bugünkü değer - günlük değişim).
function cubuk(mevcut, canvasId, satirlar) {
    if (mevcut) mevcut.destroy();
    if (typeof Chart === 'undefined') return null;
    const cubukRenk = satirlar.map(r => r.kz >= 0 ? renk('--green') : renk('--red'));
    return new Chart(document.getElementById(canvasId), {
        type: 'bar',
        data: { labels: satirlar.map(r => r.ad), datasets: [{ data: satirlar.map(r => Math.round(r.kz)), backgroundColor: cubukRenk, borderRadius: 4, maxBarThickness: 46 }] },
        options: {
            maintainAspectRatio: false, indexAxis: 'y',
            plugins: {
                legend: { display: false },
                tooltip: { callbacks: { label: x => {
                    const r = satirlar[x.dataIndex];
                    return ' ' + isaretli(r.kz, 'TL', 0) + (r.yuzde != null ? ' (' + fYuzde(r.yuzde, 4) + ')' : '');
                } } },
            },
            scales: {
                x: { ticks: { color: renk('--ink-dim'), font: { size: 11 }, maxTicksLimit: 6, callback: v => fmt(v, 0) + ' ₺' },
                     grid: { color: c => c.tick && c.tick.value === 0 ? renk('--ink-dim') : renk('--satir') } },
                y: { ticks: { color: renk('--ink'), font: { size: 11 } }, grid: { display: false } },
            },
        },
    });
}

function ozetGuncelle() {
    const T = H.toplamHesapla(S, FON, KUR, fiyatBirlesik(), BUGUN);
    const q = id => document.getElementById(id);
    q('vk-t-tl').innerHTML = fmt(T.toplamTL, 0) + '<span class="pb">₺</span>';
    q('vk-t-usd').textContent = T.toplamUSD != null ? para(T.toplamUSD, 'USD', 0) : '—';
    q('vk-t-eur').textContent = T.toplamEUR != null ? para(T.toplamEUR, 'EUR', 0) : '—';
    const rz = q('vk-t-gun'), g = T.gunluk || 0;
    rz.className = 'vk-rozet' + (g > 0.5 ? ' art' : g < -0.5 ? ' eks' : '');
    rz.textContent = (g > 0.5 ? '▲ ' : g < -0.5 ? '▼ ' : '') + isaretli(Math.round(g), 'TL', 0)
        + (T.gunlukPct != null ? '  ·  ' + fYuzde(T.gunlukPct, 4) : '');
    const pbSat = Object.keys(PB_AD).filter(pb => T.paraTL[pb] > 0);
    q('vk-pb-liste').innerHTML = pbSat.length ? pbSat.map(pb => {
        const pay = T.toplamTL > 0 ? T.paraTL[pb] / T.toplamTL * 100 : 0;
        return '<div class="vk-pb-satir">'
            + '<span class="vk-pb-kod"><span class="vk-nokta" style="background:' + PB_RENK[pb] + '"></span>' + PB_AD[pb] + '</span>'
            + '<span class="vk-pb-tutar">' + para(T.para[pb], SEMBOL[pb] ? pb : 'TL', 0) + (pb === 'USD' || pb === 'EUR' ? '<small>≈ ' + para(T.paraTL[pb], 'TL', 0) + '</small>' : '') + '</span>'
            + '<span class="vk-pb-yuzde">%' + fmt(pay, 1) + '</span>'
            + '<div class="vk-pb-bar"><span style="width:' + pay.toFixed(2) + '%; background:' + PB_RENK[pb] + '"></span></div>'
            + '</div>';
    }).join('') : '<div class="vk-bos">Henüz varlık eklenmedi.</div>';

    const ADLAR = { fon: 'Fonlar', mevduat: 'Mevduat', tahvil: 'Tahvil/Bono', yerli: 'Yerli Hisse/BYF', yabanci: 'Yabancı Hisse/ETF', kripto: 'Kripto', altin: 'Altın' };
    const sn = Object.keys(ADLAR).filter(k => T.sinif[k] > 0);
    const pr = pbSat.map(pb => [pb, T.paraTL[pb]]);
    chSinif = pasta(chSinif, 'vk-chart-sinif', sn.map(k => ADLAR[k]), sn.map(k => Math.round(T.sinif[k])), T.toplamTL, sn.map(k => SINIF_RENK[k]));
    chPara = pasta(chPara, 'vk-chart-para', pr.map(e => PB_AD[e[0]]), pr.map(e => Math.round(e[1])), T.toplamTL, pr.map(e => PB_RENK[e[0]]));
    ['TL', 'YP'].forEach(g => {
        const deger = T.grupSinif[g], kzS = T.grupGunluk[g], k = g.toLowerCase();
        const satirlar = Object.keys(ADLAR).filter(s => deger[s] > 0).map(s => {
            const kz = kzS[s] || 0, dun = deger[s] - kz;
            return { ad: ADLAR[s], kz, yuzde: dun > 0 ? kz / dun * 100 : null };
        });
        const var_ = satirlar.length > 0;
        q('vk-kutu-gunluk-' + k).style.display = var_ ? '' : 'none';
        q('vk-bos-gunluk-' + k).style.display = var_ ? 'none' : 'flex';
        if (var_) chGunluk[g] = cubuk(chGunluk[g], 'vk-chart-gunluk-' + k, satirlar);
        else if (chGunluk[g]) { chGunluk[g].destroy(); chGunluk[g] = null; }
        const top = satirlar.reduce((t, r) => t + r.kz, 0);
        q('vk-gt-' + k).innerHTML = var_
            ? renkli(top, '<b>' + isaretli(Math.round(top), 'TL', 0) + '</b>')
              + '<small>' + (KUR.USD ? '≈ ' + isaretli(top / KUR.USD, 'USD', 2) : 'USD kuru yok') + '</small>'
            : '—';
    });

    const u = q('vk-uyari'), msg = [];
    if (T.eksik.length) msg.push(T.eksik.join('/') + ' kuru bulunamadığı için bu para cinsindeki varlıklar toplama katılamadı.');
    if (msg.length) { u.style.display = 'block'; u.textContent = msg.join(' '); } else u.style.display = 'none';
    q('vk-kur-bilgi').textContent = KUR.USD ? 'Kurlar (TCMB döviz alış, ' + fTarih(KUR.tarih) + '): 1 USD = ' + fmt(KUR.USD, 4) + ' ₺ · 1 EUR = ' + fmt(KUR.EUR, 4) + ' ₺. Fonlar, TEFAS son fiyatıyla (unvanında DÖVİZ geçen fonlar USD, avro/euro yazanlar EUR olarak gösterilir); vadeli mevduat ve tahvil, bugüne kadar tahakkuk eden net faizle değerlenir.' : '';
}

window.fonOzetYayinla = function (bugunTL, dunTL, doviz) { FON = { bugun: bugunTL || 0, dun: dunTL || 0, doviz: doviz || null }; ozetGuncelle(); };

// ============================================================ OLAYLAR
function sekmeGoster(ad) {
    document.querySelectorAll('#vk-sekmeler .period-tab').forEach(b => b.classList.toggle('active', b.dataset.sek === ad));
    document.querySelectorAll('.vk-sek').forEach(d => { d.style.display = d.id === 'sek-' + ad ? '' : 'none'; });
    try { sessionStorage.setItem('vk_sekme', ad); } catch (e) {}
}
document.getElementById('vk-sekmeler').addEventListener('click', e => { const b = e.target.closest('.period-tab'); if (b) sekmeGoster(b.dataset.sek); });

document.querySelectorAll('[data-ekle]').forEach(b => b.addEventListener('click', () => {
    const s = b.dataset.ekle; S[s].push(VARSAYILAN[s]()); kaydet(); tabloCiz(s); ozetGuncelle();
}));

['mevduat', 'tahvil', 'yerli', 'yabanci', 'kripto', 'altin'].forEach(sekme => {
    const el = document.getElementById('vk-tablo-' + sekme);
    el.addEventListener('change', e => {
        if (e.target.classList.contains('vk-cal-i')) {
            const t = e.target.closest('.vk-tw').querySelector('.vk-tarih');
            t.value = e.target.value ? trTarih(e.target.value) : '';
            t.dispatchEvent(new Event('change', { bubbles: true }));
            return;
        }
        const tr = e.target.closest('tr[data-id]'); const f = e.target.dataset.f; if (!tr || !f) return;
        const r = S[sekme].find(x => x.id === tr.dataset.id); if (!r) return;
        let v = e.target.value;
        if (e.target.classList.contains('vk-tarih')) {
            const iso = tarihCoz(v);
            e.target.classList.toggle('vk-bad', iso === null);
            e.target.title = iso === null ? 'Tarihi gg.aa.yyyy biçiminde yazın (örn. 04.12.2026)' : '';
            v = iso === null ? '' : iso;
            if (iso) e.target.value = trTarih(iso);
        }
        if (f === 'kod') { v = v.trim().toUpperCase(); e.target.value = v; }
        r[f] = girdiAl(f, v);
        if (sekme === 'tahvil' && f === 'tur') {
            const k = v === 'kuponlu';
            tr.querySelector('[data-f="kupon"]').disabled = !k; tr.querySelector('[data-f="sik"]').disabled = !k;
        }
        kaydet();
        if (sekme === 'mevduat' && f === 'tur') tabloCiz(sekme); else hesaplariGuncelle(sekme);
        ozetGuncelle();
    });
    el.addEventListener('input', e => {
        if (!e.target.classList.contains('vk-tarih')) return;
        const x = e.target.value;
        if (/[^\d.]/.test(x)) return;
        for (let i = 0; i < x.length; i++) if (x[i] === '.' && i !== 2 && i !== 5) return;   // ayraç elle yazıldıysa karışma
        const d = x.replace(/\./g, '').slice(0, 8);
        e.target.value = d.length <= 2 ? d : d.length <= 4 ? d.slice(0, 2) + '.' + d.slice(2) : d.slice(0, 2) + '.' + d.slice(2, 4) + '.' + d.slice(4);
    });
    el.addEventListener('click', e => {
        const tb = e.target.closest('[data-takvim]');
        if (tb) { takvimEkle(sekme, tb); return; }
        const cb = e.target.closest('[data-cal]');
        if (cb) {
            const w = cb.closest('.vk-tw'), t = w.querySelector('.vk-tarih'), ci = w.querySelector('.vk-cal-i');
            ci.value = tarihCoz(t.value) || '';
            try { if (ci.showPicker) ci.showPicker(); else ci.click(); } catch (er) { t.focus(); }
            return;
        }
        const b = e.target.closest('[data-sil]'); if (!b) return;
        const tr = b.closest('tr[data-id]'); S[sekme] = S[sekme].filter(x => x.id !== tr.dataset.id);
        kaydet(); tabloCiz(sekme); ozetGuncelle();
    });
});

function takvimOlaylari(sekme, r) {
    if (sekme === 'mevduat') {
        const h = H.mevduatHesapla(r, BUGUN); if (!h) return null;
        const pb = r.para, ana = H.sayi(r.ana);
        return [{ tarih: r.bit, baslik: 'Vadeli mevduat vadesi: ' + para(ana, pb, 0),
            aciklama: 'Vade bitişi: ' + trTarih(r.bit) + '. Ana para ' + para(ana, pb) + ', faiz %' + fmt(H.sayi(r.faiz), 2) + ', vade sonu net bakiye ' + para(h.vadeSonu, pb) + '. (Kiyasso Portföyüm)' }];
    }
    const h = H.tahvilHesapla(r, BUGUN); if (!h) return null;
    const pb = r.para, ad = (r.ad || '').trim() || (r.tur === 'kuponlu' ? 'Tahvil' : 'Bono'), out = [];
    if (r.tur === 'kuponlu') {
        const sik = Number(r.sik) || 2, kt = h.nominal * H.sayi(r.kupon) / 100 / sik;
        H.kuponTarihleri(r.alis, r.vade, sik).forEach(t => { if (t < r.vade) out.push({ tarih: t, baslik: ad + ' kupon ödemesi', aciklama: 'Brüt kupon ≈ ' + para(kt, pb) + ' (stopaj öncesi). (Kiyasso Portföyüm)' }); });
    }
    out.push({ tarih: r.vade, baslik: ad + ' vadesi', aciklama: 'Vade: ' + trTarih(r.vade) + '. Nominal ' + para(h.nominal, pb, 0) + ', vade sonu net geri dönüş ≈ ' + para(h.vadeSonuNet, pb) + '. (Kiyasso Portföyüm)' });
    return out;
}
function takvimEkle(sekme, btn) {
    const tr = btn.closest('tr[data-id]'), r = tr && S[sekme].find(x => x.id === tr.dataset.id); if (!r) return;
    const ol = takvimOlaylari(sekme, r), eski = btn.textContent;
    const uyar = m => { btn.textContent = m; setTimeout(() => { btn.textContent = eski; }, 2500); };
    if (!ol) return uyar('Önce satırı doldurun');
    if (EN) ol.forEach(o => { o.baslik = cevir(o.baslik); o.aciklama = cevir(o.aciklama); });
    const gelecek = ol.filter(o => o.tarih >= BUGUN);
    if (!gelecek.length) return uyar('Vade geçmiş');
    if (btn.dataset.takvim === 'g') { window.open(H.googleLink(gelecek[gelecek.length - 1]), '_blank', 'noopener'); return; }
    const damga = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+/, '');
    const blob = new Blob([H.icsOlustur(gelecek, damga)], { type: 'text/calendar;charset=utf-8' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob);
    a.download = 'vade-' + ((r.ad || sekme).replace(/[^A-Za-z0-9_-]+/g, '') || sekme) + '-' + (gelecek[gelecek.length - 1].tarih) + '.ics';
    document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 3000);
}

// ---- yedek al / yükle
document.getElementById('vk-yedek-al').addEventListener('click', () => {
    let fonlar = {}; try { fonlar = JSON.parse(localStorage.getItem(FON_KEY)) || {}; } catch (e) {}
    let favoriler = []; try { favoriler = JSON.parse(localStorage.getItem(FAV_KEY)) || []; } catch (e) {}
    const blob = new Blob([JSON.stringify({ surum: 1, tarih: new Date().toISOString(), fonlar: fonlar, varliklar: S, favoriler: favoriler }, null, 1)], { type: 'application/json' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'kiyasso-portfoy-yedek-' + BUGUN + '.json';
    document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 2000);
});
document.getElementById('vk-yedek-yukle').addEventListener('click', () => document.getElementById('vk-yedek-dosya').click());
document.getElementById('vk-yedek-dosya').addEventListener('change', e => {
    const f = e.target.files[0]; if (!f) return;
    const rd = new FileReader();
    rd.onload = () => {
        try {
            const o = JSON.parse(rd.result);
            if (!o || typeof o !== 'object' || !o.varliklar || typeof o.varliklar !== 'object') throw new Error('biçim');
            if (!confirm('Bu cihazdaki mevcut portföy bilgilerinin üzerine yazılacak. Devam edilsin mi?')) return;
            localStorage.setItem(VK_KEY, JSON.stringify(o.varliklar));
            if (o.fonlar && typeof o.fonlar === 'object') localStorage.setItem(FON_KEY, JSON.stringify(o.fonlar));
            if (Array.isArray(o.favoriler)) {       // favoriler silinmez, yedektekiler eklenir
                let fav = []; try { fav = JSON.parse(localStorage.getItem(FAV_KEY)) || []; } catch (e) {}
                localStorage.setItem(FAV_KEY, JSON.stringify([...new Set(fav.concat(o.favoriler.filter(k => typeof k === 'string' && /^[A-Z0-9.]{2,12}$/.test(k))))]));
            }
            location.reload();
        } catch (err) { alert('Bu dosya geçerli bir Kiyasso yedeği değil.'); }
    };
    rd.readAsText(f); e.target.value = '';
});

// ============================================================ BAŞLAT
yukle();
['mevduat', 'tahvil', 'yerli', 'yabanci', 'kripto', 'altin'].forEach(tabloCiz);
try { const s = sessionStorage.getItem('vk_sekme'); if (s) sekmeGoster(s); } catch (e) {}
ozetGuncelle();

fetch('data/fon-kartlari/_benchmarks.json').then(r => r.ok ? r.json() : {}).then(b => {
    const son = a => (a && a.length) ? a[a.length - 1] : null;
    const u = son(b.USD), e = son(b.EUR);
    if (u) KUR.USD = u.value; if (e) KUR.EUR = e.value; if (u) KUR.tarih = u.time;
    ['mevduat', 'tahvil', 'yerli', 'yabanci', 'kripto', 'altin'].forEach(hesaplariGuncelle); ozetGuncelle();
}).catch(() => {});

fetch('data/piyasa_fiyatlari.json').then(r => r.ok ? r.json() : null).then(p => {
    if (!p) return;
    FIYAT = { yerli: p.yerli || {}, yabanci: p.yabanci || {}, kripto: p.kripto || {}, altin: p.altin || {} };
    FIYAT_META = { yerli: p.yerli_meta || {}, yabanci: p.yabanci_meta || {} };
    ['yerli', 'yabanci', 'kripto', 'altin'].forEach(s => {
        const dl = document.getElementById('vk-dl-' + s);
        if (dl) dl.innerHTML = (s === 'kripto' ? Object.keys(FIYAT[s]) : Object.keys(FIYAT[s]).sort()).map(k => '<option value="' + k + '">' + kapat(FIYAT[s][k].ad || '') + '</option>').join('');
        hesaplariGuncelle(s);
    });
    ozetGuncelle();
}).catch(() => {});
})();
</script>
"""


def _js():
    return JS.replace("__STOPAJ_JSON__", json.dumps(STOPAJ, ensure_ascii=False))


# Mevcut Portföyüm sayfasının (score_funds.py) üretilmiş HTML'inde bu iki yer bulunur:
ANCHOR_UST = '<div class="card">\n    <h2>Portföyüm</h2>'
ANCHOR_ALT = '<p style="color:var(--ink-dim); font-size:13px;">\n    Bu portföy sadece bu cihazda'
ANCHOR_SON = "</script>"


def entegre_et(body):
    """Üretilmiş Portföyüm gövdesine yeni bölümleri ekler. Beklenen yerler bulunamazsa sayfayı
    DEĞİŞTİRMEDEN geri verir (günlük çalışmanın kırılmaması için)."""
    if body.count(ANCHOR_UST) != 1 or body.count(ANCHOR_ALT) != 1 or not body.rstrip().endswith(ANCHOR_SON):
        print("UYARI: Portföyüm sayfasında beklenen yerler bulunamadı; ek varlık bölümleri eklenmedi.")
        return body
    body = body.replace(ANCHOR_UST, CSS + HTML_UST + ANCHOR_UST, 1)
    body = body.replace(ANCHOR_ALT, HTML_ALT + ANCHOR_ALT, 1)
    return body.rstrip() + "\n" + _js() + "\n"
