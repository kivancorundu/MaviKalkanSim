"""Tur 3: müsilaj tespit riski modeli (L2 lojistik regresyon) - aday özellik kümeleri A/W/V/K/Y/Z, önceden kayıtlı seçim kuralı (docs/RAPOR.md bölüm 13).
Etiket: Marmara 2021, uydu ile gözlenen 0,25 derece hücrede Sentinel-2 müsilaj alanı >= 0,5 km2 (tek olay, 297 hücre-gün, 59 pozitif, 19 tarih).
Doğrulama: ay bloklarına göre dışarıda bırakma, +-7 gün arındırma, C iç içe blok-çapraz doğrulama, tarih-bootstrap GA (2000, tohum 12345).
Seçim (h=0): LL_A - LL_S* >= 0,01 VE eşleşik tarih-bootstrap %1'inci yüzdelik > 0 (5 aday için Bonferroni), aksi halde A. Ek: iç içe (nested) seçim.
Ortak mekanizma egit_v3.py'den alınır (değişmedi). Çıktılar: data/model.json (sürüm 4), data/model_metrikleri.json (sürüm 4), data/test_beklenen.json, data/model_metrikleri_v3.json (tur 2 sonuçlarının kopyası).
Bu betik önceden kayıttan sonra yazıldı ve çalıştırıldı; kuralda ve hiperparametre ızgarasında sonuçlara bakılarak değişiklik yapılmadı."""
import os, sys, json, time, shutil
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score, brier_score_loss, log_loss
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import egit_v3 as v3
from egit_v3 import egit, tahmin, maske, cv_C, dis_cv, satir_ll, boot_idx, auc_ci, metrikler, dok, CGRID, PURGE, SEED, NBOOT, UFUKLAR, BLOK, BLOK_SIRA, ESIK_MIN_IYILESME

A = v3.A
IC = v3.IC; AL = v3.AL
YENI = ["ccmp_w3", "ccmp_w7", "chl7", "yag7", "yag30"]
KUMELER = {"A": A,
           "W": [k for k in A if k not in ("ruzgar3", "ruzgar7")] + ["ccmp_w3", "ccmp_w7"],
           "V": A + ["ccmp_w3", "ccmp_w7"],
           "K": A + ["chl7"],
           "Y": A + ["yag7", "yag30"],
           "Z": A + YENI}
SECILEBILIR = list(KUMELER)
BILGI = {"C2": A + AL, "E": A + IC + AL + YENI}
OZ_ALL = list(dict.fromkeys(A + IC + AL + YENI))
IMP_ADAY = {"alt_sla7", "chl7"}
YUZDELIK = 1.0    # %1'inci yüzdelik (5 aday, tek yanlı %5, Bonferroni)
OZ_AD = dict(v3.OZ_AD, ccmp_w3="Rüzgâr hızı 3 gün ort. (CCMP uydu analizi)", ccmp_w7="Rüzgâr hızı 7 gün ort. (CCMP uydu analizi)",
             chl7="Klorofil-a (log10) önceki 7 gün ort. (MODIS-Aqua)", yag7="Yağış 7 gün toplamı, t-8..t-2 (CPC)", yag30="Yağış 30 gün toplamı, t-31..t-2 (CPC)")
D0 = pd.read_csv(os.path.join(VERI, "ozellikler_marmara_tur3.csv"), parse_dates=["tarih"]).sort_values(["enlem", "boylam", "tarih"]).reset_index(drop=True)
D0["ay"] = D0.tarih.dt.month
GOZ_ZORUNLU = [k for k in OZ_ALL if k not in IMP_ADAY]

def veri_ufuk(h, y_esik=0.5):
    D = D0.copy()
    if h:
        g = D.groupby(["enlem", "boylam"])
        for k in OZ_ALL: D[k] = g[k].shift(h)
    D["blok"] = D.ay.map(BLOK)
    D["y"] = np.where(D.gozlendi == 1, (D.musilaj_km2 >= y_esik).astype(int), np.nan)
    L = D[D.gozlendi == 1].dropna(subset=GOZ_ZORUNLU).reset_index(drop=True); L["y"] = L.y.astype(int)
    return D, L

def secim_kurali(L, tablo, bi_idx, adaylar):
    ll = {k: float(np.mean(satir_ll(L.y.values, tablo[k]["p"]))) for k in tablo}
    en_iyi = min([k for k in adaylar if k != "A"], key=lambda k: ll[k])
    fark_satir = satir_ll(L.y.values, tablo["A"]["p"]) - satir_ll(L.y.values, tablo[en_iyi]["p"])
    fb = [float(fark_satir[i].mean()) for i in bi_idx]; fark = float(fark_satir.mean()); alt = float(np.percentile(fb, YUZDELIK))
    sec = en_iyi if (fark >= ESIK_MIN_IYILESME and alt > 0) else "A"
    return {"ll": ll, "en_iyi_aday": en_iyi, "ll_A_eksi_ll_aday": fark, "fark_yuzdelik1_tarih_bootstrap": alt, "fark_90_tarih_bootstrap": [float(np.percentile(fb, 5)), float(np.percentile(fb, 95))], "secilen": sec}

def ic_ic_secim(Ltrn):
    tablo = {}
    for k in SECILEBILIR:
        Lk = Ltrn.copy().reset_index(drop=True); dis_cv(Lk, KUMELER[k]); tablo[k] = {"p": Lk.p.values}
    bi = boot_idx(Ltrn.reset_index(drop=True), n=300, seed=SEED + 1)
    return secim_kurali(Ltrn.reset_index(drop=True), tablo, bi, SECILEBILIR)

def fark_ozet(yv, p1, pb1, p0, pb0, bi):
    da = [roc_auc_score(yv[i], p1[i]) - roc_auc_score(yv[i], p0[i]) for i in bi if len(np.unique(yv[i])) > 1]
    bss = lambda p, pb, i: 1 - brier_score_loss(yv[i], p[i]) / brier_score_loss(yv[i], pb[i])
    db = [bss(p1, pb1, i) - bss(p0, pb0, i) for i in bi]
    allx = np.arange(len(yv))
    return {"dAUC": float(roc_auc_score(yv, p1) - roc_auc_score(yv, p0)), "dAUC_95": [float(np.percentile(da, 2.5)), float(np.percentile(da, 97.5))],
            "dBSS": float(bss(p1, pb1, allx) - bss(p0, pb0, allx)), "dBSS_95": [float(np.percentile(db, 2.5)), float(np.percentile(db, 97.5))]}

if __name__ == "__main__":
    t0 = time.time()
    shutil.copy(os.path.join(VERI, "model_metrikleri.json"), os.path.join(VERI, "model_metrikleri_v3.json"))
    metr = {"adaylar": {}, "bilgi": {}, "nested": {}, "secim": {}, "karsilastirma": {}, "hassasiyet_etiket_esigi": {}}
    modeller = {}; beklenen = {}; Lh = {}
    for h in UFUKLAR:
        D, L = veri_ufuk(h); Lh[h] = (D, L); bi = boot_idx(L); tablo = {}
        metr["adaylar"][str(h)] = {}; metr["bilgi"][str(h)] = {}
        for k, feats in list(KUMELER.items()) + list(BILGI.items()):
            Lk = L.copy(); sc = dis_cv(Lk, feats); r = metrikler(Lk, sc, feats, bi)
            (metr["adaylar"] if k in KUMELER else metr["bilgi"])[str(h)][k] = r; tablo[k] = {"p": Lk.p.values.copy(), "p_taban": Lk.p_taban.values.copy(), "sc": sc}
            print(f"ufuk {h} küme {k} n={len(L)} AUC {r['roc_auc']:.3f} {np.round(r['roc_auc_95_tarih_bootstrap'],3)} BSS {r['brier_beceri_skoru']:+.3f} LL {r['logloss']:.4f}  ({time.time()-t0:.0f}s)", flush=True)
        sk = secim_kurali(L, {k: tablo[k] for k in KUMELER}, bi, SECILEBILIR); metr["secim"][str(h)] = sk
        print("  seçim (bu ufukta kural uygulanırsa):", sk["secilen"], "en iyi aday", sk["en_iyi_aday"], "ΔLL", round(sk["ll_A_eksi_ll_aday"], 4), "alt %1", round(sk["fark_yuzdelik1_tarih_bootstrap"], 4), flush=True)
        yv = L.y.values
        for ad, kk in [("secilen_veya_A", sk["secilen"]), ("en_iyi_aday", sk["en_iyi_aday"])]:
            metr["secim"][str(h)]["fark_" + ad] = dict(kume=kk, **fark_ozet(yv, tablo[kk]["p"], tablo[kk]["p_taban"], tablo["A"]["p"], tablo["A"]["p_taban"], bi))
        metr["secim"][str(h)]["tum_adaylar_fark"] = {k: fark_ozet(yv, tablo[k]["p"], tablo[k]["p_taban"], tablo["A"]["p"], tablo["A"]["p_taban"], bi) for k in list(KUMELER) + list(BILGI) if k != "A"}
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
        rn["fark_A"] = fark_ozet(yv, pn, pbn, tablo["A"]["p"], tablo["A"]["p_taban"], bi)
        metr["nested"][str(h)] = rn
        print(f"  iç içe: seçimler { {b: v['secilen'] for b, v in secimler.items()} } AUC {rn['roc_auc']:.3f} {np.round(rn['roc_auc_95_tarih_bootstrap'],3)} BSS {rn['brier_beceri_skoru']:+.3f}  ({time.time()-t0:.0f}s)", flush=True)
    sec = metr["secim"]["0"]["secilen"]; FE = KUMELER[sec]
    print("SEÇİLEN KÜME (h=0 kuralı):", sec, FE, flush=True)
    # ---- Karşılaştırma modelleri (h=0)
    D, L = Lh[0]; bi = boot_idx(L)
    for ad, feats in [("yalniz_sst", ["sst"]), ("yalniz_gsod_ruzgar", ["ruzgar3", "ruzgar7"]), ("yalniz_ccmp_ruzgar", ["ccmp_w3", "ccmp_w7"]), ("yalniz_tur3_yeni", YENI), ("yalniz_klorofil", ["chl7"]), ("yalniz_yagis", ["yag7", "yag30"])]:
        Lk = L.copy(); sc = dis_cv(Lk, feats); metr["karsilastirma"][ad] = metrikler(Lk, sc, feats, bi)
        print(" karşılaştırma", ad, "AUC %.3f" % metr["karsilastirma"][ad]["roc_auc"], "BSS %+.3f" % metr["karsilastirma"][ad]["brier_beceri_skoru"], flush=True)
    Lk = L.copy(); Lk["p"] = np.nan; Lk["p_taban"] = np.nan
    for b in BLOK_SIRA:
        te = Lk[Lk.blok == b]; trn = Lk[Lk.blok != b]; trn = trn[maske(trn, te.tarih.unique())]
        mu = np.nanmean(trn[BILGI["E"]].values, 0)
        Xtr = np.where(np.isnan(trn[BILGI["E"]].values), mu, trn[BILGI["E"]].values); Xte = np.where(np.isnan(te[BILGI["E"]].values), mu, te[BILGI["E"]].values)
        rf = RandomForestClassifier(n_estimators=300, min_samples_leaf=5, random_state=SEED, n_jobs=1).fit(Xtr, trn.y.values)
        Lk.loc[te.index, "p"] = rf.predict_proba(Xte)[:, 1]; Lk.loc[te.index, "p_taban"] = trn.y.mean()
    metr["karsilastirma"]["rastgele_orman_E"] = metrikler(Lk, {"n_estimators": 300, "min_samples_leaf": 5}, BILGI["E"], bi)
    print(" karşılaştırma RF AUC %.3f" % metr["karsilastirma"]["rastgele_orman_E"]["roc_auc"], "BSS %+.3f" % metr["karsilastirma"]["rastgele_orman_E"]["brier_beceri_skoru"], flush=True)
    # ---- Etiket eşiği duyarlılığı (bilgi amaçlı)
    for es in [0.1, 0.25, 0.5, 1.0]:
        _, Le = veri_ufuk(0, es)
        if Le.y.nunique() < 2: continue
        bie = boot_idx(Le, n=500); out = {"pozitif": int(Le.y.sum()), "n": int(len(Le))}
        for k in sorted({"A", sec}):
            Lk = Le.copy(); sc = dis_cv(Lk, KUMELER[k]); r = metrikler(Lk, sc, KUMELER[k], bie); out[k] = {"roc_auc": r["roc_auc"], "roc_auc_95": r["roc_auc_95_tarih_bootstrap"], "brier_beceri_skoru": r["brier_beceri_skoru"]}
        metr["hassasiyet_etiket_esigi"][str(es)] = out; print(" eşik", es, out, flush=True)
    # ---- Nihai modeller (seçilen küme), JS test beklentileri, saha kontrolü
    saha = {}
    for h in UFUKLAR:
        D, L = Lh[h]
        Cn, _ = cv_C(L, FE); nihai = egit(L[FE].values, L.y.values, Cn)
        sc = metr["adaylar"][str(h)][sec]["secilen_C"]; kat = {}
        for b in BLOK_SIRA:
            te = L[L.blok == b]; trn = L[L.blok != b]; trn = trn[maske(trn, te.tarih.unique())]
            kat[b] = egit(trn[FE].values, trn.y.values, sc[b]); kat[b]["esik"] = float(trn.y.mean())
        metr["adaylar"][str(h)][sec]["nihai_katsayilar_standart"] = dict(zip(FE, [float(v) for v in nihai["coef"]])); metr["adaylar"][str(h)][sec]["nihai_C"] = Cn
        modeller[str(h)] = {"nihai": dict(dok(nihai), esik=float(L.y.mean())), "katlama": {b: dict(dok(M), esik=M["esik"]) for b, M in kat.items()},
                            "egitim": {"n": int(len(L)), "pozitif": int(L.y.sum()), "tarih": int(L.tarih.nunique()), "C_nihai": Cn}}
        X = D[FE].values.astype(float); zor = [i for i, k in enumerate(FE) if k not in IMP_ADAY]
        ok = ~np.isnan(X[:, zor]).any(1); risk = [None] * len(D)
        for i in np.where(ok)[0]:
            b = BLOK.get(int(D.ay.iat[i])); M = kat[b] if b in kat else nihai
            risk[i] = float(tahmin(M, X[i:i + 1])[0])
        D["risk"] = risk
        sel = D.gozlendi.eq(1) | (D.tarih.dt.dayofyear % 7 == 0)
        beklenen[str(h)] = {f"{r.tarih:%Y-%m-%d}|{r.enlem}|{r.boylam}": round(r.risk, 12) for r in D[sel].itertuples() if r.risk is not None}
        if h == 0:   # bağımsız saha kontrolü (Karadurmuş & Sarı 2022): 22 Nisan 2021, Kapıdağ hücreleri; risk = dışarıda-bırakma (Nis blok modeli)
            for k in sorted({"A", sec}):
                Mk = {}; Ck = metr["adaylar"]["0"][k]["secilen_C"]; trn = L[L.blok != "Nis"]; trn = trn[maske(trn, L[L.blok == "Nis"].tarih.unique())]
                Mk = egit(trn[KUMELER[k]].values, trn.y.values, Ck["Nis"])
                for (la, lo) in [(40.375, 27.625), (40.375, 27.875)]:
                    r = D[(D.tarih == "2021-04-22") & (D.enlem == la) & (D.boylam == lo)]
                    if not len(r): saha[f"{k}|{la}|{lo}"] = {"not": "hücre OISST ızgarasında yok (kara)"}; continue
                    saha[f"{k}|{la}|{lo}"] = {"gozlendi": int(r.gozlendi.iloc[0]), "musilaj_km2": None if r.musilaj_km2.isna().iloc[0] else float(r.musilaj_km2.iloc[0]), "risk_disarida": float(tahmin(Mk, r[KUMELER[k]].values.astype(float))[0]), "egitim_pozitif_orani": float(trn.y.mean())}
    metr["secilen_kume"] = sec; metr["saha_kontrolu_22_nisan_2021"] = saha
    model = {"surum": 4, "tur": "L2 lojistik regresyon (standartlaştırılmış girdiler); ufuk h = özellikler etiketten h gün önceki",
             "ozellikler": FE, "ozellik_adlari": {k: OZ_AD[k] for k in FE}, "doldur": [1 if k in IMP_ADAY else 0 for k in FE], "kume": sec,
             "kume_tanimlari": KUMELER, "etiket": "Sentinel-2 müsilaj alanı >= 0.5 km2 (0.25 derece hücre, uydu gözlenmiş)",
             "blok_ay": {str(k): v for k, v in BLOK.items()}, "ufuklar": modeller}
    json.dump(model, open(os.path.join(VERI, "model.json"), "w"), ensure_ascii=False)
    ufuklar_sec = {str(h): metr["adaylar"][str(h)][sec] for h in UFUKLAR}
    met = {"surum": 4, "gorev": "Marmara 2021: 0.25 derece hücrede uydu ile müsilaj tespiti (>=0.5 km2) olasılığı",
           "dogrulama": f"Ay bloklarına göre dışarıda bırakma, +-{PURGE} gün arındırma, iç içe C seçimi, tarih-bootstrap GA ({NBOOT})",
           "onkayit": "docs/RAPOR.md bölüm 13 (egit_v4.py yazılmadan önce commit edildi)",
           "secilen_kume": sec, "ufuklar": ufuklar_sec, "adaylar": metr["adaylar"], "bilgi_kumeleri": metr["bilgi"], "secim": metr["secim"], "nested": metr["nested"],
           "karsilastirma_ufuk0": metr["karsilastirma"], "ablasyon_ufuk0": {"yalniz_sst": metr["karsilastirma"]["yalniz_sst"], "yalniz_ruzgar": metr["karsilastirma"]["yalniz_gsod_ruzgar"]},
           "hassasiyet_etiket_esigi": metr["hassasiyet_etiket_esigi"], "saha_kontrolu_22_nisan_2021": saha,
           "uyari": "Tek bir müsilaj olayı (2021) ve tek deniz; etiketler otomatik sınıflandırma çıktısıdır; sonuçlar tahmin yeteneğini kanıtlamaz."}
    json.dump(met, open(os.path.join(VERI, "model_metrikleri.json"), "w"), ensure_ascii=False, indent=1)
    json.dump(beklenen, open(os.path.join(VERI, "test_beklenen.json"), "w"))
    print("bitti", round(time.time() - t0), "sn; seçilen", sec)
