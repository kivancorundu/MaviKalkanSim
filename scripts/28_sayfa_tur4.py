"""Sayfa için tur 4 verisini küçültür: data/model_metrikleri_v5.json -> data/tur4_sayfa.json; data/veri_katalogu.json -> data/katalog_sayfa.json.
Sayıların hepsi model_metrikleri_v5.json / veri_katalogu.json'dan aynen alınır (yuvarlama dışında değişiklik yok). index.html'e 08_replay.py gömer."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import VERI
V = json.load(open(os.path.join(VERI, "model_metrikleri_v5.json"))); K = json.load(open(os.path.join(VERI, "veri_katalogu.json")))
def r(x, d=3):
    if isinstance(x, float): return round(x, d)
    if isinstance(x, list): return [r(v, d) for v in x]
    if isinstance(x, dict): return {k: r(v, d) for k, v in x.items()}
    return x
def ox(o): return {k: o[k] for k in ("n", "pozitif", "auc", "auc95", "auc99", "bss", "bss95", "logloss") if k in o}
E1 = V["E1"]
out = {"surum": 5, "etiket": V["etiket"], "satirlar": V["satirlar"], "taban": V["taban"],
       "E1": {"adaylar": {k: {"auc": a["roc_auc"], "auc95": a["roc_auc_95_tarih_bootstrap"], "bss": a["brier_beceri_skoru"], "bss95": a["brier_beceri_95_tarih_bootstrap"], "ll": a["logloss"], "n_girdi": len(a["ozellikler"])} for k, a in E1["adaylar"].items()},
              "tanim": {k: a["ozellikler"] for k, a in E1["adaylar"].items()},
              "secim": {k: E1["secim"][k] for k in ("en_iyi_aday", "ll_A_eksi_ll_aday", "fark_yuzdelik_0_7", "fark_90", "secilen")}, "fark_en_iyi": E1["fark_en_iyi_aday"],
              "tum_fark": E1["tum_adaylar_fark"], "nested": {"auc": E1["nested"]["roc_auc"], "auc95": E1["nested"]["roc_auc_95_tarih_bootstrap"], "bss": E1["nested"]["brier_beceri_skoru"], "bss95": E1["nested"]["brier_beceri_95_tarih_bootstrap"], "blok_secimleri": {b: v["secilen"] for b, v in E1["nested"]["blok_secimleri"].items()}, "fark_A": E1["nested"]["fark_A"]}},
       "kumeler": {}, "ablasyon": V["ablasyon"], "tek_degisken": V["tek_degisken"], "rastgele_orman": {k: ox(v) for k, v in V["rastgele_orman_S8"].items()}, "duyarlilik_adriyatik": V["duyarlilik_adriyatik"],
       "etiket_kontrol": {k: v for k, v in json.load(open(os.path.join(VERI, "etiket_capraz_kontrol.json"))).items() if k != "kaynak_sha256"}, "adriyatik_etiket": json.load(open(os.path.join(VERI, "adriyatik_etiket_ozet.json")))}
for ad in V["E2"]:
    e2 = V["E2"][ad]; e3 = V["E3"][ad]
    out["kumeler"][ad] = {"ic_M": ox(V["E1_ic_M"][ad]), "ic_A": ox(V["E1_ic_A"][ad]), "M_to_A": ox(e2["M_to_A"]), "A_to_M": ox(e2["A_to_M"]), "aktarilabilir": e2["aktarilabilir"],
                          "havuz_M": ox(e3["havuz_M"]), "havuz_A": ox(e3["havuz_A"]), "fark_havuz_M": e3["fark_havuz_M"], "fark_havuz_A": e3["fark_havuz_A"], "fark_gosterge_M": e3["fark_gosterge_M"], "fark_gosterge_A": e3["fark_gosterge_A"],
                          "gosterge_M": ox(e3["havuz_gosterge_M"]), "gosterge_A": ox(e3["havuz_gosterge_A"])}
json.dump(r(out), open(os.path.join(VERI, "tur4_sayfa.json"), "w"), ensure_ascii=False, separators=(",", ":"))
json.dump({"erisim": K["erisim"], "kayitlar": K["kayitlar"]}, open(os.path.join(VERI, "katalog_sayfa.json"), "w"), ensure_ascii=False, separators=(",", ":"))
print(os.path.getsize(os.path.join(VERI, "tur4_sayfa.json")), os.path.getsize(os.path.join(VERI, "katalog_sayfa.json")))
