from numerics.expr import degiskenleri_bul, esdeger_mi, fonksiyona_cevir, ifadeyi_coz

# Modellerin bize verdiği ve verebileceği farklı yazımlar
ornekler = [
    "x^3 - 2x - 5",                     # Gemma ve Llama'nın cevabı
    "f(x) = x^3 - 2x - 5",              # Qwen'in cevabı
    "x**3 - 2*x - 5",                   # beklediğimiz Python yazımı
    "x^3 - 2x - 5 = 0",                 # denklem biçimi
    "x^3 = 2x + 5",                     # iki tarafı dolu denklem
    "4 + 2*e^(-0,2t)",                  # depo problemindeki debi (Türkçe virgül)
    "q(t) = 4 + 2exp(-0.2t)",
    "__import__('os').system('dir')",   # kötü niyetli girdi: REDDEDİLMELİ
]

print("1) AYRIŞTIRMA")
for metin in ornekler:
    try:
        ifade = ifadeyi_coz(metin)
        print(f"  ✓ {metin!r:36} -> {ifade}    değişken: {degiskenleri_bul(ifade)}")
    except ValueError as hata:
        print(f"  ✗ {metin!r:36} -> REDDEDİLDİ: {hata}")

print("\n2) EŞDEĞERLİK (modelleme doğruluğu)")
beklenen = "x**3 - 2*x - 5"
for gelen in ["x^3 - 2x - 5", "f(x) = x^3 - 2x - 5", "x^3 - 2x + 5"]:
    print(f"  {gelen!r:26} == {beklenen!r}?  {esdeger_mi(gelen, beklenen)}")

print("\n3) SAYISAL FONKSİYON")
f = fonksiyona_cevir(ifadeyi_coz("x^3 - 2x - 5"), "x")
print(f"  f(2) = {f(2)}   f(3) = {f(3)}   -> işaret değişiyor mu? {f(2) * f(3) < 0}")