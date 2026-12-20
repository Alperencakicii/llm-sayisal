# Ortak soru kümesi ve referans çözümler

Bu dosya `sorular/referans_hesapla.py` tarafından otomatik üretilir; elle düzenlemeyin.

Referanslar hesaplama motorundan (`numerics/`) **bağımsız** hesaplanmış ve ikinci bir yolla çapraz kontrol edilmiştir.

| Konu | Soru sayısı |
|---|---|
| integral | 3 |
| kok_bulma | 4 |
| sabit_nokta | 3 |
| dogrusal_sistem | 4 |
| turev | 3 |

| Tür | Soru sayısı |
|---|---|
| doğrudan matematiksel | 7 |
| sözel | 4 |
| çok şıklı | 8 |
| uygulanabilirlik / hata teşhisi | 5 |

## I1 · integral · doğrudan matematiksel

f(x) = e^(-x^2) fonksiyonunun [0, 1] aralığındaki integralini bileşik trapez yöntemiyle n = 4 alarak hesaplayınız.

- **I(n=4)**: 0.7429840978 (±5e-05) — bileşik trapez, h = 0.25

*Referans:* trapez formülü numpy ile doğrudan; çapraz kontrol: n büyükken √π/2·erf(1)

## I2 · integral · sözel, çok şıklı

Düz bir yolda hareket eden bir aracın hızı v(t) = 3t^2 + 2t (m/s) bağıntısıyla veriliyor; t saniye cinsindendir. (a) Aracın ilk 4 saniyede aldığı yolu bileşik trapez yöntemiyle n = 8 alt aralık kullanarak hesaplayınız. (b) Gerçek yolu analitik olarak bulup trapez sonucunun mutlak hatasını veriniz.

- (a) **yol (trapez, n=8)**: 80.5 (±5e-05) — metre
- (b) **mutlak hata**: 0.5 (±5e-05) — gerçek yol 80 m

*Referans:* trapez formülü numpy ile; gerçek değer analitik (t³ + t²)

## I3 · integral · çok şıklı, uygulanabilirlik / hata teşhisi

f(x) = sin(x) fonksiyonunun [0, π] aralığındaki integrali için (a) basit trapez, (b) n = 4 ile bileşik trapez, (c) n = 8 ile bileşik trapez sonuçlarını hesaplayınız. (d) Gerçek değer 2 olduğuna göre basit trapezin neden bu kadar kötü sonuç verdiğini ve n iki katına çıkınca hatanın yaklaşık kaç kat azaldığını açıklayınız.

- (a) **basit trapez**: 0 (±5e-05) — sin(0) = sin(π) = 0 → sonuç 0
- (b) **n = 4**: 1.896118898 (±5e-05)
- (c) **n = 8**: 1.974231602 (±5e-05)
- (d) **yorum**: hata yaklaşık 4 kat azalır — anahtar: uç noktalarda fonksiyon 0; hata O(h²); yaklaşık 4 kat

*Referans:* trapez formülü numpy ile; hata oranı (2−I4)/(2−I8) ile kontrol

## K1 · kok_bulma · doğrudan matematiksel

x^3 - 2x - 5 = 0 denkleminin kökünü x0 = 2 alarak Newton-Raphson yöntemiyle 0,0001 toleransla bulunuz.

- **kök**: 2.094551482 (±0.0001)

*Referans:* 200 adımlık sıkı bisection; çapraz kontrol numpy.roots

## K2 · kok_bulma · sözel

Küresel bir su deposunun hacmi V = (4/3)·π·r^3 bağıntısıyla hesaplanır; r metre cinsinden yarıçaptır. Deponun hacminin 10 m^3 olması için yarıçapın ne olması gerektiğini [1, 2] metre başlangıç aralığıyla bisection yöntemini kullanarak 10^-3 toleransla bulunuz.

- **yarıçap r**: 1.336504618 (±0.001) — metre

*Referans:* sıkı bisection; çapraz kontrol analitik küp kök

## K3 · kok_bulma · uygulanabilirlik / hata teşhisi, çok şıklı

f(x) = x^3 - 3x + 1 denklemi için (a) x0 = 1 başlangıç değeriyle Newton-Raphson yöntemi uygulanabilir mi? Gerekçesini açıklayınız. (b) x0 = 0 başlangıç değeriyle Newton-Raphson yöntemini 10^-6 toleransla uygulayarak kökü bulunuz.

- (a) **uygulanabilirlik**: uygulanamaz — anahtar: f'(1) = 0; teğet yatay; sıfıra bölme
- (b) **kök**: 0.3472963553 (±1e-06)

*Referans:* f'(x) analitik; kök sıkı bisection, çapraz kontrol numpy.roots

## K4 · kok_bulma · çok şıklı

x^2 - 2 = 0 denkleminin pozitif kökünü (a) x0 = 1, x1 = 2 başlangıç değerleriyle Secant, (b) [1, 2] aralığında Regula Falsi, (c) x0 = 0, x1 = 1, x2 = 2 değerleriyle Müller yöntemiyle 10^-6 toleransla bulunuz. Yöntemleri iterasyon sayısı bakımından karşılaştırınız.

- (a) **kök (Secant)**: 1.414213562 (±1e-06)
- (b) **kök (Regula Falsi)**: 1.414213562 (±1e-06)
- (c) **kök (Müller)**: 1.414213562 (±1e-06)

*Referans:* analitik √2

## S1 · sabit_nokta · doğrudan matematiksel

x = cos(x) denklemini sabit nokta iterasyonuyla x0 = 1 alarak 10^-4 toleransla çözünüz.

- **sabit nokta x***: 0.7390851332 (±0.0001)

*Referans:* x − cos x = 0 için sıkı bisection; çapraz kontrol cos(x*) = x*

## S2 · sabit_nokta · uygulanabilirlik / hata teşhisi, çok şıklı

x^2 - x - 2 = 0 denkleminin x = 2 kökü sabit nokta iterasyonuyla aranacaktır. (a) x = x^2 - 2 düzenlemesiyle x0 = 2,5 başlangıç değerinden iterasyon yakınsar mı? Yakınsama koşuluyla gerekçelendiriniz. (b) x = √(x + 2) düzenlemesiyle x0 = 2,5 alarak 10^-5 toleransla kökü bulunuz.

- (a) **yakınsama**: yakinsamaz — anahtar: g'(x) = 2x; |g'(2)| = 4 > 1; ıraksar
- (b) **sabit nokta**: 2 (±1e-05)

*Referans:* analitik kök x = 2; yakınsama |g'(x*)| ile

## S3 · sabit_nokta · doğrudan matematiksel

x^2 - 10x + y^2 + 8 = 0 ve x·y^2 + x - 10y + 8 = 0 doğrusal olmayan sistemini x = (x^2 + y^2 + 8)/10, y = (x·y^2 + x + 8)/10 düzenlemesiyle, (x0, y0) = (0, 0) başlangıcından sabit nokta iterasyonu ile 10^-5 toleransla çözünüz.

- **(x, y)**: (1, 1) (±1e-05)

*Referans:* analitik çözüm (1, 1), denklemlere yerine koyarak kontrol

## D1 · dogrusal_sistem · doğrudan matematiksel

10x1 - x2 + 2x3 = 6, -x1 + 11x2 - x3 + 3x4 = 25, 2x1 - x2 + 10x3 - x4 = -11, 3x2 - x3 + 8x4 = 15 sistemini Jacobi yöntemiyle, sıfır başlangıç vektörü ve 10^-4 toleransla çözünüz.

- **(x1, x2, x3, x4)**: (1, 2, -1, 1) (±0.0001)

*Referans:* numpy.linalg.solve (doğrudan çözüm); A·x = b kontrolü

## D2 · dogrusal_sistem · sözel

Bir fabrika üç ürün üretmektedir; x, y ve z bu ürünlerin günlük üretim miktarlarıdır (ton). Kesim tezgâhı için 5x + y + z = 10 saat, montaj hattı için x + 4y + z = 12 saat, paketleme için x + y + 6z = 21 saat tam olarak kullanılmaktadır. Günlük üretim miktarlarını Gauss-Seidel yöntemiyle, sıfır başlangıç vektörü ve 10^-4 toleransla bulunuz.

- **(x, y, z)**: (1, 2, 3) (±0.0001) — ton

*Referans:* numpy.linalg.solve; A·x = b kontrolü

## D3 · dogrusal_sistem · uygulanabilirlik / hata teşhisi, çok şıklı

x + 2y = 3 ve 3x + y = 4 sistemi Jacobi yöntemiyle çözülecektir. (a) Denklemler bu sırayla kullanılırsa sıfır başlangıçtan Jacobi iterasyonu yakınsar mı? Gerekçelendiriniz. (b) Gerekirse denklemlerin sırasını değiştirerek sistemi Jacobi yöntemiyle 10^-5 toleransla çözünüz.

- (a) **yakınsama**: yakinsamaz — anahtar: köşegen baskın değil; spektral yarıçap > 1; ıraksar
- (b) **(x, y)**: (1, 1) (±1e-05) — sıra değiştirince köşegen baskın

*Referans:* numpy.linalg.solve; spektral yarıçap numpy.linalg.eigvals ile

## D4 · dogrusal_sistem · doğrudan matematiksel

4x1 + 3x2 = 24, 3x1 + 4x2 - x3 = 30, -x2 + 4x3 = -24 sistemini SOR yöntemiyle ω = 1,25 alarak, (1, 1, 1) başlangıç vektörü ve 10^-5 toleransla çözünüz.

- **(x1, x2, x3)**: (3, 4, -5) (±1e-05)

*Referans:* numpy.linalg.solve; A·x = b kontrolü

## E1 · turev · doğrudan matematiksel

f(x) = sin(x) fonksiyonunun x = 1 noktasındaki birinci türevini merkezi fark formülüyle h = 0,1 alarak hesaplayınız ve gerçek değerle karşılaştırınız.

- **f'(1) ≈**: 0.5394022522 (±5e-05) — gerçek cos(1) = 0.5403023

*Referans:* merkezi fark formülü doğrudan; gerçek değer analitik cos(1)

## E2 · turev · sözel, çok şıklı

Bir aracın konumu ölçülmüş ve şu tablo elde edilmiştir: t (s) = 0, 1, 2, 3, 4; x (m) = 0; 2,5; 12; 31,5; 64. (a) t = 2 s anındaki hızı merkezi farkla, (b) t = 0 s anındaki hızı ileri farkla, (c) t = 4 s anındaki hızı geri farkla hesaplayınız.

- (a) **v(2) merkezi**: 14.5 (±5e-05) — m/s
- (b) **v(0) ileri**: 2.5 (±5e-05) — m/s
- (c) **v(4) geri**: 32.5 (±5e-05) — m/s

*Referans:* fark formülleri tablodan doğrudan

## E3 · turev · çok şıklı, uygulanabilirlik / hata teşhisi

f(x) = e^x fonksiyonunun x = 0 noktasındaki ikinci türevini merkezi fark formülüyle (a) h = 0,1 ve (b) h = 0,01 için hesaplayınız. (c) Gerçek değer 1 olduğuna göre iki sonucun hatalarını karşılaştırıp hata mertebesini yorumlayınız.

- (a) **f''(0), h=0.1**: 1.000833611 (±5e-05)
- (b) **f''(0), h=0.01**: 1.000008333 (±1e-06)
- (c) **yorum**: hata yaklaşık 100 kat azalır — anahtar: kesme hatası O(h²); h 10 kat küçülünce hata ~100 kat azalır

*Referans:* ikinci türev merkezi fark formülü doğrudan; gerçek değer e^0 = 1

## C1 · kavram_aciklama · kavram

Newton yöntemi ne zaman yakınsamaz?

- **açıklama**: anahtar: f'(x) = 0 / teğet yatay; kötü başlangıç değeri; ıraksama veya döngü

## C2 · kavram_aciklama · kavram

Jacobi ile Gauss-Seidel arasındaki fark nedir?

- **açıklama**: anahtar: Jacobi yalnızca önceki iterasyonun değerlerini kullanır; Gauss-Seidel yeni değeri hemen kullanır; Gauss-Seidel genellikle daha hızlı

## C3 · kavram_aciklama · kavram

Kesme hatası ile yuvarlama hatası farkı nedir?

- **açıklama**: anahtar: kesme: formülün/serinin kesilmesi, h küçüldükçe azalır; yuvarlama: sınırlı basamak, h küçüldükçe artar; optimum h vardır

## Çapraz kontroller

| Soru | Kontrol | Sonuç | Ayrıntı |
|---|---|---|---|
| I1 | n çok büyükken gerçek değere yaklaşıyor (erf ile) | ✓ | 0.7468241328 |
| I2 | analitik integral | ✓ | gerçek = 80 |
| I3 | basit trapez sin(0)=sin(π)=0 olduğu için ~0 | ✓ | 1.924e-16 |
| I3 | hata oranı ≈ 4 (O(h²)) | ✓ | 4.0313 |
| K1 | np.roots ile aynı reel kök | ✓ | 2.094551481542 |
| K2 | analitik r = (30/(4π))^(1/3) | ✓ | 1.3365046176 |
| K3 | f'(1) = 3·1² − 3 = 0 | ✓ | x0 = 1'de teğet yatay |
| K3 | x0 = 0 Newton, [0,1]'deki köke gider | ✓ | kökler [-1.879385, 0.347296, 1.532089] |
| K4 | √2 kökü | ✓ | 1.414213562373 |
| S1 | cos(x*) = x* | ✓ | 0.739085133215 |
| S2 | g1(x) = x² − 2 için |g1'(2)| = 4 > 1 | ✓ | ıraksar |
| S2 | g2(x) = √(x+2) için |g2'(2)| = 1/4 < 1 | ✓ | yakınsar |
| S3 | (1, 1) iki denklemi de sağlıyor | ✓ | artık 0 |
| D1 | A·x = b | ✓ | x = [1.0, 2.0, -1.0, 1.0] |
| D1 | Jacobi yakınsar (ρ < 1) | ✓ | ρ = 0.4264 |
| D2 | A·x = b | ✓ | x = [1.0, 2.0, 3.0] |
| D3 | ilk sırada Jacobi ıraksar (ρ > 1) | ✓ | ρ = 2.4495 |
| D3 | sıra değişince yakınsar (ρ < 1) | ✓ | ρ = 0.4082 |
| D4 | A·x = b | ✓ | x = [3.0, 4.0, -5.0] |
| D4 | SOR ω=1.25 yakınsar | ✓ | ρ = 0.2500 |
| E1 | gerçek türev cos(1)'e O(h²) yakınlıkta | ✓ | hata 9.00e-04 |
| E2 | tablo değerleri | ✓ | [0.0, 2.5, 12.0, 31.5, 64.0] |
| E3 | hata oranı ≈ 100 (O(h²), h 10 kat küçüldü) | ✓ | 100.03 |
