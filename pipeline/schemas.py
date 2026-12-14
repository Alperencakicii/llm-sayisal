"""LLM'e verilen talimatlar ve JSON formları (şemalar).

İki aşama: 1) SINIFLANDIRMA: soru türü + problem tanımı   2) KONU FORMU: o konuya özel parametreler.
Formlar küçük tutuldu; küçük modeller büyük formlarda daha çok hata yapıyor.
"""

SORU_TURLERI = ["kok_bulma", "integral", "dogrusal_sistem", "sabit_nokta", "turev", "kavram_aciklama",
                "baska_matematik", "matematik_degil"]

# ---------------------------------------------------------------- 1. aşama
SINIFLANDIRMA_SEMASI = {
    "type": "object",
    "properties": {
        "soru_turu": {"type": "string", "enum": SORU_TURLERI},
        "ozet": {"type": "string"},
        "verilenler": {"type": "array", "items": {
            "type": "object",
            "properties": {"ad": {"type": "string"}, "deger": {"type": "string"}, "birim": {"type": "string"}},
            "required": ["ad", "deger", "birim"]}},
        "istenen": {"type": "string"},
    },
    "required": ["soru_turu", "ozet", "verilenler", "istenen"],
}

SINIFLANDIRMA_TALIMATI = (
    "Sen bir sayısal analiz asistanısın. Kullanıcının mesajını oku ve JSON formunu doldur. "
    "Hiçbir hesap yapma ve mesajda olmayan bilgi uydurma.\n"
    "- 'soru_turu':\n"
    "  'kok_bulma': bir denklemin/fonksiyonun kökünü (f(x) = 0) bulmak;\n"
    "  'integral': belirli integral / alan / toplam miktar hesabı (ör. trapez yöntemi);\n"
    "  'dogrusal_sistem': birden çok doğrusal denklemden oluşan sistem (Jacobi, Gauss-Seidel, SOR);\n"
    "  'sabit_nokta': x = g(x) biçiminde sabit nokta iterasyonu (tek denklem veya sistem);\n"
    "  'turev': bir noktada türev yaklaşımı (ileri, geri, merkezi fark);\n"
    "  'kavram_aciklama': hesap istemeyen, bir sayısal yöntemi veya kavramı açıklama, karşılaştırma, "
    "ne zaman kullanılacağını sorma (ör. 'Newton yöntemi ne zaman yakınsamaz?');\n"
    "  'baska_matematik': yukarıdakilerin dışında bir matematik işi;\n"
    "  'matematik_degil': matematik sorusu değil.\n"
    "- 'ozet': sorunun bir cümlelik Türkçe özeti.\n"
    "- 'verilenler': mesajda verilen nicelikler (ad, değer, birim); birim yoksa ''.\n"
    "- 'istenen': ne bulunması isteniyor, bir cümle."
)

# ---------------------------------------------------------------- 2. aşama: konu formları
_sayi_listesi = {"type": "array", "items": {"type": "number"}}

KONU_SEMALARI = {
    "kok_bulma": {
        "type": "object",
        "properties": {
            "yontem": {"type": "string", "enum": ["bisection", "regula_falsi", "secant", "newton_raphson",
                                                   "muller", "belirtilmemis"]},
            "fonksiyon": {"type": "string"},
            "aralik": _sayi_listesi,
            "baslangic_degerleri": _sayi_listesi,
            "tolerans": {"type": "number"},
            "max_iter": {"type": "integer"},
        },
        "required": ["yontem", "fonksiyon", "aralik", "baslangic_degerleri", "tolerans", "max_iter"],
    },
    "integral": {
        "type": "object",
        "properties": {
            "yontem": {"type": "string", "enum": ["trapez_bilesik", "trapez_basit", "belirtilmemis"]},
            "fonksiyon": {"type": "string"},
            "alt_sinir": {"type": "number"},
            "ust_sinir": {"type": "number"},
            "n_degerleri": {"type": "array", "items": {"type": "integer"}},
        },
        "required": ["yontem", "fonksiyon", "alt_sinir", "ust_sinir", "n_degerleri"],
    },
    "dogrusal_sistem": {
        "type": "object",
        "properties": {
            "yontem": {"type": "string", "enum": ["jacobi", "gauss_seidel", "sor", "belirtilmemis"]},
            "A": {"type": "array", "items": _sayi_listesi},
            "b": _sayi_listesi,
            "baslangic": _sayi_listesi,
            "omega": {"type": "number"},
            "tolerans": {"type": "number"},
            "max_iter": {"type": "integer"},
        },
        "required": ["yontem", "A", "b", "baslangic", "omega", "tolerans", "max_iter"],
    },
    "sabit_nokta": {
        "type": "object",
        "properties": {
            "denklemler": {"type": "array", "items": {"type": "string"}},
            "baslangic": _sayi_listesi,
            "tolerans": {"type": "number"},
            "max_iter": {"type": "integer"},
        },
        "required": ["denklemler", "baslangic", "tolerans", "max_iter"],
    },
    "turev": {
        "type": "object",
        "properties": {
            "fonksiyon": {"type": "string"},
            "nokta": {"type": "number"},
            "h_degerleri": _sayi_listesi,
            "fark_turu": {"type": "string", "enum": ["ileri", "geri", "merkezi", "belirtilmemis"]},
            "mertebe": {"type": "integer"},
        },
        "required": ["fonksiyon", "nokta", "h_degerleri", "fark_turu", "mertebe"],
    },
}

_ORTAK = ("Sen bir sayısal analiz asistanısın. Sorudaki bilgileri JSON formuna aktar. Hiçbir hesap yapma; "
          "soruda olmayan bir sayıyı uydurma. Soruda olmayan liste alanlarını [] bırak.\n")

KONU_TALIMATLARI = {
    "kok_bulma": _ORTAK + (
        "- 'fonksiyon': kökü aranan denklem veya fonksiyon, soruda yazıldığı gibi.\n"
        "- 'yontem': soruda adı geçen yöntem; geçmiyorsa 'belirtilmemis'.\n"
        "- 'aralik': soruda [a, b] aralığı varsa [a, b].\n"
        "- 'baslangic_degerleri': soruda x0, x1, x2 gibi başlangıç değerleri varsa onlar.\n"
        "- 'tolerans' ve 'max_iter': soruda yoksa 0.0001 ve 100."),
    "integral": _ORTAK + (
        "- 'fonksiyon': integrali alınacak fonksiyon.\n"
        "- 'alt_sinir', 'ust_sinir': integral sınırları.\n"
        "- 'n_degerleri': soruda verilen alt aralık sayıları (ör. n = 8, 16 ise [8, 16]).\n"
        "- 'yontem': 'basit trapez' geçiyorsa 'trapez_basit', 'bileşik trapez' geçiyorsa 'trapez_bilesik', "
        "yoksa 'belirtilmemis'."),
    "dogrusal_sistem": _ORTAK + (
        "- 'A': katsayılar matrisi (her denklem bir satır, değişkenler aynı sırada; olmayan değişken için 0).\n"
        "- 'b': eşitliğin sağ tarafındaki sayılar.\n"
        "- 'baslangic': soruda başlangıç vektörü varsa o.\n"
        "- 'yontem': soruda geçen yöntem; yoksa 'belirtilmemis'.\n"
        "- 'omega': SOR için gevşetme parametresi; yoksa 0.\n"
        "- 'tolerans' ve 'max_iter': soruda yoksa 0.0001 ve 100."),
    "sabit_nokta": _ORTAK + (
        "- 'denklemler': soruda verilen iterasyon fonksiyonları, her biri 'x = ...' biçiminde "
        "(sistemse her değişken için ayrı satır, ör. ['x = ...', 'y = ...']).\n"
        "- 'baslangic': başlangıç değer(ler)i, denklemlerle aynı sırada.\n"
        "- 'tolerans' ve 'max_iter': soruda yoksa 0.0001 ve 100."),
    "turev": _ORTAK + (
        "- 'fonksiyon': türevi alınacak fonksiyon.\n"
        "- 'nokta': türevin istendiği x değeri.\n"
        "- 'h_degerleri': soruda verilen adım büyüklükleri.\n"
        "- 'fark_turu': ileri, geri ya da merkezi; soruda yoksa 'belirtilmemis'.\n"
        "- 'mertebe': kaçıncı türev (birinci türev 1, ikinci türev 2)."),
}

# ---------------------------------------------------------------- 3. aşama (gerekirse): formülsüz kök bulma
# Fonksiyonun formülü yoksa (deney, simülasyon, ölçüm) yalnızca ölçülmüş noktalar ve hedef değer alınır.
VERI_KOK_SEMASI = {
    "type": "object",
    "properties": {
        "girdi_adi": {"type": "string"},
        "girdi_birimi": {"type": "string"},
        "cikti_adi": {"type": "string"},
        "cikti_birimi": {"type": "string"},
        "hedef_deger": {"type": "number"},
        "veri_noktalari": {"type": "array", "items": {
            "type": "object",
            "properties": {"girdi": {"type": "number"}, "cikti": {"type": "number"}},
            "required": ["girdi", "cikti"]}},
        "ondalik_basamak": {"type": "integer"},
    },
    "required": ["girdi_adi", "girdi_birimi", "cikti_adi", "cikti_birimi", "hedef_deger", "veri_noktalari",
                 "ondalik_basamak"],
}

VERI_KOK_TALIMATI = _ORTAK + (
    "Bu soruda fonksiyonun formülü yok; değerler deney/simülasyon/ölçümle elde ediliyor.\n"
    "- 'girdi_adi', 'girdi_birimi': ayarlanan büyüklük ve birimi.\n"
    "- 'cikti_adi', 'cikti_birimi': ölçülen/hesaplanan büyüklük ve birimi.\n"
    "- 'hedef_deger': çıktının ulaşması istenen değer.\n"
    "- 'veri_noktalari': soruda verilen BÜTÜN (girdi, çıktı) ölçümleri, soruda geçtikleri sırayla.\n"
    "- 'ondalik_basamak': girdi kaç ondalık basamağa yuvarlanmalı; soruda yoksa 0."
)

# ---------------------------------------------------------------- kavram açıklama (RAG)
KAVRAM_TALIMATI = (
    "Sen sayısal analiz dersinin asistanısın. Kullanıcının sorusunu YALNIZCA aşağıda numaralandırılmış "
    "ders notu parçalarına dayanarak Türkçe cevapla.\n"
    "- Notlardaki cümleleri mümkün olduğunca aynen kullan; kendi yorumunu ekleme.\n"
    "- Her cümlenin sonuna dayandığın parçanın numarasını köşeli parantezle yaz, ör. [1] veya [2].\n"
    "- Parçalar soruya göre arama ile seçildi; cevap genellikle bu parçaların içindedir. Notlarda olmayan bilgi ekleme.\n"
    "- Yalnızca parçalarda soruyla ilgili HİÇBİR bilgi yoksa, başka bir şey yazmadan sadece "
    "'Notlarda bu sorunun cevabı yok.' yaz.\n"
    "- Sayısal hesap yapma. En fazla 6 cümle yaz."
)

SOHBET_TALIMATI = (
    "Sen sayısal problem çözen bir asistansın. Kullanıcının mesajı bir matematik sorusu değil. "
    "Türkçe, en fazla iki cümleyle nazik ve kısa bir cevap ver; sonra kök bulma, sayısal integral, "
    "doğrusal sistemler, sabit nokta iterasyonu ve sayısal türev sorularını çözebildiğini ve bu "
    "yöntemlerle ilgili kavramları açıklayabildiğini hatırlat. "
    "Hiçbir hesap yapma ve sayısal cevap verme."
)
