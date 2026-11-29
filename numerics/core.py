"""Bütün sayısal yöntemlerin ortak kullandığı yapılar."""
from dataclasses import dataclass, field


@dataclass
class Sonuc:
    """Bir sayısal yöntemin çalışma kaydı. PDF ve doğrulama modülleri bu yapıyı okur."""
    yontem: str                       # "bisection", "secant", ...
    deger: object = None              # bulunan kök / integral değeri / çözüm vektörü
    yakinsadi: bool = False           # tolerans sağlandı mı?
    durma_nedeni: str = ""            # neden durduğu (insan okuyabilir biçimde)
    iterasyonlar: list = field(default_factory=list)   # her satır bir sözlük
    fonksiyon_degerlendirme: int = 0  # f kaç kez hesaplandı
    parametreler: dict = field(default_factory=dict)   # tol, max_iter, başlangıç değerleri
    uyarilar: list = field(default_factory=list)       # uygulanabilirlik uyarıları


class SayacliFonksiyon:
    """Bir fonksiyonu sarar ve kaç kez çağrıldığını sayar."""

    def __init__(self, f):
        self.f = f
        self.sayac = 0

    def __call__(self, x):
        self.sayac += 1
        return self.f(x)


def tablo_yazdir(sonuc: Sonuc, basamak: int = 8) -> None:
    """İterasyon tablosunu ekrana düzenli biçimde yazar."""
    if not sonuc.iterasyonlar:
        print("(iterasyon yok)")
        return
    basliklar = list(sonuc.iterasyonlar[0].keys())
    genislik = basamak + 8
    print("".join(f"{b:>{genislik}}" for b in basliklar))
    for satir in sonuc.iterasyonlar:
        hucreler = []
        for b in basliklar:
            v = satir[b]
            if isinstance(v, float):
                hucreler.append(f"{v:>{genislik}.{basamak}g}")
            else:
                hucreler.append(f"{v!s:>{genislik}}")
        print("".join(hucreler))