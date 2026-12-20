"""Kayıtlı bir deneyin model cevaplarını (Ollama olmadan) GÜNCEL kodla yeniden oynatır.
Model aynı cevapları verseydi yeni kod ne yapardı? Çalıştırma:
    python pilot_tekrar.py deneyler\20261220_103855
Not: model cevapları kayıttan gelir; kod değişince model farklı bir şey sorulmuyorsa sonuç birebir geçerlidir.
"""
import glob, json, sys, tempfile
from pathlib import Path
sys.path.insert(0, ".")
from pipeline import llm, solve
from experiments.degerlendir import puanla, tam_sistem_cevabi

klasor = Path(sys.argv[1])
from experiments.deney import klasorun_soru_dosyasi
SORULAR = {q["id"]: q for q in json.load(open(klasorun_soru_dosyasi(klasor), encoding="utf-8"))["sorular"]}
kuyruk = []

def kayittan_json(model, talimat, mesaj, sema):
    if not kuyruk:
        raise json.JSONDecodeError("kayıtta bu çağrının cevabı yok", "", 0)
    a = kuyruk.pop(0)
    if "cevap" not in a:
        raise json.JSONDecodeError(a.get("hata", "kayıtlı hata"), "", 0)
    return a["cevap"], {k: a.get(k, 0) for k in ("sure_sn", "ham_cevap", "yukleme_sn", "uretim_sn", "girdi_token", "cikti_token")}

llm.json_sor = solve.llm.json_sor = kayittan_json
solve.yontem_notu = lambda sorgu: ""
ozet = {}
for dosya in sorted(glob.glob(str(klasor / "ham" / "*_tam_*_t1.json"))):
    d = json.load(open(dosya, encoding="utf-8"))
    qid = d["soru"]["id"]
    model = d["kayit"].get("model") or Path(dosya).name.split("_tam_")[0].replace("_", ":", 1)
    kuyruk[:] = list(d["kayit"].get("asamalar", []))
    kagit, mesaj, kayit = solve.coz(SORULAR[qid]["soru"], model, log_klasoru=tempfile.mkdtemp(), rag=False)
    p = puanla(SORULAR[qid]["beklenen"], tam_sistem_cevabi(kagit))
    eski = d["puan"]
    o = ozet.setdefault(model.split(":")[0], [0, 0, 0, 0])
    o[0] += eski["dogru"]; o[1] += p["dogru"]; o[2] += eski["dogru_kalem"]; o[3] += p["dogru_kalem"]
    isaret = "  " if p["dogru"] == eski["dogru"] else ("↑ " if p["dogru"] else "↓ ")
    print(f"{isaret}{model.split(':')[0]:9s} {qid}: eski {eski['dogru_kalem']}/{eski['toplam_kalem']} → yeni "
          f"{p['dogru_kalem']}/{p['toplam_kalem']}   {mesaj.splitlines()[0][:110]}")
    if kuyruk:
        print("      (uyarı: kayıtta kullanılmayan", len(kuyruk), "cevap kaldı — kod akışı değişmiş)")
print("\nmodel      tam doğru soru eski → yeni   doğru kalem eski → yeni")
for m, (a, b, c, e) in ozet.items():
    print(f"{m:10s} {a:3d} → {b:3d}                  {c:3d} → {e:3d}")
