"""NOAA PSL "CPC Global Unified Gauge-Based Analysis of Daily Precipitation" (V1.0 RT, 0,5 derece, günlük; https://psl.noaa.gov/data/gridded/data.cpc.globalprecip.html) Marmara havzası kutusu.
Kutu 39,8-41,6 K, 26,0-30,6 D; 0,5 derece kara hücreleri (deniz hücresi yok: CPC kara-ağırlıklı ölçer analizidir). Havza değeri = kutudaki geçerli hücrelerin düz ortalaması (mm/gün).
Doğrulama (bilgi): bu seri GSOD kıyı istasyonu yağışlarının günlük ortalamasıyla r=0,65 (CPC günü bir gün öteye kaydırılınca r=0,74; CPC gün sınırı UTC 00-24 değildir), toplam 511 mm (CPC) ve 478 mm (GSOD).
Bu yüzden özellikler en erken t-2. günü kullanır (aşağıda 21_ozellikler_tur3.py). CHIRPS pentad ürünü, zaman ekseni bu seriyle uyuşmadığı için (r=-0,05) KULLANILMADI.
Bu bir nehir debisi DEĞİLDİR; kıyıya taşınan su/besin yükünün vekilidir. Çıktı: data/cpc_yagis_havza_gunluk.csv, data/cpc_yagis_ozet.json. Ham: HAM3/cpc_precip/precip.{2020,2021}.nc."""
import os, sys, json
import numpy as np, pandas as pd, netCDF4 as nc
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
if __name__ == "__main__":
    parca = []; sha = {}
    for yil in (2020, 2021):
        f = os.path.join(HAM3, "cpc_precip", f"precip.{yil}.nc"); sha[os.path.basename(f)] = sha256(f)
        d = nc.Dataset(f); lat = np.array(d["lat"][:], float); lon = np.array(d["lon"][:], float); t = np.array(d["time"][:], dtype=float)
        ii = np.where((lat >= 39.8) & (lat <= 41.6))[0]; jj = np.where((lon >= 26.0) & (lon <= 30.6))[0]
        P = np.ma.filled(d["precip"][:, ii, :][:, :, jj].astype(float), np.nan); P[P < 0] = np.nan
        tarih = pd.Timestamp("1900-01-01") + pd.to_timedelta(t, unit="h")
        parca.append(pd.DataFrame({"tarih": tarih.date.astype(str), "havza_ort_mm": np.round(np.nanmean(P.reshape(P.shape[0], -1), axis=1), 3), "n_hucre": np.isfinite(P.reshape(P.shape[0], -1)).sum(1)}))
    out = pd.concat(parca, ignore_index=True)
    out.to_csv(os.path.join(VERI, "cpc_yagis_havza_gunluk.csv"), index=False)
    gs = pd.read_csv(os.path.join(VERI, "gsod_gunluk.csv"), parse_dates=["tarih"]); gs = gs[gs.bolge == "marmara"].groupby("tarih").yagis_mm.mean()
    cp = pd.Series(out.havza_ort_mm.values, index=pd.to_datetime(out.tarih)); j = pd.concat([cp.rename("cpc"), gs.rename("gsod")], axis=1, sort=True).dropna()
    o = {"kaynak": "NOAA PSL CPC Global Unified Gauge-Based Analysis of Daily Precipitation V1.0 RT (0,5 derece)", "lisans": "NOAA PSL açık veri; atıf: CPC Global Unified Precipitation data provided by the NOAA PSL, Boulder, Colorado, USA, https://psl.noaa.gov",
         "kutu": {"enlem": [39.8, 41.6], "boylam": [26.0, 30.6]}, "gecerli_hucre": int(out.n_hucre.max()), "gun": int(len(out)),
         "gsod_ile_r_ayni_gun": float(j.cpc.corr(j.gsod)), "gsod_ile_r_cpc_bir_gun_oncesi": float(j.cpc.corr(j.gsod.shift(-1))), "toplam_mm_cpc": float(j.cpc.sum()), "toplam_mm_gsod": float(j.gsod.sum()),
         "n_karsilastirma_gunu": int(len(j)), "sha256": sha}
    json.dump(o, open(os.path.join(VERI, "cpc_yagis_ozet.json"), "w"), ensure_ascii=False, indent=1); print(o)
