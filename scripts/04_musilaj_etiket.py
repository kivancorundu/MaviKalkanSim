"""PrattSAVI/Musilaj depodaki Sentinel-2 müsilaj çokgenlerinden (apis/<tarih>.geojson, UTM yok, WGS84)
OISST 0.25 derece Marmara hücrelerine göre tarih x hücre müsilaj alanı (km2) üretir.
Kapsama: bir tarihte, 100 km'lik UTM 35N karesinde (x//100000, y//100000) en az bir çokgen varsa o kare o tarihte 'gözlenmiş' sayılır.
Çokgen olmayan kare 'bilinmiyor'dur (bulut/işlenmemiş olabilir) ve etiket verilmez. Bu bir varsayımdır ve raporda belirtilmiştir."""
import os, sys, json, glob, csv, collections
import numpy as np, pandas as pd
from shapely.geometry import shape, box
from shapely import transform as stransform
import pyproj
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
KAYNAK = os.path.join(HAM, "gh_PrattSAVI_Musilaj", "apis")
tr = pyproj.Transformer.from_crs(4326, 32635, always_xy=True)
def utm(g):
    return stransform(g, lambda a: np.column_stack(tr.transform(a[:, 0], a[:, 1])))
ois = pd.read_csv(os.path.join(VERI, "oisst_gunluk.csv"))
hucre = list(ois[ois.bolge == "marmara"][["enlem", "boylam"]].drop_duplicates().sort_values(["enlem", "boylam"]).itertuples(index=False, name=None).__iter__())
kutu = {(la, lo): box(lo - .125, la - .125, lo + .125, la + .125) for la, lo in hucre}
kutu_utm = {k: utm(v) for k, v in kutu.items()}
kare_of = {k: tuple(int(v // 100000) for v in tr.transform(k[1], k[0])) for k in hucre}

dosyalar = sorted(glob.glob(os.path.join(KAYNAK, "20*.geojson")))
por_tarih = collections.defaultdict(list)  # tarih -> [(dosya, parçalar)]
for f in dosyalar:
    t = os.path.basename(f)[:10]
    d = json.load(open(f))
    parcalar = []
    for ft in d["features"]:
        g = shape(ft["geometry"])
        if g.is_empty: continue
        parcalar += list(g.geoms) if hasattr(g, "geoms") else [g]
    por_tarih[t] += parcalar
satir = []; kapsama = {}
for t, parcalar in sorted(por_tarih.items()):
    if t.startswith("2021-03"): continue
    kareler = collections.Counter()
    for p in parcalar:
        c = p.representative_point(); x, y = tr.transform(c.x, c.y)
        kareler[(int(x // 100000), int(y // 100000))] += 1
    kapsama[t] = {f"{a}_{b}": n for (a, b), n in kareler.items()}
    ut = [utm(p) for p in parcalar]
    for k in hucre:
        kapali = kare_of[k] in kareler
        alan = 0.0
        if kapali:
            for p, pu in zip(parcalar, ut):
                if p.intersects(kutu[k]):
                    alan += pu.intersection(kutu_utm[k]).area
        satir.append([t, k[0], k[1], int(kapali), round(alan / 1e6, 4)])
pd.DataFrame(satir, columns=["tarih", "enlem", "boylam", "gozlendi", "musilaj_km2"]).to_csv(os.path.join(VERI, "musilaj_hucre_gunluk.csv"), index=False)
json.dump({"kaynak_dosyalar": {os.path.basename(f): sha256(f) for f in dosyalar}, "kapsama_kare_cokgen_sayisi": kapsama}, open(os.path.join(VERI, "musilaj_kapsama.json"), "w"), indent=1)
d = pd.read_csv(os.path.join(VERI, "musilaj_hucre_gunluk.csv"))
print(d.groupby("tarih").agg(hucre=("gozlendi", "sum"), toplam_km2=("musilaj_km2", "sum"), poz05=("musilaj_km2", lambda s: (s >= .5).sum())).to_string())
