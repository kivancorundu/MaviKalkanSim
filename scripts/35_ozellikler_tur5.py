"""Tur 5 çok yıllı Marmara özellik tablosu (22 OISST hücresi x gün, 2002-06-01..2025-12-31). Her özellik yalnızca o gün ve ÖNCESİNİ kullanır.
Girdiler (HAM5 altında, her kaynak kendi klasöründe; scripts/34_indir_tur5.py):
  OISST v2.1 (ERDDAP ncdcOisst21Agg_LonPM180): sst, anom (1971-2000 iklimine göre), sst_d7 = sst(t)-sst(t-7), anom7 = anom 7 gün ort. (>=5 geçerli)
  NASA POWER günlük nokta (MERRA-2; LST günü): met_w3, met_w7 (WS10M rüzgâr hızı 3/7 gün ort.), met_calm7 (son 7 günde günlük ort. rüzgâr < 3 m/s olan gün oranı), met_t3 (T2M hava sıc. 3 gün ort.), met_dps3 (PS yüzey basıncı: 3 gün ort. eksi önceki 30 günün [t-32..t-3] ort., hPa; hücre yüksekliği/ofset etkisini ortadan kaldırır)
  (Open-Meteo ERA5 günlük kotası dolduğu için ERA5 yerine POWER/MERRA-2 kullanıldı; docs/RAPOR.md bölüm 24 düzeltme notu)
  Aqua MODIS R2022SQ 4 km klorofil-a (ERDDAP erdMH1chla1day_R2022SQ): chl7n = hücre-gün (>=3 geçerli piksel) log10 ortalamasının t-7..t-1 ortalaması (>=2 geçerli gün); chl_gun = hücre-gün log10 klorofil (yalnız proxy hedefi için)
Çıktı: data/ozellikler_tur5.csv.gz (tarih, enlem, boylam, özellikler). Etiketle ilişkisi İÇERMEZ."""
import os, sys, glob, json
import numpy as np, pandas as pd, netCDF4 as nc
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import VERI
HAM5 = os.environ.get("HAM5", "/tmp/claude-0/-home-user-MaviKalkanSim/b29f5572-d255-58b5-856d-61099332c843/scratchpad/veri_ham5")
GUN = pd.date_range("2002-06-01", "2025-12-31")
def hucreler():
    o = pd.read_csv(os.path.join(VERI, "oisst_gunluk.csv")); m = o[o.bolge == "marmara"][["enlem", "boylam"]].drop_duplicates().sort_values(["enlem", "boylam"]); return [tuple(r) for r in m.values.tolist()]
def roll(s, n, mp, f="mean"): return getattr(s.rolling(n, min_periods=mp), f)()
def oisst(hc):
    S = {}; A = {}
    for f in sorted(glob.glob(os.path.join(HAM5, "oisst_erddap", "M_*.nc"))):
        d = nc.Dataset(f); t = np.array(d["time"][:], float); lat = np.array(d["latitude"][:], float); lon = np.array(d["longitude"][:], float)
        sst = np.ma.filled(d["sst"][:].astype(float), np.nan); an = np.ma.filled(d["anom"][:].astype(float), np.nan)
        sst = sst[:, 0] if sst.ndim == 4 else sst; an = an[:, 0] if an.ndim == 4 else an
        gun = pd.to_datetime(t, unit="s").floor("D")
        for la, lo in hc:
            i = int(np.argmin(np.abs(lat - la))); j = int(np.argmin(np.abs(lon - lo)))
            S.setdefault((la, lo), []).append(pd.Series(sst[:, i, j], index=gun)); A.setdefault((la, lo), []).append(pd.Series(an[:, i, j], index=gun))
    dd = lambda L: (lambda x: x[~x.index.duplicated(keep='first')])(pd.concat(L))   # yıl dosyaları ertesi yılın 1 Ocak gününü de içerir
    return {k: (dd(S[k]).reindex(GUN), dd(A[k]).reindex(GUN)) for k in S}
def met_seri(js):
    d = json.load(open(js))["properties"]["parameter"]; ix = pd.to_datetime(list(d["WS10M"]), format="%Y%m%d")
    S = pd.DataFrame({"w": list(d["WS10M"].values()), "t": list(d["T2M"].values()), "ps": list(d["PS"].values())}, index=ix).replace(-999.0, np.nan); return S
def met_ozellik(S, idx):
    S = S.reindex(idx); w = S.w; calm = (w < 3.0).astype(float).where(w.notna()); ps = S.ps * 10.0
    return pd.DataFrame({"met_w3": roll(w, 3, 2), "met_w7": roll(w, 7, 5), "met_calm7": roll(calm, 7, 5), "met_t3": roll(S.t, 3, 2), "met_dps3": roll(ps, 3, 2) - roll(ps.shift(3), 30, 20)}, index=idx)
def era5(hc):
    return {(la, lo): met_ozellik(met_seri(os.path.join(HAM5, "power_merra2_gunluk", f"P_{la}_{lo}.json")), GUN) for la, lo in hc}
def chl(hc):
    sat = {}
    for f in sorted(glob.glob(os.path.join(HAM5, "chl_erddap", "M_*.nc"))):
        d = nc.Dataset(f); t = np.array(d["time"][:], float); lat = np.array(d["latitude"][:], float); lon = np.array(d["longitude"][:], float); V = np.ma.filled(d["chlor_a"][:].astype(float), np.nan)
        for ti in range(len(t)):
            gun = pd.Timestamp(t[ti], unit="s").floor("D")
            for la, lo in hc:
                m = (np.abs(lat - la) <= .125)[:, None] & (np.abs(lon - lo) <= .125)[None, :]; v = V[ti][m]; v = v[np.isfinite(v) & (v > 0)]
                if len(v) >= 3: sat[(la, lo, gun)] = float(np.log10(v).mean())
    return sat
if __name__ == "__main__":
    hc = hucreler(); O = oisst(hc); E = era5(hc); C = chl(hc); parca = []
    for la, lo in hc:
        s, a = O[(la, lo)]; e = E[(la, lo)]
        cg = pd.Series({k[2]: v for k, v in C.items() if k[0] == la and k[1] == lo}).reindex(GUN)
        parca.append(pd.DataFrame({"tarih": GUN, "enlem": la, "boylam": lo, "sst": s.values, "anom": a.values, "sst_d7": (s - s.shift(7)).values, "anom7": roll(a, 7, 5).values,
                                   "met_w3": e.met_w3.values, "met_w7": e.met_w7.values, "met_calm7": e.met_calm7.values, "met_t3": e.met_t3.values, "met_dps3": e.met_dps3.values,
                                   "chl_gun": cg.values, "chl7n": roll(cg.shift(1), 7, 2).values}))
    D = pd.concat(parca); D.tarih = D.tarih.dt.strftime("%Y-%m-%d")
    # Adriyatik 2024 (yalnız met_* aktarım testi için): data/ozellikler_tur5_adriyatik.csv.gz
    T4 = pd.read_csv(os.path.join(VERI, "ozellikler_tur4.csv")); ac = T4[T4.olay == "A2024"][["enlem", "boylam"]].drop_duplicates().sort_values(["enlem", "boylam"]); gi = pd.date_range("2024-04-01", "2024-08-05"); ap = []
    for la, lo in ac.values.tolist():
        m = met_ozellik(met_seri(os.path.join(HAM5, "power_merra2_gunluk", f"A_{la}_{lo}.json")), gi); m.insert(0, "boylam", lo); m.insert(0, "enlem", la); m.insert(0, "tarih", gi.strftime("%Y-%m-%d")); ap.append(m)
    pd.concat(ap).round(4).to_csv(os.path.join(VERI, "ozellikler_tur5_adriyatik.csv.gz"), index=False)
    D.round(4).to_csv(os.path.join(VERI, "ozellikler_tur5.csv.gz"), index=False)
    print(D.shape, D.isna().mean().round(3).to_dict())
