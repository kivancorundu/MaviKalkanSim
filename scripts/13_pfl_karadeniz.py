"""WOD 2021 PFL (profilleyen şamandıra/Argo türü) dosyasından Karadeniz (Trabzon açıkları) kutusundaki profilleri çıkarır.
Bu profillerde yalnızca sıcaklık ve tuzluluk vardır (oksijen, klorofil, pH, besin yok). Her profil için en sığ seviye (<=12 m) ve ~50 m (45-55 m) değerleri yazılır.
Çıktı: data/wod_pfl_karadeniz_2021.csv. Ham: HAM2/wod_pfl_2021/wod_pfl_2021.nc (3,8 GB; depoya konmaz). 01_wod.py içindeki `isle` kullanılır."""
import os, sys, importlib.util
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
HAM2 = os.environ.get("HAM2", "/tmp/claude-0/-home-user-MaviKalkanSim/b29f5572-d255-58b5-856d-61099332c843/scratchpad/veri_ham2")
spec = importlib.util.spec_from_file_location("wod01", os.path.join(os.path.dirname(os.path.abspath(__file__)), "01_wod.py")); w = importlib.util.module_from_spec(spec); spec.loader.exec_module(w)
if __name__ == "__main__":
    s, say = w.isle(2021, os.path.join(HAM2, "wod_pfl_2021", "wod_pfl_2021.nc"))
    cols = ["bolge", "wod_cast", "tarih", "enlem", "boylam", "derinlik_m", "T", "S", "O2", "PO4", "NO3", "SiO4", "pH", "Chl"]
    d = pd.DataFrame(s, columns=cols).replace("", np.nan)
    for c in cols[5:]: d[c] = pd.to_numeric(d[c])
    k = d[d.bolge == "karadeniz"]; out = []
    for cast, g in k.groupby("wod_cast"):
        g = g.dropna(subset=["T", "S"]).sort_values("derinlik_m")
        yz = g[g.derinlik_m <= 12].head(1); a50 = g[(g.derinlik_m >= 45) & (g.derinlik_m <= 55)]
        a50 = a50.iloc[(a50.derinlik_m - 50).abs().argsort()].head(1)
        def v(x, c): return "" if not len(x) else round(float(x[c].iloc[0]), 3)
        out.append([int(cast), int(g.tarih.iloc[0]), round(float(g.enlem.iloc[0]), 4), round(float(g.boylam.iloc[0]), 4), v(yz, "derinlik_m"), v(yz, "T"), v(yz, "S"),
                    v(a50, "derinlik_m"), v(a50, "T"), v(a50, "S"), round(float(g.derinlik_m.max()), 1)])
    t = pd.DataFrame(out, columns=["wod_cast", "tarih", "enlem", "boylam", "yuzey_z_m", "yuzey_T_C", "yuzey_S_PSS", "z50_m", "z50_T_C", "z50_S_PSS", "maks_derinlik_m"])
    t.to_csv(os.path.join(VERI, "wod_pfl_karadeniz_2021.csv"), index=False)
    print(len(t), "profil;", t.tarih.min(), t.tarih.max(), "\n", t.head(8).to_string())
