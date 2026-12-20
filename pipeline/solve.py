"""Uçtan uca çözüm: soru -> LLM (1. aşama: tür, 2. aşama: konu formu) -> kod ile çözüm -> CevapKagidi.

Kavram soruları (kavram_aciklama) RAG ile cevaplanır: notlarda arama + modelin yalnızca bulunan
parçalara dayanan cevabı (pipeline/kavram.py). rag=True iken hesap sorularında da kullanılan yöntemin
not parçası PDF'in Yöntem bölümüne kaynağıyla eklenir. rag=False deneylerdeki RAG'sız koşul içindir.

Her çalıştırmanın ham LLM cevapları ve kararları 'kayit' sözlüğünde tutulur (logs/ altına yazılır)."""
import datetime
import html
import json
import traceback
import re
from pathlib import Path

import requests

from pdfgen.sheet import CevapKagidi

from . import llm
from .kavram import kavram_sik, yontem_notu
from .schemas import (KONU_SEMALARI, KONU_TALIMATLARI, SINIFLANDIRMA_SEMASI, SINIFLANDIRMA_TALIMATI,
                      SOHBET_TALIMATI, VERI_KOK_SEMASI, VERI_KOK_TALIMATI)
from .coklu import alt_soru, analiz_siki, onceki_baglam, karara_cevir, karsilastirma_notu, ortak_tolerans, sik_turu, soruyu_bol
from . import metin_okuma
from .solvers import COZUCULER, basarisiz, fonksiyon_acik_mi, veri_ile_kok

KONU_ADLARI = {"kok_bulma": "Kök bulma", "integral": "Sayısal integral", "dogrusal_sistem": "Doğrusal sistem",
               "sabit_nokta": "Sabit nokta iterasyonu", "turev": "Sayısal türev",
               "kavram_aciklama": "Kavram açıklama"}
SOHBET_SIZINTISI = ("En fazla iki cümle", "matematik sorusu değil", "Hiçbir hesap yapma", "nazik ve kısa")
SOHBET_YEDEK = ("Teşekkürler, iyiyim! Ben sayısal problem çözen bir asistanım: kök bulma, sayısal integral, "
                "doğrusal sistemler, sabit nokta iterasyonu ve sayısal türev sorularını çözebilir, bu yöntemlerle "
                "ilgili kavramları açıklayabilirim.")


def coz(soru: str, model: str, log_klasoru="logs", rag: bool = True) -> tuple:
    """(CevapKagidi veya None, kısa mesaj, kayıt) döndürür. Hiçbir durumda istisna fırlatmaz."""
    kayit = {"zaman": datetime.datetime.now().isoformat(timespec="seconds"), "model": model, "soru": soru,
             "llm_ayarlari": llm.SECENEKLER, "rag_acik": rag, "asamalar": []}
    try:
        return _coz(soru, model, kayit, rag)
    except (requests.RequestException, json.JSONDecodeError) as hata:
        kayit["hata"] = f"LLM HATASI: {hata}"
        return None, kayit["hata"], kayit
    except Exception as hata:          # kendi kodumuzdaki beklenmeyen hata: program çökmez, kayda geçer
        kayit["hata"] = f"KOD HATASI: {type(hata).__name__}: {hata}"
        kayit["iz"] = traceback.format_exc()
        return None, kayit["hata"], kayit
    finally:
        Path(log_klasoru).mkdir(exist_ok=True)
        dosya = Path(log_klasoru) / f"{kayit['zaman'].replace(':', '-')}_{model.replace(':', '_')}.json"
        dosya.write_text(json.dumps(kayit, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


# Yöntem metninde geçen ad → ders notunda aranacak kısa sorgu. Uzun yöntem metninin tamamıyla aramak
# "tolerans, iterasyon" gibi genel kelimeler yüzünden genel bölümü getiriyordu; bu yüzden sadece yöntemin adıyla aranır.
YONTEM_SORGULARI = [
    ("newton", "Newton-Raphson yöntemi"), ("bisection", "Bisection ikiye bölme yöntemi"),
    ("regula", "Regula Falsi yanlış konum yöntemi"), ("secant", "Secant kiriş yöntemi"),
    ("müller", "Müller yöntemi"), ("muller", "Müller yöntemi"),
    ("gauss_seidel", "Gauss-Seidel yöntemi"), ("gauss-seidel", "Gauss-Seidel yöntemi"),
    ("jacobi", "Jacobi yöntemi"), ("sor", "SOR aşırı gevşetme yöntemi"),
    ("basit trapez", "Basit trapez kuralı"), ("bileşik trapez", "Bileşik trapez kuralı"),
    ("g(x", "Sabit nokta iterasyon fonksiyonu"), ("merkezi", "İleri geri merkezi fark"),
    ("ileri", "İleri geri merkezi fark"), ("geri", "İleri geri merkezi fark"),
    ("kural tablosu", "Yöntem seçimi kök bulma"),
]


# Konu kontrolü: sorunun metninde bir konuya özgü yöntem/kavram adı geçiyorsa ve soru bir hesap istiyorsa,
# modelin sınıflandırması bununla çelişiyorsa KOD düzeltir. İpuçları yönergedeki yöntem adlarıdır.
KONU_IPUCLARI = {
    "kok_bulma": r"newton|bisection|ikiye bölme|secant|sekant|kiriş|regula|yanlış konum|müller|muller",
    "integral": r"trapez|integral",
    "dogrusal_sistem": r"jacobi|gauss[- ]?seidel|\bsor\b|doğrusal (denklem )?sistem",
    "sabit_nokta": r"sabit nokta|x\s*=\s*g\s*\(\s*x\s*\)",
    # yalın "türev" kelimesi yetmez: ısıtıcı sorusundaki "türev bilgisi yoktur" konuyu yanlışlıkla türev yapıyordu
    "turev": r"(birinci|ikinci|sayısal|\d\.)\s*türev|türevini|türevi\s+(hesap|bul)|(ileri|geri|merkezi) fark",
}
HESAP_FIILI = (r"hesaplayınız|bulunuz|çözünüz|uygulayarak|uygulayınız|belirleyiniz|hesaplayın\b|bulun\b|çözün\b|"
               r"uygulayın\b|belirleyin\b")


def konu_kontrolu(soru: str, tur: str) -> tuple:
    """(son konu, açıklama). Yalnızca TEK bir konunun ipucu geçiyorsa ve soru hesap istiyorsa düzeltir;
    ipucu yoksa ya da birden çok konu geçiyorsa modelin kararı korunur."""
    metin = soru.lower()
    eslesen = [k for k, kalip in KONU_IPUCLARI.items() if re.search(kalip, metin)]
    if len(eslesen) == 1 and eslesen[0] != tur and re.search(HESAP_FIILI, metin):
        return eslesen[0], (f"Dil modeli soruyu '{tur}' olarak sınıflandırdı; soruda yalnızca "
                            f"'{KONU_ADLARI[eslesen[0]]}' konusunun yöntem adı geçtiği ve soru bir hesap istediği "
                            f"için kod konuyu '{eslesen[0]}' olarak düzeltti.")
    return tur, ""


def _sayisal_mi(deger) -> bool:
    """Verilenler tablosuna yalnızca sayısal değerler girer. Model bazen denklemin terimlerini
    ('x^3', '- 2x') verilen sanıyor; harf içeren değerler (e ve 10^ gösterimi hariç) atlanır."""
    metin = str(deger).strip().replace("×10^", "e").replace("·10^", "e")
    return bool(re.fullmatch(r"[-+]?\s*\[?[\d.,\s;eE+\-]*\d[\d.,\s;eE+\-]*\]?", metin))


def _not_sorgusu(tur: str, yontem_metni: str) -> str:
    """Yöntem metninde EN ÖNCE geçen yöntem adını bulur (ilk geçen = kullanılan yöntem)."""
    metin = _duz(yontem_metni).lower()
    bulunan = [(m.start(), sorgu) for ad, sorgu in YONTEM_SORGULARI
               for m in [re.search(r"(?<![a-zçğıöşü])" + re.escape(ad) + (r"(?![a-zçğıöşü])" if len(ad) <= 3 else ""),
                                  metin)] if m]
    return min(bulunan)[1] if bulunan else KONU_ADLARI[tur]


def _duz(metin: str) -> str:
    """PDF için hazırlanmış metni terminal için düz yazıya çevirir (<b> etiketleri ve &gt; gibi kodlar)."""
    return html.unescape(re.sub(r"<[^>]+>", "", metin))


# '10^-5 toleransla', '10^-6 hassasiyetle', 'ε = 10^-4', 'tolerans = 0,001'
_TOL_SAYI = r"(10\s*\^\s*\(?\s*[-−]\s*\d+\s*\)?|\d+(?:[.,]\d+)?(?:[eE]-?\d+)?)"
TOLERANS_IFADESI = re.compile(_TOL_SAYI + r"\s*(?:toleransla|toleransıyla|hassasiyetle|hassasiyetinde|duyarlılıkla)|"
                              r"(?:ε|epsilon|tolerans)\s*=\s*" + _TOL_SAYI, re.I)


def tolerans_duzelt(form: dict, soru: str, kayit: dict) -> dict:
    """Soruda 'X toleransla' yazıyorsa formdaki tolerans KOD tarafından ona eşitlenir
    (S2 pilotu: soruda 10^-5 varken model 0.0001 yazdı)."""
    m = TOLERANS_IFADESI.search(soru)
    if not m or "tolerans" not in form:
        return form
    metin = re.sub(r"\s+", "", m.group(1) or m.group(2)).replace(",", ".").replace("−", "-")
    us = re.fullmatch(r"10\^\(?(-\d+)\)?", metin)
    deger = 10.0 ** int(us.group(1)) if us else float(metin)
    if abs((form.get("tolerans") or 0) - deger) > 1e-15:
        kayit.setdefault("form_duzeltmeleri", []).append(f"tolerans {form.get('tolerans')} → {deger:g} (soru metninden)")
        form = {**form, "tolerans": deger}
    return form


def _coklu_coz(govde, sik_listesi, tur, model, kayit):
    """Her şık için: analiz şıkkı → kod (LLM yok); hesap/karar şıkkı → gövde + şık metniyle konu formu + çözücü."""
    siklar, formuller = [], []
    kayit["siklar"] = []
    tolerans = ortak_tolerans(sik_listesi)
    for etiket, metin in sik_listesi:
        t = sik_turu(metin)
        kayit["siklar"].append({"etiket": etiket, "tur": t, "metin": metin})
        if t == "analiz":
            sik = analiz_siki(etiket, metin, siklar)
        else:
            onceki = [m for e, m in sik_listesi if e < etiket]
            ss = alt_soru(govde, onceki_baglam(metin, onceki), tolerans)
            try:
                form, k = llm.json_sor(model, KONU_TALIMATLARI[tur], ss, KONU_SEMALARI[tur])
            except json.JSONDecodeError as hata:
                kayit["asamalar"].append({"asama": f"konu_formu:{tur}:{etiket}", "hata": str(hata)})
                siklar.append(basarisiz(etiket, metin, f"dil modelinin cevabı okunamadı ({hata})."))
                continue
            kayit["asamalar"].append({"asama": f"konu_formu:{tur}:{etiket}", "alt_soru": ss, "cevap": form, **k})
            formuller += [f"({etiket}) {a}: {v}" for a, v in form.items()]
            sik = _guvenli_coz(tur, tolerans_duzelt(form, ss, kayit), ss, kayit, etiket=etiket)
            if t == "karar":
                sik = karara_cevir(sik, metin)
        sik.gorev = f"({etiket}) {metin}"
        siklar.append(sik)
    notu = karsilastirma_notu(siklar)
    if notu:
        siklar[-1].yorum.append(notu)
    return siklar, formuller


def _guvenli_coz(tur, form, soru, kayit, etiket="A"):
    """Çözücüyü çalıştırır; kodda beklenmeyen bir hata olursa (ör. lambdify 'duplicate argument') yalnızca o
    şık başarısız sayılır, hata kayda 'KOD HATASI' olarak yazılır ve diğer şıklar çözülmeye devam eder."""
    try:
        return COZUCULER[tur](form, soru, etiket=etiket)
    except Exception as hata:
        kayit.setdefault("kod_hatalari", []).append(
            {"etiket": etiket, "hata": f"{type(hata).__name__}: {hata}", "iz": traceback.format_exc()})
        return basarisiz(etiket, KONU_ADLARI.get(tur, tur),
                         f"KOD HATASI ({type(hata).__name__}: {hata}). Form kayda geçti; hata raporlanacak.")


def _coz(soru, model, kayit, rag):
    # 1. aşama: sınıflandırma ve problem tanımı
    sinif, k1 = llm.json_sor(model, SINIFLANDIRMA_TALIMATI, soru, SINIFLANDIRMA_SEMASI)
    kayit["asamalar"].append({"asama": "siniflandirma", "cevap": sinif, **k1})
    tur = sinif.get("soru_turu")
    kayit["konu_model"] = tur
    tur, konu_notu = konu_kontrolu(soru, tur)
    kayit["konu"] = tur
    if konu_notu:
        kayit["konu_duzeltme"] = konu_notu

    if tur == "matematik_degil":
        cevap = llm.serbest_sor(model, SOHBET_TALIMATI, soru)
        if any(ip.lower() in cevap.lower() for ip in SOHBET_SIZINTISI):    # model talimatı geri okuduysa
            kayit["sohbet_sizintisi"] = cevap
            cevap = SOHBET_YEDEK
        kayit["sohbet"] = cevap
        return None, f"💬 {cevap}", kayit

    model_formulleri = []
    if tur == "kavram_aciklama":
        if not rag:
            return None, "⛔ Kavram soruları ders notlarıyla (RAG) cevaplanır; bu çalıştırmada RAG kapalı.", kayit
        siklar = [kavram_sik(soru, model, kayit, gorev=sinif.get("istenen") or "Kavram açıklama")]
    elif tur not in COZUCULER:
        return None, "⛔ Bu soru sistemin çözebildiği konu gruplarından değil (kök bulma, integral, " \
                     "doğrusal sistem, sabit nokta, türev).", kayit
    elif (bolum := soruyu_bol(soru)) and tur != "kok_bulma":
        # Çok şıklı soru: her şık ayrı form + ayrı çözüm (pipeline/coklu.py)
        siklar, model_formulleri = _coklu_coz(*bolum, tur, model, kayit)
    else:
        # 2. aşama: konuya özel form
        form, k2 = llm.json_sor(model, KONU_TALIMATLARI[tur], soru, KONU_SEMALARI[tur])
        kayit["asamalar"].append({"asama": f"konu_formu:{tur}", "cevap": form, **k2})
        model_formulleri = [f"{k}: {v}" for k, v in form.items()]
        # 3. aşama (yalnızca gerekirse): kök bulmada formül yoksa ölçülmüş noktalar alınır
        # (formülsüz kök bulmanın kendi şık düzeni var; bu yüzden kök bulmada şıklara bölmeden önce bakılır)
        if tur == "kok_bulma" and not fonksiyon_acik_mi(form.get("fonksiyon", "")):
            metin_f = metin_okuma.denklem_oku(soru) or (metin_okuma.fonksiyon_tanimi(soru) or (None, None))[1]
            if metin_f:   # soruda formül AÇIKÇA yazılı: veri yolu değil (G5: 'K(q)' adı yüzünden veri yoluna düşüyordu)
                kayit.setdefault("form_duzeltmeleri", []).append(
                    f"fonksiyon {form.get('fonksiyon')!r} → soruda yazan {metin_f!r} (veri yolu yerine)")
                form = {**form, "fonksiyon": metin_f}
        if tur == "kok_bulma" and not fonksiyon_acik_mi(form.get("fonksiyon", "")):
            veri, k3 = llm.json_sor(model, VERI_KOK_TALIMATI, soru, VERI_KOK_SEMASI)
            kayit["asamalar"].append({"asama": "veri_formu:kok_bulma", "cevap": veri, **k3})
            kayit["karar"] = f"fonksiyon {form.get('fonksiyon')!r} açık bir ifade değil → formülsüz (veri noktalı) mod"
            model_formulleri = [f"{k}: {v}" for k, v in veri.items()]
            siklar = veri_ile_kok(veri, soru)
        elif bolum:
            siklar, model_formulleri = _coklu_coz(*bolum, tur, model, kayit)
        else:
            # Kod: kontrol + yöntem seçimi + hesaplama
            sik = _guvenli_coz(tur, tolerans_duzelt(form, soru, kayit), soru, kayit)
            sik.gorev = sinif.get("istenen") or sik.gorev
            siklar = [sik]
        if rag:   # kullanılan yöntemin ders notu (kaynağıyla) Yöntem bölümüne
            for sik in siklar:
                if sik.yontem and "Önceki şıkların" not in sik.yontem:
                    sik.yontem += yontem_notu(_not_sorgusu(tur, sik.yontem))

    basarili = all(s.basarili for s in siklar)
    kayit["sonuc"] = {"basarili": basarili, "sonuc": [s.sonuc for s in siklar]}

    kagit = CevapKagidi(
        baslik=KONU_ADLARI[tur],
        soru_metni=soru,
        verilenler=[(v.get("ad", ""), v.get("deger", ""), v.get("birim", ""), "modelin sorudan çıkardığı")
                    for v in sinif.get("verilenler", []) if _sayisal_mi(v.get("deger", ""))],
        bilinmeyenler=[] if tur == "kavram_aciklama" else [("?", "", sinif.get("istenen", ""))],
        varsayimlar=[n for s in siklar for n in s.cozum_metni if "Varsayım" in n or "varsayım" in n],
        model=[f"<b>Sorunun özeti (dil modeli):</b> {sinif.get('ozet', '')}"] +
              ([f"<b>Konu kontrolü (kod):</b> {konu_notu}"] if konu_notu else []) +
              (["<b>Dil modelinin çıkardığı biçimsel model</b> (kod tarafından çözümlenip kontrol edildi):"]
               if model_formulleri else
               ["Bu soru hesap gerektirmiyor; cevap ders notlarından bulunan parçalara dayanıyor."]),
        model_formulleri=model_formulleri,
        siklar=siklar,
        kunye={"Dil modeli": model,
               "LLM ayarları": ", ".join(f"{k}={v}" for k, v in llm.SECENEKLER.items()),
               "LLM süreleri": ", ".join(f"{a['asama']}: {a['sure_sn']} sn" if "sure_sn" in a else f"{a['asama']}: hata"
                                         for a in kayit["asamalar"]),
               "RAG": "açık (BM25, bilgi/ klasörü)" if rag else "kapalı",
               "Açıklama metinleri": "kod şablonlarından ve ders notlarından; bütün sayılar hesaplama motorundan"},
    )
    durum = "✓ çözüldü" if basarili else "✗ çözülemedi"
    ozet = "\n   ".join(f"({s.etiket}) {_duz(s.sonuc)}" if len(siklar) > 1 else _duz(s.sonuc) for s in siklar)
    return kagit, f"{durum}: {ozet}", kayit
