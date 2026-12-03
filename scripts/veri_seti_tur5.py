"""Tur 5: çok yıllı Marmara hücre-gün veri seti (ortak yardımcılar). Etiket + özellik birleştirme; model burada YOKTUR.
Kullanım: from veri_seti_tur5 import * (41_cok_olay.py içe aktarır).
Kurallar (docs/RAPOR.md bölüm 24):
 - Türetilmiş etiket (bölüm 22): 1 / 0 / -1 (bilinmiyor). Kabul edilen etiket y_acc: türetilmiş 0 her yıl 0; türetilmiş 1 YALNIZ belgelenmiş pencerede (2021-03-01..2021-06-30) 1, pencere dışında -1 (gözle denetimde türetilmiş pozitiflerin tortu/parlama olduğu görüldü); -1 -1.
 - Özellikler: data/ozellikler_tur5.csv.gz (t günü ve öncesi). Mart-Ekim dışı günler türetilmiş etikette yoktur.
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import VERI
MET = ["met_w3", "met_w7", "met_calm7", "met_t3", "met_dps3"]
FEAT = ["sst", "anom", "sst_d7", "anom7"] + MET + ["chl7n"]
G0 = ["sst", "anom", "sst_d7", "anom7"]; G1 = G0 + ["met_w3", "met_w7", "met_calm7"]; G2 = G1 + ["met_t3", "met_dps3"]; G3 = G2 + ["chl7n"]
PENCERE = ("2021-03-01", "2021-06-30")
def ozellikler():
    F = pd.read_csv(os.path.join(VERI, "ozellikler_tur5.csv.gz"), parse_dates=["tarih"]); return F
def turetilmis():
    L = pd.read_csv(os.path.join(VERI, "s2_turetilmis_etiket_marmara.csv"), parse_dates=["tarih"])
    ic = (L.tarih >= PENCERE[0]) & (L.tarih <= PENCERE[1])
    L["y_acc"] = np.where(L.etiket == 0, 0, np.where((L.etiket == 1) & ic, 1, -1)); L["yil"] = L.tarih.dt.year; return L
def birlestir(L, F, lag=0):
    """L satırlarına, tarih-lag gününün özelliklerini ekler."""
    G = F.copy(); G["tarih"] = G.tarih + pd.Timedelta(days=lag); return L.merge(G, on=["tarih", "enlem", "boylam"], how="left", suffixes=("", "_f"))
def pratt():
    m = pd.read_csv(os.path.join(VERI, "musilaj_hucre_gunluk.csv"), parse_dates=["tarih"]); m = m[m.gozlendi == 1].copy(); m["y"] = (m.musilaj_km2 >= 0.5).astype(int); return m
