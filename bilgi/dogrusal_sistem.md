# Doğrusal sistemler için iteratif yöntemler: Jacobi, Gauss-Seidel, SOR
<!-- GEÇİCİ NOT: Ders notları (A1–E1) gelince bu dosya onlarla değiştirilecek. -->

## İteratif yöntemlerin fikri
Ax = b sistemi doğrudan yöntemler (Gauss eliminasyonu) yerine bir başlangıç vektörü x⁽⁰⁾ ile başlayıp her iterasyonda düzeltilerek çözülür. Büyük ve seyrek sistemlerde bellek ve işlem açısından avantajlıdır. A = D + L + U (köşegen, alt üçgen, üst üçgen) ayrışımı kullanılır.

## Jacobi yöntemi
Her denklem kendi köşegen değişkenine göre çözülür ve yeni değerler hesaplanırken yalnızca bir önceki iterasyonun değerleri kullanılır: xᵢ⁽ᵏ⁺¹⁾ = (bᵢ − Σⱼ≠ᵢ aᵢⱼ·xⱼ⁽ᵏ⁾) / aᵢᵢ. İterasyon matrisi T_J = −D⁻¹(L + U)'dur. Köşegen elemanları sıfır olmamalıdır.

## Gauss-Seidel yöntemi
Jacobi ile aynı formül kullanılır, ancak bir bileşenin yeni değeri hesaplanır hesaplanmaz sonraki bileşenlerde kullanılır: xᵢ⁽ᵏ⁺¹⁾ = (bᵢ − Σⱼ<ᵢ aᵢⱼ·xⱼ⁽ᵏ⁺¹⁾ − Σⱼ>ᵢ aᵢⱼ·xⱼ⁽ᵏ⁾) / aᵢᵢ. İterasyon matrisi T_GS = −(D + L)⁻¹U'dur. Genellikle Jacobi'den yaklaşık iki kat hızlı yakınsar ve ek bellek gerektirmez.

## SOR (ardışık aşırı gevşetme) yöntemi
Gauss-Seidel adımı bir gevşetme parametresi ω ile ağırlıklandırılır: xᵢ⁽ᵏ⁺¹⁾ = (1 − ω)·xᵢ⁽ᵏ⁾ + ω·x̃ᵢ, burada x̃ᵢ Gauss-Seidel değeridir. ω = 1 Gauss-Seidel'e eşittir; 1 < ω < 2 aşırı gevşetme ile yakınsamayı hızlandırabilir; 0 < ω < 1 alt gevşetmedir. Yakınsama için 0 < ω < 2 gereklidir. En iyi ω problemden probleme değişir ve denemeyle ya da spektral yarıçaptan bulunur.

## Yakınsama koşulları
İteratif yöntem, iterasyon matrisinin spektral yarıçapı ρ(T) (özdeğerlerin mutlak değerce en büyüğü) 1'den küçükse her başlangıç için yakınsar; ρ(T) ne kadar küçükse yakınsama o kadar hızlıdır. A kesin köşegen baskın ise (her satırda |aᵢᵢ| > Σⱼ≠ᵢ |aᵢⱼ|) Jacobi ve Gauss-Seidel yakınsar; bu yeterli ama gerekli olmayan bir koşuldur. Simetrik pozitif tanımlı matrislerde Gauss-Seidel ve 0 < ω < 2 için SOR yakınsar. Köşegen baskın olmayan bir sistemde denklemlerin sırası değiştirilerek köşegen baskınlık sağlanabilir.

## Durma ölçütleri
Ardışık iterasyonlar arasındaki fark ||x⁽ᵏ⁺¹⁾ − x⁽ᵏ⁾||∞ < ε veya artık ||Ax⁽ᵏ⁾ − b||∞ < ε kullanılır; azami iterasyon sayısı da belirlenir.
