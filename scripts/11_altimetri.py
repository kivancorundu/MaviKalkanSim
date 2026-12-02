"""NOAA CoastWatch/OceanWatch "Sea Surface Height Anomalies and Geostrophic Currents from Altimetry, Global, 2017-present" (ERDDAP: nesdisSSH1day)
günlük 0,25 derece deniz yüzeyi yüksekliği anomalisi (sla) ve mutlak jeostrofik hız (ugos, vgos) alanlarından girdap-etkinliği özellikleri üretir.
Bu bir girdap ATLASI DEĞİLDİR (tek tek girdap saptaması yoktur). Dosyadaki ugos/vgos (mutlak jeostrofik hız) Karadeniz'de ve Marmara'da hiç değer içermez
(MDT yok); bu yüzden her yerde aynı yöntemle SLA gradyanından anomali jeostrofik hız ve girdap kinetik enerjisi (EKE) hesaplanır:
    u' = -(g/f) d(sla)/dy,  v' = (g/f) d(sla)/dx,  EKE = 0,5 (u'^2 + v'^2)   (g = 9,81 m/s^2, f = 2 Omega sin(enlem); merkezi fark, 0,25 derece)
Birim cm^2/s^2. Bir hücrenin dört komşusundan biri boşsa o hücrenin EKE değeri boştur. Marmara'da 0,25 derece altimetri çok kabadır;
günlerin yalnızca ~%20-45'inde SLA değeri vardır ve komşu eksikliği yüzünden EKE neredeyse hiç hesaplanamaz.
Girdi (ham): HAM2/noaa_nesdisSSH1day/ssh_{a,b,c}.nc (ERDDAP .nc; sla, ugos, vgos; enlem 35-43, boylam 22-42; 2017-02-13 ... 2021-09-05).
Çıktı: data/altimetri_marmara_hucre_gunluk.csv (OISST hücresine en yakın altimetri hücresi), data/altimetri_bolge_gunluk.csv (kutu ortalamaları), data/altimetri_ozet.json."""
import os, sys, json, glob
import numpy as np, pandas as pd, netCDF4 as nc
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
HAM2 = os.environ.get("HAM2", "/tmp/claude-0/-home-user-MaviKalkanSim/b29f5572-d255-58b5-856d-61099332c843/scratchpad/veri_ham2")
KLASOR = os.path.join(HAM2, "noaa_nesdisSSH1day")
BASLA, BITIS = pd.Timestamp("2020-12-01"), pd.Timestamp("2021-08-31")
# Dört bölge kutusu + iki komşu kutu (Çanakkale Boğazı çıkışı/Kuzey Ege ve Karadeniz batısı, İstanbul Boğazı çıkışı). Kutular bu projede seçildi.
KUTULAR = dict({k: (b["lon"], b["lat"]) for k, b in BOLGELER.items()},
               kuzey_ege=((24.5, 26.5), (39.5, 40.5)), karadeniz_bati=((28.5, 31.0), (41.0, 42.0)))

def oku():
    dosyalar = sorted(glob.glob(os.path.join(KLASOR, "ssh_*.nc")))
    t = []; S = []; U = []; V = []
    for f in dosyalar:
        d = nc.Dataset(f)
        lat = d["latitude"][:]; lon = d["longitude"][:]
        t.append(pd.to_datetime(np.array(d["time"][:], dtype="float64"), unit="s"))
        S.append(np.ma.filled(d["sla"][:], np.nan)); U.append(np.ma.filled(d["ugos"][:], np.nan)); V.append(np.ma.filled(d["vgos"][:], np.nan))
        d.close()
    return dosyalar, np.array(lat), np.array(lon), pd.DatetimeIndex(np.concatenate(t)), np.concatenate(S), np.concatenate(U), np.concatenate(V)

if __name__ == "__main__":
    dosyalar, lat, lon, T, S, U, V = oku()
    R, OM, G = 6371000.0, 7.2921e-5, 9.81
    dy = R * np.radians(np.gradient(lat))                              # m (enlem adımı)
    dx = R * np.cos(np.radians(lat))[:, None] * np.radians(np.gradient(lon))[None, :]
    f = (2 * OM * np.sin(np.radians(lat)))[:, None]
    dsdy = np.gradient(S, axis=1) / dy[None, :, None]; dsdx = np.gradient(S, axis=2) / dx[None, :, :]
    EKE = 0.5 * ((G / f) ** 2) * (dsdy ** 2 + dsdx ** 2) * 1e4      # cm^2/s^2 (u'=-(g/f)dS/dy, v'=(g/f)dS/dx)
    pen = (T >= BASLA) & (T <= BITIS)
    Tp = T[pen]; Sp = S[pen]; Ep = EKE[pen]
    # 1) Marmara OISST hücresine en yakın altimetri hücresi
    o = pd.read_csv(os.path.join(VERI, "oisst_gunluk.csv")); hucre = sorted(set(map(tuple, o[o.bolge == "marmara"][["enlem", "boylam"]].drop_duplicates().values.tolist())))
    satir = []; uzak = []
    for la, lo in hucre:
        i = int(np.argmin(abs(lat - la))); j = int(np.argmin(abs(lon - lo)))
        uzak.append(float(np.hypot(lat[i] - la, (lon[j] - lo) * np.cos(np.radians(la)))))
        for k, g in enumerate(Tp):
            satir.append([f"{g:%Y-%m-%d}", la, lo, float(lat[i]), float(lon[j]),
                          "" if not np.isfinite(Sp[k, i, j]) else round(float(Sp[k, i, j]), 4), "" if not np.isfinite(Ep[k, i, j]) else round(float(Ep[k, i, j]), 3)])
    pd.DataFrame(satir, columns=["tarih", "enlem", "boylam", "alt_enlem", "alt_boylam", "sla_m", "eke_cm2s2"]).to_csv(os.path.join(VERI, "altimetri_marmara_hucre_gunluk.csv"), index=False)
    # 2) kutu ortalamaları
    bs = []
    ozet = {}
    for ad, ((lo0, lo1), (la0, la1)) in KUTULAR.items():
        ii = np.where((lat >= la0) & (lat <= la1))[0]; jj = np.where((lon >= lo0) & (lon <= lo1))[0]
        sub_s = Sp[:, ii][:, :, jj]; sub_e = Ep[:, ii][:, :, jj]
        for k, g in enumerate(Tp):
            ok = np.isfinite(sub_s[k])
            bs.append([f"{g:%Y-%m-%d}", ad, "" if not ok.any() else round(float(np.nanmean(sub_s[k])), 4),
                       "" if not np.isfinite(sub_e[k]).any() else round(float(np.nanmean(sub_e[k])), 3), int(ok.sum())])
        ozet[ad] = {"kutu": {"boylam": [lo0, lo1], "enlem": [la0, la1]}, "hucre_sayisi": int(len(ii) * len(jj)),
                    "gecerli_hucre_gun_orani": float(np.isfinite(Sp[:, ii][:, :, jj]).mean())}
    pd.DataFrame(bs, columns=["tarih", "kutu", "sla_m", "eke_cm2s2", "n_hucre"]).to_csv(os.path.join(VERI, "altimetri_bolge_gunluk.csv"), index=False)
    ozet["marmara_hucre_en_yakin_uzaklik_derece"] = {"min": min(uzak), "maks": max(uzak)}
    ozet["marmara_hucre_gecerli_gun_orani"] = {f"{la}_{lo}": float(np.isfinite(Sp[:, int(np.argmin(abs(lat - la))), int(np.argmin(abs(lon - lo)))]).mean()) for la, lo in hucre}
    ozet["eksik_gunler_2017_2021"] = int(len(pd.date_range(T[0], T[-1])) - len(T))
    ozet["dosyalar"] = {os.path.basename(f): {"sha256": sha256(f), "bayt": os.path.getsize(f)} for f in dosyalar}
    ozet["zaman"] = [str(T[0].date()), str(T[-1].date())]
    json.dump(ozet, open(os.path.join(VERI, "altimetri_ozet.json"), "w"), indent=1)
    print(json.dumps({k: (v if k != "dosyalar" else "...") for k, v in ozet.items() if k != "marmara_hucre_gecerli_gun_orani"}, indent=0)[:1800])
