"""Ortak yollar ve bölge kutuları. Ham veri depoda tutulmaz; HAM ortam değişkeniyle gösterilir."""
import os, hashlib
HAM = os.environ.get("HAM", "/tmp/claude-0/-home-user-MaviKalkanSim/b29f5572-d255-58b5-856d-61099332c843/scratchpad/veri_ham")
DEPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERI = os.path.join(DEPO, "data")

# Dört deniz bölgesi (enlem/boylam kutuları). Kutular bu projede seçildi; amaç yalnızca
# ilgili kıyı sularından ölçümleri toplamaktır, veri değeri değildir.
BOLGELER = {
    "marmara":   {"ad": "Marmara (İzmit Körfezi dahil)", "lon": (27.0, 30.0), "lat": (40.3, 41.0)},
    "karadeniz": {"ad": "Karadeniz (Trabzon açıkları)",   "lon": (38.5, 40.5), "lat": (40.8, 41.6)},
    "ege":       {"ad": "Ege (İzmir Körfezi çevresi)",    "lon": (25.8, 27.5), "lat": (37.9, 39.3)},
    "akdeniz":   {"ad": "Akdeniz (Mersin Körfezi çevresi)", "lon": (33.5, 35.5), "lat": (35.5, 37.0)},
}

def bolge_bul(lon, lat):
    for k, b in BOLGELER.items():
        if b["lon"][0] <= lon <= b["lon"][1] and b["lat"][0] <= lat <= b["lat"][1]:
            return k
    return None

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()

# Tur 3 ham klasörü (her indirme kendi alt klasöründe; ham dosyalar depoya konmaz)
HAM3 = os.environ.get("HAM3", "/tmp/claude-0/-home-user-MaviKalkanSim/b29f5572-d255-58b5-856d-61099332c843/scratchpad/veri_ham3")
