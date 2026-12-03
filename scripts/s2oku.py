"""Tur 5: Sentinel-2 L2A (açık COG arşivi, Element84 Earth Search v1 'sentinel-2-l2a', veri: sentinel-cogs.s3.us-west-2.amazonaws.com) düşük çözünürlüklü okuma.
Tam sahne indirilmez; COG overview'larından 60 m (10980/6 = 1830 piksel) okunur. Yansıma = DN*1e-4; DN=0 nodata. DİKKAT: STAC üstverisi işleme taban çizgisi >= 04.00 için offset -0,1 bildirir ama arşivde bazı sahnelerde DN'ye +1000 eklenmiş (2022 Şubat), bazılarında eklenmemiş (2021 Mayıs, 2022 Temmuz, 2024); bu yüzden offset sahne başına VERİDEN saptanır: B08 ve B12 DN'lerinin %1'lik yüzdeliği >= 800 ise offset var (koyu su pikselinde DN 1000'in altına inmez), yoksa yok.
Aynı edinim için birden çok işleme sürümü varsa (…_0_L2A, …_1_L2A) en yüksek işleme taban çizgisi seçilir (önceden kayıt: docs/RAPOR.md bölüm 22).
Kullanım: bu modül içe aktarılır; ham diziler ONBELLEK altında (depoya konmaz)."""
import os, time, hashlib
import numpy as np
import rasterio
from rasterio.enums import Resampling
from pystac_client import Client

STAC = "https://earth-search.aws.element84.com/v1"
ONBELLEK = os.environ.get("S2ONBELLEK", "/tmp/claude-0/-home-user-MaviKalkanSim/b29f5572-d255-58b5-856d-61099332c843/scratchpad/s2_60")
BANT = {"B02": "blue", "B03": "green", "B04": "red", "B05": "rededge1", "B06": "rededge2", "B08": "nir", "B11": "swir16", "B12": "swir22"}
BANT_SIRA = list(BANT)
F = 6                      # 10 m -> 60 m
RENV = dict(CURL_CA_BUNDLE="/root/.ccr/ca-bundle.crt", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MULTIPLEX="YES", GDAL_HTTP_VERSION="2", GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="2",
            CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", VSI_CACHE="FALSE")

def istemci(): return Client.open(STAC)

def surum_sirasi(item):
    """Daha yüksek işleme taban çizgisi daha iyidir; eşitlikte daha büyük sıra numarası."""
    pb = item.properties.get("s2:processing_baseline", "00.00")
    try: x = float(pb)
    except ValueError: x = 0.0
    return (x, item.id)

def ara(c, kutu_kodu, t0, t1, bulut_azami=100.0):
    """Bir MGRS döşemesi (ör. '35TPF') ve tarih aralığı için sahneler; (tarih, döşeme) başına en yüksek işleme sürümü."""
    s = c.search(collections=["sentinel-2-l2a"], query={"grid:code": {"eq": f"MGRS-{kutu_kodu}"}}, datetime=f"{t0}/{t1}", limit=100)
    en = {}
    for it in s.items():
        k = it.datetime.strftime("%Y-%m-%d")
        if k not in en or surum_sirasi(it) > surum_sirasi(en[k]): en[k] = it
    return {k: v for k, v in en.items() if (v.properties.get("eo:cloud_cover") or 0) <= bulut_azami}

def _oku_bant(href, olcek, ofs, mod, n_cikis):
    with rasterio.open(href) as ds:
        a = ds.read(1, out_shape=(n_cikis, n_cikis), resampling=mod)
    return a

def oku(item, f=F, yeniden=3, onbellek=True):
    """(refl[8,H,W] float32 NaN=nodata, scl[H,W] uint8, meta). Önbellek: ONBELLEK/<id>.npz"""
    os.makedirs(ONBELLEK, exist_ok=True); yol = os.path.join(ONBELLEK, item.id + f"_{f}.npz")
    if onbellek and os.path.exists(yol):
        z = np.load(yol); return z["refl"].astype(np.float32), z["scl"], {"id": item.id, "baseline": item.properties.get("s2:processing_baseline"), "ofs_var": bool(z["ofs"][0])}
    n = 10980 // f; son = None
    for k in range(yeniden + 1):
        try:
            with rasterio.Env(**RENV):
                dnler = np.full((len(BANT), n, n), np.nan, np.float32)
                for i, b in enumerate(BANT_SIRA):
                    dn = _oku_bant(item.assets[BANT[b]].href, 1e-4, 0.0, Resampling.average, n).astype(np.float32); dn[dn == 0] = np.nan
                    dnler[i] = dn
                p1 = [float(np.nanpercentile(dnler[BANT_SIRA.index(k)], 1)) for k in ("B08", "B12")]
                ofs_var = bool(min(p1) >= 800.0)
                refl = (dnler - (1000.0 if ofs_var else 0.0)) * 1e-4
                scl = _oku_bant(item.assets["scl"].href, 1, 0, Resampling.mode, n).astype(np.uint8)
            if onbellek: np.savez(yol + ".tmp.npz", refl=refl.astype(np.float16), scl=scl, ofs=np.array([ofs_var, p1[0], p1[1]])); os.replace(yol + ".tmp.npz", yol)
            return refl, scl, {"id": item.id, "baseline": item.properties.get("s2:processing_baseline"), "ofs_var": ofs_var, "p1min": float(min(p1))}
        except Exception as e:
            son = e; time.sleep(2 ** (k + 1))
    raise RuntimeError(f"okuma başarısız {item.id}: {son}")

def ozellik(refl):
    """Önceden kayıtlı 13 özellik (bölüm 22): 8 yansıma + NDVI, FAI, NDWI, B04/B03, B03/B02. Koyu suda negatif yansımaları bastırmak için yansımalar 0,0005'e alttan kırpılır."""
    b02, b03, b04, b05, b06, b08, b11, b12 = np.clip(refl, 0.0005, None)
    e = 1e-6
    ndvi = (b08 - b04) / (b08 + b04 + e)
    fai = b08 - (b04 + (b11 - b04) * (842.0 - 665.0) / (1610.0 - 665.0))
    ndwi = (b03 - b08) / (b03 + b08 + e)
    return np.stack([b02, b03, b04, b05, b06, b08, b11, b12, ndvi, fai, ndwi, b04 / (b03 + e), b03 / (b02 + e)])
OZ_AD = ["B02", "B03", "B04", "B05", "B06", "B08", "B11", "B12", "NDVI", "FAI", "NDWI", "B04/B03", "B03/B02"]

# ---------------------------------------------------------------- döşeme coğrafyası ve 0,25° hücre ızgarası
import pyproj
_GEO = {}
def tile_geo(c, tile):
    """(epsg, sol-üst E, sol-üst K) STAC'tan; döşeme başına bir kez."""
    if tile not in _GEO:
        it = next(c.search(collections=["sentinel-2-l2a"], query={"grid:code": {"eq": f"MGRS-{tile}"}}, datetime="2024-06-01/2024-06-30", limit=1).items())
        tr = it.assets["blue"].to_dict()["proj:transform"]; code = it.properties.get("proj:code") or f"EPSG:{it.properties['proj:epsg']}"
        _GEO[tile] = (int(code.split(":")[1]), float(tr[2]), float(tr[5]))
    return _GEO[tile]
SAHIP = 1667   # 100 km / 60 m: döşemenin kendi 100 km karesi (örtüşme şeridi sayılmaz)
def hucre_izgara(epsg, ulE, ulN, n=1830, adim=0.25):
    """60 m piksel merkezleri için 0,25° hücre merkezi enlem/boylam (float32, n x n)."""
    tr = pyproj.Transformer.from_crs(epsg, 4326, always_xy=True)
    cc, rr = np.meshgrid(np.arange(n), np.arange(n)); E = ulE + 60.0 * (cc + 0.5); N = ulN - 60.0 * (rr + 0.5)
    lo, la = tr.transform(E, N)
    return (np.floor(la / adim) * adim + adim / 2).astype(np.float32), (np.floor(lo / adim) * adim + adim / 2).astype(np.float32)
