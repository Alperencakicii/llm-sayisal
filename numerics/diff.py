"""Sayısal türev: ileri, geri ve merkezi farklar (1.-4. mertebe) ve h analizi."""
from .core import SayacliFonksiyon, Sonuc
from .roots import _guvenli

# (mertebe, tür) -> (nokta kaydırmaları j [x + j*h], katsayılar, payda çarpanı, kesme hatası mertebesi)
# f^(m)(x) ≈ Σ c_j f(x + j h) / (çarpan · h^m)
FORMULLER = {
    (1, "ileri"):   ([0, 1],            [-1, 1],             1, 1),
    (1, "geri"):    ([-1, 0],           [-1, 1],             1, 1),
    (1, "merkezi"): ([-1, 1],           [-1, 1],             2, 2),
    (2, "ileri"):   ([0, 1, 2],         [1, -2, 1],          1, 1),
    (2, "geri"):    ([-2, -1, 0],       [1, -2, 1],          1, 1),
    (2, "merkezi"): ([-1, 0, 1],        [1, -2, 1],          1, 2),
    (3, "ileri"):   ([0, 1, 2, 3],      [-1, 3, -3, 1],      1, 1),
    (3, "geri"):    ([-3, -2, -1, 0],   [-1, 3, -3, 1],      1, 1),
    (3, "merkezi"): ([-2, -1, 1, 2],    [-1, 2, -2, 1],      2, 2),
    (4, "ileri"):   ([0, 1, 2, 3, 4],   [1, -4, 6, -4, 1],   1, 1),
    (4, "geri"):    ([-4, -3, -2, -1, 0], [1, -4, 6, -4, 1], 1, 1),
    (4, "merkezi"): ([-2, -1, 0, 1, 2], [1, -4, 6, -4, 1],   1, 2),
}


def _nokta_adi(j: int) -> str:
    """Kaydırmayı okunabilir yazar: 0 -> 'x', 1 -> 'x+h', -2 -> 'x-2h'."""
    if j == 0:
        return "x"
    adim = "h" if abs(j) == 1 else f"{abs(j)}h"
    return f"x+{adim}" if j > 0 else f"x-{adim}"


def formul_metni(mertebe: int, tur: str) -> str:
    """Formülü okunabilir metin olarak verir (PDF ve açıklama için)."""
    kaydirmalar, katsayilar, carpan, _ = FORMULLER[(mertebe, tur)]
    pay = ""
    for j, c in zip(kaydirmalar, katsayilar):
        katsayi = "" if abs(c) == 1 else str(abs(c))
        terim = f"{katsayi}f({_nokta_adi(j)})"
        pay += (f"-{terim}" if c < 0 else terim) if not pay else (f" - {terim}" if c < 0 else f" + {terim}")
    payda = ("2" if carpan == 2 else "") + ("h" if mertebe == 1 else f"h^{mertebe}")
    turev = "f'" if mertebe == 1 else ("f''" if mertebe == 2 else f"f^({mertebe})")
    return f"{turev}(x) ≈ [{pay}] / {payda}"


def sayisal_turev(f, x: float, h: float, mertebe: int = 1, tur: str = "merkezi") -> Sonuc:
    """Seçilen fark formülüyle f^(mertebe)(x) yaklaşımını hesaplar; kullanılan noktaları tabloya yazar."""
    f = SayacliFonksiyon(f)
    sonuc = Sonuc(yontem=f"{tur}_fark", parametreler={"x": x, "h": h, "mertebe": mertebe, "tur": tur})
    if (mertebe, tur) not in FORMULLER:
        sonuc.durma_nedeni = (f"Uygulanamaz: {mertebe}. mertebe '{tur}' fark formülü tanımlı değil "
                              "(mertebe 1-4, tür: ileri/geri/merkezi).")
        return sonuc
    if h <= 0:
        sonuc.durma_nedeni = f"Uygulanamaz: adım büyüklüğü h = {h} pozitif olmalı."
        return sonuc

    kaydirmalar, katsayilar, carpan, kesme = FORMULLER[(mertebe, tur)]
    sonuc.parametreler["formul"] = formul_metni(mertebe, tur)
    sonuc.parametreler["kesme_hatasi_mertebesi"] = f"O(h^{kesme})" if kesme > 1 else "O(h)"

    toplam = 0.0
    for j, c in zip(kaydirmalar, katsayilar):
        xi = x + j * h
        y, hata = _guvenli(f, xi)
        if hata:
            sonuc.durma_nedeni = "Hesaplanamadı: " + hata
            sonuc.uyarilar.append("Fark formülünün kullandığı noktalardan biri fonksiyonun tanım kümesi dışında.")
            sonuc.fonksiyon_degerlendirme = f.sayac
            return sonuc
        toplam += c * y
        sonuc.iterasyonlar.append({"nokta": _nokta_adi(j), "x_i": xi, "f(x_i)": y,
                                   "katsayı": c, "katsayı·f(x_i)": c * y})

    sonuc.deger = toplam / (carpan * h ** mertebe)
    sonuc.yakinsadi = True
    sonuc.durma_nedeni = f"{sonuc.parametreler['formul']}, h = {h:g}"
    sonuc.fonksiyon_degerlendirme = f.sayac
    return sonuc


def h_analizi(f, x: float, h_listesi, mertebe: int = 1, tur: str = "merkezi", gercek: float | None = None):
    """Farklı h değerleriyle türevi hesaplar. Gerçek değer verilirse hatayı ve ardışık hata oranını,
    verilmezse ardışık iki yaklaşım arasındaki farkı raporlar. En küçük hatanın h'sini işaretler."""
    satirlar = []
    for h in h_listesi:
        s = sayisal_turev(f, x, h, mertebe, tur)
        satir = {"h": h, "D(h)": s.deger}
        if gercek is not None and s.deger is not None:
            satir["hata"] = abs(s.deger - gercek)
        satirlar.append(satir)
    for onceki, simdiki in zip(satirlar, satirlar[1:]):
        if "hata" in simdiki and simdiki["hata"] > 0 and onceki.get("hata"):
            simdiki["hata_orani"] = onceki["hata"] / simdiki["hata"]
        if onceki["D(h)"] is not None and simdiki["D(h)"] is not None:
            simdiki["ardisik_fark"] = abs(simdiki["D(h)"] - onceki["D(h)"])
    if gercek is not None:
        en_iyi = min((s for s in satirlar if "hata" in s), key=lambda s: s["hata"])
        en_iyi["en_iyi"] = True
    return satirlar