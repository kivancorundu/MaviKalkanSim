"""Sayfanın kullandığı yeniden oynatma verisini (data/replay.json) üretir ve index.html içindeki veri bloklarına gömer.
Girdi: data/oisst_gunluk.csv, data/gsod_gunluk.csv, data/ozellikler_marmara.csv, data/model.json, data/model_metrikleri.json, data/ozet_tablolar.json, data/calcofi_oksijen.json, data/KAYNAKLAR.json"""
import os, sys, json, re
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
OZ = ["sst", "anom", "sst_d7", "anom7", "ruzgar3", "ruzgar7", "hava3", "basinc3"]
gunler = [f"{t:%Y-%m-%d}" for t in pd.date_range("2021-01-01", "2021-08-31")]
o = pd.read_csv(os.path.join(VERI, "oisst_gunluk.csv")); o = o[o.tarih >= "2021-01-01"]
g = pd.read_csv(os.path.join(VERI, "gsod_gunluk.csv")); g = g[g.tarih >= "2021-01-01"]
oz = pd.read_csv(os.path.join(VERI, "ozellikler_marmara.csv"))
def nn(x): return None if (x is None or (isinstance(x, float) and np.isnan(x))) else x
out = {"tarihler": gunler, "bolgeler": {}}
for b, info in BOLGELER.items():
    ob = o[o.bolge == b]
    hucre = sorted(set(map(tuple, ob[["enlem", "boylam"]].drop_duplicates().values.tolist())))
    ix = {h: i for i, h in enumerate(hucre)}; di = {d: i for i, d in enumerate(gunler)}
    sst = [[None] * len(hucre) for _ in gunler]; an = [[None] * len(hucre) for _ in gunler]
    for r in ob.itertuples():
        sst[di[r.tarih]][ix[(r.enlem, r.boylam)]] = r.sst_C; an[di[r.tarih]][ix[(r.enlem, r.boylam)]] = nn(r.anom_C)
    gb = g[g.bolge == b]; ist = []
    for k, x in gb.groupby("istasyon"):
        x = x.set_index("tarih"); a = x.iloc[0]
        ist.append({"ad": a.ad.replace(", TU", ""), "enlem": float(a.enlem), "boylam": float(a.boylam),
                    "ruzgar": [nn(x.ruzgar_ms.get(d, np.nan)) for d in gunler], "hava": [nn(x.hava_C.get(d, np.nan)) for d in gunler],
                    "basinc": [nn(x.basinc_hPa.get(d, np.nan)) for d in gunler]})
    B = {"ad": info["ad"], "kutu": {"lon": info["lon"], "lat": info["lat"]}, "hucre": [list(h) for h in hucre], "sst": sst, "anom": an, "istasyonlar": ist}
    if b == "marmara":
        z = oz.set_index(["tarih", "enlem", "boylam"])
        feats = {k: [[None] * len(hucre) for _ in gunler] for k in OZ}; km2 = [[None] * len(hucre) for _ in gunler]; goz = [[0] * len(hucre) for _ in gunler]
        for r in oz.itertuples():
            i = di[r.tarih]; j = ix[(r.enlem, r.boylam)]
            for k in OZ: feats[k][i][j] = nn(getattr(r, k))
            goz[i][j] = int(r.gozlendi); km2[i][j] = nn(r.musilaj_km2) if r.gozlendi == 1 else None
        B["oz"] = feats; B["km2"] = km2; B["goz"] = goz
    out["bolgeler"][b] = B
json.dump(out, open(os.path.join(VERI, "replay.json"), "w"), separators=(",", ":"), ensure_ascii=False)

# index.html'deki veri bloklarını güncelle
def oku(f): return json.load(open(os.path.join(VERI, f)))
bloklar = {"v-replay": out, "v-model": oku("model.json"), "v-metrik": oku("model_metrikleri.json"), "v-ozet": oku("ozet_tablolar.json"),
           "v-calcofi": oku("calcofi_oksijen.json"), "v-kaynak": oku("KAYNAKLAR.json") if os.path.exists(os.path.join(VERI, "KAYNAKLAR.json")) else {}}
yol = os.path.join(DEPO, "index.html"); s = open(yol, encoding="utf-8").read()
for ad, v in bloklar.items():
    js = json.dumps(v, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
    s, n = re.subn(r'(<script type="application/json" id="%s">).*?(</script>)' % ad, lambda m: m.group(1) + js + m.group(2), s, flags=re.S)
    if n != 1: raise SystemExit(f"{ad} bloğu index.html'de bulunamadı")
open(yol, "w", encoding="utf-8").write(s)
print("replay.json", os.path.getsize(os.path.join(VERI, "replay.json")), "index.html", len(s))
