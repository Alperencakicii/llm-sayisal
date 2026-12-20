"""Çok şıklı sorular: soruyu (a), (b), (c)... şıklarına KOD böler ve her şık ayrı çözülür.

Neden: ilk deneyde çok şıklı sorularda sistem yalnızca bir şıkkı cevaplıyordu (I2, I3, K3, K4, D3, E3),
çünkü bütün soru için tek bir konu formu dolduruluyordu. Farklı şıklar farklı yöntem/parametre istiyor.

Üç tür şık var:
  hesap  : kendi parametreleri olan şık (ör. "(b) n = 4 ile bileşik trapez"). Ortak gövde + şık metni
           modele verilir, konu formu doldurulur, kod çözer.
  karar  : "uygulanabilir mi?", "yakınsar mı?" soran şık. Hesap şıkkı gibi çözülür; sonra kod, yöntemin
           sonucundan (yatay teğet, ıraksama, ρ ≥ 1 ...) Evet/Hayır kararını ve gerekçesini yazar.
  analiz : önceki şıkların sonuçlarını gerçek değerle karşılaştıran şık (ör. "Gerçek değer 2 olduğuna
           göre hataları yorumlayınız"). LLM'e gidilmez: hatalar, hata oranları ve gözlenen mertebe
           önceki şıkların sonuçlarından KOD ile hesaplanır.
"""
import math
import re

from pdfgen.sheet import Kontrol, Sik, sayi

ETIKET = re.compile(r"\(\s*([a-h])\s*\)")

# Şıkkın kendi hesap parametresi olduğunu gösteren ipuçları
PARAMETRE = re.compile(r"\b[nh]\s*=|\bx\s*[0-9₀-₉]\s*=|aralığında|başlangıç\s+değer|toleransla", re.I)
ANALIZ = re.compile(r"gerçek\s+(değer|yol|sonuç|integral)|mutlak\s+hata|hata(sını|larını|nın|sı)|"
                    r"yorumla|karşılaştır|açıkla", re.I)
KARAR = re.compile(r"\b(m[ıiuü])\s*\?", re.I)


def soruyu_bol(soru: str):
    """(ortak gövde, [(etiket, şık metni), ...]) döndürür. Şıklar a, b, c... sırasıyla değilse None."""
    parcalar = ETIKET.split(soru)
    if len(parcalar) < 5:                          # en az iki şık: gövde, a, metin, b, metin
        return None
    govde, etiketler, metinler = parcalar[0].strip(), parcalar[1::2], parcalar[2::2]
    beklenen = [chr(ord("a") + i) for i in range(len(etiketler))]
    if [e.lower() for e in etiketler] != beklenen:
        return None
    return govde, [(e.lower(), m.strip()) for e, m in zip(etiketler, metinler)]


def sik_turu(metin: str) -> str:
    # 'Yakınsar mı? Nedenini açıklayınız.' bir KARAR sorusudur: 'açıkla/yorumla' tek başına analiz demek değildir;
    # analiz için gerçek değer, hata ya da kat karşılaştırması da geçmelidir (görülmemiş set 2, H12 a)
    if KARAR.search(metin) and not re.search(r"gerçek\s+(değer|yol|sonuç|integral)|hata|kat\b", metin, re.I):
        return "karar"
    if ANALIZ.search(metin) and not PARAMETRE.search(metin):
        return "analiz"
    if KARAR.search(metin):
        return "karar"
    return "hesap"


TOLERANS = re.compile(r"(10\s*\^\s*\(?\s*-\s*\d+\s*\)?|\d+(?:[.,]\d+)?(?:[eE]-?\d+)?)\s*"
                      r"(?:toleransla|toleransıyla|hassasiyetle|hassasiyetinde|duyarlılıkla)", re.I)


def ortak_tolerans(sik_listesi) -> str:
    """Bütün şıklar için geçerli tek bir tolerans yazılmışsa onu döndürür (ör. K4'te '10^-6' yalnızca son
    şıkta yazılı ama 'bulunuz' fiili üç şıkkı da kapsıyor). Farklı şıklarda farklı tolerans varsa ''."""
    bulunan = {re.sub(r"\s+", "", m.group(1)) for _, metin in sik_listesi for m in TOLERANS.finditer(metin)}
    return bulunan.pop() if len(bulunan) == 1 else ""


def onceki_baglam(metin: str, onceki_metinler: list) -> str:
    """'aynı andaki ivmeyi' gibi önceki şıkka gönderme yapan şıkka, önceki şıkta yazan 'ad = sayı' değerlerini ekler
    ('(b) aynı andaki ivme' → '... (t = 2)'). Şık tek başına modele gittiği için bu bilgi aksi hâlde kaybolur
    (görülmemiş set 2, H14 b)."""
    if not re.search(r"\baynı\s+(an|nokta|değer|zaman|yer)", metin, re.I):
        return metin
    for onceki in reversed(onceki_metinler):
        degerler = re.findall(r"(?<![\w])[A-Za-z]\s*=\s*[-+−]?\d+(?:[.,]\d+)?", onceki)
        if degerler:
            return f"{metin.rstrip()} ({', '.join(degerler)})"
    return metin


def alt_soru(govde: str, metin: str, tolerans: str = "") -> str:
    """Modelin göreceği şık sorusu: ortak gövde + yalnızca bu şıkkın metni.
    'basit trapez,' / 'h = 0,1 ve' gibi fiilsiz şıklar (fiil son şıkta yazılmış) tamamlanır; başka bir şıkta
    yazılmış ortak tolerans, toleransı olmayan şıkka eklenir."""
    m = re.sub(r"[\s,;]*(\bve\b)?[\s,;]*$", "", metin)
    if tolerans and not re.search(r"toleran", m, re.I):
        m += f" {tolerans} toleransla"
    if not re.search(r"(ınız|iniz|unuz|ünüz|mi|mı|mu|mü)\b", m):
        m += " hesaplayınız."
    return f"{govde} {m}".strip()


# ------------------------------------------------------------------ karar şıkkı
def karara_cevir(sik: Sik, metin: str) -> Sik:
    """Çözücünün sonucunu 'Evet/Hayır + gerekçe' kararına çevirir. Karar sorusu cevaplandığı için şık başarılıdır."""
    if not sik.tablolar:
        # Yöntem hiç çalışmadı (form/ifade hatası, yanlış konu...). Bu bir "Hayır" kanıtı DEĞİLDİR:
        # yoksa yanlış sınıflandırılan bir soru bile şans eseri "yakınsamaz" cevabı almış olurdu (S2, ilk pilot).
        sik.yorum = sik.yorum + ["Karar verilemedi: yöntem soruda verilen değerlerle çalıştırılamadı."]
        return sik
    soru_yakinsama = bool(re.search(r"yakınsa", metin, re.I))
    if sik.basarili:
        karar = "Evet, yakınsar" if soru_yakinsama else "Evet, uygulanabilir"
    else:
        karar = "Hayır, yakınsamaz" if soru_yakinsama else "Hayır, uygulanamaz"
    gerekce = [d.replace("Durma nedeni: ", "") for d in sik.dogrulama if d.startswith(("Durma nedeni", "Uyarı"))]
    gerekce += [f"{k.ad}: {k.deger}" for k in sik.kontroller if k.durum in ("uygun_degil", "uyari")]
    eski = sik.sonuc
    sik.sonuc = f"<b>Karar: {karar}.</b> " + ("Gerekçe: " + " ".join(gerekce[:3]) if gerekce else "")
    if sik.basarili:
        sik.sonuc += f" Sonuç: {eski}"
    sik.yorum = sik.yorum + ["Bu şık bir karar sorusu: yöntem soruda verilen değerlerle çalıştırıldı ve karar "
                             "yöntemin kendi kontrollerinden (durma nedeni, ön koşullar) kod tarafından çıkarıldı."]
    sik.basarili = True
    return sik


# ------------------------------------------------------------------ analiz şıkkı
def _sayi_oku(metin):
    return float(metin.replace(",", "."))


def _gercek_deger(metin: str, onceki: list):
    """Gerçek değer: önce şık metninden ('Gerçek değer 2'), yoksa önceki şıkların bağımsız kontrolünden."""
    m = re.search(r"gerçek\s+değer\w*\s*(?:olan\s+)?(?:=\s*)?([-+]?\d+(?:[.,]\d+)?)", metin, re.I)
    if m:
        return _sayi_oku(m.group(1)), "soru metninden"
    for s in onceki:
        if s.referans is not None:
            return float(s.referans), "analitik (sembolik) hesap; bağımsız kontrolden"
    return None, ""


def _kat(r):
    return f"{round(r):d}" if r >= 3 else f"{r:.2f}"


def analiz_siki(etiket: str, metin: str, onceki: list) -> Sik:
    gorev = metin
    gercek, kaynak = _gercek_deger(metin, onceki)
    satirlar = [(ad, p, v) for s in onceki if s.basarili for ad, p, v in s.degerler
                if ad in ("n", "h") and isinstance(v, float)]
    if gercek is None or not satirlar:
        return Sik(etiket, gorev, sonuc="<b>Çözülemedi:</b> karşılaştırma için gerçek değer ya da önceki "
                   "şıkların sayısal sonuçları bulunamadı.", basarili=False)
    kontroller = [Kontrol("Gerçek değer", f"{sayi(gercek, 10)} ({kaynak})", "uygun")]
    tablo = [{"parametre": f"{ad} = {sayi(p)}", "yaklaşık değer": v, "mutlak hata": abs(v - gercek)}
             for ad, p, v in satirlar]
    yorum, oranlar = [], []
    for (ad1, p1, v1), (ad2, p2, v2) in zip(satirlar, satirlar[1:]):
        if ad1 != ad2:
            continue
        e1, e2 = abs(v1 - gercek), abs(v2 - gercek)
        adim = (p2 / p1) if ad1 == "n" else (p1 / p2)            # adımın kaç kat küçüldüğü (h ∝ 1/n)
        if e2 <= 0 or adim <= 1:
            continue
        r = e1 / e2
        mertebe = math.log(r) / math.log(adim)
        oranlar.append((ad1, p1, p2, adim, r, mertebe))
        yorum.append(f"{ad1} = {sayi(p1)} → {sayi(p2)} (adım {sayi(adim, 4)} kat küçüldü): hata {sayi(e1, 3)} → "
                     f"{sayi(e2, 3)}, yaklaşık {_kat(r)} kat azalır; gözlenen mertebe ≈ {mertebe:.2f}.")
    if oranlar:
        ortalama = sum(o[5] for o in oranlar) / len(oranlar)
        if abs(ortalama - round(ortalama)) < 0.3:
            yorum.append(f"Hata adımın yaklaşık {round(ortalama)}. kuvvetiyle azalıyor: kesme hatası "
                         f"O(h^{round(ortalama)}).".replace("h^2", "h²").replace("h^1", "h"))
    if any(ad == "n" and p == 1 for ad, p, _ in satirlar):
        e = next(abs(v - gercek) for ad, p, v in satirlar if ad == "n" and p == 1)
        yorum.append(f"Basit trapez (n = 1) eğriyi uç noktalarını birleştiren tek bir doğru parçasıyla "
                     f"yaklaşıklar; eğrinin aralık içindeki biçimini hiç görmediği için hatası büyüktür ({sayi(e, 4)}).")
    if len(satirlar) == 1:
        ad, p, v = satirlar[0]
        sonuc = f"<b>Gerçek değer:</b> {sayi(gercek, 10)},  <b>mutlak hata:</b> {sayi(abs(v - gercek), 10)}"
    else:
        son = oranlar[-1] if oranlar else None
        sonuc = ("<b>Mutlak hatalar:</b> " + ",  ".join(f"{ad} = {sayi(p)}: {sayi(abs(v - gercek), 4)}"
                                                       for ad, p, v in satirlar)
                 + (f";  {son[0]} {sayi(son[1])} → {sayi(son[2])}: hata yaklaşık {_kat(son[4])} kat azalır"
                    if son else ""))
    return Sik(etiket, gorev, yontem="Önceki şıkların sonuçları gerçek değerle karşılaştırıldı (kod).",
               kontroller=kontroller, formuller=["mutlak hata = |yaklaşık − gerçek|",
                                                 "gözlenen mertebe p = log(e₁/e₂) / log(h₁/h₂)"],
               tablolar=[("Hata karşılaştırması", tablo)], sonuc=sonuc, yorum=yorum)


def karsilastirma_notu(siklar: list) -> str:
    """Aynı problemi farklı yöntemlerle çözen şıklar için iterasyon karşılaştırması (ör. K4)."""
    satir = []
    for s in siklar:
        for baslik, sonuc in s.tablolar:
            if hasattr(sonuc, "iterasyonlar") and s.basarili:
                satir.append(f"({s.etiket}) {baslik.replace(' iterasyon tablosu', '')}: "
                             f"{len(sonuc.iterasyonlar)} iterasyon, {sonuc.fonksiyon_degerlendirme} fonksiyon değerlendirmesi")
                break
    return ("<b>Yöntemlerin karşılaştırması:</b> " + ";  ".join(satir) + ".") if len(satir) > 1 else ""
