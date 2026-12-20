"""Çok şıklı sorular için SAHTE model testi (Ollama gerekmez). Çalıştırma: python coklu_deneme.py
: model formu DOĞRU doldurursa sistem her şıkkı doğru çözüyor mu?"""
import json, sys, tempfile
sys.path.insert(0, ".")
from pipeline import llm, solve
from experiments.degerlendir import puanla, tam_sistem_cevabi

T = {"kok_bulma": "kok_bulma", "integral": "integral", "dogrusal_sistem": "dogrusal_sistem",
     "sabit_nokta": "sabit_nokta", "turev": "turev"}
KOK = lambda y, f, ar=(), bas=(), tol=1e-4: {"yontem": y, "fonksiyon": f, "aralik": list(ar), "baslangic_degerleri": list(bas), "tolerans": tol, "max_iter": 100}
FORM = {
 ("I2", "a"): {"yontem": "trapez_bilesik", "fonksiyon": "3t^2 + 2t", "alt_sinir": 0, "ust_sinir": 4, "n_degerleri": [8]},
 ("I3", "a"): {"yontem": "trapez_basit", "fonksiyon": "sin(x)", "alt_sinir": 0, "ust_sinir": 3.141592653589793, "n_degerleri": []},
 ("I3", "b"): {"yontem": "trapez_bilesik", "fonksiyon": "sin(x)", "alt_sinir": 0, "ust_sinir": 3.141592653589793, "n_degerleri": [4]},
 ("I3", "c"): {"yontem": "trapez_bilesik", "fonksiyon": "sin(x)", "alt_sinir": 0, "ust_sinir": 3.141592653589793, "n_degerleri": [8]},
 ("K3", "a"): KOK("newton_raphson", "x^3 - 3x + 1", bas=[1], tol=1e-6),
 ("K3", "b"): KOK("newton_raphson", "x^3 - 3x + 1", bas=[0], tol=1e-6),
 ("K4", "a"): KOK("secant", "x^2 - 2", bas=[1, 2], tol=1e-6),
 ("K4", "b"): KOK("regula_falsi", "x^2 - 2", ar=[1, 2], tol=1e-6),
 ("K4", "c"): KOK("muller", "x^2 - 2", bas=[0, 1, 2], tol=1e-6),
 ("S2", "a"): {"denklemler": ["x = x^2 - 2"], "baslangic": [2.5], "tolerans": 0.0001, "max_iter": 100},
 ("S2", "b"): {"denklemler": ["x = sqrt(x + 2)"], "baslangic": [2.5], "tolerans": 1e-5, "max_iter": 100},
 ("D3", "a"): {"yontem": "jacobi", "A": [[1, 2], [3, 1]], "b": [3, 4], "baslangic": [], "omega": 0, "tolerans": 1e-4, "max_iter": 100},
 ("D3", "b"): {"yontem": "jacobi", "A": [[1, 2], [3, 1]], "b": [3, 4], "baslangic": [], "omega": 0, "tolerans": 1e-5, "max_iter": 100},
 ("E3", "a"): {"fonksiyon": "e^x", "nokta": 0, "h_degerleri": [0.1], "fark_turu": "merkezi", "mertebe": 2},
 ("E3", "b"): {"fonksiyon": "e^x", "nokta": 0, "h_degerleri": [0.01], "fark_turu": "merkezi", "mertebe": 2},
}
SORULAR = {q["id"]: q for q in json.load(open("sorular/soru_seti.json"))["sorular"]}
aktif = {}

def sahte_json(model, talimat, mesaj, sema):
    k = {"sure_sn": 0.1, "ham_cevap": "", "yukleme_sn": 0, "uretim_sn": 0, "girdi_token": 0, "cikti_token": 0}
    if "soru_turu" in sema["properties"]:
        return {"soru_turu": aktif["q"]["konu"], "ozet": "", "verilenler": [], "istenen": ""}, k
    if mesaj == aktif["q"]["soru"]:            # kök bulmada önce bütün soru için bir form doldurulur
        return FORM[(aktif["q"]["id"], "a")], k
    sik = next(e for e in "abcdefgh" if (aktif["q"]["id"], e) in FORM and e not in aktif["kullanilan"])
    aktif["kullanilan"].add(sik)
    return FORM[(aktif["q"]["id"], sik)], k

llm.json_sor = sahte_json
solve.llm.json_sor = sahte_json
import pipeline.kavram as kv
solve.yontem_notu = lambda sorgu: ""
toplam = 0
for qid in ["I2", "I3", "K3", "K4", "S2", "D3", "E3"]:
    aktif.update(q=SORULAR[qid], kullanilan=set())
    kagit, mesaj, kayit = solve.coz(SORULAR[qid]["soru"], "sahte", log_klasoru=tempfile.mkdtemp(), rag=False)
    p = puanla(SORULAR[qid]["beklenen"], tam_sistem_cevabi(kagit))
    toplam += p["dogru"]
    print(f"{qid}: {p['dogru_kalem']}/{p['toplam_kalem']}  ", [(k['sik'], k['durum']) for k in p['kalemler']])
    print("   ", mesaj.replace("\n", "\n    "))
    if kagit is not None and qid in ("I3", "K4"):
        from pdfgen.sheet import cevap_kagidi_olustur
        cevap_kagidi_olustur(kagit, f"cikti/coklu_deneme_{qid}.pdf")
print("tam doğru soru:", toplam, "/ 7")
