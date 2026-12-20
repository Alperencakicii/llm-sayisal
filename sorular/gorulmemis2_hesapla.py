"""GÖRÜLMEMİŞ soru kümesi 2 (held-out, son genelleme ölçümü) ve bağımsız referans çözümler.

Neden ikinci küme? Görülmemiş küme 1'in (gorulmemis_set.json) pilot bulgularına bakılarak kod düzeltildi; o küme
artık 'görülmüş' sayılır. Genelleme bu YENİ kümeyle ölçülür. Kurallar aynıdır:
  - sistem bu sorularda deneyden önce hiç çalıştırılmaz,
  - deneyden sonra bu sorulara bakarak kod DÜZELTİLMEZ,
  - dosyanın SHA-256 özeti GORULMEMIS2_SET.md'ye yazılır.

Sorular bilerek yeni yazımlarla kuruldu: integral sınırı π, 'basit' ve 'bileşik' trapez birlikte, 'ε = …',
regula falsi, matris biçiminde verilen sistem (A = [[…]], b = […]), u/v ve p/q/r değişkenleri, SOR (ω), 'sırasıyla'
ile verilen ölçüm verisi, ileri farkta O(h) (hata ~2 kat).

Referanslar projenin hesaplama motorunu (numerics/) KULLANMADAN hesaplanır; tolerans kalemlerinde 'yöntemi doğru
uygulayan biri toleransla durunca gerçek köke tolerans kadar yakın olur mu?' (adalet) kontrolü yapılır.

Çalıştırma (proje klasöründe):  python sorular/gorulmemis2_hesapla.py
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from referans_hesapla import (DORT_ONDALIK, KONTROLLER, TUR_ADLARI, _goster, ince_bisection, karar,  # noqa: E402
                              kontrol, sayi, spektral_yaricap, trapez, vektor)
from gorulmemis_hesapla import adil, durdur_bisection, durdur_iteratif, durdur_newton, durdur_sabit  # noqa: E402

KLASOR = Path(__file__).resolve().parent
AD = "gorulmemis2"


def durdur_regula(f, a, b, tol):
    c_eski = None
    for _ in range(500):
        c = b - f(b) * (b - a) / (f(b) - f(a))
        if c_eski is not None and abs(c - c_eski) < tol:
            return c
        if f(a) * f(c) < 0:
            b = c
        else:
            a = c
        c_eski = c
    return c


def durdur_sor(A, b, w, tol):
    A, b = np.array(A, float), np.array(b, float)
    x = np.zeros(len(b))
    for _ in range(1000):
        y = x.copy()
        for i in range(len(b)):
            gs = (b[i] - sum(A[i, j] * y[j] for j in range(len(b)) if j != i)) / A[i, i]
            y[i] = (1 - w) * y[i] + w * gs
        if np.max(np.abs(y - x)) < tol:
            return y
        x = y
    return x


def sorular():
    S = []

    # ===================== SAYISAL İNTEGRAL =====================
    v = lambda t: 3 * t * t - 2 * t + 1
    r = trapez(v, 0, 4, 8)
    gercek = 64 - 16 + 4
    kontrol("H1", "trapez hatası formülü: I − T = −(b−a)h²f''/12", abs((gercek - r) + 4 * 0.25 * 6 / 12) < 1e-12, f"T = {r}")
    S.append({"id": "H1", "konu": "integral", "turler": ["sozel"], "istenen_yontem": "trapez_bilesik",
              "soru": "Doğrusal hareket eden bir aracın hızı v(t) = 3t^2 − 2t + 1 m/s olarak veriliyor. Aracın t = 0 "
                      "ile t = 4 saniye arasında aldığı yolu, 8 alt aralıklı bileşik trapez kuralıyla yaklaşık "
                      "olarak bulunuz.",
              "beklenen": [sayi(None, "yol (trapez, n=8)", r, DORT_ONDALIK, "metre; gerçek değer 52")],
              "referans_yontemi": "trapez formülü numpy ile; çapraz kontrol: analitik integral ve trapez hata formülü"})

    r = trapez(math.sin, 0, math.pi, 6)
    kontrol("H2", "n büyükken analitik değere (2) yaklaşıyor", abs(trapez(math.sin, 0, math.pi, 200000) - 2) < 1e-9,
            f"T(n=6) = {r:.10f}")
    S.append({"id": "H2", "konu": "integral", "turler": ["dogrudan"], "istenen_yontem": "trapez_bilesik",
              "soru": "sin(x) fonksiyonunun 0 ile π arasındaki integralini, aralığı n = 6 alt aralığa ayırarak "
                      "bileşik trapez yöntemiyle hesaplayınız.",
              "beklenen": [sayi(None, "I (n=6)", r, DORT_ONDALIK, "gerçek değer 2")],
              "referans_yontemi": "trapez formülü numpy ile; analitik değer 2"})

    r1, r4 = trapez(math.exp, 0, 1, 1), trapez(math.exp, 0, 1, 4)
    gercek = math.e - 1
    kontrol("H3", "bileşik trapez basit trapezden daha doğru", abs(r4 - gercek) < abs(r1 - gercek),
            f"basit {r1:.6f}, bileşik {r4:.6f}, gerçek {gercek:.6f}")
    S.append({"id": "H3", "konu": "integral", "turler": ["coklu"], "istenen_yontem": "trapez_basit, trapez_bilesik",
              "soru": "e^x fonksiyonunun [0, 1] aralığındaki integralini (a) basit trapez kuralıyla, (b) dört alt "
                      "aralıklı bileşik trapez kuralıyla yaklaşık olarak hesaplayınız.",
              "beklenen": [sayi("a", "basit trapez", r1, DORT_ONDALIK), sayi("b", "bileşik trapez n = 4", r4, DORT_ONDALIK)],
              "referans_yontemi": "trapez formülü numpy ile; gerçek değer e − 1"})

    # ===================== KÖK BULMA =====================
    f = lambda x: math.cos(x) - x * x
    df = lambda x: -math.sin(x) - 2 * x
    kok = ince_bisection(f, 0.5, 1)
    kontrol("H4", "|f(kök)| ≈ 0", abs(f(kok)) < 1e-14, f"{kok:.12f}")
    adil("H4", "Newton", durdur_newton(f, df, 1.0, 1e-6), kok, 1e-6)
    S.append({"id": "H4", "konu": "kok_bulma", "turler": ["dogrudan"], "istenen_yontem": "newton_raphson",
              "soru": "cos(x) − x^2 = 0 denkleminin pozitif kökünü, x0 = 1 başlangıç değeriyle Newton yöntemini "
                      "kullanarak ε = 10^-6 için hesaplayınız.",
              "beklenen": [sayi(None, "kök", kok, 1e-6)],
              "referans_yontemi": "200 adımlık sıkı bisection; |f| ≈ 0 kontrolü"})

    hy = lambda t: 20 * t - 4.9 * t * t + 2
    kok = (20 + math.sqrt(400 + 4 * 4.9 * 2)) / 9.8
    kontrol("H5", "analitik kök [4, 5] içinde ve |h| ≈ 0", 4 < kok < 5 and abs(hy(kok)) < 1e-12, f"{kok:.10f}")
    adil("H5", "regula falsi", durdur_regula(hy, 4, 5, 1e-4), kok, 1e-4)
    S.append({"id": "H5", "konu": "kok_bulma", "turler": ["sozel"], "istenen_yontem": "regula_falsi",
              "soru": "Yukarı doğru atılan bir topun yerden yüksekliği h(t) = 20t − 4,9t^2 + 2 metredir. Topun yere "
                      "çarptığı anı, 4 ile 5 saniye arasında regula falsi (yanlış konum) yöntemiyle 10^-4 "
                      "toleransla bulunuz.",
              "beklenen": [sayi(None, "çarpma anı t", kok, 1e-4, "saniye")],
              "referans_yontemi": "ikinci derece denklem formülü (analitik)"})

    p = lambda x: x * x - 3
    kok = math.sqrt(3)
    kontrol("H6", "[2, 3] uçlarında işaret değişmiyor", p(2) * p(3) > 0, "f(2) = 1, f(3) = 6")
    adil("H6", "ikiye bölme", durdur_bisection(p, 1, 2, 1e-4), kok, 1e-4)
    S.append({"id": "H6", "konu": "kok_bulma", "turler": ["coklu", "hata_teshisi"], "istenen_yontem": "bisection",
              "soru": "f(x) = x^2 − 3 fonksiyonu veriliyor. (a) [2, 3] aralığında ikiye bölme yöntemi uygulanabilir "
                      "mi? Gerekçesini yazınız. (b) Kökü [1, 2] aralığında ikiye bölme yöntemiyle 10^-4 toleransla "
                      "bulunuz.",
              "beklenen": [karar("a", "uygulanabilirlik", "uygulanamaz", ["f(2)·f(3) > 0", "işaret değişimi yok"]),
                           sayi("b", "kök", kok, 1e-4, "√3")],
              "referans_yontemi": "analitik √3; uç değerlerinin işareti"})

    # ===================== SABİT NOKTA =====================
    g = lambda x: 1 / (1 + x * x)
    kok = ince_bisection(lambda x: x ** 3 + x - 1, 0, 1)
    turev = -2 * kok / (1 + kok * kok) ** 2
    kontrol("H7", "|g'(x*)| < 1 (yakınsar)", abs(turev) < 1, f"x* = {kok:.10f}, g' = {turev:.3f}")
    adil("H7", "sabit nokta", durdur_sabit(lambda u: 1 / (1 + u * u), [0.5], 1e-5), kok, 1e-5)
    S.append({"id": "H7", "konu": "sabit_nokta", "turler": ["dogrudan"], "istenen_yontem": "sabit_nokta",
              "soru": "x^3 + x − 1 = 0 denklemini x = 1/(1 + x^2) biçiminde yazarak, x0 = 0,5 değerinden başlayan "
                      "sabit nokta iterasyonuyla 10^-5 toleransla çözünüz.",
              "beklenen": [sayi(None, "x*", kok, 1e-5)],
              "referans_yontemi": "200 adımlık sıkı bisection (x³ + x − 1); |g'(x*)| < 1 kontrolü"})

    kok = (-1 + math.sqrt(13)) / 2
    kontrol("H8", "x = 3 − x² için |g'(x*)| = 2x* > 1 (ıraksar)", 2 * kok > 1, f"2x* = {2 * kok:.3f}")
    kontrol("H8", "x = √(3 − x) için |g'(x*)| < 1", abs(-1 / (2 * math.sqrt(3 - kok))) < 1,
            f"g' = {-1 / (2 * math.sqrt(3 - kok)):.3f}")
    adil("H8", "sabit nokta", durdur_sabit(lambda u: np.sqrt(3 - u), [1.0], 1e-5), kok, 1e-5)
    S.append({"id": "H8", "konu": "sabit_nokta", "turler": ["sozel", "coklu", "hata_teshisi"], "istenen_yontem": "sabit_nokta",
              "soru": "Bir reaksiyonda denge derişimi x (mol/L), x^2 + x − 3 = 0 denklemini sağlamaktadır. "
                      "(a) Denklem x = 3 − x^2 biçiminde düzenlenirse x0 = 1'den başlayan sabit nokta iterasyonu "
                      "yakınsar mı? (b) x = √(3 − x) düzenlemesiyle x0 = 1'den başlayarak derişimi 10^-5 toleransla "
                      "bulunuz.",
              "beklenen": [karar("a", "yakınsama", "yakinsamaz", ["g'(x) = −2x", "|g'(x*)| > 1", "ıraksar"]),
                           sayi("b", "x*", kok, 1e-5, "mol/L; (−1 + √13)/2")],
              "referans_yontemi": "analitik: (−1 + √13)/2; türev koşulları"})

    G = lambda w: np.array([(w[0] ** 2 + w[1] ** 2 + 8) / 10, (w[0] * w[1] ** 2 + w[0] + 8) / 10])
    cozum = np.array([1.0, 1.0])
    kontrol("H9", "(1, 1) sistemi sağlıyor", float(np.max(np.abs(G(cozum) - cozum))) < 1e-15, "(1, 1)")
    adil("H9", "sabit nokta sistemi", durdur_sabit(G, [0.0, 0.0], 1e-5), cozum, 1e-5)
    S.append({"id": "H9", "konu": "sabit_nokta", "turler": ["dogrudan"], "istenen_yontem": "sabit_nokta_sistem",
              "soru": "u = (u^2 + v^2 + 8)/10 ve v = (u·v^2 + u + 8)/10 doğrusal olmayan sistemini (u, v) = (0, 0) "
                      "başlangıcıyla sabit nokta iterasyonu kullanarak 10^-5 toleransla çözünüz.",
              "beklenen": [vektor(None, "(u, v)", cozum, 1e-5)],
              "referans_yontemi": "analitik çözüm (1, 1); kalıntı ≈ 0 ve adalet kontrolü"})

    # ===================== DOĞRUSAL SİSTEM =====================
    A, b = [[5, -1, 1], [2, 8, -1], [-1, 1, 4]], [10, 11, 3]
    x = np.linalg.solve(A, b)
    kontrol("H10", "A·x = b", np.allclose(np.dot(A, x), b), np.round(x, 10).tolist())
    kontrol("H10", "Jacobi ρ < 1", spektral_yaricap(A, "jacobi") < 1, f"ρ = {spektral_yaricap(A, 'jacobi'):.4f}")
    adil("H10", "Jacobi", durdur_iteratif(A, b, 1e-5, "jacobi"), x, 1e-5)
    S.append({"id": "H10", "konu": "dogrusal_sistem", "turler": ["dogrudan"], "istenen_yontem": "jacobi",
              "soru": "Katsayı matrisi A = [[5, −1, 1], [2, 8, −1], [−1, 1, 4]] ve sağ taraf vektörü b = [10, 11, 3] "
                      "olan Ax = b sistemini, x(0) = (0, 0, 0) alarak Jacobi yöntemiyle 10^-5 toleransla çözünüz.",
              "beklenen": [vektor(None, "(x1, x2, x3)", x, 1e-5)],
              "referans_yontemi": "numpy.linalg.solve; A·x = b kontrolü"})

    A, b = [[4, 1, 0], [1, 5, 2], [0, 2, 6]], [9, 13, 20]
    x = np.linalg.solve(A, b)
    kontrol("H11", "A·x = b", np.allclose(np.dot(A, x), b), np.round(x, 10).tolist())
    kontrol("H11", "Gauss-Seidel ρ < 1", spektral_yaricap(A, "gauss_seidel") < 1,
            f"ρ = {spektral_yaricap(A, 'gauss_seidel'):.4f}")
    adil("H11", "Gauss-Seidel", durdur_iteratif(A, b, 1e-4, "gauss_seidel"), x, 1e-4)
    S.append({"id": "H11", "konu": "dogrusal_sistem", "turler": ["sozel"], "istenen_yontem": "gauss_seidel",
              "soru": "Bir diyetisyen üç besinin günlük porsiyon sayılarını p, q ve r ile gösteriyor. Besin "
                      "gereksinimleri 4p + q = 9, p + 5q + 2r = 13 ve 2q + 6r = 20 eşitliklerini sağlamalıdır. "
                      "Porsiyon sayılarını sıfırdan başlayarak Gauss-Seidel yöntemiyle 10^-4 toleransla hesaplayınız.",
              "beklenen": [vektor(None, "(p, q, r)", x, 1e-4, "porsiyon")],
              "referans_yontemi": "numpy.linalg.solve; A·x = b kontrolü"})

    A, b = [[1, 4], [3, -1]], [9, 1]
    x = np.linalg.solve(A, b)
    A2, b2 = [[3, -1], [1, 4]], [1, 9]
    kontrol("H12", "verilen sırada Jacobi ρ ≥ 1 (ıraksar)", spektral_yaricap(A, "jacobi") >= 1,
            f"ρ = {spektral_yaricap(A, 'jacobi'):.3f}")
    kontrol("H12", "çözüm (1, 2)", np.allclose(x, [1, 2]), np.round(x, 10).tolist())
    adil("H12", "SOR ω = 1,1 (yer değiştirilmiş)", durdur_sor(A2, b2, 1.1, 1e-5), x, 1e-5)
    S.append({"id": "H12", "konu": "dogrusal_sistem", "turler": ["coklu", "hata_teshisi"], "istenen_yontem": "jacobi, sor",
              "soru": "x + 4y = 9 ve 3x − y = 1 denklemlerinden oluşan sistem veriliyor. (a) Denklemler bu sırayla "
                      "yazıldığında sıfır başlangıçlı Jacobi iterasyonu yakınsar mı? Nedenini açıklayınız. (b) Sistemi "
                      "köşegen baskın olacak şekilde yeniden sıralayıp SOR yöntemiyle (ω = 1,1) sıfır başlangıçtan "
                      "10^-5 toleransla çözünüz.",
              "beklenen": [karar("a", "yakınsama", "yakinsamaz", ["köşegen baskın değil", "ρ > 1", "ıraksar"]),
                           vektor("b", "(x, y)", x, 1e-5)],
              "referans_yontemi": "numpy.linalg.solve; spektral yarıçap; SOR adalet kontrolü"})

    # ===================== SAYISAL TÜREV =====================
    d = (math.sqrt(4) - math.sqrt(3.9)) / 0.1
    kontrol("H13", "geri fark gerçek türeve (0,25) O(h) yakın", abs(d - 0.25) < 0.01, f"D = {d:.10f}")
    S.append({"id": "H13", "konu": "turev", "turler": ["dogrudan"], "istenen_yontem": "geri_fark",
              "soru": "f(x) = √x fonksiyonunun x = 4 noktasındaki birinci türevini, adım büyüklüğü h = 0,1 olan geri "
                      "fark formülüyle yaklaşık olarak bulunuz.",
              "beklenen": [sayi(None, "f'(4) geri fark", d, DORT_ONDALIK, "gerçek değer 0,25")],
              "referans_yontemi": "geri fark formülü doğrudan; gerçek türev 1/(2√x)"})

    t, xk = [0, 1, 2, 3, 4], [0.0, 4.5, 16.0, 33.5, 56.0]
    hiz, ivme = (xk[3] - xk[1]) / 2, (xk[3] - 2 * xk[2] + xk[1]) / 1
    kontrol("H14", "eşit aralıklı veri", len(set(np.diff(t))) == 1, "h = 1 s")
    S.append({"id": "H14", "konu": "turev", "turler": ["sozel", "coklu"], "istenen_yontem": "merkezi_fark",
              "soru": "Bir aracın t = 0, 1, 2, 3, 4 saniyelerindeki konumları sırasıyla 0; 4,5; 16; 33,5 ve 56 metre "
                      "olarak ölçülmüştür. (a) t = 2 s anındaki hızı merkezi farkla, (b) aynı andaki ivmeyi ikinci "
                      "türev için merkezi fark formülüyle hesaplayınız.",
              "beklenen": [sayi("a", "hız (t = 2)", hiz, DORT_ONDALIK, "m/s"),
                           sayi("b", "ivme (t = 2)", ivme, DORT_ONDALIK, "m/s²")],
              "referans_yontemi": "fark formülleri ölçüm değerleriyle doğrudan"})

    e = math.exp
    ileri = lambda h: (e(1 + h) - e(1)) / h
    a1, b1 = ileri(0.1), ileri(0.05)
    oran = (a1 - e(1)) / (b1 - e(1))
    kontrol("H15", "hata oranı ≈ 2 (O(h))", 1.9 < oran < 2.1, f"oran = {oran:.4f}")
    S.append({"id": "H15", "konu": "turev", "turler": ["coklu", "hata_teshisi"], "istenen_yontem": "ileri_fark",
              "soru": "f(x) = e^x fonksiyonunun x = 1 noktasındaki türevini ileri fark formülüyle (a) h = 0,1 ve "
                      "(b) h = 0,05 için hesaplayınız. (c) Gerçek türev e olduğuna göre, h yarıya indirildiğinde "
                      "hatanın yaklaşık kaç kat azaldığını yorumlayınız.",
              "beklenen": [sayi("a", "f'(1), h=0,1", a1, DORT_ONDALIK), sayi("b", "f'(1), h=0,05", b1, DORT_ONDALIK),
                           karar("c", "yorum", "hata yaklaşık 2 kat azalır", ["ileri fark O(h)", "yaklaşık 2 kat"])],
              "referans_yontemi": "ileri fark formülü doğrudan; gerçek değer e"})
    return S


def main():
    S = sorular()
    veri = {"aciklama": "GÖRÜLMEMİŞ soru kümesi 2 (geliştirmede kullanılmadı; sorular/gorulmemis2_hesapla.py ile üretildi).",
            "dogruluk_olcutu": "sayı/vektör: |cevap − referans| ≤ mutlak_tol; karar: beklenen karar + anahtar noktalar",
            "sorular": S, "ek_kavram_sorulari": []}
    metin = json.dumps(veri, ensure_ascii=False, indent=2)
    (KLASOR / f"{AD}_set.json").write_text(metin, encoding="utf-8")
    ozet = hashlib.sha256(metin.encode("utf-8")).hexdigest()

    md = ["# Görülmemiş soru kümesi 2 (son genelleme ölçümü)", "",
          "Görülmemiş küme 1'in bulgularına göre kod düzeltildiği için o küme artık 'görülmüş' sayılır. Bu küme "
          "sistemin geliştirilmesinde KULLANILMADI: sistem deneyden önce bu sorularda hiç çalıştırılmadı ve deneyden "
          "sonra bu sorulara bakılarak kod düzeltilmeyecek.", "",
          f"Dondurma özeti (SHA-256, {AD}_set.json): `{ozet}`", "",
          "| Konu | Soru sayısı |", "|---|---|"]
    for konu in ["integral", "kok_bulma", "sabit_nokta", "dogrusal_sistem", "turev"]:
        md.append(f"| {konu} | {sum(1 for s in S if s['konu'] == konu)} |")
    md += ["", "| Tür | Soru sayısı |", "|---|---|"]
    for tur, ad in TUR_ADLARI.items():
        if tur != "kavram":
            md.append(f"| {ad} | {sum(1 for s in S if tur in s['turler'])} |")
    md.append("")
    for s in S:
        md += [f"## {s['id']} · {s['konu']} · {', '.join(TUR_ADLARI[t] for t in s['turler'])}", "", s["soru"], ""]
        for b in s["beklenen"]:
            md.append(f"- {'(' + b['sik'] + ') ' if b['sik'] else ''}**{b['ad']}**: {_goster(b)}"
                      + (f" — {b['aciklama']}" if b.get("aciklama") else ""))
        md += ["", f"*Referans:* {s['referans_yontemi']}", ""]
    md += ["## Çapraz ve adalet kontrolleri", "", "| Soru | Kontrol | Sonuç | Ayrıntı |", "|---|---|---|---|"]
    md += [f"| {sid} | {ad} | {'✓' if g else '✗'} | {ay} |" for sid, ad, g, ay in KONTROLLER]
    (KLASOR / "GORULMEMIS2_SET.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"{len(S)} görülmemiş soru yazıldı: {KLASOR / f'{AD}_set.json'}")
    print(f"SHA-256: {ozet}")
    for sid, ad, g, ay in KONTROLLER:
        print(f"  {'✓' if g else '✗'} {sid}: {ad}  [{ay}]")
    if not all(g for *_, g, _ in KONTROLLER):
        raise SystemExit("✗ Bazı kontroller BAŞARISIZ — referansları inceleyin.")
    print("✓ Bütün kontroller geçti.")


if __name__ == "__main__":
    main()
