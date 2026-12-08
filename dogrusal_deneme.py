import numpy as np

from numerics.core import tablo_yazdir
from numerics.linear import gauss_seidel, jacobi, kosegen_baskin_mi, sor

# Köşegen baskın 4x4 sistem; tam çözüm (1, 2, -1, 1)
A = [[10, -1, 2, 0],
     [-1, 11, -1, 3],
     [2, -1, 10, -1],
     [0, 3, -1, 8]]
b = [6, 25, -11, 15]
GERCEK = np.linalg.solve(A, b)   # YALNIZCA bağımsız kontrol için (hazır çözücü)

print("1) JACOBI, x0 = 0, tol = 1e-4")
j = jacobi(A, b, tol=1e-4)
tablo_yazdir(j, basamak=7)
print(f"   {j.durma_nedeni}")
print(f"   Köşegen baskın: {j.parametreler['kosegen_baskin']},  ρ(T_J) = {j.parametreler['spektral_yaricap']:.4f}")

print("\n2) GAUSS-SEIDEL, aynı sistem")
g = gauss_seidel(A, b, tol=1e-4)
tablo_yazdir(g, basamak=7)
print(f"   {g.durma_nedeni}   ρ(T_GS) = {g.parametreler['spektral_yaricap']:.4f}")

print("\n3) KARŞILAŞTIRMA")
print(f"   {'Yöntem':14} {'İterasyon':>9} {'ρ(T)':>8} {'Son artık':>11} {'Gerçek hata':>12}")
for ad, s in (("Jacobi", j), ("Gauss-Seidel", g), ("SOR ω=1.1", sor(A, b, 1.1, tol=1e-4))):
    hata = np.max(np.abs(np.array(s.deger) - GERCEK))
    print(f"   {ad:14} {len(s.iterasyonlar):>9} {s.parametreler['spektral_yaricap']:>8.4f} "
          f"{s.parametreler['son_artik']:>11.2e} {hata:>12.2e}")
print(f"   Bağımsız kontrol (np.linalg.solve): {np.round(GERCEK, 8)}")

print("\n4) SOR: GEVŞETME PARAMETRESİ ω'NIN ETKİSİ  (A = [[4,3,0],[3,4,-1],[0,-1,4]], b = [24,30,-24], çözüm (3,4,-5))")
A2, b2 = [[4, 3, 0], [3, 4, -1], [0, -1, 4]], [24, 30, -24]
print(f"   {'ω':>5} {'İterasyon':>9} {'ρ(T)':>8}")
for w in (0.8, 1.0, 1.1, 1.2, 1.25, 1.3, 1.5, 1.8, 1.95):
    s = sor(A2, b2, w, x0=[1, 1, 1], tol=1e-7, max_iter=500)
    isaret = "  ← Gauss-Seidel" if w == 1.0 else ""
    print(f"   {w:>5} {len(s.iterasyonlar):>9} {s.parametreler['spektral_yaricap']:>8.4f}{isaret}")
print(f"   ω = 2.0 -> {sor(A2, b2, 2.0).durma_nedeni}")

print("\n5) DENKLEM SIRASININ ETKİSİ: x + 2y = 5,  3x + y = 5   (çözüm x = 1, y = 2)")
A3, b3 = [[1, 2], [3, 1]], [5, 5]
s3 = jacobi(A3, b3, tol=1e-6, max_iter=50, adlar=["x", "y"])
print(f"   Bu sırayla Jacobi: {s3.durma_nedeni}")
for u in s3.uyarilar:
    print(f"   ⚠ {u}")
A4, b4 = [[3, 1], [1, 2]], [5, 5]         # satırların yeri değişti
s4 = jacobi(A4, b4, tol=1e-6, max_iter=50, adlar=["x", "y"])
print(f"   Satırlar yer değiştirince: köşegen baskın = {kosegen_baskin_mi(A4)[0]}, "
      f"çözüm ≈ {np.round(s4.deger, 6)}, {len(s4.iterasyonlar)} iterasyon")

print("\n6) KÖŞEGENDE SIFIR: [[0, 1], [1, 1]]")
print(f"   {jacobi([[0, 1], [1, 1]], [1, 2]).durma_nedeni}")