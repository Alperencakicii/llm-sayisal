"""Ders notlarını okuyup küçük parçalara (chunk) böler.

Desteklenen dosyalar (bilgi/ klasöründe):
  .md / .txt : '## ' başlıklarına göre bölünür (her başlık bir parça)
  .pdf       : sayfa sayfa okunur (PyMuPDF), uzun sayfalar paragraflara göre bölünür

Her parça: {"id", "kaynak" (dosya adı), "konu" (dosyanın ana başlığı), "baslik" (bölüm), "metin"}.
"""
import re
from pathlib import Path

BILGI_KLASORU = Path(__file__).resolve().parent.parent / "bilgi"
EN_UZUN = 900          # karakter; daha uzun PDF parçaları bölünür


def _md_parcala(yol: Path) -> list:
    metin = yol.read_text(encoding="utf-8")
    metin = re.sub(r"<!--.*?-->", "", metin, flags=re.DOTALL)      # yorumları at
    ust = re.search(r"^# (.+)$", metin, re.MULTILINE)
    ust_baslik = ust.group(1).strip() if ust else yol.stem
    parcalar = []
    for blok in re.split(r"^## ", metin, flags=re.MULTILINE)[1:]:
        baslik, _, govde = blok.partition("\n")
        govde = " ".join(govde.split())
        if govde:
            parcalar.append({"kaynak": yol.name, "konu": ust_baslik, "baslik": baslik.strip(), "metin": govde})
    return parcalar


def _pdf_parcala(yol: Path) -> list:
    try:
        import fitz                                   # PyMuPDF (requirements.txt: pymupdf)
    except ImportError:
        print(f"   (uyarı: PyMuPDF yok, {yol.name} atlandı)")
        return []
    parcalar = []
    with fitz.open(yol) as belge:
        for no, sayfa in enumerate(belge, 1):
            metin = " ".join(sayfa.get_text().split())
            if not metin:
                continue
            # uzun sayfayı cümle sınırlarından yaklaşık EN_UZUN karakterlik parçalara böl
            cumleler, parca, sira = re.split(r"(?<=[.!?])\s+", metin), "", 1
            for c in cumleler:
                if parca and len(parca) + len(c) > EN_UZUN:
                    parcalar.append({"kaynak": yol.name, "konu": yol.stem, "baslik": f"sayfa {no} ({sira})",
                                     "metin": parca})
                    parca, sira = "", sira + 1
                parca = f"{parca} {c}".strip()
            if parca:
                parcalar.append({"kaynak": yol.name, "konu": yol.stem, "baslik": f"sayfa {no} ({sira})",
                                 "metin": parca})
    return parcalar


def dosyalar(klasor: Path = BILGI_KLASORU) -> list:
    return sorted(p for p in klasor.glob("*") if p.suffix.lower() in (".md", ".txt", ".pdf"))


def belgeleri_yukle(klasor: Path = BILGI_KLASORU) -> list:
    parcalar = []
    for yol in dosyalar(klasor):
        parcalar += _pdf_parcala(yol) if yol.suffix.lower() == ".pdf" else _md_parcala(yol)
    for i, p in enumerate(parcalar):
        p["id"] = i
    return parcalar
