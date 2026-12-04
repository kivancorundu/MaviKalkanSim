"""Sayfa için tur 5 verisini küçültür: data/model_metrikleri_v6.json + s2_siniflandirici.json + s2_etiket_ozet_tur5.json + s2_denetim_sonuc.json -> data/tur5_sayfa.json.
Sayfadaki her sayı bu dosyalardan aynen (yuvarlama dışında değişiklik yok) alınır. index.html'e scripts/08_replay.py gömer (v-tur5 bloğu)."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import VERI
def J(a): return json.load(open(os.path.join(VERI, a)))
V = J("model_metrikleri_v6.json"); C = J("s2_siniflandirici.json"); E = J("s2_etiket_ozet_tur5.json")
try: D = J("s2_denetim_sonuc.json")
except Exception: D = None
try: OM = J("onset_mevsim_kontrol.json")
except Exception: OM = None
def r(x, d=3):
    if isinstance(x, float): return round(x, d)
    if isinstance(x, list): return [r(v, d) for v in x]
    if isinstance(x, dict): return {k: r(v, d) for k, v in x.items()}
    return x
out = {"surum": 6, "siniflandirici": {"V1": {k: C["V1_marmara"][k] for k in ("kesinlik", "duyarlilik", "f1", "iou", "ci95", "auc", "n_piksel", "pozitif")}, "V2": {k: C["V2_adriyatik"][k] for k in ("kesinlik", "duyarlilik", "ozgullugu", "f1", "ci95", "auc_skor")},
                                 "V3": C["V3_ozet"], "karar": C["karar"], "model": C["model"], "doseme_tarih_f1": {k: v["f1"] for k, v in C["V1_marmara"]["doseme_tarih_bazli"].items()}},
       "etiket": E, "denetim": D, "onset_mevsim": OM, "proxy": {k: v for k, v in V["proxy"].items() if k != "esikler_log10_chl"}, "oisst_uyum": V["oisst_uyum_maks_fark"], "satirlar": V["satirlar"],
       "P": {ad: {k: v[k] for k in ("n", "pozitif", "auc", "auc_ci95", "bss", "bss_ci95", "logloss", "tanim", "guvenilirlik", "taban_esik_TP_FP_FN_TN")} for ad, v in V["P"].items()},
       "P_fark_C0": V["P_fark_C0"], "taban": V["taban"], "taban_fark": V["taban_fark"], "kural_pod_far": V["kural_pod_far"], "karar": V["karar"], "D21": V["D21"], "M_to_A": V["M_to_A"], "lit_ay": V["lit_ay"]}
json.dump(r(out), open(os.path.join(VERI, "tur5_sayfa.json"), "w"), ensure_ascii=False, separators=(",", ":"))
print(os.path.getsize(os.path.join(VERI, "tur5_sayfa.json")))
