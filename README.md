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

## Kaynaklar
Kullanılan: NOAA OISST v2.1, NOAA GSOD, NOAA WOD (tarihsel bağlam), PrattSAVI/Musilaj etiketleri, CalCOFI (yalnızca oksijen ilişkisi, Türk denizlerine aktarılamadı). Tur 2: ICOADS, NOAA altimetri, resmî CalCOFI alındı; Ocean Eddy atlası 2021'i kapsamadığı için kullanılamadı. Künye: `data/KAYNAKLAR.md`.

## Yapı
`scripts/` (indirme, işleme, `egit.py`, `test_model.js`), `data/` (küçük işlenmiş tablolar, `model.json`, `model_metrikleri.json`), `docs/RAPOR.md`.
Test: `node scripts/test_model.js` (JS çıkarımı = Python, fark < 1e-6).

## Ekipler ve güvenlik
Uyarılar yalnızca ekiplere haber verir. Denize otomatik olarak hiçbir madde bırakılmaz. Önleme iddiası yoktur.
