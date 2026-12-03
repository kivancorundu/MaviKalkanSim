"""Tur 5: Marmara Sentinel-2 taraması (2016-2025, Mart-Ekim; 4 döşeme) - kabul edilen sınıflandırıcıyla (docs/RAPOR.md bölüm 22, G1 geçti) hücre-gün sayımları.
Her sahne için, 22 OISST hücresinin her biri için: statik su pikseli (döşemenin kendi 100 km karesi), geçerli piksel, θ=0,95 (önceden kayıtlı) / 0,80 / 0,50 üstü işaretli piksel, SCL bulut pikseli.
Ham sahne depoya konmaz ve önbelleğe alınmaz. Çıktı: data/s2_tarama_marmara.csv (sahne x hücre satırları, devam edilebilir).
Kullanım: python3 -I scripts/33_s2_tarama.py [say]"""
import os, sys, json, time, pickle, threading
import numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2oku
from common import VERI
SU = os.environ.get("SU_MASKE", os.path.join(os.path.dirname(s2oku.ONBELLEK), "su_maske"))
SINIF = os.path.join(os.path.dirname(s2oku.ONBELLEK), "sinif")
TILES = ["35TNE", "35TNF", "35TPE", "35TPF"]; YILLAR = range(2016, 2026); BULUT = 60.0
TL = [a for a in sys.argv[1:] if a in TILES] or TILES
CIKTI = os.path.join(VERI, "s2_tarama_marmara_" + "_".join(TL) + ".csv")
def hucreler():
    o = pd.read_csv(os.path.join(VERI, "oisst_gunluk.csv")); m = o[o.bolge == "marmara"][["enlem", "boylam"]].drop_duplicates().sort_values(["enlem", "boylam"]); return [tuple(r) for r in m.values.tolist()]
HUC = hucreler(); ANAHTAR = {(round((la - 0.125) / 0.25), round((lo - 0.125) / 0.25)): i for i, (la, lo) in enumerate(HUC)}
def sahneler(c):
    out = []
    for t in TL:
        for y in YILLAR:
            s = c.search(collections=["sentinel-2-l2a"], query={"grid:code": {"eq": f"MGRS-{t}"}, "eo:cloud_cover": {"lte": BULUT}}, datetime=f"{y}-03-01/{y}-10-31", limit=100); en = {}
            for it in s.items():
                k = it.datetime.strftime("%Y-%m-%d")
                if k not in en or s2oku.surum_sirasi(it) > s2oku.surum_sirasi(en[k]): en[k] = it
            out += [(t, k, it) for k, it in sorted(en.items())]
    return out
def doseme_hazirla(c, t):
    epsg, uE, uN = s2oku.tile_geo(c, t); la, lo = s2oku.hucre_izgara(epsg, uE, uN); n = s2oku.SAHIP
    key = np.full((n, n), -1, np.int16); ki = np.round((la[:n, :n] - 0.125) / 0.25).astype(int); kj = np.round((lo[:n, :n] - 0.125) / 0.25).astype(int)
    for (a, b), i in ANAHTAR.items(): key[(ki == a) & (kj == b)] = i
    su = np.load(os.path.join(SU, t + ".npy"))[:n, :n]; nsu = np.bincount(key[su & (key >= 0)], minlength=len(HUC))
    return {"key": key, "su": su, "nsu": nsu}
if __name__ == "__main__":
    c = s2oku.istemci(); model = pickle.load(open(os.path.join(SINIF, "model.pkl"), "rb")); T0 = time.time()
    liste = sahneler(c); print("sahne sayısı", len(liste), {t: sum(1 for x in liste if x[0] == t) for t in TL}, flush=True)
    if "say" in sys.argv: raise SystemExit
    D = {t: doseme_hazirla(c, t) for t in TL}
    pd.DataFrame([[t, i, HUC[i][0], HUC[i][1], int(D[t]["nsu"][i])] for t in TL for i in range(len(HUC))], columns=["doseme", "hucre_no", "enlem", "boylam", "n_su"]).to_csv(os.path.join(VERI, "s2_doseme_hucre_su_" + "_".join(TL) + ".csv"), index=False)
    bitti = set()
    if os.path.exists(CIKTI): bitti = set(map(tuple, pd.read_csv(CIKTI, usecols=["doseme", "tarih"]).drop_duplicates().values.tolist()))
    liste = [x for x in liste if (x[0], x[1]) not in bitti]; print("kalan", len(liste), flush=True)
    kilit = threading.Lock(); sayac = [0]
    def isle(x):
        t, d, it = x; g = D[t]; n = s2oku.SAHIP; son = None
        try:
            refl, scl, meta = s2oku.oku(it, onbellek=False)
        except Exception as e:
            return [(t, d, it.id, "", False, -1, it.properties.get("eo:cloud_cover"), -1, 0, 0, 0, 0, 0, 0, "okuma_hatasi")]
        refl = refl[:, :n, :n]; scl = scl[:n, :n]; belirsiz = 500 <= meta["p1min"] < 800
        gv = g["su"] & ~np.isin(scl, s2oku_KAPALI) & np.isfinite(refl).all(0) & (g["key"] >= 0)
        bulut = g["su"] & np.isin(scl, s2oku_KAPALI) & (g["key"] >= 0)
        if belirsiz: gv = gv & False
        rr, cc = np.nonzero(gv); isr = np.zeros(len(rr), np.float32)
        if len(rr): isr = model.predict_proba(s2oku.ozellik(refl[:, rr, cc]).T)[:, 1]
        K = g["key"][rr, cc]; m = len(HUC); ng = np.bincount(K, minlength=m); n95 = np.bincount(K[isr >= 0.95], minlength=m); n80 = np.bincount(K[isr >= 0.80], minlength=m); n50 = np.bincount(K[isr >= 0.50], minlength=m); nb = np.bincount(g["key"][bulut], minlength=m)
        rows = [(t, d, it.id, meta["baseline"], meta["ofs_var"], i, it.properties.get("eo:cloud_cover"), int(g["nsu"][i]), int(ng[i]), int(n95[i]), int(n80[i]), int(n50[i]), int(nb[i]), 0, "belirsiz_ofset" if belirsiz else "") for i in range(m) if g["nsu"][i] > 0]
        return rows
    s2oku_KAPALI = (0, 1, 3, 8, 9, 10)
    kol = ["doseme", "tarih", "sahne", "baseline", "ofs_var", "hucre_no", "bulut_stac", "n_su", "n_gecerli", "n_isaret95", "n_isaret80", "n_isaret50", "n_bulut", "x", "not"]
    ilk = not os.path.exists(CIKTI)
    with ThreadPoolExecutor(3) as ex:
        for rows in ex.map(isle, liste):
            with kilit:
                pd.DataFrame(rows, columns=kol).to_csv(CIKTI, mode="a", header=ilk, index=False); ilk = False; sayac[0] += 1
                if sayac[0] % 25 == 0: print(sayac[0], "/", len(liste), f"{time.time()-T0:.0f}s", flush=True)
    print("bitti", f"{time.time()-T0:.0f}s", flush=True)
