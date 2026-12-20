"""Bitmiş bir deneyi, modeli yeniden çalıştırmadan, GÜNCEL puanlama koduyla yeniden puanlar.

Puanlama kodunda bir hata düzeltildiğinde (ör. şıklar arası sayı havuzu) eski deneyin sonuçları
yeni kodla yeniden hesaplanır; böylece 'önce' ve 'sonra' deneyleri AYNI ölçütle karşılaştırılır.

Kullanım (proje klasöründe):
  python -m experiments.yeniden_puanla deneyler/20261219_145652

Çıktılar (aynı klasöre; eski dosyalara dokunulmaz):
  sonuclar_yeniden.csv  sonuclar.csv'nin yeni puanlı hali (+ 'eski_dogru' ve 'yaklasik' sütunları)
  ozet_yeniden.csv      model × koşul özeti (yeni puanlarla)

Not: Yeni deneylerin ham kayıtlarında puanlanan cevap ('cevap') birebir saklanır. Bu alan olmayan eski
kayıtlarda cevap ham kayıttan yeniden kurulur: yalın koşulda birebir, tam sistemde yaklaşık (şık etiketleri
sırayla a, b, c sayılır; kontrol satırları kayıtta olmadığı için karar kalemleri yalnızca sonuç metninden
aranır). Bu satırlar 'yaklasik = 1' ile işaretlenir; bunlarda eski puanlamanın 'doğru' dediği bir kalem
korunur (eski puanlama kontrol satırlarını da görüyordu), yeni puanlama yalnızca EK doğru ekleyebilir.
Beklenen cevaplar ve toleranslar GÜNCEL sorular/soru_seti.json'dan alınır (ham kayıttaki eski kopyadan değil).
"""
import csv
import json
import sys
from pathlib import Path

from experiments.degerlendir import puanla, yalin_cevabi, _sayilar
from experiments.deney import basarisizlik_turu, klasorun_soru_dosyasi, ozet_yaz


def _duz(metin):
    from pipeline.solve import _duz as d
    return d(metin)


def cevabi_kur(j, kosul):
    """Ham kayıttan puanlanacak cevabı döndürür: (cevap, yaklasik_mi)."""
    if "cevap" in j:
        return {(None if k == "-" else k): v for k, v in j["cevap"].items()}, False
    kayit = j["kayit"]
    if "hata" in kayit:
        return {}, False
    if kosul == "yalin":
        metin = (kayit.get("asamalar") or [{}])[0].get("ham_cevap", "")
        return yalin_cevabi(metin, kayit.get("sonuc", {}).get("sonuc_satiri", "")), False
    s = kayit.get("sonuc") or {}
    parcalar = [_duz(x) for x in s.get("sonuc", [])]
    cevap = {}
    for i, metin in enumerate(parcalar):
        cevap["abcdefgh"[i]] = {"metin": metin, "sayilar": _sayilar(metin) if s.get("basarili") else []}
    if len(cevap) == 1:
        cevap[None] = next(iter(cevap.values()))
    return cevap, True


def main(argv):
    if not argv:
        raise SystemExit("Kullanım: python -m experiments.yeniden_puanla deneyler/<klasör>")
    klasor = Path(argv[0])
    veri = json.loads(klasorun_soru_dosyasi(klasor).read_text(encoding="utf-8"))
    guncel = {q["id"]: q for q in veri["sorular"] + veri.get("ek_kavram_sorulari", [])}
    with open(klasor / "sonuclar.csv", encoding="utf-8-sig") as f:
        satirlar = list(csv.DictReader(f))
    yeni, degisen = [], 0
    for s in satirlar:
        ham = klasor / s["ham_kayit"].replace("\\", "/")
        j = json.loads(ham.read_text(encoding="utf-8"))
        cevap, yaklasik = cevabi_kur(j, s["kosul"])
        soru = guncel.get(j["soru"]["id"], j["soru"])
        p = puanla(soru["beklenen"], cevap)
        if yaklasik:                                    # eski 'doğru' kalemleri koru
            eski = [d.split(":", 1)[-1] for d in s["kalem_durumlari"].split()]
            for k, d in zip(p["kalemler"], eski):
                if d == "dogru" and k["durum"] != "dogru":
                    k["durum"] = "dogru"
            p["dogru_kalem"] = sum(k["durum"] == "dogru" for k in p["kalemler"])
            p["dogru"] = p["dogru_kalem"] == p["toplam_kalem"]
        kayit = j["kayit"]
        s2 = dict(s)
        s2.update({"eski_dogru": s["dogru"], "dogru": int(p["dogru"]), "dogru_kalem": p["dogru_kalem"],
                   "toplam_kalem": p["toplam_kalem"],
                   "kalem_durumlari": " ".join(f"{k['sik'] or '-'}:{k['durum']}" for k in p["kalemler"]),
                   "basarisizlik_turu": basarisizlik_turu(s["kosul"], p, kayit, soru["konu"]),
                   "yaklasik": int(yaklasik)})
        degisen += s2["dogru"] != int(s["dogru"])
        for alan in ("tekrar", "dogru", "dogru_kalem", "toplam_kalem", "sinir_asildi"):
            s2[alan] = int(s2[alan])
        for alan in ("duvar_sure_sn", "tepe_vram_mib", "tepe_ram_uss_mib"):
            s2[alan] = float(s2[alan])
        yeni.append(s2)

    with open(klasor / "sonuclar_yeniden.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(yeni[0]))
        w.writeheader()
        w.writerows(yeni)
    ozet = ozet_yaz(yeni, klasor / "ozet_yeniden.csv")
    print(f"{len(yeni)} çalıştırma yeniden puanlandı; doğru/yanlış kararı değişen: {degisen}")
    print(f"{'model':30} {'koşul':6} {'doğru':>8} {'kalem':>8}")
    for o in ozet:
        print(f"{o['model']:30} {o['kosul']:6} {o['dogru']:>3}/{o['toplam']:<4} {o['dogru_kalem']:>3}/{o['toplam_kalem']:<4}")
    print(f"\nYazıldı: {klasor / 'sonuclar_yeniden.csv'}, {klasor / 'ozet_yeniden.csv'}")


if __name__ == "__main__":
    main(sys.argv[1:])
