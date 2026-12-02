"""Marmara tarih x hücre özellik tablosu. Her satır yalnızca o tarih ve öncesindeki gerçek gözlemleri kullanır (geleceğe bakmaz).
Girdi: data/oisst_gunluk.csv, data/gsod_gunluk.csv, data/musilaj_hucre_gunluk.csv, data/icoads_aylik.csv (10_icoads.py), data/altimetri_*.csv (11_altimetri.py)
Çıktı: data/ozellikler_marmara.csv. İlk 8 girdi sütunu (sst ... basinc3) önceki sürümle aynıdır; yeni sütunlar ICOADS (ic_*) ve altimetri (alt_*, eke_*) özellikleridir.
ICOADS: aylık, 1 derece, bölge-ortalamalı (gözlem-sayısı ağırlıklı). Bir tarih için YALNIZ tamamlanmış önceki aylar kullanılır: önceki ay (gözlem >= 3 ise), yoksa ondan önceki ay; anomali = o ayın 2001-2020 aynı takvim ayı ortalamasından sapması
(iklim için en az 8 yıl gerekir). Altimetri: Marmara hücresinin SLA 7 gün ortalaması (en az 2 geçerli gün); Kuzey Ege ve Karadeniz batısı kutularının EKE 7 gün ortalaması (en az 2 gün)."""
import os, sys
import pandas as pd, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
ois = pd.read_csv(os.path.join(VERI, "oisst_gunluk.csv"), parse_dates=["tarih"])
ois = ois[ois.bolge == "marmara"]
gs = pd.read_csv(os.path.join(VERI, "gsod_gunluk.csv"), parse_dates=["tarih"])
gs = gs[gs.bolge == "marmara"]
et = pd.read_csv(os.path.join(VERI, "musilaj_hucre_gunluk.csv"), parse_dates=["tarih"])

# GSOD değişkenleri: önce her istasyonun kendi serisinde 3/7 gün hareketli ortalama; sonra her hücre için
# O GÜN değeri olan EN YAKIN istasyonun değeri alınır (düz mesafe, enlem/boylam). Başka enterpolasyon yoktur.
gunler = pd.date_range("2020-12-01", "2021-08-31")
ist = gs[["istasyon", "ad", "enlem", "boylam"]].drop_duplicates("istasyon").set_index("istasyon")
def seri(kol):
    return gs.pivot(index="tarih", columns="istasyon", values=kol).reindex(gunler)
ham = {"ruzgar": seri("ruzgar_ms"), "hava": seri("hava_C"), "basinc": seri("basinc_hPa")}
rol = {"ruzgar3": ham["ruzgar"].rolling(3, min_periods=2).mean(), "ruzgar7": ham["ruzgar"].rolling(7, min_periods=5).mean(),
       "hava3": ham["hava"].rolling(3, min_periods=2).mean(), "basinc3": ham["basinc"].rolling(3, min_periods=2).mean()}
ozel = ois.sort_values(["enlem", "boylam", "tarih"]).copy()
g = ozel.groupby(["enlem", "boylam"])
ozel["sst_d7"] = ozel.sst_C - g.sst_C.shift(7)
ozel["anom7"] = g.anom_C.transform(lambda s: s.rolling(7, min_periods=5).mean())
parca = []
for (la, lo), alt in ozel.groupby(["enlem", "boylam"]):
    dist = np.hypot((ist.enlem - la), (ist.boylam - lo) * np.cos(np.radians(la)))
    sira = list(dist.sort_values().index)
    kol = {"enlem": la, "boylam": lo}
    t = pd.DataFrame({"tarih": gunler})
    for v, df in rol.items():
        t[v] = df[sira].bfill(axis=1).iloc[:, 0].values
    t["enlem"] = la; t["boylam"] = lo
    t["en_yakin_istasyon"] = ist.loc[sira[0], "ad"]
    parca.append(t)
ozel = ozel.merge(pd.concat(parca), on=["tarih", "enlem", "boylam"], how="left")
# ---- ICOADS (aylık, önceki tamamlanmış ay) ----
ic = pd.read_csv(os.path.join(VERI, "icoads_aylik.csv")); ic = ic[ic.bolge == "marmara"].copy()
ic["yil"] = ic.ay.str[:4].astype(int); ic["m"] = ic.ay.str[5:].astype(int)
IC = {"sst": "ic_sst_anom", "air": "ic_air_anom", "wspd": "ic_wspd_anom", "slp": "ic_slp_anom", "rhum": "ic_rhum_anom"}
def ic_deger(v, ay):
    x = ic[(ic.degisken == v) & (ic.ay == ay) & (ic.n_gozlem >= 3)]
    return float(x.ortalama.iloc[0]) if len(x) else np.nan
def ic_iklim(v, m):
    x = ic[(ic.degisken == v) & (ic.m == m) & (ic.yil <= 2020) & (ic.yil >= 2001) & (ic.n_gozlem >= 3)].ortalama.dropna()
    return float(x.mean()) if len(x) >= 8 else np.nan
def ic_ozellik(v, tarih):
    for geri in (1, 2):
        g = (tarih.to_period("M") - geri); ay = str(g)
        val = ic_deger(v, ay)
        if np.isfinite(val):
            cl = ic_iklim(v, g.month)
            return val - cl if np.isfinite(cl) else np.nan
    return np.nan
aylar = pd.date_range("2020-12-01", "2021-08-31", freq="MS")
ic_tab = {a: {IC[v]: ic_ozellik(v, a) for v in IC} for a in aylar}
for k in IC.values():
    ozel[k] = ozel.tarih.map(lambda t: ic_tab[t.to_period("M").to_timestamp()][k]).round(3)
# ---- Altimetri ----
al = pd.read_csv(os.path.join(VERI, "altimetri_marmara_hucre_gunluk.csv"), parse_dates=["tarih"])
al = al.sort_values(["enlem", "boylam", "tarih"])
al["alt_sla7"] = al.groupby(["enlem", "boylam"]).sla_m.transform(lambda s: s.rolling(7, min_periods=2).mean())
ozel = ozel.merge(al[["tarih", "enlem", "boylam", "alt_sla7"]], on=["tarih", "enlem", "boylam"], how="left")
bk = pd.read_csv(os.path.join(VERI, "altimetri_bolge_gunluk.csv"), parse_dates=["tarih"])
for kutu, ad in [("kuzey_ege", "eke_kuzey_ege7"), ("karadeniz_bati", "eke_karadeniz_bati7")]:
    z = bk[bk.kutu == kutu].set_index("tarih").eke_cm2s2.reindex(pd.date_range("2020-12-01", "2021-08-31"))
    z = z.rolling(7, min_periods=2).mean().rename(ad).reset_index().rename(columns={"index": "tarih"})
    ozel = ozel.merge(z, on="tarih", how="left")
d = ozel[ozel.tarih >= "2021-01-01"].merge(et, on=["tarih", "enlem", "boylam"], how="left")
d["gozlendi"] = d.gozlendi.fillna(0).astype(int)
d["y"] = np.where(d.gozlendi == 1, (d.musilaj_km2 >= 0.5).astype(int), np.nan)
d = d.rename(columns={"sst_C": "sst", "anom_C": "anom"})
YENI = list(IC.values()) + ["alt_sla7", "eke_kuzey_ege7", "eke_karadeniz_bati7"]
kol = ["tarih", "enlem", "boylam", "gozlendi", "musilaj_km2", "y", "sst", "anom", "sst_d7", "anom7", "ruzgar3", "ruzgar7", "hava3", "basinc3"] + YENI
for k in ["sst", "anom", "sst_d7", "anom7", "ruzgar3", "ruzgar7", "hava3", "basinc3", "alt_sla7", "eke_kuzey_ege7", "eke_karadeniz_bati7"]:
    d[k] = d[k].round(3)  # sayfa ile Python aynı yuvarlanmış değerleri görsün (JS testi için)
d[kol].to_csv(os.path.join(VERI, "ozellikler_marmara.csv"), index=False)
dd = d[d.gozlendi == 1]
print("satır", len(d), "gözlenen", len(dd), "pozitif", int(dd.y.sum()), "tarih", dd.tarih.nunique(), "eksik(tüm):", d[kol[6:]].isna().sum().to_dict())
