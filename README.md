# Mavi Kalkan Simülatörü

Mavi Kalkan, yapay zekâ destekli bir müsilaj erken uyarı ağı fikridir. Bu depo, sistemi **gerçek veriyle yeniden oynatan** tek sayfalık uygulamayı içerir. `index.html` dosyasını tarayıcıda açmak yeterlidir (veri ve model sayfanın içine gömülüdür).

## Ne gösterir
- 2021 Ocak–Ağustos arası günlerin yeniden oynatımı: NOAA OISST yüzey sıcaklığı ve anomalisi, NOAA GSOD kıyı istasyonu rüzgâr/hava/basınç, Sentinel-2'den çıkarılmış Marmara müsilaj alanları (PrattSAVI/Musilaj).
- Verisi olmayan şamandıra kanalları (pH, azot, fosfat, çözünmüş oksijen) "veri yok" görünür.
- Risk: bu verilerle eğitilmiş L2 lojistik regresyon (tarayıcıda hesaplanır). Aynı gün ve 24/48/72 saat ufukları, hücre bazlı harita, eğitimde görülmemiş tarihlerde ölçülmüş başarı.
- Kanıta dayalı karşılaştırma: ilk uydu saptaması, model uyarısı, ve gerçek veriden bir akış çıkarılınca modelin değişimi.
- "Veri ve model" bölümü: kaynaklar, lisanslar, metrikler, sınırlar.

## Sonuç (dürüst özet)
Model kanıtlanmış bir tahmin sistemi değildir: aynı gün AUC 0,59 (%95: 0,48–0,71), 48/72 saatte şans düzeyinin altında. Tek olay, tek yıl, otomatik etiket. Ayrıntı: `docs/RAPOR.md`.

## Tur 2 (ICOADS, altimetri, resmî CalCOFI)
NOAA PSL ICOADS (aylık 1°), NOAA altimetri (SLA ve ondan hesaplanan girdap kinetik enerjisi; girdap atlası değil) ve resmî CalCOFI eklendi; dört aday özellik kümesi önceden kayıtlı kuralla denendi. Sonuç: iyileşme gösterilemedi (en iyi aday ΔLL 0,008 < 0,01; iç içe AUC 0,55), model tur 1 girdileriyle kaldı. Marmara 2021 kimya verisi (WOD 2020-2022 dâhil) ve ek müsilaj etiketi bulunamadı. Ayrıntı: `docs/RAPOR.md` bölüm 9-12.

## Tur 3 (CCMP rüzgâr, MODIS klorofil, CPC yağış, kimya taraması)
Marmara 2021 pH/nitrat/fosfat/oksijen serisi ve ek müsilaj etiketi yine bulunamadı (EMODnet yalnız konum verir; SeaDataNet CDI'da 2021 için 74 Marmara kaydı görünür ama indirme giriş ister, kullanılmadı). Bulunan tek 2021 Marmara ölçümü Nisan 2021 Kapıdağ oksijenidir (Karadurmuş & Sarı 2022) ve sayfada gösterilir. Yeni uydu/analiz girdileri önceden kayıtlı kuralla denendi: aynı gün için iyileşme gösterilemedi (iç içe ΔAUC +0,03, aralık sıfırı kapsıyor), model tur 1 girdileriyle kaldı (AUC 0,59). Ayrıntı: `docs/RAPOR.md` bölüm 13-16, künye: `data/KAYNAKLAR.md` bölüm 12-17.

## Tur 4 (derin veri taraması, ikinci olay, olaylar arası aktarım)
72 kaynak grubu gerçekten açıldı ya da indirilmesi denendi (içlerinde yüzün üzerinde ayrı Zenodo/PANGAEA/GitHub/ERDDAP kaydı); lisans, kapsam, indirme sonucu, karar ve neden `data/VERI_KATALOGU.md` ile sayfadaki "Veri paketleri" bölümünde (17 kullanıldı, 7 bağlam, 39 elendi, 9 erişilemedi). Yeni gerçek kanallar: Open-Meteo ERA5, NASA POWER aerosol, MUR SST 0,01°, MODIS R2022SQ (klorofil, POC, Kd490, nFLH), ESA OC-CCI v6, CPC 2024, OISST Adriyatik 2024. İkinci olay: Kuzey Adriyatik Haz-Tem 2024 (GitHub'da gözle etiketlenmiş Sentinel-2 yamaları; olay Totti & Ubaldi 2024 ile doğrulanır). Pratt etiketleri, Abacı vd. el maskeleriyle bağımsız kontrol edildi: alan ilişkisi güçlü (ρ=0,86) ama 0,5 km² eşiğinde uyum %53 (Pratt müsilajı eksik saptıyor).
Sonuç (önceden kayıtlı kurallarla, `docs/RAPOR.md` bölüm 17-21): yedi yeni aday küme kuralı geçmedi, **model A korundu** (aynı gün AUC 0,59 [0,48-0,71]); model bir olayda eğitilip diğerinde sınanınca şansın üstünde aktarım gösterilemedi (en geniş küme Marmara→Adriyatik AUC 0,59, Adriyatik→Marmara 0,48); iki olaylı havuz tek olaylıdan iyi değil; Marmara'da basit kalıcılık tabanı (AUC 0,70) modelden yüksek. Ablasyon: yalnız rüzgâr (ve muhtemelen zaman vekili olan yağış) sinyal taşıyor, SST aktarımı kötüleştiriyor, okyanus rengi/aerosol/ışınım katkısız.

## Tur 5 (Sentinel-2'den etiket genişletme, çok yıllı negatifler, literatür olayları, proxy, model aileleri, kural tabanlı uyarı)
Altı yol, kurallar sonuç görülmeden ayrı commit'lerle yazılarak denendi (`docs/RAPOR.md` bölüm 22-27). **Kanıtlanan:** açık Sentinel-2 L2A verisinden Marmara için piksel sınıflandırıcısı görülmemiş 4 döşeme-tarihte F1 0,62 [0,54; 0,69] verdi (eşik 0,60, sınırda); 2017-2025 taramasından (2 364 sahne, 951 tarih, 15 087 hücre-gün) 6 378 hücre-gün güvenilir negatif ve 2021 için 188 türetilmiş pozitif elde edildi; bu etiketler "Sentinel-2'den türetilmiş, sınıflandırıcı doğruluğu F1 0,62" diye anılır. **Kanıtlanmayan:** yerel modelin iyileştiği. Yedi aday (çok yıllı negatifler, yeni girdiler, klorofil proxy ön eğitimi, HistGradientBoosting, türetilmiş etiketle eğitim) önceden yazılmış iyileşme kuralını geçmedi (en iyi aday ΔAUC +0,048 [−0,118; +0,270], eşik +0,05 ve alt sınır > 0); `data/model.json` değişmedi (AUC 0,590 [0,48; 0,71]). Kalıcılık tabanı (AUC 0,70) hâlâ modelden yüksek. Etiket genişletme 2021 dışında doğrulanmış yeni bir pozitif olay üretmedi; Adriyatik için sınıflandırıcı eşiği geçmedi (F1 0,58), Marmara→Adriyatik aktarımı gösterilemedi, onset AUC'si post-hoc mevsim kontrolüyle mevsimselliğe bağlandı, literatür ayları yalnız zayıf bir ipucu (4 ay, tek olay dönemi), kural tabanlı rejim uyarısının yanlış alarm oranı 0,75-0,78. Olay-kümeli aralık, bağımsız insan denetimi ve ek olay olmadan bundan fazlası iddia edilemez. Sonraki ölçümler RAPOR bölüm 27'de.
Yeni kaynaklar (künye: `data/KAYNAKLAR.md` #28-32, `data/VERI_KATALOGU.md` satır 73-80): Sentinel-2 L2A COG (Earth Search), OISST ve MODIS klorofil ERDDAP 2002-2025, NASA POWER MERRA-2 (Open-Meteo kotası dolduğu için), literatür PDF'leri (CC BY 4.0). Erişilemeyen: Open-Meteo ERA5 (HTTP 429), Copernicus Marine ERDDAP.

## Tur 6 (Landsat ile tarihsel Marmara olayları: çapraz-sensör doğrulama)
Tek-olay sorununu aşmak için 2007-2008 olaylarını Landsat 5/7 ile etiketlemek önceden kayıtlı bir yol olarak denendi (`docs/RAPOR.md` bölüm 28-30; anonim Planetary Computer STAC, giriş yok). Önce çapraz-sensör doğrulama: S2 el maskelerinden eğitilen ortak-bant (11 özellik) sınıflandırıcı, aynı gün Landsat sahnelerinde **F1 0,34 [0,25; 0,42] (Landsat 7, 9 Mayıs 2021) ve 0,35 [0,23; 0,42] (Landsat 8, 17 Mayıs 2021)** verdi; önceden yazılmış kapı (F1 ≥ 0,60) GEÇİLMEDİ. Bu yüzden sınıflandırıcı tarihsel yıllara uygulanmadı, 2007-2008 yalnız literatür ayı düzeyinde kaldı ve olay-kümeli doğrulama çalıştırılmadı; `data/model.json` değişmedi. Post-hoc tanı: aynı sınıflandırıcı aynı gün S2'de F1 0,64-0,66, Landsat'ta eşikten bağımsız AUC 0,94/0,84 ama en iyi eşikle F1 en çok 0,40 (nedenler ayrıştırılmadı). Olay pencerelerinde STAC'a göre yalnız 10 (2007-10..2008-01) ve 7 (2008-10..11) Landsat 5/7 sahnesi var (7 ve 5 tarih). MODIS 250 m günlük ürün bulunamadı. **Sonuç: çoklu olaylı doğrulama açık veriyle bugün mümkün değil.** "Açık veriyle ulaşılabilir sınır" (ne kanıtlandı, ne kanıtlanamaz, gereken ölçümler: şamandıra kimyası ve çok yıllı bağımsız etiket) RAPOR bölüm 30'dadır.

## Kaynaklar
Kullanılan: NOAA OISST v2.1, NOAA GSOD, NOAA WOD (tarihsel bağlam), PrattSAVI/Musilaj etiketleri, CalCOFI (yalnızca oksijen ilişkisi, Türk denizlerine aktarılamadı). Tur 4: Adriyatik 2024 etiketleri (germanasergi/mucilage-detection), ERA5, POWER, MUR, MODIS R2022SQ, OC-CCI. Tur 5: Sentinel-2 L2A (Copernicus), OISST/MODIS ERDDAP 2002-2025, POWER MERRA-2, literatür olay tarihleri. Tur 6: Landsat Collection 2 Level-2 (Planetary Computer; yalnız çapraz-sensör doğrulama). Tur 2: ICOADS, NOAA altimetri, resmî CalCOFI alındı; Ocean Eddy atlası 2021'i kapsamadığı için kullanılamadı. Künye: `data/KAYNAKLAR.md`.

## Yapı
`scripts/` (indirme, işleme, `egit.py` ... `egit_v5.py`, tur 5-6: `31`-`52` numaralı betikler, `test_model.js`), `data/` (küçük işlenmiş tablolar, `model.json`, `model_metrikleri*.json`, `VERI_KATALOGU.md`), `docs/RAPOR.md`.
Test: `node scripts/test_model.js` (JS çıkarımı = Python, fark < 1e-6).

## Ekipler ve güvenlik
Uyarılar yalnızca ekiplere haber verir. Denize otomatik olarak hiçbir madde bırakılmaz. Önleme iddiası yoktur.
