# Sayısal integral: trapez yöntemi
<!-- GEÇİCİ NOT: Ders notları (A1–E1) gelince bu dosya onlarla değiştirilecek. -->

## Belirli integral ve sayısal integral
Belirli integral ∫ₐᵇ f(x) dx, f'nin [a, b] aralığında eğri altında kalan alanıdır; fiziksel olarak toplam miktarı (örneğin debinin integrali toplam hacmi) verir. Antitürevi kapalı biçimde bulunamayan fonksiyonlarda veya yalnızca tablo değerleri bilindiğinde integral sayısal olarak yaklaşık hesaplanır.

## Basit trapez kuralı
Eğri, uç noktaları birleştiren doğru ile değiştirilir ve tek bir yamuğun alanı alınır: I ≈ (b − a)·[f(a) + f(b)] / 2. Hatası E = −(b − a)³·f''(ξ) / 12'dir; f doğrusal ise kural tam sonuç verir.

## Bileşik trapez kuralı
Aralık n eşit alt aralığa bölünür (h = (b − a)/n) ve her alt aralığa basit trapez uygulanır: Tₙ = h·[f(x₀)/2 + f(x₁) + … + f(xₙ₋₁) + f(xₙ)/2]. Uç noktaların ağırlığı 1/2, iç noktaların ağırlığı 1'dir. n + 1 fonksiyon değerlendirmesi gerekir.

## Trapez kuralının hatası
Bileşik trapezin kesme hatası E = −(b − a)·h²·f''(ξ) / 12'dir, yani O(h²). h yarıya indirilince (n iki katına çıkınca) hata yaklaşık dörtte birine iner; ardışık farkların oranı 4'e yaklaşır. f'' işareti hatanın işaretini belirler: dışbükey fonksiyonlarda trapez integrali fazla tahmin eder.

## Richardson ile hata tahmini
Gerçek değer bilinmediğinde hata iki farklı n ile tahmin edilir: T₂ₙ'nin hatası ≈ (T₂ₙ − Tₙ) / 3. Bu düzeltme T₂ₙ'ye eklenirse daha doğru bir değer (Romberg'in ilk adımı, Simpson'a eşdeğer) elde edilir.

## Alt aralık sayısının seçimi
İstenen bir tolerans için hata formülünden h ≤ √(12·ε / ((b − a)·max|f''|)) koşulu kullanılarak n seçilebilir. Pratikte n ikiye katlanarak ardışık sonuçlar istenen toleransta değişmeyene kadar devam edilir.
