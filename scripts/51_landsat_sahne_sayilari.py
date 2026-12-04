"""Tur 6: Landsat 5/7 sahne bulunabilirliği (yalnız STAC üstverisi sayımı; piksel okunmaz). Pencereler bölüm 28.4; yol 180/181, satır 31/32; bulut <= %60, T1.
Çıktı: data/landsat_sahne_sayilari.json. Kullanım: python3 -I scripts/51_landsat_sahne_sayilari.py"""
import os, sys, json, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sp = importlib.util.spec_from_file_location("lo", os.path.join(HERE, "46_landsat_oku.py")); lo = importlib.util.module_from_spec(sp); sp.loader.exec_module(lo)
from common import VERI
PEN = [("W1", "2007-10-01", "2008-01-31"), ("C1", "2009-10-01", "2010-01-31"), ("W2", "2008-10-01", "2008-11-30"), ("C2", "2010-10-01", "2011-01-31"), ("C3", "2006-10-01", "2007-01-31")]
out = {}
for pen, t0, t1 in PEN:
    o = {"sahne": 0, "tarih": set(), "platform": {}, "yol_satir": {}}
    for yol, satir in [(180, 31), (180, 32), (181, 31), (181, 32)]:
        L = lo.arama(yol, satir, t0, t1, 60.0); o["yol_satir"][f"{yol}/{satir}"] = len(L)
        for f in L:
            o["sahne"] += 1; o["tarih"].add(f["properties"]["datetime"][:10]); o["platform"][f["properties"]["platform"]] = o["platform"].get(f["properties"]["platform"], 0) + 1
    o["tarih"] = len(o["tarih"]); out[pen] = o; print(pen, o, flush=True)
json.dump(out, open(os.path.join(VERI, "landsat_sahne_sayilari.json"), "w"), ensure_ascii=False, indent=1)
