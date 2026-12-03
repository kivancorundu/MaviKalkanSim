"""Tur 4: Pratt/Musilaj etiketlerinin BAĞIMSIZ çapraz kontrolü. Abacı, Dede, Yüksel, Yılmaz (SPIE 2022, doi:10.1117/12.2622287; GitHub MucilageDetection/mucilage_detection_spie22, commit 58adfd8)
8 Sentinel-2 döşeme-tarih için el etiketli müsilaj maskesi (10980x10980 PNG, 10 m) yayımlar: T35TPE ve T35TPF (Mayıs 2021: 9, 12, 14, 17, 19). Döşeme ızgarası varsayımı: sol-üst = (599960, 4500040) TPE, (599960, 4600040) TPF (UTM 35N);
bunun doğruluğu su maskeleri (T35T??_WaterMask_20m.png) ile coğrafi olarak sınanır (su pikselleri Marmara Denizi kıyı geometrisine oturmalı).
Çıktı: hücre-gün el maskesi alanı (km2) ve Pratt alanıyla karşılaştırma (Spearman, ikili uyum >=0,5 km2). Bilgi amaçlıdır: seçime ve eğitime girmez; el maskesindeki 0 'etiketsiz' demektir, 'temiz su' garantisi vermez.
Kullanım: HAM4/gh_MucilageDetection_spie22/{labels,mask}/*.png (2 klasör). Çıktı data/etiket_capraz_kontrol.json ve data/el_maskesi_hucre_gunluk.csv."""
import os, sys, glob, json
import numpy as np, pandas as pd, pyproj
from PIL import Image
from scipy.stats import spearmanr
Image.MAX_IMAGE_PIXELS = None
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
HAM4 = os.environ.get("HAM4", "/tmp/claude-0/-home-user-MaviKalkanSim/b29f5572-d255-58b5-856d-61099332c843/scratchpad/veri_ham4")
UL = {"T35TPE": (599960, 4500040), "T35TPF": (599960, 4600040)}
tr = pyproj.Transformer.from_crs(32635, 4326, always_xy=True); tri = pyproj.Transformer.from_crs(4326, 32635, always_xy=True)
out = {"su_maskesi": {}, "kaynak_sha256": {}}
for t in UL:
    a = np.array(Image.open(os.path.join(HAM4, "gh_MucilageDetection_spie22", "mask", f"{t}_WaterMask_20m.png")).convert("L")); ys, xs = np.nonzero(a > 127)
    E = UL[t][0] + 20 * (xs + 0.5); N = UL[t][1] - 20 * (ys + 0.5); lo, la = tr.transform(E[::50], N[::50])
    out["su_maskesi"][t] = {"su_piksel_orani": float((a > 127).mean()), "enlem_aralik": [float(np.percentile(la, 0.5)), float(np.percentile(la, 99.5))], "boylam_aralik": [float(np.percentile(lo, 0.5)), float(np.percentile(lo, 99.5))]}
    print(t, out["su_maskesi"][t])
satir = []
for f in sorted(glob.glob(os.path.join(HAM4, "gh_MucilageDetection_spie22", "labels", "*.png"))):
    ad = os.path.basename(f); t = "T" + ad.split("_T")[1][:5]; d = pd.Timestamp(ad.split("_")[2][:8]); out["kaynak_sha256"][ad] = sha256(f)
    a = np.array(Image.open(f).convert("L")); ys, xs = np.nonzero(a > 0)
    E = UL[t][0] + 10 * (xs + 0.5); N = UL[t][1] - 10 * (ys + 0.5); lo, la = tr.transform(E, N)
    ci = np.floor(la / 0.25).astype(int); cj = np.floor(lo / 0.25).astype(int); key = pd.DataFrame({"i": ci, "j": cj}).value_counts()
    for (i, j), n in key.items(): satir.append([d.strftime("%Y-%m-%d"), t, round(i * 0.25 + 0.125, 3), round(j * 0.25 + 0.125, 3), n * 100e-6])   # 10 m piksel = 100 m2
el = pd.DataFrame(satir, columns=["tarih", "doseme", "enlem", "boylam", "el_km2"]).groupby(["tarih", "enlem", "boylam"]).el_km2.sum().reset_index()
pr = pd.read_csv(os.path.join(VERI, "musilaj_hucre_gunluk.csv")); ois = pd.read_csv(os.path.join(VERI, "oisst_gunluk.csv")); hc = ois[ois.bolge == "marmara"][["enlem", "boylam"]].drop_duplicates()
# döşeme kapsamı: hücrenin dört köşesi döşeme içinde mi
def icinde(la, lo, t):
    ok = True
    for dla, dlo in [(-.125, -.125), (-.125, .125), (.125, -.125), (.125, .125)]:
        x, y = tri.transform(lo + dlo, la + dla); c = (x - UL[t][0]) / 10; r = (UL[t][1] - y) / 10; ok &= (0 <= c < 10980) and (0 <= r < 10980)
    return ok
tarihler = sorted({(a.split("_")[2][:8]) for a in out["kaynak_sha256"]}); tf = {}
for a in out["kaynak_sha256"]: tf.setdefault(pd.Timestamp(a.split("_")[2][:8]).strftime("%Y-%m-%d"), set()).add("T" + a.split("_T")[1][:5])
rows = []
for d, tiles in tf.items():
    for la, lo in hc.values:
        kapsayan = [t for t in tiles if icinde(la, lo, t)]
        if not kapsayan: continue
        e = el[(el.tarih == d) & (el.enlem == la) & (el.boylam == lo)].el_km2.sum()
        p = pr[(pr.tarih == d) & (pr.enlem == la) & (pr.boylam == lo)]
        rows.append({"tarih": d, "enlem": la, "boylam": lo, "dosemeler": ",".join(sorted(kapsayan)), "el_km2": float(e), "pratt_var": int(len(p) > 0), "pratt_gozlendi": int(p.gozlendi.iloc[0]) if len(p) else None, "pratt_km2": float(p.musilaj_km2.iloc[0]) if len(p) else None})
R = pd.DataFrame(rows); R.to_csv(os.path.join(VERI, "el_maskesi_hucre_gunluk.csv"), index=False)
C = R[(R.pratt_var == 1) & (R.pratt_gozlendi == 1)]; out["tarihler_el_maskesi"] = sorted(tf); out["ortusen_tarih_pratt"] = sorted(set(C.tarih))
out["hucre_gun_el"] = int(len(R)); out["hucre_gun_karsilastirma"] = int(len(C))
if len(C) >= 5:
    rho = spearmanr(C.el_km2, C.pratt_km2); out["spearman_rho"] = float(rho.statistic); out["spearman_p"] = float(rho.pvalue)
    for esik in (0.5,):
        a = (C.el_km2 >= esik).astype(int); b = (C.pratt_km2 >= esik).astype(int); out[f"esik_{esik}"] = {"uyum": float((a == b).mean()), "el_poz": int(a.sum()), "pratt_poz": int(b.sum()), "ikisi_poz": int(((a == 1) & (b == 1)).sum()), "n": int(len(C))}
    out["toplam_km2"] = {"el": float(C.el_km2.sum()), "pratt": float(C.pratt_km2.sum())}
    out["tarih_basina"] = {d: {"n": int(len(g)), "el_km2": float(g.el_km2.sum()), "pratt_km2": float(g.pratt_km2.sum()), "rho": (float(spearmanr(g.el_km2, g.pratt_km2).statistic) if len(g) >= 5 and g.el_km2.nunique() > 1 and g.pratt_km2.nunique() > 1 else None)} for d, g in C.groupby("tarih")}
# Pratt'ta bulunmayan el maskesi tarihleri (9 ve 12 Mayıs): yalnız betimsel
out["pratt_olmayan_tarih_hucre_gun"] = {d: {"hucre": int(len(g)), "el_poz_05": int((g.el_km2 >= 0.5).sum())} for d, g in R[R.pratt_var == 0].groupby("tarih")}
json.dump(out, open(os.path.join(VERI, "etiket_capraz_kontrol.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in out.items() if k not in ("kaynak_sha256",)}, ensure_ascii=False)[:3000])
