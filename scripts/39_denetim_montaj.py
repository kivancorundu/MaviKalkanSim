"""Tur 5: türetilmiş POZİTİF hücre-günlerinin gözle denetimi için RGB (B04,B03,B02) kesit montajı; işaretli (p>=θ) pikseller kırmızı çerçeveyle.
Kullanım: python3 -I scripts/39_denetim_montaj.py <cikti.png> <doseme:tarih:hucre_no> [...]  (en çok 8 kesit)"""
import os, sys, pickle
import numpy as np, pandas as pd
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2oku
from common import VERI
SINIF = os.path.join(os.path.dirname(s2oku.ONBELLEK), "sinif"); SU = os.path.join(os.path.dirname(s2oku.ONBELLEK), "su_maske")
KAPALI = (0, 1, 3, 8, 9, 10)
def kes(c, model, tile, d, hno, th=0.95):
    ds = c.search(collections=["sentinel-2-l2a"], query={"grid:code": {"eq": f"MGRS-{tile}"}}, datetime=f"{d}/{d}T23:59:59Z", limit=20); its = sorted([it for it in ds.items() if it.datetime.strftime("%Y-%m-%d") == d], key=s2oku.surum_sirasi)
    refl, scl, meta = s2oku.oku(its[-1], onbellek=False); epsg, uE, uN = s2oku.tile_geo(c, tile); la, lo = s2oku.hucre_izgara(epsg, uE, uN)
    su = pd.read_csv(os.path.join(VERI, "s2_doseme_hucre_su_" + tile + ".csv")); r = su[su.hucre_no == hno].iloc[0]
    m = (np.abs(la - r.enlem) < 1e-4) & (np.abs(lo - r.boylam) < 1e-4); rr, cc = np.nonzero(m); r0, r1, c0, c1 = rr.min(), rr.max() + 1, cc.min(), cc.max() + 1
    gv = np.load(os.path.join(SU, tile + ".npy")) & ~np.isin(scl, KAPALI) & np.isfinite(refl).all(0)
    fl = np.zeros(gv.shape, bool); sub = gv[r0:r1, c0:c1] & m[r0:r1, c0:c1]; X = s2oku.ozellik(refl[:, r0:r1, c0:c1][:, sub]).T
    if len(X): fl[r0:r1, c0:c1][sub] = model.predict_proba(X)[:, 1] >= th
    rgb = np.clip(np.stack([refl[2], refl[1], refl[0]], -1)[r0:r1, c0:c1], 0, 0.12) / 0.12; rgb = (np.nan_to_num(rgb) ** 0.6 * 255).astype(np.uint8); f = fl[r0:r1, c0:c1]
    from scipy.ndimage import binary_dilation
    kenar = binary_dilation(f, iterations=1) & ~f; rgb[kenar] = [255, 0, 0]; im = Image.fromarray(rgb); sc = max(1, 330 // im.height); im = im.resize((im.width * sc, im.height * sc), Image.NEAREST)
    ImageDraw.Draw(im).text((4, 2), f"{tile} {d} h{hno} A={f.sum()*0.0036:.1f}km2 bulut%{scl[r0:r1,c0:c1].size and 100*np.isin(scl[r0:r1,c0:c1], (8,9,10)).mean():.0f}", fill=(255, 255, 0))
    return im
if __name__ == "__main__":
    c = s2oku.istemci(); model = pickle.load(open(os.path.join(SINIF, "model.pkl"), "rb")); ims = []
    for a in sys.argv[2:10]:
        t, d, h = a.split(":"); ims.append(kes(c, model, t, d, int(h)))
    W = max(i.width for i in ims); H = max(i.height for i in ims); cols = 2; rows = (len(ims) + 1) // 2
    M = Image.new("RGB", (W * cols, H * rows), (20, 20, 20))
    for k, im in enumerate(ims): M.paste(im, ((k % cols) * W, (k // cols) * H))
    M.save(sys.argv[1]); print(M.size)
