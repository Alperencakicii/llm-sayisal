"""İlk uçtan uca deneme: Türkçe soru -> LLM (JSON) -> kod (ifade + bisection) -> doğrulama."""
import json
import time

import requests

from json_deneme import MODELLER, SEMA, TALIMAT, URL
from numerics.core import tablo_yazdir
from numerics.expr import degiskenleri_bul, fonksiyona_cevir, ifadeyi_coz
from numerics.roots import bisection

GERCEK_KOK = 2.0945514815423265  # x^3 - 2x - 5 = 0 (bağımsız referans)

SORULAR = [
    {"id": "S1-dogrudan",
     "metin": "f(x) = x^3 - 2x - 5 fonksiyonunun [2, 3] aralığındaki kökünü bisection "
              "yöntemiyle 0,0001 toleransla, en fazla 50 iterasyonda bulunuz.",
     "beklenen": "kok"},
    {"id": "S2-sozel",
     "metin": "Bir küpün hacmi (birim küp), kenar uzunluğunun 2 katından 5 birim fazladır. "
              "Kenar uzunluğu 2 ile 3 birim arasındadır. Kenar uzunluğunu bisection "
              "yöntemiyle 0,0001 toleransla, en fazla 50 iterasyonda bulunuz.",
     "beklenen": "kok"},
    {"id": "S3-uygulanamaz",
     "metin": "x^2 + 1 = 0 denkleminin [-1, 1] aralığındaki kökünü bisection yöntemiyle "
              "0,0001 toleransla, en fazla 50 iterasyonda bulunuz.",
     "beklenen": "uygulanamaz"},
]


def modele_sor(model: str, soru: str) -> tuple[dict, dict]:
    """LLM'e soruyu sorar; (ayrıştırılmış JSON, ham Ollama yanıtı) döndürür."""
    istek = {
        "model": model,
        "messages": [{"role": "system", "content": TALIMAT},
                     {"role": "user", "content": soru}],
        "stream": False,
        "format": SEMA,
        "options": {"temperature": 0, "seed": 42, "num_ctx": 4096},
    }
    if model.startswith("qwen3"):
        istek["think"] = False
    r = requests.post(URL, json=istek, timeout=600)
    r.raise_for_status()
    ham = r.json()
    return json.loads(ham["message"]["content"]), ham


def coz(cevap: dict, ayrinti: bool = False) -> dict:
    """LLM'in JSON'unu koda çevirip yöntemi çalıştırır. Hiçbir durumda çökmez."""
    kayit = {"fonksiyon_ham": cevap.get("fonksiyon"), "durum": "", "kok": None, "iterasyon": 0}
    try:
        ifade = ifadeyi_coz(cevap["fonksiyon"])
    except (ValueError, KeyError) as hata:
        kayit["durum"] = f"İFADE HATASI: {hata}"
        return kayit

    degiskenler = degiskenleri_bul(ifade)
    kayit["ifade"] = str(ifade)
    if len(degiskenler) != 1:
        kayit["durum"] = f"MODEL HATASI: tek değişken bekleniyordu, bulunan: {degiskenler}"
        return kayit

    if cevap.get("yontem") != "bisection":
        kayit["durum"] = f"YÖNTEM: '{cevap.get('yontem')}' henüz kodlanmadı"
        return kayit

    f = fonksiyona_cevir(ifade, degiskenler[0])
    s = bisection(f, cevap["a"], cevap["b"], tol=cevap["tolerans"], max_iter=cevap["max_iter"])
    kayit["kok"], kayit["iterasyon"] = s.deger, len(s.iterasyonlar)
    kayit["durum"] = ("YAKINSADI: " if s.yakinsadi else "YAKINSAMADI: ") + s.durma_nedeni

    if s.yakinsadi:  # doğrulama: artık ve garanti edilen hata sınırı
        son = s.iterasyonlar[-1] if s.iterasyonlar else None
        kayit["artik"] = abs(f(s.deger))
        kayit["hata_siniri"] = son["(b-a)/2"] if son else 0.0
    if ayrinti:
        tablo_yazdir(s, basamak=7)
    return kayit


if __name__ == "__main__":
    ozet = []
    for model in MODELLER:
        print("=" * 78)
        print(model)
        for soru in SORULAR:
            t = time.perf_counter()
            try:
                cevap, ham = modele_sor(model, soru["metin"])
            except (requests.RequestException, json.JSONDecodeError) as hata:
                print(f"  [{soru['id']}] LLM HATASI: {hata}")
                ozet.append((model, soru["id"], "LLM HATASI"))
                continue
            kayit = coz(cevap)
            sure = time.perf_counter() - t

            # Değerlendirme: beklenen davranış gerçekleşti mi?
            if soru["beklenen"] == "kok":
                basarili = kayit["kok"] is not None and abs(kayit["kok"] - GERCEK_KOK) < 1e-3
            else:
                basarili = kayit["durum"].startswith("YAKINSAMADI") and "Uygulanamaz" in kayit["durum"]

            print(f"  [{soru['id']}] {'✅' if basarili else '❌'}  ({sure:.1f} sn)")
            print(f"     LLM fonksiyonu : {kayit['fonksiyon_ham']!r}  ->  kod: {kayit.get('ifade')}")
            print(f"     LLM parametre  : yöntem={cevap.get('yontem')}, a={cevap.get('a')}, "
                  f"b={cevap.get('b')}, tol={cevap.get('tolerans')}, max_iter={cevap.get('max_iter')}")
            print(f"     Sonuç          : {kayit['durum']}")
            if kayit.get("artik") is not None:
                print(f"     Doğrulama      : kök={kayit['kok']:.8f}, |f(kök)|={kayit['artik']:.2e}, "
                      f"hata sınırı={kayit['hata_siniri']:.2e}, gerçek hata="
                      f"{abs(kayit['kok'] - GERCEK_KOK):.2e}")
            ozet.append((model, soru["id"], "✅" if basarili else "❌"))

    print("\n" + "=" * 78 + "\nÖZET")
    for model in MODELLER:
        satir = [d for m, _, d in ozet if m == model]
        print(f"  {model:32s} " + "  ".join(f"{s['id']}:{d}" for s, d in zip(SORULAR, satir)))