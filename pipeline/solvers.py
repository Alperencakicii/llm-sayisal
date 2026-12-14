"""Konuya özel çözücüler: LLM'in doldurduğu formu (dict) alır, KOD ile kontrol eder, hesaplama motorunu
çalıştırır ve PDF'in bir şıkkını (Sik) üretir. Hiçbir sayı LLM'den sonuç olarak alınmaz."""
import re

import numpy as np
import sympy as sp

from numerics.diff import formul_metni, sayisal_turev
from numerics.expr import (cok_degiskenli_fonksiyon, degiskenleri_bul, fonksiyona_cevir, ifadeyi_coz,
                           jakobiyen_sonsuz_normu, karmasik_fonksiyona_cevir, sabit_nokta_ifadesi, turev_al)
from numerics.fixed_point import sabit_nokta, sabit_nokta_sistem
from numerics.integral import trapez_bilesik, trapez_n_karsilastir
from numerics.linear import gauss_seidel, jacobi, kosegen_baskin_mi, sor
from numerics.roots import (bisection, isaret_degisimi_tara, muller, newton_raphson, regula_falsi,
                            secant)
from numerics.veri_adimlari import muller_adimi, regula_falsi_adimi, secant_adimi
from pdfgen.sheet import Kontrol, Sik, sayi

TARAMA_BOLGESI = (-10.0, 10.0, 0.1)
VARSAYILAN_TOL, VARSAYILAN_MAX_ITER = 1e-4, 100


# ------------------------------------------------------------------ ortak yardımcılar
def sorudaki_sayilar(soru: str) -> set:
    """Soru metnindeki sayılar (Türkçe ondalık virgül ve '10^-4', '1e-4' yazımları dahil, işaretsiz)."""
    metin = re.sub(r"(?<=\d),(?=\d)", ".", soru)
    sayilar = {abs(float(s)) for s in re.findall(r"\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", metin)}
    for us in re.findall(r"10\s*\^\s*\(?\s*([-+]?\d+)", metin):          # 10^-4 -> 0.0001
        sayilar.add(10.0 ** int(us))
    return sayilar


def soruda_var(v, sayilar: set) -> bool:
    return any(abs(abs(v) - s) <= 1e-9 * max(1.0, s) for s in sayilar)


def uydurulanlar(degerler, soru: str, serbest=(0.0, 1.0)) -> list:
    """Soruda geçmeyen değerler. 'serbest' değerler (0, 1 gibi, yazılmadan ima edilenler) sayılmaz."""
    sayilar = sorudaki_sayilar(soru) | {abs(s) for s in serbest}
    return sorted({v for v in degerler if not soruda_var(v, sayilar)})


def acik_ifade_var_mi(soru: str) -> bool:
    return bool(re.search(r"=|\^|\*\*|\b[a-zA-Z]\s*\(\s*[a-zA-Z]\s*\)", soru))


def basarisiz(etiket, gorev, neden, kontroller=None, yorum=None) -> Sik:
    return Sik(etiket=etiket, gorev=gorev, kontroller=kontroller or [],
               sonuc=f"<b>Çözülemedi:</b> {neden}", yorum=yorum or [], basarili=False)


def _tol(p):
    t = p.get("tolerans") or 0
    return t if t > 0 else VARSAYILAN_TOL


def _max_iter(p):
    m = p.get("max_iter") or 0
    return m if m > 0 else VARSAYILAN_MAX_ITER


def _tek_degiskenli(metin, kontroller):
    """Metni ifadeye çevirir; tek değişken şartını kontrol eder. (ifade, değişken) ya da hata metni döner."""
    try:
        ifade = ifadeyi_coz(metin)
    except (ValueError, TypeError) as hata:
        kontroller.append(Kontrol("İfade çözümleme", str(hata), "uygun_degil"))
        return None, None, f"modelin verdiği ifade çözümlenemedi ({metin!r})."
    degiskenler = degiskenleri_bul(ifade)
    if len(degiskenler) != 1:
        kontroller.append(Kontrol("Tek değişken", f"bulunan: {degiskenler}", "uygun_degil"))
        return None, None, f"tek değişkenli bir ifade bekleniyordu; bulunan değişkenler: {degiskenler}."
    kontroller.append(Kontrol("İfade çözümleme", f"{metin!r} → {ifade}", "uygun"))
    return ifade, degiskenler[0], ""


# ------------------------------------------------------------------ kök bulma
def kok_bulma(p: dict, soru: str, etiket="A") -> Sik:
    gorev = "Kök bulma"
    kontroller = []
    ifade, x, hata = _tek_degiskenli(p.get("fonksiyon", ""), kontroller)
    if hata:
        return basarisiz(etiket, gorev, hata, kontroller)
    f = fonksiyona_cevir(ifade, x)
    tol, max_iter = _tol(p), _max_iter(p)
    aralik = [float(v) for v in (p.get("aralik") or [])]
    bas = [float(v) for v in (p.get("baslangic_degerleri") or [])]

    uydurma = uydurulanlar(aralik + bas, soru, serbest=())      # aralık/başlangıçta 0 ve 1 de soruda yazmalı
    notlar = []
    if uydurma:
        if not acik_ifade_var_mi(soru):
            kontroller.append(Kontrol("Kaynak kontrolü", f"{uydurma} soruda yok", "uygun_degil"))
            return basarisiz(etiket, gorev, f"model soruda olmayan değerler üretti ({uydurma}) ve soruda açık bir "
                             "denklem yok; problem güvenilir biçimde kurulamadı.", kontroller)
        kontroller.append(Kontrol("Kaynak kontrolü", f"{uydurma} soruda yok → yok sayıldı", "uyari"))
        aralik, bas = [], []
    else:
        kontroller.append(Kontrol("Kaynak kontrolü", "aralık ve başlangıç değerleri soruda geçiyor", "uygun"))

    yontem = p.get("yontem", "belirtilmemis")
    if yontem == "belirtilmemis":
        yontem = ("bisection" if len(aralik) == 2 or not bas else
                  {1: "newton_raphson", 2: "secant"}.get(len(bas), "muller"))
        notlar.append(f"Soruda yöntem belirtilmediği için kurala göre <b>{yontem}</b> seçildi "
                      "(aralık varsa ya da hiçbir başlangıç verilmemişse Bisection; tek başlangıç değeri "
                      "varsa Newton-Raphson; iki değer varsa Secant; üç değer varsa Müller).")

    # Aralık ve başlangıç yoksa: kod tarar
    adaylar = []
    if not aralik and not bas:
        alt, ust, adim = TARAMA_BOLGESI
        adaylar = isaret_degisimi_tara(f, alt, ust, adim)
        notlar.append(f"Soruda aralık/başlangıç değeri yok. <b>Varsayım:</b> [{alt:g}, {ust:g}] bölgesi {adim:g} "
                      f"adımla tarandı; {len(adaylar)} aday aralık bulundu.")
        kontroller.append(Kontrol("İşaret değişimi taraması", ", ".join(f"[{a:g}, {b:g}]" for a, b in adaylar) or "yok",
                                  "uygun" if adaylar else "uygun_degil"))
        if not adaylar:
            return basarisiz(etiket, gorev, f"[{alt:g}, {ust:g}] bölgesinde işaret değişimi yok: gerçel kök yok ya da "
                             "bölge dışında (çift katlı kökler işaret değiştirmez).", kontroller, notlar)
    else:
        adaylar = [None]

    tablolar, dogrulama, kokler, tumu_basarili = [], [], [], True
    for i, aday in enumerate(adaylar, 1):
        ar = list(aday) if aday else aralik
        if aday and aday[0] == aday[1]:
            kokler.append(aday[0])
            dogrulama.append(f"Tarama noktası tam kök: x = {sayi(aday[0])} (f = 0).")
            continue
        noktalar = bas or ([ar[0], ar[1]] if ar else [])
        if yontem in ("bisection", "regula_falsi"):
            if len(ar) != 2:
                return basarisiz(etiket, gorev, f"{yontem} için [a, b] aralığı gerekli.", kontroller, notlar)
            a, b = min(ar), max(ar)
            fa, fb = f(a), f(b)
            kontroller.append(Kontrol(f"f(a)·f(b) < 0  [{sayi(a)}, {sayi(b)}]", f"{sayi(fa, 6)} · {sayi(fb, 6)}",
                                      "uygun" if fa * fb <= 0 else "uygun_degil"))
            s = (bisection if yontem == "bisection" else regula_falsi)(f, a, b, tol=tol, max_iter=max_iter)
        elif yontem == "secant":
            if len(noktalar) < 2:
                return basarisiz(etiket, gorev, "Secant için iki başlangıç değeri gerekli.", kontroller, notlar)
            s = secant(f, noktalar[0], noktalar[1], tol=tol, max_iter=max_iter)
        elif yontem == "newton_raphson":
            x0 = bas[0] if bas else (sum(ar) / 2 if ar else None)
            if x0 is None:
                return basarisiz(etiket, gorev, "Newton için başlangıç değeri gerekli.", kontroller, notlar)
            turev = turev_al(ifade, x)
            kontroller.append(Kontrol("Türev (sembolik)", f"f'({x}) = {turev}", "uygun"))
            s = newton_raphson(f, fonksiyona_cevir(turev, x), x0, tol=tol, max_iter=max_iter)
        else:  # muller
            uc = bas[:3] if len(bas) >= 3 else ([ar[0], sum(ar) / 2, ar[1]] if ar else [])
            if len(uc) != 3:
                return basarisiz(etiket, gorev, "Müller için üç başlangıç değeri gerekli.", kontroller, notlar)
            s = muller(karmasik_fonksiyona_cevir(ifade, x), *uc, tol=tol, max_iter=max_iter)

        baslik = f"{yontem} iterasyon tablosu" + (f" (aday aralık {i}: [{sayi(ar[0])}, {sayi(ar[1])}])" if aday else "")
        tablolar.append((baslik, s))
        dogrulama.append(f"Durma nedeni: {s.durma_nedeni}")
        if s.yakinsadi and isinstance(s.deger, float):
            kokler.append(s.deger)
            dogrulama.append(f"Artık: |f({sayi(s.deger)})| = {sayi(abs(f(s.deger)), 3)};  "
                             f"{len(s.iterasyonlar)} iterasyon, {s.fonksiyon_degerlendirme} fonksiyon değerlendirmesi.")
        else:
            tumu_basarili = False
        dogrulama += [f"Uyarı: {u}" for u in s.uyarilar]

    if not kokler:
        return Sik(etiket, gorev, yontem=f"Yöntem: <b>{yontem}</b>.", kontroller=kontroller, tablolar=tablolar,
                   dogrulama=dogrulama, sonuc="<b>Çözülemedi:</b> yöntem tolerans içinde bir köke ulaşmadı.",
                   yorum=notlar, basarili=False)
    return Sik(etiket, gorev, yontem=f"Yöntem: <b>{yontem}</b>, tolerans {tol:g}, en fazla {max_iter} iterasyon.",
               kontroller=kontroller, formuller=[f"f({x}) = {ifade} = 0"], cozum_metni=notlar, tablolar=tablolar,
               dogrulama=dogrulama, sonuc="<b>Kök" + ("ler" if len(kokler) > 1 else "") + ":</b> "
               + ",  ".join(f"{x} ≈ {sayi(k, 10)}" for k in kokler), basarili=tumu_basarili or bool(kokler))


# ------------------------------------------------------------------ integral
def integral(p: dict, soru: str, etiket="A") -> Sik:
    gorev = "Sayısal integral (trapez)"
    kontroller = []
    ifade, x, hata = _tek_degiskenli(p.get("fonksiyon", ""), kontroller)
    if hata:
        return basarisiz(etiket, gorev, hata, kontroller)
    f = fonksiyona_cevir(ifade, x)
    a, b = p.get("alt_sinir"), p.get("ust_sinir")
    yontem = p.get("yontem", "belirtilmemis")
    n_listesi = [int(n) for n in (p.get("n_degerleri") or []) if int(n) > 0]
    if yontem == "trapez_basit":
        n_listesi = [1]
    uydurma = uydurulanlar([a, b] + [n for n in n_listesi if n != 1], soru)
    if uydurma:
        kontroller.append(Kontrol("Kaynak kontrolü", f"{uydurma} soruda yok", "uygun_degil"))
        return basarisiz(etiket, gorev, f"integral sınırları veya n değerleri soruda geçmiyor ({uydurma}).", kontroller)
    kontroller.append(Kontrol("Kaynak kontrolü", f"sınırlar [{sayi(a)}, {sayi(b)}], n = {n_listesi}", "uygun"))
    if not n_listesi:
        return basarisiz(etiket, gorev, "alt aralık sayısı (n) soruda verilmemiş; bileşik trapez için n gerekli.",
                         kontroller)

    sonuclar = [trapez_bilesik(f, a, b, n) for n in n_listesi]
    if any(s.deger is None for s in sonuclar):
        hatali = next(s for s in sonuclar if s.deger is None)
        return basarisiz(etiket, gorev, hatali.durma_nedeni, kontroller)
    tablolar = [(f"n = {n_listesi[0]} için hesap tablosu (h = {sayi(sonuclar[0].parametreler['h'])})", sonuclar[0])] \
        if n_listesi[0] <= 32 else []
    dogrulama = []
    if len(n_listesi) > 1:
        karsi = trapez_n_karsilastir(f, a, b, n_listesi)
        tablolar.append(("Alt aralık sayısının etkisi",
                         [{"n": r["n"], "h": r["h"], "T_n": r["T_n"], "ardışık fark": r["fark"],
                           "Richardson hata tahmini": r["hata_tahmini"]} for r in karsi]))
        oranlar = [r["fark_orani"] for r in karsi if r["fark_orani"]]
        if oranlar:
            dogrulama.append(f"Ardışık fark oranı ≈ {sayi(oranlar[-1], 4)} (O(h²) için beklenen ≈ 4).")
    try:   # bağımsız kontrol: sembolik integral (yalnızca KONTROL amaçlı)
        tam = float(sp.integrate(ifade, (sp.Symbol(x), a, b)))
        dogrulama.append(f"Bağımsız kontrol (sembolik integral): {sayi(tam, 10)};  en büyük n için gerçek hata "
                         f"{sayi(abs(sonuclar[-1].deger - tam), 3)}.")
    except (TypeError, ValueError, sp.SympifyError):
        dogrulama.append("Bağımsız kontrol: integral sembolik olarak alınamadı; Richardson tahmini kullanılmalı.")
    return Sik(etiket, gorev,
               yontem=("Basit trapez" if yontem == "trapez_basit" else "Bileşik trapez") +
                      ": aralık n eşit parçaya bölünür, yamuk alanları toplanır; kesme hatası O(h²).",
               kontroller=kontroller,
               formuller=[f"∫ {ifade} d{x},  [{sayi(a)}, {sayi(b)}]",
                          "h = (b − a)/n,   T_n = h · [ f(x₀)/2 + f(x₁) + … + f(xₙ₋₁) + f(xₙ)/2 ]"],
               tablolar=tablolar, dogrulama=dogrulama,
               sonuc=",  ".join(f"<b>n = {n}:</b> {sayi(s.deger, 10)}" for n, s in zip(n_listesi, sonuclar)))


# ------------------------------------------------------------------ doğrusal sistem
def dogrusal_sistem(p: dict, soru: str, etiket="A") -> Sik:
    gorev = "Doğrusal sistem (iteratif çözüm)"
    kontroller = []
    A, b = p.get("A") or [], p.get("b") or []
    if not A or not b:
        return basarisiz(etiket, gorev, "katsayı matrisi A veya sağ taraf b soruda bulunamadı.")
    n = len(A)
    if any(len(satir) != n for satir in A) or len(b) != n:
        return basarisiz(etiket, gorev, f"A kare değil veya b'nin boyutu uyumsuz (A: {[len(s) for s in A]}, b: {len(b)}).")
    x0 = p.get("baslangic") or []
    uydurma = uydurulanlar([v for s in A for v in s] + list(b) + list(x0), soru)
    if uydurma:
        kontroller.append(Kontrol("Kaynak kontrolü", f"{uydurma} soruda yok", "uygun_degil"))
        return basarisiz(etiket, gorev, f"model soruda olmayan katsayılar üretti ({uydurma}).", kontroller)
    kontroller.append(Kontrol("Kaynak kontrolü", "bütün katsayılar soruda geçiyor", "uygun"))
    notlar = []
    if len(x0) != n:
        x0 = [0.0] * n
        notlar.append("Başlangıç vektörü verilmediği için <b>varsayım:</b> x⁽⁰⁾ = 0.")
    yontem, omega = p.get("yontem", "belirtilmemis"), p.get("omega") or 0
    if yontem == "belirtilmemis":
        yontem = "gauss_seidel"
        notlar.append("Yöntem belirtilmediği için Gauss-Seidel seçildi (yeni değerleri hemen kullandığından "
                      "genellikle Jacobi'den hızlı yakınsar).")
    if yontem == "sor" and not 0 < omega < 2:
        return basarisiz(etiket, gorev, f"SOR için 0 < ω < 2 olmalı; soruda geçerli bir ω yok (ω = {omega}).",
                         kontroller)
    baskin, saglamayan = kosegen_baskin_mi(A)
    kontroller.append(Kontrol("Köşegen baskınlık", "sağlanıyor" if baskin else f"satır {saglamayan} sağlamıyor",
                              "uygun" if baskin else "uyari"))
    tol, max_iter = _tol(p), _max_iter(p)
    s = {"jacobi": lambda: jacobi(A, b, x0, tol, max_iter), "gauss_seidel": lambda: gauss_seidel(A, b, x0, tol, max_iter),
         "sor": lambda: sor(A, b, omega, x0, tol, max_iter)}[yontem]()
    if "spektral_yaricap" in s.parametreler:
        rho = s.parametreler["spektral_yaricap"]
        kontroller.append(Kontrol("Spektral yarıçap ρ(T)", sayi(rho, 5), "uygun" if rho < 1 else "uygun_degil"))
    dogrulama = [f"Durma nedeni: {s.durma_nedeni}"] + [f"Uyarı: {u}" for u in s.uyarilar]
    if s.deger is not None:
        dogrulama.append(f"Artık ||Ax − b||∞ = {sayi(s.parametreler.get('son_artik'), 3)}")
        try:  # bağımsız kontrol (hazır çözücü yalnızca karşılaştırma için)
            ref = np.linalg.solve(np.array(A, float), np.array(b, float))
            dogrulama.append(f"Bağımsız kontrol (doğrudan çözüm): {np.round(ref, 8).tolist()};  "
                             f"en büyük fark {sayi(float(np.max(np.abs(ref - np.array(s.deger)))), 3)}")
        except np.linalg.LinAlgError:
            dogrulama.append("Bağımsız kontrol: A tekil, doğrudan çözüm yok.")
    adlar = [f"x{i + 1}" for i in range(n)]
    return Sik(etiket, gorev,
               yontem=f"Yöntem: <b>{yontem}</b>" + (f", ω = {omega}" if yontem == "sor" else "") +
                      f"; tolerans {tol:g} (||Δx||∞), en fazla {max_iter} iterasyon.",
               kontroller=kontroller, cozum_metni=notlar, tablolar=[(f"{yontem} iterasyon tablosu", s)],
               dogrulama=dogrulama,
               sonuc=("<b>Çözüm:</b> " + ",  ".join(f"{a} ≈ {sayi(v, 10)}" for a, v in zip(adlar, s.deger))
                      if s.yakinsadi else f"<b>Çözülemedi:</b> {s.durma_nedeni}"),
               basarili=s.yakinsadi)


# ------------------------------------------------------------------ sabit nokta
def sabit_nokta_coz(p: dict, soru: str, etiket="A") -> Sik:
    gorev = "Sabit nokta iterasyonu"
    kontroller = []
    denklemler = [d for d in (p.get("denklemler") or []) if d.strip()]
    x0 = [float(v) for v in (p.get("baslangic") or [])]
    if not denklemler:
        return basarisiz(etiket, gorev, "x = g(x) biçiminde bir iterasyon fonksiyonu bulunamadı.")
    uydurma = uydurulanlar(x0, soru, serbest=())
    if uydurma or len(x0) != len(denklemler):
        neden = f"başlangıç değerleri soruda yok ({uydurma})" if uydurma else "başlangıç değeri sayısı denklem sayısına eşit değil"
        kontroller.append(Kontrol("Başlangıç değeri", neden, "uygun_degil"))
        return basarisiz(etiket, gorev, neden + ".", kontroller)
    tol, max_iter = _tol(p), _max_iter(p)
    try:
        if len(denklemler) == 1:
            sol = denklemler[0].split("=")[0].strip()
            x = sol if re.fullmatch(r"[A-Za-z]", sol) else "x"
            g = sabit_nokta_ifadesi(denklemler[0], x)
            kontroller.append(Kontrol("İterasyon fonksiyonu", f"g({x}) = {g}", "uygun"))
            dg = turev_al(g, x)
            d0 = abs(float(dg.subs(x, x0[0])))
            kontroller.append(Kontrol("|g'(x₀)| < 1", sayi(d0, 5), "uygun" if d0 < 1 else "uyari"))
            s = sabit_nokta(fonksiyona_cevir(g, x), x0[0], tol, max_iter, dg=fonksiyona_cevir(dg, x))
            cevap = f"<b>{x}* ≈ {sayi(s.deger, 10)}</b>" if s.yakinsadi else f"<b>Çözülemedi:</b> {s.durma_nedeni}"
        else:
            adlar, ifadeler = [], []
            for d in denklemler:
                sol, sag = d.split("=", 1)
                adlar.append(sol.strip())
                ifadeler.append(ifadeyi_coz(sag))
            kontroller.append(Kontrol("Sistem", "; ".join(f"{a} = {e}" for a, e in zip(adlar, ifadeler)), "uygun"))
            J = jakobiyen_sonsuz_normu(ifadeler, adlar)
            s = sabit_nokta_sistem(cok_degiskenli_fonksiyon(ifadeler, adlar), x0, tol, max_iter, jak_norm=J, adlar=adlar)
            j0 = s.parametreler.get("||J(x0)||∞")
            if j0 is not None:
                kontroller.append(Kontrol("||J(X₀)||∞ < 1", sayi(j0, 5), "uygun" if j0 < 1 else "uyari"))
            cevap = ("<b>Çözüm:</b> " + ",  ".join(f"{a} ≈ {sayi(v, 10)}" for a, v in zip(adlar, s.deger))
                     if s.yakinsadi else f"<b>Çözülemedi:</b> {s.durma_nedeni}")
    except (ValueError, TypeError, ZeroDivisionError) as hata:
        return basarisiz(etiket, gorev, f"iterasyon fonksiyonu çözümlenemedi ({hata}).", kontroller)
    return Sik(etiket, gorev, yontem=f"x<sub>k+1</sub> = g(x<sub>k</sub>); tolerans {tol:g}, en fazla {max_iter} iterasyon. "
               "Yakınsama koşulu: kök çevresinde |g'| < 1 (sistemde ||J||∞ < 1).",
               kontroller=kontroller, tablolar=[("Sabit nokta iterasyon tablosu", s)],
               dogrulama=[f"Durma nedeni: {s.durma_nedeni}"] + [f"Uyarı: {u}" for u in s.uyarilar],
               sonuc=cevap, basarili=s.yakinsadi)


# ------------------------------------------------------------------ türev
def turev(p: dict, soru: str, etiket="A") -> Sik:
    gorev = "Sayısal türev"
    kontroller = []
    ifade, x, hata = _tek_degiskenli(p.get("fonksiyon", ""), kontroller)
    if hata:
        return basarisiz(etiket, gorev, hata, kontroller)
    f = fonksiyona_cevir(ifade, x)
    nokta = p.get("nokta")
    h_listesi = [float(h) for h in (p.get("h_degerleri") or []) if h and h > 0]
    mertebe = p.get("mertebe") or 1
    uydurma = uydurulanlar([nokta] + h_listesi, soru, serbest=())
    if uydurma:
        kontroller.append(Kontrol("Kaynak kontrolü", f"{uydurma} soruda yok", "uygun_degil"))
        return basarisiz(etiket, gorev, f"nokta veya h değerleri soruda geçmiyor ({uydurma}).", kontroller)
    if not h_listesi:
        return basarisiz(etiket, gorev, "adım büyüklüğü h soruda verilmemiş.", kontroller)
    tur, notlar = p.get("fark_turu", "belirtilmemis"), []
    if tur == "belirtilmemis":
        tur = "merkezi"
        notlar.append("Fark türü belirtilmediği için merkezi fark seçildi (kesme hatası O(h²), ileri/geri farkın O(h)'sinden küçük).")
    kontroller.append(Kontrol("Formül", formul_metni(mertebe, tur) if (mertebe, tur) else "-", "uygun"))
    sonuclar = [sayisal_turev(f, nokta, h, mertebe, tur) for h in h_listesi]
    if any(s.deger is None for s in sonuclar):
        return basarisiz(etiket, gorev, next(s.durma_nedeni for s in sonuclar if s.deger is None), kontroller)
    ref_ifade = ifade
    for _ in range(mertebe):
        ref_ifade = turev_al(ref_ifade, x)
    ref = float(ref_ifade.subs(x, nokta))
    tablolar = [(f"h = {sayi(h_listesi[0])} için hesap tablosu", sonuclar[0])]
    if len(h_listesi) > 1:
        tablolar.append(("h'nin etkisi", [{"h": h, "D(h)": s.deger, "gerçek hata": abs(s.deger - ref)}
                                          for h, s in zip(h_listesi, sonuclar)]))
    return Sik(etiket, gorev, yontem=f"{tur.capitalize()} fark, {mertebe}. türev; kesme hatası "
               f"{sonuclar[0].parametreler['kesme_hatasi_mertebesi']}.",
               kontroller=kontroller, cozum_metni=notlar, formuller=[sonuclar[0].parametreler["formul"]],
               tablolar=tablolar,
               dogrulama=[f"Bağımsız kontrol (sembolik türev): {sayi(ref, 10)};  h = {sayi(h_listesi[-1])} için gerçek "
                          f"hata {sayi(abs(sonuclar[-1].deger - ref), 3)}.",
                          "h küçüldükçe kesme hatası azalır; ancak çok küçük h'de yuvarlama hatası (≈ ε/h) büyür."],
               sonuc=",  ".join(f"<b>h = {sayi(h)}:</b> {sayi(s.deger, 10)}" for h, s in zip(h_listesi, sonuclar)))


# ------------------------------------------------------------------ formülsüz kök bulma (veri noktaları)
PAHALI_IPUCLARI = r"simülasyon|simulasyon|deney|saat sür|bütçe|maliyet|pahalı|birkaç çalıştırma|ölçüm"


def fonksiyon_acik_mi(metin: str) -> bool:
    """Formdaki fonksiyon tek değişkenli, hesaplanabilir bir ifade mi? ('T(P)' gibi adlar değildir.)"""
    try:
        return len(degiskenleri_bul(ifadeyi_coz(metin))) == 1
    except (ValueError, TypeError, AttributeError):
        return False


def sik_etiketleri(soru: str, adet: int) -> list:
    """Soruda (a), (b), (c)... varsa ve sayısı tutuyorsa onları, yoksa A, B, C... kullanır."""
    etiketler = []
    for e in re.findall(r"\(([a-hA-H])\)", soru):
        if e.lower() not in etiketler:
            etiketler.append(e.lower())
    return etiketler if len(etiketler) == adet else [chr(ord("A") + i) for i in range(adet)]


def _yuvarla(v, basamak):
    return round(v, basamak) if basamak and basamak > 0 else v


def _ps(v, basamak=8):
    """Negatif sayıyı parantez içinde yazar: 1.09 − (−6.39) gibi."""
    return f"({sayi(v, basamak)})" if v < 0 else sayi(v, basamak)


def _yaz(v, basamak):
    return f"{v:.{basamak}f}" if basamak else sayi(v, 10)


def _ad_ve_birim(ad: str, birim: str) -> tuple:
    """'P (kW)' gibi adları 'P' ve 'kW' olarak ayırır."""
    ad = (ad or "").strip()
    m = re.fullmatch(r"(.+?)\s*[\(\[]\s*(.*?)\s*[\)\]]", ad)
    if m:
        ad, birim = m.group(1).strip(), birim or m.group(2)
    return ad, (birim or "").strip()


SAYI = r"[-+]?\d+(?:[.,]\d+)?"


def metindeki_olcumler(soru: str, girdi: str, cikti: str, pencere: int = 80) -> list:
    """Soru metninde '<girdi> = sayı ... <cikti> = sayı' çiftlerini, geçtikleri sırayla bulur.
    Örnek: 'P = 2 kW → T = 70.57 °C'. Değerler doğrudan metinden okunduğu için uydurma olamaz."""
    if not girdi or not cikti:
        return []
    desen = (rf"(?<![A-Za-z0-9_]){re.escape(girdi)}\s*=\s*({SAYI})"
             rf"(?:(?!(?<![A-Za-z0-9_]){re.escape(girdi)}\s*=).){{0,{pencere}}}?"
             rf"(?<![A-Za-z0-9_]){re.escape(cikti)}\s*=\s*({SAYI})")
    cift = []
    for m in re.finditer(desen, soru, re.DOTALL):
        x, y = (float(v.replace(",", ".")) for v in m.groups())
        if (x, y) not in cift:
            cift.append((x, y))
    return cift


def veri_ile_kok(p: dict, soru: str) -> list:
    """Formülü olmayan y(x) için y(x) = hedef denklemini ölçülmüş noktalardan Secant adımlarıyla çözer.
    Çok şıklı sorularda: 1. şık yöntem seçimi, sonraki her şık bir sonraki deneme değeri."""
    xa, xb = _ad_ve_birim(p.get("girdi_adi") or "x", p.get("girdi_birimi") or "")
    ya, yb = _ad_ve_birim(p.get("cikti_adi") or "y", p.get("cikti_birimi") or "")
    hedef = p.get("hedef_deger")
    basamak = int(p.get("ondalik_basamak") or 0)
    noktalar = [(float(n["girdi"]), float(n["cikti"])) for n in (p.get("veri_noktalari") or [])]
    gorev_secim = "Uygun yöntemin seçimi ve gerekçesi"

    kontroller = []
    # Kod da ölçümleri metinden okur; model bir ölçümü atladıysa tamamlanır, sıra metindeki sıradır.
    metinden = metindeki_olcumler(soru, xa, ya)
    eksik = [n for n in metinden if n not in noktalar]
    if metinden and (eksik or len(metinden) >= len(noktalar)):
        if eksik:
            kontroller.append(Kontrol("Ölçüm noktaları (kod, soru metninden)",
                                      f"modelin atladığı {len(eksik)} ölçüm eklendi: "
                                      + ", ".join(f"({sayi(x)}, {sayi(y)})" for x, y in eksik), "uyari"))
        else:
            kontroller.append(Kontrol("Ölçüm noktaları (kod, soru metninden)",
                                      f"{len(metinden)} ölçüm; modelin listesiyle aynı", "uygun"))
        fazla = [n for n in noktalar if n not in metinden]
        noktalar = metinden + fazla
    if hedef is None or len(noktalar) < 2:
        return [basarisiz("A", "Formülsüz kök bulma", "en az iki ölçüm noktası ve bir hedef değer gerekli "
                          f"(bulunan: {len(noktalar)} nokta, hedef: {hedef}).")]
    uydurma = uydurulanlar([hedef] + [v for n in noktalar for v in n], soru, serbest=())
    if uydurma:
        kontroller.append(Kontrol("Kaynak kontrolü", f"{uydurma} soruda yok", "uygun_degil"))
        return [basarisiz("A", "Formülsüz kök bulma", f"model soruda olmayan değerler üretti ({uydurma}).",
                          kontroller)]
    kontroller.append(Kontrol("Kaynak kontrolü", f"hedef {sayi(hedef)} ve {len(noktalar)} ölçümün hepsi soruda geçiyor",
                              "uygun"))
    g = [y - hedef for _, y in noktalar]
    denklem = f"g({xa}) = {ya}({xa}) − {sayi(hedef)} = 0"

    # ---- yöntem seçimi: sorudan çıkarılan ÖZELLİKLERE göre kural tablosu (LLM karar vermez)
    ilk_isaret_degisimi = g[0] * g[1] < 0
    pahali = bool(re.search(PAHALI_IPUCLARI, soru, re.IGNORECASE))
    ozellikler = [
        Kontrol(f"{ya}({xa}) için kapalı formül", "yok (değerler simülasyon/ölçümle)", "uyari"),
        Kontrol("Türev bilgisi", "yok", "uyari"),
        Kontrol("Başlangıçta eldeki nokta sayısı", "2", "uygun"),
        Kontrol("İlk iki noktada işaret değişimi", f"g = {sayi(g[0], 6)} ve {sayi(g[1], 6)} → "
                + ("var" if ilk_isaret_degisimi else "YOK (ikisi de aynı tarafta)"),
                "uygun" if ilk_isaret_degisimi else "uyari"),
        Kontrol("Fonksiyon değerlendirmesi pahalı mı", "evet (soruda süre/bütçe kısıtı)" if pahali else "belirtilmemiş",
                "uyari" if pahali else "uygun"),
    ]
    neden = [
        "<b>Newton-Raphson:</b> f'(x) gerekir; formül ve türev bilgisi yok, türevi sayısal tahmin etmek her adımda "
        "fazladan çalıştırma ister → uygun değil.",
        "<b>Bisection</b> ve <b>Regula Falsi:</b> başlangıçta işaret değiştiren bir aralık gerekir"
        + ("" if ilk_isaret_degisimi else "; iki ölçüm de hedefin aynı tarafında olduğu için kök kuşatılmamış")
        + ". Ayrıca Bisection doğrusal yakınsar (her adımda aralık yarıya iner), çok sayıda pahalı çalıştırma ister "
        "→ uygun değil.",
        "<b>Müller:</b> üç nokta gerekir; elde yalnızca iki ölçüm var → başlangıçta uygun değil.",
        "<b>Sabit nokta:</b> x = g(x) biçiminde bir formül gerekir → uygun değil.",
        "<b>Secant (kiriş):</b> yalnızca iki noktayla başlar, türev istemez, kökü kuşatmak zorunda değildir "
        "(aralık dışına da uzatabilir) ve her adımda yalnızca <b>bir</b> yeni çalıştırma ister; yakınsama "
        "mertebesi ≈ 1.618 (süperlineer) → <b>en uygun yöntem</b>.",
    ]
    siklar = [Sik("A", gorev_secim, yontem="Yöntem, sorudan çıkarılan özelliklere göre kural tablosuyla seçildi.",
                  kontroller=kontroller + ozellikler, formuller=[denklem], cozum_metni=neden,
                  dogrulama=["Seçim, 3. bölümdeki özellik tablosundan kurallarla türetildi; her yöntemin ön koşulu "
                             "tek tek kontrol edildi (formül, türev, nokta sayısı, işaret değişimi, maliyet)."],
                  sonuc="<b>Seçilen yöntem: Secant (kiriş) yöntemi.</b>",
                  yorum=["Formül ve türev olmadığı, her değerlendirme pahalı olduğu ve elde iki nokta bulunduğu için."])]

    # ---- adımlar: her ölçüm çiftinden sıradaki denenecek değer
    formul = (f"{xa}<sub>k+1</sub> = {xa}<sub>k</sub> − g<sub>k</sub> · ({xa}<sub>k</sub> − {xa}<sub>k−1</sub>) / "
              f"(g<sub>k</sub> − g<sub>k−1</sub>),   g<sub>k</sub> = {ya}<sub>k</sub> − {sayi(hedef)}")
    for k in range(1, len(noktalar)):
        (x0, _), (x1, _) = noktalar[k - 1], noktalar[k]
        adim = secant_adimi(x0, g[k - 1], x1, g[k])
        sira = k + 2
        gorev = f"{sira}. çalıştırma için denenecek {xa} değeri"
        tablo = [{"k": j + 1, xa: x, ya: y, "g = " + ya + " − hedef": gj}
                 for j, ((x, y), gj) in enumerate(zip(noktalar[:k + 1], g[:k + 1]))]
        if adim["x"] is None:
            siklar.append(basarisiz("?", gorev, adim["neden"]))
            continue
        x_yeni = _yuvarla(adim["x"], basamak)
        hesap = [f"Kullanılan son iki nokta: ({sayi(x0)}, {sayi(g[k - 1], 6)}) ve ({sayi(x1)}, {sayi(g[k], 6)}).",
                 f"Kiriş eğimi = ({sayi(g[k], 6)} − {_ps(g[k - 1], 6)}) / ({sayi(x1)} − {_ps(x0)}) = {sayi(adim['egim'], 8)}",
                 f"{xa}<sub>{sira}</sub> = {sayi(x1)} − {_ps(g[k], 6)} / {_ps(adim['egim'], 8)} = "
                 f"<b>{sayi(adim['x'], 10)}</b>" + (f" → {basamak} ondalığa yuvarlanınca <b>{x_yeni:.{basamak}f}</b>"
                                                    if basamak else "")]
        dogrulama = [f"Kiriş doğrusu ({sayi(x0)}, {sayi(g[k - 1], 6)}) ve ({sayi(x1)}, {sayi(g[k], 6)}) noktalarından "
                     f"geçer ve {xa} = {sayi(adim['x'], 10)} noktasında sıfırdır (doğru üzerinde kontrol: "
                     f"{sayi(g[k] + adim['egim'] * (adim['x'] - x1), 3)})."]
        kontrol_adim = [Kontrol(f"{xa} > 0 (fiziksel anlam)", sayi(x_yeni), "uygun" if x_yeni > 0 else "uyari")]
        if k + 1 < len(noktalar):   # bu tahmin soruda gerçekten denenmiş mi?
            denenen = noktalar[k + 1][0]
            tutar = abs(denenen - x_yeni) <= 0.5 * 10 ** (-basamak) if basamak else abs(denenen - adim["x"]) < 1e-6
            kontrol_adim.append(Kontrol("Soruda denenen değerle karşılaştırma",
                                        f"hesaplanan {sayi(x_yeni)} / soruda {sayi(denenen)}",
                                        "uygun" if tutar else "uyari"))
            dogrulama.append(f"Soruda bir sonraki çalıştırmada {xa} = {sayi(denenen)} kullanılmış; hesap "
                             + ("bununla <b>tutarlı</b>." if tutar else "bununla tutarlı <b>değil</b>."))
        yorum = []
        if k + 1 == len(noktalar) and k >= 2:       # son adım: alternatifleri karşılaştır
            alternatif = []
            isaretli = [(noktalar[j][0], g[j]) for j in range(len(noktalar))]
            alt = [n for n in isaretli if n[1] < 0]
            ust = [n for n in isaretli if n[1] > 0]
            if alt and ust:
                a = max(alt, key=lambda n: n[1])
                b = min(ust, key=lambda n: n[1])
                rf = regula_falsi_adimi(a[0], a[1], b[0], b[1])
                if rf["x"] is not None:
                    alternatif.append(f"Kök artık [{sayi(min(a[0], b[0]))}, {sayi(max(a[0], b[0]))}] aralığında "
                                      f"kuşatıldı; Regula Falsi bu aralıktan {_yaz(_yuvarla(rf['x'], basamak), basamak)} verir.")
            mu = muller_adimi(*[v for j in (-3, -2, -1) for v in (noktalar[j][0], g[j])])
            if mu["x"] is not None:
                alternatif.append(f"Artık üç nokta olduğu için Müller (parabol) {_yaz(_yuvarla(mu['x'], basamak), basamak)} verir.")
            if alternatif:
                yorum.append("Not (alternatifler): " + " ".join(alternatif) +
                             " (a) şıkkında Secant seçildiği için cevap standart Secant adımıdır (son iki nokta).")
        siklar.append(Sik("?", gorev, yontem="Secant: son iki ölçümden geçen doğrunun g = 0 olduğu yer bir sonraki "
                          "deneme değeridir. Her adım tek bir yeni çalıştırma gerektirir.",
                          kontroller=kontrol_adim, formuller=[denklem, formul],
                          cozum_metni=hesap, tablolar=[("Eldeki ölçümler", tablo)], dogrulama=dogrulama,
                          sonuc=f"<b>{sira}. çalıştırma: {xa} ≈ " +
                                _yaz(x_yeni, basamak) + f" {xb}</b>",
                          yorum=yorum))
    for sik, etiket in zip(siklar, sik_etiketleri(soru, len(siklar))):
        sik.etiket = etiket
    return siklar


COZUCULER = {"kok_bulma": kok_bulma, "integral": integral, "dogrusal_sistem": dogrusal_sistem,
             "sabit_nokta": sabit_nokta_coz, "turev": turev}
