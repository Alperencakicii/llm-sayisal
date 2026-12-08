"""Etkileşimli deneme: kendi Türkçe kök bulma sorunu yaz, sistem çözsün.

Zincir: soru -> LLM (JSON) -> expr.py (ifade) -> roots.py (seçilen yöntem) -> doğrulama
Şimdilik yalnızca TEK DEĞİŞKENLİ KÖK BULMA soruları desteklenir.
"""
import json
import re
import time

import requests

from numerics.core import tablo_yazdir
from numerics.expr import (degiskenleri_bul, fonksiyona_cevir, ifadeyi_coz,
                           karmasik_fonksiyona_cevir, turev_al)
from numerics.roots import (bisection, isaret_degisimi_tara, muller, newton_raphson,
                            regula_falsi, secant)

URL = "http://127.0.0.1:11434/api/chat"
TARAMA_BOLGESI = (-10.0, 10.0, 0.1)   # aralık verilmemişse kodun tarayacağı bölge (alt, üst, adım)
MODEL = "qwen3:1.7b-q4_K_M"          # denemek istediğin modeli buraya yaz

YONTEMLER = ["bisection", "regula_falsi", "secant", "newton_raphson", "muller"]

SEMA = {
    "type": "object",
    "properties": {
        # İLK alan: model önce soruyu sınıflandırsın (structured outputs alanları sırayla üretir)
        "soru_turu": {"type": "string", "enum": ["kok_bulma", "baska_matematik", "matematik_degil"]},
        "yontem": {"type": "string", "enum": YONTEMLER},
        "fonksiyon": {"type": "string"},
        "aralik": {"type": "array", "items": {"type": "number"}},
        "baslangic_degerleri": {"type": "array", "items": {"type": "number"}},
        "tolerans": {"type": "number"},
        "max_iter": {"type": "integer"},
    },
    "required": ["soru_turu", "yontem", "fonksiyon", "aralik", "baslangic_degerleri", "tolerans", "max_iter"],
}

TALIMAT = (
    "Sen bir sayısal analiz asistanısın. Kullanıcının mesajını oku ve yalnızca istenen JSON "
    "alanlarını doldur. Hiçbir hesap yapma ve soruda olmayan bilgi uydurma.\n"
    "- 'soru_turu': mesaj bir denklemin/fonksiyonun KÖKÜNÜ bulmayı istiyorsa 'kok_bulma'; başka bir "
    "matematik işi istiyorsa (çarpanlara ayırma, integral, türev, sistem çözme vb.) 'baska_matematik'; "
    "matematik sorusu değilse 'matematik_degil'. 'kok_bulma' değilse diğer alanları boş bırak "
    "(fonksiyon '', listeler []).\n"
    "- 'fonksiyon': sorudaki denklem veya fonksiyon, soruda yazıldığı gibi.\n"
    "- 'yontem': soruda belirtilen yöntem; belirtilmemişse aralık verilmişse 'bisection' seç.\n"
    "- 'aralik': soruda [a, b] aralığı varsa [a, b], yoksa [].\n"
    "- 'baslangic_degerleri': soruda başlangıç değerleri (x0, x1, x2) varsa onlar, yoksa [].\n"
    "- 'tolerans' ve 'max_iter': soruda yoksa 0.0001 ve 100."
)


def modele_sor(soru: str) -> tuple[dict, float]:
    istek = {
        "model": MODEL,
        "messages": [{"role": "system", "content": TALIMAT}, {"role": "user", "content": soru}],
        "stream": False,
        "format": SEMA,
        "options": {"temperature": 0, "seed": 42, "num_ctx": 4096, "num_predict": 512},
    }
    if MODEL.startswith("qwen3"):
        istek["think"] = False
    t = time.perf_counter()
    r = requests.post(URL, json=istek, timeout=120)
    r.raise_for_status()
    return json.loads(r.json()["message"]["content"]), time.perf_counter() - t


SOHBET_TALIMATI = (
    "Sen sayısal problem çözen bir asistansın. Kullanıcının mesajı bir matematik sorusu değil. "
    "Türkçe, en fazla iki cümleyle nazik ve kısa bir cevap ver; sonra kök bulma sorularını "
    "(Bisection, Regula Falsi, Secant, Newton-Raphson, Müller) çözebildiğini hatırlat. "
    "Hiçbir hesap yapma ve sayısal cevap verme."
)


def serbest_cevap(soru: str) -> str:
    """Matematik dışı mesajlara modelin kısa, serbest bir cevap vermesini sağlar (JSON formu yok)."""
    istek = {
        "model": MODEL,
        "messages": [{"role": "system", "content": SOHBET_TALIMATI},
                     {"role": "user", "content": soru}],
        "stream": False,
        "options": {"temperature": 0, "seed": 42, "num_ctx": 4096, "num_predict": 150},
    }
    if MODEL.startswith("qwen3"):
        istek["think"] = False
    r = requests.post(URL, json=istek, timeout=120)
    r.raise_for_status()
    return r.json()["message"]["content"].strip()


def sorudaki_sayilar(soru: str) -> set:
    """Soru metnindeki sayıları çıkarır (Türkçe ondalık virgül dahil): 'x0 = 0,5' -> {0.0, 0.5}."""
    metin = re.sub(r"(?<=\d),(?=\d)", ".", soru)
    return {float(s) for s in re.findall(r"-?\d+(?:\.\d+)?", metin)}


def kaynak_kontrolu(soru: str, cevap: dict) -> str:
    """Modelin aralık ve başlangıç değerleri soruda geçiyor mu? Geçmiyorsa açıklama döndürür."""
    sayilar = sorudaki_sayilar(soru)
    sayilar |= {-x for x in sayilar}            # '[-1, 1]' gibi işaretli yazımlar için
    uydurma = [v for v in list(cevap.get("aralik") or []) + list(cevap.get("baslangic_degerleri") or [])
               if not any(abs(v - s) <= 1e-12 * max(1.0, abs(s)) for s in sayilar)]
    if uydurma:
        return (f"KAYNAK KONTROLÜ: modelin verdiği {sorted(set(uydurma))} değer(ler)i soru metninde "
                "geçmiyor; model sorudan olmayan bilgi üretmiş olabilir.")
    return ""


def acik_ifade_var_mi(soru: str) -> bool:
    """Soru metninde açıkça yazılmış bir denklem/fonksiyon var mı? (=, ^, ** veya f(x) gibi)"""
    return bool(re.search(r"=|\^|\*\*|\b[a-zA-Z]\s*\(\s*[a-zA-Z]\s*\)", soru))


def baslangic_noktalari(cevap: dict, kac: int) -> list:
    """Yöntemin istediği sayıda başlangıç noktasını JSON'dan çıkarır (gerekirse aralıktan üretir)."""
    bas = list(cevap.get("baslangic_degerleri") or [])
    ar = list(cevap.get("aralik") or [])
    if len(bas) >= kac:
        return bas[:kac]
    if len(ar) == 2:
        a, b = ar
        aday = {1: [a], 2: [a, b], 3: [a, (a + b) / 2, b]}[kac]
        return (bas + [x for x in aday if x not in bas])[:kac]
    return bas


def coz(cevap: dict):
    """JSON'u koda çevirir, uygun yöntemi çalıştırır. (sonuç, fonksiyon, hata mesajı) döndürür."""
    try:
        ifade = ifadeyi_coz(cevap["fonksiyon"])
    except (ValueError, KeyError) as hata:
        return None, None, f"İFADE HATASI: {hata}"
    degiskenler = degiskenleri_bul(ifade)
    if len(degiskenler) != 1:
        return None, None, f"MODEL HATASI: tek değişken bekleniyordu, bulunan: {degiskenler}"
    x = degiskenler[0]
    f = fonksiyona_cevir(ifade, x)

    yontem = cevap.get("yontem")
    tol = cevap.get("tolerans") or 1e-4
    max_iter = cevap.get("max_iter") or 100
    print(f"   Kodun çözdüğü ifade: {ifade} = 0   (değişken: {x})")

    if yontem in ("bisection", "regula_falsi"):
        ar = list(cevap.get("aralik") or []) or baslangic_noktalari(cevap, 2)
        if len(ar) != 2:
            return None, f, "EKSİK BİLGİ: bu yöntem için [a, b] aralığı gerekli."
        fonk = bisection if yontem == "bisection" else regula_falsi
        return fonk(f, min(ar), max(ar), tol=tol, max_iter=max_iter), f, ""
    if yontem == "secant":
        p = baslangic_noktalari(cevap, 2)
        if len(p) != 2:
            return None, f, "EKSİK BİLGİ: secant için iki başlangıç değeri gerekli."
        return secant(f, p[0], p[1], tol=tol, max_iter=max_iter), f, ""
    if yontem == "newton_raphson":
        p = baslangic_noktalari(cevap, 1)
        if len(p) != 1:
            return None, f, "EKSİK BİLGİ: Newton için bir başlangıç değeri gerekli."
        turev = turev_al(ifade, x)
        print(f"   Türev (SymPy): {turev}")
        return newton_raphson(f, fonksiyona_cevir(turev, x), p[0], tol=tol, max_iter=max_iter), f, ""
    if yontem == "muller":
        p = baslangic_noktalari(cevap, 3)
        if len(p) != 3:
            return None, f, "EKSİK BİLGİ: Müller için üç başlangıç değeri gerekli."
        return muller(karmasik_fonksiyona_cevir(ifade, x), *p, tol=tol, max_iter=max_iter), f, ""
    return None, f, f"YÖNTEM HATASI: '{yontem}' tanınmıyor."


def goster(soru: str):
    print(f"\n⏳ {MODEL} soruyu yorumluyor...")
    try:
        cevap, sure = modele_sor(soru)
    except (requests.RequestException, json.JSONDecodeError) as hata:
        print(f"❌ LLM HATASI: {hata}")
        return
    print(f"1) MODELİN ÇIKARDIĞI BİLGİLER ({sure:.1f} sn)")
    print("   " + json.dumps(cevap, ensure_ascii=False))

    # Kontrol 1: soru türü (modelin kendi sınıflandırması)
    tur = cevap.get("soru_turu")
    if tur == "matematik_degil":
        try:
            print(f"💬 {serbest_cevap(soru)}")
        except requests.RequestException as hata:
            print(f"⛔ Bu bir matematik sorusu değil. (Serbest cevap alınamadı: {hata})")
        return
    if tur != "kok_bulma":
        aciklama = {"baska_matematik": "Bu bir matematik sorusu ama kök bulma değil; bu tür sorular henüz desteklenmiyor.",
                    "matematik_degil": "Bu bir matematik sorusu değil."}.get(tur, f"Bilinmeyen soru türü: {tur}")
        print(f"⛔ ÇÖZÜLMEDİ: {aciklama}")
        return
    # Kontrol 2: kaynak kontrolü (kodla, modelden bağımsız)
    uyari = kaynak_kontrolu(soru, cevap)
    if uyari:
        if not acik_ifade_var_mi(soru):
            print(f"⛔ ÇÖZÜLMEDİ: {uyari}")
            return
        print(f"⚠ {uyari}\n⚠ Uydurulan değerler yok sayıldı; aralığı kod arayacak.")
        cevap = {**cevap, "aralik": [], "baslangic_degerleri": []}

    print("2) KODUN ÇÖZÜMÜ")
    if not cevap.get("aralik") and not cevap.get("baslangic_degerleri"):
        cozumleri_tara(cevap)
        return
    sonuc, f, hata = coz(cevap)
    if hata:
        print(f"❌ {hata}")
        return
    sonucu_yazdir(sonuc, f)


def cozumleri_tara(cevap: dict):
    """Aralık/başlangıç verilmemişse: kod işaret değişimlerini tarar, her aralıkta yöntemi çalıştırır."""
    try:
        ifade = ifadeyi_coz(cevap["fonksiyon"])
    except (ValueError, KeyError) as hata:
        print(f"❌ İFADE HATASI: {hata}")
        return
    degiskenler = degiskenleri_bul(ifade)
    if len(degiskenler) != 1:
        print(f"❌ MODEL HATASI: tek değişken bekleniyordu, bulunan: {degiskenler}")
        return
    alt, ust, adim = TARAMA_BOLGESI
    araliklar = isaret_degisimi_tara(fonksiyona_cevir(ifade, degiskenler[0]), alt, ust, adim)
    print(f"   Soruda aralık/başlangıç değeri yok. VARSAYIM: [{alt:g}, {ust:g}] bölgesi {adim:g} adımla tarandı.")
    if not araliklar:
        print(f"⛔ Bu bölgede işaret değişimi bulunamadı: gerçel kök yok ya da bölge dışında "
              "(çift katlı kökler işaret değiştirmez).")
        return
    print(f"   {len(araliklar)} aday aralık bulundu (işaret değişimi veya tam kök): "
          + ", ".join(f"[{a:.4g}, {b:.4g}]" for a, b in araliklar))
    for i, (a, b) in enumerate(araliklar, 1):
        print(f"\n   --- Kök {i}: [{a:.4g}, {b:.4g}] aralığında ---")
        if a == b:
            print(f"   Tarama noktası tam kök: x = {a:.10g}")
            continue
        sonuc, f, hata = coz({**cevap, "aralik": [a, b], "baslangic_degerleri": []})
        if hata:
            print(f"❌ {hata}")
            continue
        sonucu_yazdir(sonuc, f)


def sonucu_yazdir(sonuc, f):
    tablo_yazdir(sonuc, basamak=7)
    print("3) SONUÇ VE DOĞRULAMA")
    durum = "✓ YAKINSADI" if sonuc.yakinsadi else "✗ YAKINSAMADI"
    print(f"   {durum}: {sonuc.durma_nedeni}")
    if sonuc.yakinsadi and sonuc.deger is not None and not isinstance(sonuc.deger, complex):
        print(f"   Kök ≈ {sonuc.deger:.10g}   |f(kök)| = {abs(f(sonuc.deger)):.2e}   "
              f"({len(sonuc.iterasyonlar)} iterasyon, {sonuc.fonksiyon_degerlendirme} değerlendirme)")
    elif sonuc.deger is not None:
        print(f"   Son değer: {sonuc.deger}")
    for u in sonuc.uyarilar:
        print(f"   ⚠ {u}")


if __name__ == "__main__":
    print(f"Model: {MODEL}.  Kök bulma sorunu yaz (çıkmak için boş bırakıp Enter).")
    print("Örnek: x^3 - 2x - 5 = 0 denkleminin kökünü x0 = 2 alarak Newton-Raphson ile bulunuz.")
    while True:
        soru = input("\nSoru: ").strip()
        if not soru:
            break
        goster(soru)