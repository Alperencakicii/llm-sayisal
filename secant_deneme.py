from numerics.core import tablo_yazdir
from numerics.expr import fonksiyona_cevir, ifadeyi_coz
from numerics.roots import bisection, secant

GERCEK_KOK = 2.0945514815423265


def fonk(metin):
    return fonksiyona_cevir(ifadeyi_coz(metin), "x")


f = fonk("x^3 - 2x - 5")

print("1) SECANT: x^3 - 2x - 5 = 0, x0 = 2, x1 = 3, |f(x)| < 1e-4")
s = secant(f, 2, 3, tol=1e-4, max_iter=50)
tablo_yazdir(s, basamak=7)
print(f"\nKök ≈ {s.deger:.10f}   gerçek hata = {abs(s.deger - GERCEK_KOK):.2e}")
print(f"{s.durma_nedeni}  |  fonksiyon değerlendirme: {s.fonksiyon_degerlendirme}")

print("\n2) KARŞILAŞTIRMA: aynı problem, aynı tolerans")
b = bisection(f, 2, 3, tol=1e-4, max_iter=50)
print(f"   {'Yöntem':10} {'İterasyon':>9} {'f değerlendirme':>16} {'Kök':>14} {'Gerçek hata':>12}")
for ad, r in (("Bisection", b), ("Secant", s)):
    print(f"   {ad:10} {len(r.iterasyonlar):>9} {r.fonksiyon_degerlendirme:>16} "
          f"{r.deger:>14.10f} {abs(r.deger - GERCEK_KOK):>12.2e}")

print("\n3) YATAY KİRİŞ: x^2 - 4, x0 = -1, x1 = 1  (f(-1) = f(1) = -3)")
s3 = secant(fonk("x^2 - 4"), -1, 1)
print(f"   Yakınsadı mı? {s3.yakinsadi}  |  {s3.durma_nedeni}")
print(f"   Uyarılar: {s3.uyarilar}")

print("\n4) UZAKLAŞMA ve SAHTE YAKINSAMA: x*e^(-x) (gerçek kök 0), x0 = 2, x1 = 3")
g = fonk("x*exp(-x)")
s4f = secant(g, 2, 3, tol=1e-4, olcut="f")
print(f"   |f| ölçütü : 'kök' = {s4f.deger:.4f}  |  {s4f.durma_nedeni}")
print(f"   Uyarılar   : {s4f.uyarilar}")
s4x = secant(g, 2, 3, tol=1e-4, max_iter=30, olcut="x")
print(f"   |Δx| ölçütü: son x = {s4x.deger:.4f}  |  {s4x.durma_nedeni}")

print("\n5) TANIMSIZLIK: log(x) - 1, x0 = 0.5, x1 = -1")
s5 = secant(fonk("log(x) - 1"), 0.5, -1)
print(f"   Yakınsadı mı? {s5.yakinsadi}  |  {s5.durma_nedeni}")