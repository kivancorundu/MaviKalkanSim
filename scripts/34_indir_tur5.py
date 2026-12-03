"""Tur 5 ham veri indirme (erişim 2026-12-03): çok yıllı Marmara serileri (2002-2025), 22 OISST hücresi.
  openmeteo : (KULLANILAMADI: günlük API kotası doldu, HTTP 429 "Daily API request limit exceeded"; yerine power)
  power     : NASA POWER günlük nokta (MERRA-2): WS10M, T2M, PS; Marmara 22 hücre 2002-06-01..2025-12-31 (P_*.json), Kuzey Adriyatik 20 hücre 2024-04-01..2024-08-05 (A_*.json).
  oisst     : NOAA CoastWatch ERDDAP ncdcOisst21Agg_LonPM180 (sst, anom), yıl başına bir .nc, Marmara kutusu.
  chl       : NOAA CoastWatch ERDDAP erdMH1chla1day_R2022SQ (Aqua MODIS 4 km günlük klorofil-a, R2022SQ), yıl başına bir .nc, Marmara kutusu.
Her kaynak HAM5/<ad>/ altında kendi klasöründe; ham dosyalar depoya konmaz; SHA-256 data/sha256_tur5.json. Ağ hatasında 4 kez yeniden dener. Kullanım: HAM5=/yol python3 -I scripts/34_indir_tur5.py openmeteo oisst chl"""
import os, sys, json, time, hashlib, urllib.request, urllib.parse
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import VERI
HAM5 = os.environ.get("HAM5", "/tmp/claude-0/-home-user-MaviKalkanSim/b29f5572-d255-58b5-856d-61099332c843/scratchpad/veri_ham5")
def hucreler():
    o = pd.read_csv(os.path.join(VERI, "oisst_gunluk.csv")); m = o[o.bolge == "marmara"][["enlem", "boylam"]].drop_duplicates().sort_values(["enlem", "boylam"]); return [tuple(r) for r in m.values.tolist()]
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
            print("  hata", k, str(e)[:120], url[:100], flush=True)
            if k < tekrar: time.sleep(min(2 ** (k + 1), 60) if '429' not in str(e) else 65)
    return None
def sha(yol):
    h = hashlib.sha256()
    with open(yol, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
def kaydet(ad, dosyalar, ek=None):
    p = os.path.join(VERI, "sha256_tur5.json"); d = json.load(open(p)) if os.path.exists(p) else {}
    d[ad] = {"erisim": "2026-12-03", "dosyalar": {os.path.relpath(f, HAM5): {"bayt": os.path.getsize(f), "sha256": sha(f)} for f in dosyalar if f and os.path.exists(f)}}
    if ek: d[ad]["not"] = ek
    json.dump(d, open(p, "w"), indent=1, ensure_ascii=False)
def openmeteo():
    """Hücre -> ERA5 ızgara noktası eşlemesi için önce 1 günlük küçük istek; sonra benzersiz ızgara noktası ve YIL başına istek (büyük istekler 429/bağlantı sıfırlama veriyor)."""
    eslem = {}; out = []
    for la, lo in hucreler():
        q = urllib.parse.urlencode({"latitude": la, "longitude": lo, "start_date": "2021-05-01", "end_date": "2021-05-01", "daily": "wind_speed_10m_mean", "models": "era5", "timezone": "UTC"})
        yol = indir("https://archive-api.open-meteo.com/v1/archive?" + q, os.path.join(HAM5, "openmeteo_era5_gunluk", f"harita_{la}_{lo}.json")); d = json.load(open(yol)); eslem[f"{la}_{lo}"] = [d["latitude"], d["longitude"]]; out.append(yol); time.sleep(1.0)
    json.dump(eslem, open(os.path.join(HAM5, "openmeteo_era5_gunluk", "hucre_izgara_eslem.json"), "w"))
    for glat, glon in sorted({tuple(v) for v in eslem.values()}):
        for y in range(2002, 2026):
            q = urllib.parse.urlencode({"latitude": glat, "longitude": glon, "start_date": f"{y}-01-01", "end_date": f"{y}-12-31", "daily": "wind_speed_10m_mean,temperature_2m_mean,pressure_msl_mean", "models": "era5", "wind_speed_unit": "ms", "timezone": "UTC"})
            out.append(indir("https://archive-api.open-meteo.com/v1/archive?" + q, os.path.join(HAM5, "openmeteo_era5_gunluk", f"G_{glat}_{glon}_{y}.json"), tekrar=6)); time.sleep(3.0)
    kaydet("openmeteo_era5_gunluk", out)
def power():
    out = []
    for la, lo in hucreler():
        q = urllib.parse.urlencode({"parameters": "WS10M,T2M,PS", "community": "RE", "longitude": lo, "latitude": la, "start": "20020601", "end": "20251231", "format": "JSON"})
        out.append(indir("https://power.larc.nasa.gov/api/temporal/daily/point?" + q, os.path.join(HAM5, "power_merra2_gunluk", f"P_{la}_{lo}.json"), tekrar=4)); time.sleep(0.5)
    T4 = pd.read_csv(os.path.join(VERI, "ozellikler_tur4.csv")); a = T4[T4.olay == "A2024"][["enlem", "boylam"]].drop_duplicates().sort_values(["enlem", "boylam"])
    for la, lo in a.values.tolist():
        q = urllib.parse.urlencode({"parameters": "WS10M,T2M,PS", "community": "RE", "longitude": lo, "latitude": la, "start": "20240401", "end": "20240805", "format": "JSON"})
        out.append(indir("https://power.larc.nasa.gov/api/temporal/daily/point?" + q, os.path.join(HAM5, "power_merra2_gunluk", f"A_{la}_{lo}.json"), tekrar=4)); time.sleep(0.5)
    kaydet("power_merra2_gunluk", out, ek={"api": "power.larc.nasa.gov/api/temporal/daily/point", "parametreler": "WS10M,T2M,PS", "zaman_standardi": "LST"})
def erd(ad, ds, var, kutu, yil0, yil1, boyut=False):
    out = []; la0, la1, lo0, lo1 = kutu
    for y in range(yil0, yil1 + 1):
        t0 = f"{y}-01-01T00:00:00Z" if not (ds.startswith("erdMH1") and y == 2002) else "2002-07-04T00:00:00Z"
        for sira in (f"[({la0}):1:({la1})]", f"[({la1}):1:({la0})]"):
            z = "%5B(0.0):1:(0.0)%5D" if boyut else ""
            q = f"https://coastwatch.pfeg.noaa.gov/erddap/griddap/{ds}.nc?" + "".join(f"{v}%5B({t0}):1:({y}-12-31T23:59:59Z)%5D{z}" + sira.replace("[", "%5B").replace("]", "%5D") + f"%5B({lo0}):1:({lo1})%5D," for v in var).rstrip(",")
            r = indir(q, os.path.join(HAM5, ad, f"M_{y}.nc"), tekrar=1, zaman=600)
            if r: out.append(r); break
    kaydet(ad, out, ek={"erddap": ds, "degisken": var, "kutu_la0_la1_lo0_lo1": kutu})
if __name__ == "__main__":
    for a in sys.argv[1:]:
        print("==", a, flush=True)
        if a == "openmeteo": openmeteo()
        elif a == "power": power()
        elif a == "oisst": erd("oisst_erddap", "ncdcOisst21Agg_LonPM180", ["sst", "anom"], (40.1, 41.1, 26.9, 29.4), 2002, 2025, boyut=True)
        elif a == "chl": erd("chl_erddap", "erdMH1chla1day_R2022SQ", ["chlor_a"], (40.2, 41.25, 26.8, 30.2), 2002, 2025)
        else: raise SystemExit("bilinmeyen " + a)
