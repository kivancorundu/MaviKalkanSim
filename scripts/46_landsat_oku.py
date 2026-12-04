"""Tur 6: Landsat Collection 2 Level-2 (Planetary Computer STAC 'landsat-c2-l2'; veri landsateuwest.blob.core.windows.net, anonim salt-okuma SAS jetonu) düşük çözünürlüklü okuma.
Giriş/anahtar/hesap yok: jeton https://planetarycomputer.microsoft.com/api/sas/v1/token/landsateuwest/landsat-c2 adresinden anonim alınır. Tam sahne indirilmez; COG overview'ından 60 m (30 m / 2, ortalama) okunur.
Yansıma = DN*2,75e-5 - 0,2 (STAC raster:bands); DN=0 nodata. Bantlar: blue, green, red, nir08, swir16, swir22 (Landsat 5/7: B1-B5, B7; Landsat 8/9: B2-B7) ve qa_pixel (docs/RAPOR.md bölüm 28.1).
Kullanım: bu modül içe aktarılır; ham diziler depoya konmaz."""
import os, time, threading
import numpy as np, requests, rasterio
from rasterio.enums import Resampling

STAC = "https://planetarycomputer.microsoft.com/api/stac/v1"
JETON_URL = "https://planetarycomputer.microsoft.com/api/sas/v1/token/landsateuwest/landsat-c2"
BANT = ["blue", "green", "red", "nir08", "swir16", "swir22"]          # S2 karşılıkları: B02 B03 B04 B08 B11 B12
RENV = dict(CURL_CA_BUNDLE="/root/.ccr/ca-bundle.crt", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="2",
            CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".TIF,.tif", VSI_CACHE="FALSE")
# qa_pixel kapalı bitleri: 0 dolgu, 1 genişletilmiş bulut, 2 sirrus, 3 bulut, 4 gölge, 5 kar
QA_KAPALI = (1 << 0) | (1 << 1) | (1 << 2) | (1 << 3) | (1 << 4) | (1 << 5)
_J = {"t": 0.0, "v": None}; _K = threading.Lock()

def jeton():
    with _K:
        if _J["v"] is None or time.time() - _J["t"] > 20 * 60:
            for k in range(4):
                try:
                    _J["v"] = requests.get(JETON_URL, timeout=30).json()["token"]; _J["t"] = time.time(); break
                except Exception:
                    time.sleep(2 ** (k + 1))
        return _J["v"]

def arama(yol, satir, t0, t1, bulut_azami=60.0):
    """(yol, satır) ve tarih aralığı için T1 sahneleri (STAC item sözlükleri), tarihe göre sıralı. Sayfalama yapılır."""
    body = {"collections": ["landsat-c2-l2"], "datetime": f"{t0}/{t1}", "limit": 100,
            "query": {"landsat:wrs_path": {"eq": str(yol)}, "landsat:wrs_row": {"eq": f"{satir:03d}"}, "eo:cloud_cover": {"lte": bulut_azami}, "landsat:collection_category": {"eq": "T1"}}}
    out = []
    for k in range(4):
        try:
            r = requests.post(STAC + "/search", json=body, timeout=60).json(); break
        except Exception:
            time.sleep(2 ** (k + 1))
    out += r.get("features", [])
    return sorted(out, key=lambda x: x["properties"]["datetime"])

def sahne_al(sahne_id):
    return requests.get(STAC + f"/collections/landsat-c2-l2/items/{sahne_id}", timeout=60).json()

def _oku(href, oh, ow, mod, maskeli):
    with rasterio.Env(**RENV):
        with rasterio.open(href + "?" + jeton()) as ds:
            a = ds.read(1, out_shape=(oh, ow), resampling=mod, masked=maskeli)
            tr = ds.transform * rasterio.Affine.scale(ds.width / ow, ds.height / oh); epsg = ds.crs.to_epsg()
    return a, tr, epsg

def oku(it, yeniden=3):
    """(refl[6,h,w] float32 geçersiz=NaN, qa[h,w] uint16, tr (60 m Affine), epsg, meta). Ham dizi depoya/önbelleğe konmaz."""
    son = None
    for k in range(yeniden + 1):
        try:
            h0 = it["properties"]["proj:shape"][0]; w0 = it["properties"]["proj:shape"][1]; oh, ow = h0 // 2, w0 // 2
            refl = np.full((len(BANT), oh, ow), np.nan, np.float32); tr = epsg = None
            for i, b in enumerate(BANT):
                a, tr, epsg = _oku(it["assets"][b]["href"], oh, ow, Resampling.average, True)
                x = np.ma.filled(a.astype(np.float32), 0.0); refl[i] = np.where(x > 0, x * 2.75e-5 - 0.2, np.nan)
            qa, _, _ = _oku(it["assets"]["qa_pixel"]["href"], oh, ow, Resampling.nearest, False)
            return refl, np.asarray(qa).astype(np.uint16), tr, epsg, {"id": it["id"], "platform": it["properties"]["platform"], "tarih": it["properties"]["datetime"][:10], "bulut": it["properties"].get("eo:cloud_cover"), "epsg": epsg}
        except Exception as e:
            son = e; time.sleep(2 ** (k + 1))
    raise RuntimeError(f"okuma başarısız {it['id']}: {son}")

def ozellik_ortak(refl):
    """Ortak-bant 11 özellik (bölüm 28.2): B02 B03 B04 B08 B11 B12 (0,0005'e alttan kırpılmış), NDVI, FAI, NDWI, B04/B03, B03/B02. Girdi sırası: blue, green, red, nir08, swir16, swir22."""
    b02, b03, b04, b08, b11, b12 = np.clip(refl, 0.0005, None); e = 1e-6
    ndvi = (b08 - b04) / (b08 + b04 + e); fai = b08 - (b04 + (b11 - b04) * (842.0 - 665.0) / (1610.0 - 665.0)); ndwi = (b03 - b08) / (b03 + b08 + e)
    return np.stack([b02, b03, b04, b08, b11, b12, ndvi, fai, ndwi, b04 / (b03 + e), b03 / (b02 + e)])
OZ_AD = ["B02", "B03", "B04", "B08", "B11", "B12", "NDVI", "FAI", "NDWI", "B04/B03", "B03/B02"]

def gecerli_qa(refl, qa):
    """Bulut/gölge/kar/dolgu dışı ve altı bandın hepsi sonlu pikseller."""
    return ((qa & QA_KAPALI) == 0) & np.isfinite(refl).all(0)

def tile_eslesme(tr, shape, ulE, ulN, n):
    """Landsat 60 m piksellerini (aynı UTM bölgesi varsayımı) S2 döşemesinin 60 m ızgarasına en yakın piksele eşler.
    Dönüş: satır eşlemesi rt[h], sütun eşlemesi ct[w] (döşeme dışı -1). E = tr.c + tr.a*(col+0.5), N = tr.f + tr.e*(row+0.5)."""
    h, w = shape; E = tr.c + tr.a * (np.arange(w) + 0.5); N = tr.f + tr.e * (np.arange(h) + 0.5)
    ct = np.floor((E - ulE) / 60.0).astype(np.int64); rt = np.floor((ulN - N) / 60.0).astype(np.int64)
    ct[(ct < 0) | (ct >= n)] = -1; rt[(rt < 0) | (rt >= n)] = -1
    return rt, ct
