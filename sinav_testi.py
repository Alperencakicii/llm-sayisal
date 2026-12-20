"""Örnek sınav testi: 'Kök Bulma — Yöntem Seçimi (3 soru)' PDF'indeki soruları 3 modelle tam sistemde çözdürür.

Çalıştırma (proje klasöründe, Ollama açıkken):  python sinav_testi.py
İsteğe bağlı: python sinav_testi.py Q3                  (yalnızca bir soru)
              python sinav_testi.py Q3 qwen3:1.7b-q4_K_M (bir soru, bir model)
Çıktı ekrana ve cikti/sinav_testi_<zaman>.txt dosyasına yazılır; her cevabın PDF'i cikti/ klasörüne düşer.
Her çalıştırma deneydeki gibi ölçülür: model boşaltılır, yükleme süresi (önyükleme) ÇÖZÜM süresinden ayrı tutulur,
çalıştırma boyunca RAM (USS/RSS) ve VRAM tepe değerleri 0,25 sn aralıkla izlenir. Sonda özet tablo ve
cikti/sinav_testi_<zaman>.csv yazılır.
"""
import contextlib
import csv
import io
import sys
import time
from pathlib import Path

import app
from experiments import measure
from pipeline import llm

SINIR_MIB = 4096

MODELLER = ["qwen3:1.7b-q4_K_M", "llama3.2:3b-instruct-q4_K_M", "gemma3:1b-it-q4_K_M"]

Q1 = ("Bir tesiste endüstriyel su ısıtıcısının çıkış suyu sıcaklığı T (°C), ısıtıcı güç ayarı P (kW) ile değişmektedir. T(P) ilişkisi yalnızca bir bilgisayar simülasyonu ile elde edilebilir: yazılım P'yi girdi olarak alır ve T'yi verir; T(P) için kapalı bir formül ya da türev bilgisi yoktur. Her simülasyon çalıştırması yaklaşık 6 saat sürmektedir ve proje bütçesi yalnızca birkaç çalıştırmaya yeterlidir. Hedef, çıkış suyunun tam 60 °C olmasını sağlayan P değerini bulmaktır. Mühendislik ekibi şimdiye kadar iki çalıştırma yapmıştır: P = 2 kW → T = 70.57 °C ve P = 3 kW → T = 82.15 °C (iki sonuç da hedef sıcaklığın üzerindedir). Yazılım, P girdisini en fazla iki ondalık basamakla kabul etmektedir. "
      "(a) Bu durumda hangi sayısal kök bulma yöntemi en uygundur? Neden? Diğer yöntemlerin neden uygun olmadığını kısaca açıklayınız. "
      "(b) Çözülecek denklemi yazınız ve seçtiğiniz yöntemle üçüncü çalıştırma için denenmesi gereken P değerini hesaplayınız (iki ondalığa yuvarlayınız). "
      "(c) Üçüncü çalıştırma, (b) şıkkında bulduğunuz P = 1.09 kW değeri için T = 53.61 °C sonucunu vermiştir. Bu verileri kullanarak dördüncü çalıştırma için P değerini belirleyiniz.")
Q2 = ("Bir köprü kirişinin kritik yükü (kirişin ilk kez hasar gördüğü yük) deneysel olarak bulunacaktır. Kirişin kritik yükünün 10 kN ile 50 kN arasında olduğu biliniyor. Test düzeneğinde kirişe istenen yük uygulanabilir, fakat ölçüm cihazı yalnızca \"kiriş dayandı\" ya da \"kiriş hasar gördü\" sonucunu bildirir; hasar yükü için sayısal bir değer ya da \"ne kadar\" bilgisi vermez. Hasar gören kiriş yeniden kullanılamayacağı için her test için yeni, aynı özellikte bir kiriş üretilmektedir (kirişin kütlesi 85 kg, çeliğin akma gerilmesi 355 MPa, kiriş boyu 4 m'dir). Mühendis, kritik yükü içeren aralığın uzunluğunu 0.5 kN'nin altına indirmek istiyor. "
      "(a) Bu durumda hangi sayısal kök bulma yöntemi uygulanabilir ve neden en uygun yöntemdir? Fonksiyon değeri bilinmiyorsa, f(x) = 0 problemi burada nasıl tanımlanır? "
      "(b) En kötü durumda kaç test (kiriş) gerekir? Hesabı gösteriniz. "
      "(c) İlk üç testin sonuçları sırasıyla \"dayandı\" (ilk test yükünde), \"hasar gördü\" (ikinci), \"dayandı\" (üçüncü) olarak bildirilmiştir. Her testte uygulanan yükleri yazınız, dördüncü test yükünü ve bu noktada kritik yükün bulunduğu aralığı belirtiniz. "
      "(d) Soruda hangi bilgiler çözüm için gereksizdir?")
Q3 = ("Yarıçapı R = 1.5 m olan yatay dairesel bir kanalda su akmaktadır. Su, kanal kesitinin bir kısmını doldurmaktadır; su yüzeyinin iki ucu ile kanal merkezi arasındaki açı θ (radyan) olmak üzere ıslak kesit alanı A(θ) = (R²/2)(θ − sin θ) ile verilir. Bir izleme yazılımı, ölçülen debiden ıslak kesit alanını her saniye A = 2.0 m² olarak hesaplayıp θ açısını ve su yüksekliğini anında yeniden bulmak zorundadır. Yazılım bir mikrodenetleyicide çalıştığı için her adımda yalnızca birkaç işlem yapılabilir, sonuç ise 10^-6 rad doğrulukla verilmelidir. Bir önceki saniyenin çözümü θ = 2.4 rad idi ve su düzeyi bir saniyede çok az değişir. (Kanalın uzunluğu 120 m, su sıcaklığı 12 °C'dir.) "
      "(a) Bu hesap için hangi sayısal yöntem en uygundur? Seçiminizi, problemin verilen özelliklerine dayandırarak gerekçelendiriniz. "
      "(b) Çözülecek denklemi f(θ) = 0 biçiminde yazınız ve seçtiğiniz yöntemle başlangıç değeri 2.4 rad olmak üzere iki iterasyon yapınız (6 ondalık). "
      "(c) Bulduğunuz θ ile su yüksekliğini h = R(1 − cos(θ/2)) formülüyle hesaplayınız ve sonucun fiziksel olarak makul olduğunu kanal çapıyla karşılaştırarak gösteriniz. "
      "(d) Aynı problem için yarılama yönteminin neden bu kullanım için daha az uygun olduğunu açıklayınız.")
SORULAR = {"Q1": Q1, "Q2": Q2, "Q3": Q3}

# Referans cevaplar (elle ve bağımsız hesapla bulundu). tip: "sayi" (|cevap − değer| ≤ tol) ya da "metin" (kalıp
# geçiyor mu; sözel kalemler ayrıca ELLE kontrol edilmeli).
REFERANS = {
    "Q1": [("a", "yöntem: Secant (kiriş)", "metin", r"secant|sekant|kiriş", None),
           ("b", "3. çalıştırma P ≈ 1,09 kW", "sayi", 1.09, 0.005),
           ("c", "4. çalıştırma P ≈ 1,52 kW (secant; regula falsi 1,43 verir)", "sayi", 1.52, 0.005)],
    "Q2": [("a", "yöntem: yarılama (bisection)", "metin", r"bisection|yarılama|ikiye\s*bölme", None),
           ("b", "en kötü durumda 7 test", "sayi", 7, 0),
           ("c", "4. test yükü 37,5 kN", "sayi", 37.5, 0.01),
           ("c", "kritik yük aralığı [35, 40] kN", "aralik", (35, 40), 0.01),
           ("d", "gereksiz: kütle, akma gerilmesi, kiriş boyu", "metin", r"kütle|akma|boy", None)],
    "Q3": [("a", "yöntem: Newton-Raphson", "metin", r"newton", None),
           ("b", "θ₂ ≈ 2,430466 (θ₁ ≈ 2,430644)", "sayi", 2.430466, 5e-7),
           ("c", "h ≈ 0,9778 m", "sayi", 0.977822, 1e-4),
           ("d", "yarılama: yavaş/çok işlem, iyi başlangıç kullanılamaz", "metin", r"yavaş|iterasyon|işlem|başlangıç", None)],
}


def _sik_metinleri(sonuc: str) -> dict:
    """Sonuç metnini şıklara böler: '(a) …  (b) …' → {'a': …, 'b': …}. Şık yoksa {'-': metin}."""
    import re
    parca = re.split(r"(?:^|\s)\(([a-h])\)\s", " " + sonuc)
    if len(parca) < 3:
        return {"-": sonuc}
    return {parca[i]: parca[i + 1] for i in range(1, len(parca) - 1, 2)}


def dogruluk(sid: str, sonuc: str) -> list:
    """Her referans kalemi için (şık, ad, durum). Sayılar önce kendi şıkkında, yoksa bütün cevapta aranır."""
    import re
    from pipeline.yalin import isaretli_sayilar
    siklar = _sik_metinleri(sonuc)
    satirlar = []
    for sik, ad, tip, deger, tol in REFERANS[sid]:
        metin = siklar.get(sik, "")
        if tip == "metin":
            durum = "✓ (elle kontrol)" if re.search(deger, metin, re.I) else ("✗" if metin else "— cevap yok")
        else:
            sayilar = isaretli_sayilar(metin) or []
            if tip == "aralik":
                tamam = all(any(abs(v - d) <= tol for v in sayilar) for d in deger)
            else:
                tamam = any(abs(v - deger) <= tol for v in sayilar)
            durum = "✓" if tamam else ("✗" if metin else "— cevap yok")
        satirlar.append((sik, ad, durum))
    return satirlar


class _Iki:
    """Yazılanı hem ekrana hem dosyaya yazar."""
    def __init__(self, *akislar):
        self.akislar = akislar

    def write(self, metin):
        for a in self.akislar:
            a.write(metin)

    def flush(self):
        for a in self.akislar:
            a.flush()


def _calistir(sid, model):
    """Bir soru + bir model: boşalt → (ölçerek) yükle → çöz. Ölçüm satırı döndürür."""
    llm.modelleri_bosalt()
    yakala = io.StringIO()
    with measure.TepeOlcer(aralik=0.25) as olcer:
        t0 = time.perf_counter()
        try:
            llm.onyukle(model)
        except Exception as hata:
            print(f"(önyükleme hatası: {hata})")
        onyukleme = time.perf_counter() - t0
        t1 = time.perf_counter()
        bosalt, llm.modelleri_bosalt = llm.modelleri_bosalt, lambda *a, **k: None   # boşaltma beklemesi çözüm
        try:                                                                         # süresine karışmasın
            with contextlib.redirect_stdout(_Iki(sys.stdout, yakala)):
                app.main(["--acma", "--model", model, SORULAR[sid]])
        except Exception as hata:          # bir sorudaki hata diğerlerini durdurmasın
            print(f"HATA: {type(hata).__name__}: {hata}")
        finally:
            llm.modelleri_bosalt = bosalt
        cozum = time.perf_counter() - t1
    o = olcer.ozet()
    satirlar = [x.strip() for x in yakala.getvalue().splitlines()]
    durum = next((x for x in satirlar if x[:1] in "✓✗⛔💬"), "HATA / çıktı yok")
    # Cevap bloğu: '✓ çözüldü' satırından '📄 PDF' satırına kadar
    blok, icinde = [], False
    for x in satirlar:
        if x[:1] in "✓✗⛔💬":
            icinde = True
        elif x.startswith("📄") or x.startswith("["):
            icinde = False
        if icinde and x:
            blok.append(x)
    cevap = " ".join(blok)
    kalemler = dogruluk(sid, cevap)
    dogru = sum(d.startswith("✓") for _, _, d in kalemler)
    print(f"\n--- {sid} · {model} · DOĞRULUK KONTROLÜ ({dogru}/{len(kalemler)} kalem)")
    for sik, ad, d in kalemler:
        print(f"   ({sik}) {ad:58} {d}")
    o_ = olcer.ozet()
    print(f"--- {sid} · {model} · ÖLÇÜM: önyükleme {onyukleme:.1f} sn, çözüm {cozum:.1f} sn, "
          f"RAM (USS) {o_['tepe_ram_uss_mib']:.0f} MiB, +VRAM {o_['eklenen_vram_mib']:.0f} MiB")
    return {"cevap": cevap, "dogru_kalem": f"{dogru}/{len(kalemler)}","soru": sid, "model": model, "durum": durum[:2].strip(), "onyukleme_sn": round(onyukleme, 2),
            "cozum_sn": round(cozum, 2), "tepe_ram_uss_mib": o["tepe_ram_uss_mib"], "tepe_ram_rss_mib": o["tepe_ram_rss_mib"],
            "eklenen_vram_mib": o["eklenen_vram_mib"], "tepe_vram_mib": o["tepe_vram_mib"],
            "sinir_asildi": int(o["tepe_ram_uss_mib"] > SINIR_MIB or o["eklenen_vram_mib"] > SINIR_MIB),
            "ozet": " ".join(durum.split())[:90]}


def _tablo(satirlar):
    print(f"\n{'=' * 118}\nÖZET (önyükleme = modelin belleğe yüklenmesi; çözüm = soru → cevap, PDF dahil)\n{'=' * 118}")
    print(f"{'soru':4} {'model':28} {'durum':5} {'doğru':>6} {'önyükleme':>9} {'çözüm':>7} {'RAM USS':>8} {'RAM RSS':>8} "
          f"{'+VRAM':>6} {'VRAM top.':>9} {'aşım':>4}  ilk satır")
    for r in satirlar:
        print(f"{r['soru']:4} {r['model']:28} {r['durum']:5} {r['dogru_kalem']:>6} {r['onyukleme_sn']:>8.1f}s {r['cozum_sn']:>6.1f}s "
              f"{r['tepe_ram_uss_mib']:>8.0f} {r['tepe_ram_rss_mib']:>8.0f} {r['eklenen_vram_mib']:>6.0f} "
              f"{r['tepe_vram_mib']:>9.0f} {r['sinir_asildi']:>4}  {r['ozet'][2:50]}")
    print("Doğru = otomatik kontrolde geçen kalem sayısı; sözel kalemler (yöntem adı, gerekçe) '(elle kontrol)' "
          "işaretlidir: yalnızca anahtar sözcük arandı, gerekçe elle okunmalı.")
    print("Bellek MiB. RAM USS = Python + Ollama süreçlerinin kendine ait belleği (sınır denetimi buna bakar); "
          "+VRAM = modelin eklediği GPU belleği; VRAM top. = Windows dahil toplam GPU kullanımı. Sınır 4096 MiB.")


def main(argv):
    sorular = [argv[0]] if argv else list(SORULAR)
    modeller = [argv[1]] if len(argv) > 1 else MODELLER
    Path("cikti").mkdir(exist_ok=True)
    zaman = time.strftime('%Y%m%d_%H%M%S')
    yol = Path("cikti") / f"sinav_testi_{zaman}.txt"
    satirlar = []
    with open(yol, "w", encoding="utf-8") as dosya, contextlib.redirect_stdout(_Iki(sys.stdout, dosya)):
        for sid in sorular:
            for model in modeller:
                print(f"\n{'=' * 100}\n{sid}  ·  {model}\n{'=' * 100}")
                satirlar.append(_calistir(sid, model))
        _tablo(satirlar)
    with open(Path("cikti") / f"sinav_testi_{zaman}.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(satirlar[0]))
        w.writeheader()
        w.writerows(satirlar)
    print(f"\nÇıktı dosyaları: {yol}  ve  {yol.with_suffix('.csv')}")


if __name__ == "__main__":
    main(sys.argv[1:])
