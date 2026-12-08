from numerics.core import tablo_yazdir
from numerics.expr import (cok_degiskenli_fonksiyon, fonksiyona_cevir, ifadeyi_coz,
                           jakobiyen_sonsuz_normu, sabit_nokta_ifadesi, turev_al)
from numerics.fixed_point import sabit_nokta, sabit_nokta_sistem

GERCEK_KOK = 2.0945514815423265


def g_ve_turev(metin):
    g = sabit_nokta_ifadesi(metin)
    return fonksiyona_cevir(g, "x"), fonksiyona_cevir(turev_al(g, "x"), "x"), g


print("1) x^3 - 2x - 5 = 0 İÇİN ÜÇ FARKLI x = g(x) DÜZENLEMESİ (x0 = 2, tol = 1e-6)")
for metin in ["x = (2x + 5)^(1/3)", "x = (x^3 - 5)/2", "x = 5/(x^2 - 2)"]:
    g, dg, ifade = g_ve_turev(metin)
    s = sabit_nokta(g, 2, tol=1e-6, max_iter=30, dg=dg)
    deger = f"{s.deger:.8f}" if isinstance(s.deger, float) else s.deger
    print(f"\n   g(x) = {ifade}    |g'(x0)| = {abs(dg(2)):.3f}   |g'(kök)| = {abs(dg(GERCEK_KOK)):.3f}")
    print(f"   {'✓' if s.yakinsadi else '✗'} {len(s.iterasyonlar)} iterasyon, son değer {deger}  |  {s.durma_nedeni}")
    for u in s.uyarilar:
        print(f"   ⚠ {u}")

print("\n2) YAKINSAYAN DÜZENLEMENİN TABLOSU: x = (2x + 5)^(1/3)")
g, dg, _ = g_ve_turev("x = (2x + 5)^(1/3)")
s = sabit_nokta(g, 2, tol=1e-6, dg=dg)
tablo_yazdir(s, basamak=7)
print(f"   'oran' sütunu |g'(x*)| = {abs(dg(s.deger)):.4f} değerine yaklaşıyor (doğrusal yakınsama hızı).")

print("\n3) x = cos(x), x0 = 1")
g, dg, _ = g_ve_turev("x = cos(x)")
s = sabit_nokta(g, 1, tol=1e-6, dg=dg)
print(f"   x* ≈ {s.deger:.8f}  |  {len(s.iterasyonlar)} iterasyon  |  |g'(x*)| = {abs(dg(s.deger)):.4f}")

print("\n4) DOĞRUSAL OLMAYAN SİSTEM:  x = (x^2 + y^2 + 8)/10,  y = (x*y^2 + x + 8)/10,  X0 = (0, 0)")
ifadeler = [ifadeyi_coz("(x^2 + y^2 + 8)/10"), ifadeyi_coz("(x*y^2 + x + 8)/10")]
G = cok_degiskenli_fonksiyon(ifadeler, ["x", "y"])
J = jakobiyen_sonsuz_normu(ifadeler, ["x", "y"])
ss = sabit_nokta_sistem(G, [0, 0], tol=1e-5, jak_norm=J, adlar=["x", "y"])
tablo_yazdir(ss, basamak=7)
print(f"   Çözüm ≈ ({ss.deger[0]:.6f}, {ss.deger[1]:.6f})  |  {ss.durma_nedeni}")
print(f"   ||J(X0)||∞ = {ss.parametreler['||J(x0)||∞']:.3f},  ||J(X*)||∞ = {J(ss.deger):.3f}  (< 1 → yakınsama)")