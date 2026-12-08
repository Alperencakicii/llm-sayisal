"""Yönergedeki örnek depo problemi (B, C, D, E şıkları) — kendi yöntemlerimizle."""
import math

from numerics.core import SayacliFonksiyon, tablo_yazdir
from numerics.expr import fonksiyona_cevir, ifadeyi_coz
from numerics.integral import trapez_bilesik
from numerics.roots import bisection, secant

V0, HEDEF = 12.0, 32.0                                   # başlangıç hacmi ve hedef hacim (L)
q_saf = fonksiyona_cevir(ifadeyi_coz("4 + 2*e^(-0,2t)"), "t")   # debi q(t), L/dk


def kok_problemi(n):
    """g(T) = V0 + ∫_0^T q dt (n alt aralıklı trapez) - HEDEF.  Debi çağrılarını sayar."""
    q = SayacliFonksiyon(q_saf)

    def g(T):
        return V0 + trapez_bilesik(q, 0.0, T, n).deger - HEDEF   # her T için h = T/n yeniden kurulur
    return g, q


# Bağımsız referans (E şıkkı): analitik integral + çok sıkı bisection — YALNIZCA KONTROL İÇİN
V_analitik = lambda T: V0 + 4 * T + 10 * (1 - math.exp(-0.2 * T)) - HEDEF
T_REF = bisection(V_analitik, 0, 5, tol=1e-14, olcut="x", max_iter=200).deger

print("C) BISECTION, her değerlendirmede n = 32 trapez, [0, 5], |V - 32| < 1e-4")
g, q = kok_problemi(32)
c = bisection(g, 0, 5, tol=1e-4, max_iter=100)
tablo_yazdir(c, basamak=7)
print(f"   T ≈ {c.deger:.8f} dk   |  {c.durma_nedeni}")
print(f"   g(T) değerlendirme: {c.fonksiyon_degerlendirme},  debi q(t) değerlendirme: {q.sayac}")

print("\nD) SECANT, aynı yaklaşık fonksiyon, x0 = 0, x1 = 5, |V - 32| < 1e-4")
g2, q2 = kok_problemi(32)
d = secant(g2, 0, 5, tol=1e-4, max_iter=100)
tablo_yazdir(d, basamak=7)
print(f"   T ≈ {d.deger:.8f} dk   |  {d.durma_nedeni}")
print(f"   g(T) değerlendirme: {d.fonksiyon_degerlendirme},  debi q(t) değerlendirme: {q2.sayac}")

print("\n   KARŞILAŞTIRMA")
print(f"   {'Yöntem':10} {'İterasyon':>9} {'g değerl.':>9} {'q değerl.':>9} {'T (dk)':>12}")
print(f"   {'Bisection':10} {len(c.iterasyonlar):>9} {c.fonksiyon_degerlendirme:>9} {q.sayac:>9} {c.deger:>12.8f}")
print(f"   {'Secant':10} {len(d.iterasyonlar):>9} {d.fonksiyon_degerlendirme:>9} {q2.sayac:>9} {d.deger:>12.8f}")

print("\nE) REFERANS VE HATA AYRIŞTIRMASI")
print(f"   Referans süre (analitik integral, sıkı kök): T* = {T_REF:.10f} dk")
for n in (32, 64):
    g_n, _ = kok_problemi(n)
    # Bu n için "kesin" yaklaşık kök: aynı trapez fonksiyonunun çok sıkı çözümü
    T_n_kesin = bisection(g_n, 0, 5, tol=1e-13, olcut="x", max_iter=200).deger
    T_n = bisection(g_n, 0, 5, tol=1e-4, max_iter=100).deger
    print(f"   n = {n:>2}: T = {T_n:.8f}  toplam hata = {T_n - T_REF:+.2e}  "
          f"= integral hatası {T_n_kesin - T_REF:+.2e}  + kök bulma hatası {T_n - T_n_kesin:+.2e}")
print(f"   Hacim toleransı -> süre hatası: |ΔT| ≈ |ΔV| / q(T*) = 1e-4 / {q_saf(T_REF):.4f} "
      f"≈ {1e-4 / q_saf(T_REF):.1e} dk")