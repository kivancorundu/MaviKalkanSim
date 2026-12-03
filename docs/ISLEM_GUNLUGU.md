# İşlem günlüğü (tur 5; kısa, tarihli)
Amaç: yarıda kalırsa devam edebilmek. Her aşamadan sonra güncellenir ve commit'lenir.

- 2026-12-03 Başlangıç: README, RAPOR 1-21, katalog, egit_v5, test_model okundu. Ağ: earth-search.aws.element84.com, sentinel-cogs (S3), coastwatch.noaa.gov, planetarycomputer erişilebilir; erddap.marine.copernicus.eu bağlanamadı (000; 30 sn sonra yeniden denenecek, yine olmazsa not).
- Veri sorunu bulundu: Sentinel-2 L2A COG'larında STAC "offset -0,1" üstverisi her sahnede DN'ye yansımıyor (bazı sahnelerde +1000 var, bazılarında yok). Sahne başına veriden saptama eklendi (`scripts/s2oku.py`).
- Önceden kayıt A (RAPOR bölüm 22) commit 357c736.
- Statik su maskesi (6 döşeme) `scripts/31_su_maskesi.py`, çıktı `data/su_maskesi_ozet.json`.
- Sınıflandırıcı (`scripts/32_s2_siniflandirici.py`, tek seferlik doğrulama yapıldı): seçilen M2 (HistGradientBoosting), θ=0,95. V1 Marmara doğrulama F1 0,623 [0,544; 0,689] (G1 GEÇTİ, sınırda); V2 Adriyatik yama F1 0,576 [0,40; 0,72] < 0,60 (G4 GEÇMEDİ: Adriyatik'e uygulanmayacak). Sonuç `data/s2_siniflandirici.json`.
- 2026-12-03 Önceden kayıt B (RAPOR bölüm 24) commit 8791d1b. Open-Meteo günlük kotası doldu (429); meteoroloji NASA POWER/MERRA-2'ye geçirildi (RAPOR 24.8 düzeltme notu, aday çalıştırılmadan). Çok yıllı özellik tablosu `scripts/35_ozellikler_tur5.py` ile üretildi (OISST ERDDAP, MODIS klorofil ERDDAP, POWER).
