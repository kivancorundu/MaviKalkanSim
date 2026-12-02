# Mavi Kalkan: gerçek veriyle yeniden kurulum raporu

## 1. Özet
Simülasyon, uydurma ekosistem modelinden çıkarılıp kayıtlı gerçek veriyi gün gün yeniden oynatan bir sayfaya çevrildi. Risk, bu verilerle eğitilmiş yerel bir lojistik regresyon modelinden gelir; model katsayıları JSON'a aktarıldı ve tarayıcıda JavaScript ile çalışır (sunucu ve dış API yok). JS çıkarımı Python ile 5e-13 farkla aynı sonucu verir (`node scripts/test_model.js`).

**Ana sonuç: model kanıtlanmış bir erken uyarı sistemi değildir.** Aynı gün tespit olasılığı için AUC 0,59 (%95 aralık 0,48–0,71), Brier beceri skoru +0,043. 24 saat için AUC 0,575; 48 saat (0,46) ve 72 saat (0,43) şansın üstünde değil. Güven aralıkları 0,5'i kapsar.

## 2. Elde edilenler ve engellenenler
| İstenen | Sonuç |
|---|---|
| NOAA ICOADS | Alınamadı. `psl.noaa.gov` ve `www.ncei.noaa.gov` proxy'de 403; `calcofi.org`, `zenodo.org`, `kaggle.com`, `data.mendeley.com`, `pangaea.de`, `figshare.com`, `osf.io`, `doi.org`, `huggingface.co`, `data.marine.copernicus.eu`, `emodnet.ec.europa.eu` bağlantı kurulamadı. AWS Açık Veri'de ICOADS yok. Yerine NOAA OISST v2.1 (SST, anomali) ve NOAA GSOD (rüzgâr, hava sıcaklığı, basınç) kullanıldı; bunlar ICOADS değildir. |
| Ocean Eddy | Kullanılamadı. Erişilebilen tek eddy seti Kuroshio SAR görüntüleridir (geçersiz coğrafya). AVISO giriş ister. Modelde girdap girdisi yoktur. |
| Marmara müsilaj uydu verisi | `PrattSAVI/Musilaj` Sentinel-2 çokgenleri (GitHub, 23 tarih, 2021). Otomatik sınıflandırma, doğruluk raporu ve lisans yok. |
| CalCOFI | Resmî site erişilemedi; resmî şişe sütunlarını içeren GitHub alt kümesi (4 125 satır) kullanıldı. |
| Ek kanıtlı veri | NOAA WOD (OSD): Türk denizlerinde 1955–2000 oksijen/besin/pH kayıtları; yalnızca tarihsel bağlam. 2021 için Türk denizlerinde oksijen, nitrat, fosfat, pH verisi bulunamadı. |

Ayrıntılı künye, dosya sayıları ve SHA-256: `data/KAYNAKLAR.md`, `data/sha256_ham.json`.

## 3. Öğrenme görevi ve gerekçe
Etiket: 0,25° OISST hücresinde, o tarihte uydu gözlemi olan yerde Sentinel-2 müsilaj alanı ≥ 0,5 km² (eşik bu projede seçildi; duyarlılık analizi yapılmadı). Yalnızca uydu gözlemi olan hücre-günler kullanıldı çünkü çokgen olmayan yer "temiz" değil "bilinmiyor"dur. Kapsama, 100 km'lik UTM karesinde en az bir çokgen bulunmasından çıkarıldı (varsayım; bu yüzden pozitif oran gerçekte olduğundan yüksek olabilir). 297 hücre-gün, 59 pozitif, 19 tarih.
Girdiler (hepsi o tarih ve öncesi): SST, SST anomalisi, SST 7 gün değişimi, anomali 7 gün ort., rüzgâr 3 ve 7 gün ort., hava sıcaklığı 3 gün ort., basınç 3 gün ort. (GSOD girdileri hücreye en yakın, o gün değeri olan kıyı istasyonundan). Nitrat/fosfat/oksijen/pH girdisi yok çünkü 2021 verisi yok. Girdap girdisi yok.
Model: L2 lojistik regresyon (basit tutuldu, çünkü 59 pozitif ve tek olay var). Ufuk h = özelliklerin etiketten h gün önceki olması (24/48/72 saat günlük veriyle desteklenir, saatlik tahmin üretilmez).

## 4. Doğrulama ve metrikler
Ay bloklarına göre dışarıda bırakma (Oca–Şub, Nis, May, Haz, Tem), test tarihlerinin ±7 gününde eğitim satırı atıldı, düzenleme gücü C her katlamada iç içe çapraz doğrulamayla seçildi. Güven aralığı: tarihe göre bootstrap (2000).

| Ufuk | AUC [%95] | Brier | Brier taban | Beceri |
|---|---|---|---|---|
| Aynı gün | 0,590 [0,480–0,705] | 0,162 | 0,169 | +0,043 |
| +24 sa | 0,575 [0,467–0,723] | 0,164 | 0,169 | +0,033 |
| +48 sa | 0,462 [0,334–0,644] | 0,172 | 0,169 | −0,017 |
| +72 sa | 0,432 [0,293–0,624] | 0,175 | 0,169 | −0,034 |

Aynı gün, eşik = eğitim pozitif oranı: TP 50, FP 157, FN 9, TN 81 (kesinlik %24, duyarlılık %85; taban oran %20; "hep negatif" taban %80 doğruluk, sıfır duyarlılık). Ablasyon: yalnız rüzgâr AUC 0,628, Brier beceri +0,085 (ön tanımlı model değildi; yalnız bilgi için); yalnız SST AUC 0,226 (Temmuz'da SST en yüksek, müsilaj saptanmadı). Betimsel: müsilaj saptanan hücre-günlerde 3 günlük rüzgâr ortalama 0,93 m/s düşük (%95 aralık −1,37…−0,54), tek anlamlı fark budur.
CalCOFI oksijen modeli: CalCOFI içinde R² 0,98; Türk denizi WOD verisinde R² negatif (Marmara hata 112 µmol/kg, sabit ortalama tahmini 80). Aktarılamadı, kullanılmadı.

## 5. Sayfadaki karşılaştırma
"Mavi Kalkan yok" = ilk uydu saptaması; "çalışıyor" = modelin bölge uyarısı (hücrede 3 gün üst üste eşik üstü, hücrelerin seçilebilir oranı) ve gerçek erken uyarı süresi; "arızalı" = gerçek veriden bir akışı çıkarıp (eksik girdi eğitim ortalamasıyla doldurulur) modelin çıktısındaki ölçülmüş değişim. Varsayılan dönemde model sürekli alarma yakın davranır (uyarı günü %44); bu ayrıca gösterilir. Önleme iddiası yoktur.

## 6. Eski uygulamadan kaldırılanlar ve nedeni
Hepsi veri setlerinde karşılığı olmadığı için: fitoplankton/müsilaj indeksi dinamiği ve katsayıları, YUZEY_ESIGI, balık/oksijen mantığı, elle seçilmiş modül ağırlıkları ve 30/60 eşikleri, sıcaklık×azot etkileşimi, "ekip önlemi" etkisi (%45 yük azalması, toplama oranı), "müsilaj engellendi" ifadeleri, aylık SST enterpolasyonu, pH başlangıç değerleri, Trabzon azot tahmini, literatürden gelen `DENIZLER` değerleri ve eski "gerçek değerler" tablosu, 12 saatlik sentetik ölçüm, sentetik 24/48/72 saat doğrusal eğilim tahmini, IDW haritası. Bunların yerine: gerçek tarihli yeniden oynatma, etiketli model, WOD/OISST/GSOD'dan hesaplanan değer tablosu, hücre bazlı harita.

## 7. Kalan sınırlar ve doğrulanmayanlar
- Tek deniz, tek yıl, tek olay; otomatik sınıflandırılmış, doğruluğu bilinmeyen etiket; bulut maskesi yok.
- Haziran sonrası azalma çevre koşullarına bağlanamaz; başka etkenler ayrıştırılamaz.
- 0,25° çözünürlük; İzmit Körfezi ayrı hücre değil. İstasyon verisi deniz üstünü temsil etmeyebilir.
- Çıkarılan şamandıra kanalları (pH, azot, fosfat, oksijen) 2021 için "veri yok" gösterilir.
- Doğrulanmadı: çokgenlerin gerçek müsilajla örtüşmesi; uyarı kuralının başarısı; eşik (0,5 km²) duyarlılığı; `PrattSAVI/Musilaj` ve CalCOFI alt kümesinin lisansları; SPIE 2022 el etiketleriyle çapraz kontrol (konumlandırılamadı).
- Sayfa yalnızca ekiplere haber verir; denize hiçbir madde bırakmaz.

## 8. Yeniden üretim
`pip install pandas numpy scikit-learn netCDF4 shapely pyproj`, sonra `scripts/01_wod.py` … `07`, `egit.py`, `08_replay.py` (index.html'e veriyi gömer), `09_kaynak.py`, `node scripts/test_model.js`. `PrattSAVI/Musilaj` ve `CalCOFI/2025-capstone-calcofi` depoları `HAM/gh_<sahip>_<depo>` altına klonlanmalıdır.
