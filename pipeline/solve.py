"""Uçtan uca çözüm: soru -> LLM (1. aşama: tür, 2. aşama: konu formu) -> kod ile çözüm -> CevapKagidi.

Kavram soruları (kavram_aciklama) RAG ile cevaplanır: notlarda arama + modelin yalnızca bulunan
parçalara dayanan cevabı (pipeline/kavram.py). rag=True iken hesap sorularında da kullanılan yöntemin
not parçası PDF'in Yöntem bölümüne kaynağıyla eklenir. rag=False deneylerdeki RAG'sız koşul içindir.

Her çalıştırmanın ham LLM cevapları ve kararları 'kayit' sözlüğünde tutulur (logs/ altına yazılır)."""
import datetime
import html
import json
import re
from pathlib import Path

import requests

from pdfgen.sheet import CevapKagidi

from . import llm
from .kavram import kavram_sik, yontem_notu
from .schemas import (KONU_SEMALARI, KONU_TALIMATLARI, SINIFLANDIRMA_SEMASI, SINIFLANDIRMA_TALIMATI,
                      SOHBET_TALIMATI, VERI_KOK_SEMASI, VERI_KOK_TALIMATI)
from .solvers import COZUCULER, fonksiyon_acik_mi, veri_ile_kok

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


def _coz(soru, model, kayit, rag):
    # 1. aşama: sınıflandırma ve problem tanımı
    sinif, k1 = llm.json_sor(model, SINIFLANDIRMA_TALIMATI, soru, SINIFLANDIRMA_SEMASI)
    kayit["asamalar"].append({"asama": "siniflandirma", "cevap": sinif, **k1})
    tur = sinif.get("soru_turu")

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
    else:
        # 2. aşama: konuya özel form
        form, k2 = llm.json_sor(model, KONU_TALIMATLARI[tur], soru, KONU_SEMALARI[tur])
        kayit["asamalar"].append({"asama": f"konu_formu:{tur}", "cevap": form, **k2})
        model_formulleri = [f"{k}: {v}" for k, v in form.items()]
        # 3. aşama (yalnızca gerekirse): kök bulmada formül yoksa ölçülmüş noktalar alınır
        if tur == "kok_bulma" and not fonksiyon_acik_mi(form.get("fonksiyon", "")):
            veri, k3 = llm.json_sor(model, VERI_KOK_TALIMATI, soru, VERI_KOK_SEMASI)
            kayit["asamalar"].append({"asama": "veri_formu:kok_bulma", "cevap": veri, **k3})
            kayit["karar"] = f"fonksiyon {form.get('fonksiyon')!r} açık bir ifade değil → formülsüz (veri noktalı) mod"
            model_formulleri = [f"{k}: {v}" for k, v in veri.items()]
            siklar = veri_ile_kok(veri, soru)
        else:
            # Kod: kontrol + yöntem seçimi + hesaplama
            sik = COZUCULER[tur](form, soru)
            sik.gorev = sinif.get("istenen") or sik.gorev
            siklar = [sik]
        if rag:   # kullanılan yöntemin ders notu (kaynağıyla) Yöntem bölümüne
            for sik in siklar:
                if sik.yontem:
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
              (["<b>Dil modelinin çıkardığı biçimsel model</b> (kod tarafından çözümlenip kontrol edildi):"]
               if model_formulleri else
               ["Bu soru hesap gerektirmiyor; cevap ders notlarından bulunan parçalara dayanıyor."]),
        model_formulleri=model_formulleri,
        siklar=siklar,
        kunye={"Dil modeli": model,
               "LLM ayarları": ", ".join(f"{k}={v}" for k, v in llm.SECENEKLER.items()),
               "LLM süreleri": ", ".join(f"{a['asama']}: {a['sure_sn']} sn" for a in kayit["asamalar"]),
               "RAG": "açık (BM25, bilgi/ klasörü)" if rag else "kapalı",
               "Açıklama metinleri": "kod şablonlarından ve ders notlarından; bütün sayılar hesaplama motorundan"},
    )
    durum = "✓ çözüldü" if basarili else "✗ çözülemedi"
    ozet = "\n   ".join(f"({s.etiket}) {_duz(s.sonuc)}" if len(siklar) > 1 else _duz(s.sonuc) for s in siklar)
    return kagit, f"{durum}: {ozet}", kayit
