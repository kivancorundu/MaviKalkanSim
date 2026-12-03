"""Tur 4 ham veri indirme (erişim tarihi 2026-12-03). Her kaynak HAM4/<ad>/ altında kendi klasörüne iner; ham dosyalar depoya konmaz.
Kullanım: HAM4=/yol python3 -I scripts/24_indir_tur4.py <oisst_adr|openmeteo|power|cpc2024|erddap_<ad>|hepsi>
Alanlar: M = Marmara 2020-11-20..2021-08-31 (22 OISST hücresi, data/oisst_gunluk.csv), A = Kuzey Adriyatik 2024-05-01..2024-07-31 (20 hücre, data/adriyatik_hucre_gunluk.csv).
Ağ başarısızlığında 4 kez yeniden dener (2/4/8/16 sn). Proxy atlanmaz."""
import os, sys, json, time, hashlib, urllib.request, urllib.parse
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import VERI
HAM4 = os.environ.get("HAM4", "/tmp/claude-0/-home-user-MaviKalkanSim/b29f5572-d255-58b5-856d-61099332c843/scratchpad/veri_ham4")
M_GUN = ("2020-11-20", "2021-08-31"); A_GUN = ("2024-05-01", "2024-07-31")
def hucreler():
    o = pd.read_csv(os.path.join(VERI, "oisst_gunluk.csv")); m = o[o.bolge == "marmara"][["enlem", "boylam"]].drop_duplicates().sort_values(["enlem", "boylam"])
    a = pd.read_csv(os.path.join(VERI, "adriyatik_hucre_gunluk.csv"))[["enlem", "boylam"]].drop_duplicates().sort_values(["enlem", "boylam"])
    return {"M": [tuple(r) for r in m.values.tolist()], "A": [tuple(r) for r in a.values.tolist()]}
def indir(url, yol, tekrar=4, zaman=300):
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    if os.path.exists(yol) and os.path.getsize(yol) > 0: return yol
    for k in range(tekrar + 1):
        try:
            rq = urllib.request.Request(url, headers={"User-Agent": "veri-arama/1.0"})
            with urllib.request.urlopen(rq, timeout=zaman) as r, open(yol + ".part", "wb") as f:
                while True:
                    b = r.read(1 << 20)
                    if not b: break
                    f.write(b)
            os.replace(yol + ".part", yol); return yol
        except Exception as e:
            print("  hata", k, str(e)[:120], url[:110], flush=True)
            if k < tekrar: time.sleep(2 ** (k + 1))
    return None
def sha(yol):
    h = hashlib.sha256()
    with open(yol, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
def kaydet(ad, dosyalar, ek=None):
    p = os.path.join(VERI, "sha256_tur4.json"); d = json.load(open(p)) if os.path.exists(p) else {}
    d[ad] = {"erisim": "2026-12-03", "dosyalar": {os.path.relpath(f, HAM4): {"bayt": os.path.getsize(f), "sha256": sha(f)} for f in dosyalar if f and os.path.exists(f)}}
    if ek: d[ad]["not"] = ek
    json.dump(d, open(p, "w"), indent=1, ensure_ascii=False)

def oisst_adr():
    gunler = pd.date_range(*A_GUN); out = []
    for t in gunler:
        u = f"https://noaa-cdr-sea-surface-temp-optimum-interpolation-pds.s3.amazonaws.com/data/v2.1/avhrr/{t:%Y%m}/oisst-avhrr-v02r01.{t:%Y%m%d}.nc"
        out.append(indir(u, os.path.join(HAM4, "oisst_adr_2024", f"oisst-avhrr-v02r01.{t:%Y%m%d}.nc")))
    kaydet("oisst_adr_2024", out)
def openmeteo():
    H = "wind_speed_10m,wind_direction_10m,wind_gusts_10m,temperature_2m,dew_point_2m,surface_pressure,pressure_msl,shortwave_radiation,precipitation,cloud_cover,relative_humidity_2m"
    hc = hucreler(); out = []
    for alan, (a, b) in (("M", M_GUN), ("A", A_GUN)):
        for i, (la, lo) in enumerate(hc[alan]):
            q = urllib.parse.urlencode({"latitude": la, "longitude": lo, "start_date": a, "end_date": b, "hourly": H, "models": "era5", "wind_speed_unit": "ms", "timezone": "UTC"})
            out.append(indir("https://archive-api.open-meteo.com/v1/archive?" + q, os.path.join(HAM4, "openmeteo_era5", f"{alan}_{la}_{lo}.json")))
            time.sleep(0.4)
    kaydet("openmeteo_era5", out)
def power():
    P = "ALLSKY_SFC_SW_DWN,CLRSKY_SFC_SW_DWN,T2M,WS10M,PRECTOTCORR,RH2M,PS,AOD_55"
    hc = hucreler(); out = []
    for alan, (a, b) in (("M", M_GUN), ("A", A_GUN)):
        for la, lo in hc[alan]:
            q = f"parameters={P}&community=RE&longitude={lo}&latitude={la}&start={a.replace('-','')}&end={b.replace('-','')}&format=JSON"
            out.append(indir("https://power.larc.nasa.gov/api/temporal/daily/point?" + q, os.path.join(HAM4, "nasa_power", f"{alan}_{la}_{lo}.json")))
            time.sleep(0.5)
    kaydet("nasa_power", out)
def cpc2024():
    kaydet("cpc_precip_2024", [indir("https://downloads.psl.noaa.gov/Datasets/cpc_global_precip/precip.2024.nc", os.path.join(HAM4, "cpc_precip_2024", "precip.2024.nc"))])
ERD = {"chl": ("erdMH1chla1day_R2022SQ", "chlor_a"), "poc": ("erdMPOC1day_R2022SQ", "poc"), "kd490": ("erdMH1kd4901day_R2022SQ", "Kd_490"), "cflh": ("erdMH1cflh1day_R2022SQ", "nflh"),
       "mur": ("jplMURSST41", "analysed_sst"), "sss": ("coastwatchSMOSv662SSS1day", "sss"),
       "ccichl": ("pmlEsaCCI60OceanColorDaily", "chlor_a"), "cciadg": ("pmlEsaCCI60OceanColorDaily", "adg_443"), "ccibbp": ("pmlEsaCCI60OceanColorDaily", "bbp_560")}
KUTU = {"M": (40.2, 41.25, 26.8, 30.2), "A": (43.9, 45.8, 12.0, 13.3)}
def erddap(kisa):
    ds, var = ERD[kisa]; out = []; adim = 30 if kisa == "mur" else 90
    for alan, (a, b) in (("M", M_GUN), ("A", A_GUN)):
        la0, la1, lo0, lo1 = KUTU[alan]; gun = pd.date_range(a, b)
        for k in range(0, len(gun), adim):
            t0, t1 = gun[k], gun[min(k + adim, len(gun)) - 1]
            for sira in (f"[({la1}):1:({la0})]", f"[({la0}):1:({la1})]"):
                q = f"https://coastwatch.pfeg.noaa.gov/erddap/griddap/{ds}.nc?{var}%5B({t0:%Y-%m-%d}T00:00:00Z):1:({t1:%Y-%m-%d}T23:59:59Z)%5D" + sira.replace("[", "%5B").replace("]", "%5D") + f"%5B({lo0}):1:({lo1})%5D"
                yol = os.path.join(HAM4, f"erddap_{kisa}", f"{alan}_{t0:%Y%m%d}_{t1:%Y%m%d}.nc")
                r = indir(q, yol, tekrar=2, zaman=600)
                if r: out.append(r); break
    kaydet(f"erddap_{kisa}_{ds}", out, ek={"erddap": ds, "degisken": var})
if __name__ == "__main__":
    for a in sys.argv[1:]:
        print("==", a, flush=True)
        if a == "oisst_adr": oisst_adr()
        elif a == "openmeteo": openmeteo()
        elif a == "power": power()
        elif a == "cpc2024": cpc2024()
        elif a.startswith("erddap_"): erddap(a[7:])
        else: raise SystemExit("bilinmeyen " + a)
