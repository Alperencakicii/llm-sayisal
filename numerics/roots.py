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


def _guvenli(f, x):
    """f(x)'i hesaplar; tanımsızlık/taşma olursa (None, açıklama) döndürür."""
    try:
        y = f(x)
    except ZeroDivisionError:
        return None, f"x = {x:.6g} noktasında sıfıra bölme (fonksiyon tanımsız)."
    except (ValueError, OverflowError) as hata:
        return None, f"x = {x:.6g} noktasında fonksiyon hesaplanamadı ({hata})."
    if isinstance(y, complex) or y != y or y in (float("inf"), float("-inf")):
        return None, f"x = {x:.6g} noktasında fonksiyon değeri sonlu bir gerçel sayı değil ({y})."
    return y, ""


def _koke_tahmini_uzaklik(x_eski, f_eski, x_yeni, f_yeni) -> float:
    """Son iki noktanın eğimiyle köke kalan uzaklığı tahmin eder: |f| / |eğim|.
    Fonksiyon düz bir bölgedeyse (eğim çok küçük) f küçük olsa bile bu uzaklık büyük çıkar."""
    if x_yeni == x_eski:
        return 0.0
    egim = (f_yeni - f_eski) / (x_yeni - x_eski)
    return float("inf") if egim == 0 else abs(f_yeni / egim)


def secant(f, x0: float, x1: float, tol: float = 1e-4, max_iter: int = 100,
           olcut: str = "f") -> Sonuc:
    """İki başlangıç değerinden kiriş (secant) yöntemiyle f(x) = 0 kökünü arar.

    x_{n+1} = x_n - f(x_n) * (x_n - x_{n-1}) / (f(x_n) - f(x_{n-1}))

    olcut = "f": |f(x_{n+1})| < tol olunca dur
    olcut = "x": |x_{n+1} - x_n| < tol olunca dur
    """
    if olcut not in ("f", "x"):
        raise ValueError("olcut 'f' veya 'x' olmalı")

    f = SayacliFonksiyon(f)
    sonuc = Sonuc(yontem="secant",
                  parametreler={"x0": x0, "x1": x1, "tol": tol, "max_iter": max_iter, "olcut": olcut})

    if x0 == x1:
        sonuc.durma_nedeni = "Geçersiz başlangıç: x0 ve x1 farklı olmalı."
        return sonuc

    f0, hata = _guvenli(f, x0)
    if hata:
        sonuc.durma_nedeni = "Hesaplanamadı: " + hata
        sonuc.fonksiyon_degerlendirme = f.sayac
        return sonuc
    f1, hata = _guvenli(f, x1)
    if hata:
        sonuc.durma_nedeni = "Hesaplanamadı: " + hata
        sonuc.fonksiyon_degerlendirme = f.sayac
        return sonuc

    for n in range(1, max_iter + 1):
        payda = f1 - f0
        if payda == 0:
            sonuc.deger = x1
            sonuc.durma_nedeni = (f"{n}. iterasyonda f(x_n) - f(x_(n-1)) = 0: kiriş yatay, "
                                  "x eksenini kesmiyor (sıfıra bölme).")
            sonuc.uyarilar.append("İki nokta aynı fonksiyon değerine sahip; farklı başlangıç değerleri deneyin.")
            break

        x2 = x1 - f1 * (x1 - x0) / payda
        f2, hata = _guvenli(f, x2)
        if hata:
            sonuc.deger = x1
            sonuc.durma_nedeni = f"{n}. iterasyonda hesaplanamadı: " + hata
            break

        adim = abs(x2 - x1)
        sonuc.iterasyonlar.append({
            "n": n, "x_(n-1)": x0, "x_n": x1, "f(x_(n-1))": f0, "f(x_n)": f1,
            "x_(n+1)": x2, "f(x_(n+1))": f2, "|x_(n+1)-x_n|": adim,
        })

        if f2 == 0:
            sonuc.yakinsadi, sonuc.durma_nedeni = True, f"{n}. iterasyonda f(x) = 0 (tam kök)."
        elif olcut == "f" and abs(f2) < tol:
            sonuc.yakinsadi = True
            sonuc.durma_nedeni = f"{n}. iterasyonda |f(x)| = {abs(f2):.3e} < tol = {tol:g}."
            uzaklik = _koke_tahmini_uzaklik(x1, f1, x2, f2)
            if uzaklik > 10 * tol:  # fonksiyon küçük ama kök hâlâ uzakta görünüyor -> şüpheli
                sonuc.uyarilar.append(
                    f"|f(x)| tolerans altında ama köke tahmini uzaklık büyük (≈ {uzaklik:.3g}). Fonksiyon "
                    "düz bir bölgede olabilir; bu gerçek bir kök olmayabilir (sahte yakınsama riski).")
        elif olcut == "x" and adim < tol:
            sonuc.yakinsadi = True
            sonuc.durma_nedeni = f"{n}. iterasyonda |x_(n+1) - x_n| = {adim:.3e} < tol = {tol:g}."

        if sonuc.yakinsadi:
            sonuc.deger = x2
            break

        x0, f0, x1, f1 = x1, f1, x2, f2
    else:
        sonuc.deger = x1
        sonuc.durma_nedeni = (f"Azami iterasyon sayısına ({max_iter}) ulaşıldı; tolerans sağlanamadı. "
                              "Yöntem yakınsamıyor olabilir.")

    sonuc.fonksiyon_degerlendirme = f.sayac
    return sonuc


def regula_falsi(f, a: float, b: float, tol: float = 1e-4, max_iter: int = 100,
                 olcut: str = "f") -> Sonuc:
    """[a, b] aralığında yanlış konum (regula falsi) yöntemiyle f(x) = 0 kökünü arar.

    c = b - f(b) * (b - a) / (f(b) - f(a));  kök her zaman işaret değiştiren aralıkta tutulur.

    olcut = "f": |f(c)| < tol olunca dur
    olcut = "x": |c_n - c_(n-1)| < tol olunca dur
                 (aralık genişliği bu yöntemde sıfıra inmeyebilir, bu yüzden kullanılmaz)
    """
    if olcut not in ("f", "x"):
        raise ValueError("olcut 'f' veya 'x' olmalı")

    f = SayacliFonksiyon(f)
    sonuc = Sonuc(yontem="regula_falsi",
                  parametreler={"a": a, "b": b, "tol": tol, "max_iter": max_iter, "olcut": olcut})

    if a >= b:
        sonuc.durma_nedeni = f"Geçersiz aralık: a ({a}) < b ({b}) olmalı."
        return sonuc

    fa, hata = _guvenli(f, a)
    fb, hata2 = (None, "") if hata else _guvenli(f, b)
    if hata or hata2:
        sonuc.durma_nedeni = "Hesaplanamadı: " + (hata or hata2)
        sonuc.fonksiyon_degerlendirme = f.sayac
        return sonuc

    if fa == 0 or fb == 0:
        sonuc.deger = a if fa == 0 else b
        sonuc.yakinsadi = True
        sonuc.durma_nedeni = "Aralığın uç noktası tam kök."
        sonuc.fonksiyon_degerlendirme = f.sayac
        return sonuc
    if not _isaret_farkli(fa, fb):
        sonuc.durma_nedeni = (f"Uygulanamaz: f(a) = {fa:.6g} ve f(b) = {fb:.6g} aynı işaretli; "
                              "aralıkta işaret değişimi yok.")
        sonuc.uyarilar.append("Regula Falsi'nin ön koşulu f(a)·f(b) < 0 sağlanmıyor.")
        sonuc.fonksiyon_degerlendirme = f.sayac
        return sonuc

    c_onceki = None
    ayni_uc, son_uc = 0, None          # aynı ucun art arda kaç kez sabit kaldığı (takılma tespiti)
    for n in range(1, max_iter + 1):
        c = b - fb * (b - a) / (fb - fa)
        fc, hata = _guvenli(f, c)
        if hata:
            sonuc.deger = c_onceki
            sonuc.durma_nedeni = f"{n}. iterasyonda hesaplanamadı: " + hata
            break
        degisim = abs(c - c_onceki) if c_onceki is not None else float("nan")
        sonuc.iterasyonlar.append({
            "n": n, "a": a, "b": b, "f(a)": fa, "f(b)": fb,
            "c": c, "f(c)": fc, "|c_n-c_(n-1)|": degisim,
        })

        if fc == 0:
            sonuc.yakinsadi, sonuc.durma_nedeni = True, f"{n}. iterasyonda f(c) = 0 (tam kök)."
        elif olcut == "f" and abs(fc) < tol:
            sonuc.yakinsadi = True
            sonuc.durma_nedeni = f"{n}. iterasyonda |f(c)| = {abs(fc):.3e} < tol = {tol:g}."
        elif olcut == "x" and c_onceki is not None and degisim < tol:
            sonuc.yakinsadi = True
            sonuc.durma_nedeni = f"{n}. iterasyonda |c_n - c_(n-1)| = {degisim:.3e} < tol = {tol:g}."

        if sonuc.yakinsadi:
            sonuc.deger = c
            break

        # Kökü içeren yarıyı seç ve hangi ucun sabit kaldığını say
        if _isaret_farkli(fa, fc):
            b, fb, sabit = c, fc, "a"
        else:
            a, fa, sabit = c, fc, "b"
        ayni_uc = ayni_uc + 1 if sabit == son_uc else 1
        son_uc = sabit
        c_onceki = c
    else:
        sonuc.deger = c
        sonuc.durma_nedeni = (f"Azami iterasyon sayısına ({max_iter}) ulaşıldı; "
                              "tolerans sağlanamadı.")

    if ayni_uc >= 5:
        sonuc.uyarilar.append(
            f"Takılma: '{son_uc}' ucu art arda {ayni_uc} iterasyon boyunca değişmedi. Yöntem köke tek "
            "taraftan yaklaşıyor; aralık daralmıyor ve yakınsama yavaşlayabilir.")
    sonuc.fonksiyon_degerlendirme = f.sayac
    return sonuc


def newton_raphson(f, df, x0: float, tol: float = 1e-4, max_iter: int = 100,
                   olcut: str = "f", turev_esigi: float = 1e-12) -> Sonuc:
    """Teğet (Newton-Raphson) yöntemiyle f(x) = 0 kökünü arar.

    x_{n+1} = x_n - f(x_n) / f'(x_n)

    df          : f'nin türevi (fonksiyon olarak)
    olcut = "f" : |f(x_{n+1})| < tol olunca dur
    olcut = "x" : |x_{n+1} - x_n| < tol olunca dur
    turev_esigi : |f'(x)| bundan küçükse teğet neredeyse yatay kabul edilir ve durulur
    """
    if olcut not in ("f", "x"):
        raise ValueError("olcut 'f' veya 'x' olmalı")

    f = SayacliFonksiyon(f)
    df = SayacliFonksiyon(df)
    sonuc = Sonuc(yontem="newton_raphson",
                  parametreler={"x0": x0, "tol": tol, "max_iter": max_iter, "olcut": olcut})

    x = x0
    fx, hata = _guvenli(f, x)
    if hata:
        sonuc.durma_nedeni = "Hesaplanamadı: " + hata
        sonuc.fonksiyon_degerlendirme = f.sayac
        return sonuc

    x_iki_once = None                  # döngü (salınım) tespiti için
    for n in range(1, max_iter + 1):
        dfx, hata = _guvenli(df, x)
        if hata:
            sonuc.deger = x
            sonuc.durma_nedeni = f"{n}. iterasyonda türev hesaplanamadı: " + hata
            break
        if abs(dfx) < turev_esigi:
            sonuc.deger = x
            sonuc.durma_nedeni = (f"{n}. iterasyonda f'(x) = {dfx:.3g} ≈ 0: teğet yatay, x eksenini "
                                  "kesmiyor (sıfıra bölme).")
            sonuc.uyarilar.append("Türevin sıfır olduğu bir noktaya gelindi; farklı bir başlangıç değeri deneyin.")
            break

        x_yeni = x - fx / dfx
        f_yeni, hata = _guvenli(f, x_yeni)
        if hata:
            sonuc.deger = x
            sonuc.durma_nedeni = f"{n}. iterasyonda hesaplanamadı: " + hata
            break

        adim = abs(x_yeni - x)
        sonuc.iterasyonlar.append({
            "n": n, "x_n": x, "f(x_n)": fx, "f'(x_n)": dfx,
            "x_(n+1)": x_yeni, "f(x_(n+1))": f_yeni, "|x_(n+1)-x_n|": adim,
        })

        if f_yeni == 0:
            sonuc.yakinsadi, sonuc.durma_nedeni = True, f"{n}. iterasyonda f(x) = 0 (tam kök)."
        elif olcut == "f" and abs(f_yeni) < tol:
            sonuc.yakinsadi = True
            sonuc.durma_nedeni = f"{n}. iterasyonda |f(x)| = {abs(f_yeni):.3e} < tol = {tol:g}."
            uzaklik = _koke_tahmini_uzaklik(x, fx, x_yeni, f_yeni)
            if uzaklik > 10 * tol:
                sonuc.uyarilar.append(
                    f"|f(x)| tolerans altında ama köke tahmini uzaklık büyük (≈ {uzaklik:.3g}); "
                    "sahte yakınsama riski.")
        elif olcut == "x" and adim < tol:
            sonuc.yakinsadi = True
            sonuc.durma_nedeni = f"{n}. iterasyonda |x_(n+1) - x_n| = {adim:.3e} < tol = {tol:g}."

        if sonuc.yakinsadi:
            sonuc.deger = x_yeni
            break

        # Döngü tespiti: iki adım önceki noktaya geri dönüldüyse yöntem salınıyor demektir
        if x_iki_once is not None and abs(x_yeni - x_iki_once) <= 1e-12 * max(1.0, abs(x_yeni)):
            sonuc.deger = x_yeni
            sonuc.durma_nedeni = (f"{n}. iterasyonda döngü tespit edildi: yöntem {x_iki_once:.6g} ile "
                                  f"{x:.6g} arasında gidip geliyor; yakınsamıyor.")
            sonuc.uyarilar.append("Başlangıç değeri köke yeterince yakın değil; farklı bir x0 deneyin.")
            break

        x_iki_once, x, fx = x, x_yeni, f_yeni
    else:
        sonuc.deger = x
        sonuc.durma_nedeni = (f"Azami iterasyon sayısına ({max_iter}) ulaşıldı; tolerans sağlanamadı. "
                              "Yöntem yakınsamıyor olabilir.")

    sonuc.fonksiyon_degerlendirme = f.sayac + df.sayac
    sonuc.parametreler["f_degerlendirme"] = f.sayac
    sonuc.parametreler["turev_degerlendirme"] = df.sayac
    return sonuc


def muller(f, x0: float, x1: float, x2: float, tol: float = 1e-4, max_iter: int = 100,
           olcut: str = "x", karmasik_izin: bool = True) -> Sonuc:
    """Üç noktadan geçen parabolle (Müller yöntemi) f(x) = 0 kökünü arar.

    h1 = x1 - x0, h2 = x2 - x1, d1 = (f1 - f0)/h1, d2 = (f2 - f1)/h2
    a = (d2 - d1)/(h2 + h1),  b = a*h2 + d2,  c = f2
    x3 = x2 - 2c / (b ± sqrt(b^2 - 4ac))   (paydanın mutlak değeri büyük olan işaret seçilir)

    olcut = "x": |x3 - x2| < tol olunca dur      olcut = "f": |f(x3)| < tol olunca dur
    karmasik_izin: True ise karekökün içi negatif olduğunda karmaşık sayılarla devam edilir
                   (f karmaşık sayı kabul etmeli: karmasik_fonksiyona_cevir ile üretilir).
    """
    import cmath

    if olcut not in ("f", "x"):
        raise ValueError("olcut 'f' veya 'x' olmalı")

    def hesapla(x):
        try:
            y = f(x)
        except (ZeroDivisionError, ValueError, OverflowError, TypeError) as hata:
            return None, f"x = {x} noktasında fonksiyon hesaplanamadı ({hata})."
        if not cmath.isfinite(complex(y)):
            return None, f"x = {x} noktasında fonksiyon değeri sonlu değil ({y})."
        return y, ""

    f = SayacliFonksiyon(f)
    sonuc = Sonuc(yontem="muller", parametreler={"x0": x0, "x1": x1, "x2": x2, "tol": tol,
                                                  "max_iter": max_iter, "olcut": olcut})
    if len({x0, x1, x2}) < 3:
        sonuc.durma_nedeni = "Geçersiz başlangıç: üç nokta birbirinden farklı olmalı."
        return sonuc

    degerler = []
    for x in (x0, x1, x2):
        y, hata = hesapla(x)
        if hata:
            sonuc.durma_nedeni = "Hesaplanamadı: " + hata
            sonuc.fonksiyon_degerlendirme = f.sayac
            return sonuc
        degerler.append(y)
    f0, f1, f2 = degerler

    karmasiga_gecti = False
    for n in range(1, max_iter + 1):
        h1, h2 = x1 - x0, x2 - x1
        d1, d2 = (f1 - f0) / h1, (f2 - f1) / h2
        a = (d2 - d1) / (h2 + h1)
        b = a * h2 + d2
        c = f2
        diskriminant = b * b - 4 * a * c

        if isinstance(diskriminant, complex) or diskriminant < 0:
            if not karmasik_izin:
                sonuc.deger = x2
                sonuc.durma_nedeni = (f"{n}. iterasyonda b² - 4ac = {diskriminant:.4g} < 0: parabol x eksenini "
                                      "kesmiyor; gerçel sayılarla devam edilemez.")
                sonuc.uyarilar.append("Karmaşık kök olabilir; karmasik_izin=True ile tekrar deneyin.")
                break
            karmasiga_gecti = karmasiga_gecti or not isinstance(diskriminant, complex)
            kok = cmath.sqrt(diskriminant)
        else:
            kok = diskriminant ** 0.5

        payda = b + kok if abs(b + kok) >= abs(b - kok) else b - kok
        if payda == 0:
            sonuc.deger = x2
            sonuc.durma_nedeni = f"{n}. iterasyonda parabolün paydası sıfır (sıfıra bölme)."
            break

        dx = -2 * c / payda
        x3 = x2 + dx
        f3, hata = hesapla(x3)
        if hata:
            sonuc.deger = x2
            sonuc.durma_nedeni = f"{n}. iterasyonda hesaplanamadı: " + hata
            if "math domain" in hata or "complex" in hata.lower():
                sonuc.uyarilar.append("Yöntem karmaşık sayılara geçti ama fonksiyon karmaşık sayı kabul "
                                      "etmiyor; karmasik_fonksiyona_cevir ile üretilmiş fonksiyon verin.")
            break

        adim = abs(dx)
        sonuc.iterasyonlar.append({
            "n": n, "x0": x0, "x1": x1, "x2": x2, "a": a, "b": b, "c": c,
            "x3": x3, "f(x3)": f3, "|x3-x2|": adim,
        })

        if f3 == 0:
            sonuc.yakinsadi, sonuc.durma_nedeni = True, f"{n}. iterasyonda f(x) = 0 (tam kök)."
        elif olcut == "x" and adim < tol:
            sonuc.yakinsadi = True
            sonuc.durma_nedeni = f"{n}. iterasyonda |x3 - x2| = {adim:.3e} < tol = {tol:g}."
        elif olcut == "f" and abs(f3) < tol:
            sonuc.yakinsadi = True
            sonuc.durma_nedeni = f"{n}. iterasyonda |f(x3)| = {abs(f3):.3e} < tol = {tol:g}."

        if sonuc.yakinsadi:
            sonuc.deger = x3
            break
        x0, x1, x2, f0, f1, f2 = x1, x2, x3, f1, f2, f3
    else:
        sonuc.deger = x2
        sonuc.durma_nedeni = (f"Azami iterasyon sayısına ({max_iter}) ulaşıldı; tolerans sağlanamadı.")

    # Sanal kısmı ihmal edilebilecek kadar küçükse sonucu gerçel sayıya çevir
    if isinstance(sonuc.deger, complex):
        if abs(sonuc.deger.imag) <= 1e-12 * max(1.0, abs(sonuc.deger.real)):
            sonuc.deger = sonuc.deger.real
        else:
            sonuc.uyarilar.append(f"Bulunan kök karmaşık sayı: {sonuc.deger:.10g}. Gerçel kök değildir.")
    if karmasiga_gecti:
        sonuc.uyarilar.append("İterasyon sırasında b² - 4ac < 0 oldu; hesap karmaşık sayılarla sürdü.")
    sonuc.fonksiyon_degerlendirme = f.sayac
    return sonuc


def isaret_degisimi_tara(f, alt: float = -10.0, ust: float = 10.0, adim: float = 0.1) -> list:
    """[alt, ust] bölgesini 'adim' aralıklarla tarar; f'nin işaret değiştirdiği küçük aralıkları
    [(a, b), ...] olarak döndürür. Kök tam bir tarama noktasına denk gelirse (x, x) eklenir.
    Kök bulma yöntemlerine başlangıç aralığı sağlar (çift katlı kökler işaret değiştirmez, bulunamaz)."""
    araliklar = []
    n = int(round((ust - alt) / adim))
    x_onceki, y_onceki = None, None
    for i in range(n + 1):
        x = round(alt + i * adim, 12)               # kayan nokta gürültüsünü azalt
        y, _ = _guvenli(f, x)
        if y is None:                               # tanımsız nokta: atla
            x_onceki, y_onceki = None, None
            continue
        if y == 0:
            araliklar.append((x, x))                # tam kök ızgara noktasında
        elif y_onceki not in (None, 0) and _isaret_farkli(y_onceki, y):
            araliklar.append((x_onceki, x))
        x_onceki, y_onceki = x, y
    return araliklar