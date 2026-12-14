"""Kavram açıklama soruları (RAG): notlarda arama -> LLM'e yalnızca bulunan parçalar verilir ->
cevap KOD ile denetlenir (kaynak numarası, sayılar, talimat sızıntısı) -> PDF şıkkı.

Model başarısız olsa bile kullanıcı boş kalmaz: bulunan not parçaları PDF'te aynen gösterilir."""
import re

from pdfgen.sheet import Kontrol, Sik, m
from rag.ara import dizin

from . import llm
from .schemas import KAVRAM_TALIMATI
from .solvers import sorudaki_sayilar, soruda_var

PARCA_SAYISI = 3
SIZINTI_IPUCLARI = ("numaralandırılmış", "köşeli parantez", "YALNIZCA", "Sayısal hesap yapma", "asistanısın")
YOK_CUMLESI = "Notlarda bu sorunun cevabı yok"
# Modelin "notlarda cevap yok" anlamına gelen cümleleri (farklı söyleyişleriyle)
YOK_KALIBI = re.compile(r"notlarda[^.!?\n]{0,40}(cevab|bilgi|açıklama)[^.!?\n]{0,25}(yok|bulunm|yer alm)", re.I)


def notlardan_parcalar(sorgu: str, k: int = PARCA_SAYISI) -> list:
    return dizin().ara(sorgu, k=k)


def parca_etiketi(p: dict) -> str:
    return f"{p['konu']} › {p['baslik']} ({p['kaynak']})"


def _mesaj(soru: str, parcalar: list) -> str:
    notlar = "\n\n".join(f"[{i}] {p['baslik']}: {p['metin']}" for i, p in enumerate(parcalar, 1))
    return f"DERS NOTU PARÇALARI:\n{notlar}\n\nSORU: {soru}"


def kavram_sik(soru: str, model: str, kayit: dict, gorev: str = "Kavram açıklama") -> Sik:
    parcalar = notlardan_parcalar(soru)
    kayit["rag"] = [{"kaynak": parca_etiketi(p), "puan": p["puan"], "kapsama": p["kapsama"]} for p in parcalar]
    yontem = (f"Ders notlarında BM25 ile arama yapıldı; en ilgili {PARCA_SAYISI} parçaya kadar dil modeline verildi. "
              "Model yalnızca bu parçalara dayanarak ve kaynak numarası göstererek cevap yazdı; cevap kod ile denetlendi.")
    kontroller = [Kontrol("Not araması", f"{len(parcalar)} ilgili parça bulundu"
                          + (f" (en yüksek BM25 puanı {parcalar[0]['puan']})" if parcalar else ""),
                          "uygun" if parcalar else "uygun_degil")]
    tablo = [{"#": i, "Kaynak": parca_etiketi(p), "BM25": p["puan"], "Kapsama": p["kapsama"]}
             for i, p in enumerate(parcalar, 1)]
    not_metinleri = [f"<b>[{i}] {m(parca_etiketi(p))}</b><br/>{m(p['metin'])}" for i, p in enumerate(parcalar, 1)]
    if not parcalar:
        return Sik("A", gorev, yontem=yontem, kontroller=kontroller,
                   sonuc="<b>Notlarda bu soruyla ilgili bir bölüm bulunamadı.</b>",
                   yorum=["Sistem notlarda olmayan bilgiyi uydurmaz. Soru notların kapsamı dışında olabilir."],
                   basarili=False)

    cevap, k = llm.metin_sor(model, KAVRAM_TALIMATI, _mesaj(soru, parcalar))
    kayit["asamalar"].append({"asama": "kavram_cevabi", "cevap": cevap, **k})

    dogrulama, basarili = [], True
    ham_cevap = cevap
    # Küçük modeller bazen cevabı yazıp sonuna talimattaki "Notlarda bu sorunun cevabı yok." cümlesini de ekler.
    # Geriye kaynak numaralı gerçek bir açıklama kalıyorsa o cümle atılır; cevabın tamamı "yok" ise atılmaz.
    yok_temizlendi = False
    if YOK_KALIBI.search(cevap):
        kalan = " ".join(c for c in re.split(r"(?<=[.!?])\s+", cevap) if not YOK_KALIBI.search(c))
        if len(kalan.strip()) >= 40:       # geriye gerçek bir açıklama kaldıysa onu kullan
            cevap, yok_temizlendi = kalan.strip(), True
    sizinti = any(ip.lower() in cevap.lower() for ip in SIZINTI_IPUCLARI)
    atiflar = sorted({int(n) for n in re.findall(r"\[(\d+)\]", cevap)})
    gecersiz = [n for n in atiflar if not 1 <= n <= len(parcalar)]
    notlarda = sorudaki_sayilar(" ".join(p["metin"] for p in parcalar) + " " + soru) | {0.0, 1.0, 2.0}
    cevap_sayilari = sorudaki_sayilar(re.sub(r"\[\d+\]", "", cevap))
    uydurma_sayilar = sorted(v for v in cevap_sayilari if not soruda_var(v, notlarda))
    yok_dedi = bool(YOK_KALIBI.search(cevap))

    if len(cevap.strip()) < 15:
        kontroller.append(Kontrol("Cevap uzunluğu", "model boş veya çok kısa cevap verdi", "uygun_degil"))
        basarili = False
    if sizinti:
        kontroller.append(Kontrol("Talimat sızıntısı", "cevap talimat cümleleri içeriyor", "uygun_degil"))
        basarili = False
    if yok_temizlendi:
        kontroller.append(Kontrol("Gereksiz 'yok' cümlesi", "model cevabı yazıp sonuna 'notlarda cevap yok' da "
                                  "ekledi; çelişen o cümle çıkarıldı", "uyari"))
    if yok_dedi:
        kontroller.append(Kontrol("Modelin değerlendirmesi", "notlarda cevap yok dedi", "uyari"))
    elif not atiflar:
        kontroller.append(Kontrol("Kaynak gösterme", "cevapta [n] kaynak numarası yok", "uyari"))
    else:
        kontroller.append(Kontrol("Kaynak gösterme", "kullanılan parçalar: " + ", ".join(f"[{n}]" for n in atiflar)
                                  + (f"; geçersiz: {gecersiz}" if gecersiz else ""),
                                  "uyari" if gecersiz else "uygun"))
    kontroller.append(Kontrol("Sayı kontrolü", "cevaptaki sayıların hepsi notlarda/soruda geçiyor" if not uydurma_sayilar
                              else f"notlarda olmayan sayılar: {[round(v, 6) for v in uydurma_sayilar]}",
                              "uygun" if not uydurma_sayilar else "uyari"))
    dogrulama.append("Cevaptaki köşeli parantezli numaralar, 4. bölümde metni verilen not parçalarına karşılık gelir. "
                     "Kod; kaynak numaralarını, cevaptaki sayıların notlarda geçip geçmediğini ve talimat "
                     "sızıntısını denetledi.")
    if sizinti or yok_dedi:
        sonuc = ("<b>Dil modeli güvenilir bir cevap üretemedi.</b> Notlardaki ilgili bölümler 4. bölümde aynen "
                 "verilmiştir.")
        # Notlarda ilgili bölüm bulunduğu hâlde "yok" demek de başarısızlıktır (deneylerde öyle sayılır)
        basarili = False
        # Şeffaflık: modelin reddedilen ham cevabı da gösterilir (hatayı incelemek için)
        dogrulama.append("<b>Modelin ham cevabı (kullanılmadı):</b> " + m(ham_cevap[:600] or "(boş)"))
    else:
        sonuc = "<br/>".join(m(satir) for satir in cevap.splitlines() if satir.strip())
        sonuc = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", sonuc)      # model **kalın** yazarsa PDF'te kalın göster
    return Sik("A", gorev, yontem=yontem, kontroller=kontroller,
               cozum_metni=["<b>Notlardan bulunan parçalar</b>"] + not_metinleri,
               tablolar=[("Arama sonuçları (BM25)", tablo)], dogrulama=dogrulama, sonuc=sonuc,
               yorum=["Kaynak: " + "; ".join(f"[{i}] {parca_etiketi(p)}" for i, p in enumerate(parcalar, 1)
                                             if not atiflar or i in atiflar)],   # sadece cevapta kullanılanlar
               basarili=basarili)


def yontem_notu(sorgu: str) -> str:
    """Hesap sorularında, kullanılan yöntemle ilgili notun ilk iki cümlesi (kaynağıyla)."""
    parcalar = notlardan_parcalar(sorgu, k=1)
    if not parcalar:
        return ""
    p = parcalar[0]
    cumleler = re.split(r"(?<=[.!?])\s+", p["metin"])
    ozet = " ".join(cumleler[:2])
    return f"<br/><i>Ders notlarından:</i> {m(ozet)} <font size='7.5'>[{m(parca_etiketi(p))}]</font>"
