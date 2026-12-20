"""Modelden gelen matematiksel ifadeleri güvenli şekilde SymPy ifadesine çevirir.

Örnek: "x^3 - 2x - 5", "f(x) = x^3 - 2x - 5", "x^3 - 2x - 5 = 0" -> x**3 - 2*x - 5
"""
import re

import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

# İfadede geçmesine izin verilen isimler (bunların dışında yalnızca tek harfli değişkenler)
IZINLI = {
    "exp": sp.exp, "log": sp.log, "ln": sp.log, "sqrt": sp.sqrt,
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
    "pi": sp.pi, "e": sp.E,
}

# ^ işaretini üsse çevir, 2x -> 2*x gibi gizli çarpmaları aç
DONUSUMLER = standard_transformations + (implicit_multiplication_application, convert_xor)

# "f(x)" veya "y" gibi bir fonksiyon başlığı
BASLIK = re.compile(r"^\s*[A-Za-z]\w*\s*(\(\s*[A-Za-z]\s*\))?\s*$")


def _tanim_mi(sol: str, sag: str) -> bool:
    """Eşitliğin sol tarafı bir fonksiyon ADI mı (tanım), yoksa denklemin bir parçası mı?

    Tanım:   "f(x) = x^2 - 4",  "y = x^2 - 4"
    Denklem: "x = cos(x)" (sol isim sağda da geçiyor), "x = 2" (sağda değişken yok),
             "cos(x) = x" (cos bir fonksiyon adı değil, matematik fonksiyonu)
    """
    eslesme = BASLIK.match(sol)
    if not eslesme:
        return False
    isim = re.match(r"\s*([A-Za-z]\w*)", sol).group(1)
    if isim in IZINLI:                                        # cos(x), exp(x) ... başlık olamaz
        return False
    if "(" not in sol:                                        # "y = ..." biçimi
        if re.search(rf"\b{re.escape(isim)}\b", sag):        # "x = cos(x)": isim sağda da var
            return False
        if not re.search(r"[A-Za-z]", re.sub(r"\b(?:" + "|".join(IZINLI) + r")\b", "", sag)):
            return False                                      # "x = 2": sağda değişken yok
    return True


def metni_temizle(metin: str) -> str:
    """Eşittir işaretini, Türkçe ondalık virgülü ve özel karakterleri düzenler."""
    m = str(metin).strip()
    # Bazı modeller Unicode karakterleri kaçış dizisi olarak düz metin yazıyor: "\u00b0\pi\u00d7r^3"
    m = re.sub(r"\\u([0-9a-fA-F]{4})", lambda e: chr(int(e.group(1), 16)), m)
    m = m.replace("−", "-").replace("·", "*").replace("×", "*").replace("°", "")
    # LaTeX yazımı (bazı modeller böyle döndürüyor): \pi, \cdot, \times, \sqrt{...}, \frac{a}{b}
    m = re.sub(r"\\frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}", r"((\1)/(\2))", m)
    m = re.sub(r"\\(cdot|times)", "*", m)
    m = re.sub(r"\\(pi|sqrt|sin|cos|tan|exp|ln|log)", r"\1", m)
    m = m.replace("{", "(").replace("}", ")")
    # Modellerin (ve soruların) kullandığı matematik sembolleri: √(x + 2), √x, x², π
    m = re.sub(r"√\s*\(", "sqrt(", m)
    m = re.sub(r"√\s*([A-Za-z0-9.]+)", r"sqrt(\1)", m)
    m = m.replace("²", "^2").replace("³", "^3").replace("π", "pi")
    m = re.sub(r"(?<=\d),(?=\d)", ".", m)  # 0,2 -> 0.2
    m = re.sub(r"(?<![A-Za-z_])e\s*\(", "exp(", m)      # e(-x^2) -> exp(-x^2)  (modeller böyle yazabiliyor)

    if m.count("=") == 1:
        sol, sag = (s.strip() for s in m.split("="))
        if _tanim_mi(sol, sag):        # "f(x) = ifade" veya "y = x^2 - 4"  -> yalnızca ifade
            m = sag
        elif sag in ("0", "0.0"):      # "ifade = 0"      -> ifade
            m = sol
        else:                          # "sol = sag"      -> sol - sag   (ör. "x = cos(x)", "x = 2")
            m = f"({sol}) - ({sag})"
    elif m.count("=") > 1:
        raise ValueError(f"Birden fazla '=' var: {metin!r}")
    return m


def ifadeyi_coz(metin: str) -> sp.Expr:
    """Metni SymPy ifadesine çevirir. Güvensiz içerikte ValueError verir."""
    m = metni_temizle(metin)

    # 1) Yalnızca matematiksel karakterlere izin ver
    if not re.fullmatch(r"[A-Za-z0-9_+\-*/^().\s]*", m):
        raise ValueError(f"İzin verilmeyen karakter: {metin!r}")

    # 2) Her isim ya izinli bir fonksiyon/sabit ya da tek harfli bir değişken olmalı
    for ad in re.findall(r"[A-Za-z_]\w*", m):
        if ad not in IZINLI and not re.fullmatch(r"[A-Za-z]", ad):
            raise ValueError(f"İzin verilmeyen isim '{ad}': {metin!r}")

    try:
        return parse_expr(m, local_dict=dict(IZINLI), transformations=DONUSUMLER)
    except Exception as hata:  # SymPy farklı türde hatalar fırlatabilir
        raise ValueError(f"İfade çözümlenemedi: {metin!r} ({hata})") from hata


def degiskenleri_bul(ifade: sp.Expr) -> list[str]:
    """İfadedeki serbest değişkenlerin adlarını döndürür (ör. ['x'])."""
    return sorted(str(s) for s in ifade.free_symbols)


def fonksiyona_cevir(ifade: sp.Expr, degisken: str):
    """SymPy ifadesini hızlı çalışan sıradan bir Python fonksiyonuna çevirir."""
    return sp.lambdify(sp.Symbol(degisken), ifade, modules="math")


def esdeger_mi(metin1: str, metin2: str) -> bool:
    """İki ifade matematiksel olarak aynı mı? (farkları sıfıra sadeleşiyor mu)"""
    return sp.simplify(ifadeyi_coz(metin1) - ifadeyi_coz(metin2)) == 0


def turev_al(ifade: sp.Expr, degisken: str) -> sp.Expr:
    """İfadenin verilen değişkene göre türevini sembolik olarak alır (ör. x**3 - 2*x - 5 -> 3*x**2 - 2)."""
    return sp.diff(ifade, sp.Symbol(degisken))


def karmasik_fonksiyona_cevir(ifade: sp.Expr, degisken: str):
    """fonksiyona_cevir'in karmaşık sayıları da kabul eden hali (Müller yöntemi için)."""
    return sp.lambdify(sp.Symbol(degisken), ifade, modules="cmath")


def sabit_nokta_ifadesi(metin: str, degisken: str = "x") -> sp.Expr:
    """'x = g(x)' (ya da 'g(x) = x') biçimindeki metinden g(x) ifadesini çıkarır."""
    m = str(metin).replace("−", "-")
    m = re.sub(r"(?<=\d),(?=\d)", ".", m)
    if m.count("=") != 1:
        raise ValueError(f"Sabit nokta için 'x = g(x)' biçiminde tek bir eşitlik gerekli: {metin!r}")
    sol, sag = (s.strip() for s in m.split("="))
    if sol == degisken or re.fullmatch(rf"[A-Za-z]\w*\s*\(\s*{degisken}\s*\)", sol) and \
            re.match(r"[A-Za-z]\w*", sol).group(0) not in IZINLI:      # "x = ..." veya "g(x) = ..."
        return ifadeyi_coz(sag)
    if sag == degisken:                                                 # "... = x"
        return ifadeyi_coz(sol)
    raise ValueError(f"Eşitliğin bir tarafı yalnızca '{degisken}' olmalı (x = g(x)): {metin!r}")


def cok_degiskenli_fonksiyon(ifadeler: list, degiskenler: list):
    """[g1, g2, ...] ifadelerini, vektör alıp vektör döndüren tek bir Python fonksiyonuna çevirir:
    G([x, y]) -> [g1(x, y), g2(x, y)]   (doğrusal olmayan sistemler için)."""
    semboller = [sp.Symbol(d) for d in degiskenler]
    g = sp.lambdify(semboller, list(ifadeler), modules="math")
    return lambda v: list(g(*v))


def jakobiyen_sonsuz_normu(ifadeler: list, degiskenler: list):
    """G'nin Jacobian matrisinin sonsuz normunu (en büyük satır toplamı) hesaplayan fonksiyon döndürür.
    Sabit nokta iterasyonunun yakınsama koşulu: bu norm kökün çevresinde < 1 olmalı."""
    semboller = [sp.Symbol(d) for d in degiskenler]
    J = sp.Matrix(list(ifadeler)).jacobian(semboller)
    satirlar = [sp.lambdify(semboller, sum(sp.Abs(J[i, j]) for j in range(J.cols)), modules="math")
                for i in range(J.rows)]
    return lambda v: max(f(*v) for f in satirlar)
