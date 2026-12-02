"""Tur 3 özellik tablosu: data/ozellikler_marmara.csv (tur 2: A + ICOADS + altimetri) üzerine yeni gerçek-veri özellikleri ekler. Her satır yalnızca o tarih ve ÖNCESİNDEKİ gözlemleri kullanır.
Yeni özellikler:
  ccmp_w3, ccmp_w7: hücrenin CCMP V3.1 rüzgâr hızının 3 ve 7 günlük ortalaması (t-2..t ve t-6..t; en az 2 ve 5 geçerli gün). 16_ccmp.py
  chl7: hücrenin MODIS-Aqua log10(klorofil-a) hücre-gün değerlerinin t-7..t-1 günlerindeki ortalaması (en az 2 geçerli gün, aksi halde boş). t günü KASITLI olarak dışarıda:
        aynı gün mücilaj yüzeyinin uydu klorofilini doğrudan etkilemesi (karıştırıcı) sınırlansın diye. 17_modis_chl.py
  yag7, yag30: Marmara havzası kutusu CPC günlük yağışının t-8..t-2 (7 gün) ve t-31..t-2 (30 gün) toplamı (mm). t-1 ve t günleri kasıtlı dışarıda (CPC gün sınırı UTC 00-24 değildir). 18_cpc_yagis.py
Çıktı: data/ozellikler_marmara_tur3.csv (tur 2 sütunları aynen + yeni sütunlar)."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
if __name__ == "__main__":
    d = pd.read_csv(os.path.join(VERI, "ozellikler_marmara.csv"), parse_dates=["tarih"])
    gunler = pd.date_range("2020-11-20", "2021-09-01")
    # ---- CCMP
    c = pd.read_csv(os.path.join(VERI, "ccmp_marmara_gunluk.csv"), parse_dates=["tarih"])
    parca = []
    for (la, lo), g in c.groupby(["enlem", "boylam"]):
        s = g.set_index("tarih").ws_ms.reindex(gunler)
        parca.append(pd.DataFrame({"tarih": gunler, "enlem": la, "boylam": lo, "ccmp_w3": s.rolling(3, min_periods=2).mean().values, "ccmp_w7": s.rolling(7, min_periods=5).mean().values}))
    d = d.merge(pd.concat(parca), on=["tarih", "enlem", "boylam"], how="left")
    # ---- MODIS klorofil (t-7..t-1)
    m = pd.read_csv(os.path.join(VERI, "modis_klorofil_hucre_gunluk.csv"), parse_dates=["tarih"])
    parca = []
    for (la, lo), g in m.groupby(["enlem", "boylam"]):
        s = g.set_index("tarih").log10chl.reindex(gunler)
        r = s.shift(1).rolling(7, min_periods=2).mean()
        parca.append(pd.DataFrame({"tarih": gunler, "enlem": la, "boylam": lo, "chl7": r.values}))
    d = d.merge(pd.concat(parca), on=["tarih", "enlem", "boylam"], how="left")
    # ---- CPC yağış (t-8..t-2, t-31..t-2)
    y = pd.read_csv(os.path.join(VERI, "cpc_yagis_havza_gunluk.csv"), parse_dates=["tarih"]).set_index("tarih").havza_ort_mm.reindex(pd.date_range("2020-11-01", "2021-09-01"))
    tab = pd.DataFrame({"tarih": y.index, "yag7": y.shift(2).rolling(7, min_periods=7).sum().values, "yag30": y.shift(2).rolling(30, min_periods=30).sum().values})
    d = d.merge(tab, on="tarih", how="left")
    for k, nd in [("ccmp_w3", 3), ("ccmp_w7", 3), ("chl7", 4), ("yag7", 2), ("yag30", 2)]: d[k] = d[k].round(nd)
    d.to_csv(os.path.join(VERI, "ozellikler_marmara_tur3.csv"), index=False)
    L = d[d.gozlendi == 1]
    print("satır", len(d), "gözlenen", len(L), "pozitif", int(L.y.sum()), "tarih", L.tarih.nunique())
    yeni = ["ccmp_w3", "ccmp_w7", "chl7", "yag7", "yag30"]
    print("eksik oranı (tüm satırlar):", d[yeni].isna().mean().round(3).to_dict()); print("eksik oranı (etiketli satırlar):", L[yeni].isna().mean().round(3).to_dict())
    print(L[yeni].describe().round(3).to_string())
