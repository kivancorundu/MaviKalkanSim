"""Tur 5: döşeme başına statik su maskesi (60 m). Önceden kayıt: docs/RAPOR.md bölüm 22.
Nisan-Ekim 2016-2025'ten en fazla %15 bulutlu sahneler arasından tarihe eşit aralıklı 24 sahne; SCL∈{4,5,6} gözlemleri içinde SCL=6 sıklığı >= 0,5 ve en az 8 gözlem; sonra karaya komşu pikseller 1 piksel aşındırılır.
Yalnızca SCL kullanılır (etiketlerden bağımsız). Çıktı: SU_MASKE/<döşeme>.npy (bool 1830x1830) ve data/su_maskesi_ozet.json (sha256, su piksel sayısı, kullanılan sahneler).
Kullanım: python3 -I scripts/31_su_maskesi.py [döşeme ...]"""
import os, sys, json
import numpy as np
from scipy.ndimage import binary_erosion
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2oku
from common import VERI, sha256
import rasterio
from rasterio.enums import Resampling
SU = os.environ.get("SU_MASKE", os.path.join(os.path.dirname(s2oku.ONBELLEK), "su_maske"))
TILES = ["35TNE", "35TNF", "35TPE", "35TPF", "32TQQ", "32TQR"]
def scl_oku(it):
    for k in range(4):
        try:
            with rasterio.Env(**s2oku.RENV), rasterio.open(it.assets["scl"].href) as ds: return ds.read(1, out_shape=(1830, 1830), resampling=Resampling.mode)
        except Exception as e:
            import time; time.sleep(2 ** (k + 1)); son = e
    raise RuntimeError(str(son))
def maske(tile, c):
    os.makedirs(SU, exist_ok=True); adaylar = {}
    for y in range(2016, 2026):
        s = c.search(collections=["sentinel-2-l2a"], query={"grid:code": {"eq": f"MGRS-{tile}"}, "eo:cloud_cover": {"lt": 15}}, datetime=f"{y}-04-01/{y}-10-31", limit=100)
        for it in s.items():
            k = it.datetime.strftime("%Y-%m-%d")
            if k not in adaylar or s2oku.surum_sirasi(it) > s2oku.surum_sirasi(adaylar[k]): adaylar[k] = it
    gunler = sorted(adaylar); sec = [gunler[i] for i in np.unique(np.linspace(0, len(gunler) - 1, 24).round().astype(int))]
    with ThreadPoolExecutor(6) as ex: scls = list(ex.map(lambda d: scl_oku(adaylar[d]), sec))
    S = np.stack(scls); gor = np.isin(S, (4, 5, 6)).sum(0); su = (S == 6).sum(0)
    m = (gor >= 8) & (su / np.maximum(gor, 1) >= 0.5)
    m = binary_erosion(~((~m)), structure=np.ones((3, 3), bool), border_value=0) if False else binary_erosion(m, structure=np.ones((3, 3), bool), border_value=1)
    np.save(os.path.join(SU, tile + ".npy"), m)
    return {"sahne_sayisi": len(sec), "tarihler": sec, "su_piksel": int(m.sum()), "su_alan_km2": float(m.sum() * 0.0036), "sha256": sha256(os.path.join(SU, tile + ".npy"))}
if __name__ == "__main__":
    c = s2oku.istemci(); tl = sys.argv[1:] or TILES; yol = os.path.join(VERI, "su_maskesi_ozet.json"); R = json.load(open(yol)) if os.path.exists(yol) else {}
    for t in tl:
        R[t] = maske(t, c); print(t, {k: v for k, v in R[t].items() if k != "tarihler"}, flush=True)
        json.dump(R, open(yol, "w"), ensure_ascii=False, indent=1)
