from numerics.core import tablo_yazdir
from numerics.expr import fonksiyona_cevir, ifadeyi_coz
from numerics.roots import bisection

f = fonksiyona_cevir(ifadeyi_coz("x^3 - 2x - 5"), "x")

print("1) NORMAL DURUM: x^3 - 2x - 5 = 0, [2, 3], |f(c)| < 1e-4")
s = bisection(f, 2, 3, tol=1e-4, max_iter=50)
tablo_yazdir(s)
print(f"\nKök ≈ {s.deger:.10f}")
print(f"Yakınsadı mı? {s.yakinsadi}  |  {s.durma_nedeni}")
print(f"Fonksiyon değerlendirme sayısı: {s.fonksiyon_degerlendirme}")
print("Bağımsız referans kök (literatür): 2.0945514815...")

print("\n2) DURMA ÖLÇÜTÜ x: (b-a)/2 < 1e-4")
s2 = bisection(f, 2, 3, tol=1e-4, max_iter=50, olcut="x")
print(f"Kök ≈ {s2.deger:.10f}  |  {len(s2.iterasyonlar)} iterasyon  |  {s2.durma_nedeni}")

print("\n3) UYGULANAMAZ DURUM: x^2 + 1 = 0, [-1, 1]")
g = fonksiyona_cevir(ifadeyi_coz("x^2 + 1"), "x")
s3 = bisection(g, -1, 1)
print(f"Yakınsadı mı? {s3.yakinsadi}  |  {s3.durma_nedeni}")
print(f"Uyarılar: {s3.uyarilar}")

print("\n4) AZAMİ İTERASYON: çok küçük tolerans, yalnızca 5 iterasyon")
s4 = bisection(f, 2, 3, tol=1e-12, max_iter=5)
print(f"Yakınsadı mı? {s4.yakinsadi}  |  {s4.durma_nedeni}  |  son değer {s4.deger}")