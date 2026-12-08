from numerics.core import tablo_yazdir
from numerics.expr import fonksiyona_cevir, ifadeyi_coz, karmasik_fonksiyona_cevir, turev_al
from numerics.roots import bisection, muller, newton_raphson, regula_falsi, secant

GERCEK_KOK = 2.0945514815423265
ifade = ifadeyi_coz("x^3 - 2x - 5")
f = fonksiyona_cevir(ifade, "x")
df = fonksiyona_cevir(turev_al(ifade, "x"), "x")

print("1) MÜLLER: x^3 - 2x - 5 = 0, x0 = 2, x1 = 2.5, x2 = 3, |Δx| < 1e-4")
m = muller(f, 2, 2.5, 3, tol=1e-4, max_iter=50)
tablo_yazdir(m, basamak=6)
print(f"\nKök ≈ {m.deger:.12f}   gerçek hata = {abs(m.deger - GERCEK_KOK):.2e}")
print(f"{m.durma_nedeni}  |  fonksiyon değerlendirme: {m.fonksiyon_degerlendirme}")

print("\n2) BEŞ YÖNTEMİN KARŞILAŞTIRMASI (x^3 - 2x - 5, tol = 1e-4)")
sonuclar = [("Bisection [2,3]", bisection(f, 2, 3, tol=1e-4)),
            ("Regula Falsi [2,3]", regula_falsi(f, 2, 3, tol=1e-4)),
            ("Secant 2, 3", secant(f, 2, 3, tol=1e-4)),
            ("Newton 2", newton_raphson(f, df, 2, tol=1e-4)),
            ("Müller 2, 2.5, 3", m)]
print(f"   {'Yöntem':20} {'İterasyon':>9} {'Değerlendirme':>14} {'Gerçek hata':>12}")
for ad, r in sonuclar:
    print(f"   {ad:20} {len(r.iterasyonlar):>9} {r.fonksiyon_degerlendirme:>14} "
          f"{abs(r.deger - GERCEK_KOK):>12.2e}")

print("\n3) KARMAŞIK KÖK: x^2 + 1 = 0 (gerçel kökü yok; kökleri ±i)")
g_karmasik = karmasik_fonksiyona_cevir(ifadeyi_coz("x^2 + 1"), "x")
m3 = muller(g_karmasik, -1, 0.5, 1, tol=1e-8)
print(f"   Müller (karmaşık izinli): kök = {m3.deger}  |  {m3.durma_nedeni}")
for u in m3.uyarilar:
    print(f"   ⚠ {u}")

print("\n4) AYNI SORU, karmaşık sayıya izin verilmeden")
g = fonksiyona_cevir(ifadeyi_coz("x^2 + 1"), "x")
m4 = muller(g, -1, 0.5, 1, karmasik_izin=False)
print(f"   Yakınsadı mı? {m4.yakinsadi}  |  {m4.durma_nedeni}")
print(f"   Uyarılar: {m4.uyarilar}")
print(f"   Karşılaştırma — Bisection: {bisection(g, -1, 1).durma_nedeni}")

print("\n5) GEÇERSİZ BAŞLANGIÇ: üç noktadan ikisi aynı")
print(f"   {muller(f, 2, 2, 3).durma_nedeni}")