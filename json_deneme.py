import json
import time

import requests

from numerics.expr import degiskenleri_bul, esdeger_mi, fonksiyona_cevir, ifadeyi_coz

URL = "http://127.0.0.1:11434/api/chat"
MODELLER = [
    "gemma3:1b-it-q4_K_M",
    "qwen3:1.7b-q4_K_M",
    "llama3.2:3b-instruct-q4_K_M",
]

# Form: "degisken" alanını kaldırdık; değişkeni artık kod buluyor.
SEMA = {
    "type": "object",
    "properties": {
        "yontem": {"type": "string",
                   "enum": ["bisection", "regula_falsi", "secant", "newton_raphson", "muller"]},
        "fonksiyon": {"type": "string"},
        "a": {"type": "number"},
        "b": {"type": "number"},
        "tolerans": {"type": "number"},
        "max_iter": {"type": "integer"},
    },
    "required": ["yontem", "fonksiyon", "a", "b", "tolerans", "max_iter"],
}

TALIMAT = (
    "Sen bir sayısal analiz asistanısın. Verilen problemi oku ve yalnızca istenen "
    "JSON alanlarını doldur. Hiçbir hesap yapma. 'fonksiyon' alanına kökü aranan "
    "fonksiyonun ifadesini yaz."
)

SORU = ("f(x) = x^3 - 2x - 5 fonksiyonunun [2, 3] aralığındaki kökünü bisection "
        "yöntemiyle 0,0001 toleransla, en fazla 50 iterasyonda bulunuz.")

BEKLENEN = {"yontem": "bisection", "fonksiyon": "x**3 - 2*x - 5",
            "a": 2, "b": 3, "tolerans": 0.0001, "max_iter": 50}


def sor(model):
    istek = {
        "model": model,
        "messages": [{"role": "system", "content": TALIMAT},
                     {"role": "user", "content": SORU}],
        "stream": False,
        "format": SEMA,
        "options": {"temperature": 0, "seed": 42, "num_ctx": 4096},
    }
    if model.startswith("qwen3"):
        istek["think"] = False
    t = time.perf_counter()
    r = requests.post(URL, json=istek, timeout=600)
    r.raise_for_status()
    return r.json(), time.perf_counter() - t


def degerlendir(cevap):
    """Modelin JSON cevabını beklenenle karşılaştırır; doğru alan sayısını döndürür."""
    dogru = 0
    for alan, beklenen in BEKLENEN.items():
        gelen = cevap.get(alan)
        if alan == "fonksiyon":
            try:
                esit = esdeger_mi(str(gelen), beklenen)   # matematiksel eşdeğerlik
            except ValueError:
                esit = False
        elif isinstance(beklenen, (int, float)):
            esit = isinstance(gelen, (int, float)) and abs(gelen - beklenen) < 1e-12
        else:
            esit = gelen == beklenen
        dogru += esit
        print(f"  {'✓' if esit else '✗'} {alan:10s} beklenen={beklenen!r:22s} gelen={gelen!r}")

    # Koddan türetilen bilgiler ve uygulanabilirlik kontrolü
    try:
        ifade = ifadeyi_coz(cevap["fonksiyon"])
        degiskenler = degiskenleri_bul(ifade)
        print(f"  → Kodun çözdüğü ifade: {ifade}   değişken(ler): {degiskenler}")
        if len(degiskenler) == 1:
            f = fonksiyona_cevir(ifade, degiskenler[0])
            fa, fb = f(cevap["a"]), f(cevap["b"])
            print(f"  → f(a) = {fa}, f(b) = {fb}   bisection uygulanabilir mi? {fa * fb < 0}")
    except (ValueError, KeyError) as hata:
        print(f"  → İfade çözülemedi: {hata}")
    return dogru


if __name__ == "__main__":
    for model in MODELLER:
        print("=" * 70)
        print(model)
        veri, sure = sor(model)
        metin = veri["message"]["content"]
        print("Ham cevap:", metin)
        try:
            cevap = json.loads(metin)
        except json.JSONDecodeError:
            print("  ❌ Geçerli JSON değil")
            continue
        dogru = degerlendir(cevap)
        print(f"  Skor: {dogru}/{len(BEKLENEN)}   Süre: {sure:.2f} sn "
              f"(yükleme {veri.get('load_duration', 0) / 1e9:.2f} sn)")