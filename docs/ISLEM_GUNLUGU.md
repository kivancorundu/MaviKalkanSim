# İşlem günlüğü (tur 5; kısa, tarihli)
Amaç: yarıda kalırsa devam edebilmek. Her aşamadan sonra güncellenir ve commit'lenir.

- 2026-12-03 Başlangıç: README, RAPOR 1-21, katalog, egit_v5, test_model okundu. Ağ: earth-search.aws.element84.com, sentinel-cogs (S3), coastwatch.noaa.gov, planetarycomputer erişilebilir; erddap.marine.copernicus.eu bağlanamadı (000; 30 sn sonra yeniden denenecek, yine olmazsa not).
- Veri sorunu bulundu: Sentinel-2 L2A COG'larında STAC "offset -0,1" üstverisi her sahnede DN'ye yansımıyor (bazı sahnelerde +1000 var, bazılarında yok). Sahne başına veriden saptama eklendi (`scripts/s2oku.py`).
- Önceden kayıt A (RAPOR bölüm 22) commit 357c736.
- Statik su maskesi (6 döşeme) `scripts/31_su_maskesi.py`, çıktı `data/su_maskesi_ozet.json`.
- Sınıflandırıcı (`scripts/32_s2_siniflandirici.py`, tek seferlik doğrulama yapıldı): seçilen M2 (HistGradientBoosting), θ=0,95. V1 Marmara doğrulama F1 0,623 [0,544; 0,689] (G1 GEÇTİ, sınırda); V2 Adriyatik yama F1 0,576 [0,40; 0,72] < 0,60 (G4 GEÇMEDİ: Adriyatik'e uygulanmayacak). Sonuç `data/s2_siniflandirici.json`.
- 2026-12-03 Önceden kayıt B (RAPOR bölüm 24) commit 8791d1b. Open-Meteo günlük kotası doldu (429); meteoroloji NASA POWER/MERRA-2'ye geçirildi (RAPOR 24.8 düzeltme notu, aday çalıştırılmadan). Çok yıllı özellik tablosu `scripts/35_ozellikler_tur5.py` ile üretildi (OISST ERDDAP, MODIS klorofil ERDDAP, POWER).
- 2026-12-03 Tarama bitti (2 364 sahne, 951 tarih, 15 087 hücre-gün: 1 260 türetilmiş pozitif / 7 127 negatif / 6 700 bilinmiyor); gözle denetim (pencere dışı pozitiflerden 16 kesit: 0 müsilaj benzeri, 12 yanlış pozitif, 4 belirsiz); RAPOR bölüm 23 yazıldı. `scripts/41_cok_olay.py` önceden kayıtlı haliyle bir kez çalıştırıldı (734 sn), çıktı `data/model_metrikleri_v6.json`. (Kod denemesi SMOKE=1 ile Pratt etiketleri karıştırılarak yapıldı; kısmi veride D21/M→A/lit_ay çıktıları kazara görüldü, tasarım değiştirilmedi.)
- Ana ölçüt (P, 297 Pratt hücre-günü, ay bloğu dışarıda bırakma): C0 AUC 0,590 [0,48; 0,71]; en yüksek aday C2 0,638 [0,53; 0,76], ΔAUC +0,048 (%99,29: −0,12; +0,27) < +0,05 ve alt sınır < 0: hiçbir aday önceden kayıtlı iyileşme kuralını GEÇMEDİ; model.json DEĞİŞMEZ. Kalıcılık tabanı AUC 0,70 [0,64; 0,76] hâlâ en iyi.
- 2026-12-04 Kullanım limiti sıfırlandı; devam: bölüm 25-27 (sonuçlar, sınırlar, anlatı), sayfa (v-tur5), README, katalog, push, artifact.
