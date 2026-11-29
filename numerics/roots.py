"""Kök bulma yöntemleri. Her yöntem bir Sonuc nesnesi döndürür; hata durumunda çökmez."""
from .core import SayacliFonksiyon, Sonuc


def _isaret_farkli(u: float, v: float) -> bool:
    """u ve v zıt işaretli mi? (çarpım yerine işaret karşılaştırması: taşma riski yok)"""
    return (u < 0) != (v < 0)


def bisection(f, a: float, b: float, tol: float = 1e-4, max_iter: int = 100,
              olcut: str = "f") -> Sonuc:
    """[a, b] aralığında f(x) = 0 kökünü ikiye bölme yöntemiyle arar.

    olcut = "f": |f(c)| < tol olunca dur      (ör. "hacim farkı 1e-4 L'den küçük")
    olcut = "x": (b - a) / 2 < tol olunca dur  (kökün konumu için hata sınırı)
    """
    if olcut not in ("f", "x"):
        raise ValueError("olcut 'f' veya 'x' olmalı")

    f = SayacliFonksiyon(f)
    sonuc = Sonuc(yontem="bisection",
                  parametreler={"a": a, "b": b, "tol": tol, "max_iter": max_iter, "olcut": olcut})

    if a >= b:
        sonuc.durma_nedeni = f"Geçersiz aralık: a ({a}) < b ({b}) olmalı."
        return sonuc

    fa, fb = f(a), f(b)

    # Ön koşul: uç noktalarda işaret değişimi (ya da uçlardan biri zaten kök)
    if fa == 0 or fb == 0:
        sonuc.deger = a if fa == 0 else b
        sonuc.yakinsadi = True
        sonuc.durma_nedeni = "Aralığın uç noktası tam kök."
        sonuc.fonksiyon_degerlendirme = f.sayac
        return sonuc
    if not _isaret_farkli(fa, fb):
        sonuc.durma_nedeni = (f"Uygulanamaz: f(a) = {fa:.6g} ve f(b) = {fb:.6g} aynı işaretli; "
                              "aralıkta işaret değişimi yok.")
        sonuc.uyarilar.append("Bisection'ın ön koşulu f(a)·f(b) < 0 sağlanmıyor.")
        sonuc.fonksiyon_degerlendirme = f.sayac
        return sonuc

    for n in range(1, max_iter + 1):
        c = (a + b) / 2
        fc = f(c)
        yari_genislik = (b - a) / 2
        sonuc.iterasyonlar.append({
            "n": n, "a": a, "b": b, "c": c,
            "f(a)": fa, "f(b)": fb, "f(c)": fc,
            "(b-a)/2": yari_genislik,
        })

        if fc == 0:
            sonuc.yakinsadi, sonuc.durma_nedeni = True, f"{n}. iterasyonda f(c) = 0 (tam kök)."
        elif olcut == "f" and abs(fc) < tol:
            sonuc.yakinsadi = True
            sonuc.durma_nedeni = f"{n}. iterasyonda |f(c)| = {abs(fc):.3e} < tol = {tol:g}."
        elif olcut == "x" and yari_genislik < tol:
            sonuc.yakinsadi = True
            sonuc.durma_nedeni = f"{n}. iterasyonda (b-a)/2 = {yari_genislik:.3e} < tol = {tol:g}."

        if sonuc.yakinsadi:
            sonuc.deger = c
            break

        # Kökü içeren yarıyı seç
        if _isaret_farkli(fa, fc):
            b, fb = c, fc
        else:
            a, fa = c, fc
    else:  # döngü 'break' olmadan bitti -> tolerans sağlanamadı
        sonuc.deger = c
        sonuc.durma_nedeni = (f"Azami iterasyon sayısına ({max_iter}) ulaşıldı; "
                              "tolerans sağlanamadı.")

    sonuc.fonksiyon_degerlendirme = f.sayac
    return sonuc
