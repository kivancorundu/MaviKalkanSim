"""Tur 5: Sentinel-2 taramasından (scripts/33_s2_tarama.py) hücre-gün türetilmiş etiketi (docs/RAPOR.md bölüm 22 kuralı; sabit):
POZİTİF ⇔ işaretli alan A >= 0,5 km2; NEGATİF ⇔ A < 0,5 km2 VE kapsama k >= 0,5 VE A/k < 0,5 km2; aksi halde BİLİNMİYOR. (θ=0,95 sayımı; işaretli piksel alanı 0,0036 km2.)
k = (aynı gün tüm döşemelerdeki geçerli su piksel sayısı toplamı) / (hücreye değen tüm döşemelerdeki statik su piksel sayısı toplamı).
Çıktı: data/s2_turetilmis_etiket_marmara.csv (tarih, enlem, boylam, alan_km2, kapsama, etiket: 1/0/-1(bilinmiyor), alan80_km2, alan50_km2). Belirsiz offset sahneleri (p1 in [500,800) DN) 'bilinmiyor' sayılır."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import VERI
import glob
d = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.join(VERI, "s2_tarama_marmara_*.csv")))]); su = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.join(VERI, "s2_doseme_hucre_su_*.csv")))])
d = d[d["not"].fillna("") != "okuma_hatasi"]
nsu = su.groupby("hucre_no").n_su.sum(); huc = su.drop_duplicates("hucre_no").set_index("hucre_no")[["enlem", "boylam"]]
g = d.groupby(["tarih", "hucre_no"]).agg(n_gec=("n_gecerli", "sum"), n95=("n_isaret95", "sum"), n80=("n_isaret80", "sum"), n50=("n_isaret50", "sum"), n_bulut=("n_bulut", "sum"), belirsiz=("not", lambda s: int((s.fillna("") == "belirsiz_ofset").sum())), doseme=("doseme", "nunique")).reset_index()
g["n_su_toplam"] = g.hucre_no.map(nsu); g["kapsama"] = g.n_gec / g.n_su_toplam; g["alan_km2"] = g.n95 * 0.0036; g["alan80_km2"] = g.n80 * 0.0036; g["alan50_km2"] = g.n50 * 0.0036
A = g.alan_km2.values; k = g.kapsama.values
g["etiket"] = np.where(A >= 0.5, 1, np.where((k >= 0.5) & (A / np.maximum(k, 1e-9) < 0.5), 0, -1))
g["enlem"] = g.hucre_no.map(huc.enlem); g["boylam"] = g.hucre_no.map(huc.boylam)
g = g[["tarih", "enlem", "boylam", "hucre_no", "doseme", "n_su_toplam", "n_gec", "kapsama", "alan_km2", "alan80_km2", "alan50_km2", "n_bulut", "belirsiz", "etiket"]]
g.round(5).to_csv(os.path.join(VERI, "s2_turetilmis_etiket_marmara.csv"), index=False)
g["yil"] = g.tarih.str[:4]
print(g.groupby("yil").apply(lambda x: pd.Series({"hucre_gun": len(x), "poz": int((x.etiket == 1).sum()), "neg": int((x.etiket == 0).sum()), "bil": int((x.etiket == -1).sum()), "tarih": x.tarih.nunique(), "poz_tarih": x[x.etiket == 1].tarih.nunique()})).to_string())
