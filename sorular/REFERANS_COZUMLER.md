# Referans çözümler (adım adım)

Bu dosya `sorular/referans_cozumler.py` tarafından otomatik üretilir; elle düzenlemeyin. Bütün tablolar bu betikteki ayrı, kısa kodla hesaplanmıştır (projenin hesaplama motoru kullanılmamıştır).

## I1

> f(x) = e^(-x^2) fonksiyonunun [0, 1] aralığındaki integralini bileşik trapez yöntemiyle n = 4 alarak hesaplayınız.

**Formül (bileşik trapez):** I ≈ (h/2)·[f(x₀) + 2f(x₁) + … + 2f(xₙ₋₁) + f(xₙ)], h = (b − a)/n

h = (b − a)/n = (1 − 0)/4 = 0.25

| i | xᵢ | e^(−xᵢ²) | ağırlık | ağırlık·f |
|---|---|---|---|---|
| 0 | 0 | 1 | 1 | 1 |
| 1 | 0.25 | 0.93941306 | 2 | 1.8788261 |
| 2 | 0.5 | 0.77880078 | 2 | 1.5576016 |
| 3 | 0.75 | 0.56978282 | 2 | 1.1395656 |
| 4 | 1 | 0.36787944 | 1 | 0.36787944 |

Toplam = 5.943872782  →  I ≈ (h/2)·Toplam = (0.25/2)·5.943872782 = **0.7429840978**

Not: Gerçek değer √π/2·erf(1) ≈ 0.7468241; n = 4 için mutlak hata ≈ 0.00384. Hata h² ile orantılıdır (n = 8 alınırsa yaklaşık 4 kat küçülür).

## I2

> Düz bir yolda hareket eden bir aracın hızı v(t) = 3t^2 + 2t (m/s) bağıntısıyla veriliyor; t saniye cinsindendir. (a) Aracın ilk 4 saniyede aldığı yolu bileşik trapez yöntemiyle n = 8 alt aralık kullanarak hesaplayınız. (b) Gerçek yolu analitik olarak bulup trapez sonucunun mutlak hatasını veriniz.

**Model:** Yol = ∫₀⁴ v(t) dt (hızın zamana göre integrali).

**(a)** Bileşik trapez, n = 8:

h = (b − a)/n = (4 − 0)/8 = 0.5

| i | xᵢ | v(t) | ağırlık | ağırlık·f |
|---|---|---|---|---|
| 0 | 0 | 0 | 1 | 0 |
| 1 | 0.5 | 1.75 | 2 | 3.5 |
| 2 | 1 | 5 | 2 | 10 |
| 3 | 1.5 | 9.75 | 2 | 19.5 |
| 4 | 2 | 16 | 2 | 32 |
| 5 | 2.5 | 23.75 | 2 | 47.5 |
| 6 | 3 | 33 | 2 | 66 |
| 7 | 3.5 | 43.75 | 2 | 87.5 |
| 8 | 4 | 56 | 1 | 56 |

Toplam = 322  →  I ≈ (h/2)·Toplam = (0.5/2)·322 = **80.5**

**(b)** Analitik: ∫₀⁴ (3t² + 2t) dt = [t³ + t²]₀⁴ = 64 + 16 = 80 m.

Mutlak hata = |80.5 − 80| = **0.5 m**. Fonksiyon dışbükey (v'' = 6 > 0) olduğundan trapez fazla tahmin eder. Hata formülüyle kontrol: −(b−a)h²f''/12 = −4·0.25·6/12 = −0.5 (trapez − gerçek = +0.5).

## I3

> f(x) = sin(x) fonksiyonunun [0, π] aralığındaki integrali için (a) basit trapez, (b) n = 4 ile bileşik trapez, (c) n = 8 ile bileşik trapez sonuçlarını hesaplayınız. (d) Gerçek değer 2 olduğuna göre basit trapezin neden bu kadar kötü sonuç verdiğini ve n iki katına çıkınca hatanın yaklaşık kaç kat azaldığını açıklayınız.

**(a)** Basit trapez (n = 1): I ≈ (b − a)/2·[f(a) + f(b)] = π/2·[sin 0 + sin π] = π/2·[0 + 0] = **0**

**(b)** n = 4:

h = (b − a)/n = (3.1415927 − 0)/4 = 0.78539816

| i | xᵢ | sin xᵢ | ağırlık | ağırlık·f |
|---|---|---|---|---|
| 0 | 0 | 0 | 1 | 0 |
| 1 | 0.78539816 | 0.70710678 | 2 | 1.4142136 |
| 2 | 1.5707963 | 1 | 2 | 2 |
| 3 | 2.3561945 | 0.70710678 | 2 | 1.4142136 |
| 4 | 3.1415927 | 1.2246468e-16 | 1 | 1.2246468e-16 |

Toplam = 4.828427125  →  I ≈ (h/2)·Toplam = (0.78539816/2)·4.828427125 = **1.896118898**

**(c)** n = 8:

h = (b − a)/n = (3.1415927 − 0)/8 = 0.39269908

| i | xᵢ | sin xᵢ | ağırlık | ağırlık·f |
|---|---|---|---|---|
| 0 | 0 | 0 | 1 | 0 |
| 1 | 0.39269908 | 0.38268343 | 2 | 0.76536686 |
| 2 | 0.78539816 | 0.70710678 | 2 | 1.4142136 |
| 3 | 1.1780972 | 0.92387953 | 2 | 1.8477591 |
| 4 | 1.5707963 | 1 | 2 | 2 |
| 5 | 1.9634954 | 0.92387953 | 2 | 1.8477591 |
| 6 | 2.3561945 | 0.70710678 | 2 | 1.4142136 |
| 7 | 2.7488936 | 0.38268343 | 2 | 0.76536686 |
| 8 | 3.1415927 | 1.2246468e-16 | 1 | 1.2246468e-16 |

Toplam = 10.05467898  →  I ≈ (h/2)·Toplam = (0.39269908/2)·10.05467898 = **1.974231602**

**(d)** Basit trapez yalnızca uç noktalara bakar; sin(0) = sin(π) = 0 olduğu için aradaki bütün alanı (gerçek değer 2) kaçırır. Hatalar: n = 4 → 0.103881, n = 8 → 0.0257684; oran 4.0313 ≈ 4. Bileşik trapezin hatası O(h²) olduğu için h yarıya inince hata yaklaşık 4 kat azalır.

## K1

> x^3 - 2x - 5 = 0 denkleminin kökünü x0 = 2 alarak Newton-Raphson yöntemiyle 0,0001 toleransla bulunuz.

**Formül:** xₙ₊₁ = xₙ − f(xₙ)/f'(xₙ), f(x) = x³ − 2x − 5, f'(x) = 3x² − 2

| n | xₙ | f(xₙ) | f'(xₙ) | xₙ₊₁ = xₙ − f/f' | ∣xₙ₊₁ − xₙ∣ |
|---|---|---|---|---|---|
| 1 | 2 | -1 | 10 | 2.1 | 0.1 |
| 2 | 2.1 | 0.061 | 11.23 | 2.094568121 | 0.00543 |
| 3 | 2.094568121 | 0.00018572317 | 11.161647 | 2.094551482 | 1.66e-05 |

Durma: 3. iterasyonda |xₙ₊₁ − xₙ| = 1.66e-05 < 0.0001.

Sonuç: **x ≈ 2.094551482**. Karesel yakınsama: doğru basamak sayısı her adımda yaklaşık iki katına çıkıyor.

## K2

> Küresel bir su deposunun hacmi V = (4/3)·π·r^3 bağıntısıyla hesaplanır; r metre cinsinden yarıçaptır. Deponun hacminin 10 m^3 olması için yarıçapın ne olması gerektiğini [1, 2] metre başlangıç aralığıyla bisection yöntemini kullanarak 10^-3 toleransla bulunuz.

**Model:** (4/3)πr³ = 10  →  f(r) = (4/3)πr³ − 10 = 0.

Ön koşul: f(1) = -5.81121 < 0, f(2) = 23.5103 > 0 → işaret değişiyor, [1, 2]'de kök var.

| n | a | b | c = (a+b)/2 | f(c) | kök nerede | (b−a)/2 |
|---|---|---|---|---|---|---|
| 1 | 1 | 2 | 1.5 | 4.137 | sol yarı | 0.5 |
| 2 | 1 | 1.5 | 1.25 | -1.819 | sağ yarı | 0.25 |
| 3 | 1.25 | 1.5 | 1.375 | 0.8892 | sol yarı | 0.125 |
| 4 | 1.25 | 1.375 | 1.3125 | -0.5292 | sağ yarı | 0.0625 |
| 5 | 1.3125 | 1.375 | 1.34375 | 0.1635 | sol yarı | 0.0312 |
| 6 | 1.3125 | 1.34375 | 1.328125 | -0.1869 | sağ yarı | 0.0156 |
| 7 | 1.328125 | 1.34375 | 1.3359375 | -0.01272 | sağ yarı | 0.00781 |
| 8 | 1.3359375 | 1.34375 | 1.33984375 | 0.07514 | sol yarı | 0.00391 |
| 9 | 1.3359375 | 1.33984375 | 1.33789062 | 0.03114 | sol yarı | 0.00195 |
| 10 | 1.3359375 | 1.33789062 | 1.33691406 | 0.009193 | sol yarı | 0.000977 |

Durma: 10. iterasyonda (b − a)/2 = 0.000977 < 0.001; kök ≈ c.

Sonuç: **r ≈ 1.336914 m**. (Analitik: (30/(4π))^(1/3) ≈ 1.3365046 m.)

## K3

> f(x) = x^3 - 3x + 1 denklemi için (a) x0 = 1 başlangıç değeriyle Newton-Raphson yöntemi uygulanabilir mi? Gerekçesini açıklayınız. (b) x0 = 0 başlangıç değeriyle Newton-Raphson yöntemini 10^-6 toleransla uygulayarak kökü bulunuz.

**(a)** f'(x) = 3x² − 3 → f'(1) = 3 − 3 = **0**. Newton adımı x₁ = 1 − f(1)/f'(1) = 1 − (−1)/0: sıfıra bölme. Teğet yatay olduğu için x eksenini kesmez → x0 = 1 ile Newton **uygulanamaz**.

**(b)** x0 = 0:

| n | xₙ | f(xₙ) | f'(xₙ) | xₙ₊₁ = xₙ − f/f' | ∣xₙ₊₁ − xₙ∣ |
|---|---|---|---|---|---|
| 1 | 0 | 1 | -3 | 0.3333333333 | 0.333 |
| 2 | 0.3333333333 | 0.037037037 | -2.6666667 | 0.3472222222 | 0.0139 |
| 3 | 0.3472222222 | 0.00019558042 | -2.6383102 | 0.3472963532 | 7.41e-05 |
| 4 | 0.3472963532 | 5.7247785e-09 | -2.6381557 | 0.3472963553 | 2.17e-09 |

Durma: 4. iterasyonda |xₙ₊₁ − xₙ| = 2.17e-09 < 1e-06.

Sonuç: **x ≈ 0.3472963553** (denklemin üç kökünden [0, 1] aralığındaki).

## K4

> x^2 - 2 = 0 denkleminin pozitif kökünü (a) x0 = 1, x1 = 2 başlangıç değerleriyle Secant, (b) [1, 2] aralığında Regula Falsi, (c) x0 = 0, x1 = 1, x2 = 2 değerleriyle Müller yöntemiyle 10^-6 toleransla bulunuz. Yöntemleri iterasyon sayısı bakımından karşılaştırınız.

**(a) Secant**, x0 = 1, x1 = 2:

| n | xₙ₋₁ | xₙ | f(xₙ) | xₙ₊₁ | ∣xₙ₊₁ − xₙ∣ |
|---|---|---|---|---|---|
| 1 | 1 | 2 | 2 | 1.333333333 | 0.667 |
| 2 | 2 | 1.333333333 | -0.22222222 | 1.4 | 0.0667 |
| 3 | 1.333333333 | 1.4 | -0.04 | 1.414634146 | 0.0146 |
| 4 | 1.4 | 1.414634146 | 0.001189768 | 1.414211438 | 0.000423 |
| 5 | 1.414634146 | 1.414211438 | -6.0072868e-06 | 1.414213562 | 2.12e-06 |
| 6 | 1.414211438 | 1.414213562 | -8.9314556e-10 | 1.414213562 | 3.16e-10 |

Formül: xₙ₊₁ = xₙ − f(xₙ)·(xₙ − xₙ₋₁)/(f(xₙ) − f(xₙ₋₁)). Durma: 6. iterasyonda |Δx| < 1e-06.

**(b) Regula Falsi**, [1, 2]:

| n | a | b | c = b − f(b)(b−a)/(f(b)−f(a)) | f(c) |
|---|---|---|---|---|
| 1 | 1 | 2 | 1.333333333 | -0.2222 |
| 2 | 1.333333333 | 2 | 1.4 | -0.04 |
| 3 | 1.4 | 2 | 1.411764706 | -0.00692 |
| 4 | 1.411764706 | 2 | 1.413793103 | -0.001189 |
| 5 | 1.413793103 | 2 | 1.414141414 | -0.0002041 |
| 6 | 1.414141414 | 2 | 1.414201183 | -3.501e-05 |
| 7 | 1.414201183 | 2 | 1.414211438 | -6.007e-06 |
| 8 | 1.414211438 | 2 | 1.414213198 | -1.031e-06 |
| 9 | 1.414213198 | 2 | 1.4142135 | -1.768e-07 |

Durma: 9. iterasyonda |f(c)| = 1.77e-07 < 1e-06. Not: uç noktalardan biri (burada b = 2) hiç değişmez; bu yüzden yakınsama yavaştır.

**(c) Müller**, x0 = 0, x1 = 1, x2 = 2:

| n | x₀ | x₁ | x₂ | a | b | c | x₃ | ∣x₃ − x₂∣ |
|---|---|---|---|---|---|---|---|---|
| 1 | 0 | 1 | 2 | 1 | 4 | 2 | 1.414213562 | 0.586 |
| 2 | 1 | 2 | 1.414213562 | 1 | 2.82843 | -4.44089e-16 | 1.414213562 | 2.22e-16 |

Her adımda üç noktadan geçen parabol p(x) = a(x−x₂)² + b(x−x₂) + c kurulur; x₃ = x₂ − 2c/(b ± √(b² − 4ac)) (paydası mutlak değerce büyük olan işaret). Durma: 2. iterasyonda |x₃ − x₂| < 1e-06.

**Karşılaştırma:** f ikinci dereceden olduğu için Müller'in parabolü fonksiyonun kendisidir; kökü ilk adımda tam bulur. Secant süperdoğrusal (≈1.618 mertebe) yakınsar. Regula Falsi her adımda kökü aralıkta tutar (garanti) ama bir uç sabit kaldığı için doğrusal ve yavaştır.

## S1

> x = cos(x) denklemini sabit nokta iterasyonuyla x0 = 1 alarak 10^-4 toleransla çözünüz.

**Formül:** xₙ₊₁ = g(xₙ) = cos(xₙ). Yakınsama koşulu: |g'(x*)| = |sin(0.739)| ≈ 0.674 < 1 → yakınsar (doğrusal, hata her adımda ≈ 0.674 katına iner; bu yüzden adım sayısı fazladır).

| n | xₙ | xₙ₊₁ = cos(xₙ) | ∣xₙ₊₁ − xₙ∣ |
|---|---|---|---|
| 1 | 1 | 0.5403023059 | 0.46 |
| 2 | 0.5403023059 | 0.8575532158 | 0.317 |
| 3 | 0.8575532158 | 0.6542897905 | 0.203 |
| 4 | 0.6542897905 | 0.7934803587 | 0.139 |
| 5 | 0.7934803587 | 0.7013687736 | 0.0921 |
| 6 | 0.7013687736 | 0.7639596829 | 0.0626 |
| 7 | 0.7639596829 | 0.722102425 | 0.0419 |
| 8 | 0.722102425 | 0.7504177618 | 0.0283 |
| 9 | 0.7504177618 | 0.7314040424 | 0.019 |
| 10 | 0.7314040424 | 0.7442373549 | 0.0128 |
| 11 | 0.7442373549 | 0.7356047404 | 0.00863 |
| 12 | 0.7356047404 | 0.7414250866 | 0.00582 |
| 13 | 0.7414250866 | 0.7375068905 | 0.00392 |
| 14 | 0.7375068905 | 0.7401473356 | 0.00264 |
| 15 | 0.7401473356 | 0.7383692041 | 0.00178 |
| 16 | 0.7383692041 | 0.7395672022 | 0.0012 |
| 17 | 0.7395672022 | 0.7387603199 | 0.000807 |
| 18 | 0.7387603199 | 0.7393038924 | 0.000544 |
| 19 | 0.7393038924 | 0.7389377567 | 0.000366 |
| 20 | 0.7389377567 | 0.7391843998 | 0.000247 |
| 21 | 0.7391843998 | 0.7390182624 | 0.000166 |
| 22 | 0.7390182624 | 0.7391301765 | 0.000112 |
| 23 | 0.7391301765 | 0.7390547907 | 7.54e-05 |

Durma: 23. iterasyonda |Δx| = 7.54e-05 < 0.0001.

Sonuç: **x* ≈ 0.73905479** (gerçek 0.7390851332).

## S2

> x^2 - x - 2 = 0 denkleminin x = 2 kökü sabit nokta iterasyonuyla aranacaktır. (a) x = x^2 - 2 düzenlemesiyle x0 = 2,5 başlangıç değerinden iterasyon yakınsar mı? Yakınsama koşuluyla gerekçelendiriniz. (b) x = √(x + 2) düzenlemesiyle x0 = 2,5 alarak 10^-5 toleransla kökü bulunuz.

**(a)** g(x) = x² − 2 → g'(x) = 2x, |g'(2)| = 4 > 1 → sabit nokta **itici**, iterasyon **yakınsamaz**. İlk adımlar:

| n | xₙ | xₙ₊₁ = xₙ² − 2 |
|---|---|---|
| 1 | 2.5 | 4.25 |
| 2 | 4.25 | 16.0625 |
| 3 | 16.0625 | 256.00391 |
| 4 | 256.00391 | 65536 |
| 5 | 65536 | 4.2949673e+09 |

Değerler köke yaklaşmak yerine hızla büyüyor (ıraksama).

**(b)** g(x) = √(x + 2) → g'(x) = 1/(2√(x + 2)), |g'(2)| = 1/4 < 1 → yakınsar.

| n | xₙ | xₙ₊₁ = √(xₙ + 2) | ∣xₙ₊₁ − xₙ∣ |
|---|---|---|---|
| 1 | 2.5 | 2.121320344 | 0.379 |
| 2 | 2.121320344 | 2.03010353 | 0.0912 |
| 3 | 2.03010353 | 2.007511776 | 0.0226 |
| 4 | 2.007511776 | 2.001877063 | 0.00563 |
| 5 | 2.001877063 | 2.000469211 | 0.00141 |
| 6 | 2.000469211 | 2.000117299 | 0.000352 |
| 7 | 2.000117299 | 2.000029325 | 8.8e-05 |
| 8 | 2.000029325 | 2.000007331 | 2.2e-05 |
| 9 | 2.000007331 | 2.000001833 | 5.5e-06 |

Durma: 9. iterasyonda |Δx| = 5.5e-06 < 1e-05.

Sonuç: **x* ≈ 2.0000018** (gerçek kök 2).

## S3

> x^2 - 10x + y^2 + 8 = 0 ve x·y^2 + x - 10y + 8 = 0 doğrusal olmayan sistemini x = (x^2 + y^2 + 8)/10, y = (x·y^2 + x + 8)/10 düzenlemesiyle, (x0, y0) = (0, 0) başlangıcından sabit nokta iterasyonu ile 10^-5 toleransla çözünüz.

**Formül:** xₖ₊₁ = (xₖ² + yₖ² + 8)/10, yₖ₊₁ = (xₖyₖ² + xₖ + 8)/10 (ikisi de k. adımın değerleriyle).

| k | xₖ | yₖ | ‖Δ‖∞ |
|---|---|---|---|
| 1 | 0.8 | 0.8 | 0.8 |
| 2 | 0.928 | 0.9312 | 0.131 |
| 3 | 0.972831744 | 0.973269983 | 0.0448 |
| 4 | 0.989365606 | 0.989435095 | 0.0165 |
| 5 | 0.995782611 | 0.995793654 | 0.00642 |
| 6 | 0.998318801 | 0.998320563 | 0.00254 |
| 7 | 0.999328437 | 0.999328719 | 0.00101 |
| 8 | 0.999731521 | 0.999731566 | 0.000403 |
| 9 | 0.999892632 | 0.999892639 | 0.000161 |
| 10 | 0.999957057 | 0.999957058 | 6.44e-05 |
| 11 | 0.999982823 | 0.999982823 | 2.58e-05 |
| 12 | 0.999993129 | 0.999993129 | 1.03e-05 |
| 13 | 0.999997252 | 0.999997252 | 4.12e-06 |

Durma: 13. iterasyonda ‖Δ‖∞ < 10⁻⁵. Sonuç: **(x, y) ≈ (0.99999725, 0.99999725)** (gerçek (1, 1)). Yakınsama koşulu: (1, 1) civarında Jacobi matrisinin ∞-normu max(|2x/10| + |2y/10|, |(y²+1)/10| + |2xy/10|) = max(0.4, 0.4) = 0.4 < 1.

## D1

> 10x1 - x2 + 2x3 = 6, -x1 + 11x2 - x3 + 3x4 = 25, 2x1 - x2 + 10x3 - x4 = -11, 3x2 - x3 + 8x4 = 15 sistemini Jacobi yöntemiyle, sıfır başlangıç vektörü ve 10^-4 toleransla çözünüz.

**Formül (Jacobi):** xᵢ⁽ᵏ⁺¹⁾ = (bᵢ − Σⱼ≠ᵢ aᵢⱼ·xⱼ⁽ᵏ⁾)/aᵢᵢ — yeni değerler yalnızca **önceki** iterasyondan hesaplanır. Matris köşegen baskın; ρ(T_J) = 0.4264 < 1 → yakınsar.

| k | x1 | x2 | x3 | x4 | ‖x⁽ᵏ⁾ − x⁽ᵏ⁻¹⁾‖∞ |
|---|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 | — |
| 1 | 0.6 | 2.2727273 | -1.1 | 1.875 | 2.27 |
| 2 | 1.0472727 | 1.7159091 | -0.80522727 | 0.88522727 | 0.99 |
| 3 | 0.93263636 | 2.0533058 | -1.0493409 | 1.1308807 | 0.337 |
| 4 | 1.0151988 | 1.9536958 | -0.96810863 | 0.97384272 | 0.157 |
| 5 | 0.9889913 | 2.0114147 | -1.0102859 | 1.0213505 | 0.0577 |
| 6 | 1.0031987 | 1.9922413 | -0.99452174 | 0.99443374 | 0.0269 |
| 7 | 0.99812847 | 2.0023069 | -1.0019722 | 1.0035943 | 0.0101 |
| 8 | 1.0006251 | 1.9986703 | -0.99903558 | 0.99888839 | 0.00471 |
| 9 | 0.99967415 | 2.0004477 | -1.0003692 | 1.0006192 | 0.00178 |
| 10 | 1.0001186 | 1.9997679 | -0.99982814 | 0.99978598 | 0.000833 |
| 11 | 0.99994242 | 2.0000848 | -1.0000683 | 1.0001085 | 0.000323 |
| 12 | 1.0000221 | 1.999959 | -0.99996916 | 0.99995967 | 0.000149 |
| 13 | 0.99998973 | 2.0000158 | -1.0000126 | 1.0000192 | 5.96e-05 |

Durma: 13. iterasyonda ‖Δx‖∞ = 5.96e-05 < 0.0001.

Sonuç: **x ≈ (0.9999897, 2.000016, -1.000013, 1.000019)** (gerçek (1, 2, −1, 1)).

## D2

> Bir fabrika üç ürün üretmektedir; x, y ve z bu ürünlerin günlük üretim miktarlarıdır (ton). Kesim tezgâhı için 5x + y + z = 10 saat, montaj hattı için x + 4y + z = 12 saat, paketleme için x + y + 6z = 21 saat tam olarak kullanılmaktadır. Günlük üretim miktarlarını Gauss-Seidel yöntemiyle, sıfır başlangıç vektörü ve 10^-4 toleransla bulunuz.

**Model:** 5x + y + z = 10, x + 4y + z = 12, x + y + 6z = 21.

**Formül (Gauss-Seidel):** her bileşen hesaplanır hesaplanmaz sonraki satırda kullanılır. Köşegen baskın; ρ(T_GS) = 0.09129 < 1.

| k | x | y | z | ‖x⁽ᵏ⁾ − x⁽ᵏ⁻¹⁾‖∞ |
|---|---|---|---|---|
| 0 | 0 | 0 | 0 | — |
| 1 | 2 | 2.5 | 2.75 | 2.75 |
| 2 | 0.95 | 2.075 | 2.9958333 | 1.05 |
| 3 | 0.98583333 | 2.0045833 | 3.0015972 | 0.0704 |
| 4 | 0.99876389 | 1.9999097 | 3.0002211 | 0.0129 |
| 5 | 0.99997384 | 1.9999513 | 3.0000125 | 0.00121 |
| 6 | 1.0000072 | 1.9999951 | 2.9999996 | 4.38e-05 |

Durma: 6. iterasyonda ‖Δx‖∞ = 4.38e-05 < 0.0001.

Sonuç: **(x, y, z) ≈ (1.000007, 1.999995, 3) ton** (gerçek (1, 2, 3)).

## D3

> x + 2y = 3 ve 3x + y = 4 sistemi Jacobi yöntemiyle çözülecektir. (a) Denklemler bu sırayla kullanılırsa sıfır başlangıçtan Jacobi iterasyonu yakınsar mı? Gerekçelendiriniz. (b) Gerekirse denklemlerin sırasını değiştirerek sistemi Jacobi yöntemiyle 10^-5 toleransla çözünüz.

**(a)** A = [[1, 2], [3, 1]] köşegen baskın değil (|1| < |2|, |1| < |3|). ρ(T_J) = 2.4495 > 1 → Jacobi **yakınsamaz**:

| k | x | y | ‖Δx‖∞ |
|---|---|---|---|
| 0 | 0 | 0 | — |
| 1 | 3 | 4 | 4 |
| 2 | -5 | -5 | 9 |
| 3 | 13 | 19 | 24 |
| 4 | -35 | -35 | 54 |
| 5 | 73 | 109 | 144 |
| 6 | -215 | -215 | 324 |
| 7 | 433 | 649 | 864 |
| 8 | -1295 | -1295 | 1.94e+03 |

Fark her adımda büyüyor (≈ 2.45 katı).

**(b)** Sıra değiştirilirse: 3x + y = 4, x + 2y = 3 → köşegen baskın; ρ(T_J) = 0.40825 < 1.

| k | x | y | ‖x⁽ᵏ⁾ − x⁽ᵏ⁻¹⁾‖∞ |
|---|---|---|---|
| 0 | 0 | 0 | — |
| 1 | 1.3333333 | 1.5 | 1.5 |
| 2 | 0.83333333 | 0.83333333 | 0.667 |
| 3 | 1.0555556 | 1.0833333 | 0.25 |
| 4 | 0.97222222 | 0.97222222 | 0.111 |
| 5 | 1.0092593 | 1.0138889 | 0.0417 |
| 6 | 0.99537037 | 0.99537037 | 0.0185 |
| 7 | 1.0015432 | 1.0023148 | 0.00694 |
| 8 | 0.9992284 | 0.9992284 | 0.00309 |
| 9 | 1.0002572 | 1.0003858 | 0.00116 |
| 10 | 0.9998714 | 0.9998714 | 0.000514 |
| 11 | 1.0000429 | 1.0000643 | 0.000193 |
| 12 | 0.99997857 | 0.99997857 | 8.57e-05 |
| 13 | 1.0000071 | 1.0000107 | 3.22e-05 |
| 14 | 0.99999643 | 0.99999643 | 1.43e-05 |
| 15 | 1.0000012 | 1.0000018 | 5.36e-06 |

Durma: 15. iterasyonda ‖Δx‖∞ = 5.36e-06 < 1e-05.

Sonuç: **(x, y) ≈ (1.0000012, 1.0000018)** (gerçek (1, 1)).

## D4

> 4x1 + 3x2 = 24, 3x1 + 4x2 - x3 = 30, -x2 + 4x3 = -24 sistemini SOR yöntemiyle ω = 1,25 alarak, (1, 1, 1) başlangıç vektörü ve 10^-5 toleransla çözünüz.

**Formül (SOR):** xᵢ⁽ᵏ⁺¹⁾ = (1 − ω)xᵢ⁽ᵏ⁾ + ω·x̃ᵢ, x̃ᵢ = Gauss-Seidel değeri. ω = 1.25 > 1 aşırı gevşetme. ρ(T_SOR) = 0.25, ρ(T_GS) = 0.625 → SOR daha hızlı.

| k | x1 | x2 | x3 | ‖x⁽ᵏ⁾ − x⁽ᵏ⁻¹⁾‖∞ |
|---|---|---|---|---|
| 0 | 1 | 1 | 1 | — |
| 1 | 6.3125 | 3.5195312 | -6.6501465 | 7.65 |
| 2 | 2.6223145 | 3.9585266 | -4.6004238 | 3.69 |
| 3 | 3.1333027 | 4.0102646 | -5.0966863 | 0.511 |
| 4 | 2.9570512 | 4.0074838 | -4.9734897 | 0.176 |
| 5 | 3.0037211 | 4.002925 | -5.0057135 | 0.0467 |
| 6 | 2.9963276 | 4.0009262 | -4.9982822 | 0.00743 |
| 7 | 3.0000498 | 4.0002586 | -5.0003486 | 0.00372 |
| 8 | 2.9997451 | 4.0000653 | -4.9998924 | 0.000456 |
| 9 | 3.0000025 | 4.000015 | -5.0000222 | 0.000257 |
| 10 | 2.9999853 | 4.0000031 | -4.9999935 | 2.87e-05 |
| 11 | 3.0000008 | 4.0000005 | -5.0000015 | 1.55e-05 |
| 12 | 2.9999993 | 4.0000001 | -4.9999996 | 1.85e-06 |

Durma: 12. iterasyonda ‖Δx‖∞ = 1.85e-06 < 1e-05.

Sonuç: **x ≈ (2.9999993, 4.0000001, -4.9999996)** (gerçek (3, 4, −5)).

## E1

> f(x) = sin(x) fonksiyonunun x = 1 noktasındaki birinci türevini merkezi fark formülüyle h = 0,1 alarak hesaplayınız ve gerçek değerle karşılaştırınız.

**Formül (merkezi fark):** f'(x) ≈ [f(x + h) − f(x − h)]/(2h), kesme hatası O(h²).

f'(1) ≈ [sin(1.1) − sin(0.9)]/(2·0.1) = [0.89120736 − 0.78332691]/0.2 = **0.539402252**

Gerçek: cos(1) = 0.540302306; hata = 0.0009001 (teorik ≈ h²/6·|f'''(1)| = 0.01/6·cos(1) ≈ 0.0009005).

## E2

> Bir aracın konumu ölçülmüş ve şu tablo elde edilmiştir: t (s) = 0, 1, 2, 3, 4; x (m) = 0; 2,5; 12; 31,5; 64. (a) t = 2 s anındaki hızı merkezi farkla, (b) t = 0 s anındaki hızı ileri farkla, (c) t = 4 s anındaki hızı geri farkla hesaplayınız.

**Model:** hız = konumun zamana göre türevi, v = dx/dt; h = 1 s.

- **(a)** Merkezi: v(2) ≈ [x(3) − x(1)]/(2h) = (31.5 − 2.5)/2 = **14.5 m/s**
- **(b)** İleri: v(0) ≈ [x(1) − x(0)]/h = (2.5 − 0)/1 = **2.5 m/s**
- **(c)** Geri: v(4) ≈ [x(4) − x(3)]/h = (64 − 31.5)/1 = **32.5 m/s**

Uç noktalarda (t = 0 ve t = 4) merkezi fark kullanılamaz çünkü bir taraftaki veri yoktur; bu yüzden ileri/geri fark (O(h)) kullanılır, iç noktada daha doğru olan merkezi fark (O(h²)) tercih edilir.

## E3

> f(x) = e^x fonksiyonunun x = 0 noktasındaki ikinci türevini merkezi fark formülüyle (a) h = 0,1 ve (b) h = 0,01 için hesaplayınız. (c) Gerçek değer 1 olduğuna göre iki sonucun hatalarını karşılaştırıp hata mertebesini yorumlayınız.

**Formül:** f''(x) ≈ [f(x + h) − 2f(x) + f(x − h)]/h², kesme hatası O(h²).

- **(a)** h = 0.1: [e^0.1 − 2 + e^−0.1]/0.01 = [1.105170918 − 2 + 0.904837418]/0.01 = **1.000833611**
- **(b)** h = 0.01: [e^0.01 − 2 + e^−0.01]/0.0001 = **1.000008333**

**(c)** Hatalar: 0.0008336 ve 8.333e-06; oran ≈ 100.03. h 10 kat küçülünce hata ≈ 100 kat azalıyor → hata O(h²). (Teorik: h²/12·f''''(0) = h²/12 → 8.33·10⁻⁴ ve 8.33·10⁻⁶.) h çok daha küçük seçilirse (ör. 10⁻⁶) yuvarlama hatası baskın hâle gelir ve sonuç bozulur.

## Tutarlılık kontrolü

Her çözümün son değeri ile `soru_seti.json`'daki referans arasındaki fark:

| Soru | Şık | ∣çözüm − referans∣ | Tolerans içinde |
|---|---|---|---|
| I1 | — | 0 | ✓ |
| I2 | a | 0 | ✓ |
| I2 | b | 0 | ✓ |
| I3 | a | 0 | ✓ |
| I3 | b | 0 | ✓ |
| I3 | c | 0 | ✓ |
| K1 | — | 1.56e-10 | ✓ |
| K2 | — | 0.000409 | ✓ |
| K3 | b | 5.55e-17 | ✓ |
| K4 | a | 2.22e-16 | ✓ |
| K4 | b | 6.25e-08 | ✓ |
| K4 | c | 0 | ✓ |
| S1 | — | 3.03e-05 | ✓ |
| S2 | b | 1.83e-06 | ✓ |
| S3 | — | 2.75e-06 | ✓ |
| D1 | — | 1.92e-05 | ✓ |
| D2 | — | 7.25e-06 | ✓ |
| D3 | b | 1.79e-06 | ✓ |
| D4 | — | 6.87e-07 | ✓ |
| E1 | — | 0 | ✓ |
| E2 | a | 0 | ✓ |
| E2 | b | 0 | ✓ |
| E2 | c | 0 | ✓ |
| E3 | a | 2.22e-16 | ✓ |
| E3 | b | 0 | ✓ |

