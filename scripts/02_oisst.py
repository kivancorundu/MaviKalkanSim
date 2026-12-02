"""NOAA OISST v2.1 (AVHRR) günlük 0.25 derece SST ve 'anom' (1971-2000 iklimine göre sapma) alanlarını
dört bölge kutusu için ayıklar. Kaynak: s3://noaa-cdr-sea-surface-temp-optimum-interpolation-pds (anonim).
Yalnızca değeri olan (kara maskesi dışı) hücreler tutulur."""
import os, sys, csv, json, datetime as dt, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np, netCDF4 as nc
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
BASLA, BITIS = dt.date(2020, 12, 1), dt.date(2021, 8, 31)
KLASOR = os.path.join(HAM, "oisst"); os.makedirs(KLASOR, exist_ok=True)
URL = "https://noaa-cdr-sea-surface-temp-optimum-interpolation-pds.s3.amazonaws.com/data/v2.1/avhrr/{ym}/oisst-avhrr-v02r01.{ymd}.nc"

def indir(g):
    yol = os.path.join(KLASOR, f"oisst_{g:%Y%m%d}.nc")
    if not os.path.exists(yol):
        urllib.request.urlretrieve(URL.format(ym=f"{g:%Y%m}", ymd=f"{g:%Y%m%d}"), yol + ".part")
        os.replace(yol + ".part", yol)
    return g, yol

if __name__ == "__main__":
    gunler = [BASLA + dt.timedelta(i) for i in range((BITIS - BASLA).days + 1)]
    satir = []; sha = {}
    with ThreadPoolExecutor(8) as ex:
        for g, yol in ex.map(indir, gunler):
            sha[f"{g:%Y%m%d}"] = sha256(yol)
            d = nc.Dataset(yol)
            lat = d["lat"][:]; lon = d["lon"][:]
            sst = d["sst"][0, 0]; an = d["anom"][0, 0]
            for k, b in BOLGELER.items():
                ii = np.where((lat >= b["lat"][0]) & (lat <= b["lat"][1]))[0]
                jj = np.where((lon >= b["lon"][0]) & (lon <= b["lon"][1]))[0]
                for i in ii:
                    for j in jj:
                        if np.ma.is_masked(sst[i, j]): continue
                        satir.append([f"{g:%Y-%m-%d}", k, round(float(lat[i]), 3), round(float(lon[j]), 3),
                                      round(float(sst[i, j]), 2), "" if np.ma.is_masked(an[i, j]) else round(float(an[i, j]), 2)])
            d.close()
    with open(os.path.join(VERI, "oisst_gunluk.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["tarih", "bolge", "enlem", "boylam", "sst_C", "anom_C"]); w.writerows(satir)
    json.dump(sha, open(os.path.join(HAM, "oisst_sha256.json"), "w"))
    print(len(satir), "satır;", len(gunler), "dosya")
