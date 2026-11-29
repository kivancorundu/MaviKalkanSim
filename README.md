# Mavi Kalkan Simülatörü

Mavi Kalkan, yapay zekâ destekli bir müsilaj erken uyarı ve takip sistemidir. Bu depo, sistemin nasıl çalışacağını tarayıcıda gösteren simülasyonu içerir.

`index.html` dosyasını tarayıcıda açmanız yeterli. Kurulum gerekmez.

## Ne gösterir

- **Uzman şamandıralar:** Her şamandıra tek bir değişkeni ölçer: sıcaklık (SIC-01), pH (PH-02), azot (AZT-03), fosfat (FOS-04) ve çözünmüş oksijen (ÇO-05). Aynı bölgedeki beş şamandıra 12 saatte bir aynı anda ölçer; her ölçüm konum ve zamanla kaydedilir.
- **Karar sistemi:** Ölçümler önce kural kontrollerinden geçer (fiziksel aralık, 3 gün değişmeyen değer, oksijenin doygunluğa göre tutarlılığı). Sonra her değişkeni ayrı bir analiz modülü değerlendirir ve merkezi karar bunları, sıcaklık × azot etkileşimiyle birlikte birleştirir.
- **24 · 48 · 72 saatlik tahmin:** Son 3 günün eğilimi ileriye taşınır. Zamanı gelen her tahmin gerçekleşen riskle karşılaştırılır ve tahmin hatası gösterilir.
- **Erken uyarı:** Şimdiki risk ya da bir tahmin iki ölçüm üst üste %60'ı aşarsa ekiplere haber verilir. Denize otomatik olarak hiçbir madde bırakılmaz.
- **Bölgesel risk haritası:** Dört şamandıra grubu (istasyon, dere ağzı, kıyıdan 2 km, açık deniz 5 km). Ölçülen bölgeler düz, aralarında enterpolasyonla tahmin edilen alanlar taralı gösterilir.
- **Karşılaştırmalı deney:** Aynı suda üç durum yan yana çalışır: Mavi Kalkan yok, çalışıyor ve arızalı. Arıza olarak iletişim kesintisi, takılı kalan ÇO şamandırası (kural kontrolü yakalar) ya da düşük okuyan azot şamandırası (kural kontrolü yakalayamaz) seçilebilir.
- **Dört deniz, gerçek değerler:** Marmara (İzmit Körfezi), Karadeniz (Trabzon, Ganita sahili), Ege (İzmir Körfezi) ve Akdeniz (Mersin Körfezi). Tuzluluk, aylık yüzey suyu sıcaklığı ve azot düzeyi bilimsel yayınlardan ve ÇŞB izleme raporlarından alındı. Kaynaklar sayfadaki "Denizlerin gerçek değerleri" tablosunda.

## Varsayımlar

- Simülasyondaki "yapay zekâ" eğitilmiş bir model değildir. Analiz modülleri ve merkezi karar, ağırlıkları elle seçilmiş bir risk puanı ve son 3 günün doğrusal eğilimiyle temsil edilir. Gerçek sistemde modüller ölçüm verisiyle eğitilmeli ve tahmin başarısı gerçek verilerle gösterilmelidir.
- Uyarıdan sonraki ekip önlemi bir varsayımdır: kıyıdan gelen besin yükü deşarj denetimiyle %45 azalır ve ekip teknesi su kolonundaki kümeleri toplar. Sayfadan "önlem alınmaz" seçeneğiyle uyarının tek başına müsilajı durdurmadığı görülebilir.
- Deniz modelinin katsayıları müsilaj oluşumunun bilinen koşullarını temsil edecek şekilde seçildi; gerçek ölçümlerle kalibre edilmedi. Trabzon için azot yükü doğrudan ölçüm değil, dere ve açık deniz değerlerinden yapılmış bir tahmindir.
