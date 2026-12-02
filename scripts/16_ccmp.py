"""RSS CCMP V3.1 (6 saatlik, 0,25 derece, 10 m rüzgâr hızı 'ws'; CC BY 4.0; ERDDAP ccmp_31 @ coastwatch.pfeg.noaa.gov) Marmara kutusundan hücre-gün rüzgâr hızı.
CCMP uydu rüzgârlarını ve ERA5 arka planını birleştiren L4 analizidir (Mears vd. 2022, doi:10.3390/rs14174230). Bu bir gözlem değil analiz ürünüdür.
OISST hücre merkezleriyle (x.125 + 0,25k) aynı ızgaradır: eşleştirme doğrudan. Günlük değer: aynı UTC günündeki 6 saatlik değerlerin ortalaması (en az 3 değer).
Çıktı: data/ccmp_marmara_gunluk.csv (tarih, enlem, boylam, ws_ms), data/ccmp_ozet.json (SHA-256, kapsam, eksik oranı).
Ham: HAM3/ccmp_31/ws_{a,b,c,d}.csv."""
import os, sys, glob, json
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
if __name__ == "__main__":
    dosyalar = sorted(glob.glob(os.path.join(HAM3, "ccmp_31", "ws_*.csv")))
    d = pd.concat([pd.read_csv(f, skiprows=[1]) for f in dosyalar], ignore_index=True)
    d["time"] = pd.to_datetime(d["time"]).dt.tz_localize(None)
    d["tarih"] = d["time"].dt.floor("D")
    d.loc[d.ws < 0, "ws"] = np.nan
    ois = pd.read_csv(os.path.join(VERI, "oisst_gunluk.csv")); ois = ois[ois.bolge == "marmara"]
    hucre = ois[["enlem", "boylam"]].drop_duplicates()
    d = d.merge(hucre, left_on=["latitude", "longitude"], right_on=["enlem", "boylam"], how="inner")
    g = d.groupby(["tarih", "enlem", "boylam"]).ws.agg(["mean", "count"]).reset_index()
    g.loc[g["count"] < 3, "mean"] = np.nan
    g = g.rename(columns={"mean": "ws_ms", "count": "n6s"})
    g["ws_ms"] = g.ws_ms.round(3)
    g.to_csv(os.path.join(VERI, "ccmp_marmara_gunluk.csv"), index=False)
    gz = g[(g.tarih >= "2021-01-01") & (g.tarih <= "2021-08-31")]
    ozet = {"kaynak": "RSS CCMP V3.1 6 saatlik rüzgâr analizi (ERDDAP ccmp_31)", "lisans": "CC BY 4.0", "atif": "Mears vd. 2022, doi:10.3390/rs14174230; Atlas vd. 2011",
            "hucre_sayisi": int(len(hucre)), "satir": int(len(g)), "tarih_araligi": [str(g.tarih.min().date()), str(g.tarih.max().date())],
            "eksik_oran_2021_ocak_agustos": float(gz.ws_ms.isna().mean()), "ort_ws_2021_ocak_agustos_ms": float(gz.ws_ms.mean()),
            "sha256": {os.path.basename(f): sha256(f) for f in dosyalar}}
    json.dump(ozet, open(os.path.join(VERI, "ccmp_ozet.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in ozet.items() if k != "sha256"}, ensure_ascii=False)); print(len(hucre), "hücre; ilk satırlar\n", g.head(3).to_string())
