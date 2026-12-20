# Görülmemiş soru kümesi (held-out)

Bu küme sistemin geliştirilmesinde KULLANILMADI: sistem deneyden önce bu sorularda hiç çalıştırılmadı ve deneyden sonra bu sorulara bakılarak kod düzeltilmeyecek.

Dondurma özeti (SHA-256, gorulmemis_set.json): `4e814b0084e934a50475fa34bd739150541c9bf78f0bb3c964535486b7a43f49`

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
| uygulanabilirlik / hata teşhisi | 5 |

## G1 · integral · sözel

Bir depoya t dakika boyunca Q(t) = 20 + 4t − 0,3t^2 litre/dakika debiyle su akmaktadır. 0 ile 6. dakikalar arasında depoya giren toplam su miktarını, zaman aralığını 6 eşit parçaya bölerek trapez kuralıyla yaklaşık olarak hesaplayınız.

- **toplam su (trapez, n=6)**: 170.1 (±5e-05) — litre; gerçek değer 170,4

*Referans:* trapez formülü numpy ile; çapraz kontrol: analitik integral ve trapez hata formülü

## G2 · integral · doğrudan matematiksel

ln(x) fonksiyonunun 1'den 2'ye kadar integralini h = 0,25 adım uzunluğu ile bileşik trapez kuralını kullanarak hesaplayınız.

- **I (h=0,25 → n=4)**: 0.3836995094 (±5e-05)

*Referans:* trapez formülü numpy ile; analitik değer 2·ln2 − 1

## G3 · integral · çok şıklı, uygulanabilirlik / hata teşhisi

g(x) = 1/(1 + x^2) fonksiyonu için [0, 1] aralığında (a) n = 2 ve (b) n = 4 alarak bileşik trapez kuralını uygulayınız. (c) Gerçek değer π/4 olduğuna göre iki sonucun mutlak hatalarını bulup alt aralık sayısı iki katına çıkınca hatanın yaklaşık kaç kat azaldığını yorumlayınız.

- (a) **n = 2**: 0.775 (±5e-05)
- (b) **n = 4**: 0.7827941176 (±5e-05)
- (c) **yorum**: hata yaklaşık 4 kat azalır — anahtar: hata O(h²); yaklaşık 4 kat

*Referans:* trapez formülü numpy ile; gerçek değer π/4; hata oranı kontrolü

## G4 · kok_bulma · doğrudan matematiksel

e^(-x) = x denkleminin kökünü x0 = 0 ve x1 = 1 başlangıç değerleriyle sekant yöntemini kullanarak 10^-6 hassasiyetle bulunuz.

- **kök**: 0.5671432904 (±1e-06)

*Referans:* 200 adımlık sıkı bisection; |f| ≈ 0 kontrolü

## G5 · kok_bulma · sözel

Bir şirketin kârı K(q) = −q^3 + 6q^2 + 15q − 40 (bin TL) bağıntısıyla veriliyor; q üretim miktarıdır (bin adet). Kârın sıfır olduğu başa baş üretim miktarını, 1 ile 3 bin adet arasında ikiye bölme yöntemiyle 0,001 toleransla bulunuz.

- **başa baş q**: 1.777369089 (±0.001) — bin adet

*Referans:* 200 adımlık sıkı bisection; çapraz kontrol numpy.roots

## G6 · kok_bulma · çok şıklı, uygulanabilirlik / hata teşhisi

f(x) = x^3 − 3x^2 + 2 fonksiyonu için (a) x0 = 2 başlangıç değeriyle Newton-Raphson yöntemi uygulanabilir mi? Nedenini açıklayınız. (b) x0 = 2,5 alarak Newton-Raphson yöntemiyle kökü 10^-6 toleransla bulunuz.

- (a) **uygulanabilirlik**: uygulanamaz — anahtar: f'(2) = 0; teğet yatay; sıfıra bölme
- (b) **kök**: 2.732050808 (±1e-06) — 1 + √3

*Referans:* analitik: f = (x − 1)(x² − 2x − 2) → 1 + √3; f'(2) = 0

## G7 · sabit_nokta · doğrudan matematiksel

x − 2·sin(x) = 0 denkleminin pozitif kökünü g(x) = 2·sin(x) iterasyon fonksiyonunu kullanarak x₀ = 2 başlangıcından sabit nokta yöntemiyle 10^-5 toleransla bulunuz.

- **x***: 1.895494267 (±1e-05)

*Referans:* 200 adımlık sıkı bisection (x − 2sin x); |g'(x*)| < 1 kontrolü

## G8 · sabit_nokta · sözel, çok şıklı, uygulanabilirlik / hata teşhisi

Bir piyasa modelinde denge fiyatı p, p = 10/(p + 1) + 1 bağıntısını sağlamaktadır. (a) Bu düzenlemeyle p₀ = 2 başlangıcından sabit nokta iterasyonu yakınsar mı? Türev koşuluyla gerekçelendiriniz. (b) Denge fiyatını 10^-4 toleransla bulunuz.

- (a) **yakınsama**: yakinsar — anahtar: g'(p) = −10/(p + 1)²; |g'| < 1; yakınsar
- (b) **p***: 3.31662479 (±0.0001) — √11

*Referans:* analitik: (p − 1)(p + 1) = 10 → p = √11

## G9 · sabit_nokta · doğrudan matematiksel

x = 0,5·cos(y) ve y = 0,5·sin(x) sistemini (x0, y0) = (0, 0) başlangıcından sabit nokta iterasyonu ile 10^-6 toleransla çözünüz.

- **(x, y)**: (0.48640515, 0.2337255) (±1e-06)

*Referans:* 500 iterasyon (daralma katsayısı ≤ 0,5); kalıntı ≈ 0 kontrolü

## G10 · dogrusal_sistem · doğrudan matematiksel

Aşağıdaki sistemi Gauss-Seidel yöntemiyle, başlangıç vektörünü (0, 0, 0) alarak 10^-5 toleransla çözünüz: 8a + b − c = 8;  a − 7b + 2c = −4;  2a + b + 9c = 12.

- **(a, b, c)**: (1, 1, 1) (±1e-05)

*Referans:* numpy.linalg.solve; A·x = b kontrolü

## G11 · dogrusal_sistem · sözel

Bir elektrik devresinde I1, I2 ve I3 akımları (amper) şu denklemleri sağlamaktadır: 6·I1 − 2·I2 = 10, −2·I1 + 7·I2 − 3·I3 = 0, −3·I2 + 8·I3 = 5. Akımları Jacobi yöntemiyle, sıfır başlangıç vektörüyle ve 10^-4 toleransla bulunuz.

- **(I1, I2, I3)**: (2, 1, 1) (±0.0001) — amper

*Referans:* numpy.linalg.solve; A·x = b kontrolü

## G12 · dogrusal_sistem · çok şıklı, uygulanabilirlik / hata teşhisi

2x + 5y = 7 ve 4x − y = 3 sistemi verilmiştir. (a) Denklemler verildiği sırayla kullanılırsa sıfır başlangıçtan Gauss-Seidel iterasyonu yakınsar mı? Gerekçelendiriniz. (b) Denklemlerin yerini değiştirip sistemi Gauss-Seidel yöntemiyle 10^-5 toleransla çözünüz.

- (a) **yakınsama**: yakinsamaz — anahtar: köşegen baskın değil; ρ > 1; ıraksar
- (b) **(x, y)**: (1, 1) (±1e-05)

*Referans:* numpy.linalg.solve; spektral yarıçaplar

## G13 · turev · doğrudan matematiksel

f(x) = x·ln(x) fonksiyonunun x = 2 noktasındaki türevini ileri fark formülüyle h = 0,05 alarak hesaplayınız.

- **f'(2) ileri fark**: 1.705544297 (±5e-05) — gerçek değer ln2 + 1

*Referans:* ileri fark formülü doğrudan; gerçek türev ln x + 1

## G14 · turev · sözel, çok şıklı

Bir ısıl deneyde ölçülen sıcaklıklar şöyledir. Zaman (dk): 0, 2, 4, 6, 8. Sıcaklık (°C): 20,0; 26,4; 31,2; 34,8; 37,1. (a) 4. dakikadaki sıcaklık değişim hızını merkezi farkla, (b) 8. dakikadaki sıcaklık değişim hızını geri farkla hesaplayınız.

- (a) **dT/dt (4) merkezi**: 2.1 (±5e-05) — °C/dk
- (b) **dT/dt (8) geri**: 1.15 (±5e-05) — °C/dk

*Referans:* fark formülleri tablo değerleriyle doğrudan

## G15 · turev · çok şıklı, uygulanabilirlik / hata teşhisi

f(x) = cos(x) fonksiyonunun x = 0,5 noktasındaki ikinci türevini merkezi fark formülüyle (a) h = 0,2 ve (b) h = 0,1 için hesaplayınız. (c) Gerçek değer −cos(0,5) olduğuna göre h yarıya inince hatanın yaklaşık kaç kat azaldığını belirtiniz.

- (a) **f''(0,5), h=0,2**: -0.8746611843 (±5e-05)
- (b) **f''(0,5), h=0,1**: -0.8768514868 (±5e-05)
- (c) **yorum**: hata yaklaşık 4 kat azalır — anahtar: kesme hatası O(h²); yaklaşık 4 kat

*Referans:* ikinci türev merkezi fark formülü doğrudan; gerçek değer −cos(0,5)

## Çapraz ve adalet kontrolleri

| Soru | Kontrol | Sonuç | Ayrıntı |
|---|---|---|---|
| G1 | trapez hatası formülü: I − T = −(b−a)h²f''/12 = 0,3 | ✓ | T = 170.1 |
| G2 | n büyükken analitik değere (2ln2 − 1) yaklaşıyor | ✓ | T(h=0,25) = 0.3836995094 |
| G3 | hata oranı ≈ 4 | ✓ | oran = 3.9931 |
| G4 | |f(kök)| ≈ 0 | ✓ | 0.567143290410 |
| G4 | tolerans ölçütü adil (sekant: durunca hata ≤ tol) | ✓ | hata 7.92e-14 ≤ 1e-06 |
| G5 | [1, 3]'teki tek kök numpy.roots ile aynı | ✓ | 1.7773690891 |
| G5 | tolerans ölçütü adil (ikiye bölme: durunca hata ≤ tol) | ✓ | hata 9.51e-04 ≤ 0.001 |
| G6 | f'(2) = 0 (Newton tanımsız) | ✓ | f'(2) = 12 − 12 |
| G6 | kök 1 + √3, |f| ≈ 0 | ✓ | 2.732050807569 |
| G6 | x0 = 2,5'ten Newton 1 + √3'e gidiyor | ✓ | 2.732050807569 |
| G6 | tolerans ölçütü adil (Newton: durunca hata ≤ tol) | ✓ | hata 0.00e+00 ≤ 1e-06 |
| G7 | |g'(kök)| < 1 (yakınsar) | ✓ | x* = 1.8954942670, g' = -0.638 |
| G7 | tolerans ölçütü adil (sabit nokta: durunca hata ≤ tol) | ✓ | hata 3.58e-06 ≤ 1e-05 |
| G8 | p = √11 denklemi sağlıyor | ✓ | 3.3166247904 |
| G8 | |g'(p*)| < 1 (yakınsar) | ✓ | g'(p*) = -0.5367 |
| G8 | tolerans ölçütü adil (sabit nokta: durunca hata ≤ tol) | ✓ | hata 2.24e-05 ≤ 0.0001 |
| G9 | çözüm denklemleri sağlıyor | ✓ | (0.4864051547, 0.2337255020) |
| G9 | tolerans ölçütü adil (sabit nokta sistemi: durunca hata ≤ tol) | ✓ | hata 9.41e-08 ≤ 1e-06 |
| G10 | A·x = b | ✓ | [1.0, 1.0, 1.0] |
| G10 | Gauss-Seidel ρ < 1 | ✓ | ρ = 0.1372 |
| G10 | tolerans ölçütü adil (Gauss-Seidel: durunca hata ≤ tol) | ✓ | hata 1.87e-07 ≤ 1e-05 |
| G11 | A·x = b | ✓ | [2.0, 1.0, 1.0] |
| G11 | Jacobi ρ < 1 | ✓ | ρ = 0.5059 |
| G11 | tolerans ölçütü adil (Jacobi: durunca hata ≤ tol) | ✓ | hata 7.20e-05 ≤ 0.0001 |
| G12 | verilen sırada Gauss-Seidel ρ ≥ 1 (ıraksar) | ✓ | ρ = 10.000 |
| G12 | yer değiştirince ρ < 1 | ✓ | ρ = 0.100 |
| G12 | tolerans ölçütü adil (Gauss-Seidel (yer değiştirilmiş): durunca hata ≤ tol) | ✓ | hata 2.50e-07 ≤ 1e-05 |
| G13 | ileri fark gerçek türeve (ln2 + 1) O(h) yakın | ✓ | D = 1.7055442968 |
| G14 | eşit aralıklı tablo | ✓ | h = 2 dk |
| G15 | hata oranı ≈ 4 (O(h²)) | ✓ | oran = 3.9960 |
