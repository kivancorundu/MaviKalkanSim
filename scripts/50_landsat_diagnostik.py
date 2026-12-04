"""Tur 6 POST-HOC tanı (önceden kayıtlı DEĞİL; hüküm vermez, kapı sonucunu, θ'yı, sınıflandırıcıyı ya da kuralı değiştirmez): çapraz-sensör F1 düşüşünün nedeni.
(1) Aynı ortak-bant sınıflandırıcı, aynı gün S2 sahnelerinde (9 ve 17 Mayıs 2021; bu sahneler bu sınıflandırıcının eğitiminde YOK) ne F1/AUC verir;
(2) aynı Landsat piksel kümesinde eşikten bağımsız AUC ve (yalnız bilgi için) eşik taraması. Girdi: data/landsat_capraz_dogrulama.json. Çıktı: data/landsat_capraz_diagnostik.json."""
import os, sys, json, time, pickle, importlib.util
import numpy as np
from sklearn.metrics import roc_auc_score
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
def yukle(ad, dosya):
    sp = importlib.util.spec_from_file_location(ad, os.path.join(HERE, dosya)); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
m47 = yukle("m47", "47_landsat_capraz.py"); m32 = m47.m32; lo = m47.lo
import s2oku
from common import VERI
THETA = m47.THETA; GRID = m47.THETA
def tarama(y, p, th0):
    out = {"n": int(len(y)), "pozitif": int(y.sum()), "auc": float(roc_auc_score(y, p)) if 0 < y.sum() < len(y) else None}
    f = lambda th: (lambda yp: 2 * int((yp & (y == 1)).sum()) / max(2 * int((yp & (y == 1)).sum()) + int((yp & (y == 0)).sum()) + int((~yp & (y == 1)).sum()), 1))(p >= th)
    out["f1_kayitli_theta"] = f(th0); out["f1_esik_taramasi"] = {str(float(t)): float(f(t)) for t in GRID}
    out["f1_en_iyi_esik_post_hoc"] = float(max(out["f1_esik_taramasi"].values())); return out
def landsat_skorlar(model, adlar, tarih, dosemeler, c):
    geo = {t: s2oku.tile_geo(c, t) for t in dosemeler}; su = {t: np.load(os.path.join(m32.SU, t + ".npy")) for t in dosemeler}; fr = {t: m32.el_orani(t, tarih) for t in dosemeler}
    seen = {t: np.zeros((1830, 1830), bool) for t in dosemeler}; P = []; Y = []
    for sid in adlar:
        it = lo.sahne_al(sid); refl, qa, tr, epsg, mt = lo.oku(it); h, w = qa.shape; gv = lo.gecerli_qa(refl, qa); done = np.zeros((h, w), bool); yeni = {}
        for t in dosemeler:
            e, uE, uN = geo[t]
            if e != epsg: continue
            rt, ct = lo.tile_eslesme(tr, (h, w), uE, uN, 1830); R = np.nonzero(rt >= 0)[0]; C = np.nonzero(ct >= 0)[0]
            if len(R) == 0 or len(C) == 0: continue
            r0, r1, c0, c1 = R[0], R[-1] + 1, C[0], C[-1] + 1; rtt = rt[r0:r1][:, None]; ctt = ct[c0:c1][None, :]
            sup = su[t][rtt, ctt]; lab = (fr[t][rtt, ctt] >= 0.5); atla = seen[t][rtt, ctt] | done[r0:r1, c0:c1]; gecerli = gv[r0:r1, c0:c1] & sup & ~atla; rr, cc = np.nonzero(gecerli)
            if len(rr): P.append(model.predict_proba(lo.ozellik_ortak(refl[:, r0:r1, c0:c1][:, rr, cc]).T)[:, 1]); Y.append(lab[rr, cc].astype(int))
            done[r0:r1, c0:c1] |= gecerli; yeni[t] = (rtt, ctt, gecerli)
        for t, (rtt, ctt, g) in yeni.items():
            rr, cc = np.nonzero(g); seen[t][rtt[rr, 0], ctt[0, cc]] = True
    return np.concatenate(Y), np.concatenate(P)
if __name__ == "__main__":
    t0 = time.time(); R = json.load(open(os.path.join(VERI, "landsat_capraz_dogrulama.json"))); th = R["theta"]; model = pickle.load(open(os.path.join(m32.SINIF, "model_ortak.pkl"), "rb")); c = m32.c
    O = {"not": "POST-HOC, önceden kayıtlı değil; hüküm vermez (docs/RAPOR.md bölüm 29)", "theta_kayitli": th, "s2_ayni_gun": {}, "landsat": {}}
    for ad, grup in (("S2 9 Mayıs (T35TPE+T35TPF)", [("35TPE", "2021-05-09"), ("35TPF", "2021-05-09")]), ("S2 17 Mayıs (T35TPE)", [("35TPE", "2021-05-17")])):
        vs = [m47.veri_ortak(t, d) for t, d in grup]; y = np.concatenate([v["y"] for v in vs]); X = np.concatenate([v["X"] for v in vs]); p = model.predict_proba(X)[:, 1]; O["s2_ayni_gun"][ad] = tarama(y, p, th); print(ad, {k: v for k, v in O["s2_ayni_gun"][ad].items() if k != "f1_esik_taramasi"}, flush=True)
    for ad, d in m47.DOG.items():
        y, p = landsat_skorlar(model, d["sahneler"], d["tarih"], d["doseme"], c); O["landsat"][ad] = tarama(y, p, th)
        O["landsat"][ad]["p_ort_pozitif"] = float(p[y == 1].mean()); O["landsat"][ad]["p_ort_negatif"] = float(p[y == 0].mean()); print(ad, {k: v for k, v in O["landsat"][ad].items() if k != "f1_esik_taramasi"}, f"{time.time()-t0:.0f}s", flush=True)
    json.dump(O, open(os.path.join(VERI, "landsat_capraz_diagnostik.json"), "w"), ensure_ascii=False, indent=1); print("bitti", f"{time.time()-t0:.0f}s", flush=True)
