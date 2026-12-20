"""RAM ve VRAM kullanımını arka planda ölçüp tepe (en yüksek) değerleri tutar.

Kullanım:
    with TepeOlcer() as olcer:
        ...  # ölçülecek iş
    print(olcer.ozet())
"""
import subprocess
import threading
import time

import psutil
import requests

OLLAMA = "http://127.0.0.1:11434"
ISIM_ANAHTARLARI = ("ollama", "llama")  # Ollama sunucusu ve model çalıştırıcı süreçleri
MIB = 2 ** 20


def vram_kullanimi_mib() -> int:
    """Ekran kartında o an kullanılan toplam bellek (MiB). nvidia-smi yoksa 0 döner (ölçüm yapılamadı)."""
    try:
        cikti = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
            text=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),  # Windows'ta pencere açma
        )
        return int(cikti.strip().splitlines()[0])
    except (OSError, subprocess.CalledProcessError, ValueError, IndexError):
        return 0


def ilgili_surecler() -> list:
    """Bütçeye dahil süreçler: bu Python programı + Ollama'ya ait süreçler."""
    bu = psutil.Process()
    surecler = [bu]
    for p in psutil.process_iter(["name"]):
        ad = (p.info["name"] or "").lower()
        if p.pid != bu.pid and any(k in ad for k in ISIM_ANAHTARLARI):
            surecler.append(p)
    return surecler


def ram_kullanimi_mib(surecler) -> tuple[float, float]:
    """Süreçlerin RAM toplamı (MiB) olarak (RSS, USS).

    RSS: sürecin kullandığı fiziksel bellek (paylaşılan kütüphaneler her süreçte yeniden sayılır).
    USS: yalnızca o sürece ait bellek (paylaşılan kısım sayılmaz -> çifte sayım yok).
    """
    rss = uss = 0
    for p in surecler:
        try:
            rss += p.memory_info().rss
            uss += p.memory_full_info().uss
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass  # süreç ölçüm sırasında kapanmış olabilir
    return rss / MIB, uss / MIB


def ollama_raporu() -> dict:
    """Ollama'nın kendi raporu: yüklü model -> (toplam boyut MiB, VRAM'deki kısım MiB)."""
    r = requests.get(f"{OLLAMA}/api/ps", timeout=5)
    r.raise_for_status()
    return {m["name"]: (m.get("size", 0) / MIB, m.get("size_vram", 0) / MIB)
            for m in r.json().get("models", [])}


def tum_modelleri_bosalt(bekleme_sn: float = 15) -> None:
    """Bellekteki bütün modelleri boşaltır (soğuk başlangıç için)."""
    for ad in ollama_raporu():
        requests.post(f"{OLLAMA}/api/generate", json={"model": ad, "keep_alive": 0}, timeout=60)
    bitis = time.time() + bekleme_sn
    while ollama_raporu() and time.time() < bitis:
        time.sleep(0.25)
    time.sleep(1.0)  # ekran kartı belleğinin gerçekten serbest kalması için kısa bekleme


class TepeOlcer:
    """'with' bloğu boyunca her 'aralik' saniyede bir RAM ve VRAM örnekler."""

    def __init__(self, aralik: float = 0.5):
        self.aralik = aralik

    def __enter__(self):
        self.taban_vram = vram_kullanimi_mib()
        self.taban_rss, self.taban_uss = ram_kullanimi_mib(ilgili_surecler())
        self.tepe_vram = self.taban_vram
        self.tepe_rss, self.tepe_uss = self.taban_rss, self.taban_uss
        self.surec_adlari = set()
        self.ornek_sayisi = 0
        self._devam = True
        self._is = threading.Thread(target=self._dongu, daemon=True)
        self.baslangic = time.perf_counter()
        self._is.start()
        return self

    def _ornekle(self):
        surecler = ilgili_surecler()
        for p in surecler:
            try:
                self.surec_adlari.add(p.name())
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        rss, uss = ram_kullanimi_mib(surecler)
        self.tepe_rss = max(self.tepe_rss, rss)
        self.tepe_uss = max(self.tepe_uss, uss)
        self.tepe_vram = max(self.tepe_vram, vram_kullanimi_mib())
        self.ornek_sayisi += 1

    def _dongu(self):
        while self._devam:
            self._ornekle()
            time.sleep(self.aralik)

    def __exit__(self, *hata_bilgisi):
        self._devam = False
        self._is.join()
        self._ornekle()  # son durumu da kaydet
        self.sure = time.perf_counter() - self.baslangic
        return False  # blok içindeki hatayı gizleme

    def ozet(self) -> dict:
        return {
            "taban_vram_mib": self.taban_vram,
            "tepe_vram_mib": self.tepe_vram,
            "eklenen_vram_mib": self.tepe_vram - self.taban_vram,
            "tepe_ram_rss_mib": round(self.tepe_rss, 1),
            "tepe_ram_uss_mib": round(self.tepe_uss, 1),
            "ornek_sayisi": self.ornek_sayisi,
            "sure_sn": round(self.sure, 2),
            "surecler": sorted(self.surec_adlari),
        }
