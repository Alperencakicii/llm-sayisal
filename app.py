"""Sistemin ana programı: Türkçe soruyu alır, çözer ve PDF cevap kâğıdı üretir.

Kullanım:
    python app.py                         (etkileşimli: soruları tek tek yaz)
    python app.py "soru metni"            (tek soru)
    python app.py --model llama3.2:3b-instruct-q4_K_M "soru"
    python app.py --acma "soru"           (PDF otomatik açılmasın; deneylerde kullanılır)
    python app.py --ragsiz "soru"         (ders notları kullanılmasın)
    python app.py --yalin "soru"          (YALIN MODEL: not yok, hesaplama motoru yok; model kendisi çözer.
                                           Deneylerdeki 1. koşul. PDF yerine cikti/ altına .txt yazılır)
Seçenekler birlikte kullanılabilir: python app.py --acma --model gemma3:1b-it-q4_K_M "soru"
"""
import datetime
import os
import sys
from pathlib import Path

from pdfgen.sheet import cevap_kagidi_olustur
from pipeline.solve import coz
from pipeline.yalin import yalin_coz

VARSAYILAN_MODEL = "qwen3:1.7b-q4_K_M"


def pdf_ac(yol: Path) -> None:
    """PDF'i bilgisayarın varsayılan PDF programıyla açar (Windows). Açılamazsa sessizce geçer."""
    try:
        if sys.platform.startswith("win"):
            os.startfile(yol)          # noqa: S606 - yalnızca kendi ürettiğimiz dosya
    except OSError as hata:
        print(f"   (PDF otomatik açılamadı: {hata})")


def tek_soru(soru: str, model: str, ac: bool = True, rag: bool = True) -> None:
    print(f"\n⏳ {model} soruyu yorumluyor..." + ("" if rag else "  (RAG kapalı)"))
    kagit, mesaj, kayit = coz(soru, model, rag=rag)
    print(mesaj)
    if kagit is not None:
        ad = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        yol = cevap_kagidi_olustur(kagit, Path("cikti") / f"{ad}_cevap.pdf")
        print(f"📄 PDF: {yol.resolve()}")
        if ac:
            pdf_ac(yol.resolve())
    for a in kayit.get("asamalar", []):
        print(f"   [{a['asama']}] {a['sure_sn']} sn  {a['ham_cevap'][:160]}")


def tek_soru_yalin(soru: str, model: str) -> None:
    """Yalın koşul: modelin kendi çözümü, hiçbir düzeltme yapılmadan gösterilir ve kaydedilir."""
    print(f"\n⏳ {model} soruyu KENDİ BAŞINA çözüyor (not yok, hesaplama motoru yok)...")
    cevap, kayit = yalin_coz(soru, model)
    if "hata" in kayit:
        print(f"✗ {kayit['hata']}")
        return
    print("\n" + "─" * 70 + "\n" + cevap + "\n" + "─" * 70)
    s, a = kayit["sonuc"], kayit["asamalar"][0]
    print(f"🔎 SONUÇ satırı: {s['sonuc_satiri'] or '(yok: model istenen biçimde bitirmedi)'}")
    print(f"   çıkarılan sayılar: {s['sayilar']}")
    if s["yarim_kaldi"]:
        print("   ⚠ cevap çıktı sınırına ulaştı (yarım kalmış olabilir)")
    print(f"   süre: {a['sure_sn']} sn (yükleme {a['yukleme_sn']:.2f} sn, üretim {a['uretim_sn']:.2f} sn), "
          f"{a['cikti_token']} token")
    Path("cikti").mkdir(exist_ok=True)
    ad = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    yol = Path("cikti") / f"{ad}_yalin_{model.split(':')[0]}.txt"
    yol.write_text(f"Model: {model}\nKoşul: yalın (RAG yok, hesaplama motoru yok)\nSoru: {soru}\n\n{cevap}\n",
                   encoding="utf-8")
    print(f"📄 Metin: {yol.resolve()}")


def main(argv):
    model, ac, rag, yalin = VARSAYILAN_MODEL, True, True, False
    while argv and argv[0].startswith("--"):
        if argv[0] == "--acma":
            ac, argv = False, argv[1:]
        elif argv[0] == "--ragsiz":
            rag, argv = False, argv[1:]
        elif argv[0] == "--yalin":
            yalin, argv = True, argv[1:]
        elif argv[0] == "--model" and len(argv) >= 2:
            model, argv = argv[1], argv[2:]
        else:
            print(f"Bilinmeyen seçenek: {argv[0]}")
            return

    def calistir(soru):
        if yalin:
            tek_soru_yalin(soru, model)
        else:
            tek_soru(soru, model, ac, rag)

    if argv:
        calistir(" ".join(argv))
        return
    kip = "YALIN (not ve hesaplama motoru yok)" if yalin else f"tam sistem, RAG {'açık' if rag else 'kapalı'}"
    print(f"Model: {model}. Kip: {kip}. Soru yaz (çıkmak için boş bırakıp Enter).")
    while True:
        soru = input("\nSoru: ").strip()
        if not soru:
            break
        calistir(soru)


if __name__ == "__main__":
    main(sys.argv[1:])
