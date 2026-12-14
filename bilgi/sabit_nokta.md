# Sabit nokta iterasyonu
<!-- GEÇİCİ NOT: Ders notları (A1–E1) gelince bu dosya onlarla değiştirilecek. -->

## Sabit nokta ve iterasyon fonksiyonu
f(x) = 0 denklemi x = g(x) biçimine getirilir. g(x*) = x* sağlayan x* değerine g'nin sabit noktası denir ve f'nin köküdür. İterasyon x_(n+1) = g(x_n) ile yapılır. Aynı denklem birden çok biçimde x = g(x)'e dönüştürülebilir ve bu düzenlemelerin yakınsama davranışları farklıdır.

## Yakınsama koşulu
g, kökü içeren bir aralıkta sürekli türevlenebilir ve bu aralıkta |g'(x)| ≤ k < 1 ise, aralıktaki her başlangıç için iterasyon sabit noktaya yakınsar (büzülme ilkesi). |g'(x*)| > 1 ise iterasyon kökten uzaklaşır (ıraksar). Yakınsama doğrusaldır; hata her adımda yaklaşık |g'(x*)| katına iner, dolayısıyla |g'(x*)| küçüldükçe yakınsama hızlanır. g'(x*) = 0 ise yakınsama karesel olur (Newton yöntemi bu durumun özel hâlidir).

## Yakınsayan ve ıraksayan düzenlemeler
x³ − 2x − 5 = 0 için x = (2x + 5)^(1/3) düzenlemesinde kök çevresinde |g'| ≈ 0,15 olduğundan iterasyon yakınsar; x = (x³ − 5)/2 düzenlemesinde |g'| ≈ 6,6 olduğundan ıraksar. Düzenleme seçilirken kök civarında |g'| < 1 sağlanmalıdır.

## Doğrusal olmayan sistemlerde sabit nokta
Sistem X = G(X) biçiminde yazılır ve X_(n+1) = G(X_n) uygulanır. Tek değişkendeki |g'| < 1 koşulunun karşılığı, Jakobiyen matrisi J = [∂Gᵢ/∂xⱼ]'nin kök civarındaki bir normunun 1'den küçük olmasıdır (ör. ||J||∞ < 1: satırlardaki kısmi türevlerin mutlak değerleri toplamlarının en büyüğü). Durma ölçütü olarak ||X_(n+1) − X_n||∞ < ε kullanılır.
