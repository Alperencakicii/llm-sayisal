"""Soru metninde AÇIKÇA yazılı değerleri kod ile okuma.

İlke: model soruyu anlar ve formu doldurur; ama soruda açıkça yazan bir değeri (n = 8, h = 0,1, x0 = 1,
denklemler, ölçüm tablosu) model yanlış aktarırsa kod metinden okuduğuyla düzeltir. Metinden doğrudan
okunan değer uydurma olamaz. Her düzeltme PDF'te sarı kontrol satırıyla gösterilir.

Pilot deneyde görülen örnekler: 'n = 8' yerine [0, 1, 2, 3, 4]; 'h = 0,1' yerine []; 'x0 = 1' yerine
-0,54; 4×4 sistemde yanlış katsayılar; 'x = (x^2 + y^2 + 8)/10' yerine özgün denklemler; tablo
sorusunda fonksiyon olarak 'x'.
"""
import re

import sympy as sp

SAYI = r"[-+−]?\d+(?:[.,]\d+)?"
# Şık etiketi '(a)': önünde harf/kapanış parantezi OLMAMALI; yoksa 'cos(x)' içindeki '(x)' etiket sanılır
# (görülmemiş set 2, H4: denklem 'cos(x)'ten bölündü, yalnızca '− x^2 = 0' okundu → sessiz yanlış)
SIK_ETIKETI = r"(?<![\w)])\([a-h]\)"
# Yazıyla sayılar ('dört alt aralık'): kaynak kontrolü ve n okuma için
SAYI_KELIMELERI = {"iki": 2, "üç": 3, "dört": 4, "beş": 5, "altı": 6, "yedi": 7, "sekiz": 8, "dokuz": 9, "on": 10,
                   "on iki": 12, "on altı": 16, "yirmi": 20, "otuz iki": 32}
_KELIME = r"(?:on\s+iki|on\s+altı|otuz\s+iki|iki|üç|dört|beş|altı|yedi|sekiz|dokuz|on|yirmi)"


def kelime_sayisi(metin: str):
    return SAYI_KELIMELERI.get(re.sub(r"\s+", " ", metin.strip().lower()))


def yaziyla_sayilar(soru: str) -> set:
    """Soruda yazıyla geçen sayılar ('dört alt aralıklı' → 4)."""
    return {SAYI_KELIMELERI[re.sub(r"\s+", " ", m.lower())]
            for m in re.findall(r"(?<![\w])" + _KELIME + r"(?![\w])", soru, re.I)}


def sayi(metin: str) -> float:
    return float(metin.replace("−", "-").replace(",", ".").replace(" ", ""))


def _hepsi(kalip: str, soru: str) -> list:
    return [sayi(m) for m in re.findall(kalip, soru)]


def h_degerleri(soru: str) -> list:
    """'h = 0,1', 'h = 0.01' ... (sıra korunur, tekrarlar atılır)."""
    gorulen = []
    for v in _hepsi(r"\bh\s*=\s*(" + SAYI + r")", soru):
        if v > 0 and v not in gorulen:
            gorulen.append(v)
    return gorulen


def n_degerleri(soru: str) -> list:
    """'n = 8', '6 eşit parçaya bölerek', '8 alt aralık' (sıra korunur)."""
    gorulen = []
    sayi_ya_da_kelime = r"(\d+|" + _KELIME + r")"
    kalip = (r"\bn\s*=\s*(\d+)\b|(?<![\w])" + sayi_ya_da_kelime + r"\s+eşit\s+(?:parça|alt\s*aralı|aralı)|(?<![\w])"
             + sayi_ya_da_kelime + r"\s+alt\s*aralı")
    for v in [(kelime_sayisi(g) or sayi(g)) for g in (next(g for g in m if g) for m in re.findall(kalip, soru, re.I))]:
        if v >= 1 and int(v) not in gorulen:
            gorulen.append(int(v))
    return gorulen


def baslangic_degerleri(soru: str) -> list:
    """'x0 = 1', 'x₀ = 2,5', '(x0, y0) = (0, 0)'. Bulunamazsa []."""
    m = re.search(r"\(\s*[a-z]\s*[0₀]\s*(?:,\s*[a-z]\s*[0₀]\s*)+\)\s*=\s*\(([^)]*)\)", soru)
    if m:
        return [sayi(v) for v in re.findall(SAYI, m.group(1))]
    return _hepsi(r"\b[a-z]\s*[0₀]\s*=\s*(" + SAYI + r")", soru)[:1]


# ------------------------------------------------------------------ doğrusal sistem
_TERIM = r"\d*(?:[.,]\d+)?\s*[·*]?\s*[A-Za-z]\d?"        # '8a', '6·I1', '-x2
_DOGRUSAL = re.compile(r"([-+−]?\s*" + _TERIM + r"(?:\s*[-+−]\s*" + _TERIM + r")+)\s*=\s*(" + SAYI + r")")


def dogrusal_sistem_oku(soru: str):
    """Metindeki 'a1 x1 + a2 x2 + ... = b' denklemlerinden (A, b, değişken adları). Kare bir sistem
    çıkmazsa None."""
    satirlar = []
    for sol, sag in _DOGRUSAL.findall(soru):
        ifade = re.sub(r"(\d)\s*[·*]?\s*([A-Za-z])", r"\1*\2", sol.replace("−", "-").replace(",", ".")).replace("·", "*")
        adlar_burada = set(re.findall(r"[A-Za-z]\d?", ifade))
        try:   # adlar açıkça sembol yapılır: 'I1' gibi adlar SymPy'nin özel adlarıyla (I = sanal birim) karışmasın
            e = sp.sympify(ifade, locals={a: sp.Symbol(a) for a in adlar_burada})
        except (sp.SympifyError, SyntaxError, TypeError):
            return None
        if not e.free_symbols or not e.is_polynomial(*e.free_symbols) or sp.Poly(e, *e.free_symbols).total_degree() != 1:
            return None
        satirlar.append((e, sayi(sag)))
    if len(satirlar) < 2:
        return None
    adlar = sorted({str(s) for e, _ in satirlar for s in e.free_symbols},
                   key=lambda a: (re.sub(r"\d", "", a), int(re.sub(r"\D", "", a) or 0)))
    if len(adlar) != len(satirlar):
        return None
    semboller = [sp.Symbol(a) for a in adlar]
    A = [[float(e.coeff(s)) for s in semboller] for e, _ in satirlar]
    return A, [b for _, b in satirlar], adlar


# ------------------------------------------------------------------ ifade sınırı
def en_uzun_ifade(metin: str, en_fazla_kelime: int = 14, uygun=None):
    """Metnin başından, ayrıştırılabilen EN UZUN matematiksel ifadeyi (metin, sympy) döndürür; yoksa None.
    İfadenin nerede bittiğini bir 'durma kelimesi' listesiyle değil, ayrıştırılabilirlikle bulur: 'x = 0,5·cos(y)
    ve y = …' metninde 've' bir ifade parçası olamayacağı için ifade orada biter (G9 hatası: durma listesinde
    'sistemini' yoktu ve okuma bozuldu)."""
    from numerics.expr import ifadeyi_coz
    kelimeler = metin.strip().split()
    en_iyi = None
    for k in range(1, min(len(kelimeler), en_fazla_kelime) + 1):
        aday = " ".join(kelimeler[:k]).rstrip(",;:.")
        if not aday or "=" in aday:
            break
        try:
            ifade = ifadeyi_coz(aday)
        except (ValueError, TypeError):
            continue
        if uygun is None or uygun(ifade):          # ör. '3t^2 + 2t (m/s)': birim parçası değişken sayılmasın
            en_iyi = (aday, ifade)
    return en_iyi


# ------------------------------------------------------------------ sabit nokta
def sabit_nokta_denklemleri(soru: str) -> list:
    """Metindeki iterasyon fonksiyonları: 'x = g(x)' yazımı ve 'g(x) = 2·sin(x)' yazımı.
    Sağ tarafta yalnızca denklemlerin sol tarafındaki değişkenler bulunabilir (ör. 'x = 2' kökü ya da
    'x = g(x) biçiminde' gibi açıklamalar atılır)."""
    adaylar = []
    for m in re.finditer(r"(?<![\w(])([a-z])\s*=\s*", soru):
        adaylar.append((m.group(1), soru[m.end():]))
    for m in re.finditer(r"(?<![\w])g\s*\(\s*([a-z])\s*\)\s*=\s*", soru):
        adaylar.append((m.group(1), soru[m.end():]))
    bulunan = {}
    for ad, kalan in adaylar:
        e = en_uzun_ifade(kalan)
        if e and e[1].free_symbols and ad not in bulunan:
            bulunan[ad] = (e[0], e[1])
    adlar = set(bulunan)
    return [f"{ad} = {metin}" for ad, (metin, ifade) in bulunan.items()
            if {str(v) for v in ifade.free_symbols} <= adlar]


def sistem_tam_mi(denklemler: list) -> bool:
    """Her değişkenin bir denklemi var mı? ('x = 0,5·cos(y)' tek başına eksiktir: y'nin denklemi yok.)"""
    from numerics.expr import ifadeyi_coz
    adlar, kullanilan = set(), set()
    for d in denklemler:
        sol, sag = d.split("=", 1)
        adlar.add(sol.strip())
        try:
            kullanilan |= {str(v) for v in ifadeyi_coz(sag).free_symbols}
        except (ValueError, TypeError):
            return False
    return bool(adlar) and kullanilan <= adlar


# ------------------------------------------------------------------ fonksiyon ve denklem
def fonksiyon_tanimi(soru: str):
    """'f(x) = x·ln(x) fonksiyonunun', 'K(q) = −q^3 + … (bin TL)' → (değişken, ifade metni). Yoksa/çoksa None."""
    bulunan = []
    for m in re.finditer(r"(?<![\w])([A-Za-z])\s*\(\s*([a-z])\s*\)\s*=\s*", soru):
        var = m.group(2)
        e = en_uzun_ifade(soru[m.end():], uygun=lambda f, v=var: {str(s) for s in f.free_symbols} == {v})
        if e:
            bulunan.append((m.group(2), e[0]))
    farkli = {b[1] for b in bulunan}
    return bulunan[0] if len(farkli) == 1 else None


def denklem_oku(soru: str):
    """'e^(-x) = x denkleminin', 'x^3 - 2x - 5 = 0 denklemi' → denklem metni (tek değişkenli). Yoksa None."""
    from numerics.expr import degiskenleri_bul, ifadeyi_coz
    for m in re.finditer(r"\s+denklem", soru, re.I):
        once = re.split(r"[.;:]\s|" + SIK_ETIKETI, soru[:m.start()])[-1]
        kelimeler = once.split()
        for i in range(len(kelimeler)):
            aday = " ".join(kelimeler[i:]).strip(",;: ")
            if aday.count("=") != 1 or re.match(r"[A-Za-z]\s*\(\s*[a-z]\s*\)\s*=", aday):   # 'f(x) = …' tanımdır
                continue
            try:
                if len(degiskenleri_bul(ifadeyi_coz(aday))) == 1:
                    return aday
            except (ValueError, TypeError):
                continue
    return None


# ------------------------------------------------------------------ ölçüm tablosu
def _liste(parca: str) -> list:
    parca = parca.strip().rstrip(".;, ")
    ayrac = ";" if ";" in parca else ","
    return [sayi(v) for v in parca.split(ayrac) if v.strip()]


_HARF = "A-Za-zÇĞİÖŞÜçğıöşü"
# 't (s) = 0, 1, 2' ve 'Zaman (dk): 0, 2, 4' biçimleri
_TABLO = (r"(?<![" + _HARF + r"])([" + _HARF + r"]+)\s*(?:\([^)]*\))?\s*[=:]\s*((?:" + SAYI + r"\s*[,;]\s*){2,}"
          + SAYI + r")")


_LISTE = SAYI + r"(?:\s*[,;]\s*" + SAYI + r")+(?:\s*,?\s+ve\s+" + SAYI + r")?"
# 't = 0, 1, 2, 3, 4 saniyelerindeki konumları sırasıyla 0; 4,5; 16; 33,5 ve 56'
_SIRASIYLA = (r"(?<![" + _HARF + r"])([" + _HARF + r"]+)\s*=\s*(" + _LISTE + r")[^.]*?([" + _HARF + r"]+)\s+sırasıyla\s+("
              + _LISTE + r")")


def _tablo_alanlari(soru: str) -> list:
    return [m.span() for m in re.finditer(_TABLO, soru)] + [m.span() for m in re.finditer(_SIRASIYLA, soru, re.I)]


def tablo_disi(soru: str) -> str:
    """Tablo satırları çıkarılmış metin."""
    for a, b in sorted(_tablo_alanlari(soru), reverse=True):
        soru = soru[:a] + " " + soru[b:]
    return soru


def tablo_oku(soru: str):
    """'t (s) = 0, 1, 2, 3, 4; x (m) = 0; 2,5; 12; 31,5; 64' → (('t', [...]), ('x', [...])). Yoksa None.
    'sırasıyla' yazımı da okunur: 't = 0, 1, 2, 3, 4 s için konumlar sırasıyla 0; 4,5; 16; 33,5 ve 56'."""
    for m in re.finditer(_SIRASIYLA, soru, re.I):
        l1, l2 = (_liste(re.sub(r",?\s+ve\s+", ";" if ";" in g else ",", g)) for g in (m.group(2), m.group(4)))
        if len(l1) == len(l2) >= 3:
            return (m.group(1), l1), (m.group(3), l2)
    bulunan = re.findall(_TABLO, soru)
    listeler = [(ad, _liste(p)) for ad, p in bulunan]
    for i in range(len(listeler) - 1):
        (a1, l1), (a2, l2) = listeler[i], listeler[i + 1]
        if len(l1) == len(l2) >= 3 and a1 != a2:
            return (a1, l1), (a2, l2)
    return None


def baslangic_sozlugu(soru: str) -> dict:
    """'x0 = 1, y0 = 2' → {'x': 1, 'y': 2};  '(x0, y0) = (0, 0)' → {'x': 0, 'y': 0}."""
    m = re.search(r"\(\s*([a-z]\s*[0₀](?:\s*,\s*[a-z]\s*[0₀])+)\s*\)\s*=\s*\(([^)]*)\)", soru)
    if m:
        adlar = re.findall(r"([a-z])\s*[0₀]", m.group(1))
        degerler = [sayi(v) for v in re.findall(SAYI, m.group(2))]
        if len(adlar) == len(degerler):
            return dict(zip(adlar, degerler))
    m = re.search(r"\(\s*([a-z](?:\s*,\s*[a-z])+)\s*\)\s*=\s*\(([^)]*)\)", soru)
    if m and re.search(r"başla", soru[max(0, m.start() - 40):m.end() + 40], re.I):    # '(u, v) = (0, 0) başlangıcıyla'
        adlar = re.findall(r"[a-z]", m.group(1))
        degerler = [sayi(v) for v in re.findall(SAYI, m.group(2))]
        if len(adlar) == len(degerler):
            return dict(zip(adlar, degerler))
    sozluk = {}
    for ad, v in re.findall(r"\b([a-z])\s*[0₀]\s*=\s*(" + SAYI + r")", soru):
        sozluk.setdefault(ad, sayi(v))
    return sozluk


def pi_yasla(v, soru: str):
    """Soruda π geçiyorsa, kπ veya π/k'ye 1e-3'ten yakın değeri tam değerine çeker (3.14159 → π)."""
    import math
    if v is None or not re.search(r"π|\bpi\b", soru, re.I):
        return v
    for aday in [math.pi * k for k in range(1, 9)] + [math.pi / k for k in (2, 3, 4, 6)]:
        if abs(abs(v) - aday) < 1e-3 and abs(v) != aday:
            return math.copysign(aday, v)
    return v


def fark_turu_oku(soru: str):
    """Metinde tek bir fark türü geçiyorsa onu döndürür ('merkezi', 'ileri', 'geri'); yoksa/çoksa None."""
    turler = {t for t, k in (("merkezi", r"merkez\w*"), ("ileri", r"ileri"), ("geri", r"geri"))
              if re.search(r"\b" + k + r"\s+fark", soru, re.I)}
    return turler.pop() if len(turler) == 1 else None


def tablo_noktasi(soru: str, ad: str):
    """Tablo sorusunda türevi istenen nokta: tablo satırı dışındaki tek 'ad = sayı' yazımı. Yoksa None."""
    temiz = tablo_disi(soru)
    adaylar = {sayi(v) for v in re.findall(r"\b" + re.escape(ad) + r"\s*=\s*(" + SAYI + r")", temiz)}
    if len(adaylar) == 1:
        return adaylar.pop()
    # '4. dakikadaki', '8 s anındaki' gibi yazımlar: tablo dışındaki sayılardan tablonun girdi değerlerinden
    # biri olan TEK sayı
    tablo = tablo_oku(soru)
    girdiler = tablo[0][1] if tablo else []
    adaylar = {sayi(v) for v in re.findall(SAYI, re.sub(SIK_ETIKETI, " ", temiz))}
    adaylar = {v for v in adaylar if any(abs(v - g) < 1e-12 for g in girdiler)}
    return adaylar.pop() if len(adaylar) == 1 else None


# ------------------------------------------------------------------ yöntem adı ve türev mertebesi
YONTEM_ADLARI = {
    "kok_bulma": [("newton_raphson", r"newton"), ("secant", r"secant|sekant|kiriş"), ("bisection", r"bisection|ikiye\s+bölme"),
                  ("regula_falsi", r"regula\s*falsi|yanlış\s+konum"), ("muller", r"m[üu]ller")],
    "dogrusal_sistem": [("jacobi", r"jacobi"), ("gauss_seidel", r"gauss[\s-]*seidel"), ("sor", r"\bSOR\b|aşırı\s+gevşetme")],
    "integral": [("trapez_basit", r"basit\s+trapez"), ("trapez_bilesik", r"bileşik\s+trapez")],
}


def yontem_oku(soru: str, tur: str):
    """Metinde bu konunun TEK bir yöntem adı geçiyorsa onun kodu; hiç yoksa ya da birden çoksa None."""
    bulunan = {kod for kod, kalip in YONTEM_ADLARI.get(tur, []) if re.search(kalip, soru, re.I)}
    return bulunan.pop() if len(bulunan) == 1 else None


def mertebe_oku(soru: str):
    """'ikinci türev' / 'ivme' → 2;  'birinci türev' / 'hız' → 1;  belirsizse None."""
    iki = re.search(r"ikinci\s+türev|2\.\s*türev|ivme", soru, re.I)
    bir = re.search(r"birinci\s+türev|1\.\s*türev|\bhız", soru, re.I)
    return 2 if iki and not bir else 1 if bir and not iki else None


# ------------------------------------------------------------------ integral sınırları
_DEGER = r"(\d*\s*π(?:\s*/\s*\d+)?|\bpi\b|" + SAYI + r")"


def _deger(metin: str):
    import math
    m = metin.replace(" ", "")
    if "π" in m or m.lower() == "pi":
        k, _, bolen = m.replace("pi", "π").partition("π")
        return (float(k) if k else 1.0) * math.pi / (float(bolen.strip("/")) if bolen else 1.0)
    return sayi(m)


def sinirlar_oku(soru: str):
    """İntegral sınırları: '[0, 1] aralığında', '0 ile π arasındaki', 't = 0 ile t = 4 saniye arasında',
    '0 ile 6. dakikalar arasında', "1'den 2'ye kadar". Tek bir çift bulunursa (a, b), yoksa None."""
    kaliplar = [r"\[\s*" + _DEGER + r"\s*,\s*" + _DEGER + r"\s*\]",
                r"(?:[a-z]\s*=\s*)?" + _DEGER + r"\.?\s+ile\s+(?:[a-z]\s*=\s*)?" + _DEGER
                + r"\.?\s+(?:[" + _HARF + r"]+\s+)?arası",
                _DEGER + r"\s*'?\s*(?:dan|den|tan|ten)\s+" + _DEGER + r"\s*'?\s*(?:a|e|ya|ye)\s+kadar"]
    ciftler = []
    for k in kaliplar:
        for a, b in re.findall(k, soru, re.I):
            c = (_deger(a), _deger(b))
            if c[0] < c[1] and c not in ciftler:
                ciftler.append(c)
    return ciftler[0] if len(ciftler) == 1 else None

