"""Marmara ve komşu Karadeniz için BULUNAN gerçek in-situ kimya kayıtlarını tek tabloda toplar (bağlam; model girdisi DEĞİLDİR, etiket dönemi 2021 Oca-Tem'i kapsamaz).
Kaynaklar (hepsi CC BY 4.0, erişim 2026-12-02):
 1. Karadurmuş & Sarı 2022, Turkish Journal of Zoology 46(1):93-102, doi:10.3906/zoo-2108-14, Zenodo 13224761: Tablo 1 (s. 96, istasyon koordinatları) ve Tablo 4 (s. 99): 22 ve 25 Nisan 2021, Marmara güneyi
    (Kapıdağ), 4 istasyon, yüzey (0-1 m) çözünmüş oksijen (YSI ProDSS), sıcaklık; klorofil-a Sentinel-3 görüntüsünden TAHMİN (ölçüm değil). Değerler PDF metninden aynen aktarılır (aşağıdaki sözlük, metin çıkarımıyla doğrulanır).
 2. PANGAEA 991564 (Mutlu, Aslan, Özsu 2026, doi:10.1594/PANGAEA.991564): ASTRA seferi, Eylül 2025, TÜBİTAK MARMARA; yalnızca Marmara KD istasyonları (enlem < 41,0).
 3. PANGAEA 964633 ve 963988 (Aslan & Krock 2024; Koch vd. 2024): PHYCOB seferi, 12-17 Eylül 2021, GB Karadeniz (Bulgaristan-Romanya açıkları; Marmara DEĞİL); 3 m yüzey.
 4. Zenodo 15100739 (TÜBİTAK BRIDGE-BS CTD+besin, Temmuz 2022-2024, GB Karadeniz, İstanbul Boğazı kuzeyi TBS1/TBS2/TBS3); yüzeydeki (en sığ) laboratuvar değerleri.
Çıktı: data/kimya_baglam.json. Ham: HAM3/{zenodo_13224761,pangaea_*,zenodo_15100739}/."""
import os, sys, csv, io, json, re
import openpyxl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
def pangaea(p):
    t = open(p, encoding="utf-8").read(); return list(csv.reader(io.StringIO(t.split("*/\n", 1)[1]), delimiter="\t"))
def f(x):
    try: return float(x)
    except: return None
def dms(s):
    m = re.match(r"(\d+)°(\d+)’([\d.]+)”([NE])", s); return round(int(m.group(1)) + int(m.group(2)) / 60 + float(m.group(3)) / 3600, 4)
if __name__ == "__main__":
    # ---- 1. Karadurmuş & Sarı 2022: Tablo 1 ve Tablo 4 (metinden doğrulama)
    txt = open(os.path.join(HAM3, "zenodo_13224761", "text.txt"), encoding="utf-8").read()
    ist = {}
    for ad, kod in [("Misakça", r"\(40°18’36.2”N 27°39’55.6”E\)"), ("Şirinçavuş", r"\(40°18’54.2”N 27°42’28.3”E\)"), ("Narlı", r"\(40°28’42.9”N 27°41’18.0”E\)"), ("Tatlısu", r"\(40°24’43.0”N 27°55’48.8”E\)")]:
        m = re.search(kod, txt); assert m, ad
        a, b = re.findall(r"\d+°\d+’[\d.]+”[NE]", m.group(0)); ist[ad] = {"enlem": dms(a), "boylam": dms(b)}
    assert "52.06" in txt and "33.69" in txt and "29.14" in txt and "7.34" in txt and "2.39 (24%)" in txt and "3.32 (33%)" in txt and "3.5 (35%)" in txt and "4.6 (45%)" in txt
    assert "15.6" in txt and "15.3" in txt and "15.1" in txt and "14.5" in txt
    t4 = {"Misakça": {"klorofil_a_mg_m3_Sentinel3_tahmini": 52.06, "cozunmus_oksijen_mg_L": 2.39, "doygunluk_pct": 24, "SST_C": 15.6},
          "Şirinçavuş": {"klorofil_a_mg_m3_Sentinel3_tahmini": 33.69, "cozunmus_oksijen_mg_L": 3.32, "doygunluk_pct": 33, "SST_C": 15.3},
          "Narlı": {"klorofil_a_mg_m3_Sentinel3_tahmini": 29.14, "cozunmus_oksijen_mg_L": 3.5, "doygunluk_pct": 35, "SST_C": 15.1},
          "Tatlısu": {"klorofil_a_mg_m3_Sentinel3_tahmini": 7.34, "cozunmus_oksijen_mg_L": 4.6, "doygunluk_pct": 45, "SST_C": 14.5}}
    kar = {"kaynak": "Karadurmuş & Sarı 2022, Turk J Zool 46(1):93-102, doi:10.3906/zoo-2108-14 (Zenodo 10.5281/zenodo.13224761, CC BY 4.0)", "tablo_koordinat": "Tablo 1, s. 96", "tablo_deger": "Tablo 4, s. 99",
           "tarih": "2021-04-22 ve 2021-04-25 (tek ölçüm, 0-1 m)", "sha256_pdf": sha256(os.path.join(HAM3, "zenodo_13224761", "source.pdf")),
           "istasyonlar": {k: dict(ist[k], **t4[k]) for k in ist},
           "not": "Klorofil-a değerleri ölçüm değil Sentinel-3 OC4Me tahminidir; oksijen/sıcaklık YSI ProDSS ile ölçülmüştür. Makale mücilaj alanı vermez."}
    # ---- 2. ASTRA (Marmara KD)
    a = pangaea(os.path.join(HAM3, "pangaea_991564", "data.txt")); astra = []
    for x in a[1:]:
        if len(x) > 30 and x[19] and f(x[6]) is not None and f(x[6]) < 41.0 and f(x[5]) < 30.5:
            astra.append({"istasyon": x[2], "tarih": x[4][:10], "enlem": round(f(x[6]), 4), "boylam": round(f(x[5]), 4), "derinlik_m": f(x[8]), "pH_lab": f(x[19]), "PO4_umol_L": f(x[23]), "Si_umol_L": f(x[25]),
                          "NOx_umol_L": f(x[26]), "NH4_umol_L": f(x[27]), "klorofil_a_ug_L": f(x[29]), "DO_winkler_mg_L": f(x[30]), "Secchi_m": f(x[22])})
    # ---- 3. PHYCOB 2021
    n = pangaea(os.path.join(HAM3, "pangaea_964633", "data.txt")); c = pangaea(os.path.join(HAM3, "pangaea_963988", "data.txt"))
    chl = {(x[0], x[1]): x[2] for x in c[1:] if len(x) > 3}
    ph = []
    for x in n[1:]:
        if len(x) >= 11 and x[4] == "3":
            ph.append({"istasyon": x[0], "tarih": x[3][:10], "enlem": f(x[1]), "boylam": f(x[2]), "PO4_umol_L": x[5], "Si_umol_L": x[6], "NOx_umol_L": x[7], "NH4_umol_L": x[8], "DO_mg_L": f(x[9]), "pH": f(x[10]), "toplam_klorofil_a_ug_L": chl.get((x[0], "3"))})
    # ---- 4. BRIDGE-BS 2022-2024 (Zenodo 15100739)
    ws = openpyxl.load_workbook(os.path.join(HAM3, "zenodo_15100739", "data.xlsx"), read_only=True, data_only=True).worksheets[0]
    rows = list(ws.iter_rows(values_only=True)); H = list(rows[0]); ix = {k: i for i, k in enumerate(H)}
    en_sig = {}
    for r in rows[1:]:
        if r[1] not in ("TBS1", "TBS2", "TBS3"): continue
        if all(r[ix[k]] is None for k in ("LAB_PH", "PO4_P [µM]", "NOx [µM]", "CHL-a [µg/L]", "Winkler Oksijen [mg/L]")): continue
        key = (r[0], r[1]); z = r[ix["Depth [m]"]]
        if key not in en_sig or z < en_sig[key]["derinlik_m"]:
            en_sig[key] = {"sefer": r[0], "istasyon": r[1], "tarih": str(r[3])[:10], "enlem": r[ix["Latitude"]], "boylam": r[ix["Longitude"]], "derinlik_m": z, "pH_lab": r[ix["LAB_PH"]], "PO4_umol_L": r[ix["PO4_P [µM]"]],
                           "Si_umol_L": r[ix["SI [µM]"]], "NOx_umol_L": r[ix["NOx [µM]"]], "NH4_umol_L": r[ix["NH4_N [µM]"]], "klorofil_a_ug_L": r[ix["CHL-a [µg/L]"]], "DO_winkler_mg_L": r[ix["Winkler Oksijen [mg/L]"]]}
    out = {"erisim_tarihi": "2026-12-02", "karadurmus_sari_2022": kar,
           "astra_2025_marmara_kd": {"kaynak": "Mutlu, Aslan, Özsu 2026, PANGAEA, doi:10.1594/PANGAEA.991564, CC BY 4.0", "tarih_araligi": "2025-09-06 ... 2025-09-07", "satirlar": astra, "sha256": sha256(os.path.join(HAM3, "pangaea_991564", "data.txt"))},
           "phycob_2021_gb_karadeniz": {"kaynak": "Aslan & Krock 2024 doi:10.1594/PANGAEA.964633; Koch, Möller, Krock 2024 doi:10.1594/PANGAEA.963988; CC BY 4.0; 12-17 Eylül 2021; Marmara değil", "yuzey_3m": ph,
                                        "sha256": {"964633": sha256(os.path.join(HAM3, "pangaea_964633", "data.txt")), "963988": sha256(os.path.join(HAM3, "pangaea_963988", "data.txt"))}},
           "bridgebs_2022_2024_tbs": {"kaynak": "TÜBİTAK BRIDGE-BS CRUISE DATA 2022-2024, Zenodo doi:10.5281/zenodo.15100739, CC BY 4.0; Temmuz; İstanbul Boğazı kuzeyi (Karadeniz)", "satirlar": sorted(en_sig.values(), key=lambda v: (v["sefer"], v["istasyon"])),
                                      "sha256": sha256(os.path.join(HAM3, "zenodo_15100739", "data.xlsx"))}}
    json.dump(out, open(os.path.join(VERI, "kimya_baglam.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(kar["istasyonlar"], ensure_ascii=False)[:600]); print("ASTRA Marmara satir", len(astra), "PHYCOB", len(ph), "BRIDGE", len(en_sig)); print(astra[:2]); print(list(en_sig.values())[:2])
