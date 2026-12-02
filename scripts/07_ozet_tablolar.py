"""Sayfada gösterilen özet tablolar: WOD yüzey katmanı istatistikleri, 2021 aylık OISST/GSOD ortalamaları, etiket-özellik betimsel karşılaştırma."""
import os, sys, json
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
SEED = 12345
w = pd.read_csv(os.path.join(VERI, "wod_turk_denizleri.csv"))
w["yil"] = w.tarih // 10000; w["ay"] = (w.tarih // 100) % 100
DEG = {"T": "Sıcaklık (°C)", "S": "Tuzluluk (PSS)", "O2": "Çözünmüş oksijen (µmol/kg)", "PO4": "Fosfat (µmol/kg)", "NO3": "Nitrat (µmol/kg)",
       "SiO4": "Silikat (µmol/kg)", "pH": "pH", "Chl": "Klorofil (µg/L)"}
wod = {}
for b in BOLGELER:
    s = w[(w.bolge == b) & (w.derinlik_m <= 10)]
    wod[b] = {"cast_toplam_bolge": int(w[w.bolge == b].wod_cast.nunique()), "yuzey_katmani_m": 10}
    for v, ad in DEG.items():
        x = s[["wod_cast", "yil", v]].dropna()
        if len(x) == 0: wod[b][v] = None; continue
        wod[b][v] = {"ad": ad, "n": int(len(x)), "cast": int(x.wod_cast.nunique()), "medyan": float(x[v].median()),
                     "p10": float(x[v].quantile(.1)), "p90": float(x[v].quantile(.9)), "yil": [int(x.yil.min()), int(x.yil.max())]}
o = pd.read_csv(os.path.join(VERI, "oisst_gunluk.csv"), parse_dates=["tarih"]); o = o[o.tarih >= "2021-01-01"]
o["ay"] = o.tarih.dt.month
oisst = {b: {int(a): {"sst": float(g.sst_C.mean()), "anom": float(g.anom_C.mean()), "n_hucre": int(g[["enlem", "boylam"]].drop_duplicates().shape[0])}
             for a, g in o[o.bolge == b].groupby("ay")} for b in BOLGELER}
g = pd.read_csv(os.path.join(VERI, "gsod_gunluk.csv"), parse_dates=["tarih"]); g = g[g.tarih >= "2021-01-01"]; g["ay"] = g.tarih.dt.month
gsod = {b: {int(a): {"ruzgar_ms": float(x.ruzgar_ms.mean()), "hava_C": float(x.hava_C.mean()), "istasyon": int(x.istasyon.nunique())} for a, x in g[g.bolge == b].groupby("ay")} for b in BOLGELER}
# Betimsel: etiketli satırlarda y=1 ve y=0 ortalama farkı, tarih-bootstrap %95 aralığı
d = pd.read_csv(os.path.join(VERI, "ozellikler_marmara.csv"), parse_dates=["tarih"]); d = d[d.gozlendi == 1].dropna(subset=["sst", "ruzgar3"])
rng = np.random.default_rng(SEED); gun = d.tarih.unique(); grp = {x: d[d.tarih == x] for x in gun}
bet = {}
for k in ["sst", "anom", "sst_d7", "anom7", "ruzgar3", "ruzgar7", "hava3", "basinc3"]:
    dif = []
    for _ in range(2000):
        s = pd.concat([grp[x] for x in rng.choice(gun, len(gun))]); a = s[s.y == 1][k]; b = s[s.y == 0][k]
        if len(a) and len(b): dif.append(a.mean() - b.mean())
    bet[k] = {"ort_y1": float(d[d.y == 1][k].mean()), "ort_y0": float(d[d.y == 0][k].mean()), "fark": float(d[d.y == 1][k].mean() - d[d.y == 0][k].mean()),
              "fark_95_tarih_bootstrap": [float(np.percentile(dif, 2.5)), float(np.percentile(dif, 97.5))]}
json.dump({"wod": wod, "oisst_2021_aylik": oisst, "gsod_2021_aylik": gsod, "betimsel_y1_y0": bet,
           "betimsel_n": {"satir": int(len(d)), "y1": int(d.y.sum()), "tarih": int(len(gun))}}, open(os.path.join(VERI, "ozet_tablolar.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps(wod["marmara"], ensure_ascii=False)[:600]); print({k: (round(v["fark"], 2), [round(x, 2) for x in v["fark_95_tarih_bootstrap"]]) for k, v in bet.items()})
