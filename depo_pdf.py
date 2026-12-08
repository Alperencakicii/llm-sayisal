"""Yönergedeki örnek depo problemini (A-E) kendi yöntemlerimizle çözer ve PDF cevap kâğıdı üretir.

Bu örnekte açıklama metinleri elle yazılmıştır (ileride LLM dolduracak);
BÜTÜN SAYILAR hesaplama motorunun Sonuc kayıtlarından alınır.
"""
import math
import time

import numpy
import sympy

from numerics.core import SayacliFonksiyon
from numerics.expr import fonksiyona_cevir, ifadeyi_coz
from numerics.integral import trapez_bilesik, trapez_n_karsilastir
from numerics.roots import bisection, secant
from pdfgen.sheet import CevapKagidi, Kontrol, Sik, cevap_kagidi_olustur, sayi

SORU = """Bir depoda başlangıçta 12 litre su bulunmaktadır. Depoya giren suyun debisi q(t) = 4 + 2e^(-0,2t) bağıntısıyla verilmektedir (t dakika, q litre/dakika). Depodan su çıkışı ve hacim kaybı yoktur. Depodaki su miktarının 32 litreye ulaşma süresi araştırılacaktır.
A. Depodaki su miktarını zamanın fonksiyonu olarak ifade ediniz; çözülecek denklemi kurunuz; çözümün [0, 5] dakikada bulunduğunu ve tek olduğunu gerekçelendiriniz.
B. İlk dört dakikada giren su miktarını bileşik trapez yöntemiyle n = 8, 16, 32 için hesaplayınız; toplam hacmi belirtiniz.
C. İntegrali her değerlendirmede n = 32 trapezle hesaplayarak süreyi bisection ile bulunuz ([0, 5], |V - 32| < 1e-4 L, en fazla 100 iterasyon).
D. Aynı fonksiyonu Secant ile çözünüz (x0 = 0, x1 = 5, aynı tolerans) ve bisection ile karşılaştırınız.
E. Analitik integralle referans süre bulunuz; C'yi n = 64 ile tekrarlayınız; integral ve kök bulma hatalarını ayırınız."""

V0, HEDEF, TOL = 12.0, 32.0, 1e-4
q_saf = fonksiyona_cevir(ifadeyi_coz("4 + 2*e^(-0,2t)"), "t")


def kok_problemi(n):
    """g(T) = V0 + ∫_0^T q dt (n alt aralıklı trapez) - HEDEF; debi çağrılarını sayan q ile birlikte."""
    q = SayacliFonksiyon(q_saf)
    return (lambda T: V0 + trapez_bilesik(q, 0.0, T, n).deger - HEDEF), q


# ------------------------------------------------------------------ hesaplar (hepsi motordan)
g32, _ = kok_problemi(32)
g0, g5 = g32(0.0), g32(5.0)
q_min = min(q_saf(t / 100) for t in range(0, 501))          # [0,5] taraması: q > 0 mı?

karsilastirma = trapez_n_karsilastir(q_saf, 0, 4, [8, 16, 32])
t8 = trapez_bilesik(q_saf, 0, 4, 8)

gC, qC = kok_problemi(32)
t0 = time.perf_counter(); C = bisection(gC, 0, 5, tol=TOL, max_iter=100); sureC = time.perf_counter() - t0
gD, qD = kok_problemi(32)
t0 = time.perf_counter(); D = secant(gD, 0, 5, tol=TOL, max_iter=100); sureD = time.perf_counter() - t0

V_analitik = lambda T: V0 + 4 * T + 10 * (1 - math.exp(-0.2 * T)) - HEDEF      # yalnızca E (kontrol)
T_REF = bisection(V_analitik, 0, 5, tol=1e-14, olcut="x", max_iter=200).deger
ayristirma = []
for n in (32, 64):
    g_n, _ = kok_problemi(n)
    T_kesin = bisection(g_n, 0, 5, tol=1e-13, olcut="x", max_iter=200).deger
    T_n = bisection(g_n, 0, 5, tol=TOL, max_iter=100).deger
    ayristirma.append({"n": n, "T (dk)": T_n, "toplam hata": T_n - T_REF,
                       "integral hatası": T_kesin - T_REF, "kök bulma hatası": T_n - T_kesin})
E64 = bisection(kok_problemi(64)[0], 0, 5, tol=TOL, max_iter=100)

# ------------------------------------------------------------------ cevap kâğıdı
kagit = CevapKagidi(
    baslik="Değişken debiyle dolan depo",
    soru_metni=SORU,
    verilenler=[("V₀", V0, "L", "başlangıçtaki su miktarı"),
                ("V_hedef", HEDEF, "L", "ulaşılması istenen hacim"),
                ("q(t)", "4 + 2e^(-0,2t)", "L/dk", "depoya giren debi"),
                ("tol", TOL, "L", "hacim toleransı (C, D)")],
    bilinmeyenler=[("T", "dk", "depodaki su miktarının 32 L'ye ulaştığı an")],
    varsayimlar=["Depodan su çıkışı ve hacim kaybı yoktur (soruda verilmiştir).",
                 "Debi fonksiyonu [0, 5] dakika aralığında süreklidir."],
    model=["Depoya giren su, debinin zamana göre integralidir. Başlangıç hacmine eklenince t anındaki hacim:"],
    model_formulleri=["V(t) = V₀ + ∫₀ᵗ q(τ) dτ = 12 + ∫₀ᵗ (4 + 2e^(-0,2τ)) dτ   [L]",
                      "Aranan T için:  g(T) = V(T) − 32 = 0"],
)

kagit.siklar.append(Sik(
    etiket="A", gorev="Modelleme; çözümün [0, 5] aralığında var ve tek olduğunun gösterilmesi",
    yontem="Varlık için Ara Değer Teoremi (g sürekli ve uçlarda zıt işaretli), teklik için g'nin işareti "
           "kullanılır. g'(T) = q(T) olduğundan (integralin türevi), q > 0 ise g kesin artandır.",
    kontroller=[Kontrol("g(0)", f"{sayi(g0)} L (n = 32 trapez)", "uygun" if g0 < 0 else "uygun_degil"),
                Kontrol("g(5)", f"{sayi(g5)} L (n = 32 trapez)", "uygun" if g5 > 0 else "uygun_degil"),
                Kontrol("İşaret değişimi", "g(0)·g(5) < 0" if g0 * g5 < 0 else "yok",
                        "uygun" if g0 * g5 < 0 else "uygun_degil"),
                Kontrol("q(t) > 0, t ∈ [0, 5]", f"en küçük değer ≈ {sayi(q_min, 6)} L/dk (0,01 adımlı tarama)",
                        "uygun" if q_min > 0 else "uygun_degil")],
    dogrulama=["q(t) = 4 + 2e^(-0,2t) her t için 4'ten büyüktür; bu yüzden g kesin artandır ve en fazla bir kez "
               "sıfırdan geçer. İşaret değişimiyle birlikte [0, 5] aralığında <b>tam bir kök</b> vardır."],
    sonuc="<b>Denklem:</b> 12 + ∫₀ᵀ (4 + 2e^(-0,2t)) dt − 32 = 0;  çözüm [0, 5] dk aralığında vardır ve tektir.",
))

kagit.siklar.append(Sik(
    etiket="B", gorev="İlk 4 dakikada giren su: bileşik trapez, n = 8, 16, 32",
    yontem="Bileşik trapez yöntemi: aralık n eşit parçaya bölünür, her parçada yamuk alanı alınır. "
           "Kesme hatası O(h²) olduğundan n iki katına çıkınca hata yaklaşık dörtte birine iner.",
    kontroller=[Kontrol("q sürekli mi?", "üstel fonksiyon toplamı; [0, 4]'te sürekli", "uygun"),
                Kontrol("n pozitif tam sayı", "8, 16, 32", "uygun")],
    formuller=["h = (b − a)/n,   ∫ₐᵇ q dt ≈ h · [ q(t₀)/2 + q(t₁) + … + q(tₙ₋₁) + q(tₙ)/2 ]"],
    tablolar=[("n = 8 için hesap tablosu (h = 0,5)", t8),
              ("Alt aralık sayısının etkisi",
               [{"n": r["n"], "h": r["h"], "T_n (L)": r["T_n"], "toplam hacim (L)": V0 + r["T_n"],
                 "ardışık fark": r["fark"], "Richardson hata tahmini": r["hata_tahmini"]} for r in karsilastirma])],
    dogrulama=[f"Ardışık farkların oranı ≈ {sayi(karsilastirma[2]['fark_orani'], 4)}: trapezin O(h²) "
               "davranışı (beklenen ≈ 4) doğrulanır.",
               f"Richardson tahminine göre n = 32 sonucunun hatası ≈ {sayi(karsilastirma[2]['hata_tahmini'], 3)} L."],
    sonuc=f"<b>n = 8:</b> {sayi(karsilastirma[0]['T_n'], 9)} L,  <b>n = 16:</b> {sayi(karsilastirma[1]['T_n'], 9)} L,  "
          f"<b>n = 32:</b> {sayi(karsilastirma[2]['T_n'], 9)} L.  Toplam hacim (n = 32): "
          f"<b>{sayi(V0 + karsilastirma[2]['T_n'], 9)} L</b>.",
    yorum=["n arttıkça sonuç azalarak yakınsıyor: q dışbükey (konveks) olduğundan trapez integrali fazla tahmin eder."],
))

kagit.siklar.append(Sik(
    etiket="C", gorev="Her değerlendirmede n = 32 trapez + Bisection, [0, 5], |V − 32| < 10⁻⁴ L",
    yontem="Bisection: aralık her adımda ikiye bölünür, işaret değişimini içeren yarı seçilir. Ön koşul "
           "(sürekli g ve g(0)·g(5) < 0) A şıkkında doğrulandı. Her yeni T adayında integral aralığı [0, T] ve "
           "adım h = T/32 yeniden kurulur.",
    kontroller=[Kontrol("g(0)·g(5) < 0", f"{sayi(g0, 6)} · {sayi(g5, 6)}", "uygun"),
                Kontrol("Durma ölçütü", "|g(c)| < 1e-4 L (soruda istenen hacim toleransı)", "uygun")],
    formuller=["c = (a + b)/2;   g(a)·g(c) < 0 ise b ← c, değilse a ← c"],
    tablolar=[("Bisection iterasyon tablosu", C)],
    dogrulama=[f"Durma nedeni: {C.durma_nedeni}",
               f"Son aralık yarı genişliği: {sayi(C.iterasyonlar[-1]['(b-a)/2'], 4)} dk (kökün konumu için garanti edilen sınır).",
               f"Değerlendirme sayıları: g(T) {C.fonksiyon_degerlendirme} kez, debi q(t) {qC.sayac} kez "
               f"(her g çağrısı 33 debi değeri kullanır)."],
    sonuc=f"<b>T ≈ {sayi(C.deger, 9)} dk</b>  ({len(C.iterasyonlar)} iterasyon)",
    basarili=C.yakinsadi,
))

kagit.siklar.append(Sik(
    etiket="D", gorev="Aynı fonksiyonla Secant (x₀ = 0, x₁ = 5) ve Bisection ile karşılaştırma",
    yontem="Secant: son iki noktadan geçen kirişin ekseni kestiği yer yeni tahmindir. Türev ve işaret değişimi "
           "istemez; süperlineer (≈ 1,618 mertebe) yakınsar ama yakınsama garantisi yoktur.",
    kontroller=[Kontrol("x₀ ≠ x₁", "0 ve 5", "uygun"),
                Kontrol("g(x₁) − g(x₀) ≠ 0", f"{sayi(g5 - g0, 6)}", "uygun")],
    formuller=["x_(n+1) = x_n − g(x_n) · (x_n − x_(n−1)) / (g(x_n) − g(x_(n−1)))"],
    tablolar=[("Secant iterasyon tablosu", D),
              ("Bisection ile karşılaştırma",
               [{"yöntem": "Bisection", "iterasyon": len(C.iterasyonlar), "g değerl.": C.fonksiyon_degerlendirme,
                 "q değerl.": qC.sayac, "T (dk)": C.deger, "süre (ms)": sureC * 1000},
                {"yöntem": "Secant", "iterasyon": len(D.iterasyonlar), "g değerl.": D.fonksiyon_degerlendirme,
                 "q değerl.": qD.sayac, "T (dk)": D.deger, "süre (ms)": sureD * 1000}])],
    dogrulama=[f"Durma nedeni: {D.durma_nedeni}",
               f"İki yöntemin sonuçları arasındaki fark: {sayi(abs(C.deger - D.deger), 3)} dk "
               "(ikisi de aynı yaklaşık fonksiyonun kökünü, farklı durma noktalarında buluyor)."]
              + [f"Uyarı: {u}" for u in D.uyarilar],
    sonuc=f"<b>T ≈ {sayi(D.deger, 9)} dk</b>  ({len(D.iterasyonlar)} iterasyon)",
    yorum=[f"Secant {len(C.iterasyonlar)} yerine {len(D.iterasyonlar)} iterasyonda, {qC.sayac} yerine {qD.sayac} "
           "debi değerlendirmesiyle sonuca ulaştı; buna karşılık Bisection'ın aralık garantisi vardır."],
    basarili=D.yakinsadi,
))

kagit.siklar.append(Sik(
    etiket="E", gorev="Analitik referans, n = 64 tekrar, hata kaynaklarının ayrılması ve durma stratejisi",
    yontem="Referans için integral analitik alınır (yalnızca bağımsız KONTROL amacıyla): "
           "V(T) = 12 + 4T + 10(1 − e^(-0,2T)). Kök, |Δx| ölçütüyle 10⁻¹⁴ hassasiyetle bulunur. "
           "Her n için 'kesin yaklaşık kök' (aynı trapez fonksiyonunun çok sıkı çözümü) ayrıca hesaplanarak "
           "toplam hata, integral hatası ve kök bulma hatası olarak ayrıştırılır.",
    tablolar=[("Hata ayrıştırması (dakika)", ayristirma)],
    dogrulama=[f"Referans süre: T* = {sayi(T_REF, 12)} dk.",
               f"n = 64 ile Bisection: T ≈ {sayi(E64.deger, 9)} dk ({len(E64.iterasyonlar)} iterasyon).",
               f"n iki katına çıkınca integral hatası {sayi(ayristirma[0]['integral hatası'], 3)} → "
               f"{sayi(ayristirma[1]['integral hatası'], 3)} dk (≈ dörtte bir, O(h²)).",
               f"Hacim toleransının süreye etkisi: |ΔT| ≈ |ΔV| / q(T*) = 1e-4 / {sayi(q_saf(T_REF), 5)} ≈ "
               f"{sayi(1e-4 / q_saf(T_REF), 2)} dk; bu yalnızca kök bulma hatasını sınırlar, integral hatası ayrıca eklenir."],
    sonuc=f"<b>T* ≈ {sayi(T_REF, 10)} dk</b> (referans).  Hacim toleransı tek başına süre hatasını garanti etmez.",
    yorum=["Önerilen strateji (|T − T*| < 10⁻⁴ dk için): (1) kök bulmada |Δx| (aralık) ölçütü ile tol = 5·10⁻⁵ dk; "
           "(2) n'yi, Richardson tahmini / q(T) ile hesaplanan integral kaynaklı süre hatası 5·10⁻⁵ dk'nın altında "
           "kalacak şekilde iki katına çıkararak seçmek. İki hatanın toplamı 10⁻⁴ dk'nın altında kalır."],
))

kagit.kunye = {"Hesaplama motoru": "numerics (bisection, secant, trapez_bilesik) — öğrenci kodu",
               "NumPy / SymPy": f"{numpy.__version__} / {sympy.__version__}",
               "Dil modeli": "Bu örnekte kullanılmadı (açıklamalar elle yazıldı)",
               "Analitik integral": "Yalnızca E şıkkında bağımsız kontrol için"}

yol = cevap_kagidi_olustur(kagit, "cikti/depo_cevap_kagidi.pdf")
print(f"PDF oluşturuldu: {yol.resolve()}")