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


def metni_temizle(metin: str) -> str:
    """Eşittir işaretini, Türkçe ondalık virgülü ve özel karakterleri düzenler."""
    m = str(metin).strip()
    m = m.replace("−", "-").replace("·", "*").replace("×", "*")
    m = re.sub(r"(?<=\d),(?=\d)", ".", m)  # 0,2 -> 0.2

    if m.count("=") == 1:
        sol, sag = (s.strip() for s in m.split("="))
        if BASLIK.match(sol):          # "f(x) = ifade"   -> ifade
            m = sag
        elif sag in ("0", "0.0"):      # "ifade = 0"      -> ifade
            m = sol
        else:                          # "sol = sag"      -> sol - sag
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