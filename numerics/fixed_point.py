"""Sabit nokta iterasyonu: x = g(x) (tek değişken) ve X = G(X) (doğrusal olmayan sistem)."""
import math

from .core import SayacliFonksiyon, Sonuc
from .roots import _guvenli

IRAKSAMA_SINIRI = 1e12   # |x| bunu aşarsa iterasyon ıraksıyor kabul edilir


def sabit_nokta(g, x0: float, tol: float = 1e-4, max_iter: int = 100, dg=None) -> Sonuc:
    """x_{n+1} = g(x_n) iterasyonu. |x_{n+1} - x_n| < tol olunca durur.

    dg: (isteğe bağlı) g'nin türevi. Verilirse başlangıçta ve sonda |g'(x)| < 1 koşulu kontrol edilir.
    Tabloda 'oran' sütunu |Δx_n| / |Δx_(n-1)|'dir: yakınsamada bu oran |g'(x*)|'a yaklaşır.
    """
    g = SayacliFonksiyon(g)
    sonuc = Sonuc(yontem="sabit_nokta", parametreler={"x0": x0, "tol": tol, "max_iter": max_iter})

    if dg is not None:
        d0, _ = _guvenli(dg, x0)
        if d0 is not None:
            sonuc.parametreler["|g'(x0)|"] = abs(d0)
            if abs(d0) >= 1:
                sonuc.uyarilar.append(f"Başlangıçta |g'(x0)| = {abs(d0):.4g} ≥ 1: bu düzenleme "
                                      "yakınsamayabilir (yakınsama için kök çevresinde |g'(x)| < 1 gerekir).")

    x, onceki_adim = x0, None
    for n in range(1, max_iter + 1):
        x_yeni, hata = _guvenli(g, x)
        if hata:
            sonuc.deger = x
            sonuc.durma_nedeni = f"{n}. iterasyonda g(x) hesaplanamadı: " + hata
            break
        adim = abs(x_yeni - x)
        oran = adim / onceki_adim if onceki_adim else float("nan")
        sonuc.iterasyonlar.append({"n": n, "x_n": x, "x_(n+1)=g(x_n)": x_yeni,
                                   "|x_(n+1)-x_n|": adim, "oran": oran})

        if abs(x_yeni) > IRAKSAMA_SINIRI:
            sonuc.deger = x_yeni
            sonuc.durma_nedeni = f"{n}. iterasyonda |x| = {abs(x_yeni):.3g}: iterasyon ıraksıyor."
            break
        if adim < tol:
            sonuc.deger, sonuc.yakinsadi = x_yeni, True
            sonuc.durma_nedeni = f"{n}. iterasyonda |x_(n+1) - x_n| = {adim:.3e} < tol = {tol:g}."
            break
        x, onceki_adim = x_yeni, adim
    else:
        sonuc.deger = x
        sonuc.durma_nedeni = f"Azami iterasyon sayısına ({max_iter}) ulaşıldı; tolerans sağlanamadı."

    # Iraksama belirtisi: son adımlar büyüyorsa
    adimlar = [s["|x_(n+1)-x_n|"] for s in sonuc.iterasyonlar[-4:]]
    if not sonuc.yakinsadi and len(adimlar) >= 3 and all(b > a for a, b in zip(adimlar, adimlar[1:])):
        sonuc.uyarilar.append("Ardışık adımlar büyüyor: bu düzenleme ıraksıyor; |g'(x)| < 1 olan başka "
                              "bir x = g(x) düzenlemesi deneyin.")
    if dg is not None and sonuc.yakinsadi:
        d, _ = _guvenli(dg, sonuc.deger)
        if d is not None:
            sonuc.parametreler["|g'(x*)|"] = abs(d)
    sonuc.fonksiyon_degerlendirme = g.sayac
    return sonuc


def sabit_nokta_sistem(G, x0: list, tol: float = 1e-4, max_iter: int = 100, jak_norm=None,
                       adlar: list | None = None) -> Sonuc:
    """X_{n+1} = G(X_n) iterasyonu (doğrusal olmayan sistemler). ||X_{n+1} - X_n||∞ < tol olunca durur.

    jak_norm: (isteğe bağlı) X -> ||J_G(X)||∞ fonksiyonu; verilirse yakınsama koşulu (< 1) kontrol edilir.
    """
    G = SayacliFonksiyon(G)
    k = len(x0)
    adlar = adlar or [f"x{i + 1}" for i in range(k)]
    sonuc = Sonuc(yontem="sabit_nokta_sistem",
                  parametreler={"x0": list(x0), "tol": tol, "max_iter": max_iter, "degiskenler": adlar})

    if jak_norm is not None:
        try:
            j0 = jak_norm(x0)
            sonuc.parametreler["||J(x0)||∞"] = j0
            if j0 >= 1:
                sonuc.uyarilar.append(f"Başlangıçta ||J_G(X0)||∞ = {j0:.4g} ≥ 1: yakınsama garanti değil.")
        except (ValueError, ZeroDivisionError, OverflowError):
            pass

    X = [float(v) for v in x0]
    for n in range(1, max_iter + 1):
        try:
            X_yeni = [float(v) for v in G(X)]
        except (ValueError, ZeroDivisionError, OverflowError) as hata:
            sonuc.deger = X
            sonuc.durma_nedeni = f"{n}. iterasyonda G(X) hesaplanamadı ({hata})."
            break
        if not all(math.isfinite(v) for v in X_yeni):
            sonuc.deger = X
            sonuc.durma_nedeni = f"{n}. iterasyonda G(X) sonlu değil: iterasyon ıraksıyor."
            break
        adim = max(abs(a - b) for a, b in zip(X_yeni, X))
        satir = {"n": n}
        satir.update({f"{ad}_n": v for ad, v in zip(adlar, X)})
        satir.update({f"{ad}_(n+1)": v for ad, v in zip(adlar, X_yeni)})
        satir["||ΔX||∞"] = adim
        sonuc.iterasyonlar.append(satir)

        if max(abs(v) for v in X_yeni) > IRAKSAMA_SINIRI:
            sonuc.deger = X_yeni
            sonuc.durma_nedeni = f"{n}. iterasyonda değerler çok büyüdü: iterasyon ıraksıyor."
            break
        if adim < tol:
            sonuc.deger, sonuc.yakinsadi = X_yeni, True
            sonuc.durma_nedeni = f"{n}. iterasyonda ||X_(n+1) - X_n||∞ = {adim:.3e} < tol = {tol:g}."
            break
        X = X_yeni
    else:
        sonuc.deger = X
        sonuc.durma_nedeni = f"Azami iterasyon sayısına ({max_iter}) ulaşıldı; tolerans sağlanamadı."

    sonuc.fonksiyon_degerlendirme = G.sayac
    return sonuc