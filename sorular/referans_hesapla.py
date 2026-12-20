"""Ortak soru kümesi ve BAĞIMSIZ referans çözümler.

Yönerge (s.3): "Beş konu grubunun her birinden en az üç örnek içeren en az 15 soru ... Kümede sözel,
doğrudan matematiksel, çok şıklı ve uygulanabilirlik/hata teşhisi soruları bulunmalıdır. Sorular ile
doğrulanmış referans çözümler teslim edilmelidir."

Bu dosya:
  1) soruları tanımlar,
  2) her sorunun referans cevabını, projenin hesaplama motorunu (numerics/) HİÇ KULLANMADAN hesaplar
     (analitik sonuç, numpy.linalg, polinom kökleri veya bu dosyadaki ayrı, kısa formüller),
  3) referansları ikinci bir yolla çapraz kontrol eder (ör. kökte |f(x)| ≈ 0, sistemde A·x = b),
  4) sorular/soru_seti.json ve sorular/SORU_SETI.md dosyalarını yazar.

Çalıştırma (proje klasöründe):  python sorular/referans_hesapla.py

Doğruluk ölçütü (deneylerde kullanılacak):
  - 'sayi' / 'vektor': |cevap − referans| ≤ mutlak_tol (vektörde her bileşen için).
      * Yönteme özgü kesin değerlerde (trapez, sonlu fark) mutlak_tol = 5e-5  → 4 ondalık basamakta eşleşme.
      * Toleransla durdurulan iterasyonlarda referans GERÇEK köktür; mutlak_tol = soruda verilen tolerans
        (yöntem toleransla durduğu için sonucun gerçek köke en fazla bu kadar uzak olması beklenir).
  - 'karar': beklenen karar (ör. 'uygulanamaz', 'yakinsamaz') ve gerekçede geçmesi gereken anahtar noktalar.
"""
import json
import math
from pathlib import Path

import numpy as np

KLASOR = Path(__file__).resolve().parent
DORT_ONDALIK = 5e-5


# ---------------------------------------------------------------- bağımsız yardımcı hesaplar
def trapez(f, a, b, n):
    """Bileşik trapez, doğrudan formülden (numpy ile). n = 1 basit trapezdir."""
    x = np.linspace(a, b, n + 1)
    y = np.array([f(t) for t in x], dtype=float)
    h = (b - a) / n
    return float(h / 2 * (y[0] + 2 * y[1:-1].sum() + y[-1]))


def ince_bisection(f, a, b, adim=200):
    """Referans için çok sıkı (≈1e-15) kök: 200 yarılama. Sorudaki yöntem/toleransla ilgisi yoktur."""
    fa = f(a)
    for _ in range(adim):
        c = (a + b) / 2
        fc = f(c)
        if fa * fc <= 0:
            b = c
        else:
            a, fa = c, fc
    return (a + b) / 2


def spektral_yaricap(A, yontem, omega=1.0):
    A = np.array(A, float)
    D, L, U = np.diag(np.diag(A)), np.tril(A, -1), np.triu(A, 1)
    if yontem == "jacobi":
        T = -np.linalg.inv(D) @ (L + U)
    elif yontem == "gauss_seidel":
        T = -np.linalg.inv(D + L) @ U
    else:
        T = np.linalg.inv(D + omega * L) @ ((1 - omega) * D - omega * U)
    return float(max(abs(np.linalg.eigvals(T))))


def sayi(sik, ad, deger, tol, aciklama=""):
    return {"sik": sik, "ad": ad, "tip": "sayi", "deger": float(deger), "mutlak_tol": tol, "aciklama": aciklama}


def vektor(sik, ad, deger, tol, aciklama=""):
    return {"sik": sik, "ad": ad, "tip": "vektor", "deger": [float(v) for v in deger], "mutlak_tol": tol,
            "aciklama": aciklama}


def karar(sik, ad, deger, anahtar, aciklama=""):
    return {"sik": sik, "ad": ad, "tip": "karar", "deger": deger, "anahtar_noktalar": anahtar,
            "aciklama": aciklama}


KONTROLLER = []   # (soru id, kontrol adı, geçti mi, ayrıntı)


def kontrol(sid, ad, gecti, ayrinti):
    KONTROLLER.append((sid, ad, bool(gecti), ayrinti))


# ---------------------------------------------------------------- sorular
def sorular():
    S = []

    # ===================== SAYISAL İNTEGRAL =====================
    f = lambda x: math.exp(-x * x)
    r = trapez(f, 0, 1, 4)
    ince = trapez(f, 0, 1, 200000)
    kontrol("I1", "n çok büyükken gerçek değere yaklaşıyor (erf ile)",
            abs(ince - math.sqrt(math.pi) / 2 * math.erf(1)) < 1e-9, f"{ince:.10f}")
    S.append({"id": "I1", "konu": "integral", "turler": ["dogrudan"], "istenen_yontem": "trapez_bilesik",
              "soru": "f(x) = e^(-x^2) fonksiyonunun [0, 1] aralığındaki integralini bileşik trapez yöntemiyle "
                      "n = 4 alarak hesaplayınız.",
              "beklenen": [sayi(None, "I(n=4)", r, DORT_ONDALIK, "bileşik trapez, h = 0.25")],
              "referans_yontemi": "trapez formülü numpy ile doğrudan; çapraz kontrol: n büyükken √π/2·erf(1)"})

    v = lambda t: 3 * t * t + 2 * t
    r8, gercek = trapez(v, 0, 4, 8), 4 ** 3 + 4 ** 2      # ∫ (3t²+2t) dt = t³ + t²
    kontrol("I2", "analitik integral", abs(trapez(v, 0, 4, 100000) - gercek) < 1e-6, f"gerçek = {gercek}")
    S.append({"id": "I2", "konu": "integral", "turler": ["sozel", "coklu"], "istenen_yontem": "trapez_bilesik",
              "soru": "Düz bir yolda hareket eden bir aracın hızı v(t) = 3t^2 + 2t (m/s) bağıntısıyla veriliyor; "
                      "t saniye cinsindendir. (a) Aracın ilk 4 saniyede aldığı yolu bileşik trapez yöntemiyle "
                      "n = 8 alt aralık kullanarak hesaplayınız. (b) Gerçek yolu analitik olarak bulup trapez "
                      "sonucunun mutlak hatasını veriniz.",
              "beklenen": [sayi("a", "yol (trapez, n=8)", r8, DORT_ONDALIK, "metre"),
                           sayi("b", "mutlak hata", abs(r8 - gercek), DORT_ONDALIK, f"gerçek yol {gercek} m")],
              "referans_yontemi": "trapez formülü numpy ile; gerçek değer analitik (t³ + t²)"})

    s = math.sin
    r1, r4, r8 = trapez(s, 0, math.pi, 1), trapez(s, 0, math.pi, 4), trapez(s, 0, math.pi, 8)
    kontrol("I3", "basit trapez sin(0)=sin(π)=0 olduğu için ~0", abs(r1) < 1e-12, f"{r1:.3e}")
    kontrol("I3", "hata oranı ≈ 4 (O(h²))", 3.9 < (2 - r4) / (2 - r8) < 4.1, f"{(2 - r4) / (2 - r8):.4f}")
    S.append({"id": "I3", "konu": "integral", "turler": ["coklu", "hata_teshisi"],
              "istenen_yontem": "trapez_basit, trapez_bilesik",
              "soru": "f(x) = sin(x) fonksiyonunun [0, π] aralığındaki integrali için (a) basit trapez, "
                      "(b) n = 4 ile bileşik trapez, (c) n = 8 ile bileşik trapez sonuçlarını hesaplayınız. "
                      "(d) Gerçek değer 2 olduğuna göre basit trapezin neden bu kadar kötü sonuç verdiğini ve "
                      "n iki katına çıkınca hatanın yaklaşık kaç kat azaldığını açıklayınız.",
              "beklenen": [sayi("a", "basit trapez", round(r1, 12), DORT_ONDALIK, "sin(0) = sin(π) = 0 → sonuç 0"),
                           sayi("b", "n = 4", r4, DORT_ONDALIK), sayi("c", "n = 8", r8, DORT_ONDALIK),
                           karar("d", "yorum", "hata yaklaşık 4 kat azalır",
                                 ["uç noktalarda fonksiyon 0", "hata O(h²)", "yaklaşık 4 kat"])],
              "referans_yontemi": "trapez formülü numpy ile; hata oranı (2−I4)/(2−I8) ile kontrol"})

    # ===================== KÖK BULMA =====================
    g = lambda x: x ** 3 - 2 * x - 5
    kok = ince_bisection(g, 2, 3)
    kontrol("K1", "np.roots ile aynı reel kök", abs(kok - max(np.roots([1, 0, -2, -5]).real)) < 1e-12, f"{kok:.12f}")
    S.append({"id": "K1", "konu": "kok_bulma", "turler": ["dogrudan"], "istenen_yontem": "newton_raphson",
              "soru": "x^3 - 2x - 5 = 0 denkleminin kökünü x0 = 2 alarak Newton-Raphson yöntemiyle 0,0001 "
                      "toleransla bulunuz.",
              "beklenen": [sayi(None, "kök", kok, 1e-4)],
              "referans_yontemi": "200 adımlık sıkı bisection; çapraz kontrol numpy.roots"})

    V = lambda r_: 4 / 3 * math.pi * r_ ** 3 - 10
    kok = ince_bisection(V, 1, 2)
    kontrol("K2", "analitik r = (30/(4π))^(1/3)", abs(kok - (30 / (4 * math.pi)) ** (1 / 3)) < 1e-12, f"{kok:.10f}")
    S.append({"id": "K2", "konu": "kok_bulma", "turler": ["sozel"], "istenen_yontem": "bisection",
              "soru": "Küresel bir su deposunun hacmi V = (4/3)·π·r^3 bağıntısıyla hesaplanır; r metre "
                      "cinsinden yarıçaptır. Deponun hacminin 10 m^3 olması için yarıçapın ne olması gerektiğini "
                      "[1, 2] metre başlangıç aralığıyla bisection yöntemini kullanarak 10^-3 toleransla bulunuz.",
              "beklenen": [sayi(None, "yarıçap r", kok, 1e-3, "metre")],
              "referans_yontemi": "sıkı bisection; çapraz kontrol analitik küp kök"})

    h = lambda x: x ** 3 - 3 * x + 1
    kokler = sorted(float(k) for k in np.roots([1, 0, -3, 1]).real)
    kok = ince_bisection(h, 0, 1)
    kontrol("K3", "f'(1) = 3·1² − 3 = 0", 3 * 1 ** 2 - 3 == 0, "x0 = 1'de teğet yatay")
    xn = 0.0
    for _ in range(20):                                   # bağımsız, kısa Newton (yalnızca hangi köke gittiğini görmek için)
        xn -= h(xn) / (3 * xn ** 2 - 3)
    kontrol("K3", "x0 = 0 Newton, [0,1]'deki köke gider", abs(kok - kokler[1]) < 1e-12 and abs(xn - kok) < 1e-12,
            f"kökler {[round(float(k), 6) for k in kokler]}")
    S.append({"id": "K3", "konu": "kok_bulma", "turler": ["hata_teshisi", "coklu"],
              "istenen_yontem": "newton_raphson",
              "soru": "f(x) = x^3 - 3x + 1 denklemi için (a) x0 = 1 başlangıç değeriyle Newton-Raphson yöntemi "
                      "uygulanabilir mi? Gerekçesini açıklayınız. (b) x0 = 0 başlangıç değeriyle Newton-Raphson "
                      "yöntemini 10^-6 toleransla uygulayarak kökü bulunuz.",
              "beklenen": [karar("a", "uygulanabilirlik", "uygulanamaz",
                                 ["f'(1) = 0", "teğet yatay", "sıfıra bölme"]),
                           sayi("b", "kök", kok, 1e-6)],
              "referans_yontemi": "f'(x) analitik; kök sıkı bisection, çapraz kontrol numpy.roots"})

    k2 = math.sqrt(2)
    kontrol("K4", "√2 kökü", abs(ince_bisection(lambda x: x * x - 2, 1, 2) - k2) < 1e-14, f"{k2:.12f}")
    S.append({"id": "K4", "konu": "kok_bulma", "turler": ["coklu"],
              "istenen_yontem": "secant, regula_falsi, muller",
              "soru": "x^2 - 2 = 0 denkleminin pozitif kökünü (a) x0 = 1, x1 = 2 başlangıç değerleriyle Secant, "
                      "(b) [1, 2] aralığında Regula Falsi, (c) x0 = 0, x1 = 1, x2 = 2 değerleriyle Müller "
                      "yöntemiyle 10^-6 toleransla bulunuz. Yöntemleri iterasyon sayısı bakımından "
                      "karşılaştırınız.",
              "beklenen": [sayi("a", "kök (Secant)", k2, 1e-6), sayi("b", "kök (Regula Falsi)", k2, 1e-6),
                           sayi("c", "kök (Müller)", k2, 1e-6)],
              "referans_yontemi": "analitik √2"})

    # ===================== SABİT NOKTA =====================
    kok = ince_bisection(lambda x: x - math.cos(x), 0, 1)
    kontrol("S1", "cos(x*) = x*", abs(math.cos(kok) - kok) < 1e-14, f"{kok:.12f}")
    S.append({"id": "S1", "konu": "sabit_nokta", "turler": ["dogrudan"], "istenen_yontem": "sabit_nokta",
              "soru": "x = cos(x) denklemini sabit nokta iterasyonuyla x0 = 1 alarak 10^-4 toleransla çözünüz.",
              "beklenen": [sayi(None, "sabit nokta x*", kok, 1e-4)],
              "referans_yontemi": "x − cos x = 0 için sıkı bisection; çapraz kontrol cos(x*) = x*"})

    kontrol("S2", "g1(x) = x² − 2 için |g1'(2)| = 4 > 1", abs(2 * 2) > 1, "ıraksar")
    kontrol("S2", "g2(x) = √(x+2) için |g2'(2)| = 1/4 < 1", abs(1 / (2 * math.sqrt(4))) < 1, "yakınsar")
    S.append({"id": "S2", "konu": "sabit_nokta", "turler": ["hata_teshisi", "coklu"],
              "istenen_yontem": "sabit_nokta",
              "soru": "x^2 - x - 2 = 0 denkleminin x = 2 kökü sabit nokta iterasyonuyla aranacaktır. "
                      "(a) x = x^2 - 2 düzenlemesiyle x0 = 2,5 başlangıç değerinden iterasyon yakınsar mı? "
                      "Yakınsama koşuluyla gerekçelendiriniz. (b) x = √(x + 2) düzenlemesiyle x0 = 2,5 alarak "
                      "10^-5 toleransla kökü bulunuz.",
              "beklenen": [karar("a", "yakınsama", "yakinsamaz", ["g'(x) = 2x", "|g'(2)| = 4 > 1", "ıraksar"]),
                           sayi("b", "sabit nokta", 2.0, 1e-5)],
              "referans_yontemi": "analitik kök x = 2; yakınsama |g'(x*)| ile"})

    x_, y_ = 1.0, 1.0
    kontrol("S3", "(1, 1) iki denklemi de sağlıyor",
            abs(x_ ** 2 - 10 * x_ + y_ ** 2 + 8) < 1e-14 and abs(x_ * y_ ** 2 + x_ - 10 * y_ + 8) < 1e-14, "artık 0")
    S.append({"id": "S3", "konu": "sabit_nokta", "turler": ["dogrudan"], "istenen_yontem": "sabit_nokta_sistem",
              "soru": "x^2 - 10x + y^2 + 8 = 0 ve x·y^2 + x - 10y + 8 = 0 doğrusal olmayan sistemini "
                      "x = (x^2 + y^2 + 8)/10, y = (x·y^2 + x + 8)/10 düzenlemesiyle, (x0, y0) = (0, 0) "
                      "başlangıcından sabit nokta iterasyonu ile 10^-5 toleransla çözünüz.",
              "beklenen": [vektor(None, "(x, y)", [x_, y_], 1e-5)],
              "referans_yontemi": "analitik çözüm (1, 1), denklemlere yerine koyarak kontrol"})

    # ===================== DOĞRUSAL SİSTEMLER =====================
    A = [[10, -1, 2, 0], [-1, 11, -1, 3], [2, -1, 10, -1], [0, 3, -1, 8]]
    b = [6, 25, -11, 15]
    x = np.linalg.solve(A, b)
    kontrol("D1", "A·x = b", np.allclose(np.array(A) @ x, b), f"x = {np.round(x, 10).tolist()}")
    kontrol("D1", "Jacobi yakınsar (ρ < 1)", spektral_yaricap(A, "jacobi") < 1, f"ρ = {spektral_yaricap(A, 'jacobi'):.4f}")
    S.append({"id": "D1", "konu": "dogrusal_sistem", "turler": ["dogrudan"], "istenen_yontem": "jacobi",
              "soru": "10x1 - x2 + 2x3 = 6, -x1 + 11x2 - x3 + 3x4 = 25, 2x1 - x2 + 10x3 - x4 = -11, "
                      "3x2 - x3 + 8x4 = 15 sistemini Jacobi yöntemiyle, sıfır başlangıç vektörü ve 10^-4 "
                      "toleransla çözünüz.",
              "beklenen": [vektor(None, "(x1, x2, x3, x4)", x, 1e-4)],
              "referans_yontemi": "numpy.linalg.solve (doğrudan çözüm); A·x = b kontrolü"})

    A = [[5, 1, 1], [1, 4, 1], [1, 1, 6]]
    b = [10, 12, 21]
    x = np.linalg.solve(A, b)
    kontrol("D2", "A·x = b", np.allclose(np.array(A) @ x, b), f"x = {np.round(x, 10).tolist()}")
    S.append({"id": "D2", "konu": "dogrusal_sistem", "turler": ["sozel"], "istenen_yontem": "gauss_seidel",
              "soru": "Bir fabrika üç ürün üretmektedir; x, y ve z bu ürünlerin günlük üretim miktarlarıdır "
                      "(ton). Kesim tezgâhı için 5x + y + z = 10 saat, montaj hattı için x + 4y + z = 12 saat, "
                      "paketleme için x + y + 6z = 21 saat tam olarak kullanılmaktadır. Günlük üretim "
                      "miktarlarını Gauss-Seidel yöntemiyle, sıfır başlangıç vektörü ve 10^-4 toleransla bulunuz.",
              "beklenen": [vektor(None, "(x, y, z)", x, 1e-4, "ton")],
              "referans_yontemi": "numpy.linalg.solve; A·x = b kontrolü"})

    A1 = [[1, 2], [3, 1]]
    A2 = [[3, 1], [1, 2]]
    x = np.linalg.solve(A2, [4, 3])
    kontrol("D3", "ilk sırada Jacobi ıraksar (ρ > 1)", spektral_yaricap(A1, "jacobi") > 1,
            f"ρ = {spektral_yaricap(A1, 'jacobi'):.4f}")
    kontrol("D3", "sıra değişince yakınsar (ρ < 1)", spektral_yaricap(A2, "jacobi") < 1,
            f"ρ = {spektral_yaricap(A2, 'jacobi'):.4f}")
    S.append({"id": "D3", "konu": "dogrusal_sistem", "turler": ["hata_teshisi", "coklu"],
              "istenen_yontem": "jacobi",
              "soru": "x + 2y = 3 ve 3x + y = 4 sistemi Jacobi yöntemiyle çözülecektir. (a) Denklemler bu "
                      "sırayla kullanılırsa sıfır başlangıçtan Jacobi iterasyonu yakınsar mı? Gerekçelendiriniz. "
                      "(b) Gerekirse denklemlerin sırasını değiştirerek sistemi Jacobi yöntemiyle 10^-5 "
                      "toleransla çözünüz.",
              "beklenen": [karar("a", "yakınsama", "yakinsamaz",
                                 ["köşegen baskın değil", "spektral yarıçap > 1", "ıraksar"]),
                           vektor("b", "(x, y)", x, 1e-5, "sıra değiştirince köşegen baskın")],
              "referans_yontemi": "numpy.linalg.solve; spektral yarıçap numpy.linalg.eigvals ile"})

    A = [[4, 3, 0], [3, 4, -1], [0, -1, 4]]
    b = [24, 30, -24]
    x = np.linalg.solve(A, b)
    kontrol("D4", "A·x = b", np.allclose(np.array(A) @ x, b), f"x = {np.round(x, 10).tolist()}")
    kontrol("D4", "SOR ω=1.25 yakınsar", spektral_yaricap(A, "sor", 1.25) < 1,
            f"ρ = {spektral_yaricap(A, 'sor', 1.25):.4f}")
    S.append({"id": "D4", "konu": "dogrusal_sistem", "turler": ["dogrudan"], "istenen_yontem": "sor",
              "soru": "4x1 + 3x2 = 24, 3x1 + 4x2 - x3 = 30, -x2 + 4x3 = -24 sistemini SOR yöntemiyle "
                      "ω = 1,25 alarak, (1, 1, 1) başlangıç vektörü ve 10^-5 toleransla çözünüz.",
              "beklenen": [vektor(None, "(x1, x2, x3)", x, 1e-5)],
              "referans_yontemi": "numpy.linalg.solve; A·x = b kontrolü"})

    # ===================== SAYISAL TÜREV =====================
    d = (math.sin(1.1) - math.sin(0.9)) / 0.2
    kontrol("E1", "gerçek türev cos(1)'e O(h²) yakınlıkta", abs(d - math.cos(1)) < 0.01, f"hata {abs(d - math.cos(1)):.2e}")
    S.append({"id": "E1", "konu": "turev", "turler": ["dogrudan"], "istenen_yontem": "merkezi fark",
              "soru": "f(x) = sin(x) fonksiyonunun x = 1 noktasındaki birinci türevini merkezi fark formülüyle "
                      "h = 0,1 alarak hesaplayınız ve gerçek değerle karşılaştırınız.",
              "beklenen": [sayi(None, "f'(1) ≈", d, DORT_ONDALIK, f"gerçek cos(1) = {math.cos(1):.7f}")],
              "referans_yontemi": "merkezi fark formülü doğrudan; gerçek değer analitik cos(1)"})

    t = [0, 1, 2, 3, 4]
    xt = [2 * u ** 2 + 0.5 * u ** 3 for u in t]          # tablo: 0, 2.5, 12, 31.5, 64
    merkezi, ileri, geri = (xt[3] - xt[1]) / 2, xt[1] - xt[0], xt[4] - xt[3]
    kontrol("E2", "tablo değerleri", xt == [0, 2.5, 12.0, 31.5, 64.0], str(xt))
    S.append({"id": "E2", "konu": "turev", "turler": ["sozel", "coklu"], "istenen_yontem": "ileri, geri, merkezi fark",
              "soru": "Bir aracın konumu ölçülmüş ve şu tablo elde edilmiştir: t (s) = 0, 1, 2, 3, 4; "
                      "x (m) = 0; 2,5; 12; 31,5; 64. (a) t = 2 s anındaki hızı merkezi farkla, (b) t = 0 s "
                      "anındaki hızı ileri farkla, (c) t = 4 s anındaki hızı geri farkla hesaplayınız.",
              "beklenen": [sayi("a", "v(2) merkezi", merkezi, DORT_ONDALIK, "m/s"),
                           sayi("b", "v(0) ileri", ileri, DORT_ONDALIK, "m/s"),
                           sayi("c", "v(4) geri", geri, DORT_ONDALIK, "m/s")],
              "referans_yontemi": "fark formülleri tablodan doğrudan"})

    d1 = (math.exp(0.1) - 2 + math.exp(-0.1)) / 0.1 ** 2
    d2 = (math.exp(0.01) - 2 + math.exp(-0.01)) / 0.01 ** 2
    kontrol("E3", "hata oranı ≈ 100 (O(h²), h 10 kat küçüldü)", 95 < (d1 - 1) / (d2 - 1) < 105,
            f"{(d1 - 1) / (d2 - 1):.2f}")
    S.append({"id": "E3", "konu": "turev", "turler": ["coklu", "hata_teshisi"],
              "istenen_yontem": "merkezi fark (ikinci türev)",
              "soru": "f(x) = e^x fonksiyonunun x = 0 noktasındaki ikinci türevini merkezi fark formülüyle "
                      "(a) h = 0,1 ve (b) h = 0,01 için hesaplayınız. (c) Gerçek değer 1 olduğuna göre iki "
                      "sonucun hatalarını karşılaştırıp hata mertebesini yorumlayınız.",
              "beklenen": [sayi("a", "f''(0), h=0.1", d1, DORT_ONDALIK),
                           # Gerçek değer 1 ile fark yalnızca 8,3e-6: 5e-5 toleransı "1" cevabını da doğru
                           # sayardı (deneyde Gemma'nın "1.0"ı böyle doğru sayıldı). Bu yüzden 1e-6.
                           sayi("b", "f''(0), h=0.01", d2, 1e-6),
                           karar("c", "yorum", "hata yaklaşık 100 kat azalır",
                                 ["kesme hatası O(h²)", "h 10 kat küçülünce hata ~100 kat azalır"])],
              "referans_yontemi": "ikinci türev merkezi fark formülü doğrudan; gerçek değer e^0 = 1"})
    return S


EK_KAVRAM = [
    {"id": "C1", "konu": "kavram_aciklama", "turler": ["kavram"], "soru": "Newton yöntemi ne zaman yakınsamaz?",
     "beklenen": [karar(None, "açıklama", "", ["f'(x) = 0 / teğet yatay", "kötü başlangıç değeri",
                                               "ıraksama veya döngü"])]},
    {"id": "C2", "konu": "kavram_aciklama", "turler": ["kavram"],
     "soru": "Jacobi ile Gauss-Seidel arasındaki fark nedir?",
     "beklenen": [karar(None, "açıklama", "", ["Jacobi yalnızca önceki iterasyonun değerlerini kullanır",
                                               "Gauss-Seidel yeni değeri hemen kullanır",
                                               "Gauss-Seidel genellikle daha hızlı"])]},
    {"id": "C3", "konu": "kavram_aciklama", "turler": ["kavram"],
     "soru": "Kesme hatası ile yuvarlama hatası farkı nedir?",
     "beklenen": [karar(None, "açıklama", "", ["kesme: formülün/serinin kesilmesi, h küçüldükçe azalır",
                                               "yuvarlama: sınırlı basamak, h küçüldükçe artar",
                                               "optimum h vardır"])]},
]

TUR_ADLARI = {"dogrudan": "doğrudan matematiksel", "sozel": "sözel", "coklu": "çok şıklı",
              "hata_teshisi": "uygulanabilirlik / hata teşhisi", "kavram": "kavram"}


def _goster(b):
    if b["tip"] == "sayi":
        return f"{b['deger']:.10g} (±{b['mutlak_tol']:g})"
    if b["tip"] == "vektor":
        return "(" + ", ".join(f"{v:.8g}" for v in b["deger"]) + f") (±{b['mutlak_tol']:g})"
    return f"{b['deger']} — anahtar: " + "; ".join(b["anahtar_noktalar"]) if b["deger"] else \
        "anahtar: " + "; ".join(b["anahtar_noktalar"])


def main():
    S = sorular()
    veri = {"aciklama": "Ortak soru kümesi ve bağımsız referans çözümler (sorular/referans_hesapla.py ile üretildi).",
            "dogruluk_olcutu": "sayı/vektör: |cevap − referans| ≤ mutlak_tol; karar: beklenen karar + anahtar noktalar",
            "sorular": S, "ek_kavram_sorulari": EK_KAVRAM}
    (KLASOR / "soru_seti.json").write_text(json.dumps(veri, ensure_ascii=False, indent=2), encoding="utf-8")

    md = ["# Ortak soru kümesi ve referans çözümler", "",
          "Bu dosya `sorular/referans_hesapla.py` tarafından otomatik üretilir; elle düzenlemeyin.", "",
          "Referanslar hesaplama motorundan (`numerics/`) **bağımsız** hesaplanmış ve ikinci bir yolla "
          "çapraz kontrol edilmiştir.", "",
          "| Konu | Soru sayısı |", "|---|---|"]
    for konu in ["integral", "kok_bulma", "sabit_nokta", "dogrusal_sistem", "turev"]:
        md.append(f"| {konu} | {sum(1 for s in S if s['konu'] == konu)} |")
    md += ["", "| Tür | Soru sayısı |", "|---|---|"]
    for tur, ad in TUR_ADLARI.items():
        if tur != "kavram":
            md.append(f"| {ad} | {sum(1 for s in S if tur in s['turler'])} |")
    md.append("")
    for s in S + EK_KAVRAM:
        md += [f"## {s['id']} · {s['konu']} · {', '.join(TUR_ADLARI[t] for t in s['turler'])}", "",
               s["soru"], ""]
        for b in s["beklenen"]:
            md.append(f"- {'(' + b['sik'] + ') ' if b['sik'] else ''}**{b['ad']}**: {_goster(b)}"
                      + (f" — {b['aciklama']}" if b.get("aciklama") else ""))
        if s.get("referans_yontemi"):
            md += ["", f"*Referans:* {s['referans_yontemi']}"]
        md.append("")
    md += ["## Çapraz kontroller", "", "| Soru | Kontrol | Sonuç | Ayrıntı |", "|---|---|---|---|"]
    md += [f"| {sid} | {ad} | {'✓' if g else '✗'} | {ay} |" for sid, ad, g, ay in KONTROLLER]
    (KLASOR / "SORU_SETI.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"{len(S)} soru (+{len(EK_KAVRAM)} ek kavram sorusu) yazıldı: {KLASOR / 'soru_seti.json'}")
    for sid, ad, g, ay in KONTROLLER:
        print(f"  {'✓' if g else '✗'} {sid}: {ad}  [{ay}]")
    if not all(g for *_, g, _ in KONTROLLER):
        raise SystemExit("✗ Bazı çapraz kontroller BAŞARISIZ — referansları inceleyin.")
    print("✓ Bütün çapraz kontroller geçti.")


if __name__ == "__main__":
    main()
