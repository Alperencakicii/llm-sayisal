from numerics.core import tablo_yazdir
from numerics.expr import fonksiyona_cevir, ifadeyi_coz, turev_al
from numerics.roots import bisection, newton_raphson, regula_falsi, secant

GERCEK_KOK = 2.0945514815423265


def fonk_ve_turev(metin):
    """Metinden hem fonksiyonu hem türevini üretir."""
    ifade = ifadeyi_coz(metin)
    turev = turev_al(ifade, "x")
    return fonksiyona_cevir(ifade, "x"), fonksiyona_cevir(turev, "x"), ifade, turev


f, df, ifade, turev = fonk_ve_turev("x^3 - 2x - 5")
print(f"f(x)  = {ifade}")
print(f"f'(x) = {turev}   (SymPy ile sembolik türev)\n")

print("1) NEWTON-RAPHSON: x0 = 2, |f(x)| < 1e-4")
n = newton_raphson(f, df, 2, tol=1e-4, max_iter=50)
tablo_yazdir(n, basamak=7)
print(f"\nKök ≈ {n.deger:.12f}   gerçek hata = {abs(n.deger - GERCEK_KOK):.2e}")
print(f"{n.durma_nedeni}")
print(f"Değerlendirme: f {n.parametreler['f_degerlendirme']} kez + f' {n.parametreler['turev_degerlendirme']} kez")

print("\n2) KARESEL YAKINSAMA: her adımda hata (çok küçük tolerans, x0 = 3)")
n2 = newton_raphson(f, df, 3, tol=1e-14, max_iter=20, olcut="x")
for satir in n2.iterasyonlar:
    print(f"   n={satir['n']}  x = {satir['x_(n+1)']:.15f}   hata = {abs(satir['x_(n+1)'] - GERCEK_KOK):.1e}")

print("\n3) DÖRT YÖNTEMİN KARŞILAŞTIRMASI (aynı problem, |f| < 1e-4)")
sonuclar = [("Bisection [2,3]", bisection(f, 2, 3, tol=1e-4)),
            ("Regula Falsi [2,3]", regula_falsi(f, 2, 3, tol=1e-4)),
            ("Secant x0=2, x1=3", secant(f, 2, 3, tol=1e-4)),
            ("Newton x0=2", n)]
print(f"   {'Yöntem':20} {'İterasyon':>9} {'Değerlendirme':>14} {'Gerçek hata':>12}")
for ad, r in sonuclar:
    print(f"   {ad:20} {len(r.iterasyonlar):>9} {r.fonksiyon_degerlendirme:>14} {abs(r.deger - GERCEK_KOK):>12.2e}")

print("\n4) YATAY TEĞET: x^2 - 4, x0 = 0  (f'(0) = 0)")
g, dg, _, _ = fonk_ve_turev("x^2 - 4")
r4 = newton_raphson(g, dg, 0)
print(f"   Yakınsadı mı? {r4.yakinsadi}  |  {r4.durma_nedeni}")

print("\n5) DÖNGÜ: x^3 - 2x + 2, x0 = 0  (0 -> 1 -> 0 -> 1 ...)")
h, dh, _, _ = fonk_ve_turev("x^3 - 2x + 2")
r5 = newton_raphson(h, dh, 0)
tablo_yazdir(r5, basamak=5)
print(f"   Yakınsadı mı? {r5.yakinsadi}  |  {r5.durma_nedeni}")
r5b = newton_raphson(h, dh, -2)
print(f"   Aynı fonksiyon, x0 = -2: kök ≈ {r5b.deger:.6f}  |  {r5b.durma_nedeni}")