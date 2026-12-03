"""Tur 4: iki olay (Marmara 2021 'M', Kuzey Adriyatik 2024 'A'), önceden kayıtlı deneyler E1 (Marmara içi seçim), E2 (olaylar arası aktarım), E3 (havuzlu eğitim), aile ablasyonu.
Kurallar: docs/RAPOR.md bölüm 17 (bu betik önceden kayıttan SONRA yazıldı ve çalıştırıldı; kural, ızgara ve tanımlar sonuçlara bakılarak değiştirilmedi).
Çıktı: data/model_metrikleri_v5.json. E1'de yeni bir küme seçilmezse data/model.json DEĞİŞMEZ (bu betik model.json yazmaz)."""
import os, sys, json, time
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score, brier_score_loss, log_loss
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from egit_v3 import egit, tahmin, dis_cv, satir_ll, boot_idx, metrikler, CGRID, PURGE, SEED, NBOOT, BLOK, BLOK_SIRA, ESIK_MIN_IYILESME
from egit_v4 import fark_ozet

# ---------------------------------------------------------------- tanımlar (bölüm 17)
FAM = {"O": ["sst", "anom", "sst_d7", "anom7"], "EW": ["era_w3", "era_w7", "era_calm7"], "ET": ["era_t3", "era_msl3"], "ER": ["era_rad7"], "AE": ["pw_aod3"],
       "PR": ["yag7", "yag30"], "MU": ["mur_grad3", "mur_std3"], "CH": ["chl7n"], "OP": ["poc7n", "kd7n", "nflh7n"], "CC": ["cci_chl7", "cci_adg7", "cci_bbp7"]}
G = ["ruzgar3", "ruzgar7", "hava3", "basinc3"]
def U(*ks): return [f for k in ks for f in FAM[k]]
A = FAM["O"] + G
KUM_E1 = {"A": A,
          "X1": FAM["O"] + ["era_w3", "era_w7", "era_t3", "era_msl3"],
          "X2": A + ["era_calm7", "era_rad7"],
          "X3": A + FAM["AE"],
          "X4": A + FAM["MU"],
          "X5": A + FAM["CH"] + FAM["OP"],
          "X6": A + FAM["CC"],
          "X7": A + ["era_calm7", "era_rad7", "pw_aod3"] + U("MU", "CH", "OP", "CC", "PR")}
S1 = U("O", "EW", "ET")
SETS = {"S0": U("O"), "S1": S1, "S2": S1 + U("ER"), "S3": S1 + U("PR"), "S4": S1 + U("AE"), "S5": S1 + U("MU"), "S6": S1 + U("CH", "OP"), "S7": S1 + U("CC"),
        "S8": U("O", "EW", "ET", "ER", "PR", "AE", "MU", "CH", "OP", "CC")}
for f in FAM:
    SETS["yalniz_" + f] = FAM[f]
    SETS["cikar_" + f] = [x for x in SETS["S8"] if x not in FAM[f]]
IMP = set(U("MU", "CH", "OP", "CC"))                 # eğitim ortalamasıyla doldurulabilen (eksik olabilen) özellikler
ZORUNLU = [k for k in SETS["S8"] if k not in IMP]
YUZ_E1 = 0.7; YUZ_E2 = (0.5, 99.5); YUZ_E3 = (1.25, 98.75)
E1_ESIK = ESIK_MIN_IYILESME
A_BLOK = {"2024-06-01": "A1", "2024-06-06": "A1", "2024-06-16": "A1", "2024-06-18": "A2", "2024-06-28": "A2", "2024-07-06": "A3", "2024-07-08": "A3", "2024-07-11": "A3", "2024-07-13": "A3", "2024-07-16": "A3", "2024-07-18": "A3",
          "2024-07-21": "A4", "2024-07-23": "A4", "2024-07-26": "A4", "2024-07-28": "A4", "2024-07-31": "A4"}

# ---------------------------------------------------------------- veri
T3 = pd.read_csv(os.path.join(VERI, "ozellikler_marmara_tur3.csv"), parse_dates=["tarih"])
T4 = pd.read_csv(os.path.join(VERI, "ozellikler_tur4.csv"), parse_dates=["tarih"])
yeni = [c for c in T4.columns if c not in ("olay", "tarih", "enlem", "boylam", "gozlendi", "y", "alan_km2", "yama", "muc_yama", "era_grid_lat", "era_grid_lon", "sst", "anom", "sst_d7", "anom7")]
DM = T3[["tarih", "enlem", "boylam", "gozlendi", "musilaj_km2", "sst", "anom", "sst_d7", "anom7"] + G].merge(T4[T4.olay == "M2021"][["tarih", "enlem", "boylam"] + yeni], on=["tarih", "enlem", "boylam"], how="left")
DM["olay"] = "M"; DM["y"] = np.where(DM.gozlendi == 1, (DM.musilaj_km2 >= 0.5).astype(int), np.nan); DM["blok"] = DM.tarih.dt.month.map(BLOK)
# E2/E3 için ortak tablo (O sütunları T4'ten): Marmara
DM4 = T4[T4.olay == "M2021"].copy(); DM4["olay"] = "M"; DM4["blok"] = DM4.tarih.dt.month.map(BLOK)
DA = T4[T4.olay == "A2024"].copy(); DA["olay"] = "A"; DA["blok"] = DA.tarih.dt.strftime("%Y-%m-%d").map(A_BLOK)
def etiketli(D, zorunlu, sira=("enlem", "boylam", "tarih")):
    L = D[D.gozlendi == 1].dropna(subset=zorunlu).sort_values(list(sira)).reset_index(drop=True); L["y"] = L.y.astype(int); return L
LM_E1 = etiketli(DM, ZORUNLU + G)                      # Marmara E1: tur 3 ile aynı 297 satır, aynı sıralama (tarih-bootstrap'in yeniden üretilmesi için)
LM = etiketli(DM4, ZORUNLU); LA = etiketli(DA, ZORUNLU)  # E2/E3 ortak satırlar
for L in (LM, LA): L["olay_A"] = (L.olay == "A").astype(float)

# ---------------------------------------------------------------- genelleştirilmiş eğitim/doğrulama (olay duyarlı arındırma)
def keep_mask(trn, te):
    keep = np.ones(len(trn), bool); t = trn.tarih.values
    for ev, g in te.groupby("olay"):
        sel = trn.olay.values == ev
        for td in g.tarih.unique(): keep &= ~(sel & (np.abs((t - np.datetime64(td, "ns")) / np.timedelta64(1, "D")) <= PURGE))
    return keep
def cv_C2(trn, feats):
    sk = {}
    for C in CGRID:
        loss = []
        for b in trn.blok.unique():
            te = trn[trn.blok == b]; tr = trn[(trn.blok != b) & keep_mask(trn, te)]
            if tr.y.nunique() < 2 or len(tr) < 20: continue
            M = egit(tr[feats].values, tr.y.values, C); p = np.clip(tahmin(M, te[feats].values), 1e-6, 1 - 1e-6)
            loss.append(log_loss(te.y, p, labels=[0, 1]) * len(te))
        sk[C] = sum(loss) / len(trn) if loss else 9
    return min(sk, key=sk.get)
def fit_C(trn, feats): C = cv_C2(trn, feats); return egit(trn[feats].values, trn.y.values, C), C
def rf_fit(trn, feats):
    mu = np.nanmean(trn[feats].values, 0); X = np.where(np.isnan(trn[feats].values), mu, trn[feats].values)
    return RandomForestClassifier(n_estimators=300, min_samples_leaf=5, random_state=SEED, n_jobs=1).fit(X, trn.y.values), mu
def rf_pred(R, te, feats): m, mu = R; X = np.where(np.isnan(te[feats].values), mu, te[feats].values); return m.predict_proba(X)[:, 1]
def auc_boot(y, p, bi): return np.array([roc_auc_score(y[i], p[i]) for i in bi if len(np.unique(y[i])) > 1])
def bss_f(y, p, pb, i): return 1 - brier_score_loss(y[i], p[i]) / brier_score_loss(y[i], pb[i])
def ozet(L, p, pb, bi, ad=""):
    y = L.y.values; al = np.arange(len(y)); ab = auc_boot(y, p, bi); bs = [bss_f(y, p, pb, i) for i in bi]
    return {"n": int(len(y)), "pozitif": int(y.sum()), "auc": float(roc_auc_score(y, p)), "auc95": [float(np.percentile(ab, 2.5)), float(np.percentile(ab, 97.5))], "auc99": [float(np.percentile(ab, YUZ_E2[0])), float(np.percentile(ab, YUZ_E2[1]))],
            "auc975": [float(np.percentile(ab, YUZ_E3[0])), float(np.percentile(ab, YUZ_E3[1]))], "brier": float(brier_score_loss(y, p)), "brier_taban": float(brier_score_loss(y, pb)), "bss": float(bss_f(y, p, pb, al)), "bss95": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
            "logloss": float(log_loss(y, np.clip(p, 1e-6, 1 - 1e-6)))}
def diff(L, p1, pb1, p0, pb0, bi, lo_hi=(2.5, 97.5)):
    y = L.y.values; da = np.array([roc_auc_score(y[i], p1[i]) - roc_auc_score(y[i], p0[i]) for i in bi if len(np.unique(y[i])) > 1]); al = np.arange(len(y))
    db = np.array([bss_f(y, p1, pb1, i) - bss_f(y, p0, pb0, i) for i in bi])
    return {"dAUC": float(roc_auc_score(y, p1) - roc_auc_score(y, p0)), "dAUC_ci": [float(np.percentile(da, lo_hi[0])), float(np.percentile(da, lo_hi[1]))], "dBSS": float(bss_f(y, p1, pb1, al) - bss_f(y, p0, pb0, al)), "dBSS_ci": [float(np.percentile(db, lo_hi[0])), float(np.percentile(db, lo_hi[1]))]}

def icinde(L, feats):
    """Aynı olay içinde blok dışarıda bırakma: p, p_taban, seçilen C."""
    p = np.full(len(L), np.nan); pb = np.full(len(L), np.nan); Cs = {}
    for b in L.blok.unique():
        te = L[L.blok == b]; trn = L[(L.blok != b)]; trn = trn[keep_mask(trn, te)]
        M, C = fit_C(trn, feats); p[te.index] = tahmin(M, te[feats].values); pb[te.index] = trn.y.mean(); Cs[b] = C
    return p, pb, Cs
def capraz(Ltr, Lte, feats):
    M, C = fit_C(Ltr, feats); return tahmin(M, Lte[feats].values), np.full(len(Lte), Ltr.y.mean()), C
def havuz(Lm, La, feats, gosterge):
    """İki olaylı havuz: her blok dışarıda; eğitim = diğer tüm bloklar (iki olay). Dönüş: Lm ve La için p, p_taban."""
    P = pd.concat([Lm, La], ignore_index=True); f = feats + (["olay_A"] if gosterge else [])
    p = np.full(len(P), np.nan); pb = np.full(len(P), np.nan)
    for b in P.blok.unique():
        te = P[P.blok == b]; trn = P[P.blok != b]; trn = trn[keep_mask(trn, te)]
        M, C = fit_C(trn, f); p[te.index] = tahmin(M, te[f].values); pb[te.index] = trn.y.mean()
    nm = len(Lm); return (p[:nm], pb[:nm]), (p[nm:], pb[nm:])

# ---------------------------------------------------------------- E1 seçim kuralı (bölüm 17)
def secim_e1(L, tablo, bi_idx, adaylar):
    ll = {k: float(np.mean(satir_ll(L.y.values, tablo[k]["p"]))) for k in tablo}
    en_iyi = min([k for k in adaylar if k != "A"], key=lambda k: ll[k])
    fs = satir_ll(L.y.values, tablo["A"]["p"]) - satir_ll(L.y.values, tablo[en_iyi]["p"]); fb = [float(fs[i].mean()) for i in bi_idx]; fark = float(fs.mean()); alt = float(np.percentile(fb, YUZ_E1))
    return {"ll": ll, "en_iyi_aday": en_iyi, "ll_A_eksi_ll_aday": fark, "fark_yuzdelik_0_7": alt, "fark_90": [float(np.percentile(fb, 5)), float(np.percentile(fb, 95))], "secilen": en_iyi if (fark >= E1_ESIK and alt > 0) else "A"}
def ic_ic_e1(Ltrn):
    tablo = {}
    for k, f in KUM_E1.items():
        Lk = Ltrn.copy().reset_index(drop=True); dis_cv(Lk, f); tablo[k] = {"p": Lk.p.values}
    return secim_e1(Ltrn.reset_index(drop=True), tablo, boot_idx(Ltrn.reset_index(drop=True), n=300, seed=SEED + 1), list(KUM_E1))

if __name__ == "__main__":
    t0 = time.time(); R = {"surum": 5, "onkayit": "docs/RAPOR.md bölüm 17", "satirlar": {"E1_marmara": int(len(LM_E1)), "E2_marmara": int(len(LM)), "E2_adriyatik": int(len(LA))}}
    R["etiket"] = {"marmara": {"n": int(len(LM)), "pozitif": int(LM.y.sum()), "tarih": int(LM.tarih.nunique()), "taban_oran": float(LM.y.mean())},
                   "adriyatik": {"n": int(len(LA)), "pozitif": int(LA.y.sum()), "tarih": int(LA.tarih.nunique()), "taban_oran": float(LA.y.mean()), "hucre": int(LA.groupby(["enlem", "boylam"]).ngroups)}}
    print("satırlar", R["satirlar"], R["etiket"], flush=True)
    # ================= E1: Marmara içi seçim =================
    L = LM_E1.copy(); bi = boot_idx(L); tablo = {}; E1 = {"adaylar": {}}
    for k, f in KUM_E1.items():
        Lk = L.copy(); sc = dis_cv(Lk, f); r = metrikler(Lk, sc, f, bi); E1["adaylar"][k] = r; tablo[k] = {"p": Lk.p.values.copy(), "p_taban": Lk.p_taban.values.copy()}
        print(f"E1 {k} n={len(L)} AUC {r['roc_auc']:.3f} {np.round(r['roc_auc_95_tarih_bootstrap'], 3)} BSS {r['brier_beceri_skoru']:+.3f} LL {r['logloss']:.4f} ({time.time()-t0:.0f}s)", flush=True)
    sk = secim_e1(L, tablo, bi, list(KUM_E1)); E1["secim"] = sk; yv = L.y.values
    E1["fark_en_iyi_aday"] = dict(kume=sk["en_iyi_aday"], **fark_ozet(yv, tablo[sk["en_iyi_aday"]]["p"], tablo[sk["en_iyi_aday"]]["p_taban"], tablo["A"]["p"], tablo["A"]["p_taban"], bi))
    E1["tum_adaylar_fark"] = {k: fark_ozet(yv, tablo[k]["p"], tablo[k]["p_taban"], tablo["A"]["p"], tablo["A"]["p_taban"], bi) for k in KUM_E1 if k != "A"}
    print("E1 seçim:", sk["secilen"], "en iyi aday", sk["en_iyi_aday"], "ΔLL", round(sk["ll_A_eksi_ll_aday"], 4), "alt %0,7", round(sk["fark_yuzdelik_0_7"], 4), flush=True)
    pn = np.full(len(L), np.nan); pbn = np.full(len(L), np.nan); secimler = {}
    for b in BLOK_SIRA:
        te = L[L.blok == b]; trn = L[L.blok != b]; trn = trn[keep_mask(trn.assign(olay="M"), te.assign(olay="M"))]
        if not len(te): continue
        s_in = ic_ic_e1(trn); secimler[b] = {"secilen": s_in["secilen"], "en_iyi_aday": s_in["en_iyi_aday"], "ll_A_eksi_ll_aday": s_in["ll_A_eksi_ll_aday"]}
        f = KUM_E1[s_in["secilen"]]; M, C = fit_C(trn.assign(olay="M"), f); pn[te.index] = tahmin(M, te[f].values); pbn[te.index] = trn.y.mean()
    Ln = L.copy(); Ln["p"] = pn; Ln["p_taban"] = pbn; rn = metrikler(Ln, {b: secimler[b]["secilen"] for b in secimler}, "iç içe", bi); rn["blok_secimleri"] = secimler
    rn["fark_A"] = fark_ozet(yv, pn, pbn, tablo["A"]["p"], tablo["A"]["p_taban"], bi); E1["nested"] = rn
    print(f"E1 iç içe: {({b: v['secilen'] for b, v in secimler.items()})} AUC {rn['roc_auc']:.3f} {np.round(rn['roc_auc_95_tarih_bootstrap'], 3)} BSS {rn['brier_beceri_skoru']:+.3f} ({time.time()-t0:.0f}s)", flush=True)
    R["E1"] = E1
    # ================= ortak kontrol: taban ve kalıcılık =================
    def kaliciilik(Lev, Lall_full):
        out = []; Lv = Lall_full[Lall_full.gozlendi == 1]
        for r in Lev.itertuples():
            h = Lv[(Lv.enlem == r.enlem) & (Lv.boylam == r.boylam) & (Lv.tarih < r.tarih) & (Lv.tarih >= r.tarih - pd.Timedelta(days=21))].sort_values("tarih")
            out.append(float(h.y.iloc[-1]) if len(h) else np.nan)
        return np.array(out)
    R["taban"] = {}
    for ad, Lev, Dfull in (("marmara", LM, DM4.assign(y=lambda d: d.y)), ("adriyatik", LA, DA)):
        pr = kaliciilik(Lev, Dfull); ok = ~np.isnan(pr); b = boot_idx(Lev); y = Lev.y.values
        ab = [roc_auc_score(y[i][ok[i]], pr[i][ok[i]]) for i in b if len(np.unique(y[i][ok[i]])) > 1]
        R["taban"][ad] = {"kalicilik_n": int(ok.sum()), "kalicilik_auc": float(roc_auc_score(y[ok], pr[ok])) if len(np.unique(y[ok])) > 1 else None,
                          "kalicilik_auc95": [float(np.percentile(ab, 2.5)), float(np.percentile(ab, 97.5))], "taban_oran": float(y.mean()), "kalicilik_dogruluk": float((pr[ok] == y[ok]).mean())}
        print("taban", ad, R["taban"][ad], flush=True)
    # ================= tek değişkenli AUC (iki olay) =================
    uni = {}
    for f in SETS["S8"] + G:
        row = {}
        for ad, Lev in (("M", LM_E1 if f in G else LM), ("A", LA)):
            if f not in Lev or Lev[f].notna().sum() < 20 or Lev.loc[Lev[f].notna(), "y"].nunique() < 2: continue
            x = Lev[Lev[f].notna()].reset_index(drop=True); b = boot_idx(x, n=1000); a = auc_boot(x.y.values, x[f].values, b)
            row[ad] = {"auc": float(roc_auc_score(x.y, x[f])), "ci95": [float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))], "n": int(len(x))}
        uni[f] = row
    R["tek_degisken"] = uni
    # ================= E2 / E3 / ablasyon =================
    bM = boot_idx(LM); bA = boot_idx(LA); R["E2"] = {}; R["E1_ic_M"] = {}; R["E1_ic_A"] = {}; R["E3"] = {}; P = {}
    for ad, f in SETS.items():
        # içeride (aynı olay blok dışarıda)
        pM, pbM, cM = icinde(LM, f); R["E1_ic_M"][ad] = ozet(LM, pM, pbM, bM)
        pA, pbA, cA = icinde(LA, f); R["E1_ic_A"][ad] = ozet(LA, pA, pbA, bA)
        # çapraz
        pMA, pbMA, c1 = capraz(LM, LA, f); pAM, pbAM, c2 = capraz(LA, LM, f)
        R["E2"][ad] = {"M_to_A": dict(ozet(LA, pMA, pbMA, bA), C=c1), "A_to_M": dict(ozet(LM, pAM, pbAM, bM), C=c2),
                       "aktarilabilir": bool(roc_auc_score(LA.y, pMA) > 0 and np.percentile(auc_boot(LA.y.values, pMA, bA), YUZ_E2[0]) > 0.5 and np.percentile(auc_boot(LM.y.values, pAM, bM), YUZ_E2[0]) > 0.5)}
        # havuz
        (hM, hbM), (hA, hbA) = havuz(LM, LA, f, False); (iM, ibM), (iA, ibA) = havuz(LM, LA, f, True)
        R["E3"][ad] = {"havuz_M": ozet(LM, hM, hbM, bM), "havuz_A": ozet(LA, hA, hbA, bA), "havuz_gosterge_M": ozet(LM, iM, ibM, bM), "havuz_gosterge_A": ozet(LA, iA, ibA, bA),
                       "fark_havuz_M": diff(LM, hM, hbM, pM, pbM, bM, YUZ_E3), "fark_havuz_A": diff(LA, hA, hbA, pA, pbA, bA, YUZ_E3),
                       "fark_gosterge_M": diff(LM, iM, ibM, pM, pbM, bM, YUZ_E3), "fark_gosterge_A": diff(LA, iA, ibA, pA, pbA, bA, YUZ_E3)}
        P[ad] = {"pM": pM, "pbM": pbM, "pA": pA, "pbA": pbA, "pMA": pMA, "pbMA": pbMA, "pAM": pAM, "pbAM": pbAM, "hM": hM, "hbM": hbM, "hA": hA, "hbA": hbA}
        e = R["E2"][ad]; print(f"{ad:12s} içeM {R['E1_ic_M'][ad]['auc']:.3f} içeA {R['E1_ic_A'][ad]['auc']:.3f} | M→A {e['M_to_A']['auc']:.3f} {np.round(e['M_to_A']['auc99'], 2)} A→M {e['A_to_M']['auc']:.3f} {np.round(e['A_to_M']['auc99'], 2)} akt={e['aktarilabilir']} | havuzM {R['E3'][ad]['havuz_M']['auc']:.3f} havuzA {R['E3'][ad]['havuz_A']['auc']:.3f} ({time.time()-t0:.0f}s)", flush=True)
    # ablasyon: S8'e göre ΔAUC (eşleşik)
    R["ablasyon"] = {}
    for f in FAM:
        s_c = "cikar_" + f; R["ablasyon"][f] = {}
        for ad, kok, (L1, b1) in (("M_ic", "pM", (LM, bM)), ("A_ic", "pA", (LA, bA))):
            pb = "pb" + kok[1:]; R["ablasyon"][f][ad] = {"cikar_dAUC": diff(L1, P[s_c][kok], P[s_c][pb], P["S8"][kok], P["S8"][pb], b1), "yalniz_auc": R["E1_ic_" + ad[0]][("yalniz_" + f)]["auc"]}
        R["ablasyon"][f]["M_to_A"] = {"cikar_dAUC": diff(LA, P[s_c]["pMA"], P[s_c]["pbMA"], P["S8"]["pMA"], P["S8"]["pbMA"], bA), "yalniz_auc": R["E2"]["yalniz_" + f]["M_to_A"]["auc"]}
        R["ablasyon"][f]["A_to_M"] = {"cikar_dAUC": diff(LM, P[s_c]["pAM"], P[s_c]["pbAM"], P["S8"]["pAM"], P["S8"]["pbAM"], bM), "yalniz_auc": R["E2"]["yalniz_" + f]["A_to_M"]["auc"]}
        R["ablasyon"][f]["havuz_M"] = {"cikar_dAUC": diff(LM, P[s_c]["hM"], P[s_c]["hbM"], P["S8"]["hM"], P["S8"]["hbM"], bM), "yalniz_auc": R["E3"]["yalniz_" + f]["havuz_M"]["auc"]}
        R["ablasyon"][f]["havuz_A"] = {"cikar_dAUC": diff(LA, P[s_c]["hA"], P[s_c]["hbA"], P["S8"]["hA"], P["S8"]["hbA"], bA), "yalniz_auc": R["E3"]["yalniz_" + f]["havuz_A"]["auc"]}
    # rastgele orman (bilgi): S8 girdileri
    f = SETS["S8"]; rf = {}
    p = np.full(len(LM), np.nan); pb = np.full(len(LM), np.nan)
    for b in LM.blok.unique():
        te = LM[LM.blok == b]; trn = LM[LM.blok != b]; trn = trn[keep_mask(trn, te)]; p[te.index] = rf_pred(rf_fit(trn, f), te, f); pb[te.index] = trn.y.mean()
    rf["M_ic"] = ozet(LM, p, pb, bM)
    p = np.full(len(LA), np.nan); pb = np.full(len(LA), np.nan)
    for b in LA.blok.unique():
        te = LA[LA.blok == b]; trn = LA[LA.blok != b]; trn = trn[keep_mask(trn, te)]; p[te.index] = rf_pred(rf_fit(trn, f), te, f); pb[te.index] = trn.y.mean()
    rf["A_ic"] = ozet(LA, p, pb, bA)
    rf["M_to_A"] = ozet(LA, rf_pred(rf_fit(LM, f), LA, f), np.full(len(LA), LM.y.mean()), bA); rf["A_to_M"] = ozet(LM, rf_pred(rf_fit(LA, f), LM, f), np.full(len(LM), LA.y.mean()), bM)
    R["rastgele_orman_S8"] = rf; print("RF", {k: round(v["auc"], 3) for k, v in rf.items()}, flush=True)
    # Adriyatik etiket duyarlılığı (bilgi)
    ham = pd.read_csv(os.path.join(VERI, "adriyatik_hucre_gunluk.csv"), parse_dates=["tarih"]); R["duyarlilik_adriyatik"] = {}
    for ad, fn in (("en_az_3_yama", lambda d: d[d.yama >= 3].assign(y2=lambda x: x.y)), ("oran_025", lambda d: d.assign(y2=lambda x: (x.muc_yama / x.yama >= 0.25).astype(int)))):
        e = fn(ham)[["tarih", "enlem", "boylam", "y2"]]; La2 = LA.merge(e, on=["tarih", "enlem", "boylam"], how="inner"); La2["y"] = La2.y2.astype(int); La2 = La2.drop(columns="y2").reset_index(drop=True)
        if La2.y.nunique() < 2: continue
        b2 = boot_idx(La2); out = {"n": int(len(La2)), "pozitif": int(La2.y.sum())}
        for k in ("S1", "S8"):
            pMA, pbMA, _ = capraz(LM, La2, SETS[k]); pAM, pbAM, _ = capraz(La2, LM, SETS[k]); out[k] = {"M_to_A": ozet(La2, pMA, pbMA, b2), "A_to_M_auc": float(roc_auc_score(LM.y, pAM))}
        R["duyarlilik_adriyatik"][ad] = out; print("duyarlılık", ad, out["n"], out["pozitif"], {k: (round(out[k]["M_to_A"]["auc"], 3), round(out[k]["A_to_M_auc"], 3)) for k in ("S1", "S8")}, flush=True)
    json.dump(R, open(os.path.join(VERI, "model_metrikleri_v5.json"), "w"), ensure_ascii=False, indent=1)
    print("bitti", round(time.time() - t0), "sn", flush=True)
