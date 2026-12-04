"""Tur 6: tarihsel Landsat 5/7 taraması (docs/RAPOR.md bölüm 28.4): yol 180/181 x satır 31/32, pencereler W1, C1, W2, C2, C3 (sabit sıra), 60 dakika zaman kutusu.
Her sahne için S2 döşemelerinin (35TNE/NF/PE/PF) kendi 100 km karesinde, 22 OISST hücresi için: statik su pikseli, geçerli piksel (qa_pixel temiz), işaretli piksel (θ, 0,80, 0,50), bulut/gölge pikseli.
Aynı tarihteki sahneler (satır 31+32) döşeme ızgarasında birleştirilir (tekilleştirme). Yalnız G6-L7 kapısı geçilmişse çalışır. DURUM: kapı GEÇİLMEDİ (docs/RAPOR.md bölüm 29), bu betik ÇALIŞTIRILMADI ve sınanmamıştır; önceden kayıtlı protokolün yürütme kodu olarak saklanır.
Çıktı: data/landsat_tarama_marmara.csv; sahne başına ara sonuç SINIF/ls_<id>.npz (scratchpad, depoya konmaz). Kullanım: python3 -I scripts/48_landsat_tarama.py"""
import os, sys, json, time, pickle, importlib.util, threading
import numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
def yukle(ad, dosya):
    sp = importlib.util.spec_from_file_location(ad, os.path.join(HERE, dosya)); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
lo = yukle("lo", "46_landsat_oku.py"); m33 = yukle("m33", "33_s2_tarama.py")
import s2oku
from common import VERI
SINIF = os.path.join(os.path.dirname(s2oku.ONBELLEK), "sinif"); TILES = m33.TILES; HUC = m33.HUC; M = len(HUC); N = s2oku.SAHIP
PENCERE = [("W1", "2007-10-01", "2008-01-31"), ("C1", "2009-10-01", "2010-01-31"), ("W2", "2008-10-01", "2008-11-30"), ("C2", "2010-10-01", "2011-01-31"), ("C3", "2006-10-01", "2007-01-31")]
YOLSAT = [(180, 31), (180, 32), (181, 31), (181, 32)]; ZAMAN_KUTUSU = 60 * 60; IS = 4
R = json.load(open(os.path.join(VERI, "landsat_capraz_dogrulama.json"))); THETA = R["theta"]
def sahne_listesi():
    out = []
    for pen, t0, t1 in PENCERE:
        L = []
        for yol, satir in YOLSAT:
            for f in lo.arama(yol, satir, t0, t1, 60.0):
                if f["properties"]["platform"] in ("landsat-5", "landsat-7"): L.append((pen, f))
        out += sorted(L, key=lambda x: (x[1]["properties"]["datetime"], x[1]["id"]))
    return out
if __name__ == "__main__":
    if not (R["kapi_L7_gecti"]): print("G6-L7 kapısı geçilmedi: tarama yapılmaz (bölüm 28.3)"); raise SystemExit
    c = s2oku.istemci(); model = pickle.load(open(os.path.join(SINIF, "model_ortak.pkl"), "rb")); T0 = time.time(); deadline = T0 + ZAMAN_KUTUSU
    liste = sahne_listesi(); print("sahne sayısı", len(liste), {p: sum(1 for x in liste if x[0] == p) for p, _, _ in PENCERE}, flush=True)
    D = {t: m33.doseme_hazirla(c, t) for t in TILES}; geo = {t: s2oku.tile_geo(c, t) for t in TILES}
    os.makedirs(SINIF, exist_ok=True); kilit = threading.Lock(); sayac = [0]
    def isle(x):
        pen, f = x; yol = os.path.join(SINIF, "ls_" + f["id"] + ".npz")
        if os.path.exists(yol): return (pen, f["id"], "onbellek")
        if time.time() > deadline: return (pen, f["id"], "zaman_asimi")
        try:
            it = lo.sahne_al(f["id"]); refl, qa, tr, epsg, mt = lo.oku(it)
        except Exception as e:
            return (pen, f["id"], "okuma_hatasi")
        h, w = qa.shape; gv = lo.gecerli_qa(refl, qa); var = np.isfinite(refl).any(0); kayit = {}
        for t in TILES:
            e, uE, uN = geo[t]
            if e != epsg: continue
            rt, ct = lo.tile_eslesme(tr, (h, w), uE, uN, N); Rr = np.nonzero(rt >= 0)[0]; Cc = np.nonzero(ct >= 0)[0]
            if len(Rr) == 0 or len(Cc) == 0: continue
            r0, r1, c0, c1 = Rr[0], Rr[-1] + 1, Cc[0], Cc[-1] + 1; rtt = rt[r0:r1][:, None]; ctt = ct[c0:c1][None, :]; flat = (rtt * N + ctt).astype(np.int64)
            g = D[t]; su = g["su"][rtt, ctt] & (g["key"][rtt, ctt] >= 0); gec = gv[r0:r1, c0:c1] & su; blt = su & var[r0:r1, c0:c1] & ~gv[r0:r1, c0:c1]
            rr, cc = np.nonzero(gec); p = np.zeros(0, np.float32)
            if len(rr): p = model.predict_proba(lo.ozellik_ortak(refl[:, r0:r1, c0:c1][:, rr, cc]).T)[:, 1]
            fl = flat[rr, cc]; kayit[t + "_gec"] = fl.astype(np.int32); kayit[t + "_th"] = fl[p >= THETA].astype(np.int32); kayit[t + "_80"] = fl[p >= 0.80].astype(np.int32); kayit[t + "_50"] = fl[p >= 0.50].astype(np.int32)
            kayit[t + "_bulut"] = flat[blt].astype(np.int32)
        np.savez(yol + ".tmp.npz", **kayit); os.replace(yol + ".tmp.npz", yol)
        with kilit:
            sayac[0] += 1
            if sayac[0] % 10 == 0: print(sayac[0], "/", len(liste), f"{time.time()-T0:.0f}s", flush=True)
        return (pen, f["id"], "tamam")
    with ThreadPoolExecutor(IS) as ex: sonuc = list(ex.map(isle, liste))
    dur = pd.DataFrame(sonuc, columns=["pencere", "sahne", "durum"]); print(dur.groupby(["pencere", "durum"]).size().to_string(), flush=True)
    # tarih x döşeme birleştirme ve hücre sayımı
    satir = []
    for (pen, f), (_, _, durum) in zip(liste, sonuc):
        if durum not in ("tamam", "onbellek"): continue
        satir.append((pen, f["properties"]["datetime"][:10], f["properties"]["platform"], f["id"]))
    S = pd.DataFrame(satir, columns=["pencere", "tarih", "platform", "sahne"]); rows = []
    for (pen, d), g in S.groupby(["pencere", "tarih"]):
        Z = [np.load(os.path.join(SINIF, "ls_" + s + ".npz")) for s in g.sahne]
        for t in TILES:
            def birles(ad): return np.unique(np.concatenate([z[t + ad] for z in Z if (t + ad) in z.files] + [np.zeros(0, np.int32)]))
            gec, th, a80, a50, blt = birles("_gec"), birles("_th"), birles("_80"), birles("_50"), birles("_bulut"); key = D[t]["key"].ravel()
            ng = np.bincount(key[gec], minlength=M); nt = np.bincount(key[th], minlength=M); n8 = np.bincount(key[a80], minlength=M); n5 = np.bincount(key[a50], minlength=M); nb = np.bincount(key[blt], minlength=M)
            for i in range(M):
                if D[t]["nsu"][i] > 0 and (ng[i] > 0 or nb[i] > 0): rows.append((t, pen, d, "+".join(sorted(set(g.platform))), "+".join(g.sahne), i, HUC[i][0], HUC[i][1], int(D[t]["nsu"][i]), int(ng[i]), int(nt[i]), int(n8[i]), int(n5[i]), int(nb[i])))
    kol = ["doseme", "pencere", "tarih", "platform", "sahne", "hucre_no", "enlem", "boylam", "n_su", "n_gecerli", "n_isaret_th", "n_isaret80", "n_isaret50", "n_bulut"]
    pd.DataFrame(rows, columns=kol).to_csv(os.path.join(VERI, "landsat_tarama_marmara.csv"), index=False)
    dur.to_csv(os.path.join(VERI, "landsat_tarama_durum.csv"), index=False); print("bitti", f"{time.time()-T0:.0f}s", flush=True)
