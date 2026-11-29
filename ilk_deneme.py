import time
import requests

# Ollama'nın bilgisayarımızda dinlediği adres ve sohbet uç noktası
OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
MODEL = "gemma3:1b-it-q4_K_M"

soru = "Bisection yöntemini iki cümleyle açıkla."

# Ollama'ya göndereceğimiz istek (JSON biçiminde)
istek = {
    "model": MODEL,
    "messages": [{"role": "user", "content": soru}],
    "stream": False,              # cevabı parça parça değil, bitince tek seferde al
    "options": {
        "temperature": 0,         # rastgelelik yok: aynı soruya aynı cevap
        "seed": 42,               # rastgele sayı üreticisini sabitle
        "num_ctx": 4096,          # bağlam uzunluğu (token)
    },
}

baslangic = time.perf_counter()
yanit = requests.post(OLLAMA_URL, json=istek, timeout=600)
gecen = time.perf_counter() - baslangic
yanit.raise_for_status()          # bir hata olduysa burada dur ve hatayı göster
veri = yanit.json()               # cevabı Python sözlüğüne çevir

print("MODEL CEVABI:")
print(veri["message"]["content"])
print()

ns = 1e9  # Ollama süreleri nanosaniye verir; 1 saniye = 1.000.000.000 ns
print("SÜRELER (saniye):")
print(f"  Model yükleme    : {veri.get('load_duration', 0) / ns:.2f}")
print(f"  Soruyu işleme    : {veri.get('prompt_eval_duration', 0) / ns:.2f}")
print(f"  Cevap üretme     : {veri.get('eval_duration', 0) / ns:.2f}")
print(f"  Toplam (Ollama)  : {veri.get('total_duration', 0) / ns:.2f}")
print(f"  Toplam (Python)  : {gecen:.2f}")
print()

girdi = veri.get("prompt_eval_count", 0)
cikti = veri.get("eval_count", 0)
uretim_sn = veri.get("eval_duration", 0) / ns
print(f"Girdi token: {girdi}   Çıktı token: {cikti}")
if uretim_sn > 0:
    print(f"Üretim hızı: {cikti / uretim_sn:.1f} token/saniye")
