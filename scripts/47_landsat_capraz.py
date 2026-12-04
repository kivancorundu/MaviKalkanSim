"""Tur 6: ortak-bant (S2 -> Landsat) sınıflandırıcının eğitimi ve TEK SEFERLİK çapraz-sensör doğrulaması (docs/RAPOR.md bölüm 28.2-28.3'e göre).
Eğitim: Abacı el maskeleri, YALNIZ Landsat doğrulama tarihleriyle çakışmayan 5 S2 döşeme-tarihi; θ bırak-bir-sahne-dışarıda CV ile seçilir.
Doğrulama: Landsat 7 (2021-05-09, yol 180 satır 31+32) ve Landsat 8 (2021-05-17, yol 180 satır 31+32) sahneleri, S2 el maskesi etiketiyle (aynı gün).
Çıktı: data/landsat_capraz_dogrulama.json, SINIF/model_ortak.pkl (scratchpad). Kullanım: HAM4=<ham> python3 -I scripts/47_landsat_capraz.py"""
import os, sys, json, time, pickle, importlib.util
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
def yukle(ad, dosya):
    sp = importlib.util.spec_from_file_location(ad, os.path.join(HERE, dosya)); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
m32 = yukle("m32", "32_s2_siniflandirici.py"); lo = yukle("lo", "46_landsat_oku.py")
import s2oku
from common import VERI
SEED = 12345; THETA = np.round(np.arange(0.05, 0.951, 0.05), 2); IDX = [0, 1, 2, 5, 6, 7]       # s2oku.BANT_SIRA içinde B02 B03 B04 B08 B11 B12
EGITIM6 = [("35TPF", "2021-05-12"), ("35TPE", "2021-05-14"), ("35TPF", "2021-05-14"), ("35TPE", "2021-05-19"), ("35TPF", "2021-05-19")]
DOG = {"V-L7": {"sahneler": ["LE07_L2SP_180031_20210509_02_T1", "LE07_L2SP_180032_20210509_02_T1"], "tarih": "2021-05-09", "doseme": ["35TPE", "35TPF"]},
       "V-L8": {"sahneler": ["LC08_L2SP_180031_20210517_02_T1", "LC08_L2SP_180032_20210517_02_T1"], "tarih": "2021-05-17", "doseme": ["35TPE"]}}
SINIF = m32.SINIF
def model_yeni():
    return HistGradientBoostingClassifier(max_depth=3, max_iter=150, learning_rate=0.1, l2_regularization=1.0, class_weight="balanced", random_state=SEED)
def veri_ortak(tile, d):
    refl, scl, iid = m32.sahne(tile, d); gv = m32.gecerli(refl, scl, tile); fr = m32.el_orani(tile, d); g = gv.ravel()
    X = lo.ozellik_ortak(refl[IDX]).reshape(11, -1).T[g]; y = (fr >= 0.5).ravel()[g].astype(int); amb = ((fr > 0) & (fr < 0.5)).ravel()[g]
    return {"X": X.astype(np.float32), "y": y, "amb": amb, "id": iid, "tile": tile, "d": d}
def trn(vs, rng):
    X = np.concatenate([v["X"][v["y"] == 1] for v in vs]); Xn = np.concatenate([v["X"][(v["y"] == 0) & ~v["amb"]] for v in vs])
    if len(Xn) > 200000: Xn = Xn[rng.choice(len(Xn), 200000, replace=False)]
    return np.concatenate([X, Xn]), np.r_[np.ones(len(X)), np.zeros(len(Xn))]
def egit_sec(V):
    rng = np.random.default_rng(SEED); P = []; Y = []
    for i, v in enumerate(V):
        Xt, yt = trn([w for j, w in enumerate(V) if j != i], rng); m = model_yeni().fit(Xt, yt); P.append(m.predict_proba(v["X"])[:, 1]); Y.append(v["y"])
    P = np.concatenate(P); Y = np.concatenate(Y); tab = {float(th): m32.f1_ol(Y, P, th) for th in THETA}; th = max(tab, key=lambda t: (tab[t]["f1"], -abs(t - 0.5)))
    Xt, yt = trn(V, rng); return th, tab[th], model_yeni().fit(Xt, yt)
def landsat_puanla(model, th, adlar, tarih, dosemeler, c):
    """Landsat sahnelerini S2 el maskesiyle piksel düzeyinde puanla. Dönüş: birim bazında (tp, fp, fn) blok tablosu ve toplamlar."""
    geo = {t: s2oku.tile_geo(c, t) for t in dosemeler}; su = {t: np.load(os.path.join(m32.SU, t + ".npy")) for t in dosemeler}; fr = {t: m32.el_orani(t, tarih) for t in dosemeler}
    seen = {t: np.zeros((1830, 1830), bool) for t in dosemeler}; B = []; poz_tum = 0; poz_gec = 0; n_puan = 0; meta = []
    for sid in adlar:
        it = lo.sahne_al(sid); t0 = time.time(); refl, qa, tr, epsg, mt = lo.oku(it); h, w = qa.shape; gv = lo.gecerli_qa(refl, qa); done = np.zeros((h, w), bool); yeni_seen = {}
        mt["okuma_sn"] = round(time.time() - t0, 1); mt["gecerli_qa_orani"] = float(gv.mean()); meta.append(mt)
        for t in dosemeler:
            e, uE, uN = geo[t]
            if e != epsg: mt["crs_uyumsuz_" + t] = True; continue
            rt, ct = lo.tile_eslesme(tr, (h, w), uE, uN, 1830); R = np.nonzero(rt >= 0)[0]; C = np.nonzero(ct >= 0)[0]
            if len(R) == 0 or len(C) == 0: continue
            r0, r1, c0, c1 = R[0], R[-1] + 1, C[0], C[-1] + 1; rtt = rt[r0:r1][:, None]; ctt = ct[c0:c1][None, :]
            sup = su[t][rtt, ctt]; lab = (fr[t][rtt, ctt] >= 0.5); atla = seen[t][rtt, ctt] | done[r0:r1, c0:c1]
            var = np.isfinite(refl[:, r0:r1, c0:c1]).any(0)               # Landsat pikseli var (şerit/dolgu dışı)
            tum_poz = lab & sup & var & ~atla; gecerli = gv[r0:r1, c0:c1] & sup & ~atla
            poz_tum += int(tum_poz.sum()); poz_gec += int((tum_poz & gecerli).sum())
            rr, cc = np.nonzero(gecerli)
            if len(rr):
                p = model.predict_proba(lo.ozellik_ortak(refl[:, r0:r1, c0:c1][:, rr, cc]).T)[:, 1]; yp = p >= th; y = lab[rr, cc]
                bid = (rr + r0) // 100 * 100000 + (cc + c0) // 100 + adlar.index(sid) * 10 ** 9
                for b in np.unique(bid):
                    k = bid == b; B.append((b, int((yp & y & k).sum()), int((yp & ~y & k).sum()), int((~yp & y & k).sum())))
                n_puan += len(rr)
            done[r0:r1, c0:c1] |= gecerli; yeni_seen[t] = (rtt, ctt, gecerli)
        for t, (rtt, ctt, g) in yeni_seen.items():
            rr, cc = np.nonzero(g); seen[t][rtt[rr, 0], ctt[0, cc]] = True
    return B, poz_tum, poz_gec, n_puan, meta
def ozet(B, poz_tum, poz_gec, n_puan, meta):
    a = np.array([[x[1], x[2], x[3]] for x in B], float) if B else np.zeros((0, 3)); tp, fp, fn = a.sum(0) if len(a) else (0, 0, 0)
    pr = tp / max(tp + fp, 1); rc = tp / max(tp + fn, 1); f1 = 2 * tp / max(2 * tp + fp + fn, 1); iou = tp / max(tp + fp + fn, 1)
    rng = np.random.default_rng(SEED); r = []
    for _ in range(1000):
        s = a[rng.integers(0, len(a), len(a))].sum(0) if len(a) else np.zeros(3); r.append([2 * s[0] / max(2 * s[0] + s[1] + s[2], 1), s[0] / max(s[0] + s[1], 1), s[0] / max(s[0] + s[2], 1)])
    r = np.array(r) if r else np.zeros((1, 3))
    return {"puanlanan_piksel": int(n_puan), "tp": int(tp), "fp": int(fp), "fn": int(fn), "kesinlik": float(pr), "duyarlilik": float(rc), "f1": float(f1), "iou": float(iou),
            "f1_ci95": [float(np.percentile(r[:, 0], 2.5)), float(np.percentile(r[:, 0], 97.5))], "kesinlik_ci95": [float(np.percentile(r[:, 1], 2.5)), float(np.percentile(r[:, 1], 97.5))], "duyarlilik_ci95": [float(np.percentile(r[:, 2], 2.5)), float(np.percentile(r[:, 2], 97.5))],
            "el_maskesi_pozitif_piksel": int(poz_tum), "gecerli_pozitif_piksel": int(poz_gec), "disarida_kalan_pozitif_payi": float(1 - poz_gec / max(poz_tum, 1)), "sahneler": meta}
if __name__ == "__main__":
    t0 = time.time(); R = {"onkayit": "docs/RAPOR.md bölüm 28", "ozellikler": lo.OZ_AD, "egitim_doseme_tarih": EGITIM6}
    V = [veri_ortak(t, d) for t, d in EGITIM6]; R["egitim_satirlari"] = [{"doseme": v["tile"], "tarih": v["d"], "sahne": v["id"], "gecerli_piksel": int(len(v["y"])), "pozitif": int(v["y"].sum())} for v in V]
    print("eğitim", [(v["tile"], v["d"], int(v["y"].sum()), len(v["y"])) for v in V], f"{time.time()-t0:.0f}s", flush=True)
    th, cv, model = egit_sec(V); R["theta"] = th; R["cv_bir_sahne_disarida"] = cv; print("theta", th, "CV F1", round(cv["f1"], 3), f"{time.time()-t0:.0f}s", flush=True)
    pickle.dump(model, open(os.path.join(SINIF, "model_ortak.pkl"), "wb")); c = m32.c; R["dogrulama"] = {}
    for ad, d in DOG.items():
        B, pt, pg, n, meta = landsat_puanla(model, th, d["sahneler"], d["tarih"], d["doseme"], c); o = ozet(B, pt, pg, n, meta); R["dogrulama"][ad] = o
        o["kapi"] = {"f1_>=0.60": bool(o["f1"] >= 0.60), "disarida_<=0.30": bool(o["disarida_kalan_pozitif_payi"] <= 0.30)}; o["kapi"]["gecti"] = all(o["kapi"].values())
        print(ad, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in o.items() if k not in ("sahneler", "kapi", "f1_ci95", "kesinlik_ci95", "duyarlilik_ci95")}, "kapi", o["kapi"], f"{time.time()-t0:.0f}s", flush=True)
    R["kapi_L7_gecti"] = R["dogrulama"]["V-L7"]["kapi"]["gecti"]; R["kapi_L8_gecti"] = R["dogrulama"]["V-L8"]["kapi"]["gecti"]
    json.dump(R, open(os.path.join(VERI, "landsat_capraz_dogrulama.json"), "w"), ensure_ascii=False, indent=1); print("bitti", f"{time.time()-t0:.0f}s", flush=True)
