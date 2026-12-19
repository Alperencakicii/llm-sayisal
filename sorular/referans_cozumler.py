"""Ortak soru kümesi için ADIM ADIM referans çözümler (öğrenme ve rapor için).

Her soru için: kullanılan formül, yerine koyma, iterasyon tablosu, durma ölçütü ve sonuç.
Bütün hesaplar bu dosyadaki kısa, ayrı fonksiyonlarla yapılır; projenin hesaplama motoru (numerics/)
KULLANILMAZ. En sonda her çözümün son değeri sorular/soru_seti.json'daki referansla karşılaştırılır.

Çalıştırma (proje klasöründe):   python sorular/referans_cozumler.py
Çıktı: sorular/REFERANS_COZUMLER.md

Durma ölçütleri (çözümlerde açıkça yazılır):
  - Newton, Secant, Müller, sabit nokta:  |x_(n+1) − x_n| < tol
  - Bisection:                             (b − a)/2 < tol  (orta noktanın köke uzaklık sınırı)
  - Regula Falsi:                          |f(c)| < tol
  - Jacobi, Gauss-Seidel, SOR, sistemler:  ‖x⁽ᵏ⁺¹⁾ − x⁽ᵏ⁾‖∞ < tol
"""
import cmath
import json
import math
from pathlib import Path

import numpy as np

KLASOR = Path(__file__).resolve().parent
MD = []                 # çıktı satırları
SON = {}                # (soru id, şık) -> çözümün son değeri (referansla karşılaştırmak için)


def yaz(*satirlar):
    MD.extend(satirlar)


def g(v, b=8):
    """Sayıyı okunur yaz (anlamlı basamak)."""
    if isinstance(v, (list, tuple, np.ndarray)):
        return "(" + ", ".join(g(t, b) for t in v) + ")"
    return f"{float(v):.{b}g}"


def tablo(basliklar, satirlar):
    hucre = lambda h: str(h).replace("|", "∣")       # mutlak değer çizgisi tablo ayracıyla karışmasın
    yaz("| " + " | ".join(hucre(b) for b in basliklar) + " |", "|" + "---|" * len(basliklar))
    for s in satirlar:
        yaz("| " + " | ".join(hucre(h) for h in s) + " |")
    yaz("")


# ============================================================ yöntemler (kısa, bağımsız)
def trapez_adimlari(f, a, b, n, fad="f(x)"):
    h = (b - a) / n
    satir, toplam = [], 0.0
    for i in range(n + 1):
        x = a + i * h
        w = 1 if i in (0, n) else 2
        satir.append([i, g(x), g(f(x)), w, g(w * f(x))])
        toplam += w * f(x)
    yaz(f"h = (b − a)/n = ({g(b)} − {g(a)})/{n} = {g(h)}", "")
    tablo(["i", "xᵢ", fad.replace("x", "xᵢ"), "ağırlık", "ağırlık·f"], satir)
    I = h / 2 * toplam
    yaz(f"Toplam = {g(toplam, 10)}  →  I ≈ (h/2)·Toplam = ({g(h)}/2)·{g(toplam, 10)} = **{g(I, 10)}**", "")
    return I


def newton(f, df, x0, tol, maks=50):
    satir, x = [], x0
    for n in range(1, maks + 1):
        fx, dfx = f(x), df(x)
        if dfx == 0:
            yaz(f"f'({g(x)}) = 0 → bölme tanımsız, yöntem uygulanamaz.", "")
            return None
        x1 = x - fx / dfx
        satir.append([n, g(x, 10), g(fx), g(dfx), g(x1, 10), g(abs(x1 - x), 3)])
        if abs(x1 - x) < tol:
            tablo(["n", "xₙ", "f(xₙ)", "f'(xₙ)", "xₙ₊₁ = xₙ − f/f'", "|xₙ₊₁ − xₙ|"], satir)
            yaz(f"Durma: {n}. iterasyonda |xₙ₊₁ − xₙ| = {g(abs(x1 - x), 3)} < {g(tol)}.", "")
            return x1
        x = x1
    tablo(["n", "xₙ", "f(xₙ)", "f'(xₙ)", "xₙ₊₁", "|Δx|"], satir)
    return x


def bisection(f, a, b, tol, maks=100):
    satir = []
    for n in range(1, maks + 1):
        c = (a + b) / 2
        fa, fc = f(a), f(c)
        satir.append([n, g(a, 9), g(b, 9), g(c, 9), g(fc, 4), "sol yarı" if fa * fc < 0 else "sağ yarı",
                      g((b - a) / 2, 3)])
        if (b - a) / 2 < tol:
            tablo(["n", "a", "b", "c = (a+b)/2", "f(c)", "kök nerede", "(b−a)/2"], satir)
            yaz(f"Durma: {n}. iterasyonda (b − a)/2 = {g((b - a) / 2, 3)} < {g(tol)}; kök ≈ c.", "")
            return c
        if fa * fc < 0:
            b = c
        else:
            a = c
    tablo(["n", "a", "b", "c", "f(c)", "", "(b−a)/2"], satir)
    return c


def secant(f, x0, x1, tol, maks=50):
    satir = []
    for n in range(1, maks + 1):
        f0, f1 = f(x0), f(x1)
        x2 = x1 - f1 * (x1 - x0) / (f1 - f0)
        satir.append([n, g(x0, 10), g(x1, 10), g(f1), g(x2, 10), g(abs(x2 - x1), 3)])
        if abs(x2 - x1) < tol:
            tablo(["n", "xₙ₋₁", "xₙ", "f(xₙ)", "xₙ₊₁", "|xₙ₊₁ − xₙ|"], satir)
            yaz(f"Formül: xₙ₊₁ = xₙ − f(xₙ)·(xₙ − xₙ₋₁)/(f(xₙ) − f(xₙ₋₁)). "
                f"Durma: {n}. iterasyonda |Δx| < {g(tol)}.", "")
            return x2
        x0, x1 = x1, x2
    return x2


def regula_falsi(f, a, b, tol, maks=100):
    satir = []
    for n in range(1, maks + 1):
        fa, fb = f(a), f(b)
        c = b - fb * (b - a) / (fb - fa)
        fc = f(c)
        satir.append([n, g(a, 10), g(b, 10), g(c, 10), g(fc, 4)])
        if abs(fc) < tol:
            tablo(["n", "a", "b", "c = b − f(b)(b−a)/(f(b)−f(a))", "f(c)"], satir)
            yaz(f"Durma: {n}. iterasyonda |f(c)| = {g(abs(fc), 3)} < {g(tol)}. "
                "Not: uç noktalardan biri (burada b = 2) hiç değişmez; bu yüzden yakınsama yavaştır.", "")
            return c
        if fa * fc < 0:
            b = c
        else:
            a = c
    return c


def muller(f, x0, x1, x2, tol, maks=50):
    satir = []
    for n in range(1, maks + 1):
        h1, h2 = x1 - x0, x2 - x1
        d1, d2 = (f(x1) - f(x0)) / h1, (f(x2) - f(x1)) / h2
        a = (d2 - d1) / (h2 + h1)
        b = a * h2 + d2
        c = f(x2)
        kok = cmath.sqrt(b * b - 4 * a * c)
        payda = b + kok if abs(b + kok) > abs(b - kok) else b - kok
        x3 = (x2 - 2 * c / payda).real
        satir.append([n, g(x0, 8), g(x1, 8), g(x2, 10), g(a, 6), g(b, 6), g(c, 6), g(x3, 10), g(abs(x3 - x2), 3)])
        if abs(x3 - x2) < tol:
            tablo(["n", "x₀", "x₁", "x₂", "a", "b", "c", "x₃", "|x₃ − x₂|"], satir)
            yaz("Her adımda üç noktadan geçen parabol p(x) = a(x−x₂)² + b(x−x₂) + c kurulur; "
                "x₃ = x₂ − 2c/(b ± √(b² − 4ac)) (paydası mutlak değerce büyük olan işaret). "
                f"Durma: {n}. iterasyonda |x₃ − x₂| < {g(tol)}.", "")
            return x3
        x0, x1, x2 = x1, x2, x3
    return x3


def sabit_nokta(gf, x0, tol, maks=200, goster=None, ad="g(x)"):
    satir, x = [], x0
    for n in range(1, maks + 1):
        x1 = gf(x)
        satir.append([n, g(x, 10), g(x1, 10), g(abs(x1 - x), 3)])
        if abs(x1 - x) < tol:
            tablo(["n", "xₙ", f"xₙ₊₁ = {ad}", "|xₙ₊₁ − xₙ|"], satir)
            yaz(f"Durma: {n}. iterasyonda |Δx| = {g(abs(x1 - x), 3)} < {g(tol)}.", "")
            return x1
        x = x1
    return x


def iteratif(A, b, x0, tol, yontem, omega=1.0, maks=200, adlar=None):
    A, b = np.array(A, float), np.array(b, float)
    x = np.array(x0, float)
    n = len(b)
    adlar = adlar or [f"x{i + 1}" for i in range(n)]
    satir = [[0] + [g(v, 8) for v in x] + ["—"]]
    for k in range(1, maks + 1):
        yeni = x.copy()
        for i in range(n):
            kaynak = x if yontem == "jacobi" else yeni      # Jacobi: eski değerler; GS/SOR: güncel değerler
            s = sum(A[i, j] * kaynak[j] for j in range(n) if j != i)
            gs = (b[i] - s) / A[i, i]
            yeni[i] = gs if yontem != "sor" else (1 - omega) * x[i] + omega * gs
        fark = float(np.max(np.abs(yeni - x)))
        satir.append([k] + [g(v, 8) for v in yeni] + [g(fark, 3)])
        x = yeni
        if fark < tol:
            tablo(["k"] + adlar + ["‖x⁽ᵏ⁾ − x⁽ᵏ⁻¹⁾‖∞"], satir)
            yaz(f"Durma: {k}. iterasyonda ‖Δx‖∞ = {g(fark, 3)} < {g(tol)}.", "")
            return x
        if fark > 1e6:
            tablo(["k"] + adlar + ["‖Δx‖∞"], satir)
            yaz("Değerler büyüyerek uzaklaşıyor: iterasyon **ıraksıyor**.", "")
            return None
    tablo(["k"] + adlar + ["‖Δx‖∞"], satir)
    return x


def rho(A, yontem, omega=1.0):
    A = np.array(A, float)
    D, L, U = np.diag(np.diag(A)), np.tril(A, -1), np.triu(A, 1)
    T = {"jacobi": lambda: -np.linalg.inv(D) @ (L + U), "gauss_seidel": lambda: -np.linalg.inv(D + L) @ U,
         "sor": lambda: np.linalg.inv(D + omega * L) @ ((1 - omega) * D - omega * U)}[yontem]()
    return float(max(abs(np.linalg.eigvals(T))))


def baslik(sid, metin):
    yaz(f"## {sid}", "", f"> {metin}", "")


# ============================================================ çözümler
def coz(sorular):
    S = {s["id"]: s for s in sorular}

    # ---------------- I1
    baslik("I1", S["I1"]["soru"])
    yaz("**Formül (bileşik trapez):** I ≈ (h/2)·[f(x₀) + 2f(x₁) + … + 2f(xₙ₋₁) + f(xₙ)], h = (b − a)/n", "")
    SON[("I1", None)] = trapez_adimlari(lambda x: math.exp(-x * x), 0, 1, 4, "e^(−x²)")
    yaz("Not: Gerçek değer √π/2·erf(1) ≈ 0.7468241; n = 4 için mutlak hata ≈ 0.00384. Hata h² ile orantılıdır "
        "(n = 8 alınırsa yaklaşık 4 kat küçülür).", "")

    # ---------------- I2
    baslik("I2", S["I2"]["soru"])
    yaz("**Model:** Yol = ∫₀⁴ v(t) dt (hızın zamana göre integrali).", "",
        "**(a)** Bileşik trapez, n = 8:", "")
    v = lambda t: 3 * t * t + 2 * t
    I = trapez_adimlari(v, 0, 4, 8, "v(t)")
    SON[("I2", "a")] = I
    yaz("**(b)** Analitik: ∫₀⁴ (3t² + 2t) dt = [t³ + t²]₀⁴ = 64 + 16 = 80 m.", "",
        f"Mutlak hata = |{g(I, 10)} − 80| = **{g(abs(I - 80), 6)} m**. Fonksiyon dışbükey (v'' = 6 > 0) "
        "olduğundan trapez fazla tahmin eder. Hata formülüyle kontrol: −(b−a)h²f''/12 = −4·0.25·6/12 = −0.5 "
        "(trapez − gerçek = +0.5).", "")
    SON[("I2", "b")] = abs(I - 80)

    # ---------------- I3
    baslik("I3", S["I3"]["soru"])
    s = math.sin
    yaz("**(a)** Basit trapez (n = 1): I ≈ (b − a)/2·[f(a) + f(b)] = π/2·[sin 0 + sin π] = π/2·[0 + 0] = **0**", "")
    SON[("I3", "a")] = 0.0
    yaz("**(b)** n = 4:", "")
    I4 = trapez_adimlari(s, 0, math.pi, 4, "sin x")
    yaz("**(c)** n = 8:", "")
    I8 = trapez_adimlari(s, 0, math.pi, 8, "sin x")
    SON[("I3", "b")], SON[("I3", "c")] = I4, I8
    yaz(f"**(d)** Basit trapez yalnızca uç noktalara bakar; sin(0) = sin(π) = 0 olduğu için aradaki bütün alanı "
        f"(gerçek değer 2) kaçırır. Hatalar: n = 4 → {g(2 - I4, 6)}, n = 8 → {g(2 - I8, 6)}; oran "
        f"{g((2 - I4) / (2 - I8), 5)} ≈ 4. Bileşik trapezin hatası O(h²) olduğu için h yarıya inince hata "
        "yaklaşık 4 kat azalır.", "")

    # ---------------- K1
    baslik("K1", S["K1"]["soru"])
    yaz("**Formül:** xₙ₊₁ = xₙ − f(xₙ)/f'(xₙ), f(x) = x³ − 2x − 5, f'(x) = 3x² − 2", "")
    SON[("K1", None)] = newton(lambda x: x ** 3 - 2 * x - 5, lambda x: 3 * x * x - 2, 2.0, 1e-4)
    yaz(f"Sonuç: **x ≈ {g(SON[('K1', None)], 10)}**. Karesel yakınsama: doğru basamak sayısı her adımda "
        "yaklaşık iki katına çıkıyor.", "")

    # ---------------- K2
    baslik("K2", S["K2"]["soru"])
    yaz("**Model:** (4/3)πr³ = 10  →  f(r) = (4/3)πr³ − 10 = 0.", "",
        f"Ön koşul: f(1) = {g(4 / 3 * math.pi - 10, 6)} < 0, f(2) = {g(4 / 3 * math.pi * 8 - 10, 6)} > 0 → "
        "işaret değişiyor, [1, 2]'de kök var.", "")
    SON[("K2", None)] = bisection(lambda r: 4 / 3 * math.pi * r ** 3 - 10, 1.0, 2.0, 1e-3)
    yaz(f"Sonuç: **r ≈ {g(SON[('K2', None)], 7)} m**. (Analitik: (30/(4π))^(1/3) ≈ 1.3365046 m.)", "")

    # ---------------- K3
    baslik("K3", S["K3"]["soru"])
    yaz("**(a)** f'(x) = 3x² − 3 → f'(1) = 3 − 3 = **0**. Newton adımı x₁ = 1 − f(1)/f'(1) = 1 − (−1)/0: "
        "sıfıra bölme. Teğet yatay olduğu için x eksenini kesmez → x0 = 1 ile Newton **uygulanamaz**.", "",
        "**(b)** x0 = 0:", "")
    SON[("K3", "b")] = newton(lambda x: x ** 3 - 3 * x + 1, lambda x: 3 * x * x - 3, 0.0, 1e-6)
    yaz(f"Sonuç: **x ≈ {g(SON[('K3', 'b')], 10)}** (denklemin üç kökünden [0, 1] aralığındaki).", "")

    # ---------------- K4
    baslik("K4", S["K4"]["soru"])
    f = lambda x: x * x - 2
    yaz("**(a) Secant**, x0 = 1, x1 = 2:", "")
    SON[("K4", "a")] = secant(f, 1.0, 2.0, 1e-6)
    yaz("**(b) Regula Falsi**, [1, 2]:", "")
    SON[("K4", "b")] = regula_falsi(f, 1.0, 2.0, 1e-6)
    yaz("**(c) Müller**, x0 = 0, x1 = 1, x2 = 2:", "")
    SON[("K4", "c")] = muller(f, 0.0, 1.0, 2.0, 1e-6)
    yaz("**Karşılaştırma:** f ikinci dereceden olduğu için Müller'in parabolü fonksiyonun kendisidir; kökü "
        "ilk adımda tam bulur. Secant süperdoğrusal (≈1.618 mertebe) yakınsar. Regula Falsi her adımda kökü "
        "aralıkta tutar (garanti) ama bir uç sabit kaldığı için doğrusal ve yavaştır.", "")

    # ---------------- S1
    baslik("S1", S["S1"]["soru"])
    yaz("**Formül:** xₙ₊₁ = g(xₙ) = cos(xₙ). Yakınsama koşulu: |g'(x*)| = |sin(0.739)| ≈ 0.674 < 1 → yakınsar "
        "(doğrusal, hata her adımda ≈ 0.674 katına iner; bu yüzden adım sayısı fazladır).", "")
    SON[("S1", None)] = sabit_nokta(math.cos, 1.0, 1e-4, ad="cos(xₙ)")
    yaz(f"Sonuç: **x* ≈ {g(SON[('S1', None)], 8)}** (gerçek 0.7390851332).", "")

    # ---------------- S2
    baslik("S2", S["S2"]["soru"])
    x, ilk = 2.5, []
    for n in range(1, 6):
        y = x * x - 2
        ilk.append([n, g(x, 8), g(y, 8)])
        x = y
    yaz("**(a)** g(x) = x² − 2 → g'(x) = 2x, |g'(2)| = 4 > 1 → sabit nokta **itici**, iterasyon **yakınsamaz**. "
        "İlk adımlar:", "")
    tablo(["n", "xₙ", "xₙ₊₁ = xₙ² − 2"], ilk)
    yaz("Değerler köke yaklaşmak yerine hızla büyüyor (ıraksama).", "",
        "**(b)** g(x) = √(x + 2) → g'(x) = 1/(2√(x + 2)), |g'(2)| = 1/4 < 1 → yakınsar.", "")
    SON[("S2", "b")] = sabit_nokta(lambda x: math.sqrt(x + 2), 2.5, 1e-5, ad="√(xₙ + 2)")
    yaz(f"Sonuç: **x* ≈ {g(SON[('S2', 'b')], 8)}** (gerçek kök 2).", "")

    # ---------------- S3
    baslik("S3", S["S3"]["soru"])
    satir, x, y = [], 0.0, 0.0
    for k in range(1, 200):
        x1, y1 = (x * x + y * y + 8) / 10, (x * y * y + x + 8) / 10      # Jacobi tipi: ikisi de eski değerlerle
        fark = max(abs(x1 - x), abs(y1 - y))
        satir.append([k, g(x1, 9), g(y1, 9), g(fark, 3)])
        x, y = x1, y1
        if fark < 1e-5:
            break
    yaz("**Formül:** xₖ₊₁ = (xₖ² + yₖ² + 8)/10, yₖ₊₁ = (xₖyₖ² + xₖ + 8)/10 (ikisi de k. adımın değerleriyle).", "")
    tablo(["k", "xₖ", "yₖ", "‖Δ‖∞"], satir)
    yaz(f"Durma: {k}. iterasyonda ‖Δ‖∞ < 10⁻⁵. Sonuç: **(x, y) ≈ {g([x, y], 8)}** (gerçek (1, 1)). "
        "Yakınsama koşulu: (1, 1) civarında Jacobi matrisinin ∞-normu "
        "max(|2x/10| + |2y/10|, |(y²+1)/10| + |2xy/10|) = max(0.4, 0.4) = 0.4 < 1.", "")
    SON[("S3", None)] = [x, y]

    # ---------------- D1
    baslik("D1", S["D1"]["soru"])
    A = [[10, -1, 2, 0], [-1, 11, -1, 3], [2, -1, 10, -1], [0, 3, -1, 8]]
    yaz("**Formül (Jacobi):** xᵢ⁽ᵏ⁺¹⁾ = (bᵢ − Σⱼ≠ᵢ aᵢⱼ·xⱼ⁽ᵏ⁾)/aᵢᵢ — yeni değerler yalnızca **önceki** "
        f"iterasyondan hesaplanır. Matris köşegen baskın; ρ(T_J) = {g(rho(A, 'jacobi'), 4)} < 1 → yakınsar.", "")
    SON[("D1", None)] = list(iteratif(A, [6, 25, -11, 15], [0, 0, 0, 0], 1e-4, "jacobi"))
    yaz(f"Sonuç: **x ≈ {g(SON[('D1', None)], 7)}** (gerçek (1, 2, −1, 1)).", "")

    # ---------------- D2
    baslik("D2", S["D2"]["soru"])
    A = [[5, 1, 1], [1, 4, 1], [1, 1, 6]]
    yaz("**Model:** 5x + y + z = 10, x + 4y + z = 12, x + y + 6z = 21.", "",
        "**Formül (Gauss-Seidel):** her bileşen hesaplanır hesaplanmaz sonraki satırda kullanılır. "
        f"Köşegen baskın; ρ(T_GS) = {g(rho(A, 'gauss_seidel'), 4)} < 1.", "")
    SON[("D2", None)] = list(iteratif(A, [10, 12, 21], [0, 0, 0], 1e-4, "gauss_seidel", adlar=["x", "y", "z"]))
    yaz(f"Sonuç: **(x, y, z) ≈ {g(SON[('D2', None)], 7)} ton** (gerçek (1, 2, 3)).", "")

    # ---------------- D3
    baslik("D3", S["D3"]["soru"])
    A1, A2 = [[1, 2], [3, 1]], [[3, 1], [1, 2]]
    yaz(f"**(a)** A = [[1, 2], [3, 1]] köşegen baskın değil (|1| < |2|, |1| < |3|). ρ(T_J) = "
        f"{g(rho(A1, 'jacobi'), 5)} > 1 → Jacobi **yakınsamaz**:", "")
    iteratif(A1, [3, 4], [0, 0], 1e-5, "jacobi", maks=8, adlar=["x", "y"])
    yaz("Fark her adımda büyüyor (≈ 2.45 katı).", "",
        f"**(b)** Sıra değiştirilirse: 3x + y = 4, x + 2y = 3 → köşegen baskın; ρ(T_J) = {g(rho(A2, 'jacobi'), 5)} < 1.",
        "")
    SON[("D3", "b")] = list(iteratif(A2, [4, 3], [0, 0], 1e-5, "jacobi", adlar=["x", "y"]))
    yaz(f"Sonuç: **(x, y) ≈ {g(SON[('D3', 'b')], 8)}** (gerçek (1, 1)).", "")

    # ---------------- D4
    baslik("D4", S["D4"]["soru"])
    A = [[4, 3, 0], [3, 4, -1], [0, -1, 4]]
    yaz("**Formül (SOR):** xᵢ⁽ᵏ⁺¹⁾ = (1 − ω)xᵢ⁽ᵏ⁾ + ω·x̃ᵢ, x̃ᵢ = Gauss-Seidel değeri. ω = 1.25 > 1 aşırı gevşetme. "
        f"ρ(T_SOR) = {g(rho(A, 'sor', 1.25), 4)}, ρ(T_GS) = {g(rho(A, 'gauss_seidel'), 4)} → SOR daha hızlı.", "")
    SON[("D4", None)] = list(iteratif(A, [24, 30, -24], [1, 1, 1], 1e-5, "sor", omega=1.25))
    yaz(f"Sonuç: **x ≈ {g(SON[('D4', None)], 8)}** (gerçek (3, 4, −5)).", "")

    # ---------------- E1
    baslik("E1", S["E1"]["soru"])
    d = (math.sin(1.1) - math.sin(0.9)) / 0.2
    yaz("**Formül (merkezi fark):** f'(x) ≈ [f(x + h) − f(x − h)]/(2h), kesme hatası O(h²).", "",
        f"f'(1) ≈ [sin(1.1) − sin(0.9)]/(2·0.1) = [{g(math.sin(1.1), 9)} − {g(math.sin(0.9), 9)}]/0.2 = **{g(d, 9)}**",
        "", f"Gerçek: cos(1) = {g(math.cos(1), 9)}; hata = {g(abs(d - math.cos(1)), 4)} "
        f"(teorik ≈ h²/6·|f'''(1)| = 0.01/6·cos(1) ≈ {g(0.01 / 6 * math.cos(1), 4)}).", "")
    SON[("E1", None)] = d

    # ---------------- E2
    baslik("E2", S["E2"]["soru"])
    yaz("**Model:** hız = konumun zamana göre türevi, v = dx/dt; h = 1 s.", "",
        "- **(a)** Merkezi: v(2) ≈ [x(3) − x(1)]/(2h) = (31.5 − 2.5)/2 = **14.5 m/s**",
        "- **(b)** İleri: v(0) ≈ [x(1) − x(0)]/h = (2.5 − 0)/1 = **2.5 m/s**",
        "- **(c)** Geri: v(4) ≈ [x(4) − x(3)]/h = (64 − 31.5)/1 = **32.5 m/s**", "",
        "Uç noktalarda (t = 0 ve t = 4) merkezi fark kullanılamaz çünkü bir taraftaki veri yoktur; bu yüzden "
        "ileri/geri fark (O(h)) kullanılır, iç noktada daha doğru olan merkezi fark (O(h²)) tercih edilir.", "")
    SON[("E2", "a")], SON[("E2", "b")], SON[("E2", "c")] = 14.5, 2.5, 32.5

    # ---------------- E3
    baslik("E3", S["E3"]["soru"])
    d1 = (math.exp(0.1) - 2 + math.exp(-0.1)) / 0.01
    d2 = (math.exp(0.01) - 2 + math.exp(-0.01)) / 0.0001
    yaz("**Formül:** f''(x) ≈ [f(x + h) − 2f(x) + f(x − h)]/h², kesme hatası O(h²).", "",
        f"- **(a)** h = 0.1: [e^0.1 − 2 + e^−0.1]/0.01 = [{g(math.exp(0.1), 10)} − 2 + {g(math.exp(-0.1), 10)}]/0.01 "
        f"= **{g(d1, 10)}**",
        f"- **(b)** h = 0.01: [e^0.01 − 2 + e^−0.01]/0.0001 = **{g(d2, 10)}**", "",
        f"**(c)** Hatalar: {g(d1 - 1, 4)} ve {g(d2 - 1, 4)}; oran ≈ {g((d1 - 1) / (d2 - 1), 5)}. h 10 kat küçülünce "
        "hata ≈ 100 kat azalıyor → hata O(h²). (Teorik: h²/12·f''''(0) = h²/12 → 8.33·10⁻⁴ ve 8.33·10⁻⁶.) "
        "h çok daha küçük seçilirse (ör. 10⁻⁶) yuvarlama hatası baskın hâle gelir ve sonuç bozulur.", "")
    SON[("E3", "a")], SON[("E3", "b")] = d1, d2


def karsilastir(sorular):
    """Her adım adım çözümün son değeri, soru_seti.json'daki referansla tutarlı mı?"""
    sonuc = []
    for s in sorular:
        for b in s["beklenen"]:
            anahtar = (s["id"], b["sik"])
            if b["tip"] == "karar" or anahtar not in SON:
                continue
            cozum, ref = SON[anahtar], b["deger"]
            fark = (max(abs(c - r) for c, r in zip(cozum, ref)) if isinstance(ref, list) else abs(cozum - ref))
            sonuc.append((s["id"], b["sik"], fark, fark <= b["mutlak_tol"]))
    return sonuc


def main():
    veri = json.loads((KLASOR / "soru_seti.json").read_text(encoding="utf-8"))
    sorular = veri["sorular"]
    yaz("# Referans çözümler (adım adım)", "",
        "Bu dosya `sorular/referans_cozumler.py` tarafından otomatik üretilir; elle düzenlemeyin. Bütün tablolar "
        "bu betikteki ayrı, kısa kodla hesaplanmıştır (projenin hesaplama motoru kullanılmamıştır).", "")
    coz(sorular)
    k = karsilastir(sorular)
    yaz("## Tutarlılık kontrolü", "", "Her çözümün son değeri ile `soru_seti.json`'daki referans arasındaki fark:", "")
    tablo(["Soru", "Şık", "|çözüm − referans|", "Tolerans içinde"],
          [[sid, sik or "—", g(f, 3), "✓" if ok else "✗"] for sid, sik, f, ok in k])
    (KLASOR / "REFERANS_COZUMLER.md").write_text("\n".join(MD) + "\n", encoding="utf-8")
    print(f"Adım adım çözümler yazıldı: {KLASOR / 'REFERANS_COZUMLER.md'}")
    for sid, sik, f, ok in k:
        print(f"  {'✓' if ok else '✗'} {sid}{'(' + sik + ')' if sik else ''}: |çözüm − referans| = {g(f, 3)}")
    if not all(ok for *_, ok in k):
        raise SystemExit("✗ Bazı çözümler referansla tutarsız.")
    print("✓ Bütün adım adım çözümler referanslarla tutarlı.")


if __name__ == "__main__":
    main()
