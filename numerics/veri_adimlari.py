"""Formülü OLMAYAN fonksiyonlar için tek adımlık kök bulma hesapları.

Bazı problemlerde f(x) bir formül değil, pahalı bir deney ya da simülasyondur: elimizde yalnızca
ölçülmüş (x, y) noktaları vardır. Bu durumda yöntem "döngü" olarak çalıştırılamaz; her adımda
yalnızca SIRADAKİ denenecek x hesaplanır, sonra o x için yeni ölçüm beklenir.

Bu modüldeki fonksiyonlar bu tek adımları hesaplar. Hedef değer y* ise çözülen denklem
g(x) = y(x) - y* = 0'dır; fonksiyonlar g değerleriyle çalışır.
"""
import cmath


def secant_adimi(x0: float, g0: float, x1: float, g1: float) -> dict:
    """Secant: (x0, g0) ve (x1, g1) noktalarından geçen doğrunun sıfır yeri.
    x2 = x1 - g1 * (x1 - x0) / (g1 - g0)"""
    payda = g1 - g0
    if payda == 0:
        return {"x": None, "neden": "g(x0) = g(x1): kiriş yatay, x eksenini kesmiyor."}
    egim = payda / (x1 - x0)
    duzeltme = g1 / egim
    return {"x": x1 - duzeltme, "egim": egim, "duzeltme": duzeltme, "neden": ""}


def regula_falsi_adimi(a: float, ga: float, b: float, gb: float) -> dict:
    """Regula falsi: işaret değiştiren [a, b] aralığında kirişin sıfır yeri (aralık içinde kalır)."""
    if ga * gb > 0:
        return {"x": None, "neden": "g(a) ve g(b) aynı işaretli: kök bu aralıkta kuşatılmamış."}
    return {"x": b - gb * (b - a) / (gb - ga), "neden": ""}


def muller_adimi(x0: float, g0: float, x1: float, g1: float, x2: float, g2: float) -> dict:
    """Müller: üç noktadan geçen parabolün x2'ye en yakın sıfır yeri."""
    h1, h2 = x1 - x0, x2 - x1
    if h1 == 0 or h2 == 0 or h1 + h2 == 0:
        return {"x": None, "neden": "Noktalar birbirinden farklı olmalı."}
    d1, d2 = (g1 - g0) / h1, (g2 - g1) / h2
    a = (d2 - d1) / (h2 + h1)
    b = a * h2 + d2
    c = g2
    kok = cmath.sqrt(b * b - 4 * a * c)
    payda = b + kok if abs(b + kok) >= abs(b - kok) else b - kok
    if payda == 0:
        return {"x": None, "neden": "Parabolün paydası sıfır."}
    x3 = x2 - 2 * c / payda
    if abs(x3.imag) > 1e-12:
        return {"x": None, "neden": f"Parabolün gerçel kökü yok (x = {x3:.4g})."}
    return {"x": x3.real, "a": a, "b": b, "c": c, "neden": ""}
