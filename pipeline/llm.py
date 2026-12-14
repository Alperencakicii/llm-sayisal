"""Ollama ile konuşan tek yer. Bütün çağrılar aynı ayarlarla yapılır ve kayıt altına alınır."""
import json
import time

import requests

URL = "http://127.0.0.1:11434/api/chat"
SECENEKLER = {"temperature": 0, "seed": 42, "num_ctx": 4096, "num_predict": 768}
ZAMAN_ASIMI = 180


def _istek(model: str, talimat: str, mesaj: str, sema=None, num_predict=None) -> dict:
    govde = {
        "model": model,
        "messages": [{"role": "system", "content": talimat}, {"role": "user", "content": mesaj}],
        "stream": False,
        "options": {**SECENEKLER, **({"num_predict": num_predict} if num_predict else {})},
    }
    if sema is not None:
        govde["format"] = sema
    if model.startswith("qwen3"):
        govde["think"] = False
    r = requests.post(URL, json=govde, timeout=ZAMAN_ASIMI)
    r.raise_for_status()
    return r.json()


def json_sor(model: str, talimat: str, mesaj: str, sema: dict) -> tuple[dict, dict]:
    """Modelden şemaya uygun JSON ister. (ayrıştırılmış cevap, kayıt) döndürür.
    Hata durumunda requests.RequestException veya json.JSONDecodeError fırlatır."""
    t = time.perf_counter()
    ham = _istek(model, talimat, mesaj, sema)
    kayit = {"model": model, "sure_sn": round(time.perf_counter() - t, 3),
             "ham_cevap": ham["message"]["content"],
             "yukleme_sn": ham.get("load_duration", 0) / 1e9, "uretim_sn": ham.get("eval_duration", 0) / 1e9,
             "girdi_token": ham.get("prompt_eval_count"), "cikti_token": ham.get("eval_count")}
    return json.loads(ham["message"]["content"]), kayit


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
