"""Zenodo 10.5281/zenodo.16753790 (METU-IMS, Örek vd., CC BY 4.0): "CTD data from South-Western Black Sea, September 2021" (R/V Bilim-2, BRIDGE-BS).
Güneybatı Karadeniz (İstanbul Boğazı kuzeyi), Eylül 2021. MARMARA DEĞİL ve etiket dönemi (Oca-Tem 2021) dışındadır; modele girmez. Yalnızca varlığını/özetini belgelemek için özetlenir.
Çıktı: data/bridgebs_ctd_2021_ozet.json. Ham: HAM2/zenodo_16753790_bridgebs_ctd/BRIDGE-BS_METU-IMS_Sep21_CTD.txt"""
import os, sys, json, io
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
HAM2 = os.environ.get("HAM2", "/tmp/claude-0/-home-user-MaviKalkanSim/b29f5572-d255-58b5-856d-61099332c843/scratchpad/veri_ham2")
if __name__ == "__main__":
    f = os.path.join(HAM2, "zenodo_16753790_bridgebs_ctd", "BRIDGE-BS_METU-IMS_Sep21_CTD.txt")
    d = pd.read_csv(f, sep="\t", dtype=str)
    K = list(d.columns)
    ad = {"p": K[8], "T": K[10], "S": K[12], "O2": K[14], "pH": K[18], "chl": K[20]}
    qv = {"T": K[11], "S": K[13], "O2": K[15], "pH": K[19], "chl": K[21]}
    for k in ["Latitude", "Longitude", ad["p"], ad["T"], ad["S"], ad["O2"], ad["pH"], ad["chl"]]: d[k] = pd.to_numeric(d[k], errors="coerce")
    yz = d[d[ad["p"]] <= 5]
    cast = d.groupby(["Station", "dd/mm/yyyy", "hh:mm"]).size()
    def med(k, q):
        x = yz[yz[qv[q]] == "1"][ad[k]].dropna(); return {"n": int(len(x)), "medyan": None if not len(x) else round(float(x.median()), 3), "min": None if not len(x) else round(float(x.min()), 3), "maks": None if not len(x) else round(float(x.max()), 3)}
    ozet = {"dosya": os.path.basename(f), "sha256": sha256(f), "bayt": os.path.getsize(f), "satir": int(len(d)), "cast": int(len(cast)),
            "tarih": [str(pd.to_datetime(d["dd/mm/yyyy"], format="%d/%m/%Y").min().date()), str(pd.to_datetime(d["dd/mm/yyyy"], format="%d/%m/%Y").max().date())],
            "enlem": [float(d.Latitude.min()), float(d.Latitude.max())], "boylam": [float(d.Longitude.min()), float(d.Longitude.max())],
            "yuzey_le5dbar_kalite1": {"sicaklik_C": med("T", "T"), "tuzluluk": med("S", "S"), "oksijen_SBE43_mg_l": med("O2", "O2"), "pH_sensor": med("pH", "pH"), "floresans_ug_l": med("chl", "chl")},
            "not": "Sensör verisi (SBE-43, SBE-27 pH, ECO floresans); Karadeniz güneybatı, Marmara değil; Eylül 2021. Eşlik eden şişe kimyası kaydı (Zenodo 17043577) 2028-01-01'e kadar ambargoludur (indirilemez)."}
    json.dump(ozet, open(os.path.join(VERI, "bridgebs_ctd_2021_ozet.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(ozet, ensure_ascii=False, indent=1))
