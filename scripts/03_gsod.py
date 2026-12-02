"""NOAA Global Surface Summary of the Day (GSOD) günlük kıyı istasyonu verisi.
Kaynak: s3://noaa-gsod-pds/<yıl>/<USAF><WBAN>.csv (anonim). Birimler: GSOD °F, knot, mb -> °C, m/s, hPa.
Eksik kodları: TEMP/DEWP/MAX/MIN 9999.9, SLP 9999.9, WDSP/MXSPD/GUST 999.9."""
import os, sys, csv, json, urllib.request
import pandas as pd, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
# İstasyon seçimi bu projede yapıldı: bölge kutusundaki/yakınındaki kıyı istasyonları (isd-history.csv).
ISTASYON = {
    "marmara": ["17056099999", "17115099999", "17119099999", "17066199999", "17060099999", "17064099999"],
    "karadeniz": ["17038099999"], "ege": ["17220099999"], "akdeniz": ["17340099999"]}
YILLAR = [2020, 2021]
KLASOR = os.path.join(HAM, "gsod"); os.makedirs(KLASOR, exist_ok=True)
def f2c(x): return (x - 32) * 5 / 9
def kt2ms(x): return x * 0.514444
if __name__ == "__main__":
    satir = []; sha = {}; meta = []
    for b, lst in ISTASYON.items():
        for ist in lst:
            for y in YILLAR:
                yol = os.path.join(KLASOR, f"gsod_{y}_{ist}.csv")
                if not os.path.exists(yol):
                    try: urllib.request.urlretrieve(f"https://noaa-gsod-pds.s3.amazonaws.com/{y}/{ist}.csv", yol)
                    except Exception as e: print("YOK", y, ist, e); continue
                sha[f"{y}/{ist}"] = sha256(yol)
                d = pd.read_csv(yol)
                d = d[(d.DATE >= "2020-12-01") & (d.DATE <= "2021-08-31")]
                for _, r in d.iterrows():
                    t = r.TEMP; mx = r.WDSP; sl = r.SLP
                    satir.append([b, ist, r.NAME, r.LATITUDE, r.LONGITUDE, r.DATE,
                        "" if t >= 9999 else round(f2c(t), 1),
                        "" if r.WDSP >= 999 else round(kt2ms(r.WDSP), 1),
                        "" if r.MXSPD >= 999 else round(kt2ms(r.MXSPD), 1),
                        "" if r.GUST >= 999 else round(kt2ms(r.GUST), 1),
                        "" if sl >= 9999 else round(sl, 1),
                        "" if r.DEWP >= 9999 else round(f2c(r.DEWP), 1),
                        "" if r.PRCP >= 99 else round(r.PRCP * 25.4, 1)])
    with open(os.path.join(VERI, "gsod_gunluk.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["bolge", "istasyon", "ad", "enlem", "boylam", "tarih", "hava_C", "ruzgar_ms", "azami_ruzgar_ms", "ani_ruzgar_ms", "basinc_hPa", "cigNoktasi_C", "yagis_mm"])
        w.writerows(satir)
    json.dump(sha, open(os.path.join(HAM, "gsod_sha256.json"), "w"))
    print(len(satir))
