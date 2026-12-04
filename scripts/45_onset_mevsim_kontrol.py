"""Tur 5 POST-HOC kontrol (önceden kayıtlı DEĞİL, hüküm vermez, aday/kural/eşik değiştirmez): D21 onset AUC'sinin mevsimsellikle karışıp karışmadığı.
Onset satırları (önceki 14 günde bilinen etiketlerin hepsi negatif) bahar pozitifleriyle yaz-sonbahar negatiflerini karşılaştırır; mevsimsel girdiler (SST düzeyi, yılın günü) tek başına benzer AUC verirse model 'müsilaj' değil 'mevsim' ayırıyor olabilir.
Kontroller: (a) tek değişkenli mevsimsel skorlar (-SST, -yılın günü, +anom7, -rüzgâr) onset AUC; (b) aynı takvim ayı içinde (>=3 pozitif ve >=10 negatif olan aylarda) aday C1/C3 onset AUC (ay-içi), ay ağırlıklı ortalama.
Çıktı: data/onset_mevsim_kontrol.json"""
import os, sys, json
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib.util
sp = importlib.util.spec_from_file_location("m41", os.path.join(os.path.dirname(os.path.abspath(__file__)), "41_cok_olay.py")); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
from common import VERI
from veri_seti_tur5 import *
F = ozellikler(); DL = turetilmis(); F[m.PROXY], _ = m.proxy_modelleri(F)
OYa = DL[(DL.y_acc == 0) & (DL.yil != 2021)]
DS = DL[(DL.y_acc >= 0) & (DL.yil == 2021)]; D21 = birlestir(DS[["tarih", "enlem", "boylam", "y_acc"]], F).rename(columns={"y_acc": "y"}); D21["blok2"] = D21.tarih.dt.month.astype(str)
D21 = D21.sort_values(["enlem", "boylam", "tarih"]).reset_index(drop=True); el = []
for i in range(len(D21)):
    h = D21[(D21.enlem == D21.enlem[i]) & (D21.boylam == D21.boylam[i]) & (D21.tarih < D21.tarih[i]) & (D21.tarih >= D21.tarih[i] - pd.Timedelta(days=14))]; el.append(bool(len(h) and (h.y == 0).all()))
D21["onset_uygun"] = el; key = D21[["tarih", "enlem", "boylam", "y", "blok2", "onset_uygun"]].rename(columns={"blok2": "blok"})
R = {"not": "POST-HOC, önceden kayıtlı değil; hüküm vermez", "ay_dagilimi_onset": {}}
for h in (0, 1, 2, 3):
    Lh = birlestir(key, F, lag=h).dropna(subset=G2).sort_values(["enlem", "boylam", "tarih"]).reset_index(drop=True); y = Lh.y.values; ud = Lh.onset_uygun.values; sub = Lh[ud].reset_index(drop=True); ys = sub.y.values
    bs = m.boot_idx(sub, n=2000); r = {}
    if h == 0: R["ay_dagilimi_onset"] = {str(k): {"n": int(len(g)), "pozitif": int(g.y.sum())} for k, g in sub.assign(ay=sub.tarih.dt.month).groupby("ay")}
    sub["doy"] = sub.tarih.dt.dayofyear
    for ad, s in (("-sst", -sub.sst.values), ("-yilin_gunu", -sub.doy.values), ("+anom7", sub.anom7.values), ("-ruzgar3", -sub.met_w3.values), ("-klorofil7", -np.nan_to_num(sub.chl7n.values, nan=np.nanmean(sub.chl7n.values)))):
        a = m.auc_b(ys, s, bs); r[ad] = {"auc": float(roc_auc_score(ys, s)), "ci95": m.pct(a, 2.5, 97.5)}
    OYh = birlestir(OYa[["tarih", "enlem", "boylam"]], F, lag=h).dropna(subset=G2); OYh["y"] = 0; OYh["blok"] = "OY"; BL2 = sorted(Lh.blok.unique())
    for ad in ("C1", "C3"):
        tv, feats, md = m.ADAY[ad]; oy = m.hazirla(OYh, feats) if tv != "T0" else OYh.iloc[0:0]; pool = m.hazirla(Lh, feats); p, pb = m.dis_cv(Lh, pool, oy, feats, md, BL2); ps = p[ud]; sub["ay"] = sub.tarih.dt.month
        ic = {}; w = []; v = []
        for ay, g in sub.groupby("ay"):
            if g.y.sum() >= 3 and (g.y == 0).sum() >= 10:
                a_ = roc_auc_score(g.y, ps[g.index]); ic[str(ay)] = {"n": int(len(g)), "pozitif": int(g.y.sum()), "auc": float(a_)}; w.append(len(g)); v.append(a_)
        r[ad + "_ay_ici"] = {"aylar": ic, "ortalama_auc_ay_agirlikli": float(np.average(v, weights=w)) if v else None}
        r[ad + "_onset_auc"] = float(roc_auc_score(ys, ps))
    R[f"h{h}"] = r; print(h, {k: (round(v["auc"], 3), [round(x, 3) for x in v["ci95"]]) if isinstance(v, dict) and "auc" in v else v for k, v in r.items()}, flush=True)
json.dump(R, open(os.path.join(VERI, "onset_mevsim_kontrol.json"), "w"), ensure_ascii=False, indent=1)
