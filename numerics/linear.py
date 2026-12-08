"""Doğrusal sistemler (Ax = b) için yinelemeli yöntemler: Jacobi, Gauss-Seidel, SOR.

NumPy yalnızca temel işlemler (dizi, çarpım, mutlak değer) ve yakınsama KONTROLÜ (özdeğer) için
kullanılır; güncelleme adımlarını kendimiz yazıyoruz.
"""
import numpy as np

from .core import Sonuc

IRAKSAMA_SINIRI = 1e12


def _hazirla(A, b, x0):
    """Girdileri kontrol edip NumPy dizilerine çevirir. Sorun varsa (None, ..., hata mesajı) döner."""
    A = np.array(A, dtype=float)
    b = np.array(b, dtype=float).reshape(-1)
    if A.ndim != 2 or A.shape[0] != A.shape[1]:
        return None, None, None, f"A kare matris olmalı; boyutu {A.shape}."
    n = A.shape[0]
    if b.shape[0] != n:
        return None, None, None, f"b'nin uzunluğu ({b.shape[0]}) A'nın satır sayısına ({n}) eşit olmalı."
    x = np.zeros(n) if x0 is None else np.array(x0, dtype=float).reshape(-1)
    if x.shape[0] != n:
        return None, None, None, f"x0'ın uzunluğu ({x.shape[0]}) {n} olmalı."
    sifir = [i + 1 for i in range(n) if A[i, i] == 0]
    if sifir:
        return None, None, None, (f"Köşegende sıfır var (satır {sifir}): a_ii = 0 olduğu için bu satır "
                                  "kendi değişkenine bölünemez. Satırların yerini değiştirmeyi deneyin.")
    return A, b, x, ""


def kosegen_baskin_mi(A) -> tuple[bool, list]:
    """Her satırda |a_ii| > Σ_{j≠i} |a_ij| mi? (kesin satır köşegen baskınlığı) -> (sonuç, sağlamayan satırlar)"""
    A = np.abs(np.array(A, dtype=float))
    saglamayan = [i + 1 for i in range(A.shape[0]) if A[i, i] <= A[i].sum() - A[i, i]]
    return len(saglamayan) == 0, saglamayan


def iterasyon_matrisi_spektral_yaricap(A, yontem: str, omega: float = 1.0) -> float:
    """Yinelemeli yöntemin iterasyon matrisi T'nin spektral yarıçapı ρ(T). ρ < 1 <=> yakınsama.
    (Yalnızca KONTROL amaçlı; çözümde kullanılmaz.)"""
    A = np.array(A, dtype=float)
    D = np.diag(np.diag(A))
    L = np.tril(A, -1)
    U = np.triu(A, 1)
    if yontem == "jacobi":
        T = -np.linalg.inv(D) @ (L + U)
    elif yontem == "gauss_seidel":
        T = -np.linalg.inv(D + L) @ U
    else:  # sor
        T = np.linalg.inv(D + omega * L) @ ((1 - omega) * D - omega * U)
    return float(max(abs(np.linalg.eigvals(T))))


def _yinele(A, b, x0, tol, max_iter, yontem, omega=1.0, adlar=None) -> Sonuc:
    A, b, x, hata = _hazirla(A, b, x0)
    sonuc = Sonuc(yontem=yontem, parametreler={"tol": tol, "max_iter": max_iter})
    if yontem == "sor":
        sonuc.parametreler["omega"] = omega
    if hata:
        sonuc.durma_nedeni = "Uygulanamaz: " + hata
        return sonuc
    n = A.shape[0]
    adlar = adlar or [f"x{i + 1}" for i in range(n)]
    sonuc.parametreler["x0"] = x.tolist()

    baskin, saglamayan = kosegen_baskin_mi(A)
    sonuc.parametreler["kosegen_baskin"] = baskin
    rho = iterasyon_matrisi_spektral_yaricap(A, yontem, omega)
    sonuc.parametreler["spektral_yaricap"] = rho
    if not baskin:
        sonuc.uyarilar.append(f"A kesin köşegen baskın değil (satır {saglamayan}); yakınsama garanti değil.")
    if rho >= 1:
        sonuc.uyarilar.append(f"İterasyon matrisinin spektral yarıçapı ρ = {rho:.4g} ≥ 1: yöntem yakınsamaz.")

    for k in range(1, max_iter + 1):
        x_eski = x.copy()
        if yontem == "jacobi":
            # Tüm bileşenler ÖNCEKİ turun değerleriyle hesaplanır
            x_yeni = np.empty(n)
            for i in range(n):
                toplam = A[i] @ x_eski - A[i, i] * x_eski[i]          # Σ_{j≠i} a_ij x_j
                x_yeni[i] = (b[i] - toplam) / A[i, i]
            x = x_yeni
        else:
            # Gauss-Seidel / SOR: bileşenler sırayla güncellenir, YENİ değerler hemen kullanılır
            for i in range(n):
                toplam = A[i] @ x - A[i, i] * x[i]
                gs = (b[i] - toplam) / A[i, i]
                x[i] = gs if yontem == "gauss_seidel" else (1 - omega) * x[i] + omega * gs

        adim = float(np.max(np.abs(x - x_eski)))
        artik = float(np.max(np.abs(A @ x - b)))
        satir = {"k": k}
        satir.update({ad: float(v) for ad, v in zip(adlar, x)})
        satir.update({"||Δx||∞": adim, "||Ax-b||∞": artik})
        sonuc.iterasyonlar.append(satir)

        if not np.all(np.isfinite(x)) or np.max(np.abs(x)) > IRAKSAMA_SINIRI:
            sonuc.deger = x.tolist()
            sonuc.durma_nedeni = f"{k}. iterasyonda değerler çok büyüdü: yöntem ıraksıyor."
            break
        if adim < tol:
            sonuc.deger, sonuc.yakinsadi = x.tolist(), True
            sonuc.durma_nedeni = f"{k}. iterasyonda ||x_(k) - x_(k-1)||∞ = {adim:.3e} < tol = {tol:g}."
            break
    else:
        sonuc.deger = x.tolist()
        sonuc.durma_nedeni = f"Azami iterasyon sayısına ({max_iter}) ulaşıldı; tolerans sağlanamadı."

    sonuc.parametreler["son_artik"] = float(np.max(np.abs(A @ np.array(sonuc.deger) - b)))
    return sonuc


def jacobi(A, b, x0=None, tol: float = 1e-4, max_iter: int = 100, adlar=None) -> Sonuc:
    """Jacobi: x_i^(k) = ( b_i - Σ_{j≠i} a_ij x_j^(k-1) ) / a_ii"""
    return _yinele(A, b, x0, tol, max_iter, "jacobi", adlar=adlar)


def gauss_seidel(A, b, x0=None, tol: float = 1e-4, max_iter: int = 100, adlar=None) -> Sonuc:
    """Gauss-Seidel: x_i^(k) = ( b_i - Σ_{j<i} a_ij x_j^(k) - Σ_{j>i} a_ij x_j^(k-1) ) / a_ii"""
    return _yinele(A, b, x0, tol, max_iter, "gauss_seidel", adlar=adlar)


def sor(A, b, omega: float, x0=None, tol: float = 1e-4, max_iter: int = 100, adlar=None) -> Sonuc:
    """SOR: x_i^(k) = (1 - ω) x_i^(k-1) + ω · [Gauss-Seidel değeri];  0 < ω < 2 olmalı (ω = 1 -> Gauss-Seidel)."""
    if not 0 < omega < 2:
        s = Sonuc(yontem="sor", parametreler={"omega": omega, "tol": tol, "max_iter": max_iter})
        s.durma_nedeni = f"Uygulanamaz: ω = {omega} için SOR yakınsamaz; 0 < ω < 2 olmalı."
        return s
    return _yinele(A, b, x0, tol, max_iter, "sor", omega=omega, adlar=adlar)