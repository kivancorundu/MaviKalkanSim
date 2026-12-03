"""Tur 4: Kuzey Adriyatik 2024 müsilaj olayı için ikinci, AYRI etiket kümesi (Marmara 2021 ile karıştırılmaz).
Kaynak: GitHub germanasergi/mucilage-detection (commit cf07976ef0401005dac4f48cdcb87e173a9ee98e), csv/patches_valid.csv ve csv/patches_final.csv.
Etiketler, depo yazarının Sentinel-2 L2A (T32TQQ, T32TQR; 16 tarih, Haziran-Temmuz 2024) 256x256 piksel (10 m) yamalarını gözle tek tek etiketlemesidir
(depodaki src/notebooks/labeling.ipynb: 0=temiz su, 1=müsilaj, -1=aykırı, 3=bulut, ...). Lisans belirtilmemiş; yalnızca türetilmiş hücre-gün tablosu depoya konur.
Yöntem: iki dosya aynı yama için aynı etiketi veriyorsa (temiz su / müsilaj) yama kullanılır; 14 yamada iki dosya çelişir -> atılır (bkz. docs/RAPOR.md).
Yama merkezi: T32TQQ sol-üst (E=699960, N=5000040), T32TQR sol-üst (E=699960, N=5100040) (Sentinel-2 döşeme ızgarası: 109,8 km, sol-üst = 100 km karesinin sol-üstü; varsayım, +-5 km hatası 0,25 derece hücre için ihmal edilir),
UTM 32N (EPSG:32632) -> enlem/boylam -> 0,25 derece OISST hücresi (merkez = k*0,25+0,125).
Hücre-gün etiketi: hücrede o tarihte en az bir müsilaj yaması varsa 1; yalnız temiz su yamaları varsa 0; yama yoksa gözlenmedi. Gözlenen yama sayısı kaydedilir.
Çıktı: data/adriyatik_hucre_gunluk.csv. Kullanım: HAM4=<ham klasör> python3 -I scripts/23_adriyatik_etiket.py (HAM4/gh_germanasergi_mucilage-detection/csv içinde 2 dosya)."""
import os, sys, json
import numpy as np, pandas as pd, pyproj
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
HAM4 = os.environ.get("HAM4", "/tmp/claude-0/-home-user-MaviKalkanSim/b29f5572-d255-58b5-856d-61099332c843/scratchpad/veri_ham4")
R = os.path.join(HAM4, "gh_germanasergi_mucilage-detection", "csv")
v = pd.read_csv(os.path.join(R, "patches_valid.csv")); f = pd.read_csv(os.path.join(R, "patches_final.csv"))
m = f.merge(v, on=["zarr_path", "x", "y"], suffixes=("_f", "_v"))
m["tarih"] = pd.to_datetime(m.zarr_path.str.extract(r"_(\d{8})T")[0]); m["tile"] = m.zarr_path.str.extract(r"_T(\d\d[A-Z]{3})_")[0]
ul = {"32TQQ": (699960, 5000040), "32TQR": (699960, 5100040)}
tr = pyproj.Transformer.from_crs(32632, 4326, always_xy=True)
E_ = [ul[r.tile][0] + 10 * (r.x + 128) for r in m.itertuples()]; N_ = [ul[r.tile][1] - 10 * (r.y + 128) for r in m.itertuples()]
m["lon"], m["lat"] = tr.transform(np.array(E_), np.array(N_))
uyum = ((m.label_f == 0) & (m.label_v == "clean_water")) | ((m.label_f == 1) & (m.label_v == "mucilage"))
ozet = {"yama_final": int(len(f)), "yama_valid": int(len(v)), "iki_dosyada_ortak": int(len(m)), "etiketi_celisen_atilan": int((~uyum).sum()), "kullanilan_yama": int(uyum.sum()),
        "kullanilan_pozitif_yama": int(m[uyum].label_f.sum()), "tarih": int(m[uyum].tarih.nunique())}
m = m[uyum].copy(); m["y"] = m.label_f.astype(int)
m["enlem"] = (np.floor(m.lat / 0.25) * 0.25 + 0.125).round(3); m["boylam"] = (np.floor(m.lon / 0.25) * 0.25 + 0.125).round(3)
g = m.groupby(["tarih", "enlem", "boylam"]).agg(yama=("y", "size"), muc_yama=("y", "sum")).reset_index()
g["y"] = (g.muc_yama > 0).astype(int); g["tarih"] = g.tarih.dt.strftime("%Y-%m-%d")
g.to_csv(os.path.join(VERI, "adriyatik_hucre_gunluk.csv"), index=False)
ozet.update({"hucre_gun": int(len(g)), "pozitif_hucre_gun": int(g.y.sum()), "hucre": int(g.groupby(["enlem", "boylam"]).ngroups), "tarihler": sorted(g.tarih.unique().tolist())})
json.dump(ozet, open(os.path.join(VERI, "adriyatik_etiket_ozet.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in ozet.items() if k != "tarihler"}, ensure_ascii=False))
