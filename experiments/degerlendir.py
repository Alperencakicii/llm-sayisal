"""Bir çalıştırmanın cevabını referans çözümle karşılaştırır (otomatik puanlama).

Ölçüt (sorular/soru_seti.json'daki 'beklenen' kalemleri):
  - sayi   : cevaptaki sayılardan biri |v − referans| ≤ mutlak_tol ise DOĞRU
  - vektor : referansın HER bileşeni için cevapta tolerans içinde (ayrı) bir sayı varsa DOĞRU
  Her sayı yalnızca BİR kalemi karşılayabilir (kullanılan sayı havuzdan düşer).
  - karar  : beklenen karar (uygulanamaz / yakınsamaz / "~4 kat azalır" ...) metinde ifade edilmişse DOĞRU.
             Karar kalemleri sözel olduğu için 'elle_kontrol' işareti de konur (raporda elle doğrulanır).
Bir soru, bütün kalemleri doğruysa doğru sayılır. Kısmi başarı ayrıca (doğru kalem / toplam kalem) tutulur.

Cevap biçimi: {şık ('a', 'b' ... veya None) -> {"metin": str, "sayilar": [float, ...]}}
  - None anahtarı, şıksız sorularda bütün cevabı temsil eder.
"""
import re

KARAR_KALIPLARI = {
    "uygulanamaz": r"uygulanama|uygulanmaz|tanımsız|sıfıra böl|f'?\s*\(\s*1\s*\)\s*=\s*0|teğet yatay",
    "yakinsamaz": r"yakınsamaz|yakınsamıyor|yakınsama\s*(yok|sağlanmaz|olmaz)|ırak(sar|sıyor|sama)|"
                  r"diverge|uzaklaş",
    # "yakınsar" (evet): metinde yakınsamaz/ıraksar geçmemeli (aynı cevapta ikisi birden yazılırsa doğru sayılmaz)
    "yakinsar": r"(?s)^(?!.*(yakınsamaz|yakınsamıyor|ırak)).*(yakınsar|yakınsıyor|evet)",
    # "kat" ile "azal" yan yana olmalı ve sayıdan önce rakam olmamalı: analiz tablosundaki "adım 4 kat küçüldü"
    # ya da "14 kat azalır" doğru sayılmasın (görülmemiş set 1, Qwen G3 c yanlış pozitifi)
    "hata yaklaşık 4 kat azalır": r"(?<![\d.,])(4|dört)\s*kat\s*azal|oran[ıi]?\s*[≈~=]?\s*(3[.,]9|4[.,]0)",
    "hata yaklaşık 2 kat azalır": r"(?<![\d.,])(2(?:[.,][01]\d*)?|1[.,][89]\d*|iki)\s*kat\s*azal|"
                                  r"oran[ıi]?\s*[≈~=]?\s*(1[.,][89]|2[.,][01])",   # sistem 2,03 gibi yazar
    "hata yaklaşık 100 kat azalır": r"(?<![\d.,])(100|yüz)\s*kat\s*azal|oran[ıi]?\s*[≈~=]?\s*(99|100)\b",
}


class _Havuz:
    """Bir şıkkın sayıları; kullanılan sayı işaretlenir ki aynı sayı iki kalemi birden karşılamasın."""

    def __init__(self, sayilar):
        self.sayilar = list(sayilar)
        self.kullanildi = [False] * len(self.sayilar)

    def al(self, ref, tol):
        for i, v in enumerate(self.sayilar):
            if not self.kullanildi[i] and abs(v - ref) <= tol:
                self.kullanildi[i] = True
                return True
        return False

    def vektor_al(self, ref, tol):
        yedek = list(self.kullanildi)
        if all(self.al(r, tol) for r in ref):
            return True
        self.kullanildi = yedek            # vektör tamamlanamadıysa kısmen kullanılanları geri ver
        return False


def _karar_eslesir(metin, karar):
    kalip = KARAR_KALIPLARI.get(karar)
    return bool(kalip and re.search(kalip, metin, re.I))


def _eslestir(b, metin, havuzlar):
    """Kalemi verilen metin ve sayı havuzlarıyla (sırayla) eşleştirir."""
    if b["tip"] == "karar":
        return _karar_eslesir(metin, b["deger"])
    for h in havuzlar:
        if (h.al(b["deger"], b["mutlak_tol"]) if b["tip"] == "sayi"
                else h.vektor_al(b["deger"], b["mutlak_tol"])):
            return True
    return False


def puanla(beklenen: list, cevap: dict) -> dict:
    """1. tur: her kalem kendi şıkkının cevabıyla eşleştirilir.
    2. tur: cevabı hiç gelmemiş şıklar ('yok'), henüz KULLANILMAMIŞ sayılardan oluşan ortak havuzda aranır.
    Böylece iki şıkkın cevabı tek şıkta yazılmışsa ikisi de sayılır (E3), ama tek bir √2 üç şıkkı birden
    karşılayamaz (K4)."""
    parcalar, havuz = {}, {}
    for anahtar, p in cevap.items():                    # tam sistemde None, tek şıkkın kopyasıdır → aynı havuz
        havuz.setdefault(id(p), _Havuz(p.get("sayilar", [])))
        parcalar[anahtar] = p
    tum_metin = " ".join({id(p): p["metin"] for p in cevap.values()}.values())

    kalemler, bekleyen = [], []
    for i, b in enumerate(beklenen):
        p = parcalar.get(b["sik"]) if b["sik"] is not None else parcalar.get(None)
        if p is None and b["sik"] is None and cevap:     # şıksız soruda şıklı cevap vermiş olabilir
            p = {"metin": tum_metin, "_hepsi": True}
        k = {"sik": b["sik"], "ad": b["ad"], "tip": b["tip"], **({"elle_kontrol": True} if b["tip"] == "karar" else {})}
        kalemler.append(k)
        if p is None or (not p["metin"].strip() and not p.get("sayilar") and not p.get("_hepsi")):
            k["durum"] = "yok"
            bekleyen.append(i)
            continue
        hv = list(havuz.values()) if p.get("_hepsi") else [havuz[id(p)]]
        k["durum"] = "dogru" if _eslestir(b, p["metin"], hv) else "yanlis"

    for i in bekleyen:                                   # 2. tur: ortak havuz
        if cevap and _eslestir(beklenen[i], tum_metin, list(havuz.values())):
            kalemler[i]["durum"] = "dogru"
            kalemler[i]["havuzdan"] = True               # cevap başka şıkkın içinde yazılmış

    dogru = sum(k["durum"] == "dogru" for k in kalemler)
    return {"dogru": dogru == len(kalemler), "dogru_kalem": dogru, "toplam_kalem": len(kalemler),
            "kalemler": kalemler}


# ------------------------------------------------------------ cevapları ortak biçime çevirme
def coklu_bol(metin: str) -> dict:
    """'(a) 1.2; (b) 3.4' → {'a': '1.2;', 'b': '3.4'}. Şık etiketi yoksa {None: metin}."""
    parcalar = re.split(r"\(\s*([a-eA-E])\s*\)", metin)
    if len(parcalar) < 3:
        return {None: metin}
    sonuc = {}
    for i in range(1, len(parcalar) - 1, 2):
        sonuc[parcalar[i].lower()] = parcalar[i + 1]
    return sonuc


def _sayilar(metin):
    from pipeline.yalin import isaretli_sayilar
    return isaretli_sayilar(metin)


def yalin_cevabi(cevap_metni: str, sonuc_satiri: str) -> dict:
    """Yalın koşul: sayılar SONUÇ satırından (istenen biçim), karar metni bütün cevaptan alınır."""
    if not sonuc_satiri:
        return {None: {"metin": cevap_metni, "sayilar": []}} if cevap_metni else {}
    cevap = {}
    for sik, parca in coklu_bol(sonuc_satiri).items():
        cevap[sik] = {"metin": cevap_metni if sik is None else parca + " " + cevap_metni,
                      "sayilar": _sayilar(parca)}
    return cevap


def tam_sistem_cevabi(kagit) -> dict:
    """Tam sistem: her şık (Sik) için sonuç metni + kontroller + yorum; sayılar yalnızca SONUÇ metninden."""
    from pipeline.solve import _duz
    if kagit is None:
        return {}
    cevap = {}
    for s in kagit.siklar:
        sonuc = _duz(s.sonuc)
        ek = " ".join([_duz(y) for y in s.yorum] + [f"{k.ad} {k.deger}" for k in s.kontroller] +
                      [_duz(d) for d in s.dogrulama])
        cevap[s.etiket.lower()] = {"metin": sonuc + " " + ek, "sayilar": _sayilar(sonuc) if s.basarili else []}
    if len(cevap) == 1:                     # tek şıklı cevap → şıksız sorular için de kullanılabilir
        cevap[None] = next(iter(cevap.values()))
    return cevap
