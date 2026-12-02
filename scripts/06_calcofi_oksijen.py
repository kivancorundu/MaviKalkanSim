"""CalCOFI (California Akıntı Sistemi) şişe verisinden çözünmüş oksijen ~ sıcaklık, tuzluluk, derinlik, fosfat, nitrat ilişkisi.
UYARI: CalCOFI Türkiye denizleri değildir. Model yalnızca fiziksel/biyokimyasal ilişkiyi öğrenir; Türk denizlerine aktarılabilirliği
WOD verisiyle test edilir ve sonuç olduğu gibi raporlanır. Hedef: CalCOFI sütunu 'Oxy_µmol/Kg' (µmol/kg).
Kaynak (tur 2): RESMÎ CalCOFI Bottle Database, https://calcofi.org/downloads/database/CalCOFI_Database_194903-202105_csv_16October2023.zip (CC BY 4.0, 1949-2021);
dosyalar 194903-202105_Bottle.csv ve 194903-202105_Cast.csv (yıl Cast.csv'den Cst_Cnt ile eşlenir). Yalnızca kalite bayrağı boş (iyi) olan T, S, O2, PO4, NO3 değerleri kullanılır.
Ham zip HAM2/calcofi_org_csv_zip/ altındadır; açılmış hali HAM2/calcofi_org_csv_extracted/. (Tur 1'de kullanılan GitHub alt kümesi artık kullanılmaz.)"""
import os, sys, json
import numpy as np, pandas as pd
from sklearn.linear_model import Ridge
from sklearn.metrics import r2_score, mean_absolute_error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
HAM2 = os.environ.get("HAM2", "/tmp/claude-0/-home-user-MaviKalkanSim/b29f5572-d255-58b5-856d-61099332c843/scratchpad/veri_ham2")
KOK = os.path.join(HAM2, "calcofi_org_csv_extracted", "CalCOFI_Database_194903-202105_csv_16October2023", "CalCOFI_Database_194903-202105_csv_16October2023")
c = pd.read_csv(os.path.join(KOK, "194903-202105_Bottle.csv"), low_memory=False, encoding="latin-1")
cast = pd.read_csv(os.path.join(KOK, "194903-202105_Cast.csv"), low_memory=False, encoding="latin-1")[["Cst_Cnt", "Year"]]
SATIR_TOPLAM = int(len(c))
c = c.merge(cast, on="Cst_Cnt", how="left")
for q in ["T_qual", "S_qual", "O_qual", "PO4q", "NO3q"]: c = c[c[q].isna()]            # bayrak boş = kalite sorunu işaretlenmemiş
c = c.rename(columns={"Depthm": "z", "T_degC": "T", "Salnty": "S", "Oxy_µmol/Kg": "O2", "PO4uM": "PO4", "NO3uM": "NO3", "Year": "yil"})
KAL = ["T", "S", "lz", "PO4", "NO3"]
c = c.dropna(subset=["T", "S", "z", "O2", "PO4", "NO3", "yil"]); c = c[c.O2 > 0]
c["lz"] = np.log1p(c.z)
w = pd.read_csv(os.path.join(VERI, "wod_turk_denizleri.csv"))
w = w.rename(columns={"derinlik_m": "z"}).dropna(subset=["T", "S", "O2", "PO4", "NO3"]); w["lz"] = np.log1p(w.z)
def egit(d, a=1.0):
    mu = d[KAL].mean().values; sd = d[KAL].std().values
    m = Ridge(alpha=a).fit((d[KAL].values - mu) / sd, d.O2.values)
    return mu, sd, m
def tah(M, d):
    mu, sd, m = M; return m.predict((d[KAL].values - mu) / sd)
# CalCOFI içi doğrulama: yıl bloklarına göre (sondaki 25% yıl test)
yillar = sorted(c.yil.unique()); kes = yillar[int(len(yillar) * .75)]
tr, te = c[c.yil < kes], c[c.yil >= kes]
M = egit(tr)
sonuc = {"kaynak": "CalCOFI Bottle Database (calcofi.org), CC BY 4.0, 194903-202105", "calcofi_satir_toplam_dosya": SATIR_TOPLAM, "calcofi_satir": int(len(c)), "calcofi_yil_araligi": [int(c.yil.min()), int(c.yil.max())], "egitim_yil_lt": int(kes),
         "calcofi_ic_dogrulama": {"n": int(len(te)), "r2": float(r2_score(te.O2, tah(M, te))), "mae_umol_kg": float(mean_absolute_error(te.O2, tah(M, te)))},
         "taban_ort_tahmin_mae_umol_kg": float(mean_absolute_error(te.O2, np.full(len(te), tr.O2.mean())))}
sonuc["turk_denizleri_aktarim"] = {}
for b in ["hepsi", "marmara", "karadeniz", "ege", "akdeniz"]:
    s = w if b == "hepsi" else w[w.bolge == b]
    if len(s) < 5: continue
    p = tah(M, s)
    sonuc["turk_denizleri_aktarim"][b] = {"n": int(len(s)), "r2": float(r2_score(s.O2, p)), "mae_umol_kg": float(mean_absolute_error(s.O2, p)),
        "taban_ort_tahmin_mae_umol_kg": float(mean_absolute_error(s.O2, np.full(len(s), tr.O2.mean()))), "yanlilik_umol_kg": float((p - s.O2).mean())}
Mf = egit(c)
sonuc["model"] = {"ozellikler": KAL, "mu": Mf[0].tolist(), "sd": Mf[1].tolist(), "coef": Mf[2].coef_.tolist(), "b": float(Mf[2].intercept_), "alpha": 1.0,
                  "not": "lz = ln(1 + derinlik_m). Eğitim: CalCOFI merged_bottle_data.csv (nutrient+O2 tam satırlar)."}
sonuc["uyari"] = "CalCOFI California Akıntı Sistemi'dir. Bu model Marmara/Karadeniz değerlerini temsil etmez; aktarım sonuçları yukarıdadır."
json.dump(sonuc, open(os.path.join(VERI, "calcofi_oksijen.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: sonuc[k] for k in ["calcofi_satir", "calcofi_ic_dogrulama", "taban_ort_tahmin_mae_umol_kg", "turk_denizleri_aktarim"]}, indent=1, ensure_ascii=False))
