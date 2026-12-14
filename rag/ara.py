"""BM25 ile not parçalarında arama (kendi yazdığımız uygulama; ek kütüphane gerekmez).

BM25'in fikri: bir parça, sorudaki kelimeleri ne kadar çok içeriyorsa o kadar ilgilidir; ama
  - her yerde geçen kelimeler (ör. 'yöntem') az puan getirir (IDF: nadir kelime = değerli),
  - aynı kelimenin 10. tekrarı 1. tekrarı kadar puan getirmez (k1 ile doyma),
  - uzun parçalar sırf uzun oldukları için öne geçmez (b ile uzunluk düzeltmesi).

Türkçe için basit bir kök alma: harfler sadeleştirilir (ı→i, ş→s ...) ve kelimenin ilk 5 harfi
alınır. Böylece 'yakınsama', 'yakınsar', 'yakınsamaz' aynı köke ('yakin') düşer.

Önbellek: parçalar ve kelimeleri bilgi/.dizin.json dosyasına yazılır; notlar değişmedikçe
dosyalar yeniden okunmaz (PDF okumak yavaş olabilir).
"""
import json
import math
import re
from collections import Counter

from .belgeler import BILGI_KLASORU, belgeleri_yukle, dosyalar

SADELESTIR = str.maketrans("çğıöşüâîûÇĞIİÖŞÜ", "cgiosuaiucgiiosu")
DURAK = {"ve", "ile", "bir", "bu", "da", "de", "mi", "mu", "ne", "icin", "olan", "gibi", "veya", "ya",
         "nedir", "nasil", "neden", "hangi", "ise", "her", "kadar", "daha", "en", "the", "of"}
# Genel soru kelimeleri: aramada puana katkı verir ama "konu tuttu mu" (kapsama) hesabına girmez.
# Böylece "Fransız devrimi hangi yöntemle hesaplanır?" sadece "yöntem/hesap" kelimeleriyle notlara bağlanamaz.
GENEL = {"yonte", "hesap", "bulun", "bulma", "acikl", "fark", "farki", "kulla", "zaman", "olur", "nasil",
         "deger", "sonuc", "yapil", "soru", "cozum", "cozul", "ornek"}
KOK_UZUNLUGU = 5
ONBELLEK = BILGI_KLASORU / ".dizin.json"
BASLIK_AGIRLIGI = 3    # başlıktaki kelime, metindeki kelimenin 3 katı sayılır (başlık konunun özetidir)


def kelimeler(metin: str) -> list:
    metin = metin.replace("İ", "i").replace("I", "ı").lower().translate(SADELESTIR)
    sonuc = []
    for k in re.findall(r"[a-z0-9]+", metin):
        if k in DURAK or (len(k) < 2 and not k.isdigit()):
            continue
        sonuc.append(k[:KOK_UZUNLUGU])
    return sonuc


def _imza(klasor) -> list:
    """Notların değişip değişmediğini anlamak için: dosya adı, boyut, değiştirilme zamanı."""
    return [[p.name, p.stat().st_size, int(p.stat().st_mtime)] for p in dosyalar(klasor)]


class Dizin:
    def __init__(self, klasor=BILGI_KLASORU, k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.onbellekten = False
        self.parcalar = self._yukle(klasor)
        self.kelime_listeleri = [kelimeler(p["baslik"]) * BASLIK_AGIRLIGI + kelimeler(p["metin"])
                                 for p in self.parcalar]
        self.uzunluk = [len(k) for k in self.kelime_listeleri]
        self.ort = sum(self.uzunluk) / max(1, len(self.uzunluk))
        self.tf = [Counter(k) for k in self.kelime_listeleri]
        df = Counter(k for liste in self.kelime_listeleri for k in set(liste))
        N = len(self.parcalar)
        self.idf = {k: math.log(1 + (N - n + 0.5) / (n + 0.5)) for k, n in df.items()}

    def _yukle(self, klasor):
        imza = _imza(klasor)
        onbellek = klasor / ".dizin.json"
        try:
            veri = json.loads(onbellek.read_text(encoding="utf-8"))
            if veri.get("imza") == imza:
                self.onbellekten = True
                return veri["parcalar"]
        except (OSError, ValueError):
            pass
        parcalar = belgeleri_yukle(klasor)
        try:
            onbellek.write_text(json.dumps({"imza": imza, "parcalar": parcalar}, ensure_ascii=False),
                                encoding="utf-8")
        except OSError:
            pass
        return parcalar

    def puan(self, sorgu_kelimeleri, i) -> float:
        toplam = 0.0
        for k in sorgu_kelimeleri:
            f = self.tf[i].get(k, 0)
            if f:
                toplam += self.idf[k] * f * (self.k1 + 1) / (
                    f + self.k1 * (1 - self.b + self.b * self.uzunluk[i] / self.ort))
        return toplam

    def kapsama(self, sorgu_kelimeleri, i) -> float:
        """Sorudaki farklı kelimelerin yüzde kaçı bu parçada geçiyor (0-1)."""
        farkli = set(sorgu_kelimeleri) - GENEL
        if not farkli:
            return 0.0
        return sum(1 for k in farkli if k in self.tf[i]) / max(1, len(farkli))

    def ara(self, sorgu: str, k: int = 3, esik: float = 2.0, min_kapsama: float = 0.3) -> list:
        """En ilgili k parçayı döndürür. Bir parçanın alınması için hem BM25 puanı eşiği geçmeli hem de
        sorudaki kelimelerin en az üçte biri parçada geçmeli (konu dışı sorular boş sonuç alır)."""
        sk = kelimeler(sorgu)
        sonuc = sorted(((self.puan(sk, i), i) for i in range(len(self.parcalar))), reverse=True)
        return [{**self.parcalar[i], "puan": round(p, 3), "kapsama": round(self.kapsama(sk, i), 2)}
                for p, i in sonuc[:k] if p >= esik and self.kapsama(sk, i) >= min_kapsama]


_DIZIN = None


def dizin() -> Dizin:
    """Dizin bir kez kurulur ve program boyunca bellekte tutulur."""
    global _DIZIN
    if _DIZIN is None:
        _DIZIN = Dizin()
    return _DIZIN
