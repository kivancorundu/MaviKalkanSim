"""Sayfanın kullandığı yeniden oynatma verisini (data/replay.json) üretir ve index.html içindeki veri bloklarına gömer.
Girdi (tur 3: data/ozellikler_marmara_tur3.csv, kimya_baglam.json, emodnet_gozlem_kapsam.json, ccmp/modis/cpc özetleri): data/oisst_gunluk.csv, data/gsod_gunluk.csv, data/ozellikler_marmara.csv, data/model.json, data/model_metrikleri.json, data/ozet_tablolar.json, data/calcofi_oksijen.json, data/KAYNAKLAR.json,
tur 2: data/icoads_aylik.csv, data/altimetri_bolge_gunluk.csv, data/wod_pfl_karadeniz_2021.csv, data/wod_2020_2022_tarama.json, data/bridgebs_ctd_2021_ozet.json
Marmara `oz`: hücre-gün özellikleri (model girdileri + alt_sla7); `oz_gun`: yalnız güne bağlı özellikler (ICOADS ve EKE; tüm hücrelerde aynı). Ek blok v-yeni: ICOADS aylık, altimetri kutuları, Argo Karadeniz, WOD taraması."""
import os, sys, json, re
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
OZ = ["sst", "anom", "sst_d7", "anom7", "ruzgar3", "ruzgar7", "hava3", "basinc3", "alt_sla7", "ccmp_w3", "ccmp_w7", "chl7", "yag7", "yag30"]
OZ_EK = ["era_w3", "era_calm7", "era_rad7", "pw_aod3", "mur_grad3", "poc7n", "cci_chl7", "kd7n"]   # tur 4: modele GİRMEYEN, yalnız gösterilen Marmara kanalları (ozellikler_tur4.csv)
OZ_GUN = ["ic_sst_anom", "ic_air_anom", "ic_wspd_anom", "ic_slp_anom", "ic_rhum_anom", "eke_kuzey_ege7", "eke_karadeniz_bati7"]
gunler = [f"{t:%Y-%m-%d}" for t in pd.date_range("2021-01-01", "2021-08-31")]
o = pd.read_csv(os.path.join(VERI, "oisst_gunluk.csv")); o = o[o.tarih >= "2021-01-01"]
g = pd.read_csv(os.path.join(VERI, "gsod_gunluk.csv")); g = g[g.tarih >= "2021-01-01"]
oz = pd.read_csv(os.path.join(VERI, "ozellikler_marmara_tur3.csv"))
t4 = pd.read_csv(os.path.join(VERI, "ozellikler_tur4.csv")); t4 = t4[t4.olay == "M2021"][["tarih", "enlem", "boylam"] + OZ_EK]
oz = oz.merge(t4, on=["tarih", "enlem", "boylam"], how="left")
def nn(x): return None if (x is None or (isinstance(x, float) and np.isnan(x))) else x
out = {"tarihler": gunler, "bolgeler": {}}
for b, info in BOLGELER.items():
    ob = o[o.bolge == b]
    hucre = sorted(set(map(tuple, ob[["enlem", "boylam"]].drop_duplicates().values.tolist())))
    ix = {h: i for i, h in enumerate(hucre)}; di = {d: i for i, d in enumerate(gunler)}
    sst = [[None] * len(hucre) for _ in gunler]; an = [[None] * len(hucre) for _ in gunler]
    for r in ob.itertuples():
        sst[di[r.tarih]][ix[(r.enlem, r.boylam)]] = r.sst_C; an[di[r.tarih]][ix[(r.enlem, r.boylam)]] = nn(r.anom_C)
    gb = g[g.bolge == b]; ist = []
    for k, x in gb.groupby("istasyon"):
        x = x.set_index("tarih"); a = x.iloc[0]
        ist.append({"ad": a.ad.replace(", TU", ""), "enlem": float(a.enlem), "boylam": float(a.boylam),
                    "ruzgar": [nn(x.ruzgar_ms.get(d, np.nan)) for d in gunler], "hava": [nn(x.hava_C.get(d, np.nan)) for d in gunler],
                    "basinc": [nn(x.basinc_hPa.get(d, np.nan)) for d in gunler]})
    B = {"ad": info["ad"], "kutu": {"lon": info["lon"], "lat": info["lat"]}, "hucre": [list(h) for h in hucre], "sst": sst, "anom": an, "istasyonlar": ist}
    if b == "marmara":
        z = oz.set_index(["tarih", "enlem", "boylam"])
        feats = {k: [[None] * len(hucre) for _ in gunler] for k in OZ + OZ_EK}; km2 = [[None] * len(hucre) for _ in gunler]; goz = [[0] * len(hucre) for _ in gunler]
        for r in oz.itertuples():
            i = di[r.tarih]; j = ix[(r.enlem, r.boylam)]
            for k in OZ + OZ_EK: feats[k][i][j] = nn(getattr(r, k))
            goz[i][j] = int(r.gozlendi); km2[i][j] = nn(r.musilaj_km2) if r.gozlendi == 1 else None
        gun = {k: [None] * len(gunler) for k in OZ_GUN}
        for r in oz.drop_duplicates("tarih").itertuples():
            for k in OZ_GUN: gun[k][di[r.tarih]] = nn(getattr(r, k))
        B["oz"] = feats; B["oz_gun"] = gun; B["km2"] = km2; B["goz"] = goz
    out["bolgeler"][b] = B
json.dump(out, open(os.path.join(VERI, "replay.json"), "w"), separators=(",", ":"), ensure_ascii=False)

# ---- Ek blok (tur 2) ----
di_ = {d: i for i, d in enumerate(gunler)}
ic = pd.read_csv(os.path.join(VERI, "icoads_aylik.csv")); ic = ic[(ic.ay >= "2020-10") & (ic.ay <= "2021-08")]
icoads = {b: {} for b in BOLGELER}
for r in ic.itertuples():
    icoads[r.bolge].setdefault(r.ay, {})[r.degisken] = {"o": nn(r.ortalama), "n": int(r.n_gozlem)}
ab = pd.read_csv(os.path.join(VERI, "altimetri_bolge_gunluk.csv"))
alt = {}
for kutu, g in ab.groupby("kutu"):
    g = g.set_index("tarih"); alt[kutu] = {"sla_m": [nn(g.sla_m.get(d, np.nan)) for d in gunler], "eke": [nn(g.eke_cm2s2.get(d, np.nan)) for d in gunler]}
pf = pd.read_csv(os.path.join(VERI, "wod_pfl_karadeniz_2021.csv"))
pf["t"] = pf.tarih.astype(str).str[:4] + "-" + pf.tarih.astype(str).str[4:6] + "-" + pf.tarih.astype(str).str[6:8]
pfl = [{"t": r.t, "enlem": r.enlem, "boylam": r.boylam, "yT": nn(r.yuzey_T_C), "yS": nn(r.yuzey_S_PSS), "yz": nn(r.yuzey_z_m), "T50": nn(r.z50_T_C), "S50": nn(r.z50_S_PSS)} for r in pf.itertuples() if "2021-01-01" <= r.t <= "2021-08-31"]
tar = json.load(open(os.path.join(VERI, "wod_2020_2022_tarama.json")))
top = {"dosya": len(tar["dosyalar"]), "cast_toplam": sum(v["cast_toplam"] for v in tar["dosyalar"].values()),
       "kutu_cast": {b: sum(v["bolge_kutulari"][b] for v in tar["dosyalar"].values()) for b in BOLGELER},
       "pfl_2021_karadeniz": tar["dosyalar"]["wod_pfl_2021.nc"]["bolge_kutulari"]["karadeniz"], "turler": sorted({k.split("_")[1] for k in tar["dosyalar"]})}
yeni = {"icoads": icoads, "alt": alt, "pfl": pfl, "wod_tarama": top, "bridgebs": json.load(open(os.path.join(VERI, "bridgebs_ctd_2021_ozet.json"))),
        "icoads_ozet": json.load(open(os.path.join(VERI, "icoads_ozet.json"))), "alt_ozet": json.load(open(os.path.join(VERI, "altimetri_ozet.json")))}
yeni["tur3"] = {"kimya": json.load(open(os.path.join(VERI, "kimya_baglam.json"))), "emodnet": json.load(open(os.path.join(VERI, "emodnet_gozlem_kapsam.json"))),
                "ccmp": {k: v for k, v in json.load(open(os.path.join(VERI, "ccmp_ozet.json"))).items() if k != "sha256"},
                "modis": {k: v for k, v in json.load(open(os.path.join(VERI, "modis_klorofil_ozet.json"))).items() if k != "sha256"},
                "cpc": {k: v for k, v in json.load(open(os.path.join(VERI, "cpc_yagis_ozet.json"))).items() if k != "sha256"}}
json.dump(yeni, open(os.path.join(VERI, "yeni_bloklar.json"), "w"), separators=(",", ":"), ensure_ascii=False)

# index.html'deki veri bloklarını güncelle
def oku(f): return json.load(open(os.path.join(VERI, f)))
bloklar = {"v-replay": out, "v-model": oku("model.json"), "v-metrik": oku("model_metrikleri.json"), "v-ozet": oku("ozet_tablolar.json"),
           "v-calcofi": oku("calcofi_oksijen.json"), "v-yeni": yeni, "v-tur4": oku("tur4_sayfa.json"), "v-tur5": oku("tur5_sayfa.json"), "v-tur6": oku("tur6_sayfa.json"), "v-katalog": oku("katalog_sayfa.json"), "v-kaynak": oku("KAYNAKLAR.json") if os.path.exists(os.path.join(VERI, "KAYNAKLAR.json")) else {}}
yol = os.path.join(DEPO, "index.html"); s = open(yol, encoding="utf-8").read()
for ad, v in bloklar.items():
    js = json.dumps(v, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
    s, n = re.subn(r'(<script type="application/json" id="%s">).*?(</script>)' % ad, lambda m: m.group(1) + js + m.group(2), s, flags=re.S)
    if n != 1: raise SystemExit(f"{ad} bloğu index.html'de bulunamadı")
open(yol, "w", encoding="utf-8").write(s)
print("replay.json", os.path.getsize(os.path.join(VERI, "replay.json")), "index.html", len(s))
