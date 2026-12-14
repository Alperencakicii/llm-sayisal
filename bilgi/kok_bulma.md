# Kök bulma yöntemleri
<!-- GEÇİCİ NOT: Ders notları (A1–E1) gelince bu dosya onlarla değiştirilecek. -->

## Kök ve sayısal kök bulma
f(x) = 0 denklemini sağlayan x değerine kök denir. Kapalı çözümü olmayan veya çözümü zor denklemlerde kök, başlangıç değerlerinden yola çıkan iteratif (yinelemeli) yöntemlerle yaklaşık olarak bulunur. Her iterasyonda yeni bir tahmin üretilir ve durma ölçütü sağlanınca durulur.

## Ara değer teoremi
f, [a, b] aralığında sürekli ve f(a)·f(b) < 0 ise (uçlarda işaret değişiyorsa) aralıkta en az bir kök vardır. Bisection ve Regula Falsi yöntemlerinin ön koşulu budur. Çift katlı kökler işaret değiştirmediği için bu teoremle bulunamaz.

## Bisection (ikiye bölme) yöntemi
Kökü içeren [a, b] aralığının orta noktası c = (a + b) / 2 hesaplanır. f(a)·f(c) < 0 ise kök sol yarıdadır (b = c), değilse sağ yarıdadır (a = c). Her adımda aralık yarıya iner; bu yüzden yakınsama doğrusaldır ama garantilidir. n adım sonra hata sınırı (b − a) / 2ⁿ⁺¹'dir; gerekli adım sayısı önceden hesaplanabilir. Ön koşul: sürekli fonksiyon ve f(a)·f(b) < 0. Avantajı her zaman yakınsaması, dezavantajı yavaş olmasıdır.

## Regula Falsi (yanlış konum) yöntemi
Bisection gibi işaret değiştiren aralıkla çalışır, ancak yeni nokta orta nokta yerine (a, f(a)) ve (b, f(b)) noktalarından geçen kirişin x eksenini kestiği yerdir: c = b − f(b)·(b − a) / (f(b) − f(a)). Kök her zaman kuşatıldığı için yakınsama garantilidir ve genellikle Bisection'dan hızlıdır. Dışbükey (konveks) fonksiyonlarda bir uç noktanın uzun süre değişmemesi (takılma) yöntemi çok yavaşlatabilir.

## Secant (kiriş) yöntemi
Son iki tahminden geçen kirişin sıfır yeri yeni tahmindir: x_(n+1) = x_n − f(x_n)·(x_n − x_(n−1)) / (f(x_n) − f(x_(n−1))). Türev gerektirmez ve kökü kuşatmak zorunda değildir; iki başlangıç değeriyle başlar. Yakınsama mertebesi yaklaşık 1,618'dir (süperlineer). Yakınsama garantisi yoktur: ıraksayabilir, f(x_n) = f(x_(n−1)) olursa kiriş yatay olur ve sıfıra bölme oluşur. Her iterasyonda yalnızca bir yeni fonksiyon değerlendirmesi gerektirdiği için fonksiyon değerlendirmesi pahalı olduğunda (deney, simülasyon) tercih edilir.

## Newton-Raphson yöntemi
Bulunulan noktada eğriye çizilen teğetin x eksenini kestiği yer yeni tahmindir: x_(n+1) = x_n − f(x_n) / f'(x_n). Türev gerektirir. Basit köke yakın başlandığında karesel yakınsar: her adımda doğru basamak sayısı yaklaşık iki katına çıkar. f'(x_n) = 0 ise teğet yataydır ve yöntem uygulanamaz; kötü başlangıçta ıraksayabilir veya iki değer arasında döngüye girebilir. Katlı köklerde yakınsama doğrusala düşer.

## Müller yöntemi
Üç noktadan geçen ikinci derece polinomun (parabolün) köküne gidilir. Üç başlangıç değeri gerekir. Parabolün kökü için karekök alındığından hesap karmaşık sayılarla sürebilir; bu sayede gerçel kökü olmayan denklemlerin karmaşık kökleri de bulunabilir. Yakınsama mertebesi yaklaşık 1,84'tür.

## Durma ölçütleri ve tolerans
İterasyon bir tolerans (ε) sağlanınca durdurulur. Yaygın ölçütler: |f(x_n)| < ε (fonksiyon değeri sıfıra yakın), |x_(n+1) − x_n| < ε (ardışık tahminler yakın), göreli değişim |x_(n+1) − x_n| / |x_(n+1)| < ε ve Bisection'da aralık yarı uzunluğu (b − a)/2 < ε. Sonsuz döngüyü önlemek için azami iterasyon sayısı da konur. Düz bölgelerde |f| küçük olsa bile kök uzakta olabilir (sahte yakınsama); bu yüzden iki ölçütün birlikte değerlendirilmesi önerilir.

## Yöntem seçimi
Türev biliniyorsa ve iyi bir başlangıç varsa Newton-Raphson en hızlısıdır. Türev yoksa Secant kullanılır. Yakınsama garantisi gerekiyorsa ve işaret değiştiren bir aralık varsa Bisection veya Regula Falsi seçilir. Karmaşık kökler aranıyorsa Müller uygundur. Fonksiyon formülü yoksa ve her değerlendirme pahalıysa (simülasyon, deney) türev gerektirmeyen ve adım başına tek değerlendirme isteyen Secant tercih edilir.
