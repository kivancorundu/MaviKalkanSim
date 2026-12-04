"""Sayfa için tur 6 verisini küçültür: data/landsat_capraz_dogrulama.json + landsat_capraz_diagnostik.json + landsat_sahne_sayilari.json -> data/tur6_sayfa.json.
Sayfadaki her sayı bu dosyalardan aynen (yuvarlama dışında değişiklik yok) alınır. index.html'e scripts/08_replay.py gömer (v-tur6 bloğu)."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import VERI
def J(a): return json.load(open(os.path.join(VERI, a)))
C = J("landsat_capraz_dogrulama.json"); T = J("landsat_capraz_diagnostik.json"); S = J("landsat_sahne_sayilari.json")
def r(x, d=3):
    if isinstance(x, float): return round(x, d)
    if isinstance(x, list): return [r(v, d) for v in x]
    if isinstance(x, dict): return {k: r(v, d) for k, v in x.items()}
    return x
ks = ("puanlanan_piksel", "tp", "fp", "fn", "kesinlik", "duyarlilik", "f1", "iou", "f1_ci95", "kesinlik_ci95", "duyarlilik_ci95", "el_maskesi_pozitif_piksel", "gecerli_pozitif_piksel", "disarida_kalan_pozitif_payi", "kapi")
out = {"surum": 1, "theta": C["theta"], "egitim_sahne": len(C["egitim_doseme_tarih"]), "egitim_pozitif": sum(x["pozitif"] for x in C["egitim_satirlari"]), "cv": {k: C["cv_bir_sahne_disarida"][k] for k in ("kesinlik", "duyarlilik", "f1", "iou")},
       "dogrulama": {ad: {k: v[k] for k in ks} for ad, v in C["dogrulama"].items()}, "kapi_L7": C["kapi_L7_gecti"], "kapi_L8": C["kapi_L8_gecti"],
       "tani": {"s2": {ad: {k: v[k] for k in ("n", "pozitif", "auc", "f1_kayitli_theta")} for ad, v in T["s2_ayni_gun"].items()},
                "landsat": {ad: {k: v[k] for k in ("n", "pozitif", "auc", "f1_kayitli_theta", "f1_en_iyi_esik_post_hoc", "p_ort_pozitif", "p_ort_negatif")} for ad, v in T["landsat"].items()}},
       "sahne_sayilari": {p: {k: v[k] for k in ("sahne", "tarih", "platform")} for p, v in S.items()}}
json.dump(r(out), open(os.path.join(VERI, "tur6_sayfa.json"), "w"), ensure_ascii=False, separators=(",", ":")); print(os.path.getsize(os.path.join(VERI, "tur6_sayfa.json")))
