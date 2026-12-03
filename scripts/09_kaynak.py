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
# ---- Tur 2 (2026-12-02) ----
HAM2 = os.environ.get("HAM2", "/tmp/claude-0/-home-user-MaviKalkanSim/b29f5572-d255-58b5-856d-61099332c843/scratchpad/veri_ham2")
def y(f): return json.load(open(os.path.join(VERI, f)))
CAL = os.path.join(HAM2, "calcofi_org_csv_extracted", "CalCOFI_Database_194903-202105_csv_16October2023", "CalCOFI_Database_194903-202105_csv_16October2023")
tur2 = {"icoads_psl_1deg_enh": y("icoads_ozet.json")["sha256"],
        "noaa_nesdisSSH1day_erddap_nc": {k: v["sha256"] for k, v in y("altimetri_ozet.json")["dosyalar"].items()},
        "wod_2020_2022": {k: v["sha256"] for k, v in y("wod_2020_2022_tarama.json")["dosyalar"].items()},
        "calcofi_org_zip": sha256(os.path.join(HAM2, "calcofi_org_csv_zip", "CalCOFI_Database_194903-202105_csv_16October2023.zip")),
        "calcofi_org_Bottle_csv": sha256(os.path.join(CAL, "194903-202105_Bottle.csv")), "calcofi_org_Cast_csv": sha256(os.path.join(CAL, "194903-202105_Cast.csv")),
        "bridgebs_ctd_sep2021_txt": y("bridgebs_ctd_2021_ozet.json")["sha256"]}
if os.path.exists(os.path.join(HAM2, "zenodo_15632998", "han.pdf")): tur2["zenodo_15632998_han_pdf"] = sha256(os.path.join(HAM2, "zenodo_15632998", "han.pdf"))
sha["tur2"] = tur2
# ---- Tur 3 (2026-12-02) ----
kb = y("kimya_baglam.json")
tur3 = {"ccmp_v31_erddap_csv": y("ccmp_ozet.json")["sha256"], "modis_aqua_chla_1day_erddap_nc": y("modis_klorofil_ozet.json")["sha256"], "cpc_precip_psl_nc": y("cpc_yagis_ozet.json")["sha256"],
        "pangaea_991564_astra_2025": kb["astra_2025_marmara_kd"]["sha256"], "pangaea_phycob_2021": kb["phycob_2021_gb_karadeniz"]["sha256"],
        "zenodo_15100739_bridgebs_xlsx": kb["bridgebs_2022_2024_tbs"]["sha256"], "zenodo_13224761_karadurmus_sari_pdf": kb["karadurmus_sari_2022"]["sha256_pdf"]}
sha["tur3"] = tur3
json.dump(sha, open(os.path.join(VERI, "sha256_ham.json"), "w"), indent=0)
k = {"erisim_tarihi": "2026-11-30",
     "commitler": {d: commit(d) for d in ["gh_PrattSAVI_Musilaj", "gh_CalCOFI_2025-capstone-calcofi", "gh_MucilageDetection_mucilage_detection_spie22",
                                           "gh_YanlingDu-SHOU_Mesoscale-Oceanic-Eddy-Dataset"]},
     "tur2": {"erisim_tarihi": "2026-12-02",
              "indirilen": ["PSL ICOADS 1-degree Enhanced (sst, air, wspd, slp, rhum; mean+nobs)", "NOAA CoastWatch ERDDAP nesdisSSH1day (sla, ugos, vgos)",
                            "CalCOFI Bottle Database zip (calcofi.org)", "WOD 2020-2022 OSD/CTD/APB/DRB/MRB/XBT + 2021 PFL/GLD (AWS)", "Zenodo 16753790 BRIDGE-BS CTD Eylül 2021", "Zenodo 15632998 HAN 79 (PDF)"],
              "zenodo_incelenen_kullanilmayan": {"5796636": "Akdeniz OSSE SSH 2015-2016 (Dryad, CC0), 2021 yok", "7349753": "GLED v1.0 1993-2019", "5090196": "Faghmous vd. günlük küresel girdap 1993-2014",
                                                 "17425853": "META3.2 DT x WOD eşleşmiş profiller (Icechunk, küresel; 2021 Karadeniz/Marmara gridli alan değil)", "20607854": "Girdap-eşlenmiş T/S profilleri 1993-2021 (küresel profil seti, alan değil)",
                                                 "17043577": "BRIDGE-BS GB Karadeniz biyokimya Eylül 2021: AMBARGOLU (2028-01-01), indirilemedi", "12795659": "Türk Boğazları Sistemi model çıktısı (gözlem değil)"},
              "reddedilen_sunucular": ["doi.org", "api.crossref.org", "www.pangaea.de", "data.mendeley.com", "figshare.com", "www.emodnet-chemistry.eu", "earth-search.aws.element84.com", "data.marine.copernicus.eu",
                                       "erddap.emodnet-physics.eu", "cds.climate.copernicus.eu", "rda.ucar.edu", "www.seadatanet.org", "data.ioos.us", "oceanview.pfeg.noaa.gov (CalCOFI ERDDAP yönlendirmesi)"]},
     "tur3": {"erisim_tarihi": "2026-12-02",
              "indirilen": ["RSS CCMP V3.1 6 saatlik rüzgâr (ERDDAP ccmp_31)", "Aqua MODIS günlük klorofil-a 4 km (ERDDAP erdMH1chla1day)", "NOAA PSL CPC günlük yağış 2020-2021", "PANGAEA 964633, 963988, 991564",
                              "Zenodo 13224761 (Karadurmuş & Sarı 2022 PDF)", "Zenodo 15100739 (TÜBİTAK BRIDGE-BS 2022-2024)", "EMODnet Chemistry ERDDAP gözlem konumu listeleri (akış, kayıt yok)"],
              "kullanilmayan_incelenen": {"CHIRPS pentad (ERDDAP)": "CPC ile r=-0,05: zaman ekseni uyuşmuyor", "ERDDAP nesdis/noaacw DINEOF klorofil": "coastwatch.noaa.gov'a yönlendirir (erişilemez)",
                                          "Zenodo 5607591": "NEMO model 2008-2009 (gözlem değil)", "Zenodo 18215808, 12795659": "Türk Boğazları model çıktısı", "Zenodo 13193408": "2008 mücilaj olayı zooplankton, tek istasyon aylık; hücre düzeyi etiket yok",
                                          "Zenodo 10493728": "ağır metal/oksijen, tarihsiz", "Zenodo 13951712 GRDR": "1984-2018 küresel nehir yeniden analizi, 2021 yok (18-19 GB dosyalar)"},
              "erisilemeyen_sunucular": ["api.figshare.com", "api.datacite.org", "api.crossref.org", "api.openalex.org", "ws.pangaea.de", "erddap.emodnet-chemistry.eu", "cdi-chemistry.seadatanet.org", "emodnet-chemistry.maris.nl",
                                         "emodnet-chemistry.webodv.awi.de", "nodc.ogs.it", "coastwatch.noaa.gov", "journals.tubitak.gov.tr", "linkinghub.elsevier.com", "www.mdpi.com"]},
     "dosya_sayilari": {"wod_osd_yil": len(sha["wod_osd"]), "oisst_gun": len(sha["oisst"]), "gsod_dosya": len(sha["gsod"]), "musilaj_geojson": len(sha["musilaj_geojson"])}}
json.dump(k, open(os.path.join(VERI, "KAYNAKLAR.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps(k, ensure_ascii=False, indent=1))
