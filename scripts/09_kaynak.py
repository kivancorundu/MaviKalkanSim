"""Kaynak künyesi: indirilen ham dosyaların SHA-256 değerleri ve depo sürümleri. data/sha256_ham.json ve data/KAYNAKLAR.json üretir."""
import os, sys, json, subprocess, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
def commit(d):
    return subprocess.run(["git", "-C", os.path.join(HAM, d), "log", "-1", "--format=%H %cI"], capture_output=True, text=True).stdout.strip()
wod = json.load(open(os.path.join(HAM, "wod_indirme_ozeti.json")))
sha = {"wod_osd": {y: v["sha256"] for y, v in wod["yillar"].items()}, "wod_indirilemeyen_yillar": wod["hata"],
       "oisst": json.load(open(os.path.join(HAM, "oisst_sha256.json"))), "gsod": json.load(open(os.path.join(HAM, "gsod_sha256.json"))),
       "musilaj_geojson": json.load(open(os.path.join(VERI, "musilaj_kapsama.json")))["kaynak_dosyalar"],
       "calcofi_merged_bottle_data_csv": sha256(os.path.join(HAM, "gh_CalCOFI_2025-capstone-calcofi", "data", "merged_bottle_data.csv"))}
json.dump(sha, open(os.path.join(VERI, "sha256_ham.json"), "w"), indent=0)
k = {"erisim_tarihi": "2026-11-30",
     "commitler": {d: commit(d) for d in ["gh_PrattSAVI_Musilaj", "gh_CalCOFI_2025-capstone-calcofi", "gh_MucilageDetection_mucilage_detection_spie22",
                                           "gh_YanlingDu-SHOU_Mesoscale-Oceanic-Eddy-Dataset"]},
     "dosya_sayilari": {"wod_osd_yil": len(sha["wod_osd"]), "oisst_gun": len(sha["oisst"]), "gsod_dosya": len(sha["gsod"]), "musilaj_geojson": len(sha["musilaj_geojson"])}}
json.dump(k, open(os.path.join(VERI, "KAYNAKLAR.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps(k, ensure_ascii=False, indent=1))
