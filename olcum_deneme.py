from experiments.measure import TepeOlcer, ollama_raporu, tum_modelleri_bosalt
from json_deneme import MODELLER, sor

SINIR = 4096  # MiB (yönerge: 4 GiB)

for model in MODELLER:
    print("=" * 70)
    print(model)

    tum_modelleri_bosalt()                     # her model soğuk başlasın
    with TepeOlcer(aralik=0.5) as olcer:
        veri, sure = sor(model)                # model yüklenir + soru cevaplanır
        rapor = ollama_raporu()                # model hâlâ bellekteyken Ollama'ya sor

    o = olcer.ozet()
    print(f"  VRAM  taban {o['taban_vram_mib']} MiB -> tepe {o['tepe_vram_mib']} MiB"
          f"  | eklenen: {o['eklenen_vram_mib']} MiB "
          f"{'✅' if o['eklenen_vram_mib'] <= SINIR else '❌'}")
    print(f"  RAM   tepe RSS: {o['tepe_ram_rss_mib']} MiB   tepe USS: {o['tepe_ram_uss_mib']} MiB "
          f"{'✅' if o['tepe_ram_rss_mib'] <= SINIR else '❌'}")
    for ad, (boyut, vram) in rapor.items():
        print(f"  Ollama raporu: {ad}  toplam {boyut:.0f} MiB, VRAM'de {vram:.0f} MiB")
    print(f"  Süre {o['sure_sn']} sn (yükleme {veri.get('load_duration', 0) / 1e9:.2f} sn), "
          f"{o['ornek_sayisi']} ölçüm örneği")
    print(f"  Sayılan süreçler: {', '.join(o['surecler'])}")

tum_modelleri_bosalt()