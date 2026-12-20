"""PDF cevap kâğıdı üretici.

Yönergedeki 6 bölüm: 1) Problem tanımı  2) Matematiksel model  3) Yöntem  4) Çözüm
5) Doğrulama  6) Sonuç. Çok şıklı sorularda 1-2 bir kez, 3-6 her şık için yazılır.
Sayılar her zaman hesaplama motorunun Sonuc kayıtlarından alınır; bu modül hesap yapmaz.
"""
import datetime
import math
import platform
from dataclasses import dataclass, field
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.fonts import addMapping
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Frame, KeepTogether, PageTemplate,
                                Paragraph, Spacer, Table, TableStyle)

FONT_KLASORU = Path(__file__).parent / "fonts"

# ----------------------------------------------------------------------------- yazı tipleri
pdfmetrics.registerFont(TTFont("Govde", str(FONT_KLASORU / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("GovdeKalin", str(FONT_KLASORU / "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("Kod", str(FONT_KLASORU / "DejaVuSansMono.ttf")))
for kalin in (0, 1):
    for italik in (0, 1):
        addMapping("Govde", kalin, italik, "GovdeKalin" if kalin else "Govde")

MUREKKEP = colors.HexColor("#1f2933")
SOLUK = colors.HexColor("#5f6b7a")
VURGU = colors.HexColor("#1d4e89")
VURGU_ZEMIN = colors.HexColor("#e8eff8")
IYI, IYI_ZEMIN = colors.HexColor("#1e6b3a"), colors.HexColor("#e7f4ec")
UYARI, UYARI_ZEMIN = colors.HexColor("#9a5b00"), colors.HexColor("#fdf3e1")
KOTU, KOTU_ZEMIN = colors.HexColor("#a12622"), colors.HexColor("#fbeaea")
CIZGI = colors.HexColor("#cfd6de")
GRI_ZEMIN = colors.HexColor("#f3f5f7")
GENISLIK = A4[0] - 36 * mm


def _stil(ad, **k):
    return ParagraphStyle(ad, **{"fontName": "Govde", "fontSize": 9.6, "leading": 13.6,
                                 "textColor": MUREKKEP, **k})


S_GOVDE = _stil("govde", spaceAfter=4)
S_KUCUK = _stil("kucuk", fontSize=8.2, leading=11, textColor=SOLUK)
S_HUCRE = _stil("hucre", fontSize=8.4, leading=11)
S_HUCRE_K = _stil("hucrek", fontName="GovdeKalin", fontSize=8.4, leading=11)
S_TABLO = _stil("tablo", fontName="Kod", fontSize=7.2, leading=9.2, alignment=TA_RIGHT)
S_TABLO_B = _stil("tablob", fontName="GovdeKalin", fontSize=7.2, leading=9.2, alignment=TA_CENTER)
S_BOLUM = _stil("bolum", fontName="GovdeKalin", fontSize=11, leading=15, textColor=VURGU,
                spaceBefore=8, spaceAfter=4)
S_SIK = _stil("sik", fontName="GovdeKalin", fontSize=13, leading=17, textColor=colors.white)
S_FORMUL = _stil("formul", fontName="Kod", fontSize=9, leading=13, leftIndent=8)


def m(metin) -> str:
    """Düz metni Paragraph için güvenli hale getirir (< > & kaçışı)."""
    return escape(str(metin))


def sayi(v, basamak: int = 8) -> str:
    """Sayıyı tabloda göstermek için biçimlendirir (nan -> '-', büyük/küçük sayılar bilimsel)."""
    if v is None:
        return "-"
    if isinstance(v, bool):
        return "evet" if v else "hayır"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        if math.isnan(v):
            return "-"
        return f"{v:.{basamak}g}"
    if isinstance(v, complex):
        return f"{v.real:.{basamak}g}{v.imag:+.{basamak}g}i"
    return str(v)


# ----------------------------------------------------------------------------- veri yapıları
@dataclass
class Kontrol:
    """Yöntem bölümündeki bir uygulanabilirlik/yakınsama kontrolü."""
    ad: str
    deger: str
    durum: str          # "uygun", "uyari", "uygun_degil"


@dataclass
class Sik:
    """Bir şıkkın 3-6. bölümleri."""
    etiket: str                                  # "A", "B", ...
    gorev: str                                   # şıkkın sorduğu
    yontem: str = ""                             # 3) yöntem ve seçim gerekçesi
    kontroller: list = field(default_factory=list)     # [Kontrol]
    formuller: list = field(default_factory=list)      # 4) kullanılan formüller (metin)
    cozum_metni: list = field(default_factory=list)    # 4) paragraflar
    tablolar: list = field(default_factory=list)       # 4) [(başlık, Sonuc veya satır listesi)]
    dogrulama: list = field(default_factory=list)      # 5) paragraflar
    sonuc: str = ""                              # 6) birimli nihai cevap
    yorum: list = field(default_factory=list)          # 6) yorum / başarısızlık açıklaması
    basarili: bool = True
    # PDF'e yazılmaz; çok şıklı sorularda sonraki şıkların (hata analizi) kullanması için:
    degerler: list = field(default_factory=list)       # [(parametre adı, parametre değeri, sonuç)] ör. ("n", 8, 80.5)
    referans: object = None                            # bağımsız kontrolün verdiği gerçek değer (varsa)


@dataclass
class CevapKagidi:
    baslik: str
    soru_metni: str
    verilenler: list = field(default_factory=list)     # [(ad, değer, birim, açıklama)]
    bilinmeyenler: list = field(default_factory=list)  # [(ad, birim, açıklama)]
    varsayimlar: list = field(default_factory=list)
    model: list = field(default_factory=list)          # paragraflar
    model_formulleri: list = field(default_factory=list)
    siklar: list = field(default_factory=list)         # [Sik]
    kunye: dict = field(default_factory=dict)


# ----------------------------------------------------------------------------- yardımcı çiziciler
def _kutu(baslik, satirlar, cizgi, zemin):
    icerik = [Paragraph(f"<font color='{cizgi.hexval()}'><b>{m(baslik)}</b></font>", S_HUCRE)]
    icerik += [Paragraph(s, S_HUCRE) for s in satirlar]
    t = Table([[icerik]], colWidths=[GENISLIK])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), zemin), ("LINEBEFORE", (0, 0), (0, -1), 3, cizgi),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                           ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return t


def _bilgi_tablosu(satirlar, genislikler, baslik=True):
    veri = [[Paragraph(m(h), S_HUCRE_K if baslik and i == 0 else S_HUCRE) for h in satir]
            for i, satir in enumerate(satirlar)]
    t = Table(veri, colWidths=[g * GENISLIK for g in genislikler], repeatRows=1 if baslik else 0)
    stil = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.4, CIZGI),
            ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if baslik:
        stil += [("BACKGROUND", (0, 0), (-1, 0), VURGU_ZEMIN), ("LINEBELOW", (0, 0), (-1, 0), 0.8, VURGU)]
    t.setStyle(TableStyle(stil))
    return t


def iterasyon_tablosu(kaynak, basamak: int | None = None):
    """Sonuc.iterasyonlar (ya da sözlük listesi) -> sayfalara bölünebilen, başlığı tekrarlanan tablo.
    Sütun sayısı arttıkça basamak sayısı ve yazı boyutu küçültülür ki sayılar hücreye sığsın."""
    satirlar = kaynak.iterasyonlar if hasattr(kaynak, "iterasyonlar") else kaynak
    if not satirlar:
        return Paragraph("<i>(iterasyon yok)</i>", S_KUCUK)
    basliklar = list(satirlar[0].keys())
    k = len(basliklar)
    if basamak is None:
        basamak = 9 if k <= 5 else (8 if k <= 7 else 7)
    yazi = S_TABLO if k <= 7 else _stil("tablo_k", fontName="Kod", fontSize=6.6, leading=8.6, alignment=TA_RIGHT)
    veri = [[Paragraph(m(b), S_TABLO_B) for b in basliklar]]
    for s in satirlar:
        veri.append([Paragraph(m(sayi(s.get(b), basamak)), yazi) for b in basliklar])
    t = Table(veri, repeatRows=1, colWidths=[GENISLIK / len(basliklar)] * len(basliklar))
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), VURGU_ZEMIN),
                           ("LINEBELOW", (0, 0), (-1, 0), 0.8, VURGU),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GRI_ZEMIN]),
                           ("ALIGN", (0, 0), (-1, -1), "RIGHT"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                           ("LEFTPADDING", (0, 0), (-1, -1), 2), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                           ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5)]))
    return t


def _kontrol_tablosu(kontroller):
    isaret = {"uygun": ("✓ uygun", IYI), "uyari": ("⚠ uyarı", UYARI), "uygun_degil": ("✗ uygun değil", KOTU)}
    veri = [[Paragraph("Kontrol", S_HUCRE_K), Paragraph("Değer / gerekçe", S_HUCRE_K), Paragraph("Durum", S_HUCRE_K)]]
    for k in kontroller:
        yazi, renk = isaret.get(k.durum, (k.durum, SOLUK))
        veri.append([Paragraph(m(k.ad), S_HUCRE), Paragraph(m(k.deger), S_HUCRE),
                     Paragraph(f"<font color='{renk.hexval()}'><b>{m(yazi)}</b></font>", S_HUCRE)])
    t = Table(veri, colWidths=[0.30 * GENISLIK, 0.52 * GENISLIK, 0.18 * GENISLIK], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), VURGU_ZEMIN), ("LINEBELOW", (0, 0), (-1, -1), 0.4, CIZGI),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 4),
                           ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    return t


# ----------------------------------------------------------------------------- belge
class _Belge(BaseDocTemplate):
    def __init__(self, dosya, ust_bilgi, **kw):
        super().__init__(dosya, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                         topMargin=20 * mm, bottomMargin=16 * mm, **kw)
        self.ust_bilgi = ust_bilgi
        cerceve = Frame(18 * mm, 16 * mm, GENISLIK, A4[1] - 36 * mm, id="c")
        self.addPageTemplates([PageTemplate(id="s", frames=[cerceve], onPage=self._sus)])

    def _sus(self, c, doc):
        c.saveState()
        c.setFont("Govde", 7.6)
        c.setFillColor(SOLUK)
        c.drawString(18 * mm, A4[1] - 12 * mm, self.ust_bilgi)
        c.drawRightString(A4[0] - 18 * mm, 9 * mm, f"Sayfa {doc.page}")
        c.drawString(18 * mm, 9 * mm, "Sayılar hesaplama motorunun kayıtlarından doğrudan aktarılmıştır.")
        c.setStrokeColor(CIZGI)
        c.setLineWidth(0.5)
        c.line(18 * mm, A4[1] - 14 * mm, A4[0] - 18 * mm, A4[1] - 14 * mm)
        c.restoreState()


def _sik_basligi(sik: Sik):
    renk = IYI if sik.basarili else KOTU
    t = Table([[Paragraph(f"Şık {m(sik.etiket)}", S_SIK), Paragraph(m(sik.gorev), _stil("g", textColor=MUREKKEP))]],
              colWidths=[0.14 * GENISLIK, 0.86 * GENISLIK])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, 0), renk), ("BACKGROUND", (1, 0), (1, 0), VURGU_ZEMIN),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 7),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return t


def cevap_kagidi_olustur(kagit: CevapKagidi, dosya_yolu) -> Path:
    """CevapKagidi verisinden PDF üretir ve dosya yolunu döndürür."""
    dosya_yolu = Path(dosya_yolu)
    dosya_yolu.parent.mkdir(parents=True, exist_ok=True)
    A = []

    # Başlık ve soru
    A.append(Paragraph("CEVAP KÂĞIDI", _stil("k", fontName="GovdeKalin", fontSize=9, textColor=VURGU)))
    A.append(Paragraph(m(kagit.baslik), _stil("b", fontName="GovdeKalin", fontSize=17, leading=22, spaceAfter=6)))
    A.append(_kutu("Soru", [m(s) for s in kagit.soru_metni.split("\n") if s.strip()], VURGU, VURGU_ZEMIN))
    A.append(Spacer(1, 4))

    # 1) Problem tanımı
    A.append(Paragraph("1. Problem tanımı", S_BOLUM))
    if kagit.verilenler:
        A.append(Paragraph("<b>Verilenler</b>", S_GOVDE))
        A.append(_bilgi_tablosu([["Ad", "Değer", "Birim", "Açıklama"]] +
                                [[a, sayi(d), b, ac] for a, d, b, ac in kagit.verilenler], [0.12, 0.25, 0.13, 0.50]))
    if kagit.bilinmeyenler:
        A.append(Paragraph("<b>Bilinmeyenler</b>", S_GOVDE))
        A.append(_bilgi_tablosu([["Ad", "Birim", "Açıklama"]] + [list(b) for b in kagit.bilinmeyenler],
                                [0.12, 0.13, 0.75]))
    if kagit.varsayimlar:
        A.append(Paragraph("<b>Varsayımlar</b>", S_GOVDE))
        for v in kagit.varsayimlar:
            A.append(Paragraph(m(v), _stil("v", leftIndent=10, bulletIndent=2), bulletText="•"))

    # 2) Matematiksel model
    A.append(Paragraph("2. Matematiksel model", S_BOLUM))
    for p in kagit.model:
        A.append(Paragraph(p, S_GOVDE))
    for f in kagit.model_formulleri:
        A.append(Paragraph(f, S_FORMUL))

    # Şıklar: 3) Yöntem 4) Çözüm 5) Doğrulama 6) Sonuç
    for sik in kagit.siklar:
        A.append(CondPageBreak(70 * mm))
        A.append(Spacer(1, 6))
        A.append(_sik_basligi(sik))
        A.append(Paragraph(f"3. Yöntem ({m(sik.etiket)})", S_BOLUM))
        if sik.yontem:
            A.append(Paragraph(sik.yontem, S_GOVDE))
        if sik.kontroller:
            A.append(_kontrol_tablosu(sik.kontroller))

        A.append(Paragraph(f"4. Çözüm ({m(sik.etiket)})", S_BOLUM))
        if not (sik.formuller or sik.cozum_metni or sik.tablolar):
            A.append(Paragraph("Bu şıkta iteratif bir hesap yoktur; gerekli değerler 3. bölümdeki kontrol tablosunda "
                               "hesaplanmıştır." if sik.basarili else
                               "Ön kontroller sağlanmadığı için hesaplama yapılmadı; nedeni 3. ve 6. bölümlerdedir.",
                               S_KUCUK))
        for f in sik.formuller:
            A.append(Paragraph(f, S_FORMUL))
        for p in sik.cozum_metni:
            A.append(Paragraph(p, S_GOVDE))
        for baslik, kaynak in sik.tablolar:
            A.append(CondPageBreak(30 * mm))
            A.append(Paragraph(f"<b>{m(baslik)}</b>", S_KUCUK))
            A.append(iterasyon_tablosu(kaynak))
            A.append(Spacer(1, 4))

        A.append(Paragraph(f"5. Doğrulama ({m(sik.etiket)})", S_BOLUM))
        if not sik.dogrulama:
            A.append(Paragraph("—", S_KUCUK))
        for p in sik.dogrulama:
            A.append(Paragraph(p, S_GOVDE))

        A.append(Paragraph(f"6. Sonuç ({m(sik.etiket)})", S_BOLUM))
        renk, zemin = (IYI, IYI_ZEMIN) if sik.basarili else (KOTU, KOTU_ZEMIN)
        A.append(KeepTogether([_kutu("Cevap" if sik.basarili else "Çözülemedi", [sik.sonuc] + sik.yorum,
                                     renk, zemin)]))

    # Özet ve künye
    if len(kagit.siklar) > 1:
        A.append(CondPageBreak(50 * mm))
        A.append(Paragraph("Sonuçların özeti", S_BOLUM))
        A.append(_bilgi_tablosu([["Şık", "Sonuç"]] + [[s.etiket, s.sonuc.replace("<b>", "").replace("</b>", "")]
                                                     for s in kagit.siklar], [0.1, 0.9]))
    kunye = {"Oluşturulma": datetime.datetime.now().strftime("%d.%m.%Y %H:%M"),
             "Python": platform.python_version(), **kagit.kunye}
    A.append(Spacer(1, 8))
    A.append(Paragraph("Çalıştırma künyesi", S_BOLUM))
    A.append(_bilgi_tablosu([[k, str(v)] for k, v in kunye.items()], [0.3, 0.7], baslik=False))

    belge = _Belge(str(dosya_yolu), ust_bilgi=f"Yerel LLM Tabanlı Sayısal Problem Çözme Sistemi · {kagit.baslik}",
                   title=kagit.baslik, author="Sayısal çözüm sistemi")
    belge.build(A)
    return dosya_yolu
