"""Tur 4 özellik tablosu: iki ayrı olay (Marmara 2021 'M', Kuzey Adriyatik 2024 'A'), ortak tanımlı özellikler. Her özellik yalnızca o gün ve ÖNCESİNİ kullanır.
Girdiler (ham: HAM4 altında, her kaynak kendi klasöründe; Marmara için tur 1-3 tabloları data/ altında):
  OISST (M: data/oisst_gunluk.csv; A: HAM4/oisst_adr_2024) -> sst, anom, sst_d7, anom7
  Open-Meteo ERA5 (archive-api, models=era5, saatlik, UTC) -> era_w3, era_w7 (rüzgâr hızı 3/7 gün ort.), era_calm7 (son 7 günde günlük ort. rüzgârı < 3 m/s olan gün oranı), era_t3 (hava sıcaklığı 3 gün), era_msl3 (deniz seviyesi basıncı 3 gün), era_rad7 (kısa dalga ışınım 7 gün ort., W/m2)
  NASA POWER (günlük, nokta) -> pw_aod3 (AOD_55, t-2..t ort.)
  NOAA PSL CPC yağış (havza kutusu ortalaması; M: tur 3 serisi; A: 2024 dosyası, kutu 43,8-46,5 K, 7,0-13,5 D kara hücreleri) -> yag7 (t-8..t-2 toplam), yag30 (t-31..t-2 toplam)
  Aqua MODIS R2022SQ 4 km (ERDDAP) -> chl7n, poc7n (log10), kd7n (log10 Kd490), nflh7n: hücre-gün (>=3 geçerli piksel) ortalaması, t-7..t-1 ortalaması (>=2 geçerli gün)
  MUR SST v4.1 0,01 derece (ERDDAP jplMURSST41) -> mur_grad3, mur_std3: hücre içi SST gradyan büyüklüğü (K/km) ve SST standart sapması (K), t-2..t ortalaması (hücrenin >=%60 pikseli geçerliyse)
  SMOS SSS (ERDDAP coastwatchSMOSv662SSS1day, 0,25 derece) -> sss7 (t-6..t ort.) (indirilebilirse)
Çıktılar: data/ozellikler_tur4.csv (olay, tarih, enlem, boylam, gozlendi, y, ...), data/ozellikler_tur4_ozet.json (eksik oranları ve aralıklar; etiketle ilişki İÇERMEZ)."""
import os, sys, glob, json
import numpy as np, pandas as pd, netCDF4 as nc
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
HAM4 = os.environ.get("HAM4", "/tmp/claude-0/-home-user-MaviKalkanSim/b29f5572-d255-58b5-856d-61099332c843/scratchpad/veri_ham4")
GUN = {"M": pd.date_range("2020-11-20", "2021-08-31"), "A": pd.date_range("2024-05-01", "2024-07-31")}
def hucreler():
    o = pd.read_csv(os.path.join(VERI, "oisst_gunluk.csv")); m = o[o.bolge == "marmara"][["enlem", "boylam"]].drop_duplicates().sort_values(["enlem", "boylam"])
    a = pd.read_csv(os.path.join(VERI, "adriyatik_hucre_gunluk.csv"))[["enlem", "boylam"]].drop_duplicates().sort_values(["enlem", "boylam"])
    return {"M": [tuple(r) for r in m.values.tolist()], "A": [tuple(r) for r in a.values.tolist()]}
def roll(s, n, mp, f="mean"):
    r = s.rolling(n, min_periods=mp); return getattr(r, f)()
def oisst_adr(hc):
    satir = []
    for f in sorted(glob.glob(os.path.join(HAM4, "oisst_adr_2024", "*.nc"))):
        d = nc.Dataset(f); lat = np.array(d["lat"][:], float); lon = np.array(d["lon"][:], float); t = pd.Timestamp(os.path.basename(f).split(".")[1])
        S = np.ma.filled(d["sst"][0, 0].astype(float), np.nan); An = np.ma.filled(d["anom"][0, 0].astype(float), np.nan)
        for la, lo in hc:
            i = int(np.argmin(np.abs(lat - la))); j = int(np.argmin(np.abs(lon - lo)))
            satir.append([t, la, lo, S[i, j], An[i, j]])
    return pd.DataFrame(satir, columns=["tarih", "enlem", "boylam", "sst", "anom"])
def oisst_m(hc):
    o = pd.read_csv(os.path.join(VERI, "oisst_gunluk.csv"), parse_dates=["tarih"]); o = o[o.bolge == "marmara"]
    return o.rename(columns={"sst_C": "sst", "anom_C": "anom"})[["tarih", "enlem", "boylam", "sst", "anom"]]
def era5(alan, hc):
    parca = []
    for la, lo in hc:
        d = json.load(open(os.path.join(HAM4, "openmeteo_era5", f"{alan}_{la}_{lo}.json"))); h = pd.DataFrame(d["hourly"]); h["tarih"] = pd.to_datetime(h.time).dt.floor("D")
        g = h.groupby("tarih").agg(w=("wind_speed_10m", "mean"), t=("temperature_2m", "mean"), msl=("pressure_msl", "mean"), rad=("shortwave_radiation", "mean"), n=("wind_speed_10m", "count")).reindex(GUN[alan])
        g.loc[g.n < 20, ["w", "t", "msl", "rad"]] = np.nan
        w = g.w; calm = (w < 3.0).astype(float).where(w.notna())
        out = pd.DataFrame({"tarih": g.index, "enlem": la, "boylam": lo, "era_w3": roll(w, 3, 2).values, "era_w7": roll(w, 7, 5).values, "era_calm7": roll(calm, 7, 5).values,
                            "era_t3": roll(g.t, 3, 2).values, "era_msl3": roll(g.msl, 3, 2).values, "era_rad7": roll(g.rad, 7, 5).values, "era_grid_lat": d["latitude"], "era_grid_lon": d["longitude"]})
        parca.append(out)
    return pd.concat(parca)
def power(alan, hc):
    parca = []
    for la, lo in hc:
        p = json.load(open(os.path.join(HAM4, "nasa_power", f"{alan}_{la}_{lo}.json")))["properties"]["parameter"]["AOD_55"]
        s = pd.Series({pd.Timestamp(k): (v if v > -900 else np.nan) for k, v in p.items()}).reindex(GUN[alan])
        parca.append(pd.DataFrame({"tarih": s.index, "enlem": la, "boylam": lo, "pw_aod3": roll(s, 3, 2).values}))
    return pd.concat(parca)
def cpc(alan):
    if alan == "M":
        y = pd.read_csv(os.path.join(VERI, "cpc_yagis_havza_gunluk.csv"), parse_dates=["tarih"]).set_index("tarih").havza_ort_mm.reindex(pd.date_range("2020-11-01", "2021-09-01"))
    else:
        d = nc.Dataset(os.path.join(HAM4, "cpc_precip_2024", "precip.2024.nc")); lat = np.array(d["lat"][:], float); lon = np.array(d["lon"][:], float); t = np.array(d["time"][:], float)
        ii = np.where((lat >= 43.8) & (lat <= 46.5))[0]; jj = np.where((lon >= 7.0) & (lon <= 13.5))[0]
        P = np.ma.filled(d["precip"][:, ii, :][:, :, jj].astype(float), np.nan); P[P < 0] = np.nan
        tarih = pd.Timestamp("1900-01-01") + pd.to_timedelta(t, unit="h")
        y = pd.Series(np.nanmean(P.reshape(P.shape[0], -1), axis=1), index=pd.DatetimeIndex(tarih.date)).reindex(pd.date_range("2024-04-01", "2024-08-01"))
    return pd.DataFrame({"tarih": y.index, "yag7": y.shift(2).rolling(7, min_periods=7).sum().values, "yag30": y.shift(2).rolling(30, min_periods=30).sum().values})
OC = {"chl": ("chlor_a", True, "chl7n"), "poc": ("poc", True, "poc7n"), "kd490": ("Kd_490", True, "kd7n"), "cflh": ("nflh", False, "nflh7n"),
      "ccichl": ("chlor_a", True, "cci_chl7"), "cciadg": ("adg_443", True, "cci_adg7"), "ccibbp": ("bbp_560", True, "cci_bbp7")}
def renk(alan, hc):
    sonuc = None
    for k, (var, log, ad) in OC.items():
        parca = []; sat = []
        for f in sorted(glob.glob(os.path.join(HAM4, f"erddap_{k}", f"{alan}_*.nc"))):
            d = nc.Dataset(f); t = np.array(d["time"][:], float); lat = np.array(d["latitude"][:], float); lon = np.array(d["longitude"][:], float); V = np.ma.filled(d[var][:].astype(float), np.nan)
            for ti in range(len(t)):
                gun = pd.Timestamp(t[ti], unit="s").floor("D")
                for la, lo in hc:
                    m = (np.abs(lat - la) <= .125)[:, None] & (np.abs(lon - lo) <= .125)[None, :]; v = V[ti][m]; v = v[np.isfinite(v)]
                    if log: v = v[v > 0]
                    if len(v) >= 3: sat.append([gun, la, lo, float(np.log10(v).mean() if log else v.mean())])
        s = pd.DataFrame(sat, columns=["tarih", "enlem", "boylam", "v"]).drop_duplicates(["tarih", "enlem", "boylam"])
        for (la, lo) in hc:
            x = s[(s.enlem == la) & (s.boylam == lo)].set_index("tarih").v.reindex(GUN[alan])
            parca.append(pd.DataFrame({"tarih": x.index, "enlem": la, "boylam": lo, ad: x.shift(1).rolling(7, min_periods=2).mean().values}))
        r = pd.concat(parca); sonuc = r if sonuc is None else sonuc.merge(r, on=["tarih", "enlem", "boylam"])
    return sonuc
def mur(alan, hc):
    sat = {}
    for f in sorted(glob.glob(os.path.join(HAM4, "erddap_mur", f"{alan}_*.nc"))):
        d = nc.Dataset(f); t = np.array(d["time"][:], float); lat = np.array(d["latitude"][:], float); lon = np.array(d["longitude"][:], float); S = np.ma.filled(d["analysed_sst"][:].astype(float), np.nan)
        dy = 0.01 * 111.2
        for ti in range(len(t)):
            gun = pd.Timestamp(t[ti], unit="s").floor("D"); F = S[ti]
            gy = np.gradient(F, lat, axis=0) / 111.2
            for (la, lo) in hc:
                dx = 111.32 * np.cos(np.radians(la))
                gx = np.gradient(F, lon, axis=1) / dx
                ii = np.where(np.abs(lat - la) <= .125)[0]; jj = np.where(np.abs(lon - lo) <= .125)[0]
                if len(ii) == 0 or len(jj) == 0: continue
                sub = F[np.ix_(ii, jj)]; g = np.hypot(gx[np.ix_(ii, jj)], gy[np.ix_(ii, jj)])
                if np.isfinite(sub).mean() >= 0.6: sat[(gun, la, lo)] = (float(np.nanmean(g)), float(np.nanstd(sub)))
    parca = []
    for (la, lo) in hc:
        gr = pd.Series({k[0]: v[0] for k, v in sat.items() if k[1] == la and k[2] == lo}).reindex(GUN[alan]); sd = pd.Series({k[0]: v[1] for k, v in sat.items() if k[1] == la and k[2] == lo}).reindex(GUN[alan])
        parca.append(pd.DataFrame({"tarih": GUN[alan], "enlem": la, "boylam": lo, "mur_grad3": roll(gr, 3, 2).values, "mur_std3": roll(sd, 3, 2).values}))
    return pd.concat(parca)
def sss(alan, hc):
    dos = sorted(glob.glob(os.path.join(HAM4, "erddap_sss", f"{alan}_*.nc")))
    if not dos: return None
    sat = []
    for f in dos:
        d = nc.Dataset(f); t = np.array(d["time"][:], float); lat = np.array(d["latitude"][:], float); lon = np.array(d["longitude"][:], float); V = np.ma.filled(d["sss"][:].astype(float), np.nan)
        for ti in range(len(t)):
            gun = pd.Timestamp(t[ti], unit="s").floor("D")
            for la, lo in hc:
                v = V[ti][np.argmin(np.abs(lat - la)), np.argmin(np.abs(lon - lo))]
                if np.isfinite(v): sat.append([gun, la, lo, float(v)])
    s = pd.DataFrame(sat, columns=["tarih", "enlem", "boylam", "v"]); parca = []
    for (la, lo) in hc:
        x = s[(s.enlem == la) & (s.boylam == lo)].set_index("tarih").v.reindex(GUN[alan])
        parca.append(pd.DataFrame({"tarih": GUN[alan], "enlem": la, "boylam": lo, "sss7": roll(x, 7, 2).values}))
    return pd.concat(parca)
def olay(alan, hc):
    o = oisst_m(hc) if alan == "M" else oisst_adr(hc); o = o.sort_values(["enlem", "boylam", "tarih"])
    g = o.groupby(["enlem", "boylam"]); o["sst_d7"] = o.sst - g.sst.shift(7); o["anom7"] = g.anom.transform(lambda s: s.rolling(7, min_periods=5).mean())
    for f in (era5(alan, hc), power(alan, hc), renk(alan, hc), mur(alan, hc)): o = o.merge(f, on=["tarih", "enlem", "boylam"], how="left")
    s = sss(alan, hc)
    if s is not None: o = o.merge(s, on=["tarih", "enlem", "boylam"], how="left")
    o = o.merge(cpc(alan), on="tarih", how="left")
    et = pd.read_csv(os.path.join(VERI, "musilaj_hucre_gunluk.csv" if alan == "M" else "adriyatik_hucre_gunluk.csv"), parse_dates=["tarih"])
    if alan == "M":
        o = o.merge(et.rename(columns={"musilaj_km2": "alan_km2"}), on=["tarih", "enlem", "boylam"], how="left"); o["gozlendi"] = o.gozlendi.fillna(0).astype(int); o["y"] = np.where(o.gozlendi == 1, (o.alan_km2 >= 0.5).astype(int), np.nan)
    else:
        o = o.merge(et.rename(columns={"muc_yama": "alan_km2"}), on=["tarih", "enlem", "boylam"], how="left"); o["gozlendi"] = o.yama.notna().astype(int); o["y"] = np.where(o.gozlendi == 1, o.y, np.nan)
        o["alan_km2"] = o.alan_km2 * 0.065536   # yama sayısı x 0,0655 km2 (yama = 256x256 piksel x 10 m)
    o.insert(0, "olay", "M2021" if alan == "M" else "A2024"); return o
if __name__ == "__main__":
    hc = hucreler(); parca = [olay(a, hc[a]) for a in ("M", "A")]; d = pd.concat(parca, ignore_index=True)
    d = d[(d.olay == "M2021") & (d.tarih >= "2021-01-01") | (d.olay == "A2024") & (d.tarih >= "2024-06-01")].copy()
    for k in d.columns:
        if d[k].dtype == float and k not in ("enlem", "boylam", "y"): d[k] = d[k].round(4)
    d.to_csv(os.path.join(VERI, "ozellikler_tur4.csv"), index=False)
    L = d[d.gozlendi == 1]; F = [c for c in d.columns if c not in ("olay", "tarih", "enlem", "boylam", "gozlendi", "y", "alan_km2", "yama", "muc_yama", "era_grid_lat", "era_grid_lon")]
    oz = {"satir": int(len(d)), "etiketli": {o: int((L.olay == o).sum()) for o in L.olay.unique()}, "ozellikler": F,
          "eksik_orani_etiketli": {o: {k: round(float(L[L.olay == o][k].isna().mean()), 3) for k in F} for o in L.olay.unique()},
          "aralik_etiketli": {o: {k: [round(float(L[L.olay == o][k].min()), 3), round(float(L[L.olay == o][k].max()), 3)] for k in F if L[L.olay == o][k].notna().any()} for o in L.olay.unique()}}
    json.dump(oz, open(os.path.join(VERI, "ozellikler_tur4_ozet.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps({"etiketli": oz["etiketli"], "eksik": oz["eksik_orani_etiketli"]}, ensure_ascii=False)[:3000])
