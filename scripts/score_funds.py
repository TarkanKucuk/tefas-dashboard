import pandas as pd
import numpy as np
import os
import traceback

# ============================================================
# TLREF (Borsa İstanbul TL Referans Faiz Endeksi) — Sharpe için risksiz oran.
# Artık otomatik: benchmarklar.parquet'teki TLREF_Endeks'in son 1 yıllık getirisi
# kullanılır (bkz. tlref_yillik_oran). Aşağıdaki sabit yalnızca TLREF verisi hiç
# yoksa/yetersizse devreye giren YEDEK değerdir.
RISK_FREE_RATE = 0.3999  # yedek (fallback) — TLREF verisi yoksa kullanılır

# "Hareketler" ve "Puanlama - Kategori Özeti" sayfalarında gösterilen uyarı:
# bu iki sayfanın hesaplamaları yalnızca TEFAS'a açık fonları baz alır.
ACIK_FON_UYARISI = (
    '<div id="acik-fon-uyarisi" style="background:rgba(120,140,180,0.12); border:1px solid var(--line); '
    'border-radius:8px; padding:10px 14px; margin-bottom:16px; color:var(--ink-dim); font-size:13px;">'
    "ℹ️ Bu sayfadaki hesaplamalar yalnızca TEFAS'a açık (alım-satıma açık) fonları baz alır."
    '</div>'
)

# Portföyüm ve Favorilerim sayfalarında ORTAK kullanılan Sharpe optimizasyonu JS
# mantığı — kod tekrarını önlemek için tek yerde tanımlanıp iki sayfaya da f-string
# içinde {SHARPE_OPT_JS} olarak enjekte edilir. Bu DÜZ bir string (f-string DEĞİL),
# bu yüzden içindeki { } karakterleri kaçışsız, olduğu gibi kalır.
SHARPE_OPT_JS = '''
/* ---------- Sharpe Optimizasyonu ---------- */

function gunlukGetiriSerisi(fiyatGrafigi) {
    // Basit ardışık-nokta getirisi (pct_change) — score_funds.py'nin resmi
    // Sharpe_1Y hesabıyla BİREBİR aynı yöntem. Önceden buradaki "gün farkına
    // göre normalize etme" mantığı, normal hafta sonu/tatil boşluklarını
    // (Cuma→Pazartesi gibi, her fonda her hafta olan gayet normal bir durum)
    // yanlışlıkla "seyreltilmiş veri" sayıp getiriyi günlere bölüyordu — bu,
    // volatiliteyi yapay olarak çok küçültüp Sharpe'ı anlamsız uç değerlere
    // (örn. BGP için -39) savuruyordu. Basit fark, doğru ve script'le tutarlı.
    if (!fiyatGrafigi || fiyatGrafigi.length < 2) return [];
    const sonuc = [];
    for (let i = 1; i < fiyatGrafigi.length; i++) {
        const onceki = fiyatGrafigi[i - 1], simdi = fiyatGrafigi[i];
        if (!(onceki.value > 0) || !(simdi.value > 0)) continue;
        sonuc.push({ date: simdi.time, getiri: simdi.value / onceki.value - 1 });
    }
    return sonuc;
}

function ortakTarihleriBul(serilerObj) {
    const kodlar = Object.keys(serilerObj);
    if (!kodlar.length) return [];
    let ortak = new Set(serilerObj[kodlar[0]].map(x => x.date));
    for (let i = 1; i < kodlar.length; i++) {
        const buSeri = new Set(serilerObj[kodlar[i]].map(x => x.date));
        ortak = new Set([...ortak].filter(t => buSeri.has(t)));
    }
    return [...ortak].sort();
}

function ortalama(arr) { return arr.reduce((a, b) => a + b, 0) / arr.length; }

function kovaryansHesapla(a, b) {
    const ma = ortalama(a), mb = ortalama(b);
    let toplam = 0;
    for (let i = 0; i < a.length; i++) toplam += (a[i] - ma) * (b[i] - mb);
    return toplam / Math.max(1, a.length - 1);
}

/**
 * Ledoit-Wolf shrinkage (Ledoit & Wolf, 2004 — "Honey, I Shrunk the Sample
 * Covariance Matrix", ölçekli birim matris hedefi). Ham örneklem kovaryans
 * matrisi (S), özellikle az gözlem/çok fon olduğunda gürültülü ve tahmin
 * hatasına aşırı duyarlı olabiliyor — bu, Monte Carlo optimizasyonunun
 * gürültüyü "gerçek sinyal" sanıp aşırı yoğunlaşmış ağırlıklar üretmesine
 * yol açabilir. Bu fonksiyon S'yi, kapalı-form (matris tersi gerektirmeyen)
 * bir formülle, "ortalama varyans × birim matris" hedefine doğru optimal
 * oranda büzerek daha sağlam/istikrarlı bir tahmin üretir:
 *   m_n = iz(S)/p,  d_n² = ‖S - m_n·I‖²_F,
 *   b_n² = min((1/n²)·Σ_k ‖x_k·x_kᵀ - S‖²_F, d_n²),  a_n² = d_n² - b_n²
 *   S* = (b_n²/d_n²)·m_n·I + (a_n²/d_n²)·S
 * getiriMatrisi: {kod: [günlük getiri, ...]}; ortGetiriler ve kovMatris
 * (S) zaten hesaplanmış olarak gelir — sadece S'yi büzülmüş haliyle geri döner.
 */
function ledoitWolfShrinkage(getiriMatrisi, kodlar, ortGetiriler, kovMatris) {
    const p = kodlar.length;
    const n = getiriMatrisi[kodlar[0]].length;
    if (p < 2 || n < 2) return kovMatris;

    let iz = 0;
    for (let i = 0; i < p; i++) iz += kovMatris[i][i];
    const m_n = iz / p;

    let d_n2 = 0;
    for (let i = 0; i < p; i++) {
        for (let j = 0; j < p; j++) {
            const hedef = (i === j) ? m_n : 0;
            const fark = kovMatris[i][j] - hedef;
            d_n2 += fark * fark;
        }
    }
    if (d_n2 <= 0) return kovMatris; // hedefle zaten örtüşüyor, büzmeye gerek yok

    let b_n2_toplam = 0;
    for (let k = 0; k < n; k++) {
        const x_k = kodlar.map((kod, i) => getiriMatrisi[kod][k] - ortGetiriler[i]);
        for (let i = 0; i < p; i++) {
            for (let j = 0; j < p; j++) {
                const fark = (x_k[i] * x_k[j]) - kovMatris[i][j];
                b_n2_toplam += fark * fark;
            }
        }
    }
    const b_n2 = Math.min(b_n2_toplam / (n * n), d_n2);
    const delta = b_n2 / d_n2; // optimal büzme yoğunluğu, 0-1 arası

    return kodlar.map((_, i) => kodlar.map((_, j) => {
        const hedef = (i === j) ? m_n : 0;
        return delta * hedef + (1 - delta) * kovMatris[i][j];
    }));
}

function portfoyGetiriVeRisk(agirliklar, ortGetiriler, kovMatris) {
    const n = agirliklar.length;
    let getiri = 0;
    for (let i = 0; i < n; i++) getiri += agirliklar[i] * ortGetiriler[i];
    let varyans = 0;
    for (let i = 0; i < n; i++)
        for (let j = 0; j < n; j++)
            varyans += agirliklar[i] * agirliklar[j] * kovMatris[i][j];
    return { getiri, risk: Math.sqrt(Math.max(0, varyans)) };
}

function yillikSharpe(gunlukGetiri, gunlukRisk, gunlukRiskFree) {
    if (!(gunlukRisk > 0)) return null;
    // Bileşik (geometrik) yıllıklandırma — score_funds.py'nin resmi Sharpe_1Y
    // hesaplamasıyla (ann_return = (1+ort)^252 - 1) birebir aynı yöntem.
    const yillikGetiri = Math.pow(1 + gunlukGetiri, 252) - 1;
    const yillikRisk = gunlukRisk * Math.sqrt(252);
    const yillikRiskFree = Math.pow(1 + gunlukRiskFree, 252) - 1;
    return (yillikGetiri - yillikRiskFree) / yillikRisk;
}

function rastgeleAgirlikUret(n, minA, maxA) {
    for (let deneme = 0; deneme < 5000; deneme++) {
        const ham = Array.from({ length: n }, () => Math.random());
        const toplam = ham.reduce((a, b) => a + b, 0);
        const agirliklar = ham.map(x => x / toplam);
        if (agirliklar.every(w => w >= minA - 1e-9 && w <= maxA + 1e-9)) return agirliklar;
    }
    return null;
}

function monteCarloOptimize(ortGetiriler, kovMatris, minA, maxA, gunlukRiskFree, denemeSayisi) {
    const n = ortGetiriler.length;
    let enIyiAgirlik = null, enIyiSharpe = -Infinity;
    let basarili = 0;
    for (let i = 0; i < denemeSayisi; i++) {
        const agirliklar = rastgeleAgirlikUret(n, minA, maxA);
        if (!agirliklar) continue;
        basarili++;
        const { getiri, risk } = portfoyGetiriVeRisk(agirliklar, ortGetiriler, kovMatris);
        const sharpe = yillikSharpe(getiri, risk, gunlukRiskFree);
        if (sharpe != null && sharpe > enIyiSharpe) {
            enIyiSharpe = sharpe;
            enIyiAgirlik = agirliklar;
        }
    }
    return { agirliklar: enIyiAgirlik, sharpe: enIyiAgirlik ? enIyiSharpe : null, basarili };
}

/**
 * Ortak optimizasyon çalıştırıcı. `kodlar`: fon kod listesi (fundsData'da mevcut
 * olmalı). `mevcutAgirliklar`: {kod: agirlik(0-1)} — Portföyüm için gerçek pay
 * bazlı ağırlıklar, Favoriler için eşit ağırlık (1/N) varsayımı geçirilir.
 * `sonucElementIdleri`: {durum, sonuc, mevcutSharpe, onerilenSharpe, tablo} DOM id'leri.
 */
function sharpeOptimizasyonuCalistir(kodlar, mevcutAgirliklar, minInputId, maxInputId, elementIdleri) {
    const durumEl = document.getElementById(elementIdleri.durum);
    const sonucEl = document.getElementById(elementIdleri.sonuc);
    sonucEl.style.display = 'none';
    durumEl.textContent = '';

    const gecerliKodlar = kodlar.filter(k => fundsData[k] && fundsData[k].fiyat_grafigi && fundsData[k].fiyat_grafigi.length > 1);
    if (gecerliKodlar.length < 2) {
        durumEl.textContent = 'Optimizasyon için en az 2 fon (fiyat verisi olan) gerekiyor.';
        return;
    }

    const minA = (parseFloat(document.getElementById(minInputId).value) || 0) / 100;
    const maxA = (parseFloat(document.getElementById(maxInputId).value) || 100) / 100;
    if (minA > maxA) {
        durumEl.textContent = 'Min. ağırlık, Max. ağırlıktan büyük olamaz.';
        return;
    }
    const n = gecerliKodlar.length;
    if (minA * n > 1 + 1e-9 || maxA * n < 1 - 1e-9) {
        durumEl.textContent = `Girilen Min/Max ağırlıklarla ${n} fonun toplamı %100 olacak bir dağılım matematiksel olarak mümkün değil.`;
        return;
    }

    const serilerObj = {};
    gecerliKodlar.forEach(k => { serilerObj[k] = gunlukGetiriSerisi(fundsData[k].fiyat_grafigi); });
    const ortakTarihler = ortakTarihleriBul(serilerObj);
    if (ortakTarihler.length < 30) {
        durumEl.textContent = `Fonlar arasında yeterli ortak veri yok (sadece ${ortakTarihler.length} gün) — en az 30 gün gerekiyor.`;
        return;
    }

    const getiriMatrisi = {};
    gecerliKodlar.forEach(k => {
        const harita = {};
        serilerObj[k].forEach(x => { harita[x.date] = x.getiri; });
        getiriMatrisi[k] = ortakTarihler.map(t => harita[t]);
    });
    const ortGetiriler = gecerliKodlar.map(k => ortalama(getiriMatrisi[k]));
    const hamKovMatris = gecerliKodlar.map(ki => gecerliKodlar.map(kj => kovaryansHesapla(getiriMatrisi[ki], getiriMatrisi[kj])));
    const kovMatris = ledoitWolfShrinkage(getiriMatrisi, gecerliKodlar, ortGetiriler, hamKovMatris);
    const gunlukRiskFree = Math.pow(1 + RISK_FREE_RATE_YILLIK, 1 / 252) - 1;

    const sonuc = monteCarloOptimize(ortGetiriler, kovMatris, minA, maxA, gunlukRiskFree, 20000);
    if (!sonuc.agirliklar) {
        durumEl.textContent = 'Girilen kısıtlara uyan bir ağırlık dağılımı bulunamadı — Min/Max aralığını genişletmeyi deneyin.';
        return;
    }

    // Mevcut (gerçek ya da eşit varsayımlı) ağırlıklarla mevcut Sharpe'ı hesapla
    const mevcutVektor = gecerliKodlar.map(k => mevcutAgirliklar[k] || 0);
    const mevcutToplam = mevcutVektor.reduce((a, b) => a + b, 0);
    const mevcutNormalize = mevcutToplam > 0 ? mevcutVektor.map(w => w / mevcutToplam) : gecerliKodlar.map(() => 1 / n);
    const mevcutSonuc = portfoyGetiriVeRisk(mevcutNormalize, ortGetiriler, kovMatris);
    const mevcutSharpe = yillikSharpe(mevcutSonuc.getiri, mevcutSonuc.risk, gunlukRiskFree);

    document.getElementById(elementIdleri.mevcutSharpe).textContent = mevcutSharpe != null ? mevcutSharpe.toFixed(2) : '—';
    document.getElementById(elementIdleri.onerilenSharpe).textContent = sonuc.sharpe.toFixed(2);

    // Her fonun KENDİ Sharpe oranı — kullanıcı geri bildirimiyle düzeltildi:
    // BUNU portföydeki fonların ORTAK (kesişen) tarih penceresinden DEĞİL, o
    // fonun KENDİ TAM geçmişinden (en fazla son ~252 iş günü, yani ~1 yıl;
    // daha kısa geçmişi varsa elindeki kadarıyla) hesaplıyoruz. Aksi halde,
    // portföydeki en kısa ömürlü fon, TÜM fonların Sharpe'ını kendi kısa
    // penceresine hapsedip yanlış/yanıltıcı sonuçlar üretiyordu.
    const kendiSharpeler = gecerliKodlar.map(k => {
        const tamSeri = serilerObj[k].map(x => x.getiri).slice(-252);
        // Eşik: score_funds.py'nin resmi Sharpe_1Y hesabı, son 1 yıllık
        // penceredeki gözlem sayısının en az 100 olmasını şart koşuyor
        // (len(daily_rets) >= 100) — aynı eşiği burada da uyguluyoruz.
        if (tamSeri.length < 100) return null;
        const kendiOrt = ortalama(tamSeri);
        const kendiRisk = Math.sqrt(tamSeri.reduce((s, x) => s + (x - kendiOrt) ** 2, 0) / Math.max(1, tamSeri.length - 1));
        return yillikSharpe(kendiOrt, kendiRisk, gunlukRiskFree);
    });

    let satirlar = gecerliKodlar.map((k, i) => ({
        kod: k,
        kendiSharpe: kendiSharpeler[i],
        mevcut: mevcutNormalize[i] * 100,
        onerilen: sonuc.agirliklar[i] * 100,
    }));
    satirlar.sort((a, b) => b.onerilen - a.onerilen);
    const mevcutBaslik = elementIdleri.mevcutEtiket || 'Mevcut Ağırlık';
    const tabloHtml = '<tr><th>Kod</th><th>Fonun Sharpe Rasyosu</th><th style="text-align:right;">' + mevcutBaslik + '</th><th style="text-align:right;">Önerilen Ağırlık</th></tr>' +
        satirlar.map(s => '<tr><td><a href="fon-karti.html?kod=' + s.kod + '">' + ((window.FON_ETIKET && window.FON_ETIKET[s.kod]) || s.kod) + '</a></td>' +
            '<td>' + (s.kendiSharpe != null ? s.kendiSharpe.toFixed(2) : '—') + '</td>' +
            '<td style="text-align:right;">' + s.mevcut.toFixed(1) + '%</td>' +
            '<td style="text-align:right;"><strong>' + s.onerilen.toFixed(1) + '%</strong></td></tr>').join('');
    document.getElementById(elementIdleri.tablo).innerHTML = tabloHtml;

    durumEl.textContent = '';
    sonucEl.style.display = 'block';
}

'''
# ============================================================

from piyasa_hesap import hesapla as piyasa_hesapla
from piyasa_hesap import hesapla_byf as piyasa_hesapla_byf
from piyasa_hesap import hesapla_emk as piyasa_hesapla_emk
from piyasa_sayfasi import yaz as piyasa_sayfasi_yaz
from portfoy_varliklar import entegre_et as portfoy_varliklar_entegre
from karsilastirma_sayfasi import yaz as karsilastirma_sayfasi_yaz

DATA_PATH = "tefas_gecmis_veri.parquet"
MAPPING_PATH = "fon_kategori_eslestirme.xlsx"
BENCHMARK_PATH = "benchmarklar.parquet"

WEIGHTS = {
    'Skor_Momentum': 0.35,
    'Skor_Getiri': 0.25,
    'Skor_ParaAkışı': 0.15,
    'Skor_Sharpe': 0.15,
    'Skor_StdDev': 0.10,
}
RETURN_SUBWEIGHTS = {'Getiri_3A_%': 0.20, 'Getiri_6A_%': 0.35, 'Getiri_1Y_%': 0.45}
LABEL_MAP = {'Skor_Momentum': 'Momentum', 'Skor_Getiri': 'Getiri',
             'Skor_ParaAkışı': 'ParaAkışı', 'Skor_Sharpe': 'Sharpe', 'Skor_StdDev': 'StdDev'}

NAV_PAGES = [
    ('index.html', 'Hareketler'),
    ('piyasa-gorunumu.html', '📊 Piyasa Görünümü'),
    ('fon-listeleme.html', 'Fon Listeleme'),
    ('karsilastirma.html', '⚖️ Fon Karşılaştırma'),
    ('favoriler.html', '★ Favorilerim'),
    ('portfoyum.html', '💼 Portföyüm'),
    ('kategori-ozeti.html', 'Puanlama - Kategori Özeti'),
    ('yeni-fonlar.html', 'En Son Eklenen Fonlar'),
]

BASE_STYLE = """
:root {
    --bg: #23252d;
    --panel: #2c2f39;
    --card: #12141a;
    --ink: #eef0f4;
    --ink-dim: #9aa0ac;
    --line: #3a3d48;
    --teal: #2f7c7a;
    --teal-bright: #3fb6ab;
    --green: #4cbb6d;
    --red: #e05a5a;
    --blue: #4a7fe0;
}
* { box-sizing: border-box; }
body {
    font-family: -apple-system, Segoe UI, Roboto, Arial, sans-serif;
    margin: 0; padding: 32px 40px 60px; background: var(--bg); color: var(--ink);
}
.header {
    background: linear-gradient(135deg, #1a3a5c 0%, #2f7c7a 100%);
    color: white; padding: 28px 32px; border-radius: 12px; margin-bottom: 24px;
    box-shadow: 0 2px 12px rgba(0,0,0,0.35);
}
.header h1 { margin: 0; font-size: 26px; font-weight: 600; }
.header .meta { display: flex; gap: 16px; flex-wrap: wrap; align-items: center; }
.header .meta span { font-size: 13px; white-space: nowrap; opacity: 0.9; }
.header .meta span:not(:last-child) { border-right: 1px solid rgba(255,255,255,0.25); padding-right: 16px; }
.nav-bar { display: flex; gap: 8px; margin-top: 12px; flex-wrap: wrap; }
.nav-bar a { color: white; text-decoration: none; padding: 5px 14px; border-radius: 20px; font-size: 13px; white-space: nowrap; }
@media (max-width: 640px) {
    body { padding: 14px 12px 40px; }
    .header { padding: 14px 16px; margin-bottom: 14px; }
    .header h1 { font-size: 17px; line-height: 1.3; }
    .header h1 span { display: block; font-size: 12px; margin-top: 2px; }
    .header img { height: 28px !important; width: 28px !important; }
    .header .meta { flex-wrap: nowrap; overflow-x: auto; -webkit-overflow-scrolling: touch; padding-bottom: 2px; }
    .nav-bar { flex-wrap: nowrap; overflow-x: auto; -webkit-overflow-scrolling: touch; margin-top: 8px; padding-bottom: 2px; }
    .card { padding: 12px 12px 16px; }
}
.card {
    background: var(--card); border: 1px solid var(--line); border-radius: 12px;
    padding: 20px 24px 24px; margin-bottom: 18px;
    box-shadow: 0 2px 12px rgba(0,0,0,0.25);
}
.kat-card h2 { margin: 0 0 4px 0; color: var(--teal-bright); font-size: 18px; }
.kat-count { color: var(--ink-dim); font-size: 13px; font-weight: 400; }
.kat-cols { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; }
@media (max-width: 800px) { .kat-cols { grid-template-columns: 1fr; } }
h3 { font-size: 13px; margin: 0 0 8px 0; color: var(--ink); }
h3.up { color: var(--green); }
h3.down { color: var(--red); }
table.mini { width: 100%; border-collapse: collapse; font-size: 13px; }
table.mini th { text-align: left; color: var(--ink-dim); font-weight: 500; padding: 4px 6px; border-bottom: 1px solid var(--line); }
table.mini td { padding: 5px 6px; border-bottom: 1px solid #1c1e26; color: var(--ink); }
table.mini td a { color: var(--teal-bright); font-weight: 600; text-decoration: underline; text-decoration-color: #3a6b68; }
table.mini td a:hover { color: #6fd8cd; text-decoration-color: #6fd8cd; }
.score-badge { display: inline-block; min-width: 50px; padding: 2px 7px; border-radius: 6px; font-weight: 600; text-align: center; }
.score-badge.good { background: rgba(76,187,109,0.18); color: var(--green); }
.score-badge.bad { background: rgba(224,90,90,0.18); color: var(--red); }
.period-tabs { display: flex; gap: 6px; margin-bottom: 18px; overflow-x: auto; -webkit-overflow-scrolling: touch; padding-bottom: 2px; }
.period-tab {
    padding: 8px 20px; border-radius: 8px; font-size: 14px; font-weight: 600; cursor: pointer;
    background: var(--panel); color: var(--ink-dim); border: 1px solid var(--line); white-space: nowrap; flex-shrink: 0;
}
.period-tab.active { background: var(--blue); color: white; border-color: var(--blue); }
.period-panel { display: none; }
.period-panel.active { display: block; }
footer { text-align: center; color: var(--ink-dim); font-size: 12px; margin-top: 24px; }
.pos { color: var(--green); font-weight: 600; }
.neg { color: var(--red); font-weight: 600; }
"""


def fonlarca_link(kod):
    return f'<a href="fon-karti.html?kod={kod}" target="_blank">{kod}</a>'
def kisalt_unvan(ad):
    """Fon unvanındaki uzun parantez içi ifadeleri kısaltır (sadece görüntüleme
    amaçlı — kaynak veriyi değiştirmez). Örn: '... (HİSSE SENEDİ YOĞUN FON)'
    -> '... (HSYF)'."""
    if not ad:
        return ad
    return ad.replace("(HİSSE SENEDİ YOĞUN FON)", "(HSYF)")


def load_fon_adlari():
    """Fon adlarını TEFAS'ın kendi 'Fon Unvanı' verisinden (tefas_portfoy_dagilim.parquet)
    okur — manuel eşleştirme dosyasına (fon_kategori_eslestirme.xlsx) bağımlı kalmasın diye.
    O dosya sadece Alt Kategori (kendi sınıflandırmamız) için hâlâ gerekli."""
    path = "tefas_portfoy_dagilim.parquet"
    if not os.path.exists(path):
        return {}
    try:
        df = pd.read_parquet(path, columns=["Fon Kodu", "Fon Unvanı", "Tarih"])
    except Exception:
        return {}
    df = df.dropna(subset=["Fon Unvanı"]).sort_values("Tarih")
    if df.empty:
        return {}
    return df.groupby("Fon Kodu")["Fon Unvanı"].last().to_dict()


def load_acik_fon_kodlari():
    """TEFAS'a açık (getFplFonList'te yer alan) fon kodlarının kümesini döner.
    Dosya yoksa/boşsa None döner — bu durumda çağıran taraf hiçbir filtre
    uygulamamalı (veri henüz toplanmamışsa 'En Son Eklenen Fonlar' boşalmasın)."""
    path = "tefas_acik_fonlar.parquet"
    if not os.path.exists(path):
        print(f"[acik_fon] {path} bulunamadı, filtre uygulanmayacak.")
        return None
    try:
        df = pd.read_parquet(path, columns=["Fon Kodu"])
    except Exception as e:
        print(f"[acik_fon] {path} okunamadı ({e}), filtre uygulanmayacak.")
        return None
    if df.empty:
        print(f"[acik_fon] {path} boş, filtre uygulanmayacak.")
        return None
    kodlar = set(df["Fon Kodu"])
    print(f"[acik_fon] {len(kodlar)} açık fon kodu yüklendi. KSP içeriyor mu: {'KSP' in kodlar}")
    return kodlar

def nav_bar(active):
    parts = []
    for href, label in NAV_PAGES:
        style = ("background:rgba(255,255,255,0.28); font-weight:600;" if href == active
                 else "background:rgba(255,255,255,0.12);")
        parts.append(f'<a href="{href}" style="{style}">{label}</a>')
    return '<div class="nav-bar">' + ''.join(parts) + '</div>'


def page_header(active, subtitle, anchor, extra_meta=""):
    return f"""<div class="header">
    <div style="display:flex; align-items:center; gap:12px; margin-bottom:8px; flex-wrap:wrap;">
        <img src="logo.jpg" alt="Fonlarca" style="height:36px; width:36px; border-radius:8px; object-fit:cover;">
        <h1>FONLARCA <span style="font-weight:400; opacity:0.75; font-size:16px;">— {subtitle}</span></h1>
        <div class="fund-search-wrap">
            <input type="text" id="fundSearchInput" list="fundSearchList" placeholder="🔍 Fon ara (kod veya isim)…" autocomplete="off">
            <datalist id="fundSearchList"></datalist>
        </div>
    </div>
    <div class="meta"><span>Son güncelleme: {anchor.date()}</span>{extra_meta}</div>
    {nav_bar(active)}
</div>"""


FUND_SEARCH_STYLE = """
.fund-search-wrap { margin-left: auto; flex: 1; min-width: 200px; max-width: 340px; }
.fund-search-wrap input {
    width: 100%; background: rgba(255,255,255,0.15); border: 1px solid rgba(255,255,255,0.3);
    color: white; border-radius: 8px; padding: 8px 12px; font-size: 13px;
}
.fund-search-wrap input::placeholder { color: rgba(255,255,255,0.7); }
@media (max-width: 640px) {
    .fund-search-wrap { margin-left: 0; max-width: none; width: 100%; }
}
"""

FUND_SEARCH_SCRIPT = """
<script>
(function() {
    var input = document.getElementById('fundSearchInput');
    var list = document.getElementById('fundSearchList');
    if (!input || !list) return;
    var funds = [];
    function jsonAl(yol) {
        return fetch(yol).then(function(r) { return r.ok ? r.json() : []; }).catch(function() { return []; });
    }
    // Yatırım fonları + borsa yatırım fonları (BYF'ler BIST koduyla listelenir) + emeklilik fonları
    Promise.all([jsonAl('data/fon-kartlari/_index.json'), jsonAl('data/fon-kartlari/_byf_index.json'),
                 jsonAl('data/fon-kartlari/_emk_index.json')])
        .then(function(sonuc) {
            var byfler = (sonuc[1] || []).map(function(f) {
                return {kod: f.kod, ad: f.ad, bist: f.bist, byf: true};
            });
            var emkler = (sonuc[2] || []).map(function(f) { return {kod: f.kod, ad: f.ad, emk: true}; });
            funds = (sonuc[0] || []).concat(byfler, emkler);
            list.innerHTML = funds.map(function(f) {
                if (f.byf) {
                    var b = f.bist || f.kod;
                    return '<option value="' + b + '">' + b + ' · BYF (TEFAS: ' + f.kod + ') — ' + (f.ad || '') + '</option>';
                }
                var isaret = (f.acik === false) ? ' 🔴' : '';
                return '<option value="' + f.kod + '">' + f.kod + (f.emk ? ' · BES' : '') + ' — ' + (f.ad || '') + isaret + '</option>';
            }).join('');
        });
    function go(e) {
        var raw = input.value.trim();
        if (!raw) return;
        var kod = raw.split(/[—·-]/)[0].replace(/[^A-Za-z0-9]/g, '').toUpperCase();
        // Yazarken: daha uzun bir BIST kodunun başıysa (örn. "OPX" -> "OPX30") bekle
        if (e && e.type === 'input' && funds.some(function(f) {
            var b = (f.bist || '').toUpperCase();
            return b.length > kod.length && b.indexOf(kod) === 0;
        })) return;
        var match = funds.find(function(f) { return f.kod.toUpperCase() === kod; })
                 || funds.find(function(f) { return f.byf && (f.bist || '').toUpperCase() === kod; });
        if (match) window.location.href = 'fon-karti.html?kod=' + match.kod;
    }
    // 'change' olayı, datalist'ten fareyle seçim yapıldığında bazı tarayıcılarda
    // güvenilir şekilde tetiklenmiyor (input odaktan çıkmadığı sürece). 'input'
    // olayı seçimde de yazarken de tetiklenir; go() zaten TAM eşleşme aradığı
    // için yazarken hiçbir şey olmaz, sadece tam kod yazılınca/seçilince çalışır.
    input.addEventListener('input', go);
    input.addEventListener('change', go);
    input.addEventListener('keydown', function(e) { if (e.key === 'Enter') { e.preventDefault(); go(); } });
})();
</script>"""


def page_shell(title, active, body, extra_style="", extra_head=""):
    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="manifest" href="manifest.json">
<meta name="theme-color" content="#12141a">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="icon" href="icon-192.png">
{extra_head}
<style>{BASE_STYLE}{FUND_SEARCH_STYLE}{extra_style}</style>
</head>
<body>
{body}
{FUND_SEARCH_SCRIPT}
</body>
</html>"""


# ------------------------------------------------------------------
# Puanlama hesapları
# ------------------------------------------------------------------

def pct_rank_within(df, col, ascending=True):
    """Alt Kategori içinde percentile (0-100) hesaplar."""
    out = pd.Series(np.nan, index=df.index)
    for _, idx in df.groupby('Alt Kategori').groups.items():
        sub = df.loc[idx, col]
        valid = sub.dropna()
        if len(valid) < 2:
            out.loc[valid.index] = 50.0
            continue
        out.loc[valid.index] = valid.rank(pct=True, ascending=ascending) * 100
    return out


def tlref_yillik_oran(bench_df, anchor):
    """TLREF endeksinin, anchor tarihine kadarki son 1 yıllık getirisini (risksiz
    oran, kesir olarak; örn. 0.42 = %42) döndürür. Bu, o gün itibarıyla TLREF'te
    duran birinin son 1 yılda elde ettiği gerçekleşmiş getiridir. Veri yetersizse
    yedek RISK_FREE_RATE sabitine düşer — böylece hiçbir durumda hesap kırılmaz."""
    if bench_df is None or "TLREF_Endeks" not in getattr(bench_df, "columns", []):
        return RISK_FREE_RATE
    b = bench_df[["Tarih", "TLREF_Endeks"]].dropna()
    b = b[b["Tarih"] <= anchor].sort_values("Tarih")
    if len(b) < 2:
        return RISK_FREE_RATE
    son_deger = float(b.iloc[-1]["TLREF_Endeks"])
    cutoff = anchor - pd.DateOffset(years=1)
    gecmis = b[b["Tarih"] <= cutoff]
    if gecmis.empty:
        return RISK_FREE_RATE
    onceki_deger = float(gecmis.iloc[-1]["TLREF_Endeks"])
    if son_deger <= 0 or onceki_deger <= 0:
        return RISK_FREE_RATE
    return son_deger / onceki_deger - 1


def build_fund_metrics(df, bench_df=None):
    anchor = df['Tarih'].max()
    # Sharpe risksiz oranı: TLREF endeksinin anchor'a kadarki son 1 yıllık getirisi.
    # bench_df verilmezse (veya TLREF verisi yoksa) yedek sabit kullanılır.
    risk_free = tlref_yillik_oran(bench_df, anchor)
    records = []

    for fon_kodu, g in df.groupby('Fon Kodu'):
        g = g.sort_values('Tarih')
        latest = g.iloc[-1]
        first_date = g['Tarih'].iloc[0]
        history_days = (anchor - first_date).days

        rec = {
            'Fon Kodu': fon_kodu,
            'Son Tarih': latest['Tarih'],
            'Veri Geçmişi (gün)': history_days,
            'Fon Toplam Değer': latest['Fon Toplam Değer'],
            'Kişi Sayısı': latest['Kişi Sayısı'],
        }

        # Momentum + Para Akışı (1 ay)
        cutoff = anchor - pd.Timedelta(days=30)
        past = g[g['Tarih'] <= cutoff]
        if not past.empty and past.iloc[-1]['Fiyat'] > 0:
            past_row = past.iloc[-1]
            rec['Getiri_1A_%'] = (latest['Fiyat'] / past_row['Fiyat'] - 1) * 100
            units_start = past_row['Tedavüldeki Pay Sayısı']
            units_end = latest['Tedavüldeki Pay Sayısı']
            if pd.notna(units_start) and units_start != 0:
                rec['Net_Akış_TL'] = (units_end - units_start) * latest['Fiyat']
        else:
            rec['Getiri_1A_%'] = np.nan

        # Getiri dönemleri
        for label, days in [('3A', 90), ('6A', 180), ('1Y', 365)]:
            cutoff = anchor - pd.Timedelta(days=days)
            past = g[g['Tarih'] <= cutoff]
            if not past.empty and past.iloc[-1]['Fiyat'] > 0 and history_days >= days - 15:
                rec[f'Getiri_{label}_%'] = (latest['Fiyat'] / past.iloc[-1]['Fiyat'] - 1) * 100
            else:
                rec[f'Getiri_{label}_%'] = np.nan

        # Sharpe & StdDev (son 1 yıl)
        if history_days >= 300:
            window = g[g['Tarih'] >= (anchor - pd.Timedelta(days=365))].copy()
            window['gunluk_getiri'] = window['Fiyat'].pct_change()
            daily_rets = window['gunluk_getiri'].dropna()
            if len(daily_rets) >= 100:
                ann_return = (1 + daily_rets.mean()) ** 252 - 1
                ann_vol = daily_rets.std() * np.sqrt(252)
                rec['StdDev_1Y_%'] = ann_vol * 100
                rec['Sharpe_1Y'] = (ann_return - risk_free) / ann_vol if ann_vol > 0 else np.nan

        records.append(rec)

    return pd.DataFrame(records), anchor


def compute_scores(res):
    kat_toplam = res.groupby('Alt Kategori')['Net_Akış_TL'].apply(lambda x: x.abs().sum())
    res['Kategori_Toplam_Akış_Hareketi_TL'] = res['Alt Kategori'].map(kat_toplam)
    res['Fon_Payı_%'] = np.where(
        res['Kategori_Toplam_Akış_Hareketi_TL'] > 0,
        res['Net_Akış_TL'] / res['Kategori_Toplam_Akış_Hareketi_TL'] * 100,
        0.0,
    )

    res['Skor_Momentum'] = pct_rank_within(res, 'Getiri_1A_%', ascending=True)
    res['Skor_ParaAkışı'] = pct_rank_within(res, 'Fon_Payı_%', ascending=True)
    res['Skor_Sharpe'] = pct_rank_within(res, 'Sharpe_1Y', ascending=True)
    res['Skor_StdDev'] = pct_rank_within(res, 'StdDev_1Y_%', ascending=False)

    period_pct = {c: pct_rank_within(res, c, ascending=True) for c in RETURN_SUBWEIGHTS}
    return_scores = []
    for i in res.index:
        available = {c: period_pct[c].loc[i] for c in RETURN_SUBWEIGHTS if not pd.isna(period_pct[c].loc[i])}
        if not available:
            return_scores.append(np.nan)
            continue
        total_w = sum(RETURN_SUBWEIGHTS[c] for c in available)
        weighted_avg = sum(RETURN_SUBWEIGHTS[c] / total_w * v for c, v in available.items())
        penalty = (np.std(list(available.values())) * 0.15) if len(available) >= 2 else 0.0
        return_scores.append(np.clip(weighted_avg - penalty, 0, 100))
    res['Skor_Getiri'] = return_scores

    final_scores, components_used = [], []
    for i in res.index:
        available = {c: res.loc[i, c] for c in WEIGHTS if not pd.isna(res.loc[i, c])}
        if 'Skor_Momentum' not in available:
            final_scores.append(np.nan)
            components_used.append("Yetersiz veri")
            continue
        total_w = sum(WEIGHTS[c] for c in available)
        score = sum(WEIGHTS[c] / total_w * v for c, v in available.items())
        final_scores.append(round(score, 2))
        components_used.append("+".join(LABEL_MAP[c] for c in available))

    res['TEFAS_Skoru'] = final_scores
    res['Kullanılan_Bileşenler'] = components_used
    res['Kategori_Sırası'] = res.groupby('Alt Kategori')['TEFAS_Skoru'].rank(ascending=False, method='min')
    return res


# ------------------------------------------------------------------
# Sayfa 2: Kategori Özeti
# ------------------------------------------------------------------

def write_category_summary(res, anchor):
    plot_df = res[res['TEFAS_Skoru'].notna()]
    sections = []
    kategori_listesi = []
    for kat, g in plot_df.groupby('Alt Kategori', sort=True):
        if len(g) < 3:
            continue
        kategori_listesi.append(kat)
        g_sorted = g.sort_values('TEFAS_Skoru', ascending=False)
        top5 = g_sorted.head(5)
        bottom5 = g_sorted.tail(5).sort_values('TEFAS_Skoru')

        def rows(sub, cls):
            out = ""
            for _, r in sub.iterrows():
                out += (f"<tr><td>{fonlarca_link(r['Fon Kodu'])}</td><td>{kisalt_unvan(r['Fon Adı'])}</td>"
                        f"<td><span class='score-badge {cls}'>{r['TEFAS_Skoru']:.1f}</span></td></tr>")
            return out

        sections.append(f"""
<div class="card kat-card" data-kategori="{kat}">
    <h2>{kat} <span class="kat-count">({len(g)} fon)</span></h2>
    <div class="kat-cols">
        <div>
            <h3 class="up">▲ En İyi 5</h3>
            <table class="mini"><tr><th>Kod</th><th>Fon Adı</th><th>Skor</th></tr>{rows(top5, 'good')}</table>
        </div>
        <div>
            <h3 class="down">▼ En Kötü 5</h3>
            <table class="mini"><tr><th>Kod</th><th>Fon Adı</th><th>Skor</th></tr>{rows(bottom5, 'bad')}</table>
        </div>
    </div>
</div>""")

    kategori_secenekleri = "".join(f'<option value="{k}">{k}</option>' for k in kategori_listesi)
    filtre_kutusu = f"""
<div class="card">
    <label for="kategori-filter" style="color:var(--ink-dim); font-size:13px; margin-right:8px;">Kategori:</label>
    <select id="kategori-filter" style="background:var(--panel); color:var(--ink); border:1px solid var(--line); border-radius:8px; padding:8px 10px; font-size:14px; min-width:220px;">
        <option value="">Tümü</option>
        {kategori_secenekleri}
    </select>
</div>
<script>
document.getElementById('kategori-filter').addEventListener('change', function(){{
    const secili = this.value;
    document.querySelectorAll('.kat-card').forEach(function(kart){{
        kart.style.display = (!secili || kart.dataset.kategori === secili) ? '' : 'none';
    }});
}});
</script>"""

    body = f"""{page_header('kategori-ozeti.html', 'Kategori Özeti', anchor)}
{ACIK_FON_UYARISI}
{filtre_kutusu}
{''.join(sections)}"""

    with open("docs/kategori-ozeti.html", "w", encoding="utf-8") as f:
        f.write(page_shell("FONLARCA — Kategori Özeti", "kategori-ozeti.html", body))
    print("Kategori özeti oluşturuldu: docs/kategori-ozeti.html")


# ------------------------------------------------------------------
# Sayfa 3: Hareketler (Günlük / Haftalık / Aylık sekmeler) — açılış sayfası
# ------------------------------------------------------------------

def skor_hareketleri_hesapla(skor_df, mapping, pencereler=(3, 5, 10)):
    """skor_gecmisi.parquet'ten, her pencere (iş günü) için fonların Kategori
    Skoru değişimini (delta) ve son `pencere` günün kaçında AYNI YÖNDE hareket
    ettiğini (trend tutarlılığı) hesaplar. Dönüş: {'3': [...], '5': [...], '10': [...]}."""
    if skor_df is None or skor_df.empty:
        return {str(p): [] for p in pencereler}

    skor_df = skor_df.copy()
    skor_df["Tarih"] = pd.to_datetime(skor_df["Tarih"]).dt.normalize()
    skor_df = skor_df.sort_values(["Fon Kodu", "Tarih"])

    ad_by_kod = mapping.set_index("Fon Kodu")["Fon Adı"].to_dict() if mapping is not None else {}

    sonuc = {}
    for pencere in pencereler:
        kayitlar = []
        for kod, g in skor_df.groupby("Fon Kodu"):
            if len(g) < pencere + 1:
                continue  # bu pencere için yeterli geçmiş yok
            son = g.iloc[-1]
            onceki = g.iloc[-(pencere + 1)]
            onceki_skor, simdiki_skor = onceki["Kategori Skoru"], son["Kategori Skoru"]
            if pd.isna(onceki_skor) or pd.isna(simdiki_skor):
                continue
            degisim = float(simdiki_skor) - float(onceki_skor)

            # Trend tutarlılığı: son `pencere` günün ardışık farklarının kaçı
            # genel değişimle AYNI yönde (gürültü mü, tutarlı bir trend mi ayırt eder)
            son_seri = g.tail(pencere + 1)["Kategori Skoru"].values
            ardisik_farklar = son_seri[1:] - son_seri[:-1]
            genel_yon = 1 if degisim > 0 else (-1 if degisim < 0 else 0)
            ayni_yonde = sum(1 for f in ardisik_farklar if genel_yon != 0 and (f > 0) == (genel_yon > 0))

            kayitlar.append({
                "kod": kod,
                "ad": kisalt_unvan(ad_by_kod.get(kod, "")),
                "kat": son["Alt Kategori"],
                "onceki": round(float(onceki_skor), 1),
                "simdiki": round(float(simdiki_skor), 1),
                "degisim": round(degisim, 1),
                "tutarliPay": int(ayni_yonde),
                "tutarliPayda": int(pencere),
            })
        sonuc[str(pencere)] = kayitlar
    return sonuc


def build_movers(df, mapping, days, acik_fon_kodlari=None):
    anchor = df['Tarih'].max()
    cutoff = anchor - pd.Timedelta(days=days)
    records = []
    for fon_kodu, g in df.groupby('Fon Kodu'):
        # Kapalı (TEFAS'a alım-satıma kapalı) fonlar hareketlere girmez.
        if acik_fon_kodlari is not None and fon_kodu not in acik_fon_kodlari:
            continue
        g = g.sort_values('Tarih')
        latest = g.iloc[-1]
        past = g[g['Tarih'] <= cutoff]
        if past.empty:
            continue
        past_row = past.iloc[-1]
        if past_row['Fiyat'] <= 0:
            continue

        rec = {
            'Fon Kodu': fon_kodu,
            'Fiyat_Değişim_%': (latest['Fiyat'] / past_row['Fiyat'] - 1) * 100,
        }

        kisi_start, kisi_end = past_row['Kişi Sayısı'], latest['Kişi Sayısı']
        if pd.notna(kisi_start) and pd.notna(kisi_end):
            rec['Kişi_Değişim'] = kisi_end - kisi_start

        units_start, units_end = past_row['Tedavüldeki Pay Sayısı'], latest['Tedavüldeki Pay Sayısı']
        if pd.notna(units_start) and units_start != 0:
            rec['Net_Akış_TL'] = (units_end - units_start) * latest['Fiyat']

        records.append(rec)

    movers = pd.DataFrame(records)
    movers = movers.merge(mapping[['Fon Kodu', 'Fon Adı', 'Alt Kategori']], on='Fon Kodu', how='left')
    movers = movers[movers['Alt Kategori'].notna()]
    return movers, anchor


def byf_hareketleri_hesapla(gecmis_path="byf_gecmis.parquet", bilgi_path="byf_bilgileri.parquet",
                            periods=(('gunluk', 1), ('haftalik', 7), ('aylik', 30))):
    """Borsa yatırım fonları (BYF) için Hareketler verisi: fiyat değişimi BORSA
    FİYATINDAN (TEFAS'ın ve fon kartının kullandığı gibi), net para akışı
    (pay sayısı değişimi x son pay değeri). BYF'lerde yatırımcı sayısı ve skor yok.
    Kategori = TEFAS'ın fon türü. Dosyalar yoksa boş döner (sayfa BYF seçimini gizler)."""
    if not (os.path.exists(gecmis_path) and os.path.exists(bilgi_path)):
        return {key: [] for key, _ in periods}, []
    g_all = pd.read_parquet(gecmis_path)
    g_all["Tarih"] = pd.to_datetime(g_all["Tarih"]).dt.normalize()
    g_all = g_all.sort_values(["Fon Kodu", "Tarih"])
    bilgi = pd.read_parquet(bilgi_path).set_index("Fon Kodu")

    sonuc = {}
    for key, days in periods:
        kayitlar = []
        for kod, g in g_all.groupby("Fon Kodu"):
            borsa = g[g["Borsa Fiyatı"] > 0]
            if borsa.empty or kod not in bilgi.index:
                continue
            b = bilgi.loc[kod]
            anchor = borsa["Tarih"].max()
            gecmis = borsa[borsa["Tarih"] <= anchor - pd.Timedelta(days=days)]
            if gecmis.empty:
                continue
            fiyat = (borsa["Borsa Fiyatı"].iloc[-1] / gecmis["Borsa Fiyatı"].iloc[-1] - 1) * 100

            akis = None
            nav = g[g["Fiyat"] > 0]
            nav_gecmis = nav[nav["Tarih"] <= nav["Tarih"].max() - pd.Timedelta(days=days)]
            if not nav.empty and not nav_gecmis.empty:
                pay_bas = nav_gecmis["Tedavüldeki Pay Sayısı"].iloc[-1]
                pay_son = nav["Tedavüldeki Pay Sayısı"].iloc[-1]
                if pd.notna(pay_bas) and pd.notna(pay_son) and pay_bas != 0:
                    akis = round(float((pay_son - pay_bas) * nav["Fiyat"].iloc[-1]), 2)

            kayitlar.append({
                "kod": kod,
                "bist": None if pd.isna(b.get("BIST Kodu")) else str(b.get("BIST Kodu")),
                "ad": kisalt_unvan(b.get("Fon Adı")),
                "kat": b.get("Fon Türü"),
                "fiyat": round(float(fiyat), 4),
                "kisi": None,
                "akis": akis,
            })
        sonuc[key] = kayitlar
    turler = sorted({r["kat"] for r in sonuc.get("gunluk", []) if r["kat"]})
    return sonuc, turler


def emk_hareketleri_hesapla(gecmis_path="emk_gecmis.parquet", bilgi_path="emk_bilgileri.parquet",
                            periods=(('gunluk', 1), ('haftalik', 7), ('aylik', 30))):
    """Emeklilik fonları için Hareketler verisi: fiyat, yatırımcı sayısı ve net para akışı.
    Kategori = TEFAS'ın fon türü; "cesit" = Gönüllü / Zorunlu (OKS) / Devlet Katkısı.
    BEFAS dışındakiler de dahildir (Devlet Katkısı fonlarının hiçbiri BEFAS'ta değil).
    Dosyalar yoksa ya da hata olursa boş döner (sayfa emeklilik seçimini gizler)."""
    bos = {key: [] for key, _ in periods}
    if not (os.path.exists(gecmis_path) and os.path.exists(bilgi_path)):
        return bos
    try:
        # Dosya başında olamaz: export modülleri de score_funds'ı import ediyor
        from export_emk_kartlari import kisa_ad as emk_kisa_ad

        g_all = pd.read_parquet(gecmis_path)
        g_all["Tarih"] = pd.to_datetime(g_all["Tarih"]).dt.normalize()
        son_gun = g_all["Tarih"].max()
        g_all = g_all[(g_all["Tarih"] >= son_gun - pd.Timedelta(days=60)) & (g_all["Fiyat"] > 0)]
        g_all = g_all.sort_values(["Fon Kodu", "Tarih"])
        bilgi = pd.read_parquet(bilgi_path).set_index("Fon Kodu")

        sonuc = bos
        for kod, g in g_all.groupby("Fon Kodu"):
            son = g.iloc[-1]
            if kod not in bilgi.index or son["Tarih"] < son_gun - pd.Timedelta(days=10):
                continue  # artık yayınlanmayan fon
            b = bilgi.loc[kod]
            for key, days in periods:
                gecmis = g[g["Tarih"] <= son["Tarih"] - pd.Timedelta(days=days)]
                if gecmis.empty:
                    continue
                ilk = gecmis.iloc[-1]
                # Yatırımcı sayısı 0 = TEFAS'ta veri yok
                kisi = (int(son["Kişi Sayısı"] - ilk["Kişi Sayısı"])
                        if son["Kişi Sayısı"] > 0 and ilk["Kişi Sayısı"] > 0 else None)
                pay0, pay1 = ilk["Tedavüldeki Pay Sayısı"], son["Tedavüldeki Pay Sayısı"]
                akis = round(float((pay1 - pay0) * son["Fiyat"]), 2) if pay0 > 0 and pay1 > 0 else None
                sonuc[key].append({
                    "kod": kod, "ad": emk_kisa_ad(b["Fon Adı"]), "kat": b["Fon Türü"], "cesit": b["Fon Çeşidi"],
                    "fiyat": round(float((son["Fiyat"] / ilk["Fiyat"] - 1) * 100), 4),
                    "kisi": kisi, "akis": akis,
                })
        return sonuc
    except Exception as e:
        traceback.print_exc()
        print(f"::warning title=Emeklilik fonu hareketleri hesaplanamadı::{str(e)[:300]}")
        return {key: [] for key, _ in periods}


def write_hareketler_page(df, mapping, acik_fon_kodlari=None, skor_gecmisi_df=None):
    import json

    emk_json = json.dumps(emk_hareketleri_hesapla(), ensure_ascii=False)

    byf_movers, byf_turleri = byf_hareketleri_hesapla()
    byf_json = json.dumps(byf_movers, ensure_ascii=False)
    byf_turleri_json = json.dumps(byf_turleri, ensure_ascii=False)

    skor_hareketleri = skor_hareketleri_hesapla(skor_gecmisi_df, mapping)
    skor_hareketleri_json = json.dumps(skor_hareketleri, ensure_ascii=False)

    periods = [('gunluk', 1, 'Günlük'), ('haftalik', 7, 'Haftalık'), ('aylik', 30, 'Aylık')]
    movers_by_key = {key: build_movers(df, mapping, days, acik_fon_kodlari) for key, days, _ in periods}
    anchor = movers_by_key['gunluk'][1]

    def to_records(movers):
        recs = []
        for _, r in movers.iterrows():
            recs.append({
                'kod': r['Fon Kodu'],
                'ad': kisalt_unvan(r['Fon Adı']),
                'kat': r['Alt Kategori'],
                'fiyat': None if pd.isna(r.get('Fiyat_Değişim_%')) else round(float(r['Fiyat_Değişim_%']), 4),
                'kisi': None if pd.isna(r.get('Kişi_Değişim')) else round(float(r['Kişi_Değişim']), 2),
                'akis': None if pd.isna(r.get('Net_Akış_TL')) else round(float(r['Net_Akış_TL']), 2),
            })
        return recs

    movers_json = {key: to_records(movers_by_key[key][0]) for key, _, _ in periods}
    all_categories = sorted(x for x in mapping['Alt Kategori'].dropna().unique())

    data_json = json.dumps(movers_json, ensure_ascii=False)
    categories_json = json.dumps(all_categories, ensure_ascii=False)

    tab_buttons = []
    panels = []
    for i, (key, days, label) in enumerate(periods):
        active_cls = "active" if i == 0 else ""
        tab_buttons.append(f'<button class="period-tab {active_cls}" onclick="showPeriod(\'{key}\')" id="tab-{key}">{label}</button>')
        panels.append(f'<div class="period-panel {active_cls}" id="panel-{key}"></div>')

    # Skor Hareketleri — ayrı bir ana sekme, içinde kendi 3/5/10 gün alt-sekmeleri var
    tab_buttons.append('<button class="period-tab" onclick="showPeriod(\'skor\')" id="tab-skor">Skor Hareketleri</button>')
    panels.append("""
<div class="period-panel" id="panel-skor">
    <div class="period-tabs" style="margin-bottom:14px;">
        <button class="period-tab skor-sub-tab" onclick="showSkorPencere('3')" id="skor-tab-3">3 Gün</button>
        <button class="period-tab skor-sub-tab active" onclick="showSkorPencere('5')" id="skor-tab-5">5 Gün</button>
        <button class="period-tab skor-sub-tab" onclick="showSkorPencere('10')" id="skor-tab-10">10 Gün</button>
    </div>
    <p style="color:var(--ink-dim); font-size:13px; margin-top:-4px;">
        Fonun kategori skorunun seçili gün sayısı içindeki değişimi. "Tutarlılık" sütunu, o günlerin kaçında skorun aynı yönde hareket ettiğini gösterir — örn. 4/5, son 5 günün 4'ünde aynı yönde ilerlediğini, gürültüden çok gerçek bir eğilim olabileceğini gösterir.
    </p>
    <div id="skor-panel-content"></div>
</div>""")

    category_options = '<option value="">Tüm Kategoriler</option>' + ''.join(
        f'<option value="{k}">{k}</option>' for k in all_categories)

    controls = f"""
<div class="tur-secim" id="tur-secim">
    <button data-tur="yat" class="aktif" onclick="turSec('yat')">Yatırım Fonları</button>
    <button data-tur="byf" onclick="turSec('byf')">Borsa Yatırım Fonları (BYF)</button>
    <button data-tur="emk" onclick="turSec('emk')">Emeklilik Fonları</button>
</div>
<div id="byf-not" style="display:none; color:var(--ink-dim); font-size:13px; margin:-6px 0 14px;">
    BYF fiyat hareketleri, TEFAS'ın da kullandığı gibi borsa fiyatından hesaplanır. TEFAS, BYF'ler için yatırımcı sayısı yayınlamadığından ve BYF'ler puanlanmadığından bu bölümler gösterilmez.
</div>
<div id="emk-not" style="display:none; color:var(--ink-dim); font-size:13px; margin:-6px 0 14px;">
    BEFAS'ta işlem görmeyen emeklilik fonları da dahildir. Para akışı tahminidir: katkı payları, devlet katkısı, çıkışlar ve fonlar arası geçişler birlikte görünür. Emeklilik fonları puanlanmadığından skor bölümü gösterilmez.
</div>
<div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:12px; margin-bottom:18px;">
    <div class="period-tabs" id="ana-period-tabs" style="margin-bottom:0;">{''.join(tab_buttons)}</div>
    <div>
        <span id="cesit-kutu" style="display:none;">
        <label for="cesitSelect" style="font-size:13px; color:var(--ink-dim); margin-right:8px;">Fon Çeşidi:</label>
        <select id="cesitSelect" onchange="onCesitChange()" style="margin-right:14px;"><option value="">Tümü</option><option>Gönüllü</option><option>Zorunlu (OKS)</option><option>Devlet Katkısı</option></select>
        </span>
        <label for="categorySelect" id="categoryLabel" style="font-size:13px; color:var(--ink-dim); margin-right:8px;">Kategori:</label>
        <select id="categorySelect" onchange="onCategoryChange()">{category_options}</select>
    </div>
</div>"""

    # JS'i düz string olarak kuruyoruz (f-string parantez kaçışından kaçınmak için),
    # sadece veri yer tutucularını yerleştiriyoruz.
    script_js = """
<script>
const YAT_DATA = __DATA__;
const BYF_DATA = __BYF_DATA__;
const BYF_TURLERI = __BYF_TURLERI__;
const EMK_DATA = __EMK_DATA__;
const SKOR_HAREKETLERI = __SKOR_DATA__;
let MOVERS_DATA = YAT_DATA;
let tur = 'yat';
let yatKategoriHtml = null;
let aktifSkorPencere = '5';

function fmtPct(v) { return (v >= 0 ? '+' : '') + v.toFixed(2) + '%'; }
function fmtNum(v) { return (v >= 0 ? '+' : '') + Math.round(v).toLocaleString('tr-TR'); }
function fmtSkor(v) { return (v >= 0 ? '+' : '') + v.toFixed(1); }
// BYF'ler BIST koduyla gösterilir; kart bağlantısı TEFAS koduyla
function fonLink(kod, bist) { return '<a href="fon-karti.html?kod=' + kod + '" target="_blank">' + (bist || kod) + '</a>'; }

const TUM_METRICS = [
    {title: 'Fiyat Hareketleri', key: 'fiyat', fmt: fmtPct, unit: 'Değişim'},
    {title: 'Yatırımcı Sayısı Hareketleri', key: 'kisi', fmt: fmtNum, unit: 'Kişi'},
    {title: 'Para Akışı Hareketleri (TL)', key: 'akis', fmt: fmtNum, unit: 'TL'},
];
let METRICS = TUM_METRICS;

function turSec(yeni) {
    if (yeni === tur) return;
    tur = yeni;
    const byf = (tur === 'byf'), emk = (tur === 'emk');
    document.querySelectorAll('#tur-secim button').forEach(b => b.classList.toggle('aktif', b.dataset.tur === tur));
    MOVERS_DATA = byf ? BYF_DATA : (emk ? EMK_DATA : YAT_DATA);
    METRICS = byf ? TUM_METRICS.filter(m => m.key !== 'kisi') : TUM_METRICS;
    document.getElementById('byf-not').style.display = byf ? '' : 'none';
    document.getElementById('emk-not').style.display = emk ? '' : 'none';
    document.getElementById('cesit-kutu').style.display = emk ? '' : 'none';
    document.getElementById('cesitSelect').value = '';
    // TEFAS'a açıklık uyarısı yalnızca yatırım fonları için geçerli
    document.getElementById('acik-fon-uyarisi').style.display = (tur === 'yat') ? '' : 'none';
    document.getElementById('tab-skor').style.display = (byf || emk) ? 'none' : '';
    const sel = document.getElementById('categorySelect');
    if (yatKategoriHtml === null) yatKategoriHtml = sel.innerHTML;
    sel.innerHTML = byf ? turSecenekleri(BYF_TURLERI) : (emk ? turSecenekleri(emkTurleri('')) : yatKategoriHtml);
    sel.value = '';
    document.getElementById('categoryLabel').textContent = (byf || emk) ? 'Fon Türü (TEFAS):' : 'Kategori:';
    try { history.replaceState(null, '', tur === 'yat' ? location.pathname : '?tur=' + tur); } catch (e) {}
    const aktif = document.querySelector('.period-panel.active');
    const key = aktif ? aktif.id.replace('panel-', '') : 'gunluk';
    showPeriod((byf || emk) && key === 'skor' ? 'gunluk' : key);
}

function turSecenekleri(turler) {
    return '<option value="">Tüm Fon Türleri</option>' + turler.map(k => '<option value="' + k + '">' + k + '</option>').join('');
}
// Seçili Fon Çeşidi'nde bulunan fon türleri
function emkTurleri(cesit) {
    const t = new Set(EMK_DATA.gunluk.filter(r => r.kat && (!cesit || r.cesit === cesit)).map(r => r.kat));
    return [...t].sort((a, b) => a.localeCompare(b, 'tr'));
}
function onCesitChange() {
    const sel = document.getElementById('categorySelect'), eski = sel.value;
    const turler = emkTurleri(document.getElementById('cesitSelect').value);
    sel.innerHTML = turSecenekleri(turler);
    sel.value = turler.includes(eski) ? eski : '';
    onCategoryChange();
}

function topBottom(data, key) {
    const valid = data.filter(r => r[key] !== null && r[key] !== undefined);
    const desc = [...valid].sort((a, b) => b[key] - a[key]);
    const asc = [...valid].sort((a, b) => a[key] - b[key]);
    return {top5: desc.slice(0, 5), bottom5: asc.slice(0, 5)};
}

function buildRows(list, key, fmt, cls) {
    return list.map(r => '<tr><td>' + fonLink(r.kod, r.bist) + '</td><td>' + r.ad + '</td>' +
        '<td><span class="score-badge ' + cls + '">' + fmt(r[key]) + '</span></td></tr>').join('');
}

function metricCardHtml(m, data) {
    const bt = topBottom(data, m.key);
    return '<div class="card kat-card"><h2>' + m.title + '</h2><div class="kat-cols">' +
        '<div><h3 class="up">▲ En Çok Artan 5</h3><table class="mini"><tr><th>Kod</th><th>Fon Adı</th><th>' + m.unit + '</th></tr>' +
        buildRows(bt.top5, m.key, m.fmt, 'good') + '</table></div>' +
        '<div><h3 class="down">▼ En Çok Azalan 5</h3><table class="mini"><tr><th>Kod</th><th>Fon Adı</th><th>' + m.unit + '</th></tr>' +
        buildRows(bt.bottom5, m.key, m.fmt, 'bad') + '</table></div></div></div>';
}

function renderPanel(periodKey) {
    const cat = document.getElementById('categorySelect').value;
    let data = MOVERS_DATA[periodKey];
    if (cat) { data = data.filter(r => r.kat === cat); }
    const cesit = document.getElementById('cesitSelect').value;
    if (tur === 'emk' && cesit) { data = data.filter(r => r.cesit === cesit); }
    document.getElementById('panel-' + periodKey).innerHTML = METRICS.map(m => metricCardHtml(m, data)).join('');
}

function skorTopBottom(data, n) {
    const desc = [...data].sort((a, b) => b.degisim - a.degisim);
    const asc = [...data].sort((a, b) => a.degisim - b.degisim);
    return {top: desc.slice(0, n), bottom: asc.slice(0, n)};
}

function skorRowsHtml(list, cls) {
    return list.map(r => '<tr><td>' + fonLink(r.kod) + '</td><td>' + r.ad + '</td><td>' + r.kat + '</td>' +
        '<td>' + r.onceki.toFixed(1) + '</td><td>' + r.simdiki.toFixed(1) + '</td>' +
        '<td><span class="score-badge ' + cls + '">' + fmtSkor(r.degisim) + '</span></td>' +
        '<td>' + r.tutarliPay + '/' + r.tutarliPayda + '</td></tr>').join('');
}

function renderSkorPanel(pencere) {
    aktifSkorPencere = pencere;
    document.querySelectorAll('.skor-sub-tab').forEach(t => t.classList.remove('active'));
    document.getElementById('skor-tab-' + pencere).classList.add('active');

    const cat = document.getElementById('categorySelect').value;
    let data = SKOR_HAREKETLERI[pencere] || [];
    if (cat) { data = data.filter(r => r.kat === cat); }

    if (!data.length) {
        document.getElementById('skor-panel-content').innerHTML =
            '<p style="color:var(--ink-dim);">Bu pencere için henüz yeterli skor geçmişi yok.</p>';
        return;
    }

    const bt = skorTopBottom(data, 25);
    const baslik = '<tr><th>Kod</th><th>Fon Adı</th><th>Kategori</th><th>Önceki Skor</th><th>Şimdiki Skor</th><th>Değişim</th><th>Tutarlılık</th></tr>';
    document.getElementById('skor-panel-content').innerHTML =
        '<div class="kat-cols">' +
        '<div><h3 class="up">▲ En Çok Yükselen 25</h3><div style="overflow-x:auto;"><table class="mini">' + baslik +
        skorRowsHtml(bt.top, 'good') + '</table></div></div>' +
        '<div><h3 class="down">▼ En Çok Düşen 25</h3><div style="overflow-x:auto;"><table class="mini">' + baslik +
        skorRowsHtml(bt.bottom, 'bad') + '</table></div></div>' +
        '</div>';
}

function showSkorPencere(pencere) {
    renderSkorPanel(pencere);
}

function showPeriod(key) {
    document.querySelectorAll('.period-panel').forEach(p => p.classList.remove('active'));
    document.querySelectorAll('#ana-period-tabs .period-tab').forEach(t => t.classList.remove('active'));
    document.getElementById('panel-' + key).classList.add('active');
    document.getElementById('tab-' + key).classList.add('active');
    if (key === 'skor') { renderSkorPanel(aktifSkorPencere); } else { renderPanel(key); }
}

function onCategoryChange() {
    document.querySelectorAll('.period-panel.active').forEach(p => {
        const key = p.id.replace('panel-', '');
        if (key === 'skor') { renderSkorPanel(aktifSkorPencere); } else { renderPanel(key); }
    });
}

renderPanel('gunluk');
// Verisi olmayan seçenek gizlenir; ikisi de yoksa seçim hiç görünmez
const VAR_OLAN = {byf: !!(BYF_DATA.gunluk || []).length, emk: !!(EMK_DATA.gunluk || []).length};
Object.keys(VAR_OLAN).forEach(t => {
    if (!VAR_OLAN[t]) document.querySelector('#tur-secim [data-tur=' + t + ']').style.display = 'none';
});
if (!VAR_OLAN.byf && !VAR_OLAN.emk) document.getElementById('tur-secim').style.display = 'none';
const ilkTur = new URLSearchParams(location.search).get('tur');
if (VAR_OLAN[ilkTur]) turSec(ilkTur);
</script>"""
    script_js = (script_js.replace("__DATA__", data_json).replace("__SKOR_DATA__", skor_hareketleri_json)
                 .replace("__BYF_DATA__", byf_json).replace("__BYF_TURLERI__", byf_turleri_json)
                 .replace("__EMK_DATA__", emk_json))

    extra_style = """
#categorySelect, #cesitSelect { max-width:100%; box-sizing:border-box; border: 1px solid var(--line); border-radius: 6px; padding: 5px 10px; font-size: 13px; background: var(--panel); color: var(--ink); }
#categorySelect option, #cesitSelect option { background: var(--panel); color: var(--ink); }
.tur-secim { display:inline-flex; border:1px solid var(--line); border-radius:10px; overflow:hidden; margin-bottom:14px; }
.tur-secim button { background:var(--panel); color:var(--ink-dim); border:none; padding:9px 18px; font-size:14px; font-weight:600; cursor:pointer; }
.tur-secim button + button { border-left:1px solid var(--line); }
.tur-secim button.aktif { background:var(--blue); color:#fff; }
"""

    body = f"""{page_header('index.html', 'Hareketler', anchor)}
{ACIK_FON_UYARISI}
{controls}
{''.join(panels)}
{script_js}"""

    with open("docs/index.html", "w", encoding="utf-8") as f:
        f.write(page_shell("FONLARCA — Hareketler", "index.html", body, extra_style))
    print("Hareketler sayfası (açılış sayfası) oluşturuldu: docs/index.html")


# ------------------------------------------------------------------
# Sayfa 4: En Son Eklenen Fonlar
# ------------------------------------------------------------------

def write_yeni_fonlar_page(df, mapping, fon_adlari=None, acik_fon_kodlari=None):
    fon_adlari = fon_adlari or {}
    anchor = df['Tarih'].max()
    cutoff = anchor - pd.Timedelta(days=30)

    first_dates = df.groupby('Fon Kodu')['Tarih'].min().reset_index()
    first_dates.columns = ['Fon Kodu', 'İlk İşlem Tarihi']
    yeni = first_dates[first_dates['İlk İşlem Tarihi'] >= cutoff].copy()
    print(f"[yeni_fonlar] Filtre öncesi (son 30 gün) fon sayısı: {len(yeni)}, "
          f"KSP içeriyor mu: {'KSP' in yeni['Fon Kodu'].values}")
    print(f"[yeni_fonlar] acik_fon_kodlari parametresi: "
          f"{'None (filtre UYGULANMAYACAK)' if acik_fon_kodlari is None else f'{len(acik_fon_kodlari)} kod (filtre uygulanacak)'}")
    # Sadece TEFAS'a açık fonları göster (getFplFonList'ten gelen liste).
    # Liste henüz toplanmadıysa (acik_fon_kodlari None) filtre uygulanmaz.
    if acik_fon_kodlari is not None:
        yeni = yeni[yeni['Fon Kodu'].isin(acik_fon_kodlari)]
    print(f"[yeni_fonlar] Filtre sonrası fon sayısı: {len(yeni)}, "
          f"KSP içeriyor mu: {'KSP' in yeni['Fon Kodu'].values}")
    yeni = yeni.merge(mapping[['Fon Kodu', 'Fon Adı', 'Alt Kategori']], on='Fon Kodu', how='left')
    # Eşleştirme dosyasında hiç olmayan fonlar için de, TEFAS'ın kendi
    # unvanından ismi doldur — sadece Alt Kategori (manuel sınıflandırma) boş kalsın.
    yeni['Fon Adı'] = yeni['Fon Adı'].fillna(yeni['Fon Kodu'].map(fon_adlari))
    yeni = yeni.sort_values('İlk İşlem Tarihi', ascending=False)

    rows = ""
    for _, r in yeni.iterrows():
        # Alt Kategori (manuel eşleştirme) boşsa, fon TEFAS'ta yeni açılmış ve
        # henüz eşleştirme dosyasına eklenmemiş demektir — o sütun boş kalır
        # (kullanıcı için "eşleştirme dosyasını güncellemen lazım" sinyali).
        ad = kisalt_unvan(r['Fon Adı']) if pd.notna(r['Fon Adı']) else ''
        kat = r['Alt Kategori'] if pd.notna(r['Alt Kategori']) else ''
        rows += (f"<tr><td>{fonlarca_link(r['Fon Kodu'])}</td><td>{ad}</td>"
                 f"<td>{kat}</td><td>{r['İlk İşlem Tarihi'].date()}</td></tr>")

    table_html = f"""<table class="mini" style="font-size:14px;">
<tr><th>Kod</th><th>Fon Adı</th><th>Alt Kategori</th><th>İlk İşlem Tarihi</th></tr>
{rows if rows else '<tr><td colspan="4" style="color:var(--ink-dim); padding:16px;">Son 30 günde yeni eklenen fon bulunamadı.</td></tr>'}
</table>"""

    body = f"""{page_header('yeni-fonlar.html', 'En Son Eklenen Fonlar', anchor)}
<div class="card">
    <h2 style="color:var(--teal-bright); margin-top:0;">Son 30 Günde TEFAS'a Açılan Fonlar <span class="kat-count">({len(yeni)} fon)</span></h2>
    {table_html}
</div>"""

    with open("docs/yeni-fonlar.html", "w", encoding="utf-8") as f:
        f.write(page_shell("FONLARCA — En Son Eklenen Fonlar", "yeni-fonlar.html", body))
    print("En Son Eklenen Fonlar sayfası oluşturuldu: docs/yeni-fonlar.html")


# ------------------------------------------------------------------
# Sayfa 5: Favorilerim (cihaz-lokali, localStorage — sunucu tarafında veri yok)
# ------------------------------------------------------------------

def write_favoriler_page(anchor, risk_free=RISK_FREE_RATE):
    body = f"""{page_header('favoriler.html', 'Favorilerim', anchor)}

<div class="card">
    <h2 style="color:var(--teal-bright); margin-top:0;">★ Favorilerim</h2>
    <div id="fav-empty" style="display:none; color:var(--ink-dim); padding:16px 0;">
        Henüz favori fon eklemediniz. Bir fon kartında ☆ butonuna basarak ekleyebilirsiniz.
    </div>
    <div id="fav-body" style="display:none;">
        <div class="mini-table-wrap" style="overflow-x:auto;">
            <table class="mini fav-table" id="fav-returns-table" style="font-size:13px;"></table>
        </div>
    </div>
</div>

<div id="fav-charts" style="display:none;">
    <div class="card">
        <div class="period-tabs" id="fav-period-tabs">
            <button class="period-tab active" data-p="Günlük">Günlük</button>
            <button class="period-tab" data-p="Haftalık">Haftalık</button>
            <button class="period-tab" data-p="Aylık">Aylık</button>
            <button class="period-tab" data-p="3 Aylık">3 Aylık</button>
            <button class="period-tab" data-p="6 Aylık">6 Aylık</button>
            <button class="period-tab" data-p="YBB">YBB</button>
            <button class="period-tab" data-p="Yıllık">Yıllık</button>
        </div>
    </div>
    <div class="card">
        <h3 style="color:var(--ink);">Nakit Giriş/Çıkış (Net TL)</h3>
        <div style="height:240px;"><canvas id="fav-cashflow-chart"></canvas></div>
    </div>
    <div class="card">
        <h3 style="color:var(--ink);">Yatırımcı Sayısı Değişimi (Adet)</h3>
        <div style="height:240px;"><canvas id="fav-investor-chart"></canvas></div>
        <div id="fav-investor-not" style="display:none; color:var(--ink-dim); font-size:12px; margin-top:6px;">
            Borsa yatırım fonları (BYF) için TEFAS yatırımcı sayısı yayınlamıyor.
        </div>
    </div>

    <div class="card">
        <h3 style="color:var(--ink); margin-top:0; font-size:20px;">🎯 Fon Dağılım Optimizasyonu</h3>
        <p style="color:var(--ink-dim); font-size:14px; margin-top:-2px;">
            Elinizdeki fonları hangi oranlarda tutarsanız, geçmiş verilere göre daha dengeli bir risk/getiri elde edebileceğinizi hesaplar.
        </p>
        <p style="color:var(--ink-dim); font-size:13px; margin-top:-8px;">
            Bu bir yatırım tavsiyesi değildir — geçmiş fiyat verisine dayalı, istatistiksel bir araçtır.
            "Mevcut" ağırlık burada eşit dağılım (1/N) varsayımıyla hesaplanır — favorilerinizde gerçek bir pay bilgisi tutulmaz.
        </p>
        <div style="display:flex; flex-wrap:wrap; gap:20px; align-items:flex-end; margin-bottom:14px;">
            <div>
                <label style="color:var(--ink-dim); font-size:13px; display:block; margin-bottom:6px;">Min. Ağırlık (%)</label>
                <input type="number" id="opt-min-agirlik" value="0" min="0" max="100" step="1"
                       style="width:90px; background:var(--panel); border:1px solid var(--line); color:var(--ink); border-radius:6px; padding:7px 9px; font-size:14px;">
            </div>
            <div>
                <label style="color:var(--ink-dim); font-size:13px; display:block; margin-bottom:6px;">Max. Ağırlık (%)</label>
                <input type="number" id="opt-max-agirlik" value="50" min="0" max="100" step="1"
                       style="width:90px; background:var(--panel); border:1px solid var(--line); color:var(--ink); border-radius:6px; padding:7px 9px; font-size:14px;">
            </div>
            <button onclick="optimizasyonCalistir()" style="background:var(--blue); color:white; border:none; border-radius:8px; padding:9px 18px; font-weight:600; cursor:pointer; font-size:14px;">Optimize Et</button>
        </div>
        <div id="opt-durum" style="color:var(--ink-dim); font-size:13px;"></div>
        <div id="opt-sonuc" style="display:none; margin-top:12px;">
            <div style="display:flex; gap:28px; margin-bottom:12px;">
                <div>
                    <div style="color:var(--ink-dim); font-size:12px;">Eşit Ağırlıkta Sharpe (yıllık)</div>
                    <div id="opt-mevcut-sharpe" style="font-size:20px; font-weight:700;">—</div>
                </div>
                <div>
                    <div style="color:var(--ink-dim); font-size:12px;">Önerilen Sharpe (yıllık)</div>
                    <div id="opt-onerilen-sharpe" style="font-size:20px; font-weight:700; color:var(--green);">—</div>
                </div>
            </div>
            <div class="mini-table-wrap" style="overflow-x:auto;">
                <table class="mini" id="opt-table" style="font-size:13px;"></table>
            </div>
        </div>
    </div>
</div>

<p style="color:var(--ink-dim); font-size:13px;">
    Bu liste sadece bu cihazda/tarayıcıda saklanır — başka bir cihazda görünmez.
</p>

<style>
.fav-table th {{ cursor: pointer; user-select: none; white-space: nowrap; }}
.fav-table th:hover {{ color: var(--teal-bright); }}
.fav-table th .sort-arrow {{ opacity: 0.5; font-size: 10px; margin-left: 3px; }}
.fav-table td.fon-adi {{ min-width: 190px; max-width: 190px; }}
.fav-table th.fon-adi {{ min-width: 190px; }}
.fav-table .fon-adi-inner {{
    font-size: 11px; line-height: 1.3;
    display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2;
    overflow: hidden;
}}
</style>

<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>
<script>
const FAV_KEY = 'fonlarca_favoriler';
const RISK_FREE_RATE_YILLIK = {risk_free:.6f};  // TLREF endeksinin son 1 yıllık getirisi (otomatik)
function getFavorites() {{
    try {{ return JSON.parse(localStorage.getItem(FAV_KEY)) || []; }}
    catch(e) {{ return []; }}
}}
function removeFavorite(kod) {{
    const favs = getFavorites().filter(f => f !== kod);
    try {{ localStorage.setItem(FAV_KEY, JSON.stringify(favs)); }} catch(e) {{}}
    loadAll();
}}

function fmtPct(v, hane) {{
    if (v == null) return '—';
    const h = hane == null ? 2 : hane;
    return (v >= 0 ? '+' : '') + v.toLocaleString('tr-TR', {{minimumFractionDigits:h, maximumFractionDigits:h}}) + '%';
}}
function fmtTL(v) {{
    if (v == null) return '—';
    const abs = Math.abs(v);
    let s;
    if (abs >= 1e9) s = (v/1e9).toLocaleString('tr-TR', {{minimumFractionDigits:1, maximumFractionDigits:1}}) + ' Mlr';
    else if (abs >= 1e6) s = (v/1e6).toLocaleString('tr-TR', {{minimumFractionDigits:1, maximumFractionDigits:1}}) + ' Mn';
    else s = v.toLocaleString('tr-TR', {{minimumFractionDigits:1, maximumFractionDigits:1}});
    return (v >= 0 ? '+' : '') + s + ' TL';
}}
function fmtTLLabel(v) {{
    if (v == null) return '—';
    const abs = Math.abs(v);
    let s;
    if (abs >= 1e9) s = (v/1e9).toLocaleString('tr-TR', {{minimumFractionDigits:1, maximumFractionDigits:1}}) + ' Mlr';
    else if (abs >= 1e6) s = (v/1e6).toLocaleString('tr-TR', {{minimumFractionDigits:1, maximumFractionDigits:1}}) + ' Mn';
    else s = v.toLocaleString('tr-TR', {{minimumFractionDigits:1, maximumFractionDigits:1}});
    return (v >= 0 ? '+' : '') + s;
}}
function fmtInt(v) {{
    if (v == null) return '—';
    return (v >= 0 ? '+' : '') + Math.round(v).toLocaleString('tr-TR');
}}

/* --- dönem hesaplamaları: günlük seri (son ~35 gün) + aylık seri --- */
function sumLastNDaily(arr, n) {{
    if (!arr || !arr.length) return null;
    const slice = arr.slice(-n).filter(v => v != null);
    if (!slice.length) return null;
    return slice.reduce((a,b) => a+b, 0);
}}
function sumMonthly(arr, aylar, n, ytd) {{
    if (!arr || !arr.length) return null;
    let idxs;
    if (ytd) {{
        const year = (aylar[aylar.length-1] || '').slice(0,4);
        idxs = aylar.map((a,i) => a.startsWith(year) ? i : -1).filter(i => i >= 0);
    }} else {{
        idxs = [];
        for (let i = Math.max(0, arr.length - n); i < arr.length; i++) idxs.push(i);
    }}
    const vals = idxs.map(i => arr[i]).filter(v => v != null);
    if (!vals.length) return null;
    return vals.reduce((a,b) => a+b, 0);
}}
function diffLastNDaily(arr, n) {{
    if (!arr) return null;
    const slice = arr.slice(-n).filter(v => v != null);
    if (slice.length < 2) return null;
    return slice[slice.length-1] - slice[0];
}}
function diffMonthly(arr, aylar, n, ytd) {{
    if (!arr || !arr.length) return null;
    let idxs;
    if (ytd) {{
        const year = (aylar[aylar.length-1] || '').slice(0,4);
        idxs = aylar.map((a,i) => a.startsWith(year) ? i : -1).filter(i => i >= 0);
        if (idxs.length) idxs = [Math.max(0, idxs[0]-1), ...idxs]; // yılbaşı öncesi bir nokta daha (başlangıç referansı)
    }} else {{
        idxs = [];
        for (let i = Math.max(0, arr.length - n - 1); i < arr.length; i++) idxs.push(i);
    }}
    const vals = idxs.map(i => arr[i]).filter(v => v != null);
    if (vals.length < 2) return null;
    return vals[vals.length-1] - vals[0];
}}

function cashflowFor(d, period) {{
    const g = (d.akislar && d.akislar.gunluk) || {{}};
    const m = d.akislar || {{}};
    if (period === 'Günlük') {{ const arr = g.net_nakit_akisi || []; return arr.length ? arr[arr.length-1] : null; }}
    if (period === 'Haftalık') return sumLastNDaily(g.net_nakit_akisi, 7);
    if (period === 'Aylık') return sumLastNDaily(g.net_nakit_akisi, 30);
    if (period === '3 Aylık') return sumMonthly(m.net_nakit_akisi, m.aylar, 3, false);
    if (period === '6 Aylık') return sumMonthly(m.net_nakit_akisi, m.aylar, 6, false);
    if (period === 'YBB') return sumMonthly(m.net_nakit_akisi, m.aylar, null, true);
    if (period === 'Yıllık') return sumMonthly(m.net_nakit_akisi, m.aylar, 12, false);
    return null;
}}
function investorChangeFor(d, period) {{
    const g = (d.akislar && d.akislar.gunluk) || {{}};
    const m = d.akislar || {{}};
    if (period === 'Günlük') return diffLastNDaily(g.yatirimci_sayisi, 2);
    if (period === 'Haftalık') return diffLastNDaily(g.yatirimci_sayisi, 7);
    if (period === 'Aylık') return diffLastNDaily(g.yatirimci_sayisi, 30);
    if (period === '3 Aylık') return diffMonthly(m.yatirimci_sayisi, m.aylar, 3, false);
    if (period === '6 Aylık') return diffMonthly(m.yatirimci_sayisi, m.aylar, 6, false);
    if (period === 'YBB') return diffMonthly(m.yatirimci_sayisi, m.aylar, null, true);
    if (period === 'Yıllık') return diffMonthly(m.yatirimci_sayisi, m.aylar, 12, false);
    return null;
}}

let fundsData = {{}};
// Görünen kod: BYF'lerde BIST kodu (dosyalar ve favori listesi TEFAS koduyla tutulur)
window.FON_ETIKET = {{}};
function etiket(kod) {{ return window.FON_ETIKET[kod] || kod; }}
let currentPeriod = 'Günlük';
let cashflowChart, investorChart;

const RETURN_COLS = [
    ['Günlük','Günlük'], ['Haftalık','Haftalık'], ['Aylık','Aylık'], ['3 Ay','3 Aylık'],
    ['6 Ay','6 Aylık'], ['Yılbaşı','YBB'], ['1 Yıl','Yıllık'],
];
let sortKey = null, sortDir = 1;

function truncate(s, n) {{
    if (!s) return '—';
    return s.length > n ? s.slice(0, n) + '…' : s;
}}

function sortedFavs(favs) {{
    if (!sortKey) return favs;
    const withData = favs.map(kod => ({{ kod, v: sortKey === 'kod' ? etiket(kod) :
        (sortKey === 'ad' ? (fundsData[kod] && fundsData[kod].fon_adi) || '' :
        (fundsData[kod] && fundsData[kod].getiriler ? fundsData[kod].getiriler[sortKey] : null)) }}));
    withData.sort((a, b) => {{
        if (a.v == null && b.v == null) return 0;
        if (a.v == null) return 1;
        if (b.v == null) return -1;
        if (typeof a.v === 'string') return sortDir * a.v.localeCompare(b.v, 'tr');
        return sortDir * (a.v - b.v);
    }});
    return withData.map(x => x.kod);
}}

function renderTable(favsRaw) {{
    const favs = sortedFavs(favsRaw);
    const arrow = (key) => sortKey === key ? '<span class="sort-arrow">' + (sortDir === 1 ? '▲' : '▼') + '</span>' : '';
    let thead = '<tr>' +
        '<th onclick="setSort(\\'kod\\')">Kod' + arrow('kod') + '</th>' +
        '<th class="fon-adi" onclick="setSort(\\'ad\\')">Fon Adı' + arrow('ad') + '</th>' +
        RETURN_COLS.map(c => '<th onclick="setSort(\\'' + c[0] + '\\')">' + c[1] + arrow(c[0]) + '</th>').join('') +
        '<th></th></tr>';
    let rows = favs.map(kod => {{
        const d = fundsData[kod];
        if (!d) return '<tr><td>' + kod + '</td><td colspan="' + (RETURN_COLS.length+2) + '" style="color:var(--ink-dim);">Veri yüklenemedi</td></tr>';
        const getiriler = d.getiriler || {{}};
        const tds = RETURN_COLS.map(c => {{
            const v = getiriler[c[0]];
            if (v == null) return '<td>—</td>';
            const cls = v >= 0 ? 'good' : 'bad';
            return '<td><span class="score-badge ' + cls + '">' + fmtPct(v, c[0] === 'Günlük' ? 4 : 2) + '</span></td>';
        }}).join('');
        return '<tr>' +
            '<td><a href="fon-karti.html?kod=' + kod + '">' + etiket(kod) + '</a>' +
                (d.tur === 'BYF' ? '<div style="color:var(--ink-dim);font-size:11px;">BYF · TEFAS: ' + kod + '</div>' : '') +
                (d.tur === 'EMK' ? '<div style="color:var(--ink-dim);font-size:11px;">BES · ' + (d.fon_cesidi || '') + '</div>' : '') + '</td>' +
            '<td class="fon-adi"><div class="fon-adi-inner" title="' + (d.fon_adi || '') + '">' + (d.kisa_ad || truncate(d.fon_adi, 40)) + '</div></td>' + tds +
            '<td><button onclick="removeFavorite(\\'' + kod + '\\')" style="background:transparent;border:1px solid var(--line);color:var(--red);border-radius:6px;padding:3px 10px;cursor:pointer;">Kaldır</button></td>' +
            '</tr>';
    }}).join('');
    document.getElementById('fav-returns-table').innerHTML = thead + rows;
}}
function setSort(key) {{
    if (sortKey === key) sortDir *= -1; else {{ sortKey = key; sortDir = 1; }}
    renderTable(getFavorites());
}}

function valueLabelPlugin(fmt) {{
    return {{
        id: 'valueLabel' + Math.random().toString(36).slice(2),
        afterDatasetsDraw(chart) {{
            const {{ ctx }} = chart;
            chart.data.datasets.forEach((ds, dsIndex) => {{
                const meta = chart.getDatasetMeta(dsIndex);
                meta.data.forEach((bar, i) => {{
                    const v = ds.data[i];
                    if (v == null) return;
                    ctx.save();
                    ctx.fillStyle = '#c9cdd6';
                    ctx.font = '600 10px -apple-system,Segoe UI,Arial,sans-serif';
                    ctx.textAlign = 'center';
                    ctx.textBaseline = v >= 0 ? 'bottom' : 'top';
                    ctx.fillText(fmt(v), bar.x, bar.y + (v >= 0 ? -4 : 4));
                    ctx.restore();
                }});
            }});
        }}
    }};
}}
function makeChart(canvasId, tooltipFmt, labelFmt) {{
    return new Chart(document.getElementById(canvasId), {{
        type: 'bar',
        data: {{ labels: [], datasets: [{{ data: [], backgroundColor: [] }}] }},
        options: {{
            maintainAspectRatio: false,
            layout: {{ padding: {{ top: 16, bottom: 16 }} }},
            plugins: {{ legend: {{ display: false }}, tooltip: {{ callbacks: {{ label: c => tooltipFmt(c.raw) }} }} }},
            scales: {{ x: {{ ticks: {{ color: '#9aa0ac', font: {{ size: 11 }} }}, grid: {{ display: false }} }},
                       y: {{ display: false, grid: {{ display: false }} }} }}
        }},
        plugins: [valueLabelPlugin(labelFmt)]
    }});
}}

function updateCharts(favs) {{
    const cfVals = favs.map(kod => fundsData[kod] ? cashflowFor(fundsData[kod], currentPeriod) : null);
    const ivVals = favs.map(kod => fundsData[kod] ? investorChangeFor(fundsData[kod], currentPeriod) : null);
    const posColor = 'rgba(76,187,109,0.75)', negColor = 'rgba(224,90,90,0.75)';

    cashflowChart.data.labels = favs.map(etiket);
    cashflowChart.data.datasets[0].data = cfVals;
    cashflowChart.data.datasets[0].backgroundColor = cfVals.map(v => v == null ? '#3a3d48' : (v >= 0 ? posColor : negColor));
    cashflowChart.update();

    investorChart.data.labels = favs.map(etiket);
    investorChart.data.datasets[0].data = ivVals;
    investorChart.data.datasets[0].backgroundColor = ivVals.map(v => v == null ? '#3a3d48' : (v >= 0 ? posColor : negColor));
    investorChart.update();
}}

function loadAll() {{
    const favs = getFavorites();
    if (!favs.length) {{
        document.getElementById('fav-empty').style.display = 'block';
        document.getElementById('fav-body').style.display = 'none';
        document.getElementById('fav-charts').style.display = 'none';
        return;
    }}
    document.getElementById('fav-empty').style.display = 'none';
    document.getElementById('fav-body').style.display = 'block';
    document.getElementById('fav-charts').style.display = 'block';

    Promise.all(favs.map(kod =>
        fetch('data/fon-kartlari/' + kod + '.json').then(r => r.ok ? r.json() : null).catch(() => null)
    )).then(results => {{
        fundsData = {{}};
        favs.forEach((kod, i) => {{
            fundsData[kod] = results[i];
            const d = results[i];
            window.FON_ETIKET[kod] = (d && d.tur === 'BYF' && d.bist_kodu) ? d.bist_kodu : kod;
        }});
        document.getElementById('fav-investor-not').style.display =
            favs.some(k => fundsData[k] && fundsData[k].tur === 'BYF') ? 'block' : 'none';
        renderTable(favs);
        if (!cashflowChart) {{
            cashflowChart = makeChart('fav-cashflow-chart', fmtTL, fmtTLLabel);
            investorChart = makeChart('fav-investor-chart', fmtInt, fmtInt);
        }}
        updateCharts(favs);
    }});
}}

{SHARPE_OPT_JS}

function optimizasyonCalistir() {{
    const kodlar = getFavorites();
    const n = kodlar.length;
    const esitAgirliklar = {{}};
    kodlar.forEach(k => {{ esitAgirliklar[k] = n > 0 ? 1 / n : 0; }});

    sharpeOptimizasyonuCalistir(kodlar, esitAgirliklar, 'opt-min-agirlik', 'opt-max-agirlik', {{
        durum: 'opt-durum', sonuc: 'opt-sonuc',
        mevcutSharpe: 'opt-mevcut-sharpe', onerilenSharpe: 'opt-onerilen-sharpe', tablo: 'opt-table',
        mevcutEtiket: 'Eşit Ağırlık',
    }});
}}

document.getElementById('fav-period-tabs').querySelectorAll('.period-tab').forEach(btn => {{
    btn.addEventListener('click', () => {{
        document.querySelectorAll('#fav-period-tabs .period-tab').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        currentPeriod = btn.dataset.p;
        updateCharts(getFavorites());
    }});
}});

loadAll();
</script>"""

    with open("docs/favoriler.html", "w", encoding="utf-8") as f:
        f.write(page_shell("FONLARCA — Favorilerim", "favoriler.html", body))
    print("Favorilerim sayfası oluşturuldu: docs/favoriler.html")


# ------------------------------------------------------------------
# Sayfa 6: Portföyüm (cihaz-lokali, localStorage — sunucu tarafında veri yok)
# ------------------------------------------------------------------

def write_portfoyum_page(anchor, risk_free=RISK_FREE_RATE):
    body = f"""{page_header('portfoyum.html', 'Portföyüm', anchor)}

<div class="card">
    <h2 style="color:var(--teal-bright); margin-top:0;">💼 Portföyüm</h2>
    <div class="fund-search-wrap" style="max-width:420px; margin-left:0;">
        <input type="text" id="pf-add-input" list="pf-add-list" placeholder="🔍 Fon ekle (kod veya isim)…" autocomplete="off">
        <datalist id="pf-add-list"></datalist>
    </div>
    <div id="pf-empty" style="display:none; color:var(--ink-dim); padding:16px 0;">
        Portföyünüz boş. Yukarıdan bir fon arayıp ekleyebilirsiniz.
    </div>
    <div id="pf-body" style="display:none;">
        <div class="mini-table-wrap" style="overflow-x:auto; margin-top:14px;">
            <table class="mini pf-table" id="pf-table" style="font-size:13px;"></table>
        </div>
    </div>
</div>

<div id="pf-summary-wrap" style="display:none;">
    <div class="card">
        <div class="period-tabs" id="pf-currency-tabs">
            <button class="period-tab active" data-c="TL">TL</button>
            <button class="period-tab" data-c="USD">USD</button>
            <button class="period-tab" data-c="EUR">EUR</button>
        </div>
        <div style="display:flex; flex-wrap:wrap; gap:28px; align-items:center;">
            <div>
                <div style="color:var(--ink-dim); font-size:13px;">Portföyün Güncel Değeri</div>
                <div id="pf-total-value" style="font-size:26px; font-weight:700;">—</div>
            </div>
            <div>
                <div style="color:var(--ink-dim); font-size:13px;">Bir Önceki Güne Göre Değişim</div>
                <div id="pf-daily-change" style="font-size:20px; font-weight:700;">—</div>
            </div>
            <div>
                <div style="color:var(--ink-dim); font-size:13px;">Bir Önceki Güne Göre Değişim (%)</div>
                <div id="pf-daily-change-pct" style="font-size:20px; font-weight:700;">—</div>
            </div>
            <div id="pf-mood" style="font-size:40px;">—</div>
        </div>
    </div>

    <div class="card">
        <h3 style="color:var(--ink); margin-top:0;">Fon Bazında Günlük Kazanç/Kayıp</h3>
        <div style="height:300px;"><canvas id="pf-daily-pnl-chart"></canvas></div>
    </div>

    <div class="kat-cols">
        <div class="card">
            <h3 style="color:var(--ink); margin-top:0;">Portföyün Son Tarihli Varlık Dağılımı</h3>
            <div style="height:400px;"><canvas id="pf-alloc-chart"></canvas></div>
        </div>
        <div class="card">
            <h3 style="color:var(--ink); margin-top:0;">Portföyün Son Tarihli Risk Derecesi</h3>
            <div id="pf-risk-gauge" style="text-align:center; padding-top:10px;"></div>
        </div>
    </div>

    <div class="card">
        <h3 style="color:var(--ink); margin-top:0; font-size:20px;">🎯 Fon Dağılım Optimizasyonu</h3>
        <p style="color:var(--ink-dim); font-size:14px; margin-top:-2px;">
            Elinizdeki fonları hangi oranlarda tutarsanız, geçmiş verilere göre daha dengeli bir risk/getiri elde edebileceğinizi hesaplar.
        </p>
        <p style="color:var(--ink-dim); font-size:13px; margin-top:-8px;">
            Bu bir yatırım tavsiyesi değildir — geçmiş fiyat verisine dayalı, istatistiksel bir araçtır.
            Geçmiş performans ve fonlar arası ilişkiler gelecekte aynı kalmayabilir.
        </p>
        <div style="display:flex; flex-wrap:wrap; gap:20px; align-items:flex-end; margin-bottom:14px;">
            <div>
                <label style="color:var(--ink-dim); font-size:13px; display:block; margin-bottom:6px;">Min. Ağırlık (%)</label>
                <input type="number" id="opt-min-agirlik" value="0" min="0" max="100" step="1"
                       style="width:90px; background:var(--panel); border:1px solid var(--line); color:var(--ink); border-radius:6px; padding:7px 9px; font-size:14px;">
            </div>
            <div>
                <label style="color:var(--ink-dim); font-size:13px; display:block; margin-bottom:6px;">Max. Ağırlık (%)</label>
                <input type="number" id="opt-max-agirlik" value="50" min="0" max="100" step="1"
                       style="width:90px; background:var(--panel); border:1px solid var(--line); color:var(--ink); border-radius:6px; padding:7px 9px; font-size:14px;">
            </div>
            <button onclick="optimizasyonCalistir()" style="background:var(--blue); color:white; border:none; border-radius:8px; padding:9px 18px; font-weight:600; cursor:pointer; font-size:14px;">Optimize Et</button>
        </div>
        <div id="opt-durum" style="color:var(--ink-dim); font-size:13px;"></div>
        <div id="opt-sonuc" style="display:none; margin-top:12px;">
            <div style="display:flex; gap:28px; margin-bottom:12px;">
                <div>
                    <div style="color:var(--ink-dim); font-size:12px;">Mevcut Sharpe (yıllık)</div>
                    <div id="opt-mevcut-sharpe" style="font-size:20px; font-weight:700;">—</div>
                </div>
                <div>
                    <div style="color:var(--ink-dim); font-size:12px;">Önerilen Sharpe (yıllık)</div>
                    <div id="opt-onerilen-sharpe" style="font-size:20px; font-weight:700; color:var(--green);">—</div>
                </div>
            </div>
            <div class="mini-table-wrap" style="overflow-x:auto;">
                <table class="mini" id="opt-table" style="font-size:13px;"></table>
            </div>
        </div>
    </div>
</div>

<p style="color:var(--ink-dim); font-size:13px;">
    Bu portföy sadece bu cihazda/tarayıcıda saklanır — başka bir cihazda görünmez.
    Fon Fiyatı, Risk Değeri ve Varlık Dağılımı bilgileri günlük olarak güncellenir; siz sadece Fon Pay Adedi'ni giriyorsunuz.
</p>

<style>
.pf-table td.fon-adi {{ min-width: 170px; max-width: 170px; }}
.pf-table .fon-adi-inner {{
    font-size: 11px; line-height: 1.3;
    display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow: hidden;
}}
.pf-pay-input {{
    width: 90px; background: var(--panel); border: 1px solid var(--line); color: var(--ink);
    border-radius: 6px; padding: 4px 6px; font-size: 13px;
}}
</style>

<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>
<script>
const PORTFOY_KEY = 'fonlarca_portfoy';
const RISK_FREE_RATE_YILLIK = {risk_free:.6f};  // TLREF endeksinin son 1 yıllık getirisi (otomatik)
function getPortfoy() {{
    try {{ return JSON.parse(localStorage.getItem(PORTFOY_KEY)) || {{}}; }}
    catch(e) {{ return {{}}; }}
}}
function setPortfoy(p) {{
    try {{ localStorage.setItem(PORTFOY_KEY, JSON.stringify(p)); }} catch(e) {{}}
}}
function removeFund(kod) {{
    const p = getPortfoy();
    delete p[kod];
    setPortfoy(p);
    render();
}}
function setPay(kod, val) {{
    const p = getPortfoy();
    const n = parseFloat(val.replace(',', '.'));
    p[kod] = isNaN(n) ? 0 : n;
    setPortfoy(p);
    recalcAndRender();
}}

let fundsData = {{}};
let benchmarks = {{}};
let currency = 'TL';

function fmtNum(v, decimals) {{
    if (v == null || isNaN(v)) return '—';
    return v.toLocaleString('tr-TR', {{minimumFractionDigits: decimals, maximumFractionDigits: decimals}});
}}
function fmtMoney(v) {{
    if (v == null || isNaN(v)) return '—';
    const sym = currency === 'TL' ? ' TL' : (currency === 'USD' ? ' $' : ' €');
    return fmtNum(v, 0) + sym;
}}

// Seçili para birimi bugün için 1 birim = kaç TL (TL seçiliyse 1)
function fxRateFor(dateStr) {{
    if (currency === 'TL') return 1;
    const series = benchmarks[currency];
    if (!series || !series.length) return null;
    // dateStr'a en yakın (o veya önceki) noktayı bul
    let rate = null;
    for (const p of series) {{
        if (p.time <= dateStr) rate = p.value; else break;
    }}
    return rate || (series.length ? series[series.length - 1].value : null);
}}

function truncate(s, n) {{
    if (!s) return '—';
    return s.length > n ? s.slice(0, n) + '…' : s;
}}
function gunlukDegisimHucre(v) {{
    if (v == null) return '—';
    const cls = v >= 0 ? 'good' : 'bad';
    const txt = (v >= 0 ? '+' : '') + v.toLocaleString('tr-TR', {{minimumFractionDigits:4, maximumFractionDigits:4}}) + '%';
    return '<span class="score-badge ' + cls + '">' + txt + '</span>';
}}

function renderTable(portfoy) {{
    const kodlar = Object.keys(portfoy);
    let toplamTL = 0;
    kodlar.forEach(k => {{
        const d = fundsData[k];
        if (!d) return;
        const fiyat = d._sonFiyat;
        if (fiyat != null) toplamTL += fiyat * (portfoy[k] || 0);
    }});

    let thead = '<tr><th>Kod</th><th>Fon Adı</th><th>Fon Fiyatı</th><th>Günlük Değişim (%)</th><th>Risk Değeri</th>' +
        '<th>Fon Pay Adedi</th><th>Toplam Değer (TL)</th><th>Portföy İçindeki Ağırlığı (%)</th><th></th></tr>';
    let rows = kodlar.map(kod => {{
        const d = fundsData[kod];
        if (!d) return '<tr><td>' + kod + '</td><td colspan="7" style="color:var(--ink-dim);">Veri yüklenemedi</td></tr>';
        const pay = portfoy[kod] || 0;
        const fiyat = d._sonFiyat;
        const deger = fiyat != null ? fiyat * pay : null;
        const agirlik = (deger != null && toplamTL > 0) ? (deger / toplamTL * 100) : null;
        return '<tr>' +
            '<td><a href="fon-karti.html?kod=' + kod + '">' + kod + '</a></td>' +
            '<td class="fon-adi"><div class="fon-adi-inner">' + truncate(d.fon_adi, 40) + '</div></td>' +
            '<td>' + (fiyat != null ? fiyat.toLocaleString('tr-TR', {{minimumFractionDigits:4, maximumFractionDigits:4}}) : '—') + '</td>' +
            '<td>' + gunlukDegisimHucre(d.getiriler && d.getiriler['Günlük']) + '</td>' +
            '<td>' + (d.risk_degeri != null ? Math.round(d.risk_degeri) + '/7' : '—') + '</td>' +
            '<td><input class="pf-pay-input" type="text" value="' + (pay || '') + '" placeholder="0" onchange="setPay(\\'' + kod + '\\', this.value)"></td>' +
            '<td>' + (deger != null ? fmtNum(deger, 2) : '—') + '</td>' +
            '<td>' + (agirlik != null ? fmtNum(agirlik, 2) + '%' : '—') + '</td>' +
            '<td><button onclick="removeFund(\\'' + kod + '\\')" style="background:transparent;border:1px solid var(--line);color:var(--red);border-radius:6px;padding:3px 10px;cursor:pointer;">Kaldır</button></td>' +
            '</tr>';
    }}).join('');
    document.getElementById('pf-table').innerHTML = thead + rows;
}}

function weightedAllocation(portfoy) {{
    const kodlar = Object.keys(portfoy);
    let toplamTL = 0;
    const agirliklar = {{}};
    kodlar.forEach(k => {{
        const d = fundsData[k];
        if (!d || d._sonFiyat == null) return;
        const deger = d._sonFiyat * (portfoy[k] || 0);
        agirliklar[k] = deger;
        toplamTL += deger;
    }});
    if (toplamTL <= 0) return {{}};
    const sonuc = {{}};
    kodlar.forEach(k => {{
        const d = fundsData[k];
        const w = (agirliklar[k] || 0) / toplamTL;
        const dagilim = (d && d.varlik_dagilimi && d.varlik_dagilimi.son_tarihli) || {{}};
        Object.keys(dagilim).forEach(kat => {{
            sonuc[kat] = (sonuc[kat] || 0) + dagilim[kat] * w;
        }});
    }});
    return sonuc;
}}

function weightedRisk(portfoy) {{
    const kodlar = Object.keys(portfoy);
    let toplamTL = 0, toplamRiskAgirlikli = 0;
    kodlar.forEach(k => {{
        const d = fundsData[k];
        if (!d || d._sonFiyat == null || d.risk_degeri == null) return;
        const deger = d._sonFiyat * (portfoy[k] || 0);
        toplamTL += deger;
        toplamRiskAgirlikli += deger * d.risk_degeri;
    }});
    if (toplamTL <= 0) return null;
    return toplamRiskAgirlikli / toplamTL;
}}

{SHARPE_OPT_JS}

function optimizasyonCalistir() {{
    const portfoy = getPortfoy();
    const kodlar = Object.keys(portfoy);
    const toplamTL = {{}};
    let genelToplam = 0;
    kodlar.forEach(k => {{
        const d = fundsData[k];
        if (!d || d._sonFiyat == null) return;
        const deger = d._sonFiyat * (portfoy[k] || 0);
        toplamTL[k] = deger;
        genelToplam += deger;
    }});
    const mevcutAgirliklar = {{}};
    kodlar.forEach(k => {{ mevcutAgirliklar[k] = genelToplam > 0 ? (toplamTL[k] || 0) / genelToplam : 0; }});

    sharpeOptimizasyonuCalistir(kodlar, mevcutAgirliklar, 'opt-min-agirlik', 'opt-max-agirlik', {{
        durum: 'opt-durum', sonuc: 'opt-sonuc',
        mevcutSharpe: 'opt-mevcut-sharpe', onerilenSharpe: 'opt-onerilen-sharpe', tablo: 'opt-table',
    }});
}}

function fonBazindaGunlukPnl(portfoy) {{
    const kodlar = Object.keys(portfoy);
    const sonuc = [];
    kodlar.forEach(k => {{
        const d = fundsData[k];
        if (!d || d._sonFiyat == null || d._oncekiFiyat == null) return;
        const pay = portfoy[k] || 0;
        const pnlTL = (d._sonFiyat - d._oncekiFiyat) * pay;
        sonuc.push({{ kod: k, pnlTL }});
    }});
    // Z-A: en yüksek kazançtan en düşük/en çok kayba doğru
    sonuc.sort((a, b) => b.pnlTL - a.pnlTL);
    return sonuc;
}}

let dailyPnlChart = null;

function renderDailyPnlChart(portfoy) {{
    const veriler = fonBazindaGunlukPnl(portfoy);
    const bugunTarihi = Object.values(fundsData).find(d => d && d._sonTarih)?._sonTarih;
    const fx = fxRateFor(bugunTarihi || '9999-99-99');
    const labels = veriler.map(v => v.kod);
    const data = veriler.map(v => (fx && currency !== 'TL') ? v.pnlTL / fx : v.pnlTL);
    const posColor = 'rgba(76,187,109,0.75)', negColor = 'rgba(224,90,90,0.75)';
    if (dailyPnlChart) {{ dailyPnlChart.destroy(); }}
    dailyPnlChart = new Chart(document.getElementById('pf-daily-pnl-chart'), {{
        type: 'bar',
        data: {{ labels, datasets: [{{ data, backgroundColor: data.map(v => v >= 0 ? posColor : negColor) }}] }},
        options: {{
            maintainAspectRatio: false,
            layout: {{ padding: {{ top: 16, bottom: 16 }} }},
            plugins: {{
                legend: {{ display: false }},
                tooltip: {{ callbacks: {{ label: c => fmtMoney(c.raw) }} }}
            }},
            scales: {{
                x: {{ ticks: {{ color: '#9aa0ac', font: {{ size: 11 }} }}, grid: {{ display: false }} }},
                y: {{ display: false, grid: {{ display: false }} }}
            }}
        }},
        plugins: [{{
            id: 'pfDailyPnlLabels',
            afterDatasetsDraw(chart) {{
                const {{ ctx }} = chart;
                const meta = chart.getDatasetMeta(0);
                meta.data.forEach((bar, i) => {{
                    ctx.save();
                    ctx.fillStyle = '#c9cdd6';
                    ctx.font = '600 10px -apple-system,Segoe UI,Arial,sans-serif';
                    ctx.textAlign = 'center';
                    ctx.textBaseline = data[i] >= 0 ? 'bottom' : 'top';
                    ctx.fillText(fmtMoney(data[i]), bar.x, bar.y + (data[i] >= 0 ? -4 : 4));
                    ctx.restore();
                }});
            }}
        }}]
    }});
}}

let allocChart = null;

function renderAllocChart(dagilim) {{
    const entries = Object.entries(dagilim).sort((a, b) => b[1] - a[1]).filter(e => e[1] > 0);
    const labels = entries.map(e => e[0]);
    const data = entries.map(e => Math.round(e[1] * 100) / 100);
    const colors = ['#4a90d9','#e0b23f','#4cbb6d','#a06fd0','#e07a5f','#4cbbb0','#d94a6f','#8ea04a','#d97a4a','#6f8ed0'];
    if (allocChart) {{ allocChart.destroy(); }}
    allocChart = new Chart(document.getElementById('pf-alloc-chart'), {{
        type: 'bar',
        data: {{ labels, datasets: [{{ data, backgroundColor: labels.map((_, i) => colors[i % colors.length]) }}] }},
        options: {{
            indexAxis: 'y',
            maintainAspectRatio: false,
            plugins: {{ legend: {{ display: false }}, tooltip: {{ callbacks: {{ label: c => '%' + fmtNum(c.raw, 2) }} }} }},
            scales: {{
                x: {{ display: false, grid: {{ display: false }} }},
                y: {{ ticks: {{ color: '#c9cdd6', font: {{ size: 11 }} }}, grid: {{ display: false }} }}
            }}
        }},
        plugins: [{{
            id: 'pfAllocLabels',
            afterDatasetsDraw(chart) {{
                const {{ ctx }} = chart;
                const meta = chart.getDatasetMeta(0);
                meta.data.forEach((bar, i) => {{
                    ctx.save();
                    ctx.fillStyle = '#c9cdd6';
                    ctx.font = '600 11px -apple-system,Segoe UI,Arial,sans-serif';
                    ctx.textAlign = 'left';
                    ctx.textBaseline = 'middle';
                    ctx.fillText('%' + fmtNum(data[i], 2), bar.x + 6, bar.y);
                    ctx.restore();
                }});
            }}
        }}]
    }});
}}

function renderRiskGauge(risk) {{
    const box = document.getElementById('pf-risk-gauge');
    if (risk == null) {{ box.innerHTML = '<p style="color:var(--ink-dim);">Veri yok</p>'; return; }}
    const rounded = Math.round(risk);
    const label = rounded <= 2 ? 'Düşük Riskli' : (rounded <= 5 ? 'Orta Riskli' : 'Yüksek Riskli');
    const color = rounded <= 2 ? 'var(--green)' : (rounded <= 5 ? '#e0b23f' : 'var(--red)');
    // Yarım daire gösterge: 1..7 değeri -180..0 derece arasına eşlenir
    const angle = -180 + ((rounded - 1) / 6) * 180;
    const rad = angle * Math.PI / 180;
    const cx = 110, cy = 100, r = 80;
    const nx = cx + r * 0.85 * Math.cos(rad), ny = cy + r * 0.85 * Math.sin(rad);
    box.innerHTML = `
        <svg viewBox="0 0 220 130" style="max-width:260px;">
            <path d="M 30 100 A 80 80 0 0 1 71 27" stroke="#4cbb6d" stroke-width="16" fill="none" />
            <path d="M 71 27 A 80 80 0 0 1 149 27" stroke="#e0b23f" stroke-width="16" fill="none" />
            <path d="M 149 27 A 80 80 0 0 1 190 100" stroke="#e05a5a" stroke-width="16" fill="none" />
            <line x1="${{cx}}" y1="${{cy}}" x2="${{nx}}" y2="${{ny}}" stroke="#c9cdd6" stroke-width="4" />
            <circle cx="${{cx}}" cy="${{cy}}" r="7" fill="#c9cdd6" />
        </svg>
        <div style="font-size:34px; font-weight:700; color:var(--ink); margin-top:-6px;">${{rounded}}/7</div>
        <div style="font-size:22px; font-weight:600; color:${{color}};">${{label}}</div>
    `;
}}

function recalcAndRender() {{
    const portfoy = getPortfoy();
    const kodlar = Object.keys(portfoy);
    if (!kodlar.length) {{
        document.getElementById('pf-empty').style.display = 'block';
        document.getElementById('pf-body').style.display = 'none';
        document.getElementById('pf-summary-wrap').style.display = 'none';
        if (window.fonOzetYayinla) window.fonOzetYayinla(0, 0);
        return;
    }}
    document.getElementById('pf-empty').style.display = 'none';
    document.getElementById('pf-body').style.display = 'block';
    document.getElementById('pf-summary-wrap').style.display = 'block';

    renderTable(portfoy);

    // Bugünkü ve dünkü toplam TL değeri (pay sabit varsayımıyla)
    let toplamBugunTL = 0, toplamDunTL = 0;
    const dovizKirilim = {{ USD: {{ bugun: 0, dun: 0 }}, EUR: {{ bugun: 0, dun: 0 }} }};
    // Döviz fonu: unvanda DÖVİZ geçiyorsa; avro/euro yazıyorsa EUR, aksi halde USD. (Fon fiyatı TEFAS'ta hep TL'dir.)
    const fonParaBirimi = ad => {{
        const t = String(ad || '').toLocaleUpperCase('tr').split(/[^A-ZÇĞİÖŞÜ0-9]+/);
        const var_ = x => t.indexOf(x) >= 0;
        if (var_('STERLİN') || var_('POUND') || var_('GBP')) return 'TL';   // sterlin kuru henüz yok, TL'de kalır
        if (var_('AVRO') || var_('EURO') || var_('EUR')) return 'EUR';
        if (var_('USD') || var_('DOLAR') || var_('DOLARI') || var_('DÖVİZ') || var_('DOVIZ')) return 'USD';
        return 'TL';
    }};
    kodlar.forEach(k => {{
        const d = fundsData[k];
        if (!d) return;
        const pay = portfoy[k] || 0;
        const pb = fonParaBirimi(d.fon_adi);
        if (d._sonFiyat != null) {{ toplamBugunTL += d._sonFiyat * pay; if (pb !== 'TL') dovizKirilim[pb].bugun += d._sonFiyat * pay; }}
        if (d._oncekiFiyat != null) {{ toplamDunTL += d._oncekiFiyat * pay; if (pb !== 'TL') dovizKirilim[pb].dun += d._oncekiFiyat * pay; }}
    }});

    const bugunTarihi = Object.values(fundsData)[0] ? Object.values(fundsData).find(d => d && d._sonTarih)?._sonTarih : null;
    const fx = fxRateFor(bugunTarihi || '9999-99-99');
    const gosterilenToplam = (fx && currency !== 'TL') ? toplamBugunTL / fx : toplamBugunTL;
    document.getElementById('pf-total-value').textContent = fmtMoney(gosterilenToplam);

    if (toplamDunTL > 0) {{
        const degisimTL = toplamBugunTL - toplamDunTL;
        const degisimPct = (degisimTL / toplamDunTL) * 100;
        const gosterilenDegisim = (fx && currency !== 'TL') ? degisimTL / fx : degisimTL;
        document.getElementById('pf-daily-change').textContent = (degisimTL >= 0 ? '+' : '') + fmtMoney(gosterilenDegisim);
        document.getElementById('pf-daily-change').style.color = degisimTL >= 0 ? 'var(--green)' : 'var(--red)';
        document.getElementById('pf-daily-change-pct').textContent = (degisimPct >= 0 ? '+' : '') + fmtNum(degisimPct, 4) + '%';
        document.getElementById('pf-daily-change-pct').style.color = degisimPct >= 0 ? 'var(--green)' : 'var(--red)';

        let mood = '😞';
        if (degisimPct >= 0.5) mood = '🏆';
        else if (degisimPct >= 0.25) mood = '🎉';
        else if (degisimPct >= 0) mood = '😊';
        document.getElementById('pf-mood').textContent = mood;
    }} else {{
        document.getElementById('pf-daily-change').textContent = '—';
        document.getElementById('pf-daily-change-pct').textContent = '—';
        document.getElementById('pf-mood').textContent = '—';
    }}

    renderAllocChart(weightedAllocation(portfoy));
    renderRiskGauge(weightedRisk(portfoy));
    renderDailyPnlChart(portfoy);
    if (window.fonOzetYayinla) window.fonOzetYayinla(toplamBugunTL, toplamDunTL, dovizKirilim);
}}

function render() {{
    const portfoy = getPortfoy();
    const kodlar = Object.keys(portfoy);
    if (!kodlar.length) {{ recalcAndRender(); return; }}
    Promise.all(kodlar.map(kod =>
        fetch('data/fon-kartlari/' + kod + '.json').then(r => r.ok ? r.json() : null).catch(() => null)
    )).then(results => {{
        fundsData = {{}};
        kodlar.forEach((kod, i) => {{
            const d = results[i];
            if (!d) return;
            const seri = d.fiyat_grafigi || [];
            d._sonFiyat = seri.length ? seri[seri.length - 1].value : null;
            d._oncekiFiyat = seri.length > 1 ? seri[seri.length - 2].value : null;
            d._sonTarih = seri.length ? seri[seri.length - 1].time : null;
            fundsData[kod] = d;
        }});
        recalcAndRender();
    }});
}}

// Emeklilik fonları portföye eklenmez (favorilere eklenebilir)
const emkKodlari = fetch('data/fon-kartlari/_emk_index.json').then(r => r.ok ? r.json() : [])
    .then(l => new Set(l.map(f => f.kod))).catch(() => new Set());

document.getElementById('pf-add-input').addEventListener('change', async function() {{
    const val = this.value.trim();
    if (!val) return;
    const kod = val.split(' — ')[0].trim().toUpperCase();
    if ((await emkKodlari).has(kod)) {{
        alert('Emeklilik fonları portföye eklenemez: ' + kod + '\\nBu fonu kartındaki ☆ ile favorilerinize ekleyebilirsiniz.');
        this.value = '';
        return;
    }}
    const portfoy = getPortfoy();
    if (portfoy[kod] !== undefined) {{
        alert('Bu fon zaten portföyünüzde bulunuyor: ' + kod);
        this.value = '';
        return;
    }}
    portfoy[kod] = 0;
    setPortfoy(portfoy);
    this.value = '';
    render();
}});

document.getElementById('pf-currency-tabs').querySelectorAll('.period-tab').forEach(btn => {{
    btn.addEventListener('click', () => {{
        document.querySelectorAll('#pf-currency-tabs .period-tab').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        currency = btn.dataset.c;
        recalcAndRender();
    }});
}});

fetch('data/fon-kartlari/_benchmarks.json').then(r => r.ok ? r.json() : {{}}).then(b => {{ benchmarks = b || {{}}; render(); }}).catch(() => {{ render(); }});
fetch('data/fon-kartlari/_index.json').then(r => r.ok ? r.json() : []).then(index => {{
    const list = document.getElementById('pf-add-list');
    list.innerHTML = index.map(f => '<option value="' + f.kod + ' — ' + (f.ad || '') + '">').join('');
}}).catch(() => {{}});
</script>"""

    body = portfoy_varliklar_entegre(body)
    with open("docs/portfoyum.html", "w", encoding="utf-8") as f:
        f.write(page_shell("FONLARCA — Portföyüm", "portfoyum.html", body))
    print("Portföyüm sayfası oluşturuldu: docs/portfoyum.html")


FON_LISTELEME_STYLE = """
.fl-filtreler { display:flex; flex-direction:column; gap:12px; }
.fl-satir { display:flex; flex-wrap:wrap; gap:14px; align-items:flex-end; }
.fl-satir label { max-width:100%; display:flex; flex-direction:column; gap:4px; font-size:12px; color:var(--ink-dim); }
.fl-satir select, .fl-satir input[type=date] {
  background:var(--panel); color:var(--ink); border:1px solid var(--line);
  border-radius:8px; padding:8px 10px; font-size:14px; min-width:150px; max-width:100%;
}
.fl-tur { display:flex; gap:0; border:1px solid var(--line); border-radius:10px; overflow:hidden; align-self:flex-start; }
.fl-tur button { background:var(--panel); color:var(--ink-dim); border:none; padding:9px 18px; font-size:14px; font-weight:600; cursor:pointer; }
.fl-tur button + button { border-left:1px solid var(--line); }
.fl-tur button.aktif { background:var(--blue); color:#fff; }
.fl-tefas-kod { color:var(--ink-dim); font-size:12px; }
.fl-btn { background:var(--blue); color:#fff; border:none; border-radius:8px; padding:9px 16px; font-weight:600; cursor:pointer; font-size:14px; }
.fl-btn.sec { background:var(--panel); color:var(--ink); border:1px solid var(--line); }
.fl-kolonlar-kutu { margin-top:2px; }
.fl-kolonlar-kutu summary { cursor:pointer; color:var(--ink-dim); font-size:13px; }
#fl-kolonlar { display:flex; flex-wrap:wrap; gap:10px 18px; margin-top:10px; }
#fl-kolonlar label { font-size:13px; color:var(--ink); display:flex; align-items:center; gap:5px; cursor:pointer; }
.fl-tablo-sar { overflow:auto; margin-top:6px; max-height:70vh; }
#fl-tablo { width:100%; border-collapse:collapse; font-size:13px; white-space:nowrap; }
#fl-tablo th, #fl-tablo td { padding:7px 10px; border-bottom:1px solid var(--line); }
#fl-tablo .fl-left { text-align:left; }
#fl-tablo .fl-right { text-align:right; }
#fl-tablo td.fl-ad { white-space:normal; font-size:11px; max-width:160px; line-height:1.3; }
#fl-tablo td.fl-emk-tur { white-space:normal; max-width:170px; line-height:1.3; }
#fl-tablo th { color:var(--ink-dim); font-weight:600; cursor:pointer; user-select:none; position:sticky; top:0; z-index:2; background:var(--bg); box-shadow:inset 0 -1px 0 var(--line); }
#fl-tablo th.nosort { cursor:default; }
#fl-tablo tbody tr:hover { background:rgba(255,255,255,0.03); }
.fl-yildiz { cursor:pointer; font-size:16px; color:var(--amber, #e0b23f); }
.fl-badge { display:inline-block; min-width:40px; padding:2px 7px; border-radius:6px; font-weight:600; text-align:center; }
.fl-kod-link { color:var(--blue); text-decoration:none; font-weight:600; }
.fl-mesaj { color:var(--ink-dim); font-size:13px; min-height:18px; margin:6px 2px; }
.fl-sayfalama { display:flex; gap:8px; align-items:center; justify-content:center; margin-top:14px; flex-wrap:wrap; color:var(--ink-dim); font-size:13px; }
.fl-sayfalama button { background:var(--panel); color:var(--ink); border:1px solid var(--line); border-radius:6px; padding:6px 11px; cursor:pointer; font-size:13px; }
.fl-sayfalama button:disabled { opacity:0.4; cursor:default; }
"""

FON_LISTELEME_HTML = """
<div class="card fl-filtreler">
  <div class="fl-tur" id="fl-tur">
    <button data-tur="yat" class="aktif">Yatırım Fonları</button>
    <button data-tur="byf">Borsa Yatırım Fonları (BYF)</button>
    <button data-tur="emk">Emeklilik Fonları</button>
  </div>
  <div class="fl-satir">
    <label id="fl-cesit-kutu" style="display:none;">Fon Çeşidi
      <select id="fl-cesit">
        <option value="">Tümü</option>
        <option>Gönüllü</option>
        <option>Zorunlu (OKS)</option>
        <option>Devlet Katkısı</option>
      </select>
    </label>
    <label id="fl-durum-kutu"><span id="fl-durum-etiket">TEFAS İşlem Durumu</span>
      <select id="fl-durum">
        <option value="tumu">Tümü</option>
        <option value="acik" selected>Açık</option>
        <option value="kapali">Kapalı</option>
      </select>
    </label>
    <label><span id="fl-pys-etiket">Portföy Yönetim Şirketi</span>
      <select id="fl-pys"><option value="">Tümü</option></select>
    </label>
    <label id="fl-semsiye-kutu">Şemsiye Fon Türü
      <select id="fl-semsiye"><option value="">Tümü</option></select>
    </label>
    <label><span id="fl-kategori-etiket">Kategori</span>
      <select id="fl-kategori"><option value="">Tümü</option></select>
    </label>
    <label>Risk Değeri
      <select id="fl-risk">
        <option value="">Tümü</option>
        <option>1</option><option>2</option><option>3</option><option>4</option>
        <option>5</option><option>6</option><option>7</option>
      </select>
    </label>
  </div>
  <div class="fl-satir">
    <label>İki Tarih Arası Getiri — Başlangıç
      <input type="text" id="fl-t1" placeholder="gg/aa/yyyy" autocomplete="off">
    </label>
    <label>Bitiş
      <input type="text" id="fl-t2" placeholder="gg/aa/yyyy" autocomplete="off">
    </label>
    <button class="fl-btn" id="fl-hesapla">Hesapla</button>
    <button class="fl-btn sec" id="fl-normal" style="display:none;">← Normal Görünüme Dön</button>
  </div>
  <details class="fl-kolonlar-kutu">
    <summary>Listeleme Ayarları — gösterilecek kolonlar</summary>
    <div id="fl-kolonlar"></div>
  </details>
</div>

<div class="card">
  <div class="fl-mesaj" id="fl-mesaj"></div>
  <div class="fl-tablo-sar">
    <table id="fl-tablo"><thead id="fl-thead"></thead><tbody id="fl-tbody"></tbody></table>
  </div>
  <div class="fl-sayfalama" id="fl-sayfalama"></div>
</div>
"""

FON_LISTELEME_JS = """
<script>
(function(){
  var FAV_KEY = 'fonlarca_favoriler';
  var SAYFA_BOYUT = 25;

  var NORMAL_KOLON = [
    {key:'fav', label:'', hizala:'left', sortable:false},
    {key:'kod', label:'Fon Kodu', hizala:'left', tip:'kod'},
    {key:'ad', label:'Fon Adı', hizala:'left', tip:'text'},
    {key:'kategori', label:'Kategori', hizala:'left', tip:'text'},
    {key:'risk', label:'Risk Değeri', hizala:'right', tip:'risk'},
    {key:'Günlük', label:'Günlük', hizala:'right', tip:'pct'},
    {key:'Haftalık', label:'Haftalık', hizala:'right', tip:'pct'},
    {key:'Aylık', label:'Aylık', hizala:'right', tip:'pct'},
    {key:'3 Ay', label:'3 Aylık', hizala:'right', tip:'pct'},
    {key:'6 Ay', label:'6 Aylık', hizala:'right', tip:'pct'},
    {key:'Yılbaşı', label:'YBB', hizala:'right', tip:'pct'},
    {key:'1 Yıl', label:'Yıllık', hizala:'right', tip:'pct'},
    {key:'3 Yıl', label:'3 Yıllık', hizala:'right', tip:'pct'},
    {key:'skor', label:'Kategori Skoru', hizala:'right', tip:'skor'},
    {key:'sira', label:'Sıra No', hizala:'right', tip:'num'}
  ];
  var IKITARIH_KOLON = [
    {key:'fav', label:'', hizala:'left', sortable:false},
    {key:'kod', label:'Fon Kodu', hizala:'left', tip:'kod'},
    {key:'ad', label:'Fon Adı', hizala:'left', tip:'text'},
    {key:'kategori', label:'Kategori', hizala:'left', tip:'text'},
    {key:'risk', label:'Fon Risk Değeri', hizala:'right', tip:'risk'},
    {key:'ikitarih', label:'İki Tarih Arası Getiri (%)', hizala:'right', tip:'pct'},
    {key:'skor', label:'Kategori Skoru', hizala:'right', tip:'skor'},
    {key:'sira', label:'Sıra No', hizala:'right', tip:'num'}
  ];
  // BYF görünümü: BIST kodu önde, TEFAS kodu ayrı kolonda; kategori = TEFAS fon türü;
  // BYF'ler puanlanmadığı için skor/sıra kolonu yok.
  var BYF_NORMAL_KOLON = [
    {key:'fav', label:'', hizala:'left', sortable:false},
    {key:'kod', label:'BIST Kodu', hizala:'left', tip:'kod'},
    {key:'tefas', label:'TEFAS Kodu', hizala:'left', tip:'text'},
    {key:'ad', label:'Fon Adı', hizala:'left', tip:'text'},
    {key:'kategori', label:'Fon Türü', hizala:'left', tip:'text'},
    {key:'risk', label:'Risk Değeri', hizala:'right', tip:'risk'},
    {key:'Günlük', label:'Günlük', hizala:'right', tip:'pct'},
    {key:'Haftalık', label:'Haftalık', hizala:'right', tip:'pct'},
    {key:'Aylık', label:'Aylık', hizala:'right', tip:'pct'},
    {key:'3 Ay', label:'3 Aylık', hizala:'right', tip:'pct'},
    {key:'6 Ay', label:'6 Aylık', hizala:'right', tip:'pct'},
    {key:'Yılbaşı', label:'YBB', hizala:'right', tip:'pct'},
    {key:'1 Yıl', label:'Yıllık', hizala:'right', tip:'pct'},
    {key:'3 Yıl', label:'3 Yıllık', hizala:'right', tip:'pct'}
  ];
  var BYF_IKITARIH_KOLON = [
    {key:'fav', label:'', hizala:'left', sortable:false},
    {key:'kod', label:'BIST Kodu', hizala:'left', tip:'kod'},
    {key:'tefas', label:'TEFAS Kodu', hizala:'left', tip:'text'},
    {key:'ad', label:'Fon Adı', hizala:'left', tip:'text'},
    {key:'kategori', label:'Fon Türü', hizala:'left', tip:'text'},
    {key:'risk', label:'Fon Risk Değeri', hizala:'right', tip:'risk'},
    {key:'ikitarih', label:'İki Tarih Arası Getiri (%)', hizala:'right', tip:'pct'}
  ];
  // Emeklilik görünümü: kategori = TEFAS fon türü; bu fonlar da puanlanmıyor.
  function emkKolon(liste){
    var s = [];
    liste.forEach(function(k){
      if(k.key === 'skor' || k.key === 'sira') return;
      if(k.key === 'kategori'){
        s.push({key:'cesit', label:'Fon Çeşidi', hizala:'left', tip:'text'});
        s.push({key:'kategori', label:'Fon Türü', hizala:'left', tip:'text'});
      } else s.push(k);
    });
    s.push({key:'gider', label:'İşletim Gideri (Yıllık)', hizala:'right', tip:'pct'});
    return s;
  }
  var KOLONLAR = {
    yat: {normal: NORMAL_KOLON, ikitarih: IKITARIH_KOLON},
    byf: {normal: BYF_NORMAL_KOLON, ikitarih: BYF_IKITARIH_KOLON},
    emk: {normal: emkKolon(NORMAL_KOLON), ikitarih: emkKolon(IKITARIH_KOLON)}
  };
  var GORUNUM = {
    yat: {dosya:'fon-listeleme.json', pys:'Portföy Yönetim Şirketi', kategori:'Kategori', mesaj:'',
          durum:{etiket:'TEFAS İşlem Durumu', acik:'Açık', kapali:'Kapalı', ilk:'acik'}},
    byf: {dosya:'byf-listeleme.json', pys:'Kurucu', kategori:'Fon Türü (TEFAS)',
          mesaj:'BYF getirileri, TEFAS’ın da kullandığı gibi borsa fiyatından hesaplanır.'},
    emk: {dosya:'emk-listeleme.json', pys:'Emeklilik Şirketi', kategori:'Fon Türü (TEFAS)',
          mesaj:'🔴 işaretli fonlar BEFAS’ta işlem görmüyor.',
          durum:{etiket:'BEFAS İşlem Durumu', acik:'İşlem görüyor', kapali:'İşlem görmüyor', ilk:'tumu'}}
  };
  var METIN_KOLON = {kod:1, tefas:1, ad:1, kategori:1, cesit:1};

  var tumFonlar = [];
  var veriler = {yat: null, byf: null, emk: null};   // her liste ilk seçimde yüklenir
  var tur = 'yat';
  var mod = 'normal';
  var sortKey = '1 Yıl';
  var sortDir = 'desc';
  var sayfa = 1;
  var kolonGorunur = {};
  var ikitarihGetiri = {};
  var favSet = new Set();

  function $(id){ return document.getElementById(id); }
  function mesaj(t){ $('fl-mesaj').textContent = t || ''; }

  function getFav(){ try { return JSON.parse(localStorage.getItem(FAV_KEY)) || []; } catch(e){ return []; } }
  function setFav(a){ try { localStorage.setItem(FAV_KEY, JSON.stringify(a)); } catch(e){} }
  function toggleFav(kod){
    var a = getFav(); var i = a.indexOf(kod);
    if(i === -1) a.push(kod); else a.splice(i,1);
    setFav(a);
  }

  function trNum(v, dec){
    if(v === null || v === undefined || isNaN(v)) return '—';
    return Number(v).toLocaleString('tr-TR', {minimumFractionDigits:dec, maximumFractionDigits:dec});
  }
  function yuzde(v){
    if(v === null || v === undefined || isNaN(v)) return '—';
    return (v < 0 ? '-' : '') + '%' + trNum(Math.abs(v), 2);
  }
  function skorRenk(v){
    if(v >= 75) return ['rgba(76,187,109,0.22)', '#4cbb6d'];
    if(v >= 50) return ['rgba(224,178,63,0.22)', '#e0b23f'];
    return ['rgba(224,90,90,0.22)', '#e05a5a'];
  }
  function riskRenk(v){
    if(v <= 2) return ['rgba(76,187,109,0.22)', '#4cbb6d'];
    if(v <= 5) return ['rgba(224,178,63,0.22)', '#e0b23f'];
    return ['rgba(224,90,90,0.22)', '#e05a5a'];
  }

  function deger(f, key){
    if(key === 'ikitarih'){ var x = ikitarihGetiri[f.kod]; return (x === undefined ? null : x); }
    if(key === 'kod' && f.byf) return f.bist || f.kod;
    if(key === 'tefas') return f.kod;
    if(f.getiriler && (key in f.getiriler)) return f.getiriler[key];
    return f[key];
  }

  function uygula(){
    var durum = $('fl-durum').value, pys = $('fl-pys').value,
        sem = $('fl-semsiye').value, kat = $('fl-kategori').value, risk = $('fl-risk').value,
        cesit = $('fl-cesit').value;
    var durumVar = !!GORUNUM[tur].durum;
    return tumFonlar.filter(function(f){
      if(durumVar && durum === 'acik' && f.acik !== true) return false;
      if(durumVar && durum === 'kapali' && f.acik !== false) return false;
      if(pys && f.pys !== pys) return false;
      if(tur === 'yat' && sem && f.semsiye !== sem) return false;
      if(tur === 'emk' && cesit && f.cesit !== cesit) return false;
      if(kat && f.kategori !== kat) return false;
      if(risk && String(f.risk) !== risk) return false;
      return true;
    });
  }

  function sirala(veri){
    var key = sortKey, dir = sortDir, metin = !!METIN_KOLON[key];
    return veri.slice().sort(function(a, b){
      var av = deger(a, key), bv = deger(b, key);
      if(metin){
        av = (av || '').toString(); bv = (bv || '').toString();
        return dir === 'asc' ? av.localeCompare(bv, 'tr') : bv.localeCompare(av, 'tr');
      }
      var an = (av === null || av === undefined || isNaN(av));
      var bn = (bv === null || bv === undefined || isNaN(bv));
      if(an && bn) return 0; if(an) return 1; if(bn) return -1;
      return dir === 'asc' ? av - bv : bv - av;
    });
  }

  function aktifKolonlar(){
    return KOLONLAR[tur][mod].filter(function(k){
      if(k.key === 'fav') return true;
      if(mod === 'ikitarih') return true;
      return kolonGorunur[k.key] !== false;
    });
  }

  function hucre(f, k){
    var cls = (k.hizala === 'left') ? 'fl-left' : 'fl-right';
    if(k.key === 'fav'){
      var favli = favSet.has(f.kod);
      return '<td class="' + cls + '"><span class="fl-yildiz" data-kod="' + f.kod + '">' + (favli ? '★' : '☆') + '</span></td>';
    }
    if(k.key === 'kod' && f.byf){
      return '<td class="' + cls + '"><a class="fl-kod-link" href="fon-karti.html?kod=' + f.kod + '">' + (f.bist || f.kod) + '</a></td>';
    }
    if(k.key === 'tefas') return '<td class="' + cls + ' fl-tefas-kod">' + f.kod + '</td>';
    if(k.key === 'kod'){
      return '<td class="' + cls + '"><a class="fl-kod-link" href="fon-karti.html?kod=' + f.kod + '">' + f.kod + '</a>' + (f.acik === false ? ' 🔴' : '') + '</td>';
    }
    if(k.key === 'ad') return '<td class="' + cls + ' fl-ad">' + (f.ad || '') + '</td>';
    if(k.key === 'kategori') return '<td class="' + cls + (tur === 'emk' ? ' fl-emk-tur' : '') + '">' + (f.kategori || '—') + '</td>';
    if(k.tip === 'risk'){
      var rv = f.risk;
      if(rv === null || rv === undefined) return '<td class="' + cls + '">—</td>';
      var rr = riskRenk(rv);
      return '<td class="' + cls + '"><span class="fl-badge" style="background:' + rr[0] + ';color:' + rr[1] + '">' + rv + '</span></td>';
    }
    if(k.tip === 'skor'){
      var sv = f.skor;
      if(sv === null || sv === undefined) return '<td class="' + cls + '">—</td>';
      var sr = skorRenk(sv);
      return '<td class="' + cls + '"><span class="fl-badge" style="background:' + sr[0] + ';color:' + sr[1] + '">' + trNum(sv, 1) + '</span></td>';
    }
    if(k.key === 'sira') return '<td class="' + cls + '">' + (f.sira === null || f.sira === undefined ? '—' : f.sira) + '</td>';
    if(k.tip === 'pct') return '<td class="' + cls + '">' + yuzde(deger(f, k.key)) + '</td>';
    var dv = deger(f, k.key);
    return '<td class="' + cls + '">' + (dv === null || dv === undefined ? '—' : dv) + '</td>';
  }

  function render(){
    favSet = new Set(getFav());
    var kolonlar = aktifKolonlar();
    var veri = sirala(uygula());
    var toplam = veri.length;
    var toplamSayfa = Math.max(1, Math.ceil(toplam / SAYFA_BOYUT));
    if(sayfa > toplamSayfa) sayfa = toplamSayfa;
    if(sayfa < 1) sayfa = 1;
    var dilim = veri.slice((sayfa - 1) * SAYFA_BOYUT, sayfa * SAYFA_BOYUT);

    // Başlık
    var thead = $('fl-thead');
    thead.innerHTML = '<tr>' + kolonlar.map(function(k){
      var aktif = (k.key === sortKey);
      var ok = aktif ? (sortDir === 'asc' ? ' ▲' : ' ▼') : '';
      var cls = (k.hizala === 'left' ? 'fl-left' : 'fl-right') + (k.sortable === false ? ' nosort' : '');
      return '<th class="' + cls + '" data-key="' + k.key + '">' + (k.label || '') + ok + '</th>';
    }).join('') + '</tr>';
    thead.querySelectorAll('th[data-key]').forEach(function(th){
      var key = th.getAttribute('data-key');
      var kdef = kolonlar.find(function(k){ return k.key === key; });
      if(!kdef || kdef.sortable === false) return;
      th.onclick = function(){
        if(sortKey === key){ sortDir = (sortDir === 'asc' ? 'desc' : 'asc'); }
        else { sortKey = key; sortDir = METIN_KOLON[key] ? 'asc' : 'desc'; }
        render();
      };
    });

    // Gövde
    var tbody = $('fl-tbody');
    if(!dilim.length){
      tbody.innerHTML = '<tr><td class="fl-left" style="padding:16px; color:var(--ink-dim);">Filtreye uyan fon bulunamadı.</td></tr>';
    } else {
      tbody.innerHTML = dilim.map(function(f){
        return '<tr>' + kolonlar.map(function(k){ return hucre(f, k); }).join('') + '</tr>';
      }).join('');
      tbody.querySelectorAll('.fl-yildiz').forEach(function(y){
        y.onclick = function(){ toggleFav(y.getAttribute('data-kod')); render(); };
      });
    }

    // Sayfalama
    var bas = toplam === 0 ? 0 : (sayfa - 1) * SAYFA_BOYUT + 1;
    var son = Math.min(sayfa * SAYFA_BOYUT, toplam);
    var sp = $('fl-sayfalama');
    sp.innerHTML =
      '<button ' + (sayfa <= 1 ? 'disabled' : '') + ' data-git="ilk">« İlk</button>' +
      '<button ' + (sayfa <= 1 ? 'disabled' : '') + ' data-git="onceki">‹ Önceki</button>' +
      '<span>' + bas + '–' + son + ' / ' + toplam + ' fon (Sayfa ' + sayfa + '/' + toplamSayfa + ')</span>' +
      '<button ' + (sayfa >= toplamSayfa ? 'disabled' : '') + ' data-git="sonraki">Sonraki ›</button>' +
      '<button ' + (sayfa >= toplamSayfa ? 'disabled' : '') + ' data-git="son">Son »</button>';
    sp.querySelectorAll('button[data-git]').forEach(function(btn){
      btn.onclick = function(){
        var g = btn.getAttribute('data-git');
        if(g === 'ilk') sayfa = 1;
        else if(g === 'onceki') sayfa = Math.max(1, sayfa - 1);
        else if(g === 'sonraki') sayfa = Math.min(toplamSayfa, sayfa + 1);
        else if(g === 'son') sayfa = toplamSayfa;
        render();
      };
    });
  }

  function doldurDropdown(id, arr){
    var s = $(id);
    s.innerHTML = '<option value="">Tümü</option>';
    arr.forEach(function(v){
      var o = document.createElement('option'); o.value = v; o.textContent = v; s.appendChild(o);
    });
  }

  function kolonSeciciKur(){
    var c = $('fl-kolonlar');
    kolonGorunur = {};
    c.innerHTML = KOLONLAR[tur].normal.filter(function(k){ return k.key !== 'fav'; }).map(function(k){
      kolonGorunur[k.key] = true;
      return '<label><input type="checkbox" data-key="' + k.key + '" checked> ' + k.label + '</label>';
    }).join('');
    c.querySelectorAll('input[type=checkbox]').forEach(function(cb){
      cb.onchange = function(){ kolonGorunur[cb.getAttribute('data-key')] = cb.checked; render(); };
    });
  }

  // İki tarih arası getiri
  function fiyatAt(grafik, tarih){
    if(!grafik || !grafik.length) return null;
    var bulunan = null;
    for(var i = 0; i < grafik.length; i++){
      if(grafik[i].time <= tarih) bulunan = grafik[i].value; else break;
    }
    return bulunan;
  }
  function ikiTarihGetiriHesapla(grafik, t1, t2){
    var p1 = fiyatAt(grafik, t1), p2 = fiyatAt(grafik, t2);
    if(p1 === null || p2 === null || !(p1 > 0)) return null;
    return (p2 / p1 - 1) * 100;
  }

  function hesapla(){
    var t1 = $('fl-t1').value, t2 = $('fl-t2').value;
    if(!t1 || !t2){ mesaj('Lütfen başlangıç ve bitiş tarihlerini seçin.'); return; }
    if(t1 > t2){ mesaj('Başlangıç tarihi bitiş tarihinden sonra olamaz.'); return; }
    var hedef = uygula();
    if(!hedef.length){ mesaj('Filtreye uyan fon yok — önce filtreleri gevşetin.'); return; }
    ikitarihGetiri = {};
    var toplam = hedef.length, tamam = 0;
    var kuyruk = hedef.slice();
    mesaj('Hesaplanıyor… 0/' + toplam + ' (bu işlem filtredeki fon sayısına göre biraz sürebilir)');
    function isci(){
      if(!kuyruk.length) return Promise.resolve();
      var f = kuyruk.shift();
      return fetch('data/fon-kartlari/' + f.kod + '.json')
        .then(function(r){ return r.ok ? r.json() : null; })
        .then(function(c){ ikitarihGetiri[f.kod] = c ? ikiTarihGetiriHesapla(c.fiyat_grafigi, t1, t2) : null; })
        .catch(function(){ ikitarihGetiri[f.kod] = null; })
        .then(function(){
          tamam++;
          if(tamam % 10 === 0 || tamam === toplam) mesaj('Hesaplanıyor… ' + tamam + '/' + toplam);
          return isci();
        });
    }
    var esZamanli = Math.min(8, toplam);
    var isciler = [];
    for(var i = 0; i < esZamanli; i++) isciler.push(isci());
    Promise.all(isciler).then(function(){
      mod = 'ikitarih'; sortKey = 'ikitarih'; sortDir = 'desc'; sayfa = 1;
      $('fl-normal').style.display = '';
      mesaj(toplam + ' fon için ' + t1 + ' → ' + t2 + ' arası getiri hesaplandı.');
      render();
    });
  }

  function normaleDon(){
    mod = 'normal'; sortKey = '1 Yıl'; sortDir = 'desc'; sayfa = 1;
    $('fl-normal').style.display = 'none';
    mesaj(GORUNUM[tur].mesaj);
    render();
  }

  function benzersiz(alan, liste){
    var a = Array.from(new Set((liste || tumFonlar).map(function(f){ return f[alan]; }).filter(Boolean)));
    a.sort(function(x, y){ return x.localeCompare(y, 'tr'); });
    return a;
  }

  // Fon Türü listesinde yalnızca seçili Fon Çeşidi'nde bulunan türler kalır
  function cesitDegisti(){
    var c = $('fl-cesit').value, eski = $('fl-kategori').value;
    var turler = benzersiz('kategori', tumFonlar.filter(function(f){ return !c || f.cesit === c; }));
    doldurDropdown('fl-kategori', turler);
    if(turler.indexOf(eski) !== -1) $('fl-kategori').value = eski;
    sayfa = 1; render();
  }

  // Yatırım Fonları / BYF / Emeklilik görünümü: filtreleri ve kolonları o listeye göre kurar
  function turKur(){
    var g = GORUNUM[tur];
    tumFonlar = veriler[tur] || [];
    document.querySelectorAll('#fl-tur button').forEach(function(b){
      b.classList.toggle('aktif', b.getAttribute('data-tur') === tur);
    });
    $('fl-durum-kutu').style.display = g.durum ? '' : 'none';
    if(g.durum){
      var ds = $('fl-durum');
      $('fl-durum-etiket').textContent = g.durum.etiket;
      ds.querySelector('[value=acik]').textContent = g.durum.acik;
      ds.querySelector('[value=kapali]').textContent = g.durum.kapali;
      ds.value = g.durum.ilk;
    }
    $('fl-semsiye-kutu').style.display = (tur === 'yat') ? '' : 'none';
    $('fl-cesit-kutu').style.display = (tur === 'emk') ? '' : 'none';
    $('fl-cesit').value = '';
    $('fl-pys-etiket').textContent = g.pys;
    $('fl-kategori-etiket').textContent = g.kategori;
    doldurDropdown('fl-pys', benzersiz('pys'));
    doldurDropdown('fl-semsiye', benzersiz('semsiye'));
    doldurDropdown('fl-kategori', benzersiz('kategori'));
    $('fl-risk').value = '';
    kolonSeciciKur();
    mod = 'normal'; sortKey = '1 Yıl'; sortDir = 'desc'; sayfa = 1; ikitarihGetiri = {};
    $('fl-normal').style.display = 'none';
    mesaj(g.mesaj);
    render();
  }

  function turSec(yeni){
    if(yeni === tur && veriler[yeni]) return;
    var hazir = veriler[yeni] ? Promise.resolve(veriler[yeni])
      : fetch('data/fon-kartlari/' + GORUNUM[yeni].dosya).then(function(r){ return r.ok ? r.json() : []; });
    return hazir.then(function(d){
      veriler[yeni] = d || [];
      tur = yeni;
      try { history.replaceState(null, '', yeni === 'yat' ? location.pathname : '?tur=' + yeni); } catch(e){}
      turKur();
    }).catch(function(){ mesaj('Fon listesi yüklenemedi.'); });
  }

  // Başlat
  var ilkTur = new URLSearchParams(location.search).get('tur');
  if(ilkTur !== 'byf' && ilkTur !== 'emk') ilkTur = 'yat';
  Promise.resolve()
    .then(function(){
      if(typeof FL_SON_TARIH === 'string'){
        $('fl-t2').value = FL_SON_TARIH;
        var d1 = new Date(FL_SON_TARIH); d1.setFullYear(d1.getFullYear() - 1);
        $('fl-t1').value = d1.toISOString().slice(0, 10);
      }
      // Tarih seçiciler: görünen format gg/aa/yyyy, saklanan değer yyyy-aa-gg
      // (böylece hesapla() mantığı ISO tarihle çalışmaya devam eder). type="date"
      // masaüstünde tarayıcı diline göre aa/gg/yyyy gösterebildiği için flatpickr
      // ile formatı kesinleştiriyoruz.
      if(typeof flatpickr !== 'undefined'){
        var fpAyar = { dateFormat:'Y-m-d', altInput:true, altFormat:'d/m/Y', allowInput:true };
        flatpickr('#fl-t1', fpAyar);
        flatpickr('#fl-t2', fpAyar);
      }
      ['fl-durum', 'fl-pys', 'fl-semsiye', 'fl-kategori', 'fl-risk'].forEach(function(id){
        $(id).addEventListener('change', function(){ sayfa = 1; render(); });
      });
      $('fl-cesit').addEventListener('change', cesitDegisti);
      $('fl-hesapla').addEventListener('click', hesapla);
      $('fl-normal').addEventListener('click', normaleDon);
      document.querySelectorAll('#fl-tur button').forEach(function(b){
        b.addEventListener('click', function(){ turSec(b.getAttribute('data-tur')); });
      });
      return turSec(ilkTur);
    })
    .catch(function(){ mesaj('Fon listesi yüklenemedi.'); });
})();
</script>
"""


def write_fon_listeleme_page(anchor):
    flatpickr_head = (
        '<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/flatpickr@4.6.13/dist/flatpickr.min.css">'
        '<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/flatpickr@4.6.13/dist/themes/dark.css">'
        '<script src="https://cdn.jsdelivr.net/npm/flatpickr@4.6.13"></script>'
    )
    body = (page_header('fon-listeleme.html', 'Fon Listeleme', anchor)
            + FON_LISTELEME_HTML
            + f'<script>const FL_SON_TARIH="{anchor.date()}";</script>'
            + FON_LISTELEME_JS)
    with open("docs/fon-listeleme.html", "w", encoding="utf-8") as f:
        f.write(page_shell("FONLARCA — Fon Listeleme", "fon-listeleme.html", body,
                           FON_LISTELEME_STYLE, flatpickr_head))
    print("Fon Listeleme sayfası oluşturuldu: docs/fon-listeleme.html")


def write_piyasa_gorunumu_page(df, mapping, bench_df, acik_fon_kodlari, anchor):
    """Piyasa Görünümü sayfası. Bir hata olursa diğer sayfaların üretimini durdurmaz;
    hata GitHub Actions'ta uyarı (warning) olarak görünür."""
    try:
        usd = None
        if bench_df is not None and 'USD_Alis' in bench_df.columns:
            usd = bench_df.set_index('Tarih')['USD_Alis']
        sonuc = piyasa_hesapla(df, mapping, usd, acik_fon_kodlari)
        # BYF'ler ayrı hesaplanır (yatırım fonu verisinde yer almazlar, çift sayım olmaz).
        # BYF hesabı hata verirse sayfa yalnızca yatırım fonlarıyla üretilir.
        byf_sonuc = None
        try:
            if os.path.exists("byf_gecmis.parquet") and os.path.exists("byf_bilgileri.parquet"):
                byf_sonuc = piyasa_hesapla_byf(pd.read_parquet("byf_gecmis.parquet"),
                                               pd.read_parquet("byf_bilgileri.parquet"), usd)
        except Exception as e:
            traceback.print_exc()
            print(f"::warning title=Piyasa Görünümü BYF hesabı yapılamadı::{str(e)[:300]}")
        emk_sonuc = None  # emeklilik fonları da ayrı hesaplanır; hata sayfayı durdurmaz
        try:
            if os.path.exists("emk_gecmis.parquet") and os.path.exists("emk_bilgileri.parquet"):
                emk_sonuc = piyasa_hesapla_emk(pd.read_parquet("emk_gecmis.parquet"),
                                               pd.read_parquet("emk_bilgileri.parquet"), usd)
        except Exception as e:
            traceback.print_exc()
            print(f"::warning title=Piyasa Görünümü emeklilik hesabı yapılamadı::{str(e)[:300]}")
        piyasa_sayfasi_yaz(anchor, sonuc, page_shell, page_header, byf_sonuc=byf_sonuc, emk_sonuc=emk_sonuc)
    except Exception as e:
        traceback.print_exc()
        print(f"::warning title=Piyasa Görünümü üretilemedi::{str(e)[:300]}")


def main():
    df = pd.read_parquet(DATA_PATH)
    df['Tarih'] = pd.to_datetime(df['Tarih']).dt.normalize()
    # Veri hatası temizliği: bazı günlerde Fiyat=0 kaydedilmiş (TEFAS kesintisi).
    onceki_satir = len(df)
    df = df[df['Fiyat'] > 0]
    temizlenen = onceki_satir - len(df)
    if temizlenen:
        print(f"Veri temizliği: {temizlenen} satır (Fiyat<=0) veriden çıkarıldı.")
    df = df.sort_values(['Fon Kodu', 'Tarih'])

    mapping = pd.read_excel(MAPPING_PATH)
    fon_adlari = load_fon_adlari()
    if fon_adlari:
        # TEFAS'ın kendi güncel unvanını tercih et; eşleştirme dosyasındaki isim
        # sadece o fon TEFAS verisinde henüz yoksa yedek olarak kullanılır.
        mapping['Fon Adı'] = mapping['Fon Kodu'].map(fon_adlari).combine_first(mapping['Fon Adı'])
    acik_fon_kodlari = load_acik_fon_kodlari()

    # TLREF endeksi (Sharpe risksiz oranı için). Yoksa build_fund_metrics yedek sabite düşer.
    bench_df = None
    if os.path.exists(BENCHMARK_PATH):
        bench_df = pd.read_parquet(BENCHMARK_PATH)
        bench_df['Tarih'] = pd.to_datetime(bench_df['Tarih']).dt.normalize()
        bench_df = bench_df.sort_values('Tarih').reset_index(drop=True)

    res, anchor = build_fund_metrics(df, bench_df)
    # Tarayıcı tarafı portföy optimizasyonuna enjekte edilecek GÜNCEL risksiz oran
    guncel_risk_free = tlref_yillik_oran(bench_df, anchor)
    print(f"[skor] Sharpe risksiz oranı (TLREF son 1 yıl): %{guncel_risk_free*100:.2f}")
    res = res.merge(mapping, on='Fon Kodu', how='left')
    res = res[res['Alt Kategori'].notna()]
    # Kapalı (TEFAS'a alım-satıma kapalı) fonlar puanlamaya HİÇ girmez: ne kendileri
    # skor alır, ne de kategori içi yüzdelik sıralamayı (pct_rank_within) etkiler.
    # Liste henüz toplanmadıysa (acik_fon_kodlari None) filtre uygulanmaz.
    if acik_fon_kodlari is not None:
        onceki = len(res)
        res = res[res['Fon Kodu'].isin(acik_fon_kodlari)]
        print(f"[skor] Kapalı fonlar puanlamadan çıkarıldı: {onceki - len(res)} fon "
              f"(kalan {len(res)} açık fon puanlanacak).")
    res = compute_scores(res)

    # Skor Hareketleri (erken uyarı) için geçmiş skor arşivi — dosya henüz
    # yoksa (ilk çalıştırma öncesi) None kalır, ilgili panel boş gösterilir.
    skor_gecmisi_df = None
    SKOR_GECMISI_PATH = "skor_gecmisi.parquet"
    if os.path.exists(SKOR_GECMISI_PATH):
        try:
            skor_gecmisi_df = pd.read_parquet(SKOR_GECMISI_PATH)
        except Exception as e:
            print(f"[skor] {SKOR_GECMISI_PATH} okunamadı ({e}), Skor Hareketleri boş gösterilecek.")

    os.makedirs("docs", exist_ok=True)
    write_hareketler_page(df, mapping, acik_fon_kodlari, skor_gecmisi_df)
    write_fon_listeleme_page(anchor)
    karsilastirma_sayfasi_yaz(anchor, page_shell, page_header)
    write_category_summary(res, anchor)
    write_piyasa_gorunumu_page(df, mapping, bench_df, acik_fon_kodlari, anchor)
    write_yeni_fonlar_page(df, mapping, fon_adlari, acik_fon_kodlari)
    write_favoriler_page(anchor, guncel_risk_free)
    write_portfoyum_page(anchor, guncel_risk_free)


if __name__ == "__main__":
    main()
