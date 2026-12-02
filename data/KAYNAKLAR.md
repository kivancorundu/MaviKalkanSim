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

## Kullanılamayanlar
| İstenen | Durum |
|---|---|
| NOAA ICOADS | `psl.noaa.gov`, `www.ncei.noaa.gov` proxy tarafından reddedildi (403); AWS Açık Veri'de paketi bulunamadı. OISST + GSOD ile yer değiştirildi (aynı veri değil). |
| Ocean Eddy | Erişilebilir ve Marmara'yı kapsayan açık veri bulunamadı. `zenodo.org`, `www.kaggle.com`, `data.marine.copernicus.eu` erişilemedi; AVISO giriş ister. GitHub'daki `YanlingDu-SHOU/Mesoscale-Oceanic-Eddy-Dataset` Kuroshio SAR görüntüleridir (commit c6ac3c2), geçersiz. |
| Marmara uydu müsilaj (alternatifler) | `zenodo.org`, `data.mendeley.com`, `www.pangaea.de`, `figshare.com` erişilemedi. `MucilageDetection/mucilage_detection_spie22` (commit 58adfd8) indirildi; etiket maskeleri PNG ve konumlandırması doğrulanamadı, kullanılmadı. `germanasergi/mucilage-detection` Adriyatik (T32TQQ, 2024) yama etiketleri içerir, Marmara değildir, kullanılmadı. `EceOzen/sea-snot` etiketleri denetimsiz kümeleme çıktısıdır (kanıtlı etiket değil), kullanılmadı. |
| CalCOFI resmî sunucu, EMODnet, Copernicus, ERDDAP | Erişilemedi. |
