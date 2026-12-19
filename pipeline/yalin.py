"""Yalın model koşulu (deneylerdeki 1. koşul): RAG ve hesaplama motoru OLMADAN.

Yönerge: "Her model, önce ortak talimatla RAG ve harici hesaplama desteği olmadan ... değerlendirilmelidir."
Bu modda soru, aşağıdaki ORTAK talimatla doğrudan modele verilir; model bütün hesabı kendisi yapar.
Kod hiçbir hesap yapmaz, cevabı düzeltmez. Yalnızca:
  - modelin ham cevabını, süreleri ve token sayılarını kaydeder,
  - cevabın son 'SONUÇ:' satırındaki sayıları çıkarır (deneyde referans çözümle karşılaştırmak için).
Üç model için talimat ve ayarlar aynıdır (adil karşılaştırma)."""
import datetime
import json
import re
from pathlib import Path

import requests

from . import llm

YALIN_TALIMATI = (
    "Sen sayısal analiz dersinde soru çözen bir asistansın. Aşağıdaki soruyu çöz.\n"
    "- Kullandığın yöntemi ve formülleri yaz, ara adımları ve iterasyonları göster.\n"
    "- Soruda yöntem, tolerans veya adım sayısı verilmişse onlara uy.\n"
    "- Cevabın EN SON satırı şu biçimde olsun: SONUÇ: <bulduğun değer veya değerler>\n"
    "- Soru birden fazla şık içeriyorsa son satırı şöyle yaz: SONUÇ: (a) <değer>; (b) <değer>; ..."
)
NUM_PREDICT = 2048            # çözümler uzun olabilir; 3 model için aynı sınır
SONUC_KALIBI = re.compile(r"SONU[ÇC]\s*[:：]\s*(.+)", re.I)


def isaretli_sayilar(metin: str) -> list:
    """Metindeki sayılar (işaretiyle, sırasıyla). Türkçe ondalık virgül ve 1e-4 / 10^-4 yazımları dahil."""
    metin = re.sub(r"(?<=\d),(?=\d)", ".", metin)
    metin = re.sub(r"(\d)\s*[×x·*]\s*10\s*\^\s*\(?\s*([-+−]?\d+)\s*\)?", r"\1e\2", metin)   # 1.2×10^-4 -> 1.2e-4
    metin = metin.replace("−", "-")
    sayilar = []
    for s in re.findall(r"(?<![\w.])[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", metin):
        try:
            sayilar.append(float(s))
        except ValueError:
            pass
    return sayilar


def sonuc_satiri(cevap: str) -> str:
    """Cevaptaki SON 'SONUÇ:' satırı; yoksa boş metin. (**kalın** işaretleri atılır.)"""
    satirlar = [_latex_temizle(m.group(1)) for m in SONUC_KALIBI.finditer(cevap.replace("**", ""))]
    satirlar = [s for s in satirlar if s]
    return satirlar[-1] if satirlar else ""


def _latex_temizle(metin: str) -> str:
    """'\\boxed{SONUÇ: (a) \\ 0.7424}' gibi LaTeX artıklarını atar; yalnızca okunur metin kalır."""
    metin = re.sub(r"\\(boxed|text|mathrm|approx|quad|,|;|\s)", " ", metin)
    metin = metin.replace("\\", " ").replace("$", " ").replace("{", " ").replace("}", " ")
    return " ".join(metin.split()).strip(" -")


def yalin_coz(soru: str, model: str, log_klasoru="logs") -> tuple:
    """(modelin cevabı, kayıt) döndürür. Hiçbir durumda istisna fırlatmaz."""
    kayit = {"zaman": datetime.datetime.now().isoformat(timespec="seconds"), "kosul": "yalin",
             "model": model, "soru": soru, "talimat": YALIN_TALIMATI,
             "llm_ayarlari": {**llm.SECENEKLER, "num_predict": NUM_PREDICT},
             "dusunme_modu": False if model.startswith("qwen3") else None,   # qwen3'te kapalı (llm.py)
             "rag_acik": False, "hesaplama_motoru": False, "asamalar": []}
    cevap = ""
    try:
        cevap, k = llm.metin_sor(model, YALIN_TALIMATI, soru, num_predict=NUM_PREDICT)
        kayit["asamalar"].append({"asama": "yalin_cevap", **k})
        satir = sonuc_satiri(cevap)
        kayit["sonuc"] = {"sonuc_satiri": satir, "sayilar": isaretli_sayilar(satir),
                          "sonuc_satiri_var": bool(satir),
                          "yarim_kaldi": (k.get("cikti_token") or 0) >= NUM_PREDICT}
    except requests.RequestException as hata:
        kayit["hata"] = f"LLM HATASI: {hata}"
    finally:
        Path(log_klasoru).mkdir(exist_ok=True)
        dosya = Path(log_klasoru) / f"{kayit['zaman'].replace(':', '-')}_{model.replace(':', '_')}_yalin.json"
        dosya.write_text(json.dumps(kayit, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return cevap, kayit
