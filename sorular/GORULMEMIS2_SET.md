# Görülmemiş soru kümesi 2 (son genelleme ölçümü)

Görülmemiş küme 1'in bulgularına göre kod düzeltildiği için o küme artık 'görülmüş' sayılır. Bu küme sistemin geliştirilmesinde KULLANILMADI: sistem deneyden önce bu sorularda hiç çalıştırılmadı ve deneyden sonra bu sorulara bakılarak kod düzeltilmeyecek.

Dondurma özeti (SHA-256, gorulmemis2_set.json): `614349920a4615af723bf720d76ecfec1fb0c6c563260f84b9e2d8a43e301585`

| Konu | Soru sayısı |
|---|---|
| integral | 3 |
| kok_bulma | 3 |
| sabit_nokta | 3 |
| dogrusal_sistem | 3 |
| turev | 3 |

| Tür | Soru sayısı |
|---|---|
| doğrudan matematiksel | 6 |
| sözel | 5 |
| çok şıklı | 6 |
| uygulanabilirlik / hata teşhisi | 4 |

## H1 · integral · sözel

Doğrusal hareket eden bir aracın hızı v(t) = 3t^2 − 2t + 1 m/s olarak veriliyor. Aracın t = 0 ile t = 4 saniye arasında aldığı yolu, 8 alt aralıklı bileşik trapez kuralıyla yaklaşık olarak bulunuz.

- **yol (trapez, n=8)**: 52.5 (±5e-05) — metre; gerçek değer 52

*Referans:* trapez formülü numpy ile; çapraz kontrol: analitik integral ve trapez hata formülü

## H2 · integral · doğrudan matematiksel

sin(x) fonksiyonunun 0 ile π arasındaki integralini, aralığı n = 6 alt aralığa ayırarak bileşik trapez yöntemiyle hesaplayınız.

- **I (n=6)**: 1.954097233 (±5e-05) — gerçek değer 2

*Referans:* trapez formülü numpy ile; analitik değer 2

## H3 · integral · çok şıklı

e^x fonksiyonunun [0, 1] aralığındaki integralini (a) basit trapez kuralıyla, (b) dört alt aralıklı bileşik trapez kuralıyla yaklaşık olarak hesaplayınız.

- (a) **basit trapez**: 1.859140914 (±5e-05)
- (b) **bileşik trapez n = 4**: 1.727221905 (±5e-05)

*Referans:* trapez formülü numpy ile; gerçek değer e − 1

## H4 · kok_bulma · doğrudan matematiksel

cos(x) − x^2 = 0 denkleminin pozitif kökünü, x0 = 1 başlangıç değeriyle Newton yöntemini kullanarak ε = 10^-6 için hesaplayınız.

- **kök**: 0.8241323123 (±1e-06)

*Referans:* 200 adımlık sıkı bisection; |f| ≈ 0 kontrolü

## H5 · kok_bulma · sözel

Yukarı doğru atılan bir topun yerden yüksekliği h(t) = 20t − 4,9t^2 + 2 metredir. Topun yere çarptığı anı, 4 ile 5 saniye arasında regula falsi (yanlış konum) yöntemiyle 10^-4 toleransla bulunuz.

- **çarpma anı t**: 4.17929582 (±0.0001) — saniye

*Referans:* ikinci derece denklem formülü (analitik)

## H6 · kok_bulma · çok şıklı, uygulanabilirlik / hata teşhisi

f(x) = x^2 − 3 fonksiyonu veriliyor. (a) [2, 3] aralığında ikiye bölme yöntemi uygulanabilir mi? Gerekçesini yazınız. (b) Kökü [1, 2] aralığında ikiye bölme yöntemiyle 10^-4 toleransla bulunuz.

- (a) **uygulanabilirlik**: uygulanamaz — anahtar: f(2)·f(3) > 0; işaret değişimi yok
- (b) **kök**: 1.732050808 (±0.0001) — √3

*Referans:* analitik √3; uç değerlerinin işareti

## H7 · sabit_nokta · doğrudan matematiksel

x^3 + x − 1 = 0 denklemini x = 1/(1 + x^2) biçiminde yazarak, x0 = 0,5 değerinden başlayan sabit nokta iterasyonuyla 10^-5 toleransla çözünüz.

- **x***: 0.6823278038 (±1e-05)

*Referans:* 200 adımlık sıkı bisection (x³ + x − 1); |g'(x*)| < 1 kontrolü

## H8 · sabit_nokta · sözel, çok şıklı, uygulanabilirlik / hata teşhisi

Bir reaksiyonda denge derişimi x (mol/L), x^2 + x − 3 = 0 denklemini sağlamaktadır. (a) Denklem x = 3 − x^2 biçiminde düzenlenirse x0 = 1'den başlayan sabit nokta iterasyonu yakınsar mı? (b) x = √(3 − x) düzenlemesiyle x0 = 1'den başlayarak derişimi 10^-5 toleransla bulunuz.

- (a) **yakınsama**: yakinsamaz — anahtar: g'(x) = −2x; |g'(x*)| > 1; ıraksar
- (b) **x***: 1.302775638 (±1e-05) — mol/L; (−1 + √13)/2

*Referans:* analitik: (−1 + √13)/2; türev koşulları

## H9 · sabit_nokta · doğrudan matematiksel

u = (u^2 + v^2 + 8)/10 ve v = (u·v^2 + u + 8)/10 doğrusal olmayan sistemini (u, v) = (0, 0) başlangıcıyla sabit nokta iterasyonu kullanarak 10^-5 toleransla çözünüz.

- **(u, v)**: (1, 1) (±1e-05)

*Referans:* analitik çözüm (1, 1); kalıntı ≈ 0 ve adalet kontrolü

## H10 · dogrusal_sistem · doğrudan matematiksel

Katsayı matrisi A = [[5, −1, 1], [2, 8, −1], [−1, 1, 4]] ve sağ taraf vektörü b = [10, 11, 3] olan Ax = b sistemini, x(0) = (0, 0, 0) alarak Jacobi yöntemiyle 10^-5 toleransla çözünüz.

- **(x1, x2, x3)**: (2, 1, 1) (±1e-05)

*Referans:* numpy.linalg.solve; A·x = b kontrolü

## H11 · dogrusal_sistem · sözel

Bir diyetisyen üç besinin günlük porsiyon sayılarını p, q ve r ile gösteriyor. Besin gereksinimleri 4p + q = 9, p + 5q + 2r = 13 ve 2q + 6r = 20 eşitliklerini sağlamalıdır. Porsiyon sayılarını sıfırdan başlayarak Gauss-Seidel yöntemiyle 10^-4 toleransla hesaplayınız.

- **(p, q, r)**: (2, 1, 3) (±0.0001) — porsiyon

*Referans:* numpy.linalg.solve; A·x = b kontrolü

## H12 · dogrusal_sistem · çok şıklı, uygulanabilirlik / hata teşhisi

x + 4y = 9 ve 3x − y = 1 denklemlerinden oluşan sistem veriliyor. (a) Denklemler bu sırayla yazıldığında sıfır başlangıçlı Jacobi iterasyonu yakınsar mı? Nedenini açıklayınız. (b) Sistemi köşegen baskın olacak şekilde yeniden sıralayıp SOR yöntemiyle (ω = 1,1) sıfır başlangıçtan 10^-5 toleransla çözünüz.

- (a) **yakınsama**: yakinsamaz — anahtar: köşegen baskın değil; ρ > 1; ıraksar
- (b) **(x, y)**: (1, 2) (±1e-05)

*Referans:* numpy.linalg.solve; spektral yarıçap; SOR adalet kontrolü

## H13 · turev · doğrudan matematiksel

f(x) = √x fonksiyonunun x = 4 noktasındaki birinci türevini, adım büyüklüğü h = 0,1 olan geri fark formülüyle yaklaşık olarak bulunuz.

- **f'(4) geri fark**: 0.2515823419 (±5e-05) — gerçek değer 0,25

*Referans:* geri fark formülü doğrudan; gerçek türev 1/(2√x)

## H14 · turev · sözel, çok şıklı

Bir aracın t = 0, 1, 2, 3, 4 saniyelerindeki konumları sırasıyla 0; 4,5; 16; 33,5 ve 56 metre olarak ölçülmüştür. (a) t = 2 s anındaki hızı merkezi farkla, (b) aynı andaki ivmeyi ikinci türev için merkezi fark formülüyle hesaplayınız.

- (a) **hız (t = 2)**: 14.5 (±5e-05) — m/s
- (b) **ivme (t = 2)**: 6 (±5e-05) — m/s²

*Referans:* fark formülleri ölçüm değerleriyle doğrudan

## H15 · turev · çok şıklı, uygulanabilirlik / hata teşhisi

f(x) = e^x fonksiyonunun x = 1 noktasındaki türevini ileri fark formülüyle (a) h = 0,1 ve (b) h = 0,05 için hesaplayınız. (c) Gerçek türev e olduğuna göre, h yarıya indirildiğinde hatanın yaklaşık kaç kat azaldığını yorumlayınız.

- (a) **f'(1), h=0,1**: 2.858841955 (±5e-05)
- (b) **f'(1), h=0,05**: 2.787385792 (±5e-05)
- (c) **yorum**: hata yaklaşık 2 kat azalır — anahtar: ileri fark O(h); yaklaşık 2 kat

*Referans:* ileri fark formülü doğrudan; gerçek değer e

## Çapraz ve adalet kontrolleri

| Soru | Kontrol | Sonuç | Ayrıntı |
|---|---|---|---|
| H1 | trapez hatası formülü: I − T = −(b−a)h²f''/12 | ✓ | T = 52.5 |
| H2 | n büyükken analitik değere (2) yaklaşıyor | ✓ | T(n=6) = 1.9540972333 |
| H3 | bileşik trapez basit trapezden daha doğru | ✓ | basit 1.859141, bileşik 1.727222, gerçek 1.718282 |
| H4 | |f(kök)| ≈ 0 | ✓ | 0.824132312303 |
| H4 | tolerans ölçütü adil (Newton: durunca hata ≤ tol) | ✓ | hata 1.11e-16 ≤ 1e-06 |
| H5 | analitik kök [4, 5] içinde ve |h| ≈ 0 | ✓ | 4.1792958200 |
| H5 | tolerans ölçütü adil (regula falsi: durunca hata ≤ tol) | ✓ | hata 3.26e-06 ≤ 0.0001 |
| H6 | [2, 3] uçlarında işaret değişmiyor | ✓ | f(2) = 1, f(3) = 6 |
| H6 | tolerans ölçütü adil (ikiye bölme: durunca hata ≤ tol) | ✓ | hata 5.62e-05 ≤ 0.0001 |
| H7 | |g'(x*)| < 1 (yakınsar) | ✓ | x* = 0.6823278038, g' = -0.635 |
| H7 | tolerans ölçütü adil (sabit nokta: durunca hata ≤ tol) | ✓ | hata 3.38e-06 ≤ 1e-05 |
| H8 | x = 3 − x² için |g'(x*)| = 2x* > 1 (ıraksar) | ✓ | 2x* = 2.606 |
| H8 | x = √(3 − x) için |g'(x*)| < 1 | ✓ | g' = -0.384 |
| H8 | tolerans ölçütü adil (sabit nokta: durunca hata ≤ tol) | ✓ | hata 1.15e-06 ≤ 1e-05 |
| H9 | (1, 1) sistemi sağlıyor | ✓ | (1, 1) |
| H9 | tolerans ölçütü adil (sabit nokta sistemi: durunca hata ≤ tol) | ✓ | hata 2.75e-06 ≤ 1e-05 |
| H10 | A·x = b | ✓ | [2.0, 1.0, 1.0] |
| H10 | Jacobi ρ < 1 | ✓ | ρ = 0.3653 |
| H10 | tolerans ölçütü adil (Jacobi: durunca hata ≤ tol) | ✓ | hata 1.65e-06 ≤ 1e-05 |
| H11 | A·x = b | ✓ | [2.0, 1.0, 3.0] |
| H11 | Gauss-Seidel ρ < 1 | ✓ | ρ = 0.1833 |
| H11 | tolerans ölçütü adil (Gauss-Seidel: durunca hata ≤ tol) | ✓ | hata 1.09e-05 ≤ 0.0001 |
| H12 | verilen sırada Jacobi ρ ≥ 1 (ıraksar) | ✓ | ρ = 3.464 |
| H12 | çözüm (1, 2) | ✓ | [1.0, 2.0] |
| H12 | tolerans ölçütü adil (SOR ω = 1,1 (yer değiştirilmiş): durunca hata ≤ tol) | ✓ | hata 1.23e-06 ≤ 1e-05 |
| H13 | geri fark gerçek türeve (0,25) O(h) yakın | ✓ | D = 0.2515823419 |
| H14 | eşit aralıklı veri | ✓ | h = 1 s |
| H15 | hata oranı ≈ 2 (O(h)) | ✓ | oran = 2.0340 |
