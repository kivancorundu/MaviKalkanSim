"""NOAA World Ocean Database (WOD) 2020-2022 yıllık dosyalarını (OSD, CTD, APB, DRB, MRB, XBT; 2021 için ayrıca PFL ve GLD) tarar:
dört bölge kutusunda, "Türkiye çevresi" kutusunda ve tüm Karadeniz kutusunda kaç cast (istasyon/profil) olduğunu sayar.
Amaç: 2021 Marmara'sı (ve diğer Türk denizleri) için oksijen/besin/pH/klorofil kaydı var mı? Sonuç data/wod_2020_2022_tarama.json içindedir.
Kaynak: s3://noaa-wod-pds/<yıl>/wod_<tür>_<yıl>.nc (anonim, AWS Açık Veri). Ham dosyalar HAM2/wod_<tür>_<yıl>/ altındadır (depoya konmaz).
Yalnızca enlem/boylam okunur; bir kutuda cast bulunursa 01_wod.py içindeki `isle` ile ayrıntı çıkarılır."""
import os, sys, json, glob
import numpy as np, netCDF4 as nc
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
HAM2 = os.environ.get("HAM2", "/tmp/claude-0/-home-user-MaviKalkanSim/b29f5572-d255-58b5-856d-61099332c843/scratchpad/veri_ham2")
GENIS = {"turkiye_cevresi": {"lon": (24.0, 42.0), "lat": (34.0, 42.5)}, "karadeniz_tum": {"lon": (27.5, 41.8), "lat": (41.0, 46.6)}}

def say(lon, lat, b):
    return int(((lon >= b["lon"][0]) & (lon <= b["lon"][1]) & (lat >= b["lat"][0]) & (lat <= b["lat"][1])).sum())

if __name__ == "__main__":
    sonuc = {}
    for f in sorted(glob.glob(os.path.join(HAM2, "wod_*_20??", "wod_*_20??.nc"))):
        ad = os.path.basename(f)
        d = nc.Dataset(f)
        lat = np.ma.filled(d["lat"][:], np.nan); lon = np.ma.filled(d["lon"][:], np.nan); tm = np.ma.filled(d["date"][:], 0)
        d.close()
        r = {"sha256": sha256(f), "bayt": os.path.getsize(f), "cast_toplam": int(len(lat)),
             "bolge_kutulari": {k: say(lon, lat, b) for k, b in BOLGELER.items()},
             "genis_kutular": {k: say(lon, lat, b) for k, b in GENIS.items()}}
        sonuc[ad] = r
        print(ad, r["cast_toplam"], r["bolge_kutulari"], r["genis_kutular"], flush=True)
    json.dump({"aciklama": "WOD 2020-2022 yıllık dosyalarında Türk denizi kutularındaki cast sayıları (enlem/boylam taraması)", "dosyalar": sonuc,
               "bolge_kutulari": {k: {"lon": b["lon"], "lat": b["lat"]} for k, b in BOLGELER.items()}, "genis_kutular": GENIS,
               "not": "wod_osd_2020.nc AWS'de yok (404). Hiçbir dosyada dört bölge kutusunda cast yoktur."},
              open(os.path.join(VERI, "wod_2020_2022_tarama.json"), "w"), indent=1, ensure_ascii=False)
