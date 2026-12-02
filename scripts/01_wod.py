"""NOAA World Ocean Database (WOD) OSD dosyalarından dört Türk denizi kutusunu ayıklar.
Kaynak: s3://noaa-wod-pds/<yıl>/wod_osd_<yıl>.nc (anonim, AWS Açık Veri).
Kural: bir değişkenin gözlem sayısı derinlik sayısına eşit değilse (hizalama belirsiz) o cast o değişken için atlanır.
Yalnızca WOD bayrağı 0 (kabul edilmiş) olan değerler tutulur."""
import os, sys, json, csv, urllib.request, tempfile, shutil
from concurrent.futures import ThreadPoolExecutor
import numpy as np, netCDF4 as nc
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

YILLAR = range(1950, 2025)
KLASOR = os.path.join(HAM, "wod_osd")
os.makedirs(KLASOR, exist_ok=True)
DEG = {"Temperature": "T", "Salinity": "S", "Oxygen": "O2", "Phosphate": "PO4", "Nitrate": "NO3",
       "Silicate": "SiO4", "pH": "pH", "Chlorophyll": "Chl"}

def indir(yil):
    url = f"https://noaa-wod-pds.s3.amazonaws.com/{yil}/wod_osd_{yil}.nc"
    yol = os.path.join(KLASOR, f"wod_osd_{yil}.nc")
    if not os.path.exists(yol):
        try:
            urllib.request.urlretrieve(url, yol + ".part")
        except Exception as e:
            return yil, None, str(e)
        os.replace(yol + ".part", yol)
    return yil, yol, None

def isle(yil, yol):
    d = nc.Dataset(yol)
    lat = np.ma.filled(d["lat"][:], np.nan); lon = np.ma.filled(d["lon"][:], np.nan)
    tarih = np.ma.filled(d["date"][:], 0)
    zrs = np.ma.filled(d["z_row_size"][:], 0).astype(int)
    zof = np.concatenate([[0], np.cumsum(zrs)])
    z = np.ma.filled(d["z"][:], np.nan)
    uid = np.ma.filled(d["wod_unique_cast"][:], -1)
    ofs = {}; rs = {}; vals = {}; flg = {}
    for v in DEG:
        if v + "_row_size" not in d.variables:
            rs[v] = np.zeros(len(lat), dtype=int); ofs[v] = np.zeros(len(lat) + 1, dtype=int)
            vals[v] = np.array([]); flg[v] = None
            continue
        r = np.ma.filled(d[v + "_row_size"][:], 0).astype(int)
        rs[v] = r; ofs[v] = np.concatenate([[0], np.cumsum(r)])
        vals[v] = np.ma.filled(d[v][:], np.nan).astype(float)
        fn = v + "_WODflag"
        flg[v] = np.ma.filled(d[fn][:], 9) if fn in d.variables else None
    satirlar = []
    n = len(lat); say = {k: 0 for k in BOLGELER}
    for i in range(n):
        if not np.isfinite(lat[i]) or not np.isfinite(lon[i]): continue
        b = bolge_bul(lon[i], lat[i])
        if b is None: continue
        say[b] += 1
        nz = zrs[i]
        if nz == 0: continue
        zi = z[zof[i]:zof[i] + nz]
        kolon = {}
        for v, ad in DEG.items():
            if rs[v][i] != nz:
                kolon[ad] = np.full(nz, np.nan); continue
            x = vals[v][ofs[v][i]:ofs[v][i] + nz].copy()
            if flg[v] is not None:
                f = flg[v][ofs[v][i]:ofs[v][i] + nz]
                x[f != 0] = np.nan
            kolon[ad] = x
        for j in range(nz):
            if all(not np.isfinite(kolon[a][j]) for a in kolon): continue
            satirlar.append([b, int(uid[i]), int(tarih[i]), round(float(lat[i]), 4), round(float(lon[i]), 4), round(float(zi[j]), 2)] +
                            [("" if not np.isfinite(kolon[a][j]) else float(f"{kolon[a][j]:.5g}")) for a in DEG.values()])
    d.close()
    return satirlar, say

if __name__ == "__main__":
    ozet = {}; hepsi = []; hata = {}
    with ThreadPoolExecutor(6) as ex:
        for yil, yol, e in ex.map(indir, YILLAR):
            if yol is None:
                hata[yil] = e; print(yil, "indirilemedi", e, flush=True); continue
            h = sha256(yol)
            s, say = isle(yil, yol)
            hepsi += s
            ozet[yil] = {"sha256": h, "boyut": os.path.getsize(yol), "cast_sayisi_kutularda": say, "satir": len(s)}
            os.remove(yol)
            print(yil, len(s), say, flush=True)
    with open(os.path.join(VERI, "wod_turk_denizleri.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["bolge", "wod_cast", "tarih", "enlem", "boylam", "derinlik_m"] + list(DEG.values()))
        w.writerows(hepsi)
    json.dump({"yillar": ozet, "hata": hata}, open(os.path.join(HAM, "wod_indirme_ozeti.json"), "w"), indent=1)
    print("toplam satır", len(hepsi))
