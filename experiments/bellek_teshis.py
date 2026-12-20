"""Bellek teşhisi: RAM'i hangi süreç büyütüyor ve model her soruda boşaltılırsa ne oluyor?

Deney 1'de RAM, uzun cevaplar üretildikçe soru soru arttı (Qwen: 0.8 GB → 7 GB). Bu betik:
  A) Model bellekteyken 4 farklı uzun soru sorar; her sorudan sonra her sürecin RAM'ini (USS) yazar.
  B) Aynı soruyu 3 kez sorar (model bellekte kalarak) → cevaplar aynı mı?
  C) Aynı soruyu 3 kez sorar, her seferinde modeli BOŞALTIP yeniden yükleyerek → RAM ve cevaplar.

Kullanım:  python -m experiments.bellek_teshis
Yaklaşık 3-5 dakika sürer.
"""
import hashlib
import json
import time
from pathlib import Path

import psutil

from experiments import measure
from pipeline import llm
from pipeline.yalin import NUM_PREDICT, YALIN_TALIMATI

MODEL = "qwen3:1.7b-q4_K_M"
MIB = 2 ** 20


def surec_tablosu():
    satirlar = []
    for p in measure.ilgili_surecler():
        try:
            satirlar.append((p.name(), p.pid, p.memory_full_info().uss / MIB))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return sorted(satirlar)


def yaz(baslik):
    t = surec_tablosu()
    print(f"   {baslik}: " + ", ".join(f"{ad}={uss:.0f}" for ad, _, uss in t) +
          f"  | TOPLAM {sum(u for *_, u in t):.0f} MiB")


def sor(soru):
    cevap, k = llm.metin_sor(MODEL, YALIN_TALIMATI, soru, num_predict=NUM_PREDICT)
    return hashlib.md5(cevap.encode()).hexdigest()[:8], k


def main():
    sorular = [s["soru"] for s in json.loads(Path("sorular/soru_seti.json").read_text(encoding="utf-8"))["sorular"]]
    print("Bellekteki modeller boşaltılıyor...")
    measure.tum_modelleri_bosalt()
    yaz("başlangıç (model yok)")

    print("\nA) Model bellekte kalıyor, 4 farklı soru:")
    for i, soru in enumerate(sorular[:4], 1):
        h, k = sor(soru)
        yaz(f"{i}. soru sonrası ({k['cikti_token']} token)")

    print("\nB) Aynı soru 3 kez, model bellekte kalıyor:")
    for i in range(3):
        h, k = sor(sorular[0])
        print(f"   tekrar {i + 1}: cevap özeti {h}, {k['cikti_token']} token")
    yaz("B sonrası")

    print("\nC) Aynı soru 3 kez, HER SEFERİNDE model boşaltılıp yeniden yükleniyor:")
    for i in range(3):
        measure.tum_modelleri_bosalt()
        t = time.perf_counter()
        h, k = sor(sorular[0])
        print(f"   tekrar {i + 1}: cevap özeti {h}, {k['cikti_token']} token, yükleme {k['yukleme_sn']:.2f} sn, "
              f"toplam {time.perf_counter() - t:.1f} sn")
        yaz(f"   C{i + 1} sonrası")

    measure.tum_modelleri_bosalt()
    yaz("\nson (model boşaltıldı)")
    print("\nBu çıktının tamamını kopyalayıp gönderin.")


if __name__ == "__main__":
    main()
