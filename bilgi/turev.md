# Sayısal türev
<!-- GEÇİCİ NOT: Ders notları (A1–E1) gelince bu dosya onlarla değiştirilecek. -->

## Sonlu fark yaklaşımları
Türev, yakın noktalardaki fonksiyon değerlerinden yaklaşık hesaplanır; formüller Taylor açılımından türetilir. h adım büyüklüğüdür.

## İleri, geri ve merkezi fark
İleri fark: f'(x) ≈ [f(x + h) − f(x)] / h, kesme hatası O(h). Geri fark: f'(x) ≈ [f(x) − f(x − h)] / h, kesme hatası O(h). Merkezi fark: f'(x) ≈ [f(x + h) − f(x − h)] / (2h), kesme hatası O(h²). Merkezi farkta Taylor açılımındaki h'li terimler birbirini götürdüğü için aynı h ile daha doğru sonuç verir. Aralığın uç noktalarında merkezi fark kullanılamadığında ileri veya geri fark kullanılır.

## Yüksek mertebeden türevler
İkinci türev için merkezi fark: f''(x) ≈ [f(x + h) − 2f(x) + f(x − h)] / h², kesme hatası O(h²). Üçüncü ve dördüncü türevler için beş noktalı merkezi formüller kullanılır; örneğin f⁽⁴⁾(x) ≈ [f(x − 2h) − 4f(x − h) + 6f(x) − 4f(x + h) + f(x + 2h)] / h⁴.

## Kesme hatası ve yuvarlama hatası
Kesme hatası formülün Taylor serisini kesmesinden gelir ve h küçüldükçe azalır (O(h) veya O(h²)). Yuvarlama hatası bilgisayarın sayıları sınırlı basamakla (makine epsilonu ε ≈ 2,2·10⁻¹⁶) saklamasından gelir; birbirine çok yakın iki değerin farkı alındığı için yaklaşık ε/h ile orantılıdır ve h küçüldükçe büyür. Toplam hata bu ikisinin toplamıdır; bu yüzden en küçük hatayı veren bir optimum h vardır. İleri fark için optimum h ≈ √ε ≈ 10⁻⁸, merkezi fark için h ≈ ε^(1/3) ≈ 10⁻⁵ mertebesindedir.

## Hata mertebesinin deneysel kontrolü
h onda birine indirildiğinde kesme hatası baskın bölgede O(h) yöntemlerin hatası yaklaşık 10 kat, O(h²) yöntemlerin hatası yaklaşık 100 kat azalır. Hata oranlarının bu değerlerden sapması yuvarlama hatasının baskın hale geldiğini gösterir.
