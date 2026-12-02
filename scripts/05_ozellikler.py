"""Marmara tarih x hücre özellik tablosu. Her satır yalnızca o tarih ve öncesindeki gerçek gözlemleri kullanır (geleceğe bakmaz).
Girdi: data/oisst_gunluk.csv, data/gsod_gunluk.csv, data/musilaj_hucre_gunluk.csv  Çıktı: data/ozellikler_marmara.csv"""
import os, sys
import pandas as pd, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
ois = pd.read_csv(os.path.join(VERI, "oisst_gunluk.csv"), parse_dates=["tarih"])
ois = ois[ois.bolge == "marmara"]
gs = pd.read_csv(os.path.join(VERI, "gsod_gunluk.csv"), parse_dates=["tarih"])
gs = gs[gs.bolge == "marmara"]
et = pd.read_csv(os.path.join(VERI, "musilaj_hucre_gunluk.csv"), parse_dates=["tarih"])

# GSOD değişkenleri: önce her istasyonun kendi serisinde 3/7 gün hareketli ortalama; sonra her hücre için
# O GÜN değeri olan EN YAKIN istasyonun değeri alınır (düz mesafe, enlem/boylam). Başka enterpolasyon yoktur.
gunler = pd.date_range("2020-12-01", "2021-08-31")
ist = gs[["istasyon", "ad", "enlem", "boylam"]].drop_duplicates("istasyon").set_index("istasyon")
def seri(kol):
    return gs.pivot(index="tarih", columns="istasyon", values=kol).reindex(gunler)
ham = {"ruzgar": seri("ruzgar_ms"), "hava": seri("hava_C"), "basinc": seri("basinc_hPa")}
rol = {"ruzgar3": ham["ruzgar"].rolling(3, min_periods=2).mean(), "ruzgar7": ham["ruzgar"].rolling(7, min_periods=5).mean(),
       "hava3": ham["hava"].rolling(3, min_periods=2).mean(), "basinc3": ham["basinc"].rolling(3, min_periods=2).mean()}
ozel = ois.sort_values(["enlem", "boylam", "tarih"]).copy()
g = ozel.groupby(["enlem", "boylam"])
ozel["sst_d7"] = ozel.sst_C - g.sst_C.shift(7)
ozel["anom7"] = g.anom_C.transform(lambda s: s.rolling(7, min_periods=5).mean())
parca = []
for (la, lo), alt in ozel.groupby(["enlem", "boylam"]):
    dist = np.hypot((ist.enlem - la), (ist.boylam - lo) * np.cos(np.radians(la)))
    sira = list(dist.sort_values().index)
    kol = {"enlem": la, "boylam": lo}
    t = pd.DataFrame({"tarih": gunler})
    for v, df in rol.items():
        t[v] = df[sira].bfill(axis=1).iloc[:, 0].values
    t["enlem"] = la; t["boylam"] = lo
    t["en_yakin_istasyon"] = ist.loc[sira[0], "ad"]
    parca.append(t)
ozel = ozel.merge(pd.concat(parca), on=["tarih", "enlem", "boylam"], how="left")
d = ozel[ozel.tarih >= "2021-01-01"].merge(et, on=["tarih", "enlem", "boylam"], how="left")
d["gozlendi"] = d.gozlendi.fillna(0).astype(int)
d["y"] = np.where(d.gozlendi == 1, (d.musilaj_km2 >= 0.5).astype(int), np.nan)
d = d.rename(columns={"sst_C": "sst", "anom_C": "anom"})
kol = ["tarih", "enlem", "boylam", "gozlendi", "musilaj_km2", "y", "sst", "anom", "sst_d7", "anom7", "ruzgar3", "ruzgar7", "hava3", "basinc3"]
for k in ["sst", "anom", "sst_d7", "anom7", "ruzgar3", "ruzgar7", "hava3", "basinc3"]:
    d[k] = d[k].round(3)  # sayfa ile Python aynı yuvarlanmış değerleri görsün (JS testi için)
d[kol].to_csv(os.path.join(VERI, "ozellikler_marmara.csv"), index=False)
dd = d[d.gozlendi == 1]
print("satır", len(d), "gözlenen", len(dd), "pozitif", int(dd.y.sum()), "tarih", dd.tarih.nunique(), "eksik(tüm):", d[kol[6:]].isna().sum().to_dict())
