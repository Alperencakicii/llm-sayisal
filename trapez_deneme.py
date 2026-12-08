import math

from numerics.core import tablo_yazdir
from numerics.expr import fonksiyona_cevir, ifadeyi_coz
from numerics.integral import trapez_basit, trapez_bilesik, trapez_n_karsilastir

# Depo probleminin debisi: q(t) = 4 + 2 e^(-0,2 t)  [L/dk]
q = fonksiyona_cevir(ifadeyi_coz("4 + 2*e^(-0,2t)"), "t")
GERCEK = 16 + 10 * (1 - math.exp(-0.8))  # ∫_0^4 q dt (analitik; yalnızca kontrol için)

print("1) BASİT TRAPEZ: ∫_0^4 q(t) dt")
s1 = trapez_basit(q, 0, 4)
print(f"   T_1 = {s1.deger:.6f}   gerçek = {GERCEK:.6f}   hata = {abs(s1.deger - GERCEK):.2e}")

print("\n2) BİLEŞİK TRAPEZ, n = 8 (hesap tablosu)")
s8 = trapez_bilesik(q, 0, 4, 8)
tablo_yazdir(s8, basamak=7)
print(f"   h = {s8.parametreler['h']}   T_8 = {s8.deger:.8f}   ({s8.fonksiyon_degerlendirme} fonksiyon değerlendirmesi)")

print("\n3) ALT ARALIK SAYISININ ETKİSİ (depo problemi B şıkkı + kontrol)")
print(f"   {'n':>4} {'h':>8} {'T_n (L)':>14} {'Toplam hacim':>14} {'Gerçek hata':>12} "
      f"{'Hata tahmini':>13} {'Fark oranı':>10}")
for r in trapez_n_karsilastir(q, 0, 4, [8, 16, 32, 64]):
    tahmin = f"{r['hata_tahmini']:.2e}" if r["hata_tahmini"] is not None else "-"
    oran = f"{r['fark_orani']:.2f}" if r["fark_orani"] is not None else "-"
    print(f"   {r['n']:>4} {r['h']:>8.4f} {r['T_n']:>14.8f} {12 + r['T_n']:>14.8f} "
          f"{abs(r['T_n'] - GERCEK):>12.2e} {tahmin:>13} {oran:>10}")
print(f"   Analitik değer (kontrol): {GERCEK:.10f} L,  toplam hacim {12 + GERCEK:.10f} L")

print("\n4) HATALI DURUMLAR")
print(f"   n = 0         : {trapez_bilesik(q, 0, 4, 0).durma_nedeni}")
print(f"   1/x, [0, 1]   : {trapez_bilesik(fonksiyona_cevir(ifadeyi_coz('1/x'), 'x'), 0, 1, 4).durma_nedeni}")