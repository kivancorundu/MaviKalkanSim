"""Müsilaj tespit riski modeli (L2 düzenlemeli lojistik regresyon) - Marmara 2021.
Etiket: o tarihte uydu ile 'gözlenen' 0.25 derece hücrede Sentinel-2 müsilaj alanı >= 0.5 km2 (y=1).
Ufuklar: h gün. h=0: aynı gün özellikleri; h=1,2,3: etiketten h gün ÖNCEKİ özelliklerle tahmin (24/48/72 saat).
Doğrulama: ay bloklarına göre dışarıda bırakma, test tarihlerinin +-7 gün komşuluğundaki eğitim satırları atılır.
C seçimi her dış katlamada iç içe blok-çapraz doğrulama ile yapılır.
Çıktılar: data/model_metrikleri.json, data/model.json, data/test_beklenen.json"""
import os, sys, json
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, brier_score_loss, log_loss
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

OZ = ["sst", "anom", "sst_d7", "anom7", "ruzgar3", "ruzgar7", "hava3", "basinc3"]
OZ_AD = {"sst": "Yüzey sıcaklığı (OISST)", "anom": "SST anomalisi, 1971-2000'e göre (OISST)", "sst_d7": "SST 7 günlük değişim (OISST)",
         "anom7": "SST anomalisi 7 gün ort. (OISST)", "ruzgar3": "Rüzgâr hızı 3 gün ort. (GSOD)", "ruzgar7": "Rüzgâr hızı 7 gün ort. (GSOD)",
         "hava3": "Hava sıcaklığı 3 gün ort. (GSOD)", "basinc3": "Deniz seviyesi basıncı 3 gün ort. (GSOD)"}
CGRID = [0.01, 0.03, 0.1, 0.3, 1.0, 3.0]
PURGE = 7
SEED = 12345
UFUKLAR = [0, 1, 2, 3]
BLOK = {1: "Oca-Şub", 2: "Oca-Şub", 4: "Nis", 5: "May", 6: "Haz", 7: "Tem"}
bloklar = ["Oca-Şub", "Nis", "May", "Haz", "Tem"]

D0 = pd.read_csv(os.path.join(VERI, "ozellikler_marmara.csv"), parse_dates=["tarih"])
D0 = D0.sort_values(["enlem", "boylam", "tarih"]).reset_index(drop=True)
D0["ay"] = D0.tarih.dt.month

def egit(X, y, C):
    mu = X.mean(0); sd = X.std(0); sd[sd == 0] = 1
    m = LogisticRegression(C=C, solver="lbfgs", max_iter=5000).fit((X - mu) / sd, y)
    return {"mu": mu, "sd": sd, "coef": m.coef_[0], "b": float(m.intercept_[0]), "C": C}
def tahmin(M, X):
    z = ((X - M["mu"]) / M["sd"]) @ M["coef"] + M["b"]
    return 1 / (1 + np.exp(-z))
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
    L["p"] = np.nan; L["p_taban"] = np.nan; secilen = {}
    for b in bloklar:
        te = L[L.blok == b]; trn = L[L.blok != b]; trn = trn[maske(trn, te.tarih.unique())]
        C, _ = cv_C(trn, feats); M = egit(trn[feats].values, trn.y.values, C); secilen[b] = C
        L.loc[te.index, "p"] = tahmin(M, te[feats].values); L.loc[te.index, "p_taban"] = trn.y.mean()
    return secilen
def boot_auc(L, n=2000):
    rng = np.random.default_rng(SEED); gun = L.tarih.unique(); grp = {g: L[L.tarih == g] for g in gun}; out = []
    for _ in range(n):
        s = pd.concat([grp[g] for g in rng.choice(gun, len(gun))])
        if s.y.nunique() < 2: continue
        out.append(roc_auc_score(s.y, s.p))
    return [float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))]
def ozet(L, feats):
    secilen = dis_cv(L, feats); p = L.p.values; y = L.y.values; pb = L.p_taban.values
    r = {"ozellikler": feats, "secilen_C": secilen, "n": int(len(L)), "pozitif": int(y.sum()), "tarih_sayisi": int(L.tarih.nunique())}
    r["roc_auc"] = float(roc_auc_score(y, p)); r["roc_auc_95_tarih_bootstrap"] = boot_auc(L)
    r["brier"] = float(brier_score_loss(y, p)); r["brier_taban_oran"] = float(brier_score_loss(y, pb))
    r["brier_beceri_skoru"] = float(1 - r["brier"] / r["brier_taban_oran"])
    r["logloss"] = float(log_loss(y, np.clip(p, 1e-6, 1 - 1e-6))); r["logloss_taban_oran"] = float(log_loss(y, np.clip(pb, 1e-6, 1 - 1e-6)))
    uy = p > pb
    tp = int((uy & (y == 1)).sum()); fp = int((uy & (y == 0)).sum()); fn = int((~uy & (y == 1)).sum()); tn = int((~uy & (y == 0)).sum())
    r["karisiklik_matrisi_esik_taban_oran"] = {"TP": tp, "FP": fp, "FN": fn, "TN": tn}
    r["precision"] = tp / (tp + fp) if tp + fp else None; r["recall"] = tp / (tp + fn) if tp + fn else None
    r["taban_hep_negatif"] = {"dogruluk": float(1 - y.mean()), "recall": 0.0}
    r["blok_bazli"] = {}
    for b in bloklar:
        s = L[L.blok == b]
        r["blok_bazli"][b] = {"n": int(len(s)), "pozitif": int(s.y.sum()), "tarih": int(s.tarih.nunique()),
            "roc_auc": float(roc_auc_score(s.y, s.p)) if s.y.nunique() > 1 else None,
            "brier": float(brier_score_loss(s.y, s.p)), "brier_taban": float(brier_score_loss(s.y, s.p_taban))}
    return r
def dok(M): return {"mu": M["mu"].tolist(), "sd": M["sd"].tolist(), "coef": M["coef"].tolist(), "b": M["b"], "C": M["C"]}

metr = {}; modeller = {}; beklenen = {}
for h in UFUKLAR:
    D = D0.copy()
    if h:
        g = D.groupby(["enlem", "boylam"])
        for k in OZ: D[k] = g[k].shift(h)       # t günündeki etiket için t-h günündeki özellikler
    D["blok"] = D.ay.map(BLOK)
    L = D[D.gozlendi == 1].dropna(subset=OZ).reset_index(drop=True); L["y"] = L.y.astype(int)
    res = ozet(L, OZ)
    if h == 0:
        a = L.copy(); res_sst = ozet(a, ["sst"]); a = L.copy(); res_ruz = ozet(a, ["ruzgar3", "ruzgar7"])
        res = ozet(L, OZ)  # L.p yeniden dolduruldu
    Cn, _ = cv_C(L, OZ); nihai = egit(L[OZ].values, L.y.values, Cn)
    kat = {}
    for b in bloklar:
        te = L[L.blok == b]; trn = L[L.blok != b]; trn = trn[maske(trn, te.tarih.unique())]
        kat[b] = egit(trn[OZ].values, trn.y.values, res["secilen_C"][b]); kat[b]["esik"] = float(trn.y.mean())
    res["nihai_katsayilar_standart"] = dict(zip(OZ, [float(v) for v in nihai["coef"]])); res["nihai_C"] = Cn
    metr[str(h)] = res
    modeller[str(h)] = {"nihai": dict(dok(nihai), esik=float(L.y.mean())), "katlama": {b: dict(dok(M), esik=M["esik"]) for b, M in kat.items()},
                        "egitim": {"n": int(len(L)), "pozitif": int(L.y.sum()), "tarih": int(L.tarih.nunique()), "C_nihai": Cn}}
    # Beklenen risk (JS testi için): etiketli ay bloğu varsa o bloğu görmeyen katlama modeli, yoksa nihai model
    X = D[OZ].values.astype(float); ok = ~np.isnan(X).any(1); risk = [None] * len(D)
    for i in np.where(ok)[0]:
        b = BLOK.get(int(D.ay.iat[i])); M = kat[b] if b in kat else nihai
        risk[i] = float(tahmin(M, X[i:i + 1])[0])
    D["risk"] = risk
    # Dosya boyutunu sınırlamak için yalnızca uydu-gözlenmiş satırlar + her 7. tarih
    sec = D.gozlendi.eq(1) | (D.tarih.dt.dayofyear % 7 == 0)
    beklenen[str(h)] = {f"{r.tarih:%Y-%m-%d}|{r.enlem}|{r.boylam}": round(r.risk, 12) for r in D[sec].itertuples() if r.risk is not None}
    print("ufuk", h, "n", len(L), "poz", int(L.y.sum()), "AUC %.3f" % res["roc_auc"], "CI", [round(x, 3) for x in res["roc_auc_95_tarih_bootstrap"]], "BSS %.3f" % res["brier_beceri_skoru"], flush=True)

model = {"surum": 2, "tur": "L2 lojistik regresyon (standartlaştırılmış girdiler); ufuk h = özellikler etiketten h gün önceki",
         "ozellikler": OZ, "ozellik_adlari": OZ_AD, "etiket": "Sentinel-2 müsilaj alanı >= 0.5 km2 (0.25 derece hücre, uydu gözlenmiş)",
         "blok_ay": {str(k): v for k, v in BLOK.items()}, "ufuklar": modeller}
json.dump(model, open(os.path.join(VERI, "model.json"), "w"), ensure_ascii=False)
met = {"gorev": "Marmara 2021: 0.25 derece hücrede uydu ile müsilaj tespiti (>=0.5 km2) olasılığı",
       "dogrulama": f"Ay bloklarına göre dışarıda bırakma, +-{PURGE} gün arındırma, iç içe C seçimi, tarih-bootstrap GA (2000)",
       "ufuklar": metr, "ablasyon_ufuk0": {"yalniz_sst": res_sst, "yalniz_ruzgar": res_ruz},
       "uyari": "Tek bir müsilaj olayı (2021) ve tek deniz; etiketler otomatik sınıflandırma çıktısıdır; sonuçlar tahmin yeteneğini kanıtlamaz."}
json.dump(met, open(os.path.join(VERI, "model_metrikleri.json"), "w"), ensure_ascii=False, indent=1)
json.dump(beklenen, open(os.path.join(VERI, "test_beklenen.json"), "w"))
for k in ["yalniz_sst", "yalniz_ruzgar"]:
    r = met["ablasyon_ufuk0"][k]; print(k, "AUC %.3f" % r["roc_auc"], "BSS %.3f" % r["brier_beceri_skoru"])
