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

## Kaynaklar
Kullanılan: NOAA OISST v2.1, NOAA GSOD, NOAA WOD (tarihsel bağlam), PrattSAVI/Musilaj etiketleri, CalCOFI (yalnızca oksijen ilişkisi, Türk denizlerine aktarılamadı). Alınamayan: ICOADS, Ocean Eddy. Künye: `data/KAYNAKLAR.md`.

## Yapı
`scripts/` (indirme, işleme, `egit.py`, `test_model.js`), `data/` (küçük işlenmiş tablolar, `model.json`, `model_metrikleri.json`), `docs/RAPOR.md`.
Test: `node scripts/test_model.js` (JS çıkarımı = Python, fark < 1e-6).

## Ekipler ve güvenlik
Uyarılar yalnızca ekiplere haber verir. Denize otomatik olarak hiçbir madde bırakılmaz. Önleme iddiası yoktur.
