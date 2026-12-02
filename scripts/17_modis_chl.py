"""NASA Aqua MODIS günlük klorofil-a, 4 km (L3SMI, bilim kalitesi; NOAA SWFSC ERD ERDDAP 'erdMH1chla1day'; NASA açık veri politikası) Marmara kutusundan hücre-gün klorofil.
Her OISST 0,25 derece hücresi için o gün hücre içindeki geçerli (bulutsuz) 4 km piksellerin log10(klorofil) ortalaması; hücre-gün değeri en az 3 geçerli piksel varsa kabul edilir.
Pikseller %3-12 oranında geçerlidir (Marmara'da bulut, güneş parıltısı ve kalite bayrakları); bu yüzden ürün seyrektir. Mücilaj yüzeyi uydu klorofil algoritmasını etkileyebilir (karıştırıcı etki; raporda belirtilmiştir).
Çıktı: data/modis_klorofil_hucre_gunluk.csv (tarih, enlem, boylam, log10chl, n_piksel), data/modis_klorofil_ozet.json. Ham: HAM3/modis_chla_1day/chla_*.nc."""
import os, sys, glob, json
import numpy as np, pandas as pd, netCDF4 as nc
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
if __name__ == "__main__":
    dosyalar = sorted(glob.glob(os.path.join(HAM3, "modis_chla_1day", "chla_*.nc")))
    ois = pd.read_csv(os.path.join(VERI, "oisst_gunluk.csv")); ois = ois[ois.bolge == "marmara"]
    hucre = ois[["enlem", "boylam"]].drop_duplicates().sort_values(["enlem", "boylam"]).values
    satir = []; geçerli_piksel = 0; toplam_piksel = 0
    for f in dosyalar:
        d = nc.Dataset(f)
        t = np.array(d["time"][:], dtype=float); lat = np.array(d["latitude"][:], dtype=float); lon = np.array(d["longitude"][:], dtype=float)
        C = np.ma.filled(d["chlorophyll"][:].astype(float), np.nan)
        geçerli_piksel += int(np.isfinite(C).sum()); toplam_piksel += int(C.size)
        for ti in range(len(t)):
            gun = pd.Timestamp(t[ti], unit="s").floor("D")
            for la, lo in hucre:
                m = (np.abs(lat - la) <= .125)[:, None] & (np.abs(lon - lo) <= .125)[None, :]
                v = C[ti][m]; v = v[np.isfinite(v) & (v > 0)]
                if len(v) >= 3:
                    satir.append([gun.date().isoformat(), la, lo, round(float(np.log10(v).mean()), 4), int(len(v))])
    out = pd.DataFrame(satir, columns=["tarih", "enlem", "boylam", "log10chl", "n_piksel"]).drop_duplicates(["tarih", "enlem", "boylam"])
    out.to_csv(os.path.join(VERI, "modis_klorofil_hucre_gunluk.csv"), index=False)
    o = {"kaynak": "Aqua MODIS L3SMI günlük klorofil-a 4 km (ERDDAP erdMH1chla1day)", "lisans": "NASA açık veri politikası; ERDDAP lisans notu: serbest kullanım, garanti yok",
         "gecerli_piksel_orani": geçerli_piksel / toplam_piksel, "hucre_gun_sayisi": int(len(out)), "tarih_sayisi": int(out.tarih.nunique()), "hucre_sayisi": int(len(hucre)),
         "log10chl_ortalama": float(out.log10chl.mean()), "sha256": {os.path.basename(f): sha256(f) for f in dosyalar}}
    json.dump(o, open(os.path.join(VERI, "modis_klorofil_ozet.json"), "w"), ensure_ascii=False, indent=1)
    print({k: v for k, v in o.items() if k != "sha256"})
