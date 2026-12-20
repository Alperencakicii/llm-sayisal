"""GÖRÜLMEMİŞ soru kümesi (held-out) ve bağımsız referans çözümler.

Amaç: Sistemin düzeltmeleri sorular/soru_seti.json'daki 17 soruya bakılarak yapıldı. Başarının YENİ sorulara
taşınıp taşınmadığını ölçmek için bu küme geliştirmede KULLANILMAZ:
  - sistem bu sorularda deneyden önce hiç çalıştırılmadı,
  - deneyden sonra bu sorulara bakarak kod DÜZELTİLMEZ (düzeltilirse küme artık 'görülmemiş' sayılmaz;
    yeni bir görülmemiş küme gerekir),
  - dosyanın SHA-256 özeti GORULMEMIS_SET.md'ye yazılır: sonradan değiştirilmediği gösterilebilir.

Sorular bilerek eski kümeden farklı yazıldı: 'ε / hassasiyet' gibi farklı tolerans sözcükleri, 'n = …' yerine
'6 eşit parçaya bölerek' veya 'h = 0,25', 'g(x) = …' biçiminde iterasyon fonksiyonu, x dışındaki değişken
adları (p, a/b/c, I1/I2/I3), '=' işaretsiz ölçüm tablosu, 'yerini değiştirip' gibi farklı ifadeler.

Referanslar projenin hesaplama motorunu (numerics/) KULLANMADAN hesaplanır ve ikinci bir yolla kontrol
edilir. Ayrıca tolerans kalemlerinde 'yöntemi doğru uygulayan biri, toleransla durunca gerçek köke tolerans
kadar yakın olur mu?' kontrolü bağımsız, kısa bir uygulamayla yapılır (ölçütün adil olduğunu göstermek için).

Çalıştırma (proje klasöründe):  python sorular/gorulmemis_hesapla.py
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

KLASOR = Path(__file__).resolve().parent


# ---------------------------------------------------------------- adalet kontrolleri için kısa uygulamalar
def durdur_sekant(f, x0, x1, tol):
    for _ in range(200):
        x2 = x1 - f(x1) * (x1 - x0) / (f(x1) - f(x0))
        if abs(x2 - x1) < tol:
            return x2
        x0, x1 = x1, x2
    return x1


def durdur_newton(f, df, x0, tol):
    for _ in range(200):
        x1 = x0 - f(x0) / df(x0)
        if abs(x1 - x0) < tol:
            return x1
        x0 = x1
    return x0


def durdur_bisection(f, a, b, tol):
    while (b - a) / 2 >= tol:
        c = (a + b) / 2
        if f(a) * f(c) <= 0:
            b = c
        else:
            a = c
    return (a + b) / 2


def durdur_sabit(g, x0, tol):
    x0 = np.atleast_1d(np.array(x0, float))
    for _ in range(1000):
        x1 = np.atleast_1d(np.array(g(x0), float))
        if np.max(np.abs(x1 - x0)) < tol:
            return x1
        x0 = x1
    return x0


def durdur_iteratif(A, b, tol, yontem):
    A, b = np.array(A, float), np.array(b, float)
    x = np.zeros(len(b))
    for _ in range(1000):
        y = x.copy()
        for i in range(len(b)):
            kaynak = x if yontem == "jacobi" else y
            y[i] = (b[i] - sum(A[i, j] * kaynak[j] for j in range(len(b)) if j != i)) / A[i, i]
        if np.max(np.abs(y - x)) < tol:
            return y
        x = y
    return x


def adil(sid, ad, yaklasik, gercek, tol):
    hata = float(np.max(np.abs(np.atleast_1d(yaklasik) - np.atleast_1d(gercek))))
    kontrol(sid, f"tolerans ölçütü adil ({ad}: durunca hata ≤ tol)", hata <= tol, f"hata {hata:.2e} ≤ {tol:g}")


# ---------------------------------------------------------------- sorular
def sorular():
    S = []

    # ===================== SAYISAL İNTEGRAL =====================
    Q = lambda t: 20 + 4 * t - 0.3 * t * t
    r = trapez(Q, 0, 6, 6)
    gercek = 20 * 6 + 2 * 36 - 0.1 * 216
    kontrol("G1", "trapez hatası formülü: I − T = −(b−a)h²f''/12 = 0,3", abs((gercek - r) - 0.3) < 1e-12, f"T = {r}")
    S.append({"id": "G1", "konu": "integral", "turler": ["sozel"], "istenen_yontem": "trapez_bilesik",
              "soru": "Bir depoya t dakika boyunca Q(t) = 20 + 4t − 0,3t^2 litre/dakika debiyle su akmaktadır. "
                      "0 ile 6. dakikalar arasında depoya giren toplam su miktarını, zaman aralığını 6 eşit "
                      "parçaya bölerek trapez kuralıyla yaklaşık olarak hesaplayınız.",
              "beklenen": [sayi(None, "toplam su (trapez, n=6)", r, DORT_ONDALIK, "litre; gerçek değer 170,4")],
              "referans_yontemi": "trapez formülü numpy ile; çapraz kontrol: analitik integral ve trapez hata formülü"})

    r = trapez(math.log, 1, 2, 4)
    gercek = 2 * math.log(2) - 1
    kontrol("G2", "n büyükken analitik değere (2ln2 − 1) yaklaşıyor",
            abs(trapez(math.log, 1, 2, 200000) - gercek) < 1e-9, f"T(h=0,25) = {r:.10f}")
    S.append({"id": "G2", "konu": "integral", "turler": ["dogrudan"], "istenen_yontem": "trapez_bilesik",
              "soru": "ln(x) fonksiyonunun 1'den 2'ye kadar integralini h = 0,25 adım uzunluğu ile bileşik "
                      "trapez kuralını kullanarak hesaplayınız.",
              "beklenen": [sayi(None, "I (h=0,25 → n=4)", r, DORT_ONDALIK)],
              "referans_yontemi": "trapez formülü numpy ile; analitik değer 2·ln2 − 1"})

    g = lambda x: 1 / (1 + x * x)
    r2, r4 = trapez(g, 0, 1, 2), trapez(g, 0, 1, 4)
    oran = (math.pi / 4 - r2) / (math.pi / 4 - r4)
    kontrol("G3", "hata oranı ≈ 4", 3.5 < oran < 4.5, f"oran = {oran:.4f}")
    S.append({"id": "G3", "konu": "integral", "turler": ["coklu", "hata_teshisi"], "istenen_yontem": "trapez_bilesik",
              "soru": "g(x) = 1/(1 + x^2) fonksiyonu için [0, 1] aralığında (a) n = 2 ve (b) n = 4 alarak bileşik "
                      "trapez kuralını uygulayınız. (c) Gerçek değer π/4 olduğuna göre iki sonucun mutlak hatalarını "
                      "bulup alt aralık sayısı iki katına çıkınca hatanın yaklaşık kaç kat azaldığını yorumlayınız.",
              "beklenen": [sayi("a", "n = 2", r2, DORT_ONDALIK), sayi("b", "n = 4", r4, DORT_ONDALIK),
                           karar("c", "yorum", "hata yaklaşık 4 kat azalır", ["hata O(h²)", "yaklaşık 4 kat"])],
              "referans_yontemi": "trapez formülü numpy ile; gerçek değer π/4; hata oranı kontrolü"})

    # ===================== KÖK BULMA =====================
    f = lambda x: math.exp(-x) - x
    kok = ince_bisection(f, 0, 1)
    kontrol("G4", "|f(kök)| ≈ 0", abs(f(kok)) < 1e-14, f"{kok:.12f}")
    adil("G4", "sekant", durdur_sekant(f, 0, 1, 1e-6), kok, 1e-6)
    S.append({"id": "G4", "konu": "kok_bulma", "turler": ["dogrudan"], "istenen_yontem": "secant",
              "soru": "e^(-x) = x denkleminin kökünü x0 = 0 ve x1 = 1 başlangıç değerleriyle sekant yöntemini "
                      "kullanarak 10^-6 hassasiyetle bulunuz.",
              "beklenen": [sayi(None, "kök", kok, 1e-6)],
              "referans_yontemi": "200 adımlık sıkı bisection; |f| ≈ 0 kontrolü"})

    K = lambda q: -q ** 3 + 6 * q ** 2 + 15 * q - 40
    kok = ince_bisection(K, 1, 3)
    kokler = sorted(v.real for v in np.roots([-1, 6, 15, -40]) if abs(v.imag) < 1e-12)
    kontrol("G5", "[1, 3]'teki tek kök numpy.roots ile aynı",
            sum(1 <= v <= 3 for v in kokler) == 1 and min(abs(v - kok) for v in kokler) < 1e-10, f"{kok:.10f}")
    adil("G5", "ikiye bölme", durdur_bisection(K, 1, 3, 1e-3), kok, 1e-3)
    S.append({"id": "G5", "konu": "kok_bulma", "turler": ["sozel"], "istenen_yontem": "bisection",
              "soru": "Bir şirketin kârı K(q) = −q^3 + 6q^2 + 15q − 40 (bin TL) bağıntısıyla veriliyor; q üretim "
                      "miktarıdır (bin adet). Kârın sıfır olduğu başa baş üretim miktarını, 1 ile 3 bin adet arasında "
                      "ikiye bölme yöntemiyle 0,001 toleransla bulunuz.",
              "beklenen": [sayi(None, "başa baş q", kok, 1e-3, "bin adet")],
              "referans_yontemi": "200 adımlık sıkı bisection; çapraz kontrol numpy.roots"})

    h = lambda x: x ** 3 - 3 * x ** 2 + 2
    dh = lambda x: 3 * x ** 2 - 6 * x
    kok = 1 + math.sqrt(3)
    kontrol("G6", "f'(2) = 0 (Newton tanımsız)", dh(2) == 0, "f'(2) = 12 − 12")
    kontrol("G6", "kök 1 + √3, |f| ≈ 0", abs(h(kok)) < 1e-12, f"{kok:.12f}")
    newton = durdur_newton(h, dh, 2.5, 1e-6)
    kontrol("G6", "x0 = 2,5'ten Newton 1 + √3'e gidiyor", abs(newton - kok) < 1e-6, f"{newton:.12f}")
    adil("G6", "Newton", newton, kok, 1e-6)
    S.append({"id": "G6", "konu": "kok_bulma", "turler": ["coklu", "hata_teshisi"], "istenen_yontem": "newton_raphson",
              "soru": "f(x) = x^3 − 3x^2 + 2 fonksiyonu için (a) x0 = 2 başlangıç değeriyle Newton-Raphson yöntemi "
                      "uygulanabilir mi? Nedenini açıklayınız. (b) x0 = 2,5 alarak Newton-Raphson yöntemiyle kökü "
                      "10^-6 toleransla bulunuz.",
              "beklenen": [karar("a", "uygulanabilirlik", "uygulanamaz", ["f'(2) = 0", "teğet yatay", "sıfıra bölme"]),
                           sayi("b", "kök", kok, 1e-6, "1 + √3")],
              "referans_yontemi": "analitik: f = (x − 1)(x² − 2x − 2) → 1 + √3; f'(2) = 0"})

    # ===================== SABİT NOKTA =====================
    g = lambda x: 2 * math.sin(x)
    kok = ince_bisection(lambda x: x - 2 * math.sin(x), 1, 3)
    kontrol("G7", "|g'(kök)| < 1 (yakınsar)", abs(2 * math.cos(kok)) < 1, f"x* = {kok:.10f}, g' = {2 * math.cos(kok):.3f}")
    adil("G7", "sabit nokta", durdur_sabit(lambda v: 2 * np.sin(v), [2.0], 1e-5), kok, 1e-5)
    S.append({"id": "G7", "konu": "sabit_nokta", "turler": ["dogrudan"], "istenen_yontem": "sabit_nokta",
              "soru": "x − 2·sin(x) = 0 denkleminin pozitif kökünü g(x) = 2·sin(x) iterasyon fonksiyonunu kullanarak "
                      "x₀ = 2 başlangıcından sabit nokta yöntemiyle 10^-5 toleransla bulunuz.",
              "beklenen": [sayi(None, "x*", kok, 1e-5)],
              "referans_yontemi": "200 adımlık sıkı bisection (x − 2sin x); |g'(x*)| < 1 kontrolü"})

    kok = math.sqrt(11)
    gp = -10 / (kok + 1) ** 2
    kontrol("G8", "p = √11 denklemi sağlıyor", abs(kok - (10 / (kok + 1) + 1)) < 1e-14, f"{kok:.10f}")
    kontrol("G8", "|g'(p*)| < 1 (yakınsar)", abs(gp) < 1, f"g'(p*) = {gp:.4f}")
    adil("G8", "sabit nokta", durdur_sabit(lambda v: 10 / (v + 1) + 1, [2.0], 1e-4), kok, 1e-4)
    S.append({"id": "G8", "konu": "sabit_nokta", "turler": ["sozel", "coklu", "hata_teshisi"], "istenen_yontem": "sabit_nokta",
              "soru": "Bir piyasa modelinde denge fiyatı p, p = 10/(p + 1) + 1 bağıntısını sağlamaktadır. (a) Bu "
                      "düzenlemeyle p₀ = 2 başlangıcından sabit nokta iterasyonu yakınsar mı? Türev koşuluyla "
                      "gerekçelendiriniz. (b) Denge fiyatını 10^-4 toleransla bulunuz.",
              "beklenen": [karar("a", "yakınsama", "yakinsar", ["g'(p) = −10/(p + 1)²", "|g'| < 1", "yakınsar"]),
                           sayi("b", "p*", kok, 1e-4, "√11")],
              "referans_yontemi": "analitik: (p − 1)(p + 1) = 10 → p = √11"})

    G = lambda v: np.array([0.5 * math.cos(v[1]), 0.5 * math.sin(v[0])])
    x = np.zeros(2)
    for _ in range(500):
        x = G(x)
    kontrol("G9", "çözüm denklemleri sağlıyor", float(np.max(np.abs(G(x) - x))) < 1e-15, f"({x[0]:.10f}, {x[1]:.10f})")
    adil("G9", "sabit nokta sistemi", durdur_sabit(G, [0.0, 0.0], 1e-6), x, 1e-6)
    S.append({"id": "G9", "konu": "sabit_nokta", "turler": ["dogrudan"], "istenen_yontem": "sabit_nokta_sistem",
              "soru": "x = 0,5·cos(y) ve y = 0,5·sin(x) sistemini (x0, y0) = (0, 0) başlangıcından sabit nokta "
                      "iterasyonu ile 10^-6 toleransla çözünüz.",
              "beklenen": [vektor(None, "(x, y)", x, 1e-6)],
              "referans_yontemi": "500 iterasyon (daralma katsayısı ≤ 0,5); kalıntı ≈ 0 kontrolü"})

    # ===================== DOĞRUSAL SİSTEM =====================
    A, b = [[8, 1, -1], [1, -7, 2], [2, 1, 9]], [8, -4, 12]
    x = np.linalg.solve(A, b)
    kontrol("G10", "A·x = b", np.allclose(np.dot(A, x), b), np.round(x, 10).tolist())
    kontrol("G10", "Gauss-Seidel ρ < 1", spektral_yaricap(A, "gauss_seidel") < 1, f"ρ = {spektral_yaricap(A, 'gauss_seidel'):.4f}")
    adil("G10", "Gauss-Seidel", durdur_iteratif(A, b, 1e-5, "gauss_seidel"), x, 1e-5)
    S.append({"id": "G10", "konu": "dogrusal_sistem", "turler": ["dogrudan"], "istenen_yontem": "gauss_seidel",
              "soru": "Aşağıdaki sistemi Gauss-Seidel yöntemiyle, başlangıç vektörünü (0, 0, 0) alarak 10^-5 "
                      "toleransla çözünüz: 8a + b − c = 8;  a − 7b + 2c = −4;  2a + b + 9c = 12.",
              "beklenen": [vektor(None, "(a, b, c)", x, 1e-5)],
              "referans_yontemi": "numpy.linalg.solve; A·x = b kontrolü"})

    A, b = [[6, -2, 0], [-2, 7, -3], [0, -3, 8]], [10, 0, 5]
    x = np.linalg.solve(A, b)
    kontrol("G11", "A·x = b", np.allclose(np.dot(A, x), b), np.round(x, 10).tolist())
    kontrol("G11", "Jacobi ρ < 1", spektral_yaricap(A, "jacobi") < 1, f"ρ = {spektral_yaricap(A, 'jacobi'):.4f}")
    adil("G11", "Jacobi", durdur_iteratif(A, b, 1e-4, "jacobi"), x, 1e-4)
    S.append({"id": "G11", "konu": "dogrusal_sistem", "turler": ["sozel"], "istenen_yontem": "jacobi",
              "soru": "Bir elektrik devresinde I1, I2 ve I3 akımları (amper) şu denklemleri sağlamaktadır: "
                      "6·I1 − 2·I2 = 10, −2·I1 + 7·I2 − 3·I3 = 0, −3·I2 + 8·I3 = 5. Akımları Jacobi yöntemiyle, "
                      "sıfır başlangıç vektörüyle ve 10^-4 toleransla bulunuz.",
              "beklenen": [vektor(None, "(I1, I2, I3)", x, 1e-4, "amper")],
              "referans_yontemi": "numpy.linalg.solve; A·x = b kontrolü"})

    A, b = [[2, 5], [4, -1]], [7, 3]
    x = np.linalg.solve(A, b)
    rho = spektral_yaricap(A, "gauss_seidel")
    A2, b2 = [[4, -1], [2, 5]], [3, 7]
    kontrol("G12", "verilen sırada Gauss-Seidel ρ ≥ 1 (ıraksar)", rho >= 1, f"ρ = {rho:.3f}")
    kontrol("G12", "yer değiştirince ρ < 1", spektral_yaricap(A2, "gauss_seidel") < 1,
            f"ρ = {spektral_yaricap(A2, 'gauss_seidel'):.3f}")
    adil("G12", "Gauss-Seidel (yer değiştirilmiş)", durdur_iteratif(A2, b2, 1e-5, "gauss_seidel"), x, 1e-5)
    S.append({"id": "G12", "konu": "dogrusal_sistem", "turler": ["coklu", "hata_teshisi"], "istenen_yontem": "gauss_seidel",
              "soru": "2x + 5y = 7 ve 4x − y = 3 sistemi verilmiştir. (a) Denklemler verildiği sırayla kullanılırsa "
                      "sıfır başlangıçtan Gauss-Seidel iterasyonu yakınsar mı? Gerekçelendiriniz. (b) Denklemlerin "
                      "yerini değiştirip sistemi Gauss-Seidel yöntemiyle 10^-5 toleransla çözünüz.",
              "beklenen": [karar("a", "yakınsama", "yakinsamaz", ["köşegen baskın değil", "ρ > 1", "ıraksar"]),
                           vektor("b", "(x, y)", x, 1e-5)],
              "referans_yontemi": "numpy.linalg.solve; spektral yarıçaplar"})

    # ===================== SAYISAL TÜREV =====================
    f = lambda x: x * math.log(x)
    d = (f(2.05) - f(2)) / 0.05
    kontrol("G13", "ileri fark gerçek türeve (ln2 + 1) O(h) yakın", abs(d - (math.log(2) + 1)) < 0.05 * 0.5, f"D = {d:.10f}")
    S.append({"id": "G13", "konu": "turev", "turler": ["dogrudan"], "istenen_yontem": "ileri_fark",
              "soru": "f(x) = x·ln(x) fonksiyonunun x = 2 noktasındaki türevini ileri fark formülüyle h = 0,05 "
                      "alarak hesaplayınız.",
              "beklenen": [sayi(None, "f'(2) ileri fark", d, DORT_ONDALIK, "gerçek değer ln2 + 1")],
              "referans_yontemi": "ileri fark formülü doğrudan; gerçek türev ln x + 1"})

    t, T = [0, 2, 4, 6, 8], [20.0, 26.4, 31.2, 34.8, 37.1]
    da, db = (T[3] - T[1]) / 4, (T[4] - T[3]) / 2
    kontrol("G14", "eşit aralıklı tablo", len(set(np.diff(t))) == 1, "h = 2 dk")
    S.append({"id": "G14", "konu": "turev", "turler": ["sozel", "coklu"], "istenen_yontem": "merkezi_fark, geri_fark",
              "soru": "Bir ısıl deneyde ölçülen sıcaklıklar şöyledir. Zaman (dk): 0, 2, 4, 6, 8. Sıcaklık (°C): "
                      "20,0; 26,4; 31,2; 34,8; 37,1. (a) 4. dakikadaki sıcaklık değişim hızını merkezi farkla, "
                      "(b) 8. dakikadaki sıcaklık değişim hızını geri farkla hesaplayınız.",
              "beklenen": [sayi("a", "dT/dt (4) merkezi", da, DORT_ONDALIK, "°C/dk"),
                           sayi("b", "dT/dt (8) geri", db, DORT_ONDALIK, "°C/dk")],
              "referans_yontemi": "fark formülleri tablo değerleriyle doğrudan"})

    c = math.cos
    d2 = lambda h: (c(0.5 + h) - 2 * c(0.5) + c(0.5 - h)) / h ** 2
    a2, b2_ = d2(0.2), d2(0.1)
    oran = (a2 + c(0.5)) / (b2_ + c(0.5))
    kontrol("G15", "hata oranı ≈ 4 (O(h²))", 3.9 < oran < 4.1, f"oran = {oran:.4f}")
    S.append({"id": "G15", "konu": "turev", "turler": ["coklu", "hata_teshisi"], "istenen_yontem": "merkezi_fark",
              "soru": "f(x) = cos(x) fonksiyonunun x = 0,5 noktasındaki ikinci türevini merkezi fark formülüyle "
                      "(a) h = 0,2 ve (b) h = 0,1 için hesaplayınız. (c) Gerçek değer −cos(0,5) olduğuna göre h "
                      "yarıya inince hatanın yaklaşık kaç kat azaldığını belirtiniz.",
              "beklenen": [sayi("a", "f''(0,5), h=0,2", a2, DORT_ONDALIK),
                           sayi("b", "f''(0,5), h=0,1", b2_, DORT_ONDALIK),
                           karar("c", "yorum", "hata yaklaşık 4 kat azalır", ["kesme hatası O(h²)", "yaklaşık 4 kat"])],
              "referans_yontemi": "ikinci türev merkezi fark formülü doğrudan; gerçek değer −cos(0,5)"})
    return S


def main():
    S = sorular()
    veri = {"aciklama": "GÖRÜLMEMİŞ soru kümesi (geliştirmede kullanılmadı; sorular/gorulmemis_hesapla.py ile üretildi).",
            "dogruluk_olcutu": "sayı/vektör: |cevap − referans| ≤ mutlak_tol; karar: beklenen karar + anahtar noktalar",
            "sorular": S, "ek_kavram_sorulari": []}
    metin = json.dumps(veri, ensure_ascii=False, indent=2)
    (KLASOR / "gorulmemis_set.json").write_text(metin, encoding="utf-8")
    ozet = hashlib.sha256(metin.encode("utf-8")).hexdigest()

    md = ["# Görülmemiş soru kümesi (held-out)", "",
          "Bu küme sistemin geliştirilmesinde KULLANILMADI: sistem deneyden önce bu sorularda hiç çalıştırılmadı "
          "ve deneyden sonra bu sorulara bakılarak kod düzeltilmeyecek.", "",
          f"Dondurma özeti (SHA-256, gorulmemis_set.json): `{ozet}`", "",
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
    (KLASOR / "GORULMEMIS_SET.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"{len(S)} görülmemiş soru yazıldı: {KLASOR / 'gorulmemis_set.json'}")
    print(f"SHA-256: {ozet}")
    for sid, ad, g, ay in KONTROLLER:
        print(f"  {'✓' if g else '✗'} {sid}: {ad}  [{ay}]")
    if not all(g for *_, g, _ in KONTROLLER):
        raise SystemExit("✗ Bazı kontroller BAŞARISIZ — referansları inceleyin.")
    print("✓ Bütün kontroller geçti.")


if __name__ == "__main__":
    main()
