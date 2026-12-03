# Veri kaynakları ve künye

Erişim tarihi: 2026-11-30. Ham dosyalar depoya konmadı; `scripts/` betikleri onları yeniden indirip `data/` tablolarını üretir (ham klasör: `HAM` ortam değişkeni). Her indirilen dosyanın SHA-256 değeri `data/sha256_ham.json` içindedir. Depo sürümleri `data/KAYNAKLAR.json` içindedir.

## 1. NOAA OISST v2.1 (günlük 0,25° yüzey sıcaklığı ve anomali)
- Yayıncı: NOAA NCEI. Erişim: AWS Açık Veri, `s3://noaa-cdr-sea-surface-temp-optimum-interpolation-pds/data/v2.1/avhrr/<YYYYMM>/oisst-avhrr-v02r01.<YYYYMMDD>.nc` (anonim).
- Lisans: NOAA NODD, açık kullanım; atıf istenir, NOAA onayı ima edilemez.
- Kullanılan dosyalar: 2020-12-01 ... 2021-08-31, 274 günlük dosya. Değişkenler: `sst`, `anom` (1971-2000 OI.v2 iklimine göre sapma; dosya üstverisinde yazılı).
- Alt küme: dört bölge kutusu (`scripts/common.py`), yalnızca değeri olan hücreler. Çıktı: `data/oisst_gunluk.csv` (26 304 satır). Marmara'da 22 hücre.
- Yöntem atıfları (dosya üstverisinden): Reynolds vd. 2007, doi:10.1175/2007JCLI1824.1; Banzon vd. 2016, doi:10.5194/essd-8-165-2016.
- Betik: `scripts/02_oisst.py`.

## 2. NOAA GSOD (günlük kıyı istasyonu özeti)
- Yayıncı: NOAA NCEI. Erişim: `s3://noaa-gsod-pds/<yıl>/<USAF><WBAN>.csv` (anonim). Lisans: NOAA NODD.
- İstasyonlar (isd-history.csv ile seçildi; kıyıya yakınlık seçimi bu projeye aittir): Marmara: Tekirdağ 170560, Bandırma 171150, Yalova 171190, İzmit 170661, İstanbul-Atatürk 170600, Kartal 170640; Trabzon 170380; İzmir-Güzelyalı 172200; Mersin 173400.
- Dönem 2020-12-01 ... 2021-08-31, 18 dosya, 2 438 satır. Değişkenler: TEMP, WDSP, MXSPD, GUST, SLP, DEWP, PRCP. Birim dönüşümü: °F→°C, knot→m/s (×0,514444). Eksik kodları (9999.9, 999.9, 99.99) boş bırakıldı.
- Çıktı: `data/gsod_gunluk.csv`. Betik: `scripts/03_gsod.py`.

## 3. NOAA World Ocean Database (OSD: şişe/istasyon verisi)
- Yayıncı: NOAA NCEI. Erişim: `s3://noaa-wod-pds/<yıl>/wod_osd_<yıl>.nc` (anonim). Lisans: NOAA NODD.
- 1950-2024 yılları denendi; 74 dosya indi (2020: HTTP 404). Dört bölge kutusu, yalnızca WOD kalite bayrağı 0 değerleri. Bir değişkenin gözlem sayısı derinlik sayısına eşit olmayan cast'ler o değişken için atlandı (hizalama belirsiz).
- Değişkenler: sıcaklık, tuzluluk, oksijen, fosfat, nitrat, silikat, pH, klorofil. Çıktı: `data/wod_turk_denizleri.csv` (17 714 satır; Marmara 363, Karadeniz 461, Ege 135, Akdeniz 231 cast). Kayıtlar 1955-2000 arasıdır; 2021'e ait kayıt yoktur.
- Betik: `scripts/01_wod.py`.

## 4. Marmara müsilaj çokgenleri (Sentinel-2)
- Kaynak: GitHub `PrattSAVI/Musilaj`, `apis/<tarih>.geojson`, commit c00610f4eae6134f07f7743e3891220dc7bc6201 (2022-03-08). Yazarlar: Pratt SAVI, Bits 'n Bricks, TUM (README'ye göre).
- Yöntem (README): Sentinel-2'den QGIS "Semi-Automatic Classification Plugin" ile; "her koşulda iyi çalışmaz, bir miktar elle temizlik gerekir". Doğruluk raporu yok.
- Lisans: depoda lisans dosyası yok, lisans belirtilmemiş. Yalnızca türetilmiş hücre-gün alan tablosu depoya konuldu, çokgenler konulmadı.
- Kullanılan: 23 tarih (2021-01-22 ... 2021-07-16), `composite/` klasörü kullanılmadı. Aynı güne ait ikinci dosyalar (`a` soneki) birleştirildi.
- Çıktı: `data/musilaj_hucre_gunluk.csv` (OISST hücresi × tarih: müsilaj km², gözlendi bayrağı), `data/musilaj_kapsama.json`. Betik: `scripts/04_musilaj_etiket.py`.
- Kapsama varsayımı: 100 km'lik UTM 35N karesinde o tarihte en az bir çokgen varsa kare gözlenmiş sayıldı; bulut/işlenmiş alan maskesi yok.

## 5. CalCOFI şişe verisi
- Resmî kaynak: calcofi.org Bottle Database. Bu ortamdan erişilemedi (proxy).
- Kullanılan: GitHub `CalCOFI/2025-capstone-calcofi`, `data/merged_bottle_data.csv` (commit c279d60694240c0d4636741f33f1711e84fcac67, 2025-08-25). Resmî şişe tablosu sütunlarını içerir; karbon kimyası ölçülmüş 4 125 satırlık alt küme (O₂, PO₄, NO₃ tam olan 3 981 satır). Lisans: depoda belirtilmemiş.
- Kullanım: yalnızca oksijen–sıcaklık–tuzluluk–besin ilişkisi (`scripts/06_calcofi_oksijen.py`). Türk denizlerine aktarılamadığı görüldü; risk modeline girmez.

## TUR 2 (erişim tarihi 2026-12-02; ham klasör `veri_ham2`, SHA-256 değerleri `data/sha256_ham.json` "tur2")
### 6. NOAA PSL ICOADS 1-degree Enhanced (aylık)
- Yayıncı: NOAA PSL (kaynak NCEI ICOADS R3.0.0 1800-2014, R3.0.2 2015-202507, R3.0.3 202508-). URL: https://downloads.psl.noaa.gov/Datasets/icoads/1degree/global/enh/<değişken>.<mean|nobs>.nc (sst, air, wspd, slp, rhum; her biri ~100 MB; 1960-01 … 2026-10, 802 ay, 1°). Lisans: NOAA açık veri; PSL atıf ister ("data provided by the NOAA PSL, Boulder, Colorado, USA, from their website at https://psl.noaa.gov"). Yayın: Freeman vd. 2017, doi:10.1002/joc.4775.
- Alt küme: dört bölge kutusuyla kesişen 1° hücreler (Marmara 40,5°K × 27,5/28,5/29,5°D), 2001-01…2021-12; gözlem-ağırlıklı bölge ortalaması. Çıktı `data/icoads_aylik.csv` (5 040 satır), `data/icoads_ozet.json`. Betik `scripts/10_icoads.py`.
### 7. NOAA CoastWatch altimetri (ERDDAP nesdisSSH1day)
- Yayıncı: NOAA/NESDIS STAR, ERDDAP: NOAA NMFS SWFSC ERD. URL: https://coastwatch.pfeg.noaa.gov/erddap/griddap/nesdisSSH1day (sla, ugos, vgos; 0,25° günlük; 2017-02-13 … 2026-09-28; "EXPERIMENTAL"; RADS). Lisans: serbest kullanım/dağıtım, garanti yok; NOAA CoastWatch/OceanWatch ve SWFSC ERD anılmalı.
- İndirilen: enlem 35-43, boylam 22-42, 2017-02-13 … 2021-09-05 (3 .nc dosyası, 1 656 gün; kaynakta 10 gün eksik). EKE SLA gradyanından hesaplanır (ugos/vgos Karadeniz-Marmara'da boş). Çıktılar `data/altimetri_*.csv`, `data/altimetri_ozet.json`. Betik `scripts/11_altimetri.py`.
### 8. CalCOFI Bottle Database (resmî)
- URL: https://calcofi.org/downloads/database/CalCOFI_Database_194903-202105_csv_16October2023.zip (37,8 MB; `194903-202105_Bottle.csv` 895 371 satır, `…_Cast.csv` 35 644 satır). Lisans: CC BY 4.0 (https://calcofi.org/data/data-usage-policy/). Kullanım: `scripts/06_calcofi_oksijen.py` (kalite bayrağı boş satırlar; 313 667 satır). Tur 1'in GitHub alt kümesinin yerine geçti.
### 9. NOAA WOD 2020-2022 taraması ve PFL
- s3://noaa-wod-pds/<yıl>/wod_{osd,ctd,apb,drb,mrb,xbt}_<yıl>.nc (2020-2022; OSD 2020 yok) ve wod_{pfl,gld}_2021.nc; 19 dosya, SHA-256 `data/wod_2020_2022_tarama.json`. Dört bölge kutusunda yalnız PFL 2021: Karadeniz 30, Ege 11, Akdeniz 2 profil (yalnız T/S); Marmara 0. Betikler `scripts/12_wod_2020_2022.py`, `13_pfl_karadeniz.py` (`data/wod_pfl_karadeniz_2021.csv`). Ham dosyalar silindi.
### 10. Zenodo BRIDGE-BS CTD Eylül 2021 (kullanılmadı)
- doi:10.5281/zenodo.16753790, METU-IMS (Örek, Yücel, Salihoğlu vd.), CC BY 4.0, `BRIDGE-BS_METU-IMS_Sep21_CTD.txt` (1,8 MB, 11 695 satır, 27 cast, 12-14 Eylül 2021, GB Karadeniz). Özet `data/bridgebs_ctd_2021_ozet.json`. Marmara değil, dönem dışı. Kardeş kayıt 17043577 (şişe kimyası) 2028-01-01'e kadar ambargolu.
### 11. Hadjal, Hu, Barnes 2025, Harmful Algae News 79 (olay bilgisi)
- doi:10.5281/zenodo.15632998, CC BY 4.0, PDF; yalnızca metinsel olay tarihleri, etiket değil.
### Tur 2'de erişilemeyen sunucular
doi.org, api.crossref.org, www.pangaea.de, data.mendeley.com, figshare.com, www.emodnet-chemistry.eu, data.marine.copernicus.eu, cds.climate.copernicus.eu, www.seadatanet.org, rda.ucar.edu, data.ioos.us, earth-search.aws.element84.com, erddap.emodnet-physics.eu, oceanview.pfeg.noaa.gov, kaggle.com.

## Kullanılamayanlar (tur 1 durumu; tur 2 güncellemeleri yukarıda)
| İstenen | Durum |
|---|---|
| NOAA ICOADS | `psl.noaa.gov`, `www.ncei.noaa.gov` proxy tarafından reddedildi (403); AWS Açık Veri'de paketi bulunamadı. OISST + GSOD ile yer değiştirildi (aynı veri değil). |
| Ocean Eddy | Erişilebilir ve Marmara'yı kapsayan açık veri bulunamadı. `zenodo.org`, `www.kaggle.com`, `data.marine.copernicus.eu` erişilemedi; AVISO giriş ister. GitHub'daki `YanlingDu-SHOU/Mesoscale-Oceanic-Eddy-Dataset` Kuroshio SAR görüntüleridir (commit c6ac3c2), geçersiz. |
| Marmara uydu müsilaj (alternatifler) | `zenodo.org`, `data.mendeley.com`, `www.pangaea.de`, `figshare.com` erişilemedi. `MucilageDetection/mucilage_detection_spie22` (commit 58adfd8) indirildi; etiket maskeleri PNG ve konumlandırması doğrulanamadı, kullanılmadı. `germanasergi/mucilage-detection` Adriyatik (T32TQQ, 2024) yama etiketleri içerir, Marmara değildir, kullanılmadı. `EceOzen/sea-snot` etiketleri denetimsiz kümeleme çıktısıdır (kanıtlı etiket değil), kullanılmadı. |
| CalCOFI resmî sunucu, EMODnet, Copernicus, ERDDAP | Erişilemedi. |

## TUR 3 (erişim tarihi 2026-12-02; ham klasör `veri_ham3`, her indirme ayrı alt klasörde; SHA-256 `data/sha256_ham.json` "tur3"; indirme komutları `scripts/15_indir_tur3.sh`)
### 12. RSS CCMP V3.1 6 saatlik 10 m rüzgâr (kullanıldı: aday W/V/Z)
- Yayıncı: Remote Sensing Systems (doi:10.5067/CCMP-6HW10M-L4V31). URL: https://coastwatch.pfeg.noaa.gov/erddap/griddap/ccmp_31 (ERDDAP, 0,25°, 1993-01 … 2024-01). Lisans: CC BY 4.0. Atıf: Mears vd. 2022, Remote Sens. 14, 4230, doi:10.3390/rs14174230; Atlas vd. 2011, BAMS 92, 157-174, doi:10.1175/2010BAMS2946.1. Uydu rüzgârları + ERA5 arka planı birleştiren L4 ANALİZ ürünüdür, gözlem değildir.
- İndirilen: `ws` (rüzgâr hızı, m/s), enlem 39,875-41,125, boylam 26,875-30,125, 2020-11-20 … 2021-09-01; 4 CSV (ws_a…ws_d; 96 096 satır). SHA-256: ws_a 78405b83…9b9e, ws_b 7a138f82…f720, ws_c 166b9883…fb42 (tam değerler `data/ccmp_ozet.json`). Çıktı `data/ccmp_marmara_gunluk.csv` (6 292 hücre-gün; 22 hücre; eksik yok). Betik `scripts/16_ccmp.py`.
### 13. Aqua MODIS günlük klorofil-a 4 km (kullanıldı: aday K/Z)
- Yayıncı: NASA OBPG; dağıtım NOAA NMFS SWFSC ERD ERDDAP `erdMH1chla1day` (R2018, bilim kalitesi, doi:10.5067/AQUA/MODIS/L3M/CHL/2018). Lisans: NASA açık veri politikası (serbest kullanım; ERDDAP: garanti yok). 5 .nc dosyası (chla_1…chla_5; enlem 40,2-41,25, boylam 26,8-30,2; 2020-11-20 … 2021-08-31); piksellerin %7,2'si geçerli (bulut/parıltı). SHA-256 `data/modis_klorofil_ozet.json`. Çıktı `data/modis_klorofil_hucre_gunluk.csv` (2 042 hücre-gün, ≥3 piksel). Betik `scripts/17_modis_chl.py`. Karıştırıcı: mücilaj yüzeyi uydu klorofilini etkileyebilir.
### 14. NOAA PSL CPC günlük yağış (kullanıldı: aday Y/Z)
- Yayıncı: NOAA PSL / CPC. URL: https://downloads.psl.noaa.gov/Datasets/cpc_global_precip/precip.{2020,2021}.nc (0,5°, günlük, V1.0 RT; 59,1 ve 59,9 MB). Lisans: NOAA açık veri; "CPC Global Unified Precipitation data provided by the NOAA PSL, Boulder, Colorado, USA, https://psl.noaa.gov". Alt küme: Marmara havzası kutusu 39,8-41,6 K, 26,0-30,6 D (26 kara hücresi, 731 gün). SHA-256: precip.2020.nc 45af0378…2b7, precip.2021.nc e4ca9845…0e (tam: `data/cpc_yagis_ozet.json`). GSOD yağışıyla r=0,65 (bir gün kayık 0,74). Betik `scripts/18_cpc_yagis.py`. Nehir debisi DEĞİLDİR. CHIRPS pentad (ERDDAP) zaman ekseni uyuşmadığı için (r=-0,05) kullanılmadı.
### 15. Marmara ve komşu Karadeniz in-situ kimya kayıtları (bağlam; modele GİRMEZ)
- Karadurmuş & Sarı 2022, Turkish Journal of Zoology 46(1):93-102, doi:10.3906/zoo-2108-14; Zenodo doi:10.5281/zenodo.13224761 (CC BY 4.0), `source.pdf` SHA-256 8de20ec6…ac93. Tablo 1 (s. 96, koordinatlar), Tablo 4 (s. 99): 22 ve 25 Nisan 2021, Kapıdağ 4 istasyon, yüzey çözünmüş oksijen 2,39-4,6 mg/L (%24-45), SST 14,5-15,6 °C; klorofil-a Sentinel-3 tahmini (ölçüm değil).
- PANGAEA 991564 (Mutlu, Aslan, Özsu 2026, doi:10.1594/PANGAEA.991564, CC BY 4.0): ASTRA Eylül 2025, Marmara KD 8 istasyon (CTD + pH, fosfat, silikat, NOx, NH4, klorofil, Winkler O₂); 36 156 veri noktası; SHA-256 426e653e…3dfc. Etiket dönemi dışı.
- PANGAEA 964633 ve 963988 (Aslan & Krock 2024; Koch vd. 2024; CC BY 4.0): PHYCOB 12-17 Eylül 2021, GB Karadeniz (Marmara değil); SHA-256 faf5b7ee…a4c, f885295a…e9e.
- Zenodo 15100739 (TÜBİTAK BRIDGE-BS 2022-2024, CC BY 4.0, xlsx 366 434 bayt, 3 858 satır): Temmuz, İstanbul Boğazı kuzeyi TBS1/TBS2/TBS3; SHA-256 1fd90dd5…1dd5. Özet: `data/kimya_baglam.json` (`scripts/19_kimya_baglam.py`).
### 16. EMODnet Chemistry gözlem konumu listeleri (yalnız kapsam)
- ERDDAP https://erddap.emodnet.eu (oceanbrowser_opendap_*; "European seas DIVAnd monthly analysis 1960/2023 v2024 [observations]"; DIN, fosfat, klorofil-a, O₂, silikat, amonyum): yalnız zaman/enlem/boylam/derinlik, DEĞER YOK. Marmara kutusunda (40,2-41,2 K, 26,5-30 D) 2015-2023: nitrat/fosfat/amonyum 5 konum (2016: 4, 2019: 1), klorofil 5, O₂ 533 (2021: 287, ayda ~22), silikat 53. Sonuç `data/emodnet_gozlem_kapsam.json` (`scripts/20_emodnet_kapsam.py`). Lisans notu: serbest kullanım, garanti yok; atıf EMODnet Chemistry (DG MARE).
### 17. SeaDataNet CDI üstverisi (yalnız kapsam; veri alınamadı)
- https://cdi.seadatanet.org/sparql/sparql (açık SPARQL, ≤1000 istek/saat). Marmara kutusunda 2015-2023 toplam 352 kayıt; 2021: 74 (O₂ 62, nitrat 59, silikat 59, toplam P 59; hepsi EDMO 802), 2023: 37 (nitrat, fosfat). Kayıt sayfaları tarayıcı doğrulaması ister, veri indirme SeaDataNet girişi gerektirir; kimlik bilgisi kullanılmadı ve doğrulama aşılmadı. `data/seadatanet_cdi_marmara.json`, `scripts/22_seadatanet_cdi.py`.
### Tur 3'te incelenen, kullanılmayan
PANGAEA Marmara aramaları (MEDAR 1975-1990 şişe verisi, Bilim-2 2008 fitoplankton/zooplankton, tortu çekirdekleri); Zenodo 13193408 (2008 olay, tek istasyon), 10493728 (tarihsiz ağır metal), 5607591 (NEMO modeli 2008-09), 12795659 ve 18215808 (Boğazlar modeli), 13951712 GRDR (1984-2018); ERDDAP nesdis/noaacw DINEOF klorofil (coastwatch.noaa.gov'a yönlenir), miamicurrents (0,2°).
### Tur 3'te erişilemeyen sunucular
api.figshare.com, api.datacite.org, api.crossref.org, api.openalex.org, ws.pangaea.de, erddap.emodnet-chemistry.eu, cdi-chemistry.seadatanet.org, cdi-open.seadatanet.org, geo-service.maris.nl, emodnet-chemistry.maris.nl, emodnet-chemistry.webodv.awi.de, nodc.ogs.it, vocab.nerc.ac.uk, coastwatch.noaa.gov, journals.tubitak.gov.tr, linkinghub.elsevier.com, www.mdpi.com. Mendeley Data (arama arayüzü tarayıcıda bile filtreleme yapmadı, sonuç alınamadı) ve figshare.com aranamadı.

## TUR 4 (erişim tarihi 2026-12-03; ham klasör `veri_ham4`, her indirme ayrı alt klasörde; dosya başına SHA-256 `data/sha256_tur4.json`; indirme `scripts/24_indir_tur4.py`, işleme `scripts/25_ozellikler_tur4.py`)
Veri paketlerinin tam listesi, lisansları ve kararları: `data/VERI_KATALOGU.md` (`data/veri_katalogu.json`; Zenodo/PANGAEA üstverisi `data/veri_katalogu_ustveri.json`).
### 18. Kuzey Adriyatik 2024 el etiketli yamalar (kullanıldı: yalnız ikinci olay deneyleri E2/E3)
- GitHub `germanasergi/mucilage-detection`, commit cf07976ef0401005dac4f48cdcb87e173a9ee98e (2026-01-21); `csv/patches_valid.csv`, `patches_final.csv`, `labels.csv`, `labels_corrected.csv` raw.githubusercontent.com'dan indirildi: 4 dosya, 0.6 MB, SHA-256 (özet) `69c9a1d89b2ad10d044cd89a5ef34f68d4200dda2c039410af1e3aace28dadf2`. Lisans belirtilmemiş. Sentinel-2 L2A T32TQQ ve T32TQR, 16 tarih (1 Haz - 31 Tem 2024), 256x256 piksel yamalar (depo yazarının gözle etiketlemesi, `src/notebooks/labeling.ipynb`). Çıktı `data/adriyatik_hucre_gunluk.csv` (211 hücre-gün, 89 pozitif, 20 hücre; `scripts/23_adriyatik_etiket.py`); çelişen 14 yama atıldı. Bağımsız olay doğrulaması: Totti & Ubaldi 2024, Harmful Algae News 77, doi:10.5281/zenodo.14363935 (CC BY 4.0): 1 dosya, 1.3 MB, SHA-256 `f1b03e3c1f98794b75731b5e02ec1e6f0a0d34f22271e9af2ae1dfd251bd12f6`.
### 19. Open-Meteo Historical Weather API, ERA5 (kullanıldı: aileler EW, ET, ER)
- https://archive-api.open-meteo.com/v1/archive, `models=era5`, saatlik UTC; rüzgâr hızı/yönü/hamle 10 m, sıcaklık 2 m, çiy noktası, yüzey ve deniz seviyesi basıncı, kısa dalga ışınım, yağış, bulut, bağıl nem. 22 Marmara + 20 Adriyatik hücre merkezi (ERA5 0,25° ızgara noktasına oturur; döndürülen enlem/boylam `era_grid_lat/lon` sütunlarında): 42 dosya, 14.0 MB, SHA-256 (özet) `ece3841c3c232c3c8ecd7780be13067566491b0c924c7b71c2fcae2cebf81f45`. Lisans: Open-Meteo CC BY 4.0, ticari olmayan kullanım; altta yatan Copernicus ERA5 lisansı (Contains modified Copernicus Climate Change Service information).
### 20. NASA POWER günlük nokta API (kullanıldı: aile AE, yalnız AOD_55)
- https://power.larc.nasa.gov/api/temporal/daily/point (community RE; ALLSKY_SFC_SW_DWN, CLRSKY_SFC_SW_DWN, T2M, WS10M, PRECTOTCORR, RH2M, PS, AOD_55); MERRA-2/SYN1deg kaynaklı. Aynı 42 nokta: 42 dosya, 1.1 MB, SHA-256 (özet) `d2521aaf992d71cc622dfac305a34b79a8a102e268e22bf66fe158571a4b2b5f`. Lisans: NASA açık veri (atıf: NASA POWER). Kullanılan değişken yalnız AOD_55.
### 21. MUR SST v4.1 (kullanıldı: aile MU)
- NASA JPL; ERDDAP `jplMURSST41` (coastwatch.pfeg.noaa.gov), 0,01° günlük `analysed_sst`; Marmara kutusu 40,2-41,25 K, 26,8-30,2 D (2020-11-20…2021-08-31) ve Adriyatik kutusu 43,9-45,8 K, 12,0-13,3 D (2024-05-01…07-31): 14 dosya, 104.1 MB, SHA-256 (özet) `9f8aea7542eb8055bb7359070af977d3e485f514f0461dd73802355a2963c27b`. Lisans: NASA açık veri (PO.DAAC). Türetilen: hücre içi gradyan büyüklüğü (K/km) ve standart sapma.
### 22. Aqua MODIS R2022SQ günlük 4 km: klorofil-a, POC, Kd490, nFLH (kullanıldı: aileler CH, OP)
- ERDDAP `erdMH1chla1day_R2022SQ` (`chlor_a`), `erdMPOC1day_R2022SQ` (`poc`), `erdMH1kd4901day_R2022SQ` (`Kd_490`), `erdMH1cflh1day_R2022SQ` (`nflh`), NASA OBPG; iki olay kutusu: klorofil 6 dosya, 3.1 MB, SHA-256 (özet) `165e6f200d99ea846aa2631d5deece6e8eb5f43910f9b7730b5ee080ef4e7d0d`; POC 6 dosya, 3.1 MB, SHA-256 (özet) `5707ead0c7d44ea1d53c269874469b634ebf487241f453c93c88274ac175d403`; Kd490 6 dosya, 3.1 MB, SHA-256 (özet) `f8c11c8ba919124979f3647c75a3f436e8b7661a870ace92a928459f2a645bf6`; nFLH 6 dosya, 3.1 MB, SHA-256 (özet) `7ae7ca228a1c42abc5775e5387503523e022441df99c0976328a5e130167ee3e`. Lisans: NASA açık veri politikası.
### 23. ESA Ocean Colour CCI v6.0 günlük birleşik sensör (kullanıldı: aile CC)
- ERDDAP `pmlEsaCCI60OceanColorDaily` (Plymouth Marine Laboratory, ESA CCI), `chlor_a`, `adg_443`, `bbp_560`, 0,0417°: klorofil 6 dosya, 3.1 MB, SHA-256 (özet) `2cc766fdf81eb37280bc3469ad484a5eb8716433d5a34f15042f18b543a4f721`; adg_443 6 dosya, 3.1 MB, SHA-256 (özet) `5df7bd14606ffb23f6c1a1c52f11a40705ddcb8261ddcdf3737c2e6600f8b73e`; bbp_560 6 dosya, 3.1 MB, SHA-256 (özet) `56cba50893d3265a1bd1bf4b82465c9c9498747d8b94717fee8d3bdaa6afc6da`. Lisans: ESA CCI/EOCIS/C3S açık ve ücretsiz veri politikası (atıf: Ocean Colour Climate Change Initiative dataset, Version 6.0, ESA, https://climate.esa.int/en/projects/ocean-colour/).
### 24. NOAA PSL CPC küresel günlük yağış 2024 (kullanıldı: aile PR, Adriyatik)
- https://downloads.psl.noaa.gov/Datasets/cpc_global_precip/precip.2024.nc: 1 dosya, 66.1 MB, SHA-256 `0fa9a77e01ce1dc7f440bcb1243146b37542f021c28de4ba92fa156ada229065`. Adriyatik kutusu 43,8-46,5 K, 7,0-13,5 D kara hücreleri ortalaması. (2020-2021 dosyaları tur 3'te.)
### 25. NOAA OISST v2.1, Adriyatik 2024-05-01…07-31 (kullanıldı: aile O)
- AWS Açık Veri, aynı bucket (tur 1): 92 dosya, 140.7 MB, SHA-256 (özet) `c66f2e4b7adc44f0f8c1016e47a06bced881568a94b7daa45f90257a572fd88e`.
### 26. Abacı vd. 2022 el etiketli maskeler (etiket çapraz kontrolü; eğitime girmedi)
- GitHub `MucilageDetection/mucilage_detection_spie22`, commit 58adfd877d7b84cbbbe0398165ec093e7d980795: `data/sentinel2/labels/*.png` (8 dosya) ve `mask/T35T??_WaterMask_20m.png` (2 dosya); SHA-256 `data/etiket_capraz_kontrol.json`. Tarihler: 2021-05-09, 2021-05-12, 2021-05-14, 2021-05-17, 2021-05-19. Sonuç: Pratt ile Spearman rho 0.86 (17 hücre-gün), 0,5 km² eşiğinde uyum %53. `scripts/29_etiket_capraz_kontrol.py`.
### 27. Katalogda incelenip kullanılmayanlar (ayrıntı `data/VERI_KATALOGU.md`)
Zenodo 22897105 (bloom taksonları Rrs; tablo 1 dosya, 0.1 MB, SHA-256 `bbe44880ddf6ee420ede09fd9f5b0a3774f552ea58d37ed5bdf7cda68e1b77fb`), Mendeley 222g3wvcb2 (dosya indirmesi S3 yönlendirmesinde engelli), PANGAEA 849264/849278/804038/804046/916129/846015/853605/964012/690568/683833 (zaman/alan uyuşmuyor), Dryad fqz612k0n, OBIS/GBIF Gonyaulax fragilis (seyrek varlık kaydı), SMOS SSS/VIIRS/DINEOF (coastwatch.noaa.gov yönlendirmesi engelli), Open-Meteo Marine (Marmara 2021 boş), Flood ve Air Quality API'leri (host engelli).
### Tur 4'te erişilemeyen sunucular
coastwatch.noaa.gov (ERDDAP yönlendirme hedefi), flood-api.open-meteo.com, air-quality-api.open-meteo.com, api.osf.io, api.figshare.com, jeodpp.jrc.ec.europa.eu, ghsl.jrc.ec.europa.eu, data.worldpop.org, sedac.ciesin.columbia.edu, www.eea.europa.eu, download.gebco.net, www.gebco.net, www.marineregions.org, land.copernicus.eu, www.emodnet-bathymetry.eu, www.emodnet-chemistry.eu, data.marine.copernicus.eu, cds.climate.copernicus.eu, urs.earthdata.nasa.gov, dataspace.copernicus.eu, www.kaggle.com, huggingface.co, journals.plos.org, pmc.ncbi.nlm.nih.gov, europepmc.org, api.crossref.org, api.openalex.org; 503 (bakım): www.ncei.noaa.gov/data/oceans (GLODAP), data.nodc.noaa.gov, mda.vliz.be, sdi.eea.europa.eu; GitHub API (repo uç noktaları) bu oturumda kapalı, raw.githubusercontent.com açık; data.mendeley.com dosya indirmeleri S3 hostuna yönlenir (engelli); oceancolor.gsfc.nasa.gov 444 döndürdü (tarayıcı kimliği taklit edilmedi).
