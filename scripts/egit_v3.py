"""Tur 2: müsilaj tespit riski modeli (L2 lojistik regresyon) - aday özellik kümeleri A/B/C/D, önceden kayıtlı seçim kuralı (docs/RAPOR.md bölüm 9).
Etiket: Marmara 2021, uydu ile gözlenen 0,25 derece hücrede Sentinel-2 müsilaj alanı >= 0,5 km2.
Doğrulama: ay bloklarına göre dışarıda bırakma, +-7 gün arındırma, C iç içe blok-çapraz doğrulama, tarih-bootstrap GA (2000, tohum 12345).
Seçim (h=0): LL_A - LL_S* >= 0,01 VE eşleşik tarih-bootstrap %90 alt sınır > 0, aksi halde A. Ek: iç içe (nested) seçim tahmini.
Çıktılar: data/model.json (sürüm 3), data/model_metrikleri.json (sürüm 3), data/test_beklenen.json.
Bu betik önceden kayıttan sonra yazıldı ve çalıştırıldı; kuralda ve hiperparametre ızgarasında sonuçlara bakılarak değişiklik yapılmadı."""
import os, sys, json, time
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score, brier_score_loss, log_loss
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

A = ["sst", "anom", "sst_d7", "anom7", "ruzgar3", "ruzgar7", "hava3", "basinc3"]
IC = ["ic_sst_anom", "ic_air_anom", "ic_wspd_anom", "ic_slp_anom", "ic_rhum_anom"]
AL = ["alt_sla7", "eke_kuzey_ege7", "eke_karadeniz_bati7"]
KUMELER = {"A": A, "B": A + IC, "C": A + AL, "D": A + IC + AL}
OZ_ALL = A + IC + AL
IMP_ADAY = {"alt_sla7"}                      # yalnızca bu özellik eğitim ortalamasıyla doldurulabilir
OZ_AD = {"sst": "Yüzey sıcaklığı (OISST)", "anom": "SST anomalisi, 1971-2000'e göre (OISST)", "sst_d7": "SST 7 günlük değişim (OISST)",
         "anom7": "SST anomalisi 7 gün ort. (OISST)", "ruzgar3": "Rüzgâr hızı 3 gün ort. (GSOD)", "ruzgar7": "Rüzgâr hızı 7 gün ort. (GSOD)",
         "hava3": "Hava sıcaklığı 3 gün ort. (GSOD)", "basinc3": "Deniz seviyesi basıncı 3 gün ort. (GSOD)",
         "ic_sst_anom": "SST anomalisi, önceki ay (ICOADS 1°)", "ic_air_anom": "Hava sıcaklığı anomalisi, önceki ay (ICOADS 1°)",
         "ic_wspd_anom": "Rüzgâr hızı anomalisi, önceki ay (ICOADS 1°)", "ic_slp_anom": "Basınç anomalisi, önceki ay (ICOADS 1°)",
         "ic_rhum_anom": "Bağıl nem anomalisi, önceki ay (ICOADS 1°)", "alt_sla7": "Deniz yüzeyi yüksekliği anomalisi 7 gün (NOAA altimetri)",
         "eke_kuzey_ege7": "Kuzey Ege girdap kinetik enerjisi 7 gün (NOAA altimetri)", "eke_karadeniz_bati7": "Batı Karadeniz girdap kinetik enerjisi 7 gün (NOAA altimetri)"}
CGRID = [0.01, 0.03, 0.1, 0.3, 1.0, 3.0]
PURGE = 7
SEED = 12345
NBOOT = 2000
UFUKLAR = [0, 1, 2, 3]
BLOK = {1: "Oca-Şub", 2: "Oca-Şub", 4: "Nis", 5: "May", 6: "Haz", 7: "Tem"}
BLOK_SIRA = ["Oca-Şub", "Nis", "May", "Haz", "Tem"]
ESIK_MIN_IYILESME = 0.01

D0 = pd.read_csv(os.path.join(VERI, "ozellikler_marmara.csv"), parse_dates=["tarih"])
D0 = D0.sort_values(["enlem", "boylam", "tarih"]).reset_index(drop=True)
D0["ay"] = D0.tarih.dt.month

def egit(X, y, C):
    mu = np.nanmean(X, 0); Xf = np.where(np.isnan(X), mu, X)
    sd = Xf.std(0); sd[sd == 0] = 1
    m = LogisticRegression(C=C, solver="lbfgs", max_iter=5000).fit((Xf - mu) / sd, y)
    return {"mu": mu, "sd": sd, "coef": m.coef_[0], "b": float(m.intercept_[0]), "C": C}
def tahmin(M, X):
    Xf = np.where(np.isnan(X), M["mu"], X)
    z = ((Xf - M["mu"]) / M["sd"]) @ M["coef"] + M["b"]
    return 1 / (1 + np.exp(-np.clip(z, -500, 500)))
def maske(df, test_tarihleri):
    t = df.tarih.values; uzak = np.ones(len(df), bool)
    for td in test_tarihleri:
        uzak &= np.abs((t - np.datetime64(td, "ns")) / np.timedelta64(1, "D")) > PURGE
    return uzak
def cv_C(df, feats):
    sk = {}
    for C in CGRID:
        losses = []
        for b in df.blok.unique():
            te = df[df.blok == b]; tr = df[(df.blok != b) & maske(df, te.tarih.unique())]
            if tr.y.nunique() < 2 or len(tr) < 20: continue
            M = egit(tr[feats].values, tr.y.values, C)
            p = np.clip(tahmin(M, te[feats].values), 1e-6, 1 - 1e-6)
            losses.append(log_loss(te.y, p, labels=[0, 1]) * len(te))
        sk[C] = sum(losses) / len(df) if losses else 9
    return min(sk, key=sk.get), sk
def dis_cv(L, feats):
    """Dışarıda-bırakma tahminleri: L.p, L.p_taban doldurulur; seçilen C döner."""
    L["p"] = np.nan; L["p_taban"] = np.nan; secilen = {}
    for b in L.blok.unique():
        te = L[L.blok == b]; trn = L[L.blok != b]; trn = trn[maske(trn, te.tarih.unique())]
        C, _ = cv_C(trn, feats); M = egit(trn[feats].values, trn.y.values, C); secilen[b] = C
        L.loc[te.index, "p"] = tahmin(M, te[feats].values); L.loc[te.index, "p_taban"] = trn.y.mean()
    return secilen
def satir_ll(y, p):
    p = np.clip(p, 1e-6, 1 - 1e-6); return -(y * np.log(p) + (1 - y) * np.log(1 - p))
def boot_idx(L, n=NBOOT, seed=SEED):
    rng = np.random.default_rng(seed); gun = L.tarih.unique(); grp = {g: np.where(L.tarih.values == g)[0] for g in gun}
    return [np.concatenate([grp[g] for g in rng.choice(gun, len(gun))]) for _ in range(n)]
def auc_ci(y, p, bi):
    out = [roc_auc_score(y[i], p[i]) for i in bi if len(np.unique(y[i])) > 1]
    return [float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))]
def metrikler(L, secilen, feats, bi):
    p = L.p.values; y = L.y.values; pb = L.p_taban.values
    r = {"ozellikler": feats, "secilen_C": secilen, "n": int(len(L)), "pozitif": int(y.sum()), "tarih_sayisi": int(L.tarih.nunique())}
    r["roc_auc"] = float(roc_auc_score(y, p)); r["roc_auc_95_tarih_bootstrap"] = auc_ci(y, p, bi)
    r["brier"] = float(brier_score_loss(y, p)); r["brier_taban_oran"] = float(brier_score_loss(y, pb))
    r["brier_beceri_skoru"] = float(1 - r["brier"] / r["brier_taban_oran"])
    bss = [1 - brier_score_loss(y[i], p[i]) / brier_score_loss(y[i], pb[i]) for i in bi]
    r["brier_beceri_95_tarih_bootstrap"] = [float(np.percentile(bss, 2.5)), float(np.percentile(bss, 97.5))]
    r["logloss"] = float(log_loss(y, np.clip(p, 1e-6, 1 - 1e-6))); r["logloss_taban_oran"] = float(log_loss(y, np.clip(pb, 1e-6, 1 - 1e-6)))
    uy = p > pb
    tp = int((uy & (y == 1)).sum()); fp = int((uy & (y == 0)).sum()); fn = int((~uy & (y == 1)).sum()); tn = int((~uy & (y == 0)).sum())
    r["karisiklik_matrisi_esik_taban_oran"] = {"TP": tp, "FP": fp, "FN": fn, "TN": tn}
    r["precision"] = tp / (tp + fp) if tp + fp else None; r["recall"] = tp / (tp + fn) if tp + fn else None
    r["taban_hep_negatif"] = {"dogruluk": float(1 - y.mean()), "recall": 0.0}
    r["blok_bazli"] = {}
    for b in BLOK_SIRA:
        s = L[L.blok == b]
        if not len(s): continue
        r["blok_bazli"][b] = {"n": int(len(s)), "pozitif": int(s.y.sum()), "tarih": int(s.tarih.nunique()),
            "roc_auc": float(roc_auc_score(s.y, s.p)) if s.y.nunique() > 1 else None,
            "brier": float(brier_score_loss(s.y, s.p)), "brier_taban": float(brier_score_loss(s.y, s.p_taban))}
    return r
def dok(M): return {"mu": M["mu"].tolist(), "sd": M["sd"].tolist(), "coef": M["coef"].tolist(), "b": M["b"], "C": M["C"]}

def veri_ufuk(h, y_esik=0.5):
    D = D0.copy()
    if h:
        g = D.groupby(["enlem", "boylam"])
        for k in OZ_ALL: D[k] = g[k].shift(h)
    D["blok"] = D.ay.map(BLOK)
    D["y"] = np.where(D.gozlendi == 1, (D.musilaj_km2 >= y_esik).astype(int), np.nan)
    L = D[D.gozlendi == 1].dropna(subset=[k for k in OZ_ALL if k not in IMP_ADAY]).reset_index(drop=True); L["y"] = L.y.astype(int)
    return D, L

def secim_kurali(L, tablo, bi_idx):
    """Önceden kayıtlı kural: A dışındaki en düşük log kayıplı küme, >= 0,01 ve eşleşik bootstrap %90 alt sınır > 0 ise seçilir."""
    ll = {k: float(np.mean(satir_ll(L.y.values, tablo[k]["p"]))) for k in tablo}
    en_iyi = min([k for k in tablo if k != "A"], key=lambda k: ll[k])
    fark_satir = satir_ll(L.y.values, tablo["A"]["p"]) - satir_ll(L.y.values, tablo[en_iyi]["p"])
    fb = [float(fark_satir[i].mean()) for i in bi_idx]
    fark = float(fark_satir.mean()); alt90 = float(np.percentile(fb, 5))
    sec = en_iyi if (fark >= ESIK_MIN_IYILESME and alt90 > 0) else "A"
    return {"ll": ll, "en_iyi_aday": en_iyi, "ll_A_eksi_ll_aday": fark, "fark_90_tarih_bootstrap": [alt90, float(np.percentile(fb, 95))], "secilen": sec}

def ic_ic_secim(Ltrn):
    """Dış-katlama eğitim kümesi içinde, yalnızca bu küme üzerinde iç blok-çapraz doğrulamayla küme seçimi (kural aynı: A dışı en iyi, >= 0,01 ve alt sınır > 0)."""
    tablo = {}
    for k, feats in KUMELER.items():
        Lk = Ltrn.copy().reset_index(drop=True); dis_cv(Lk, feats); tablo[k] = {"p": Lk.p.values}
    bi = boot_idx(Ltrn.reset_index(drop=True), n=300, seed=SEED + 1)
    return secim_kurali(Ltrn.reset_index(drop=True), tablo, bi)

if __name__ == "__main__":
    t0 = time.time()
    metr = {"adaylar": {}, "nested": {}, "secim": {}, "karsilastirma": {}, "hassasiyet_etiket_esigi": {}}
    modeller = {}; beklenen = {}; Lh = {}; Pt = {}
    for h in UFUKLAR:
        D, L = veri_ufuk(h); Lh[h] = (D, L)
        bi = boot_idx(L)
        tablo = {}; metr["adaylar"][str(h)] = {}
        for k, feats in KUMELER.items():
            Lk = L.copy(); sc = dis_cv(Lk, feats); r = metrikler(Lk, sc, feats, bi)
            metr["adaylar"][str(h)][k] = r; tablo[k] = {"p": Lk.p.values.copy(), "p_taban": Lk.p_taban.values.copy(), "sc": sc}
            print(f"ufuk {h} küme {k} n={len(L)} AUC {r['roc_auc']:.3f} {np.round(r['roc_auc_95_tarih_bootstrap'],3)} BSS {r['brier_beceri_skoru']:+.3f} LL {r['logloss']:.4f}  ({time.time()-t0:.0f}s)", flush=True)
        Pt[h] = tablo
        sk = secim_kurali(L, tablo, bi); metr["secim"][str(h)] = sk
        print("  seçim (bu ufukta kural uygulanırsa):", sk["secilen"], "ΔLL(A-en iyi)", round(sk["ll_A_eksi_ll_aday"], 4), flush=True)
        # eşleşik ΔAUC ve ΔBSS: en iyi aday - A
        yv = L.y.values; ek = sk["en_iyi_aday"]
        for ad, kk in [("secilen_veya_A", sk["secilen"]), ("en_iyi_aday", ek)]:
            da = [roc_auc_score(yv[i], tablo[kk]["p"][i]) - roc_auc_score(yv[i], tablo["A"]["p"][i]) for i in bi if len(np.unique(yv[i])) > 1]
            db = [(1 - brier_score_loss(yv[i], tablo[kk]["p"][i]) / brier_score_loss(yv[i], tablo[kk]["p_taban"][i])) - (1 - brier_score_loss(yv[i], tablo["A"]["p"][i]) / brier_score_loss(yv[i], tablo["A"]["p_taban"][i])) for i in bi]
            metr["secim"][str(h)]["fark_" + ad] = {"kume": kk, "dAUC": float(roc_auc_score(yv, tablo[kk]["p"]) - roc_auc_score(yv, tablo["A"]["p"])), "dAUC_95": [float(np.percentile(da, 2.5)), float(np.percentile(da, 97.5))],
                                              "dBSS": float((1 - brier_score_loss(yv, tablo[kk]["p"]) / brier_score_loss(yv, tablo[kk]["p_taban"])) - (1 - brier_score_loss(yv, tablo["A"]["p"]) / brier_score_loss(yv, tablo["A"]["p_taban"]))), "dBSS_95": [float(np.percentile(db, 2.5)), float(np.percentile(db, 97.5))]}
        # iç içe (nested) seçim
        pn = np.full(len(L), np.nan); pbn = np.full(len(L), np.nan); secimler = {}
        for b in BLOK_SIRA:
            te = L[L.blok == b]; trn = L[L.blok != b]; trn = trn[maske(trn, te.tarih.unique())]
            if not len(te): continue
            s_in = ic_ic_secim(trn); secimler[b] = {"secilen": s_in["secilen"], "ll_A_eksi_ll_aday": s_in["ll_A_eksi_ll_aday"], "en_iyi_aday": s_in["en_iyi_aday"]}
            feats = KUMELER[s_in["secilen"]]; C, _ = cv_C(trn, feats); M = egit(trn[feats].values, trn.y.values, C)
            pn[te.index] = tahmin(M, te[feats].values); pbn[te.index] = trn.y.mean()
        Ln = L.copy(); Ln["p"] = pn; Ln["p_taban"] = pbn
        rn = metrikler(Ln, {b: secimler[b]["secilen"] for b in secimler}, "iç içe seçim", bi); rn["blok_secimleri"] = secimler
        metr["nested"][str(h)] = rn
        print(f"  iç içe: seçimler { {b: v['secilen'] for b, v in secimler.items()} } AUC {rn['roc_auc']:.3f} {np.round(rn['roc_auc_95_tarih_bootstrap'],3)} BSS {rn['brier_beceri_skoru']:+.3f}", flush=True)
    # ---- Seçim: h=0 kuralı
    sec = metr["secim"]["0"]["secilen"]; FE = KUMELER[sec]
    print("SEÇİLEN KÜME (h=0 kuralı):", sec, FE, flush=True)
    # ---- Karşılaştırma modelleri (h=0)
    D, L = Lh[0]; bi = boot_idx(L)
    for ad, feats in [("yalniz_sst", ["sst"]), ("yalniz_ruzgar", ["ruzgar3", "ruzgar7"]), ("yalniz_yeni_icoads_altimetri", IC + AL), ("yalniz_icoads", IC), ("yalniz_altimetri", AL)]:
        Lk = L.copy(); sc = dis_cv(Lk, feats); metr["karsilastirma"][ad] = metrikler(Lk, sc, feats, bi)
        print(" karşılaştırma", ad, "AUC %.3f" % metr["karsilastirma"][ad]["roc_auc"], "BSS %+.3f" % metr["karsilastirma"][ad]["brier_beceri_skoru"], flush=True)
    # rastgele orman (D girdileri; seçilemez)
    Lk = L.copy(); Lk["p"] = np.nan; Lk["p_taban"] = np.nan
    for b in BLOK_SIRA:
        te = Lk[Lk.blok == b]; trn = Lk[Lk.blok != b]; trn = trn[maske(trn, te.tarih.unique())]
        Xtr = np.where(np.isnan(trn[KUMELER["D"]].values), np.nanmean(trn[KUMELER["D"]].values, 0), trn[KUMELER["D"]].values)
        Xte = np.where(np.isnan(te[KUMELER["D"]].values), np.nanmean(trn[KUMELER["D"]].values, 0), te[KUMELER["D"]].values)
        rf = RandomForestClassifier(n_estimators=300, min_samples_leaf=5, random_state=SEED, n_jobs=1).fit(Xtr, trn.y.values)
        Lk.loc[te.index, "p"] = rf.predict_proba(Xte)[:, 1]; Lk.loc[te.index, "p_taban"] = trn.y.mean()
    metr["karsilastirma"]["rastgele_orman_D"] = metrikler(Lk, {"n_estimators": 300, "min_samples_leaf": 5}, KUMELER["D"], bi)
    print(" karşılaştırma RF AUC %.3f" % metr["karsilastirma"]["rastgele_orman_D"]["roc_auc"], "BSS %+.3f" % metr["karsilastirma"]["rastgele_orman_D"]["brier_beceri_skoru"], flush=True)
    # ---- Etiket eşiği duyarlılığı (bilgi amaçlı)
    for es in [0.1, 0.25, 0.5, 1.0]:
        _, Le = veri_ufuk(0, es)
        if Le.y.nunique() < 2: continue
        bie = boot_idx(Le, n=500); out = {"pozitif": int(Le.y.sum()), "n": int(len(Le))}
        for k in sorted({"A", sec}):
            Lk = Le.copy(); sc = dis_cv(Lk, KUMELER[k]); r = metrikler(Lk, sc, KUMELER[k], bie); out[k] = {"roc_auc": r["roc_auc"], "roc_auc_95": r["roc_auc_95_tarih_bootstrap"], "brier_beceri_skoru": r["brier_beceri_skoru"]}
        metr["hassasiyet_etiket_esigi"][str(es)] = out
        print(" eşik", es, out, flush=True)
    # ---- Nihai modeller (seçilen küme) ve JS test beklentileri
    for h in UFUKLAR:
        D, L = Lh[h]
        Cn, _ = cv_C(L, FE); nihai = egit(L[FE].values, L.y.values, Cn)
        sc = metr["adaylar"][str(h)][sec]["secilen_C"]
        kat = {}
        for b in BLOK_SIRA:
            te = L[L.blok == b]; trn = L[L.blok != b]; trn = trn[maske(trn, te.tarih.unique())]
            kat[b] = egit(trn[FE].values, trn.y.values, sc[b]); kat[b]["esik"] = float(trn.y.mean())
        metr["adaylar"][str(h)][sec]["nihai_katsayilar_standart"] = dict(zip(FE, [float(v) for v in nihai["coef"]])); metr["adaylar"][str(h)][sec]["nihai_C"] = Cn
        modeller[str(h)] = {"nihai": dict(dok(nihai), esik=float(L.y.mean())), "katlama": {b: dict(dok(M), esik=M["esik"]) for b, M in kat.items()},
                            "egitim": {"n": int(len(L)), "pozitif": int(L.y.sum()), "tarih": int(L.tarih.nunique()), "C_nihai": Cn}}
        X = D[FE].values.astype(float); ok = ~np.isnan(X[:, [i for i, k in enumerate(FE) if k not in IMP_ADAY]]).any(1); risk = [None] * len(D)
        for i in np.where(ok)[0]:
            b = BLOK.get(int(D.ay.iat[i])); M = kat[b] if b in kat else nihai
            risk[i] = float(tahmin(M, X[i:i + 1])[0])
        D["risk"] = risk
        sel = D.gozlendi.eq(1) | (D.tarih.dt.dayofyear % 7 == 0)
        beklenen[str(h)] = {f"{r.tarih:%Y-%m-%d}|{r.enlem}|{r.boylam}": round(r.risk, 12) for r in D[sel].itertuples() if r.risk is not None}
    metr["secilen_kume"] = sec
    model = {"surum": 3, "tur": "L2 lojistik regresyon (standartlaştırılmış girdiler); ufuk h = özellikler etiketten h gün önceki",
             "ozellikler": FE, "ozellik_adlari": {k: OZ_AD[k] for k in FE}, "doldur": [1 if k in IMP_ADAY else 0 for k in FE], "kume": sec,
             "kume_tanimlari": KUMELER, "etiket": "Sentinel-2 müsilaj alanı >= 0.5 km2 (0.25 derece hücre, uydu gözlenmiş)",
             "blok_ay": {str(k): v for k, v in BLOK.items()}, "ufuklar": modeller}
    json.dump(model, open(os.path.join(VERI, "model.json"), "w"), ensure_ascii=False)
    # Sayfa uyumu: ufuklar = seçilen kümenin metrikleri; ablasyon_ufuk0 = karşılaştırma
    ufuklar_sec = {str(h): metr["adaylar"][str(h)][sec] for h in UFUKLAR}
    met = {"surum": 3, "gorev": "Marmara 2021: 0.25 derece hücrede uydu ile müsilaj tespiti (>=0.5 km2) olasılığı",
           "dogrulama": f"Ay bloklarına göre dışarıda bırakma, +-{PURGE} gün arındırma, iç içe C seçimi, tarih-bootstrap GA ({NBOOT})",
           "onkayit": "docs/RAPOR.md bölüm 9 (egit_v3.py çalıştırılmadan önce commit edildi)",
           "secilen_kume": sec, "ufuklar": ufuklar_sec, "adaylar": metr["adaylar"], "secim": metr["secim"], "nested": metr["nested"],
           "karsilastirma_ufuk0": metr["karsilastirma"], "ablasyon_ufuk0": {"yalniz_sst": metr["karsilastirma"]["yalniz_sst"], "yalniz_ruzgar": metr["karsilastirma"]["yalniz_ruzgar"]},
           "hassasiyet_etiket_esigi": metr["hassasiyet_etiket_esigi"],
           "uyari": "Tek bir müsilaj olayı (2021) ve tek deniz; etiketler otomatik sınıflandırma çıktısıdır; sonuçlar tahmin yeteneğini kanıtlamaz."}
    json.dump(met, open(os.path.join(VERI, "model_metrikleri.json"), "w"), ensure_ascii=False, indent=1)
    json.dump(beklenen, open(os.path.join(VERI, "test_beklenen.json"), "w"))
    print("bitti", round(time.time() - t0), "sn; seçilen", sec)
