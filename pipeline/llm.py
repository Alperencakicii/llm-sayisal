"""Ollama ile konuşan tek yer. Bütün çağrılar aynı ayarlarla yapılır ve kayıt altına alınır."""
import json
import re
import time

import requests

URL = "http://127.0.0.1:11434/api/chat"
URL_GENERATE = "http://127.0.0.1:11434/api/generate"
URL_PS = "http://127.0.0.1:11434/api/ps"
SECENEKLER = {"temperature": 0, "seed": 42, "num_ctx": 4096, "num_predict": 768}
ZAMAN_ASIMI = 180


def _istek(model: str, talimat: str, mesaj: str, sema=None, num_predict=None, seed=None) -> dict:
    govde = {
        "model": model,
        "messages": [{"role": "system", "content": talimat}, {"role": "user", "content": mesaj}],
        "stream": False,
        "options": {**SECENEKLER, **({"num_predict": num_predict} if num_predict else {}),
                    **({"seed": seed} if seed is not None else {})},
    }
    if sema is not None:
        govde["format"] = sema
    if model.startswith("qwen3"):
        govde["think"] = False
    r = requests.post(URL, json=govde, timeout=ZAMAN_ASIMI)
    r.raise_for_status()
    return r.json()


def json_onar(metin: str) -> dict:
    """JSON'u okur; yalnızca KAÇIŞ hatalarını onarır (ör. modelin yazdığı '\\pi', '\\u00b' gibi geçersiz ters eğik
    çizgiler). İçerik uydurulmaz; onarılamazsa json.JSONDecodeError fırlar."""
    try:
        return json.loads(metin)
    except json.JSONDecodeError:
        onarilmis = re.sub(r'\\(?!["\\/bfnrtu])', r"\\\\", metin)
        onarilmis = re.sub(r"\\u(?![0-9a-fA-F]{4})", r"\\\\u", onarilmis)
        return json.loads(onarilmis)


def json_sor(model: str, talimat: str, mesaj: str, sema: dict) -> tuple[dict, dict]:
    """Modelden şemaya uygun JSON ister. (ayrıştırılmış cevap, kayıt) döndürür.
    Cevap okunamazsa BİR KEZ yeniden sorulur (seed + 1, 'kısa ve geçerli JSON' notuyla): pilotlarda 5/45
    çalıştırma yarım/bozuk JSON yüzünden kaybediliyordu. İkinci deneme de okunamazsa json.JSONDecodeError fırlar.
    Ağ hatasında requests.RequestException fırlar."""
    t = time.perf_counter()
    ham = _istek(model, talimat, mesaj, sema)
    kayit = {"model": model, "ham_cevap": ham["message"]["content"],
             "yukleme_sn": ham.get("load_duration", 0) / 1e9, "uretim_sn": ham.get("eval_duration", 0) / 1e9,
             "girdi_token": ham.get("prompt_eval_count"), "cikti_token": ham.get("eval_count")}
    try:
        cevap = json_onar(ham["message"]["content"])
    except json.JSONDecodeError as ilk_hata:
        ham2 = _istek(model, talimat, mesaj + "\n\n(Önceki cevap geçerli JSON değildi. Kısa ve geçerli JSON yaz.)",
                      sema, seed=SECENEKLER["seed"] + 1)
        kayit.update({"ilk_hata": str(ilk_hata), "yeniden_denendi": True, "ham_cevap_2": ham2["message"]["content"],
                      "uretim_sn": kayit["uretim_sn"] + ham2.get("eval_duration", 0) / 1e9,
                      "cikti_token": (kayit["cikti_token"] or 0) + (ham2.get("eval_count") or 0)})
        cevap = json_onar(ham2["message"]["content"])
    kayit["sure_sn"] = round(time.perf_counter() - t, 3)
    return cevap, kayit


def serbest_sor(model: str, talimat: str, mesaj: str, num_predict: int = 150) -> str:
    """JSON formu olmadan kısa serbest cevap (yalnızca matematik dışı mesajlar için)."""
    return _istek(model, talimat, mesaj, None, num_predict)["message"]["content"].strip()


def metin_sor(model: str, talimat: str, mesaj: str, num_predict: int = 500) -> tuple[str, dict]:
    """JSON formu olmadan serbest metin cevap + kayıt (süre, token). Kavram açıklamada kullanılır."""
    t = time.perf_counter()
    ham = _istek(model, talimat, mesaj, None, num_predict)
    metin = ham["message"]["content"].strip()
    kayit = {"model": model, "sure_sn": round(time.perf_counter() - t, 3), "ham_cevap": metin,
             "yukleme_sn": ham.get("load_duration", 0) / 1e9, "uretim_sn": ham.get("eval_duration", 0) / 1e9,
             "girdi_token": ham.get("prompt_eval_count"), "cikti_token": ham.get("eval_count")}
    return metin, kayit


# ------------------------------------------------------------------ bellek yönetimi
# Teşhis (experiments/bellek_teshis.py): model bellekte kaldıkça llama-server.exe'nin RAM'i her
# cevapla büyüyor (651 → 1232 → 1781 MiB) ve aynı soru farklı cevap verebiliyor. Model boşaltılıp
# yeniden yüklenince RAM her seferinde aynı (651 MiB) ve cevap birebir aynı. Bu yüzden her sorudan
# önce/sonra model boşaltılır; bedeli ~2 sn yükleme süresi.

def modelleri_bosalt(bekleme_sn: float = 15) -> None:
    """Bellekteki bütün modelleri boşaltır ve gerçekten boşalana kadar bekler."""
    try:
        yuklu = [m["name"] for m in requests.get(URL_PS, timeout=5).json().get("models", [])]
        for ad in yuklu:
            requests.post(URL_GENERATE, json={"model": ad, "keep_alive": 0}, timeout=60)
        bitis = time.time() + bekleme_sn
        while yuklu and time.time() < bitis:
            yuklu = requests.get(URL_PS, timeout=5).json().get("models", [])
            time.sleep(0.25)
    except requests.RequestException:
        pass                                  # Ollama kapalıysa boşaltılacak bir şey de yok


def onyukle(model: str) -> float:
    """Modeli soru sormadan belleğe yükler; Ollama'nın bildirdiği yükleme süresini (sn) döndürür."""
    r = requests.post(URL_GENERATE, json={"model": model, "keep_alive": "10m"}, timeout=ZAMAN_ASIMI)
    r.raise_for_status()
    return r.json().get("load_duration", 0) / 1e9
