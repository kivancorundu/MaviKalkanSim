"""Tur 5: türetilmiş etiketin betimsel özeti ve gözle denetim örneği (model skoru İÇERMEZ).
(1) Yıl bazında türetilmiş hücre-gün sayıları; (2) 2021 Pratt etiketiyle çapraz tablo; (3) gözle denetim için tabakalı rastgele örnek (tohum 12345).
Çıktı: data/s2_etiket_ozet_tur5.json ve (örnek listesi) data/s2_denetim_ornek.json; montaj komutları ekrana yazılır (39_denetim_montaj.py)."""
import os, sys, json
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import VERI
from veri_seti_tur5 import turetilmis, pratt, PENCERE
L = turetilmis(); T = pd.concat([pd.read_csv(f) for f in sorted(__import__("glob").glob(os.path.join(VERI, "s2_tarama_marmara_*.csv")))])
T = T[T["not"].fillna("") != "okuma_hatasi"]
R = {"sahne": int(T.sahne.nunique()), "tarih": int(T.tarih.nunique()), "hucre_gun": int(len(L)), "belirsiz_ofset_sahne": int(T[T["not"].fillna("") == "belirsiz_ofset"].sahne.nunique()), "yil": {}}
for y, g in L.groupby("yil"):
    R["yil"][int(y)] = {"hucre_gun": int(len(g)), "turetilmis_pozitif": int((g.etiket == 1).sum()), "turetilmis_negatif": int((g.etiket == 0).sum()), "bilinmiyor": int((g.etiket == -1).sum()), "tarih": int(g.tarih.nunique()),
                        "kabul_pozitif": int((g.y_acc == 1).sum()), "kabul_negatif": int((g.y_acc == 0).sum())}
R["toplam"] = {k: int(sum(v[k] for v in R["yil"].values())) for k in ("hucre_gun", "turetilmis_pozitif", "turetilmis_negatif", "bilinmiyor", "kabul_pozitif", "kabul_negatif")}
P = pratt(); M = L.merge(P[["tarih", "enlem", "boylam", "y", "musilaj_km2"]], on=["tarih", "enlem", "boylam"], how="inner"); M = M[M.y_acc >= 0]
R["pratt_capraz"] = {"n": int(len(M)), "pratt_poz_turetilmis_poz": int(((M.y == 1) & (M.y_acc == 1)).sum()), "pratt_poz_turetilmis_neg": int(((M.y == 1) & (M.y_acc == 0)).sum()), "pratt_neg_turetilmis_poz": int(((M.y == 0) & (M.y_acc == 1)).sum()), "pratt_neg_turetilmis_neg": int(((M.y == 0) & (M.y_acc == 0)).sum())}
rng = np.random.default_rng(12345)
poz = L[L.etiket == 1].copy(); poz["ic"] = (poz.tarih >= PENCERE[0]) & (poz.tarih <= PENCERE[1])
def ornek(df, n, ad):
    df = df.reset_index(drop=True); idx = rng.choice(len(df), min(n, len(df)), replace=False); out = []
    for i in sorted(idx):
        r = df.iloc[i]; ts = r.tarih if isinstance(r.tarih, str) else r.tarih.strftime("%Y-%m-%d"); tt = T[(T.tarih == ts) & (T.hucre_no == r.hucre_no)].sort_values("n_isaret95", ascending=False).iloc[0]
        out.append({"katman": ad, "tarih": ts, "hucre_no": int(r.hucre_no), "doseme": tt.doseme, "alan_km2": float(r.alan_km2), "kapsama": float(r.kapsama)})
    return out
O = ornek(poz[~poz.ic], 16, "pozitif_pencere_disi") + ornek(poz[poz.ic], 8, "pozitif_pencere_ici") + ornek(L[L.etiket == 0], 8, "negatif")
R["denetim_ornek_sayi"] = {k: sum(1 for o in O if o["katman"] == k) for k in ("pozitif_pencere_disi", "pozitif_pencere_ici", "negatif")}
json.dump(R, open(os.path.join(VERI, "s2_etiket_ozet_tur5.json"), "w"), ensure_ascii=False, indent=1); json.dump(O, open(os.path.join(VERI, "s2_denetim_ornek.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps(R["toplam"]), R["pratt_capraz"], R["denetim_ornek_sayi"])
for y, v in R["yil"].items(): print(y, v)
print("\n".join(f"{o['katman']:22s} {o['doseme']}:{o['tarih']}:{o['hucre_no']}  A={o['alan_km2']:.2f} k={o['kapsama']:.2f}" for o in O))
