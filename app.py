"""Sistemin ana programı: Türkçe soruyu alır, çözer ve PDF cevap kâğıdı üretir.

Kullanım:
    python app.py                         (etkileşimli: soruları tek tek yaz)
    python app.py "soru metni"            (tek soru)
    python app.py --model llama3.2:3b-instruct-q4_K_M "soru"
    python app.py --acma "soru"           (PDF otomatik açılmasın; deneylerde kullanılır)
    python app.py --ragsiz "soru"         (ders notları kullanılmasın; deneylerdeki RAG'sız koşul)
Seçenekler birlikte kullanılabilir: python app.py --acma --ragsiz --model gemma3:1b-it-q4_K_M "soru"
"""
import datetime
import os
import sys
from pathlib import Path

from pdfgen.sheet import cevap_kagidi_olustur
from pipeline.solve import coz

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


def main(argv):
    model, ac, rag = VARSAYILAN_MODEL, True, True
    while argv and argv[0].startswith("--"):
        if argv[0] == "--acma":
            ac, argv = False, argv[1:]
        elif argv[0] == "--ragsiz":
            rag, argv = False, argv[1:]
        elif argv[0] == "--model" and len(argv) >= 2:
            model, argv = argv[1], argv[2:]
        else:
            print(f"Bilinmeyen seçenek: {argv[0]}")
            return
    if argv:
        tek_soru(" ".join(argv), model, ac, rag)
        return
    print(f"Model: {model}. RAG: {'açık' if rag else 'kapalı'}. Soru yaz (çıkmak için boş bırakıp Enter).")
    while True:
        soru = input("\nSoru: ").strip()
        if not soru:
            break
        tek_soru(soru, model, ac, rag)


if __name__ == "__main__":
    main(sys.argv[1:])
