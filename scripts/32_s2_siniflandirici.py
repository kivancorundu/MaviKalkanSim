"""Tur 5: Sentinel-2 müsilaj sınıflandırıcısının eğitimi, seçimi ve TEK SEFERLİK doğrulaması (docs/RAPOR.md bölüm 22'deki önceden kayda göre).
Eğitim: Abacı vd. el maskeleri (Marmara, 4 eğitim döşeme-tarihi). Doğrulama: 4 Marmara döşeme-tarihi (14 ve 19 Mayıs 2021) ve Adriyatik 2024 yamaları (5 doğrulama tarihi).
Çıktı: data/s2_siniflandirici.json (seçim tablosu, doğrulama, kabul kararı), SINIF/model.pkl (scratchpad).
Kullanım: HAM4=<ham> python3 -I scripts/32_s2_siniflandirici.py"""
import os, sys, json, glob, pickle, time
import numpy as np, pandas as pd
from PIL import Image
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2oku
from common import VERI
Image.MAX_IMAGE_PIXELS = None
HAM4 = os.environ.get("HAM4", "/tmp/claude-0/-home-user-MaviKalkanSim/b29f5572-d255-58b5-856d-61099332c843/scratchpad/veri_ham4")
SU = os.environ.get("SU_MASKE", os.path.join(os.path.dirname(s2oku.ONBELLEK), "su_maske"))
SINIF = os.path.join(os.path.dirname(s2oku.ONBELLEK), "sinif"); os.makedirs(SINIF, exist_ok=True)
SEED = 12345; THETA = np.round(np.arange(0.05, 0.951, 0.05), 2); TAU = [0.005, 0.01, 0.02, 0.05, 0.10, 0.20, 0.30]
EGITIM = [("35TPE", "2021-05-09"), ("35TPF", "2021-05-09"), ("35TPF", "2021-05-12"), ("35TPE", "2021-05-17")]
DOGRULAMA = [("35TPE", "2021-05-14"), ("35TPF", "2021-05-14"), ("35TPE", "2021-05-19"), ("35TPF", "2021-05-19")]
KAPALI = (0, 1, 3, 8, 9, 10)
c = s2oku.istemci(); BUL = {}
def sahne(tile, d):
    """(refl, scl, item_id)"""
    k = (tile, d)
    if k not in BUL:
        ds = c.search(collections=["sentinel-2-l2a"], query={"grid:code": {"eq": f"MGRS-{tile}"}}, datetime=f"{d}/{d}T23:59:59Z", limit=20)
        its = [it for it in ds.items() if it.datetime.strftime("%Y-%m-%d") == d]; its.sort(key=s2oku.surum_sirasi); BUL[k] = its[-1]
    r, s, m = s2oku.oku(BUL[k]); return r, s, m["id"]
def gecerli(refl, scl, tile):
    su = np.load(os.path.join(SU, tile + ".npy")); return su & ~np.isin(scl, KAPALI) & np.isfinite(refl).all(0)
def el_orani(tile, d):
    f = glob.glob(os.path.join(HAM4, "gh_MucilageDetection_spie22", "labels", f"*{d.replace('-', '')}T*_T{tile}_*.png"))[0]
    m = np.array(Image.open(f).convert("L")) > 0; return m.reshape(1830, 6, 1830, 6).mean((1, 3))
def veri(tile, d):
    refl, scl, iid = sahne(tile, d); gv = gecerli(refl, scl, tile); fr = el_orani(tile, d)
    X = s2oku.ozellik(refl).reshape(13, -1).T[gv.ravel()]; y = (fr >= 0.5).ravel()[gv.ravel()].astype(int); amb = ((fr > 0) & (fr < 0.5)).ravel()[gv.ravel()]
    idx = np.nonzero(gv.ravel())[0]; return {"X": X.astype(np.float32), "y": y, "amb": amb, "idx": idx, "gv": gv, "fr": fr, "id": iid, "tile": tile, "d": d}
def f1_ol(y, p, th):
    yp = p >= th; tp = int((yp & (y == 1)).sum()); fp = int((yp & (y == 0)).sum()); fn = int((~yp & (y == 1)).sum())
    pr = tp / max(tp + fp, 1); rc = tp / max(tp + fn, 1); f1 = 2 * tp / max(2 * tp + fp + fn, 1); return dict(tp=tp, fp=fp, fn=fn, kesinlik=pr, duyarlilik=rc, f1=f1, iou=tp / max(tp + fp + fn, 1))
def aday_model(ad):
    if ad == "M2": return HistGradientBoostingClassifier(max_depth=3, max_iter=150, learning_rate=0.1, l2_regularization=1.0, class_weight="balanced", random_state=SEED)
    return make_pipeline(StandardScaler(), LogisticRegression(C=float(ad[4:]), class_weight="balanced", max_iter=5000))
ADAYLAR = ["M1_C0.01", "M1_C0.1", "M1_C1", "M1_C10", "M2"]
def egit_sec(V):
    """Her aday için bırak-bir-döşeme-tarih-dışarıda; negatifler en çok 200 000 (tohum 12345)."""
    rng = np.random.default_rng(SEED); out = {}
    def trn(vs):
        X = np.concatenate([v["X"][(v["y"] == 1)] for v in vs]); Xn = np.concatenate([v["X"][(v["y"] == 0) & ~v["amb"]] for v in vs])
        if len(Xn) > 200000: Xn = Xn[rng.choice(len(Xn), 200000, replace=False)]
        return np.concatenate([X, Xn]), np.r_[np.ones(len(X)), np.zeros(len(Xn))]
    for ad in ADAYLAR:
        P = []; Y = []
        for i, v in enumerate(V):
            Xt, yt = trn([w for j, w in enumerate(V) if j != i]); m = aday_model(ad).fit(Xt, yt); P.append(m.predict_proba(v["X"])[:, 1]); Y.append(v["y"])
        P = np.concatenate(P); Y = np.concatenate(Y); tab = {float(th): f1_ol(Y, P, th) for th in THETA}; th_en = max(tab, key=lambda t: (tab[t]["f1"], -abs(t - 0.5)))
        out[ad] = {"theta": th_en, "cv": tab[th_en], "f1_tablo": {str(k): v["f1"] for k, v in tab.items()}}
        print(f"CV {ad:9s} theta {th_en:.2f} F1 {tab[th_en]['f1']:.3f} kes {tab[th_en]['kesinlik']:.3f} duy {tab[th_en]['duyarlilik']:.3f} IoU {tab[th_en]['iou']:.3f}", flush=True)
    sec = max(out, key=lambda a: (out[a]["cv"]["f1"], -ADAYLAR.index(a)))
    Xt, yt = trn(V); m = aday_model(sec).fit(Xt, yt); return sec, out, m
def blok_boot(bl, tp, fp, fn, n=1000):
    rng = np.random.default_rng(SEED); u = np.unique(bl); a = np.array([[tp[bl == b].sum(), fp[bl == b].sum(), fn[bl == b].sum()] for b in u]); r = []
    for _ in range(n):
        s = a[rng.integers(0, len(u), len(u))].sum(0); r.append([2 * s[0] / max(2 * s[0] + s[1] + s[2], 1), s[0] / max(s[0] + s[1], 1), s[0] / max(s[0] + s[2], 1), s[0] / max(s[0] + s[1] + s[2], 1)])
    r = np.array(r); return {k: [float(np.percentile(r[:, i], 2.5)), float(np.percentile(r[:, i], 97.5))] for i, k in enumerate(["f1", "kesinlik", "duyarlilik", "iou"])}
def tam_tahmin(m, v):
    p = np.zeros(v["gv"].size, np.float32); p[v["idx"]] = m.predict_proba(v["X"])[:, 1]; return p.reshape(v["gv"].shape)

if __name__ == "__main__":
    t0 = time.time(); R = {"onkayit": "docs/RAPOR.md bölüm 22", "ozellikler": s2oku.OZ_AD}
    Ve = [veri(t, d) for t, d in EGITIM]; print("eğitim", [(v["tile"], v["d"], int(v["y"].sum()), len(v["y"])) for v in Ve], f"{time.time()-t0:.0f}s", flush=True)
    R["egitim_satirlari"] = [{"doseme": v["tile"], "tarih": v["d"], "sahne": v["id"], "gecerli_piksel": int(len(v["y"])), "pozitif": int(v["y"].sum()), "belirsiz_atilan": int(v["amb"].sum())} for v in Ve]
    sec, cv, model = egit_sec(Ve); th = cv[sec]["theta"]; R["secim"] = {"aday_cv": cv, "secilen": sec, "theta": th}; print("SEÇİLEN", sec, "theta", th, f"{time.time()-t0:.0f}s", flush=True)
    pickle.dump(model, open(os.path.join(SINIF, "model.pkl"), "wb"))
    # --- V1 Marmara doğrulama (tek seferlik)
    Vv = [veri(t, d) for t, d in DOGRULAMA]; Y = np.concatenate([v["y"] for v in Vv]); P = np.concatenate([model.predict_proba(v["X"])[:, 1] for v in Vv]); o = f1_ol(Y, P, th)
    bl = np.concatenate([np.array([hash((v["tile"], v["d"])) % 1000003 * 10000 + (i // 1830 // 100) * 100 + (i % 1830) // 100 for i in v["idx"]]) for v in Vv])
    yp = P >= th; ci = blok_boot(bl, ((yp) & (Y == 1)).astype(int), ((yp) & (Y == 0)).astype(int), ((~yp) & (Y == 1)).astype(int))
    pozis = sum(int((np.isfinite(v["fr"]) & (v["fr"] >= 0.5)).sum()) for v in Vv); poz_gecerli = int(Y.sum())
    R["V1_marmara"] = dict(o, ci95=ci, n_piksel=int(len(Y)), pozitif=poz_gecerli, el_pozitif_toplam=pozis, el_pozitif_maske_disi_pay=1 - poz_gecerli / pozis, auc=float(roc_auc_score(Y, P)), tarih_doseme=[f"{v['tile']} {v['d']}" for v in Vv])
    R["V1_marmara"]["doseme_tarih_bazli"] = {f"{v['tile']} {v['d']}": f1_ol(v["y"], model.predict_proba(v["X"])[:, 1], th) for v in Vv}
    print("V1", {k: (round(x, 3) if isinstance(x, float) else x) for k, x in o.items()}, "CI", {k: np.round(v, 3).tolist() for k, v in ci.items()}, f"{time.time()-t0:.0f}s", flush=True)
    # --- V2 Adriyatik (yama düzeyi)
    f = pd.read_csv(os.path.join(HAM4, "gh_germanasergi_mucilage-detection/csv/patches_final.csv")); v2 = pd.read_csv(os.path.join(HAM4, "gh_germanasergi_mucilage-detection/csv/patches_valid.csv"))
    m_ = f.merge(v2, on=["zarr_path", "x", "y"], suffixes=("_f", "_v")); m_["tarih"] = pd.to_datetime(m_.zarr_path.str.extract(r"_(\d{8})T")[0]).dt.strftime("%Y-%m-%d"); m_["tile"] = m_.zarr_path.str.extract(r"_T(\d\d[A-Z]{3})_")[0]
    m_ = m_[((m_.label_f == 0) & (m_.label_v == "clean_water")) | ((m_.label_f == 1) & (m_.label_v == "mucilage"))].copy(); m_["et"] = m_.label_f.astype(int)
    dates = sorted(m_.tarih.unique()); dog_t = [d for i, d in enumerate(dates) if i % 3 == 2]; R["V2_dogrulama_tarihleri"] = dog_t; rows = []
    for (tile, d), g in m_.groupby(["tile", "tarih"]):
        refl, scl, iid = sahne(tile, d); gv = gecerli(refl, scl, tile); X = s2oku.ozellik(refl).reshape(13, -1).T[gv.ravel()]
        p = np.zeros(gv.size, np.float32); p[np.nonzero(gv.ravel())[0]] = model.predict_proba(X)[:, 1]; fl = (p.reshape(gv.shape) >= th) & gv
        for px, py, et in zip(g["x"].values, g["y"].values, g["et"].values):
            r0, r1, c0, c1 = py // 6, (py + 255) // 6, px // 6, (px + 255) // 6; w = gv[r0:r1 + 1, c0:c1 + 1]
            rows.append(dict(tile=tile, tarih=d, et=int(et), gecerli_oran=float(w.mean()), skor=float(fl[r0:r1 + 1, c0:c1 + 1].sum() / max(int(w.sum()), 1))))
    E = pd.DataFrame(rows); E["dog"] = E.tarih.isin(dog_t); Eg = E[E.gecerli_oran >= 0.5]
    R["V2_yama_sayilari"] = {"toplam": int(len(E)), "gecerli_oran_yeterli": int(len(Eg)), "dogrulama": int(Eg.dog.sum()), "egitim": int((~Eg.dog).sum())}
    def yama_f1(D, tau):
        yp = D.skor >= tau; y = D.et == 1; tp = int((yp & y).sum()); fp = int((yp & ~y).sum()); fn = int((~yp & y).sum()); tn = int((~yp & ~y).sum())
        return dict(tp=tp, fp=fp, fn=fn, tn=tn, kesinlik=tp / max(tp + fp, 1), duyarlilik=tp / max(tp + fn, 1), ozgullugu=tn / max(tn + fp, 1), f1=2 * tp / max(2 * tp + fp + fn, 1))
    tab = {tau: yama_f1(Eg[~Eg.dog], tau) for tau in TAU}; tau_en = max(tab, key=lambda t: (tab[t]["f1"], t)); R["V2_tau_yama_egitim_tablosu"] = {str(k): v["f1"] for k, v in tab.items()}; R["V2_tau_yama"] = tau_en
    D = Eg[Eg.dog]; o2 = yama_f1(D, tau_en); o2["auc_skor"] = float(roc_auc_score(D.et, D.skor)) if D.et.nunique() > 1 else None
    rng = np.random.default_rng(SEED); keys = D.groupby(["tile", "tarih"]).ngroups; grp = [g for _, g in D.groupby(["tile", "tarih"])]; bb = []
    for _ in range(1000):
        S = pd.concat([grp[i] for i in rng.integers(0, len(grp), len(grp))]); r = yama_f1(S, tau_en); bb.append([r["f1"], r["kesinlik"], r["duyarlilik"], r["ozgullugu"]])
    bb = np.array(bb); o2["ci95"] = {k: [float(np.percentile(bb[:, i], 2.5)), float(np.percentile(bb[:, i], 97.5))] for i, k in enumerate(["f1", "kesinlik", "duyarlilik", "ozgullugu"])}
    o2["yama_pozitif"] = int((D.et == 1).sum()); o2["yama_negatif"] = int((D.et == 0).sum()); o2["tarih_doseme_birimi"] = int(keys)
    o2_egit = yama_f1(Eg[~Eg.dog], tau_en); R["V2_adriyatik"] = o2; R["V2_adriyatik_egitim_tarihleri"] = o2_egit
    print("V2 tau", tau_en, {k: (round(x, 3) if isinstance(x, float) else x) for k, x in o2.items() if k != "ci95"}, "CI", {k: np.round(v, 3).tolist() for k, v in o2["ci95"].items()}, f"{time.time()-t0:.0f}s", flush=True)
    # --- V3 (bilgi): hücre-gün düzeyi, el maskesi ile (8 sahne)
    el = pd.read_csv(os.path.join(VERI, "el_maskesi_hucre_gunluk.csv")); satir = []
    for tile, d in EGITIM + DOGRULAMA:
        refl, scl, iid = sahne(tile, d); gv = gecerli(refl, scl, tile); X = s2oku.ozellik(refl).reshape(13, -1).T[gv.ravel()]
        p = np.zeros(gv.size, np.float32); p[np.nonzero(gv.ravel())[0]] = model.predict_proba(X)[:, 1]; fl = (p.reshape(gv.shape) >= th) & gv
        epsg, uE, uN = s2oku.tile_geo(c, tile); la, lo = s2oku.hucre_izgara(epsg, uE, uN); sa = np.zeros(gv.shape, bool); sa[:s2oku.SAHIP, :s2oku.SAHIP] = True
        g = el[(el.tarih == d) & el.dosemeler.str.contains(tile[2:])]
        for r in g.itertuples():
            m = sa & (np.abs(la - r.enlem) < 1e-4) & (np.abs(lo - r.boylam) < 1e-4); su = np.load(os.path.join(SU, tile + ".npy"))
            satir.append(dict(tarih=d, doseme=tile, enlem=r.enlem, boylam=r.boylam, el_km2=r.el_km2, sinif_km2=float((fl & m).sum() * 0.0036), kapsama=float((gv & m).sum() / max((su & m).sum(), 1)), dogrulama=(tile, d) in DOGRULAMA))
    V3 = pd.DataFrame(satir); V3 = V3[V3.kapsama > 0]; R["V3_hucre_gun_el"] = V3.to_dict(orient="records")
    if len(V3) > 4:
        a = (V3.el_km2 >= 0.5).astype(int); b = (V3.sinif_km2 >= 0.5).astype(int); R["V3_ozet"] = {"n": int(len(V3)), "uyum": float((a == b).mean()), "el_poz": int(a.sum()), "sinif_poz": int(b.sum()), "ikisi_poz": int(((a == 1) & (b == 1)).sum()), "toplam_km2_el": float(V3.el_km2.sum()), "toplam_km2_sinif": float(V3.sinif_km2.sum())}
        from scipy.stats import spearmanr; R["V3_ozet"]["spearman"] = float(spearmanr(V3.el_km2, V3.sinif_km2).statistic)
        print("V3", R["V3_ozet"], flush=True)
    # --- kabul kararı (bölüm 22)
    g1 = R["V1_marmara"]["f1"] >= 0.60; g4 = bool(g1 and o2["f1"] >= 0.60 and o2["ozgullugu"] >= 0.90)
    R["karar"] = {"G1_marmara_kabul": bool(g1), "G4_adriyatik_kabul": g4, "V1_f1": R["V1_marmara"]["f1"], "V2_f1": o2["f1"], "V2_ozgullugu": o2["ozgullugu"]}
    print("KARAR", R["karar"], flush=True)
    R["model"] = {"secilen": sec, "theta": th, "tau_yama": tau_en}
    if sec.startswith("M1"):
        sc, lr = model.steps[0][1], model.steps[1][1]; R["model"]["lr"] = {"mu": sc.mean_.tolist(), "sd": sc.scale_.tolist(), "coef": lr.coef_[0].tolist(), "b": float(lr.intercept_[0]), "C": lr.C}
    json.dump(R, open(os.path.join(VERI, "s2_siniflandirici.json"), "w"), ensure_ascii=False, indent=1)
    print("bitti", round(time.time() - t0), "sn", flush=True)
