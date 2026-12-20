"""Karşılaştırmalı deney: 3 model × 2 koşul × ortak soru kümesi × tekrar.

Yönerge (s.3): "En az 3 model × 2 koşul × 15 soruluk sonuç kaydı tutulmalıdır ... başarı adedi/toplam soru,
süre, tepe RAM/VRAM ve başarısızlık türü sunulmalıdır. Süreler en az üç tekrarla ölçülmeli; yükleme süresi
ile model yüklendikten sonraki çözüm süresi ayrılmalıdır."

Koşullar:
  yalin : RAG ve hesaplama motoru YOK; model soruyu kendisi çözer (pipeline/yalin.py)
  tam   : ortak altyapı: LLM yorumlar + RAG + hesaplama motoru + doğrulama + PDF (pipeline/solve.py)

Kullanım (proje klasöründe):
  python -m experiments.deney                                  (hepsi: 3 model, 2 koşul, 3 tekrar)
  python -m experiments.deney --tekrar 1 --sorular I1,K1,D1    (kısa pilot)
  python -m experiments.deney --modeller qwen3:1.7b-q4_K_M --kosullar tam
  python -m experiments.deney --set gorulmemis                 (görülmemiş küme 1; düzeltmelerden sonra "görülmüş")
  python -m experiments.deney --set gorulmemis2                (görülmemiş küme 2: son genelleme ölçümü)

Çıktılar: deneyler/<tarih_saat>/
  sonuclar.csv      her çalıştırma bir satır (model, koşul, soru, tekrar, doğru mu, süreler, tepe RAM/VRAM ...)
  model_yukleme.csv her model için soğuk yükleme süresi ve bellek
  ozet.csv          model × koşul: başarı adedi/toplam, ortalama süre, tepe bellek
  ham/              her çalıştırmanın ham kaydı (LLM cevapları dahil, JSON)
  pdf/              tam sistemin 1. tekrar PDF cevap kâğıtları
Her satır yazıldığı anda diske kaydedilir; deney yarıda kesilirse o ana kadarki sonuçlar kaybolmaz.

Bellek: her çalıştırmadan ÖNCE model boşaltılır ve yeniden yüklenir (bkz. pipeline/llm.py, bellek teşhisi).
Böylece RAM bir önceki sorunun cevabıyla büyümez ve tekrarlar birebir aynı başlangıçtan çalışır.
Ölçüm bu yüklemeyi de kapsar (tepe RAM/VRAM modelin kendisini içerir); süre ise ikiye ayrılır:
  onyukleme_sn : modelin yeniden yüklenmesi
  duvar_sure_sn: model yüklendikten sonraki çözüm süresi (yönergenin istediği ayrım)
Eski davranış (model bellekte kalsın) için: --bosaltmadan
"""
import csv
import datetime
import hashlib
import json
import platform
import statistics
import sys
import time
import traceback
from pathlib import Path

from experiments import measure
from experiments.degerlendir import puanla, tam_sistem_cevabi, yalin_cevabi
from pipeline import llm
from pipeline.solve import coz
from pipeline.yalin import yalin_coz

MODELLER = ["qwen3:1.7b-q4_K_M", "gemma3:1b-it-q4_K_M", "llama3.2:3b-instruct-q4_K_M"]
KOSULLAR = ["yalin", "tam"]
SINIR_MIB = 4096
SORU_DOSYASI = Path("sorular/soru_seti.json")
SORU_SETLERI = {"gelistirme": Path("sorular/soru_seti.json"), "gorulmemis": Path("sorular/gorulmemis_set.json"),
                "gorulmemis2": Path("sorular/gorulmemis2_set.json")}
ALANLAR = ["model", "kosul", "soru_id", "konu", "turler", "tekrar", "dogru", "dogru_kalem", "toplam_kalem",
           "kalem_durumlari", "basarisizlik_turu", "onyukleme_sn", "duvar_sure_sn", "llm_sure_sn", "yukleme_sn", "uretim_sn",
           "cikti_token", "tepe_vram_mib", "eklenen_vram_mib", "tepe_ram_rss_mib", "tepe_ram_uss_mib",
           "sinir_asildi", "sinif_turu", "cevap_ozeti", "ham_kayit"]


def klasorun_soru_dosyasi(klasor) -> Path:
    """Bir deney klasörünün kullandığı soru dosyası (ayarlar.json'dan; eski deneylerde geliştirme kümesi)."""
    try:
        ayar = json.loads((Path(klasor) / "ayarlar.json").read_text(encoding="utf-8"))
        return SORU_SETLERI.get(ayar.get("set", "gelistirme"), SORU_DOSYASI)
    except (OSError, ValueError):
        return SORU_DOSYASI


def secenekler(argv):
    s = {"modeller": MODELLER, "kosullar": KOSULLAR, "tekrar": 3, "sorular": None, "kavram": False,
         "bosalt": True, "set": "gelistirme"}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--kavram":
            s["kavram"], i = True, i + 1
            continue
        if a == "--bosaltmadan":
            s["bosalt"], i = False, i + 1
            continue
        if i + 1 >= len(argv):
            raise SystemExit(f"{a} için değer eksik")
        d = argv[i + 1]
        if a == "--modeller":
            s["modeller"] = d.split(",")
        elif a == "--kosullar":
            s["kosullar"] = d.split(",")
        elif a == "--tekrar":
            s["tekrar"] = int(d)
        elif a == "--sorular":
            s["sorular"] = d.split(",")
        elif a == "--set":
            if d not in SORU_SETLERI:
                raise SystemExit(f"--set şunlardan biri olmalı: {', '.join(SORU_SETLERI)}")
            s["set"] = d
        else:
            raise SystemExit(f"Bilinmeyen seçenek: {a}")
        i += 2
    return s


def _guvenli(fonk, *a, varsayilan=None, **k):
    try:
        return fonk(*a, **k)
    except Exception:                      # Ollama kapalıysa / nvidia-smi yoksa deney durmasın
        return varsayilan


def basarisizlik_turu(kosul, puan, kayit, konu):
    """Yanlış çalıştırmanın türü (rapordaki 'başarısızlık türü' sütunu)."""
    if puan["dogru"]:
        return ""
    if "hata" in kayit:
        return "kod_hatasi" if str(kayit["hata"]).startswith("KOD HATASI") else "llm_hatasi"
    if kayit.get("kod_hatalari"):
        return "kod_hatasi"
    if kosul == "yalin":
        s = kayit.get("sonuc", {})
        if s.get("yarim_kaldi"):
            return "cikti_siniri"
        if not s.get("sonuc_satiri_var"):
            return "bicim_sonuc_satiri_yok"
        return "yanlis_sonuc" if puan["dogru_kalem"] == 0 else "kismen_dogru"
    tur = kayit.get("_sinif_turu")
    if tur and tur != konu:
        return f"siniflandirma ({tur})"
    durumlar = [k["durum"] for k in puan["kalemler"]]
    if all(d == "yok" for d in durumlar):
        return "cozulemedi_veya_sik_eksik"
    if "yok" in durumlar:
        return "sik_eksik"
    return "yanlis_sonuc" if puan["dogru_kalem"] == 0 else "kismen_dogru"


def _sinif_turu(kayit):
    """Sistemin kullandığı konu (kod düzeltmesi dahil). Eski kayıtlarda modelin sınıflandırması."""
    if kayit.get("konu"):
        return kayit["konu"]
    for a in kayit.get("asamalar", []):
        if a.get("asama") == "siniflandirma":
            try:
                return json.loads(a.get("ham_cevap", "{}")).get("soru_turu")
            except (json.JSONDecodeError, TypeError):
                return None
    return None


def _llm_toplam(kayit, alan):
    return round(sum(float(a.get(alan) or 0) for a in kayit.get("asamalar", [])), 3)


def calistir(model, kosul, soru, tekrar, klasor, bosalt=True):
    """Tek çalıştırma: (modeli boşalt) → ölç: yükle, çöz → puanla. CSV satırı (dict) döndürür."""
    ham = klasor / "ham"
    kagit, onyukleme = None, 0.0
    if bosalt:
        llm.modelleri_bosalt()
    with measure.TepeOlcer(aralik=0.25) as olcer:
        if bosalt:
            onyukleme = _guvenli(llm.onyukle, model, varsayilan=0.0) or 0.0
        t0 = time.perf_counter()
        try:
            if kosul == "yalin":
                cevap_metni, kayit = yalin_coz(soru["soru"], model, log_klasoru=ham)
                cevap = yalin_cevabi(cevap_metni, kayit.get("sonuc", {}).get("sonuc_satiri", ""))
                ozet = kayit.get("sonuc", {}).get("sonuc_satiri", "") or cevap_metni[-150:]
            else:
                kagit, mesaj, kayit = coz(soru["soru"], model, log_klasoru=ham, rag=True)
                cevap = tam_sistem_cevabi(kagit)
                ozet = mesaj
        except Exception as hata:                                   # beklenmeyen hata da bir sonuçtur
            kayit, cevap, ozet = {"hata": f"{type(hata).__name__}: {hata}",
                                  "iz": traceback.format_exc()}, {}, ""
        duvar = time.perf_counter() - t0
    kayit["_sinif_turu"] = _sinif_turu(kayit)
    puan = puanla(soru["beklenen"], cevap)
    o = olcer.ozet()

    if kagit is not None and tekrar == 1:
        from pdfgen.sheet import cevap_kagidi_olustur
        _guvenli(cevap_kagidi_olustur, kagit, klasor / "pdf" / f"{model.split(':')[0]}_{soru['id']}.pdf")

    ad = f"{model.replace(':', '_')}_{kosul}_{soru['id']}_t{tekrar}.json"
    (ham / ad).write_text(json.dumps({"soru": soru, "kayit": kayit, "cevap": _cevap_kaydi(cevap),
                                      "puan": puan, "olcum": o, "onyukleme_sn": onyukleme},
                                     ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return {
        "model": model, "kosul": kosul, "soru_id": soru["id"], "konu": soru["konu"],
        "turler": "+".join(soru["turler"]), "tekrar": tekrar, "dogru": int(puan["dogru"]),
        "dogru_kalem": puan["dogru_kalem"], "toplam_kalem": puan["toplam_kalem"],
        "kalem_durumlari": " ".join(f"{k['sik'] or '-'}:{k['durum']}" for k in puan["kalemler"]),
        "basarisizlik_turu": basarisizlik_turu(kosul, puan, kayit, soru["konu"]),
        "onyukleme_sn": round(onyukleme, 3), "duvar_sure_sn": round(duvar, 3), "llm_sure_sn": _llm_toplam(kayit, "sure_sn"),
        "yukleme_sn": _llm_toplam(kayit, "yukleme_sn"), "uretim_sn": _llm_toplam(kayit, "uretim_sn"),
        "cikti_token": int(_llm_toplam(kayit, "cikti_token")),
        "tepe_vram_mib": o["tepe_vram_mib"], "eklenen_vram_mib": o["eklenen_vram_mib"],
        "tepe_ram_rss_mib": o["tepe_ram_rss_mib"], "tepe_ram_uss_mib": o["tepe_ram_uss_mib"],
        "sinir_asildi": int(o["tepe_ram_uss_mib"] > SINIR_MIB or o["eklenen_vram_mib"] > SINIR_MIB),
        "sinif_turu": kayit.get("_sinif_turu") or "", "cevap_ozeti": " ".join(str(ozet).split())[:200],
        "ham_kayit": str(Path("ham") / ad),
    }


def _cevap_kaydi(cevap):
    """Puanlanan cevap (şık → metin + sayılar) ham kayda yazılır; puanlama değişirse yeniden puanlanabilir.
    JSON'da anahtar None olamadığı için şıksız cevap "-" ile yazılır."""
    return {("-" if k is None else k): v for k, v in cevap.items()}


def model_yukle(model):
    """Soğuk başlangıç: bütün modelleri boşalt, küçük bir istekle modeli yükle; süre ve belleği ölç."""
    _guvenli(measure.tum_modelleri_bosalt)
    with measure.TepeOlcer(aralik=0.25) as olcer:
        _, k = llm.metin_sor(model, "Tek kelimeyle cevap ver.", "Merhaba", num_predict=5)
        rapor = _guvenli(measure.ollama_raporu, varsayilan={}) or {}
    o = olcer.ozet()
    boyut, vram = rapor.get(model, (0, 0))
    return {"model": model, "yukleme_sn": round(k["yukleme_sn"], 3), "ilk_istek_sn": k["sure_sn"],
            "ollama_toplam_mib": round(boyut), "ollama_vram_mib": round(vram),
            "tepe_vram_mib": o["tepe_vram_mib"], "eklenen_vram_mib": o["eklenen_vram_mib"],
            "tepe_ram_rss_mib": o["tepe_ram_rss_mib"], "tepe_ram_uss_mib": o["tepe_ram_uss_mib"]}


def ozet_yaz(satirlar, yol):
    gruplar = {}
    for s in satirlar:
        gruplar.setdefault((s["model"], s["kosul"]), []).append(s)
    ozet = []
    for (model, kosul), ss in gruplar.items():
        ilk = [s for s in ss if s["tekrar"] == 1]          # doğruluk: 1. tekrar (temperature=0 → tekrarlar aynı)
        sureler = [s["duvar_sure_sn"] for s in ss]
        tutarsiz = len({(s["soru_id"], s["dogru"]) for s in ss}) - len({s["soru_id"] for s in ss})
        ozet.append({"model": model, "kosul": kosul, "dogru": sum(s["dogru"] for s in ilk), "toplam": len(ilk),
                     "dogru_kalem": sum(s["dogru_kalem"] for s in ilk), "toplam_kalem": sum(s["toplam_kalem"] for s in ilk),
                     "ort_sure_sn": round(statistics.mean(sureler), 2),
                     "std_sure_sn": round(statistics.stdev(sureler), 2) if len(sureler) > 1 else 0,
                     "tepe_vram_mib": max(s["tepe_vram_mib"] for s in ss),
                     "tepe_ram_uss_mib": max(s["tepe_ram_uss_mib"] for s in ss),
                     "sinir_asimi": sum(s["sinir_asildi"] for s in ss), "tekrarlar_arasi_tutarsiz_soru": tutarsiz})
    with open(yol, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(ozet[0]))
        w.writeheader()
        w.writerows(ozet)
    return ozet


def main(argv):
    s = secenekler(argv)
    soru_dosyasi = SORU_SETLERI[s["set"]]
    ham_metin = soru_dosyasi.read_text(encoding="utf-8")
    veri = json.loads(ham_metin)
    sorular = veri["sorular"] + (veri["ek_kavram_sorulari"] if s["kavram"] else [])
    if s["sorular"]:
        sorular = [q for q in sorular if q["id"] in s["sorular"]]
    klasor = Path("deneyler") / (datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                                 + ("" if s["set"] == "gelistirme" else f"_{s['set']}"))
    (klasor / "ham").mkdir(parents=True)
    (klasor / "pdf").mkdir()
    toplam = len(s["modeller"]) * len(s["kosullar"]) * len(sorular) * s["tekrar"]
    (klasor / "ayarlar.json").write_text(json.dumps(
        {**s, "soru_dosyasi": str(soru_dosyasi), "soru_dosyasi_sha256": hashlib.sha256(ham_metin.encode("utf-8")).hexdigest(),
         "soru_sayisi": len(sorular), "llm_ayarlari": llm.SECENEKLER, "python": sys.version,
         "platform": platform.platform(), "baslangic": datetime.datetime.now().isoformat(timespec="seconds")},
        ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Deney: {len(s['modeller'])} model × {len(s['kosullar'])} koşul × {len(sorular)} soru × "
          f"{s['tekrar']} tekrar = {toplam} çalıştırma → {klasor}")

    yukleme, satirlar, n = [], [], 0
    csv_dosya = open(klasor / "sonuclar.csv", "w", newline="", encoding="utf-8-sig")
    yazici = csv.DictWriter(csv_dosya, fieldnames=ALANLAR)
    yazici.writeheader()
    try:
        for model in s["modeller"]:
            print(f"\n=== {model}: soğuk yükleme ölçülüyor...")
            try:
                y = model_yukle(model)
            except Exception as hata:
                print(f"   ✗ model yüklenemedi: {hata} → bu model atlanıyor")
                continue
            yukleme.append(y)
            print(f"   yükleme {y['yukleme_sn']} sn, VRAM +{y['eklenen_vram_mib']} MiB, RAM(USS) {y['tepe_ram_uss_mib']} MiB")
            for kosul in s["kosullar"]:
                for soru in sorular:
                    for t in range(1, s["tekrar"] + 1):
                        n += 1
                        satir = calistir(model, kosul, soru, t, klasor, bosalt=s["bosalt"])
                        satirlar.append(satir)
                        yazici.writerow(satir)
                        csv_dosya.flush()                       # yarıda kesilse de kayıt kalsın
                        isaret = "✓" if satir["dogru"] else "✗"
                        print(f"[{n}/{toplam}] {model.split(':')[0]:7} {kosul:5} {soru['id']:3} t{t} {isaret} "
                              f"{satir['dogru_kalem']}/{satir['toplam_kalem']} {satir['duvar_sure_sn']:7.1f} sn  "
                              f"{satir['basarisizlik_turu']}")
    except KeyboardInterrupt:
        print("\n⏹ Kullanıcı durdurdu; o ana kadarki sonuçlar kaydedildi.")
    finally:
        csv_dosya.close()
        if yukleme:
            with open(klasor / "model_yukleme.csv", "w", newline="", encoding="utf-8-sig") as f:
                w = csv.DictWriter(f, fieldnames=list(yukleme[0]))
                w.writeheader()
                w.writerows(yukleme)
        if satirlar:
            ozet = ozet_yaz(satirlar, klasor / "ozet.csv")
            print("\n" + "=" * 92)
            print(f"{'model':30} {'koşul':6} {'doğru':>8} {'kalem':>8} {'ort.süre':>9} {'VRAM':>7} {'RAM(USS)':>9} {'aşım':>5}")
            for o in ozet:
                print(f"{o['model']:30} {o['kosul']:6} {o['dogru']:>3}/{o['toplam']:<4} "
                      f"{o['dogru_kalem']:>3}/{o['toplam_kalem']:<4} {o['ort_sure_sn']:>8.1f}s "
                      f"{o['tepe_vram_mib']:>6} {o['tepe_ram_uss_mib']:>9.0f} {o['sinir_asimi']:>5}")
            print(f"\nSonuçlar: {klasor.resolve()}")
        _guvenli(measure.tum_modelleri_bosalt)


if __name__ == "__main__":
    main(sys.argv[1:])
