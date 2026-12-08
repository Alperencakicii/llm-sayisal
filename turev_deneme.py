import math

from numerics.core import tablo_yazdir
from numerics.diff import formul_metni, h_analizi, sayisal_turev
from numerics.expr import fonksiyona_cevir, ifadeyi_coz, turev_al

ifade = ifadeyi_coz("x^3 - 2x - 5")
f = fonksiyona_cevir(ifade, "x")
GERCEK_1 = fonksiyona_cevir(turev_al(ifade, "x"), "x")(2)                  # f'(2) = 10   (kontrol)
GERCEK_2 = fonksiyona_cevir(turev_al(turev_al(ifade, "x"), "x"), "x")(2)   # f''(2) = 12  (kontrol)

print("1) f(x) = x^3 - 2x - 5,  x = 2,  h = 0.1   (gerçek: f'(2) = 10, f''(2) = 12)")
print(f"   {'Formül':52} {'Yaklaşım':>12} {'Hata':>10}  Kesme")
for m, gercek in ((1, GERCEK_1), (2, GERCEK_2)):
    for tur in ("ileri", "geri", "merkezi"):
        s = sayisal_turev(f, 2, 0.1, m, tur)
        print(f"   {formul_metni(m, tur):52} {s.deger:>12.6f} {abs(s.deger - gercek):>10.2e}  "
              f"{s.parametreler['kesme_hatasi_mertebesi']}")

print("\n2) MERKEZİ FARK, f'(2), h = 0.1: hesap tablosu")
s = sayisal_turev(f, 2, 0.1, 1, "merkezi")
tablo_yazdir(s, basamak=8)
print(f"   {s.parametreler['formul']}  ->  ({s.iterasyonlar[1]['f(x_i)']:.6f} - ({s.iterasyonlar[0]['f(x_i)']:.6f})) "
      f"/ 0.2 = {s.deger:.6f}")

print("\n3) KESME ve YUVARLAMA HATASI: g(x) = e^x, x = 1, g'(1) = e")
g = fonksiyona_cevir(ifadeyi_coz("exp(x)"), "x")
h_listesi = [10.0 ** -k for k in range(1, 13)]
ileri = h_analizi(g, 1, h_listesi, 1, "ileri", gercek=math.e)
merkezi = h_analizi(g, 1, h_listesi, 1, "merkezi", gercek=math.e)
print(f"   {'h':>8} {'İleri hata':>12} {'oran':>7} {'Merkezi hata':>13} {'oran':>7}")
for a, b in zip(ileri, merkezi):
    o1 = f"{a['hata_orani']:.1f}" if "hata_orani" in a else "-"
    o2 = f"{b['hata_orani']:.1f}" if "hata_orani" in b else "-"
    isaret = "  ← ileri en iyi" if a.get("en_iyi") else ("  ← merkezi en iyi" if b.get("en_iyi") else "")
    if a.get("en_iyi") and b.get("en_iyi"):
        isaret = "  ← ikisi de en iyi"
    print(f"   {a['h']:>8.0e} {a['hata']:>12.2e} {o1:>7} {b['hata']:>13.2e} {o2:>7}{isaret}")
print("   Kesme hatası baskınken oran ≈ 10 (ileri, O(h)) ve ≈ 100 (merkezi, O(h^2)).")
print("   h çok küçülünce yuvarlama hatası (≈ ε/h) baskın hale gelir ve hata yeniden büyür.")

print("\n4) YÜKSEK MERTEBE: e^x, x = 1, merkezi fark (gerçek değerlerin hepsi e = 2.718282)")
for m, h in ((2, 1e-3), (3, 1e-2), (4, 1e-2)):
    s = sayisal_turev(g, 1, h, m, "merkezi")
    print(f"   {formul_metni(m, 'merkezi'):58} h = {h:g}:  {s.deger:.6f}  (hata {abs(s.deger - math.e):.1e})")

print("\n5) HATALI DURUMLAR")
print(f"   ln(x), x = 0.05, h = 0.1, geri fark: {sayisal_turev(fonksiyona_cevir(ifadeyi_coz('log(x)'), 'x'), 0.05, 0.1, 1, 'geri').durma_nedeni}")
print(f"   5. mertebe: {sayisal_turev(g, 1, 0.1, 5, 'merkezi').durma_nedeni}")