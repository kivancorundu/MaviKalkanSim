"""Tur 5 C+D+E+F: çok yıllı negatiflerle Marmara 2021 tespiti, proxy ön-eğitim, model aileleri, kural taban çizgileri, literatür-ay kontrolü.
Önceden kayıt: docs/RAPOR.md bölüm 24 (bu betik önceden kayıttan SONRA çalıştırılır; aday listesi, kural ve eşikler model skorlarına bakılarak değiştirilmedi).
Ana ölçüt (P): Marmara 2021 Pratt etiketli 297 hücre-gün (59 pozitif, 19 tarih), ay bloğu dışarıda bırakma (tur 1-4 ile aynı), aynı gün ROC AUC; aday ΔAUC = aday - C0.
Çıktı: data/model_metrikleri_v6.json."""
import os, sys, json, time
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score, brier_score_loss, log_loss
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from egit_v3 import egit, tahmin, CGRID, PURGE, SEED, BLOK, boot_idx
from veri_seti_tur5 import *
A8 = ["sst", "anom", "sst_d7", "anom7", "ruzgar3", "ruzgar7", "hava3", "basinc3"]
PROXY = "proxy_skor"; G2P = G2 + [PROXY]
BLK = ["Oca-Şub", "Nis", "May", "Haz", "Tem"]
NADAY = 7; TAIL = 100 * 0.05 / (2 * NADAY); YUZ_P = (TAIL, 100 - TAIL)       # 7 aday Bonferroni, iki yanlı %99,29
SMOKE = bool(os.environ.get("SMOKE")); NBOOT = 40 if SMOKE else 2000; IMP = {"chl7n"}           # SMOKE=1: yalnız kod denemesi (Pratt etiketleri rastgele karıştırılır, çıktı data/ dışına yazılır)
IMP = {"chl7n"}                                                # eğitim ortalamasıyla doldurulabilen tek özellik
ADAY = {"C0": ("T0", A8, "lr"), "C1": ("T0", G1, "lr"), "C2": ("T1", G1, "lr"), "C3": ("T1", G2, "lr"), "C4": ("T1", G3, "lr"), "C5": ("T1", G3, "hgb"), "C6": ("T2", G3, "lr"), "C7": ("T1", G2P, "lr")}

CIKTI = "/tmp/claude-0/-home-user-MaviKalkanSim/b29f5572-d255-58b5-856d-61099332c843/scratchpad/smoke_v6.json" if SMOKE else os.path.join(VERI, "model_metrikleri_v6.json")
def hgb(): return HistGradientBoostingClassifier(max_depth=2, max_iter=100, learning_rate=0.05, min_samples_leaf=20, l2_regularization=1.0, class_weight="balanced", random_state=SEED)
def sigm(z): return 1 / (1 + np.exp(-np.clip(z, -500, 500)))
def lg(p): p = np.clip(p, 1e-6, 1 - 1e-6); return np.log(p / (1 - p))
def kaydir(z, hedef):
    """Eğitim-2021 taban oranına uyan sabit logit kayması (yalnız eğitim verisinden)."""
    lo, hi = -25.0, 25.0
    for _ in range(60):
        m = (lo + hi) / 2
        if sigm(z + m).mean() > hedef: hi = m
        else: lo = m
    return (lo + hi) / 2
def purge(tr, tarihler):
    t = tr.tarih.values; keep = np.ones(len(tr), bool)
    for td in tarihler: keep &= np.abs((t - np.datetime64(td, "ns")) / np.timedelta64(1, "D")) > PURGE
    return tr[keep]
def hazirla(df, feats): return df.dropna(subset=[f for f in feats if f not in IMP])
def sec_C(tr21, oy, feats):
    """Yalnızca eğitim kümesi içinde, 2021 bloklarına göre iç içe C seçimi (log kaybı)."""
    sk = {}
    for C in CGRID:
        s = 0.0; n = 0
        for b in tr21.blok.dropna().unique():
            te = tr21[tr21.blok == b]; trn = purge(tr21[tr21.blok != b], te.tarih.unique())
            if te.empty or trn.y.nunique() < 2 or len(trn) < 20: continue
            tt = pd.concat([trn, oy]); M = egit(tt[feats].values.astype(float), tt.y.values, C); p = np.clip(tahmin(M, te[feats].values.astype(float)), 1e-6, 1 - 1e-6)
            s += log_loss(te.y, p, labels=[0, 1]) * len(te); n += len(te)
        sk[C] = s / n if n else 9
    return min(sk, key=sk.get)
def fit_pred(tr21, oy, feats, kind, X):
    tt = pd.concat([tr21, oy]) if len(oy) else tr21; Xt = tt[feats].values.astype(float); X21 = tr21[feats].values.astype(float); X = X.astype(float)
    if kind == "lr":
        C = sec_C(tr21, oy, feats); M = egit(Xt, tt.y.values, C); z = lg(tahmin(M, X)); z21 = lg(tahmin(M, X21)); extra = C
    else:
        m = hgb().fit(Xt, tt.y.values); z = lg(m.predict_proba(X)[:, 1]); z21 = lg(m.predict_proba(X21)[:, 1]); extra = None
    return sigm(z + kaydir(z21, tr21.y.mean())), extra
def dis_cv(test, pool, oy, feats, kind, bloklar):
    """Ay-bloğu dışarıda bırakma. Dönüş: p, taban (eğitim 2021 pozitif oranı)."""
    p = np.full(len(test), np.nan); pb = np.full(len(test), np.nan)
    for b in bloklar:
        mk = (test.blok == b).values
        if not mk.any(): continue
        te = test[mk]; tr = purge(pool[pool.blok != b], te.tarih.unique())
        if tr.y.nunique() < 2: continue
        p[mk], _ = fit_pred(tr, oy, feats, kind, te[feats].values); pb[mk] = tr.y.mean()
    return p, pb
def bss(y, p, pb): return 1 - brier_score_loss(y, p) / brier_score_loss(y, pb)
def auc_b(y, s, bi): return np.array([roc_auc_score(y[i], s[i]) for i in bi if len(np.unique(y[i])) > 1])
def pct(a, lo, hi): return [float(np.percentile(a, lo)), float(np.percentile(a, hi))]
def ozet(y, p, pb, bi, yuz=(2.5, 97.5)):
    a = auc_b(y, p, bi); b = np.array([bss(y[i], p[i], pb[i]) for i in bi])
    uy = p > pb; tp = int((uy & (y == 1)).sum()); fp = int((uy & (y == 0)).sum()); fn = int((~uy & (y == 1)).sum()); tn = int((~uy & (y == 0)).sum())
    return {"n": int(len(y)), "pozitif": int(y.sum()), "auc": float(roc_auc_score(y, p)), "auc_ci95": pct(a, *yuz), "bss": float(bss(y, p, pb)), "bss_ci95": pct(b, *yuz), "logloss": float(log_loss(y, np.clip(p, 1e-6, 1 - 1e-6))),
            "taban_esik_TP_FP_FN_TN": [tp, fp, fn, tn]}
def fark(y, p1, p0, bi, yuz):
    d = np.array([roc_auc_score(y[i], p1[i]) - roc_auc_score(y[i], p0[i]) for i in bi if len(np.unique(y[i])) > 1]); return {"dAUC": float(roc_auc_score(y, p1) - roc_auc_score(y, p0)), "dAUC_ci": pct(d, *yuz)}
def guvenilirlik(y, p, k=5):
    q = pd.qcut(p, k, duplicates="drop"); g = pd.DataFrame({"y": y, "p": p, "q": q}).groupby("q", observed=True).agg(n=("y", "size"), ort_tahmin=("p", "mean"), gozlenen=("y", "mean")); return g.round(4).to_dict("records")
def proxy_modelleri(Fa):
    """Proxy: klorofil-a (MODIS) bloom-rejimi: ay-bazlı 0,90 yüzdeliğini aşan hücre-gün. Eşik ve doğrulama yalnız 2003-2018 / 2019-2020; son model 2003-2020; 2021 ve sonrası eğitimde YOK. Müsilaj DEĞİL."""
    Z = Fa.dropna(subset=G2 + ["chl_gun"]).copy(); Z["ay"] = Z.tarih.dt.month; Z["yil"] = Z.tarih.dt.year; Z = Z[(Z.ay >= 3) & (Z.ay <= 10)]
    thr = Z[Z.yil <= 2018].groupby("ay").chl_gun.quantile(0.9); Z["yp"] = (Z.chl_gun >= Z.ay.map(thr)).astype(int)
    tr = Z[Z.yil <= 2018]; va = Z[(Z.yil >= 2019) & (Z.yil <= 2020)].reset_index(drop=True); M = egit(tr[G2].values, tr.yp.values, 0.3); pv = tahmin(M, va[G2].values)
    bi = boot_idx(va.assign(y=va.yp), n=NBOOT); a = auc_b(va.yp.values, pv, bi)
    out = {"n_egitim": int(len(tr)), "n_dogrulama": int(len(va)), "pozitif_oran_egitim": float(tr.yp.mean()), "dogrulama_auc": float(roc_auc_score(va.yp, pv)), "dogrulama_auc_ci95": pct(a, 2.5, 97.5), "esikler_log10_chl": {int(k): float(v) for k, v in thr.items()}}
    out["gecerli"] = bool(out["dogrulama_auc_ci95"][0] > 0.5)
    tr2 = Z[Z.yil <= 2020]; M2 = egit(tr2[G2].values, tr2.yp.values, 0.3); ok = Fa[G2].notna().all(axis=1).values
    s = np.full(len(Fa), np.nan); s[ok] = lg(tahmin(M2, Fa.loc[ok, G2].values)); return s, out

if __name__ == "__main__":
    t0 = time.time(); F = ozellikler(); DL = turetilmis(); F[PROXY], R_proxy = proxy_modelleri(F); print("proxy", {k: v for k, v in R_proxy.items() if k != "esikler_log10_chl"}, flush=True)
    T3 = pd.read_csv(os.path.join(VERI, "ozellikler_marmara_tur3.csv"), parse_dates=["tarih"]); T3 = T3[T3.gozlendi == 1].dropna(subset=A8).sort_values(["enlem", "boylam", "tarih"]).reset_index(drop=True)
    T3["y"] = (T3.musilaj_km2 >= 0.5).astype(int); T3["blok"] = T3.tarih.dt.month.map(BLOK); assert len(T3) == 297 and T3.y.sum() == 59
    if SMOKE: T3["y"] = np.random.default_rng(1).permutation(T3.y.values)
    # C1+ özellikleri her yıl için aynı kaynaktan (F: ERDDAP OISST + Open-Meteo ERA5 + MODIS); OISST uyum kontrolü
    TF = T3[["tarih", "enlem", "boylam", "y", "blok"]].merge(F[["tarih", "enlem", "boylam", PROXY] + FEAT], on=["tarih", "enlem", "boylam"], how="left"); assert (TF.tarih.values == T3.tarih.values).all()
    R = {"onkayit": "docs/RAPOR.md bölüm 24", "proxy": R_proxy, "oisst_uyum_maks_fark": {c: float(np.nanmax(np.abs(TF[c].values - T3[c].values))) for c in ("sst", "anom", "sst_d7", "anom7")}}
    print("OISST uyum", R["oisst_uyum_maks_fark"], flush=True)
    OYa = DL[(DL.y_acc == 0) & (DL.yil != 2021)]; OY = birlestir(OYa[["tarih", "enlem", "boylam"]], F); OY["y"] = 0; OY["blok"] = "OY"
    DS = DL[(DL.y_acc >= 0) & (DL.yil == 2021)]; D21 = birlestir(DS[["tarih", "enlem", "boylam", "y_acc"]], F).rename(columns={"y_acc": "y"}); D21["blok"] = D21.tarih.dt.month.map(BLOK); D21["blok2"] = D21.tarih.dt.month.astype(str)
    R["satirlar"] = {"pratt_test": int(len(T3)), "pratt_pozitif": int(T3.y.sum()), "OY_negatif": int(len(OY)), "OY_yillar": {int(k): int(v) for k, v in OY.tarih.dt.year.value_counts().sort_index().items()}, "D21_n": int(len(D21)), "D21_pozitif": int(D21.y.sum())}
    print(R["satirlar"], flush=True)
    # ------------------------------------------------ P: Pratt 297 satır, aynı gün
    yv = T3.y.values; bi = boot_idx(T3, n=NBOOT); P = {}; R["P"] = {}
    for ad, (tv, feats, md) in ADAY.items():
        te = T3.copy() if feats is A8 else TF.copy()
        pool = te if tv in ("T0", "T1") else hazirla(D21, feats)
        oy = hazirla(OY, feats) if tv in ("T1", "T2") else OY.iloc[0:0]
        p, pb = dis_cv(te, pool, oy, feats, md, BLK); P[ad] = (p, pb); assert not np.isnan(p).any(), ad
        R["P"][ad] = dict(ozet(yv, p, pb, bi), tanim={"egitim": tv, "ozellik": feats, "model": md, "n_OY": int(len(oy))}, guvenilirlik=guvenilirlik(yv, p))
        print(f"P {ad} {tv} {md} AUC {R['P'][ad]['auc']:.3f} {np.round(R['P'][ad]['auc_ci95'], 3)} BSS {R['P'][ad]['bss']:+.3f} ({time.time()-t0:.0f}s)", flush=True)
    R["P_fark_C0"] = {ad: fark(yv, P[ad][0], P["C0"][0], bi, YUZ_P) for ad in ADAY if ad != "C0"}
    # ------------------------------------------------ taban çizgileri
    doy = T3.tarih.dt.dayofyear.values; clim = np.zeros(len(T3))
    for b in BLK:
        mk = (T3.blok == b).values; te = T3[mk]; trn = purge(T3[~mk], te.tarih.unique()); d2 = trn.tarih.dt.dayofyear.values
        for i in np.where(mk)[0]:
            m = np.abs(d2 - doy[i]) <= 15; clim[i] = trn.y.values[m].mean() if m.sum() >= 5 else trn.y.mean()
    kural = (TF.anom7.values >= 1.0).astype(float) + (TF.met_w3.values <= 3.0).astype(float)
    pers = np.full(len(T3), np.nan)
    for i in range(len(T3)):
        h = T3[(T3.enlem == T3.enlem[i]) & (T3.boylam == T3.boylam[i]) & (T3.tarih < T3.tarih[i]) & (T3.tarih >= T3.tarih[i] - pd.Timedelta(days=21))].sort_values("tarih"); pers[i] = h.y.iloc[-1] if len(h) else np.nan
    ok = ~np.isnan(pers); tum = np.ones(len(T3), bool)
    R["taban"] = {"kural_tanim": "skor = [anom7 >= +1,0 C] + [met_w3 <= 3,0 m/s] (0, 1 veya 2)", "kalicilik_tanim": "aynı hücrede son 21 gün içindeki son gözlenen etiket", "kalicilik_n": int(ok.sum())}
    TAB = (("iklimatoloji_doy", clim, tum), ("kural_isi_durgun", kural, tum), ("kalicilik", pers, ok))
    for ad, s, m in TAB:
        a = np.array([roc_auc_score(yv[i][m[i]], s[i][m[i]]) for i in bi if len(np.unique(yv[i][m[i]])) > 1]); R["taban"][ad] = {"auc": float(roc_auc_score(yv[m], s[m])), "auc_ci95": pct(a, 2.5, 97.5)}
    R["taban_fark"] = {}
    for ad in ADAY:
        R["taban_fark"][ad] = {}
        for bn, s, m in TAB:
            d = np.array([roc_auc_score(yv[i][m[i]], P[ad][0][i][m[i]]) - roc_auc_score(yv[i][m[i]], s[i][m[i]]) for i in bi if len(np.unique(yv[i][m[i]])) > 1])
            R["taban_fark"][ad][bn] = {"dAUC": float(roc_auc_score(yv[m], P[ad][0][m]) - roc_auc_score(yv[m], s[m])), "ci99": pct(d, *YUZ_P)}
    R["kural_pod_far"] = {}
    for e in (1, 2):
        uy = kural >= e; tp = int((uy & (yv == 1)).sum()); fp = int((uy & (yv == 0)).sum()); fn = int((~uy & (yv == 1)).sum()); tn = int((~uy & (yv == 0)).sum()); pb_ = []; fb = []
        for i in bi:
            u = uy[i]; yy = yv[i]; t_ = (u & (yy == 1)).sum(); f_ = (u & (yy == 0)).sum(); n_ = (~u & (yy == 1)).sum()
            if t_ + n_ > 0: pb_.append(t_ / (t_ + n_))
            if t_ + f_ > 0: fb.append(f_ / (t_ + f_))
        R["kural_pod_far"][f"skor>={e}"] = {"TP": tp, "FP": fp, "FN": fn, "TN": tn, "POD": tp / (tp + fn), "POD_ci95": pct(pb_, 2.5, 97.5), "FAR": fp / (tp + fp) if tp + fp else None, "FAR_ci95": pct(fb, 2.5, 97.5), "taban_oran": float(yv.mean()), "lift": (tp / (tp + fp)) / yv.mean() if tp + fp else None}
    # ------------------------------------------------ karar (önceden kayıtlı kural, bölüm 24.5)
    R["karar"] = {}
    for ad in ADAY:
        if ad == "C0": continue
        f = R["P_fark_C0"][ad]; ps = R["P"][ad]; c0 = R["P"]["C0"]
        k = {"a_dAUC_>=0.05": bool(f["dAUC"] >= 0.05), "b_dAUC_alt99.29_>0": bool(f["dAUC_ci"][0] > 0), "c_AUC_alt95_>0.5": bool(ps["auc_ci95"][0] > 0.5), "d_BSS_>=C0": bool(ps["bss"] >= c0["bss"])}
        k["iyilesme"] = all(k.values()); tb = R["taban_fark"][ad]
        k["taban_ustunlugu"] = bool(k["iyilesme"] and all(tb[b]["ci99"][0] > 0 for b in ("iklimatoloji_doy", "kural_isi_durgun", "kalicilik"))); R["karar"][ad] = k
    R["karar"]["iyilesme_var"] = any(v["iyilesme"] for k, v in R["karar"].items() if isinstance(v, dict)); print("karar", json.dumps(R["karar"], ensure_ascii=False), flush=True)
    json.dump(R, open(CIKTI, "w"), ensure_ascii=False, indent=1)
    # ------------------------------------------------ D21: türetilmiş 2021 etiketleri, aynı gün ve ONSET (özellikler h gün geriden)
    D21 = D21.sort_values(["enlem", "boylam", "tarih"]).reset_index(drop=True); el = []
    for i in range(len(D21)):
        h = D21[(D21.enlem == D21.enlem[i]) & (D21.boylam == D21.boylam[i]) & (D21.tarih < D21.tarih[i]) & (D21.tarih >= D21.tarih[i] - pd.Timedelta(days=14))]; el.append(bool(len(h) and (h.y == 0).all()))
    D21["onset_uygun"] = el; R["D21"] = {"onset_uygun_n": int(D21.onset_uygun.sum()), "onset_pozitif": int(D21[D21.onset_uygun].y.sum()), "n": int(len(D21)), "pozitif": int(D21.y.sum())}; print("D21", R["D21"], flush=True)
    key = D21[["tarih", "enlem", "boylam", "y", "blok2", "onset_uygun"]].rename(columns={"blok2": "blok"})
    for h in (0, 1, 2, 3):
        Lh = birlestir(key, F, lag=h).dropna(subset=G2).sort_values(["enlem", "boylam", "tarih"]).reset_index(drop=True); OYh = birlestir(OYa[["tarih", "enlem", "boylam"]], F, lag=h).dropna(subset=G2); OYh["y"] = 0; OYh["blok"] = "OY"
        BL2 = sorted(Lh.blok.unique()); biD = boot_idx(Lh, n=NBOOT); y = Lh.y.values; ud = Lh.onset_uygun.values; sub = Lh[ud].reset_index(drop=True); bs = boot_idx(sub, n=NBOOT); R["D21"][f"h{h}"] = {"n": int(len(Lh)), "pozitif": int(y.sum()), "onset_n": int(ud.sum()), "onset_pozitif": int(y[ud].sum())}
        doyL = Lh.tarih.dt.dayofyear.values; climL = np.zeros(len(Lh))
        for b in BL2:
            mk = (Lh.blok == b).values; te = Lh[mk]; trn = purge(Lh[~mk], te.tarih.unique()); d2 = trn.tarih.dt.dayofyear.values
            for i in np.where(mk)[0]:
                m = np.abs(d2 - doyL[i]) <= 15; climL[i] = trn.y.values[m].mean() if m.sum() >= 5 else trn.y.mean()
        kuralL = (Lh.anom7.values >= 1.0).astype(float) + (Lh.met_w3.values <= 3.0).astype(float)
        for bn, s in (("iklimatoloji_doy", climL), ("kural_isi_durgun", kuralL)):
            on = y[ud].sum() > 2; R["D21"][f"h{h}"][bn] = {"tum_auc": float(roc_auc_score(y, s)), "tum_ci95": pct(auc_b(y, s, biD), 2.5, 97.5), "onset_auc": float(roc_auc_score(y[ud], s[ud])) if on else None, "onset_ci95": pct(auc_b(y[ud], s[ud], bs), 2.5, 97.5) if on else None}
        for ad in ("C1", "C2", "C3", "C4", "C5", "C7"):
            tv, feats, md = ADAY[ad]; oy = hazirla(OYh, feats) if tv != "T0" else OYh.iloc[0:0]; pool = hazirla(Lh, feats)
            p, pb = dis_cv(Lh, pool, oy, feats, md, BL2); r = {"tum": ozet(y, p, pb, biD)}
            if y[ud].sum() > 2: r["onset"] = ozet(y[ud], p[ud], pb[ud], bs)
            R["D21"][f"h{h}"][ad] = r; print(f"D21 h{h} {ad} AUC {r['tum']['auc']:.3f} onset {r.get('onset', {}).get('auc', float('nan')):.3f} ({time.time()-t0:.0f}s)", flush=True)
    json.dump(R, open(CIKTI, "w"), ensure_ascii=False, indent=1)
    # ------------------------------------------------ Marmara -> Adriyatik 2024 aktarımı (Marmara eğitimi; çok yıllı negatiflerle)
    T4 = pd.read_csv(os.path.join(VERI, "ozellikler_tur4.csv"), parse_dates=["tarih"]); AM = pd.read_csv(os.path.join(VERI, "ozellikler_tur5_adriyatik.csv.gz"), parse_dates=["tarih"])
    LA = T4[(T4.olay == "A2024") & (T4.gozlendi == 1)][["tarih", "enlem", "boylam", "y", "sst", "anom", "sst_d7", "anom7", "chl7n"]].merge(AM, on=["tarih", "enlem", "boylam"], how="left").dropna(subset=G2).sort_values(["enlem", "boylam", "tarih"]).reset_index(drop=True); LA["y"] = LA.y.astype(int)
    R["M_to_A"] = {"not": "C0 (istasyon rüzgârı) ve C6/C7 (proxy) Adriyatik'te uygulanmadı; yalnız aktarım testidir", "n": int(len(LA)), "pozitif": int(LA.y.sum())}; yA = LA.y.values
    if 0 < LA.y.sum() < len(LA):
        biA = boot_idx(LA, n=NBOOT)
        for ad in ("C1", "C2", "C3", "C4", "C5"):
            tv, feats, md = ADAY[ad]; oy = hazirla(OY, feats) if tv != "T0" else OY.iloc[0:0]; pool = hazirla(TF, feats)
            p, _ = fit_pred(pool, oy, feats, md, LA[feats].values); a = auc_b(yA, p, biA)
            R["M_to_A"][ad] = {"auc": float(roc_auc_score(yA, p)), "auc_ci99": pct(a, 0.5, 99.5)}; print("M->A", ad, round(R["M_to_A"][ad]["auc"], 3), np.round(R["M_to_A"][ad]["auc_ci99"], 3), flush=True)
    # ------------------------------------------------ literatür-ay kontrolü (ay düzeyi, 2007-2008): ay ortalaması risk, aynı takvim ayı karşılaştırması
    POZ = [(2007, 10), (2008, 1), (2008, 10), (2008, 11)]
    DISLA = {(2007, 10), (2007, 11), (2007, 12), (2008, 1), (2008, 10), (2008, 11), (2020, 12), (2021, 1), (2021, 2), (2021, 3), (2021, 4), (2021, 5), (2021, 6), (2024, 12), (2025, 1), (2025, 2), (2025, 3), (2025, 4)}
    Fm = F[(F.tarih.dt.year >= 2003) & (F.tarih.dt.year <= 2025)].dropna(subset=G2P).copy(); Fm["y_"] = Fm.tarih.dt.year; Fm["m_"] = Fm.tarih.dt.month; Fm = Fm[Fm.m_.isin([10, 11, 1])].reset_index(drop=True)
    R["lit_ay"] = {"pozitif_aylar": POZ, "dislanan_aylar": sorted(DISLA), "not": "karşılaştırma ayları 'raporlanmış olay yok' (belgelenmiş yokluk DEĞİL); modeller Mart-Ekim ağırlıklı verilerle eğitildi, Kasım-Ocak için bu bir dışa-aktarımdır"}
    sk = {}
    for ad in ("C1", "C2", "C3", "C4", "C7"):
        tv, feats, md = ADAY[ad]; oy = hazirla(OY, feats) if tv != "T0" else OY.iloc[0:0]; pool = hazirla(TF, feats)
        sk[ad], _ = fit_pred(pool, oy, feats, md, Fm[feats].values)
    sk["taban_anom7"] = Fm.anom7.values; sk["taban_sakin_ruzgar"] = -Fm.met_w3.values
    rng = np.random.default_rng(SEED)
    for ad, s in sk.items():
        M = pd.DataFrame({"y": Fm.y_.values, "m": Fm.m_.values, "s": s}).groupby(["y", "m"]).agg(s=("s", "mean"), n=("s", "size")).reset_index(); M = M[M.n >= 15]
        M["dis"] = [(int(a), int(b)) in DISLA for a, b in zip(M.y, M.m)]; rr = {}; bl = {}
        for (y_, m_) in POZ:
            r = M[(M.y == y_) & (M.m == m_)]
            if not len(r): continue
            comp = M[(M.m == m_) & ~M.dis].s.values; sc = r.s.values[0]; rr[f"{y_}-{m_:02d}"] = float(((comp < sc).sum() + 0.5 * (comp == sc).sum()) / len(comp)); bl[(y_, m_)] = (sc, comp)
        bs_ = []
        for _ in range(NBOOT):
            v = []
            for (y_, m_), (sc, comp) in bl.items():
                c2 = rng.choice(comp, len(comp)); v.append(((c2 < sc).sum() + 0.5 * (c2 == sc).sum()) / len(c2))
            bs_.append(np.mean(v))
        R["lit_ay"][ad] = {"yuzdelik_sira": rr, "ortalama": float(np.mean(list(rr.values()))), "ci95": pct(bs_, 2.5, 97.5), "karsilastirma_ay_sayisi": {f"{k[0]}-{k[1]:02d}": int(len(v[1])) for k, v in bl.items()}}
        print("lit_ay", ad, round(R["lit_ay"][ad]["ortalama"], 3), np.round(R["lit_ay"][ad]["ci95"], 3), flush=True)
    json.dump(R, open(CIKTI, "w"), ensure_ascii=False, indent=1); print("bitti", round(time.time() - t0), "sn", flush=True)
