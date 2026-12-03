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
