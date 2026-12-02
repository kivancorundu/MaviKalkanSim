"""NOAA PSL "ICOADS 1-degree Enhanced" aylık 1 derece ızgara dosyalarından dört bölge kutusunu ayıklar.
Kaynak: https://downloads.psl.noaa.gov/Datasets/icoads/1degree/global/enh/<değişken>.<mean|nobs>.nc  (ICOADS R3.0.0/3.0.2/3.0.3, NCEI kaynaklı)
Değişkenler: sst (°C), air (°C), wspd (m/s), slp (hPa), rhum (%). Her değişken için ortalama ve gözlem sayısı (nobs) dosyası.
Bölge değeri: bölge kutusuyla kesişen 1 derece hücrelerin gözlem-sayısı ağırlıklı ortalaması (gözlem sayısı 0 olan hücre sayılmaz).
Dikkat: veri AYLIKTIR ve 1 derece; Marmara'da ayda yalnızca birkaç ile birkaç yüz gemi/şamandıra gözlemi vardır.
Çıktı: data/icoads_aylik.csv (2001-01 ... 2021-12) ve data/icoads_ozet.json (SHA-256, kapsam).
Ham dosya klasörü: HAM2/icoads_psl_enh_<değişken>_<mean|nobs>/ (ham veri depoya konmaz)."""
import os, sys, csv, json, datetime as dt
import numpy as np, netCDF4 as nc
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
HAM2 = os.environ.get("HAM2", "/tmp/claude-0/-home-user-MaviKalkanSim/b29f5572-d255-58b5-856d-61099332c843/scratchpad/veri_ham2")
VARS = ["sst", "air", "wspd", "slp", "rhum"]
BASLA, BITIS = dt.date(2001, 1, 1), dt.date(2021, 12, 1)

def ac(v, k):
    yol = os.path.join(HAM2, f"icoads_psl_enh_{v}_{k}", f"{v}.{k}.nc")
    return yol, nc.Dataset(yol)

if __name__ == "__main__":
    D = {v: {k: ac(v, k) for k in ("mean", "nobs")} for v in VARS}
    d0 = D["sst"]["mean"][1]
    lat = d0["lat"][:]; lon = d0["lon"][:]; t = d0["time"][:]
    tarih = [dt.date(1800, 1, 1) + dt.timedelta(float(x)) for x in t]
    ti = [i for i, g in enumerate(tarih) if BASLA <= g <= BITIS]
    satir = []; sha = {}
    for v in VARS:
        for k in ("mean", "nobs"):
            sha[f"{v}.{k}.nc"] = sha256(D[v][k][0])
    for b, info in BOLGELER.items():
        ii = np.where((lat + .5 > info["lat"][0]) & (lat - .5 < info["lat"][1]))[0]
        jj = np.where((lon + .5 > info["lon"][0]) & (lon - .5 < info["lon"][1]))[0]
        for v in VARS:
            M = D[v]["mean"][1][v]; N = D[v]["nobs"][1][v]
            for i in ti:
                m = np.ma.filled(M[i][np.ix_(ii, jj)].astype(float), np.nan)
                n = np.ma.filled(N[i][np.ix_(ii, jj)].astype(float), 0)
                ok = np.isfinite(m) & (n > 0)
                nn = float(n[ok].sum())
                ort = float((m[ok] * n[ok]).sum() / nn) if nn > 0 else None
                satir.append([b, f"{tarih[i]:%Y-%m}", v, "" if ort is None else round(ort, 3), int(nn), int(ok.sum())])
    with open(os.path.join(VERI, "icoads_aylik.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["bolge", "ay", "degisken", "ortalama", "n_gozlem", "n_hucre"]); w.writerows(satir)
    kutular = {}
    for b, info in BOLGELER.items():
        ii = np.where((lat + .5 > info["lat"][0]) & (lat - .5 < info["lat"][1]))[0]; jj = np.where((lon + .5 > info["lon"][0]) & (lon - .5 < info["lon"][1]))[0]
        kutular[b] = {"enlem_hucre_merkezleri": [float(x) for x in lat[ii]], "boylam_hucre_merkezleri": [float(x) for x in lon[jj]]}
    json.dump({"kaynak": "NOAA PSL ICOADS 1-degree Enhanced (R3.0.0 1800-2014; R3.0.2 2015-202507; R3.0.3 202508-)", "ilk_ay": f"{tarih[0]:%Y-%m}", "son_ay": f"{tarih[-1]:%Y-%m}",
               "sha256": sha, "boyutlar_bayt": {n: os.path.getsize(D[n.split('.')[0]][n.split('.')[1][:4]][0]) for n in sha},
               "hucreler": kutular, "satir": len(satir)}, open(os.path.join(VERI, "icoads_ozet.json"), "w"), indent=1, ensure_ascii=False)
    print(len(satir), "satır;", {b: kutular[b] for b in kutular})
