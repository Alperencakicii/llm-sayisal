"""Sayısal integral yöntemleri. Her yöntem bir Sonuc döndürür; hata durumunda çökmez."""
from .core import SayacliFonksiyon, Sonuc
from .roots import _guvenli


def trapez_basit(f, a: float, b: float) -> Sonuc:
    """Basit trapez: ∫_a^b f(x) dx ≈ (b - a) * [f(a) + f(b)] / 2"""
    return trapez_bilesik(f, a, b, n=1, yontem_adi="trapez_basit")


def trapez_bilesik(f, a: float, b: float, n: int, yontem_adi: str = "trapez_bilesik") -> Sonuc:
    """Bileşik trapez: [a, b] aralığını n eşit alt aralığa bölüp yamukların alanlarını toplar.

    h = (b - a) / n,   x_i = a + i*h
    ∫_a^b f(x) dx ≈ h * [ f(x_0)/2 + f(x_1) + ... + f(x_(n-1)) + f(x_n)/2 ]
    """
    f = SayacliFonksiyon(f)
    sonuc = Sonuc(yontem=yontem_adi, parametreler={"a": a, "b": b, "n": n})

    if not isinstance(n, int) or n < 1:
        sonuc.durma_nedeni = f"Geçersiz alt aralık sayısı: n = {n} (pozitif tam sayı olmalı)."
        return sonuc

    h = (b - a) / n
    sonuc.parametreler["h"] = h
    toplam = 0.0
    for i in range(n + 1):
        x = a + i * h
        y, hata = _guvenli(f, x)
        if hata:
            sonuc.durma_nedeni = "Hesaplanamadı: " + hata
            sonuc.uyarilar.append("İntegral alınan aralıkta fonksiyon tanımsız veya sonsuz olabilir.")
            sonuc.fonksiyon_degerlendirme = f.sayac
            return sonuc
        agirlik = 0.5 if i in (0, n) else 1.0
        toplam += agirlik * y
        sonuc.iterasyonlar.append({"i": i, "x_i": x, "f(x_i)": y, "ağırlık": agirlik,
                                   "ağırlık·f(x_i)": agirlik * y})

    sonuc.deger = h * toplam
    sonuc.yakinsadi = True
    sonuc.durma_nedeni = f"n = {n} alt aralık, h = {h:.6g} ile hesaplandı."
    if a > b:
        sonuc.uyarilar.append("a > b: integral sınırları ters, sonuç işaret değiştirmiş olarak verildi.")
    sonuc.fonksiyon_degerlendirme = f.sayac
    return sonuc


def trapez_n_karsilastir(f, a: float, b: float, n_listesi) -> list[dict]:
    """Aynı integrali farklı n değerleriyle hesaplar; ardışık farkları ve
    Richardson hata tahminini -(T_2n - T_n)/3 verir (n her seferinde iki katına çıkıyorsa)."""
    satirlar, onceki = [], None
    for n in n_listesi:
        s = trapez_bilesik(f, a, b, n)
        satir = {"n": n, "h": s.parametreler.get("h"), "T_n": s.deger, "fark": None,
                 "hata_tahmini": None, "fark_orani": None}
        if onceki is not None and s.deger is not None and onceki["T_n"] is not None:
            satir["fark"] = s.deger - onceki["T_n"]
            if n == 2 * onceki["n"]:
                # Richardson: I ≈ T_2n + (T_2n - T_n)/3  ->  T_2n'nin hatası (T_2n - I) ≈ -(T_2n - T_n)/3
                satir["hata_tahmini"] = -satir["fark"] / 3
            if onceki["fark"]:
                satir["fark_orani"] = onceki["fark"] / satir["fark"]
        satirlar.append(satir)
        onceki = satir
    return satirlar

