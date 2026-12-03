"""SeaDataNet CDI (cdi.seadatanet.org/sparql/sparql) üstveri sorgusu: Marmara kutusunda (26,5-30,0 D, 40,2-41,2 K) 2015-2023 kayıtları, yıl ve P02 parametre kodu sayıları.
YALNIZ üstveri (kayıt var/yok): veri indirme SeaDataNet girişi gerektirir (kimlik bilgisi kullanılmaz/oluşturulmaz) ve rapor sayfaları tarayıcı doğrulaması ister; bu yüzden değerler alınamadı.
Kullanım politikası: <=1000 istek/saat, bilgilendirici User-Agent. Çıktı: data/seadatanet_cdi_marmara_ham.json, data/seadatanet_cdi_marmara.json."""
import os, sys, json, collections, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import urllib.request, urllib.parse, ssl
ctx = ssl.create_default_context(cafile="/root/.ccr/ca-bundle.crt")
def q(query, accept="application/sparql-results+json", timeout=180):
    url = "https://cdi.seadatanet.org/sparql/sparql?" + urllib.parse.urlencode({"query": query})
    req = urllib.request.Request(url, headers={"Accept": accept, "User-Agent": "research-client/1.0 (academic data availability check)"})
    return urllib.request.urlopen(req, context=ctx, timeout=timeout).read().decode()
BOX = "POLYGON((26.5 40.2, 30.0 40.2, 30.0 41.2, 26.5 41.2, 26.5 40.2))"
T = """
PREFIX geo: <http://www.opengis.net/ont/geosparql#>
PREFIX geof: <http://www.opengis.net/def/function/geosparql/>
PREFIX dct: <http://purl.org/dc/terms/>
PREFIX dcat: <http://www.w3.org/ns/dcat#>
PREFIX schema: <https://schema.org/>
SELECT ?dataset ?tc ?creator ?theme WHERE {
  ?dataset geo:hasGeometry ?g . ?g geo:asWKT ?wkt .
  ?dataset schema:temporalCoverage ?tc .
  OPTIONAL { ?dataset dct:creator ?creator }
  OPTIONAL { ?dataset dcat:theme ?theme . FILTER(STRSTARTS(STR(?theme), "http://vocab.nerc.ac.uk/collection/P02/")) }
  FILTER (geof:sfWithin(?wkt, "%s"^^geo:wktLiteral))
  FILTER (STRSTARTS(?tc, "%d"))
} LIMIT 6000
"""
ds = {}
for y in range(2015, 2024):
    for deneme in range(3):
        try:
            r = json.loads(q(T % (BOX, y), timeout=400)); break
        except Exception as e:
            print(y, "hata", e); time.sleep(10); r = None
    if r is None: continue
    rows = r["results"]["bindings"]
    for b in rows:
        k = b["dataset"]["value"]; d = ds.setdefault(k, {"tc": b["tc"]["value"], "creator": b.get("creator", {}).get("value"), "themes": set()})
        if "theme" in b: d["themes"].add(b["theme"]["value"].rstrip("/").split("/")[-1])
    sub = [v for v in ds.values() if v["tc"][:4] == str(y)]
    c = collections.Counter(t for v in sub for t in v["themes"]); cr = collections.Counter(v["creator"] for v in sub)
    print(y, "satir", len(rows), "kayit", len(sub), {t: c[t] for t in ("DOXY", "NTRA", "PHOS", "PHXX", "CPHL", "SLCA", "TPHS", "AMON", "NTRI") if c[t]}, dict(cr.most_common(3)), flush=True)
json.dump({k: {"tc": v["tc"], "creator": v["creator"], "themes": sorted(v["themes"])} for k, v in ds.items()}, open(os.path.join(VERI, "seadatanet_cdi_marmara_ham.json"), "w"))
print("toplam kayit", len(ds))

ozet = {}
for y in range(2015, 2024):
    sub = [v for v in ds.values() if v["tc"][:4] == str(y)]; c = collections.Counter(t for v in sub for t in v["themes"])
    ozet[str(y)] = {"kayit": len(sub), "P02": {t: c[t] for t in ("DOXY", "NTRA", "PHOS", "PHXX", "CPHL", "SLCA", "TPHS", "AMON", "NTRI") if c[t]}, "veri_merkezi_EDMO": dict(collections.Counter(v["creator"] for v in sub))}
json.dump({"sorgu_tarihi": "2026-12-02", "kutu": BOX, "yillar": ozet, "toplam_kayit": len(ds), "not": "Yalnız üstveri; veri indirilemedi (giriş gerekir)."}, open(os.path.join(VERI, "seadatanet_cdi_marmara.json"), "w"), ensure_ascii=False, indent=1)
