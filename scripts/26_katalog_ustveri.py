"""Tur 4 katalog üstverisi: Zenodo ve PANGAEA kayıtlarının (başlık, yayın tarihi, lisans, erişim, dosya sayısı/boyutu, kapsam) açık API'lerden anlık görüntüsü.
Çıktı: data/veri_katalogu_ustveri.json (erişim 2026-12-03). Yalnızca bu betikte listelenen kimlikler sorgulanır; hiçbir kimlik bilgisi kullanılmaz."""
import os, sys, json, re, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import VERI
ZEN = [14363935, 15632998, 13224761, 23501307, 13193408, 21709916, 18670471, 22048481, 5584751, 6860705, 20721936, 8135301, 15693706, 15675414, 15537197, 13315919, 13951712, 5796636,
       15100739, 16753790, 17043577, 22897105, 13230002, 10493728, 7349753, 5090196, 17425853, 20607854, 12795659, 5607591, 13229954]
PAN = [849278, 849264, 804046, 804038, 916129, 846015, 846034, 846021, 864864, 853605, 964012, 964633, 963988, 964007, 963977, 991564, 690568, 683833, 930423]
def get(u):
    for k in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "veri-arama/1.0"}), timeout=90).read().decode()
        except Exception as e: err = str(e); time.sleep(2 ** (k + 1))
    return json.dumps({"hata": err})
out = {"erisim": "2026-12-03", "zenodo": {}, "pangaea": {}}
for i in ZEN:
    d = json.loads(get(f"https://zenodo.org/api/records/{i}"))
    if "hata" in d or "metadata" not in d: out["zenodo"][i] = {"hata": d.get("hata") or d.get("message")}; continue
    m = d["metadata"]; fs = d.get("files", [])
    out["zenodo"][i] = {"baslik": m["title"], "tarih": m.get("publication_date"), "lisans": (m.get("license") or {}).get("id"), "erisim_hakki": m.get("access_right"), "tur": (m.get("resource_type") or {}).get("type"),
                        "dosya_sayisi": len(fs), "toplam_kb": sum(f["size"] for f in fs) // 1024, "doi": d.get("doi"), "yazarlar": "; ".join(c["name"] for c in m.get("creators", [])[:3])}
for i in PAN:
    try: d = json.loads(get(f"https://doi.pangaea.de/10.1594/PANGAEA.{i}?format=metadata_jsonld"))
    except Exception as e: out["pangaea"][i] = {"hata": str(e)}; continue
    if "hata" in d: out["pangaea"][i] = d; continue
    sp = d.get("spatialCoverage") or {}; geo = sp.get("geo") or {}; lic = d.get("license"); lic = lic.get("name") if isinstance(lic, dict) else lic
    out["pangaea"][i] = {"baslik": d.get("name"), "zaman": d.get("temporalCoverage"), "kutu_veya_nokta": geo.get("box") or (str(geo.get("latitude")) + "," + str(geo.get("longitude"))), "lisans": lic, "yayin": d.get("datePublished"),
                         "degiskenler": [v.get("name") if isinstance(v, dict) else v for v in (d.get("variableMeasured") or [])][:12]}
json.dump(out, open(os.path.join(VERI, "veri_katalogu_ustveri.json"), "w"), ensure_ascii=False, indent=1)
print(len(out["zenodo"]), len(out["pangaea"]), [k for k, v in {**out["zenodo"], **out["pangaea"]}.items() if "hata" in v])
