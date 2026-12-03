"""Tur 4, POST-HOC (önceden kayıtlı DEĞİL, yalnız tanılama): özelliklerin her olayın kendi zaman ekseniyle (etiketli satırların tarihi) ilişkisi ve 'yalnız tarih' AUC'si.
Amaç: iki olayda tek değişkenli AUC'lerin aynı yönde çıkması mevsimsel eğilimden (zaman karıştırıcısı) mı geliyor sorusuna bakmak. Seçime girmez.
Çıktı: data/zaman_kontrol_v5.json."""
import os, sys, json
import numpy as np, pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import egit_v5 as v5
out = {}
for ad, L in (("M", v5.LM), ("A", v5.LA)):
    t = (L.tarih - L.tarih.min()).dt.days.values; y = L.y.values; r = {"tarih_auc": float(roc_auc_score(y, t)), "n": int(len(L))}
    r["ozellik"] = {}
    for f in v5.SETS["S8"]:
        ok = L[f].notna().values
        if ok.sum() < 20: continue
        r["ozellik"][f] = {"rho_tarih": float(spearmanr(L[f].values[ok], t[ok]).statistic), "auc": float(roc_auc_score(y[ok], L[f].values[ok]))}
    out[ad] = r
# özellik-tarih ilişkisi iki olayda aynı işaretliyse ve AUC'ler de aynı işaretliyse "zaman vekili adayı"
ort = {f: (out["M"]["ozellik"][f]["rho_tarih"], out["A"]["ozellik"][f]["rho_tarih"]) for f in out["M"]["ozellik"] if f in out["A"]["ozellik"]}
json.dump(out, open(os.path.join(VERI, "zaman_kontrol_v5.json"), "w"), ensure_ascii=False, indent=1)
print("yalnız tarih AUC: M %.3f A %.3f" % (out["M"]["tarih_auc"], out["A"]["tarih_auc"]))
for f in out["M"]["ozellik"]:
    m = out["M"]["ozellik"][f]; a = out["A"]["ozellik"].get(f)
    print(f"{f:12s} M rho_t {m['rho_tarih']:+.2f} auc {m['auc']:.2f} | A rho_t {a['rho_tarih'] if a else float('nan'):+.2f} auc {a['auc'] if a else float('nan'):.2f}")
