# Mavi Kalkan: gerçek veriyle yeniden kurulum raporu

**Güncel durum (tur 4, 2026-12-03):** 72 kaynak grubu incelendi (`data/VERI_KATALOGU.md`); ikinci olay (Kuzey Adriyatik 2024) eklendi; yedi yeni aday küme önceden kayıtlı kuralı geçmedi, model A korundu (aynı gün AUC 0,59 [0,48-0,71]); olaylar arası aktarılabilirlik ve havuzlu eğitimin üstünlüğü gösterilemedi; Marmara'da kalıcılık tabanı (AUC 0,70) modelden yüksek. Ayrıntı: bölüm 17-21 (aşağıda; bölüm 1-16 önceki turlardır).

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

---

# TUR 2 (yeni veri ve yeniden eğitim)

## 9. Önceden kayıt (pre-registration): sonuçlara bakmadan yazıldı
Bu bölüm, `scripts/egit_v3.py` çalıştırılmadan ve yeni özelliklerle hiçbir model değerlendirilmeden önce yazıldı ve ayrı bir commit olarak kaydedildi (commit geçmişi sırayı gösterir). Yalnızca yeni özelliklerin betimsel özetleri (eksik oranı, dağılım) görülmüştü; hiçbir model metriği görülmedi.

**Görev ve etiket (değişmedi).** Marmara 2021, 0,25° OISST hücresi × uydu gözlemli gün; etiket Sentinel-2 müsilaj alanı ≥ 0,5 km². Satır kümesi tur 1 ile aynıdır (297 hücre-gün, 59 pozitif, 19 tarih): ek etiket kaynağı bulunamadığı için etiketler yenilenmedi.

**Aday özellik kümeleri** (hepsi L2 lojistik regresyon, eğitim katlamasında standartlaştırılmış, C ızgarası ve iç içe blok-çapraz doğrulama tur 1 ile aynı):
- A (tur 1 modeli): sst, anom, sst_d7, anom7, ruzgar3, ruzgar7, hava3, basinc3.
- B = A + ICOADS (ic_sst_anom, ic_air_anom, ic_wspd_anom, ic_slp_anom, ic_rhum_anom: önceki tamamlanmış ayın bölge ortalaması, 2001-2020 aynı ay iklimine göre anomali).
- C = A + girdap/altimetri (alt_sla7: hücrenin SLA 7 gün ort.; eke_kuzey_ege7, eke_karadeniz_bati7: kutu EKE 7 gün ort.). `alt_sla7` eksikse eğitim katlamasının ortalamasıyla doldurulur; başka eksik değer doldurulmaz (satır atılır, bütün kümelerde aynı satırlar).
- D = A + ICOADS + altimetri (16 girdi).
Yalnızca bu dört küme seçilebilir. Karşılaştırma için (seçilemez, JS'e aktarılmaz): eğitim-pozitif-oranı tabanı, yalnız rüzgâr, yalnız SST, yalnız yeni özellikler (ICOADS+altimetri), rastgele orman (300 ağaç, min_samples_leaf=5, D girdileri).

**Doğrulama (değişmedi).** Ay blokları (Oca-Şub, Nis, May, Haz, Tem) dışarıda bırakma, test tarihlerinin ±7 gün komşuluğu eğitimden atılır, C her katlamada iç içe seçilir, güven aralığı tarihe göre bootstrap (2000, tohum 12345). Ufuklar: aynı gün, +24, +48, +72 saat (özellikler h gün geriden).

**Seçim kuralı (aynı gün ufku, h=0, yalnızca log kaybı ile).**
1. Her aday küme için dışarıda-bırakma log kaybı LL hesaplanır.
2. A dışında en düşük LL'li küme S* olsun. S*, yalnızca LL_A − LL_S* ≥ 0,01 ise VE tarihe göre eşleşik bootstrap'ta (2000) LL_A − LL_S* farkının %90 aralığının alt sınırı > 0 ise seçilir. Aksi halde A korunur ("yeni veri kanıtlanmış iyileşme getirmedi").
3. Ufuk 1-3 için aynı küme kullanılır (ufuk başına ayrı seçim yok).
4. Seçim aynı CV üzerinde yapıldığı için raporlanan LL iyimserdir. Bu yüzden ek olarak iç içe (nested) tahmin verilir: her dış blokta, seçim yalnızca o bloğun dışındaki blok-çapraz doğrulama ile yapılır ve seçilen küme dış blokta sınanır. Başlık metrik bu iç içe sonuçtur; S*'ın kendi CV değeri "iyimser" etiketiyle ayrıca yazılır.
5. İyileşme iddiası yalnızca ΔAUC (S* veya iç içe − A) tarih-bootstrap %95 aralığı 0'ı dışlıyorsa VE ΔBrier beceri > 0 ise yapılır; aksi halde "gösterilemedi" denir.
6. Test kümesi üzerinde ayar yapılmaz: C ızgarası, ağaç sayısı, eşik, etiket eşiği, özellik tanımları bu bölümden sonra değiştirilmez. Etiket eşiği duyarlılığı (0,1, 0,25, 1,0 km²) yalnızca bilgi içindir, seçime girmez.

**Tur 1 sonuçlarıyla karşılaştırma.** Eski sayılar `data/model_metrikleri_v2.json` içindedir (aynı gün AUC 0,590 [0,480-0,705], Brier beceri +0,043).

## 10. Tur 2: elde edilenler, hâlâ engelli olanlar (erişim tarihi 2026-12-02)
Yeni açılan sunucular (psl.noaa.gov, downloads.psl.noaa.gov, www.ncei.noaa.gov, zenodo.org, calcofi.org, coastwatch.pfeg.noaa.gov) erişilebilirdi. Ham dosyalar `.../scratchpad/veri_ham2/` altına, her biri ayrı klasöre indirildi; SHA-256 değerleri `data/sha256_ham.json` ("tur2") ve `data/KAYNAKLAR.md` içinde.

| İstenen | Sonuç |
|---|---|
| ICOADS | ALINDI: PSL "ICOADS 1-degree Enhanced" (sst, air, wspd, slp, rhum; ortalama + gözlem sayısı; R3.0.0/3.0.2/3.0.3). AYLIK ve 1°. Marmara kutusunda yalnız 3 hücre; SST için ayda 6-77 gözlem, Nisan 2021'de hiç kayıt yok; Trabzon kutusunda hemen hiç gözlem yok. Ayrıntılı gemi gözlemi (NCEI IMMA) denenmedi: aylık gözlem sayıları zaten çok düşük. `scripts/10_icoads.py`. |
| Ocean Eddy | KISMEN. Zenodo'da 2021'i ve Karadeniz/Marmara'yı gridli alan olarak kapsayan açık lisanslı girdap atlası yok (GLED v1.0: 1993-2019; Faghmous vd.: 1993-2014; META3.2×WOD ve girdap-eşlenmiş T/S: yalnız profil noktaları; AVISO/CMEMS META giriş ister). Yerine NOAA CoastWatch ERDDAP `nesdisSSH1day` (SLA, 0,25° günlük, RADS) alındı; jeostrofik hız dosyada Karadeniz/Marmara'da boş olduğundan EKE, SLA gradyanından hesaplandı (atlas DEĞİL). Marmara'da SLA günlerin %20-45'inde var ve EKE hesaplanamıyor; bu yüzden Kuzey Ege (24,5-26,5°D, 39,5-40,5°K) ve Batı Karadeniz (28,5-31°D, 41-42°K) kutu EKE'si kullanıldı. `scripts/11_altimetri.py`. Ürün "EXPERIMENTAL" etiketli. |
| CalCOFI resmî | ALINDI: calcofi.org Bottle Database zip (895 371 şişe satırı, CC BY 4.0), tur 1'deki GitHub alt kümesinin yerine. ERDDAP kopyası oceanview.pfeg.noaa.gov'a yönlendiriyor (erişilemez). Sonuç değişmedi: Türk denizlerine aktarılamıyor (R² negatif), risk modeline girmez. |
| Marmara 2020-2022 kimya | BULUNAMADI. WOD 2020-2022 (OSD, CTD, APB, DRB, MRB, XBT; 2021 PFL, GLD; toplam 19 dosya, 9,0 GB) 777 900 profil tarandı: Marmara kutusunda 0 profil. Karadeniz (Trabzon) kutusunda 2021'de 30 Argo tipi PFL profili (yalnız T/S) var; `scripts/13_pfl_karadeniz.py`. Zenodo'da BRIDGE-BS CTD Eylül 2021 (GB Karadeniz, 27 cast, CC BY 4.0) indirildi ama Marmara değil ve etiket döneminin dışında; aynı seferin şişe kimyası (Zenodo 17043577) 2028-01-01'e kadar ambargolu. NCEI veri araması Marmara için sonuç vermedi. |
| Ek müsilaj etiketi | BULUNAMADI. Zenodo ve GitHub taraması (Cerebrum-Tech/musilaj, receptopalak/musilaj_ist vb. uygulama/GEE kodudur, etiket verisi değil). Yalnız metinsel olay bilgisi: Hadjal, Hu, Barnes 2025 (HAN 79): Ekim 2007/2008 olayları, Mart 2021 Çanakkale Boğazı birikimleri, tepe ~4 Mayıs 2021. Etiket yapılmadı (hücre düzeyi değil). Kendi eşik yöntemimizle üretilmiş etiket "gerçek etiket" sayılmayacağı için Sentinel-2'den yeni etiket üretilmedi. |
| Hâlâ engelli | doi.org, api.crossref.org, pangaea.de, data.mendeley.com, figshare.com, emodnet-chemistry.eu, data.marine.copernicus.eu, cds.climate.copernicus.eu, seadatanet.org, rda.ucar.edu, data.ioos.us, earth-search (Element84), erddap.emodnet-physics.eu, oceanview.pfeg.noaa.gov, kaggle.com (giriş gerektirir, kapsam dışı). Bir dakika sonra yeniden denendi, değişmedi. |

## 11. Tur 2 sonuçları (önceden kayıtlı kurala göre)
Etiketler ve satırlar aynı (297 hücre-gün, 59 pozitif, 19 tarih). Aynı gün ufku, ay-bloğu dışarıda bırakma, tarih-bootstrap %95:

| Küme | AUC [%95] | Brier beceri | Log kaybı |
|---|---|---|---|
| A (tur 1, 8 girdi) | 0,590 [0,480-0,705] | +0,043 | 0,5116 |
| B = A+ICOADS | 0,499 [0,385-0,650] | −0,039 | 0,5372 |
| C = A+altimetri | 0,548 [0,448-0,686] | +0,048 | 0,5034 |
| D = A+ICOADS+altimetri | 0,486 [0,361-0,639] | −0,445 | 0,7285 |
| Seçim süreci (iç içe) | 0,546 [0,445-0,683] | −0,005 | 0,532 |
| Rastgele orman (D, seçilemez) | 0,645 [0,594-0,708] | +0,043 [−0,12; 0,14] | 0,501 |
| Yalnız yeni girdiler | 0,388 [0,269-0,530] | −0,041 | 0,555 |

**Karar:** en iyi aday C, log kaybı farkı 0,0082 (< 0,01) ve eşleşik %90 aralık −0,014…+0,033 sıfırı kapsıyor → **A korundu**. C'nin ΔAUC'si −0,042 (%95: −0,093…+0,034), ΔBrier beceri +0,005 (−0,035…+0,074): iyileşme gösterilemedi. Ufuk 1-3'te de hiçbir küme şansın üstüne çıkmadı (nested AUC 0,53; 0,41; 0,38). Nihai model, tur 1 modeliyle katsayı düzeyinde aynıdır (fark 0,0); `data/model.json` sürüm 3 yalnızca meta alanlar ekler. JS = Python farkı 5e-13 (`node scripts/test_model.js`).
Yorum: ICOADS aylık olduğundan 19 tarihte yalnız 6 farklı değer alır (ay kimliği gibi davranır), blok-dışarıda-bırakmada görülmemiş aya aktarılamaz. Altimetri Marmara'yı çözmez; kutu EKE'leri komşu denizlerin durumudur. Bilgi amaçlı (seçime girmeyen, sonradan bakılan) gözlemler: yalnız-rüzgâr lojistik AUC 0,628 [0,532-0,730], Brier beceri +0,085 [0,041-0,124]; rastgele orman AUC 0,645. Bunlar ön tanımlı seçimin parçası olmadığı ve tek olaya dayandığı için model olarak benimsenmedi; bağımsız olay gelirse sınanabilir bir hipotezdir. Etiket eşiği duyarlılığı (A, AUC): 0,1 km² 0,54; 0,25 km² 0,47; 0,5 km² 0,59; 1 km² 0,40 (sonuç eşiğe çok duyarlı, yani kırılgan).

## 12. Tur 2 sınırlar ve doğrulanmayanlar
- Tek olay/tek yıl değişmedi; ek etiket yok. Doğrulanmadı: çokgenlerin gerçek müsilajla örtüşmesi, altimetri EKE'sinin Karadeniz'deki mutlak değerleri (0,25° SLA gradyanı gürültüye açık), ICOADS rüzgâr ortalamalarının kıyı rüzgârıyla uyumu (gemi gözlemleri, ayda birkaç örnek), CalCOFI ve Pratt/Musilaj lisansları (CalCOFI CC BY 4.0 doğrulandı; Pratt belirsiz).
- ICOADS ve altimetri kanalları sayfada gösterilir ama model çıktısını etkilemez.
- Sayfa yalnızca ekiplere haber verir; denize madde bırakmaz; önleme iddiası yoktur.
- Yeniden üretim: `scripts/10`…`14`, `05`, `06`, `egit_v3.py`, `08_replay.py`, `09_kaynak.py`; `HAM2` ortam değişkeni ham klasörü gösterir.

---

# TUR 3 (eksik veriyi başka kaynaklardan arama, yeni gerçek kanallar, yeniden eğitim)

## 13. Tur 3 önceden kayıt (pre-registration): sonuçlara bakmadan yazıldı
Bu bölüm, `scripts/egit_v4.py` yazılmadan/çalıştırılmadan ve yeni özelliklerle hiçbir model değerlendirilmeden önce ayrı bir commit olarak kaydedildi. Yeni özelliklerin yalnızca betimsel özetleri görüldü (eksik oranı ve dağılım; etiketle ilişkisi bakılmadı).

**Görev, etiket, satırlar (değişmedi).** Marmara 2021, 0,25° OISST hücresi × uydu gözlemli gün, etiket Sentinel-2 müsilaj alanı ≥ 0,5 km² (PrattSAVI/Musilaj). Bu turda ek etiket kaynağı bulunamadı (bölüm 14); yani 297 hücre-gün, 59 pozitif, 19 tarih, TEK olay. Bu yüzden "tüm olayı dışarıda bırakma" doğrulaması yapılamaz; doğrulama tur 1-2 ile aynı ay-bloğu dışarıda bırakmadır (Oca-Şub, Nis, May, Haz, Tem; test tarihlerinin ±7 gün komşuluğu eğitimden atılır; C iç içe seçilir; tarih-bootstrap 2000, tohum 12345).

**Yeni özellikler (tamamı gerçek, açık veri; tanımlar `scripts/21_ozellikler_tur3.py`).**
- `ccmp_w3`, `ccmp_w7`: RSS CCMP V3.1 L4 rüzgâr analizi (0,25°, 6 saatlik; CC BY 4.0) hücre rüzgâr hızının 3 ve 7 günlük ortalaması (t günü dâhil). Gözlem değil analiz ürünüdür. Eksik yok.
- `chl7`: Aqua MODIS 4 km günlük klorofil-a, hücre içi log10 ortalama, t-7…t-1 günlerinin ortalaması (en az 2 geçerli gün). t günü KASITLI dışarıda (aynı gün mücilaj yüzeyinin uydu klorofilini doğrudan etkilemesi karıştırıcıdır; yine de mücilaj günlerce kaldığı için ön günler de etkilenebilir; bu bir sınırlamadır). Etiketli satırların %17,8'inde boştur; yalnız bu özellik (ve `alt_sla7`) eğitim katlamasının ortalamasıyla doldurulur.
- `yag7`, `yag30`: NOAA PSL CPC günlük yağış (0,5°), Marmara havzası kutusu kara hücre ortalamasının t-8…t-2 (7 gün) ve t-31…t-2 (30 gün) toplamı. t-1 ve t kasıtlı dışarıda (CPC gün sınırı UTC 00-24 değildir; GSOD ile karşılaştırma: aynı gün r=0,65, bir gün kayık r=0,74). Nehir debisi DEĞİLDİR; yalnız vekil.
Bunlardan biri başka veriyle uyuşmadığı için çıkarıldı: CHIRPS 5 günlük yağış (CPC ile r = -0,05). Karıştırıcı etkiler dışında ek özellik denenmeyecektir.

**Aday kümeler (hepsi L2 lojistik regresyon, eğitim katlamasında standartlaştırılmış; C ızgarası tur 1-2 ile aynı).** Seçilebilir olanlar:
- A (tur 1-2 modeli): sst, anom, sst_d7, anom7, ruzgar3, ruzgar7, hava3, basinc3.
- W: A'da GSOD rüzgârı (ruzgar3, ruzgar7) CCMP rüzgârıyla (ccmp_w3, ccmp_w7) değiştirilmiş hâli (8 girdi).
- V: A + ccmp_w3 + ccmp_w7 (10 girdi).
- K: A + chl7 (9 girdi).
- Y: A + yag7 + yag30 (10 girdi).
- Z: A + ccmp_w3 + ccmp_w7 + chl7 + yag7 + yag30 (13 girdi).
Seçilemez, yalnız bilgi için (JS'e aktarılmaz): C₂ (tur 2'nin altimetri kümesi, A + alt_sla7 + eke_kuzey_ege7 + eke_karadeniz_bati7), E (A + tüm tur 2 + tur 3 özellikleri: 8+5+3+5 = 21 girdi), rastgele orman (300 ağaç, min_samples_leaf=5, E girdileri), yalnız GSOD rüzgârı, yalnız CCMP rüzgârı (ccmp_w3, ccmp_w7), yalnız yeni tur 3 girdileri (ccmp+chl7+yag), eğitim-pozitif-oranı tabanı.

**Seçim kuralı (aynı gün ufku h=0, yalnızca log kaybı, tek kural).**
1. Her seçilebilir küme için dışarıda-bırakma log kaybı LL hesaplanır.
2. A dışında en düşük LL'li küme S* olsun. S*, yalnızca LL_A − LL_S* ≥ 0,01 ise VE tarihe göre eşleşik bootstrap'ta (2000) LL_A − LL_S* farkının **%1'inci yüzdelik değeri** > 0 ise seçilir. (%1, 5 seçilebilir aday için Bonferroni düzeltmesidir: tek yanlı %5/5; tur 2'de %5'inci yüzdelik kullanılmıştı ve 3 aday vardı.) Aksi halde A korunur ve "yeni veri kanıtlanmış iyileşme getirmedi" denir.
3. Ufuk 1-3 için aynı küme kullanılır.
4. İç içe (nested) tahmin: her dış blokta seçim yalnızca o bloğun dışındaki veriyle (iç blok-çapraz doğrulama, 300 bootstrap, yine %1'inci yüzdelik) yapılır; başlık metrik bu iç içe sonuçtur. S*'ın kendi CV değeri "iyimser" etiketiyle ayrıca yazılır.
5. İyileşme iddiası yalnızca ΔAUC (S* veya iç içe − A) tarih-bootstrap %95 aralığı 0'ı dışlıyorsa VE ΔBrier beceri > 0 ise yapılır; aksi halde "gösterilemedi". "Şansın üstünde" iddiası için AUC %95 alt sınırı > 0,5 gerekir.
6. Test kümesi üzerinde ayar yok: C ızgarası, ağaç sayısı, eşikler, etiket eşiği (0,5 km²), özellik tanımları bu bölümden sonra değiştirilmez. Etiket eşiği duyarlılığı (0,1/0,25/0,5/1 km²) yalnızca bilgi içindir.
7. Bağımsız saha kontrolü (yalnız betimsel, seçime girmez): Karadurmuş & Sarı 2022 (Tablo 1, 4) Kapıdağ'daki dört istasyonda 22 Nisan 2021 çözünmüş oksijen doygunluğunu %24-45 bildirir; bu istasyonların düştüğü 0,25° hücrelerde o günkü Sentinel-2 etiketi ve modelin dışarıda-bırakma riski yan yana yazılacaktır.
8. Sonuç iyileşmezse mevcut model (A) korunur ve bu açıkça yazılır.

**Karşılaştırma.** Eski sayılar `data/model_metrikleri_v2.json` ve tur 2 (`docs/RAPOR.md` bölüm 11): aynı gün AUC 0,590 [0,480-0,705], Brier beceri +0,043.

## 14. Tur 3: elde edilenler ve hâlâ engelli olanlar (erişim 2026-12-02 / 03)
Yeni açılan sunucular (pangaea.de, doi.pangaea.de, zenodo.org, erddap.emodnet.eu, cdi.seadatanet.org, data.mendeley.com, doi.org, psl.noaa.gov, coastwatch.pfeg.noaa.gov) kullanıldı. Künye, SHA-256 ve lisanslar `data/KAYNAKLAR.md` bölüm 12-17.

| İstenen | Sonuç |
|---|---|
| 1. Marmara 2015-2023 kimya (pH, nitrat, fosfat, O₂, klorofil) | **Etiket dönemi için bulunamadı.** Bulunanlar (hepsi CC BY 4.0): Karadurmuş & Sarı 2022 Tablo 4 (22-25 Nisan 2021, Kapıdağ, 4 istasyon, O₂ 2,39-4,6 mg/L, %24-45); PANGAEA 991564 ASTRA (Marmara KD, Eylül 2025, 8 istasyon: pH, nitrat, fosfat, klorofil, Winkler O₂); Karadeniz: PHYCOB Eylül 2021 (PANGAEA 964633/963988), BRIDGE-BS Temmuz 2022-2024 (Zenodo 15100739). Hiçbiri Oca-Tem 2021'i fosfat/nitrat/pH ile kapsamaz; eğitime girmedi, sayfada bağlam tablosu olarak gösterilir. EMODnet Chemistry (ERDDAP) birleşik gözlem listeleri yalnız konum/zaman verir (değer yok): Marmara 2015-2023 nitrat/fosfat/klorofil 5 konum, oksijen 533 (2021: 287). SeaDataNet CDI SPARQL üstverisi Marmara'da 2015-2023 352 kayıt, 2021'de 74 (O₂ 62, nitrat 59, silikat 59, toplam P 59; hepsi EDMO 802) gösterir; **değerler indirilemedi**: kayıt sayfaları tarayıcı doğrulaması ister ve indirme SeaDataNet girişi gerektirir (kimlik bilgisi kullanılmadı, doğrulama aşılmadı). PANGAEA'da başka Marmara 2015-2023 kimya verisi yok. Mendeley Data aranamadı (arama arayüzü sonuç filtrelemedi), figshare API'sine erişilemedi. Yayıncı siteleri (TÜBİTAK dergileri, ScienceDirect, MDPI) engelli; ek dosyalar yalnız Zenodo/PANGAEA üzerinden. |
| 2. Ek müsilaj etiketi | **Bulunamadı.** Zenodo/PANGAEA/EMODnet'te hücre düzeyi veya tablo hâlinde etiket yok. Zenodo'daki makaleler (2008 olayı zooplankton, tek istasyon aylık; Önce & Yılmaz 2024 ağır metal; ICOPEC 2022) tarih/alan tablosu vermez. Tek bağımsız bulgu: Karadurmuş & Sarı 2022, 22 Nisan 2021 Kapıdağ'da kıyı toplu balık ölümü ve düşük oksijen; aynı hücrede (40,375K 27,625D) o günkü Sentinel-2 etiketi 0 km² (yanlış-negatif olasılığı; makale mücilaj alanı vermediği için kanıt değil). Kendi eşiğimizle etiket üretilmedi. Yani tek olay, 19 tarih, 59 pozitif; olay-bloklu doğrulama yapılamaz. |
| 3. 2021'i kapsayan girdap/akıntı | **Bulunamadı** (atlas yok). Altimetri (tur 2) kaldı. `miamicurrents` 0,2° (Marmara çözülmez), ERDDAP nesdis DINEOF ürünleri coastwatch.noaa.gov'a yönlenir (engelli), Zenodo 5607591 NEMO modeli 2008-09. |
| 4. Ek açıklayıcı veri | **Alındı:** RSS CCMP V3.1 uydu rüzgâr analizi (0,25°, 6 saatlik), Aqua MODIS günlük klorofil-a 4 km (ERDDAP), NOAA CPC günlük yağış 0,5°. **Bulunamadı:** nehir debisi/besin yükü (GRDR 1984-2018, Zenodo'daki Karadeniz nehir akıları model çıktısı), karışık tabaka derinliği, yüzey akıntısı. CHIRPS pentad (ERDDAP) CPC ile uyuşmadığı için (r=-0,05) çıkarıldı. |

## 15. Tur 3 sonuçları (bölüm 13'teki önceden kayıtlı kurala göre)
Satırlar aynı: 297 hücre-gün, 59 pozitif, 19 tarih. Aynı gün ufku, ay-bloğu dışarıda bırakma, tarih-bootstrap %95 (A ve C₂ tur 2 değerlerini aynen yeniden üretti):

| Küme | AUC [%95] | Brier beceri | Log kaybı |
|---|---|---|---|
| A (tur 1-2, 8 girdi) | 0,590 [0,480-0,705] | +0,043 | 0,5116 |
| W (CCMP rüzgâr, GSOD yerine) | 0,566 [0,457-0,713] | −0,075 | 0,5793 |
| V (A + CCMP) | 0,653 [0,558-0,776] | +0,028 | 0,5414 |
| K (A + klorofil) | 0,598 [0,483-0,713] | +0,046 | 0,5108 |
| Y (A + yağış) | 0,621 [0,515-0,744] | +0,042 | 0,5105 |
| Z (A + CCMP + klorofil + yağış) | 0,650 [0,551-0,767] | +0,095 | 0,5035 |
| Bilgi C₂ (altimetri) / E (hepsi, 21) | 0,548 / 0,534 | +0,048 / −0,030 | 0,5034 / 0,5302 |
| Seçim süreci (iç içe) | 0,620 [0,511-0,726] | +0,069 | 0,535 |
| Yalnız GSOD / yalnız CCMP rüzgâr (bilgi) | 0,628 / 0,658 | +0,085 / +0,056 | |
| Rastgele orman (E, bilgi) | 0,675 [0,594-0,759] | +0,082 | |

**Karar (h=0 kuralı): A korundu.** En iyi aday Z: ΔLL = 0,0082 (< 0,01); eşleşik bootstrap %1'inci yüzdelik −0,093 (< 0). Z'nin kendi ΔAUC'si +0,059 [+0,007; +0,132], ΔBrier beceri +0,052 [+0,011; +0,118] (iyimser; seçim kuralı geçilmediği için iyileşme iddiası yapılmaz). İç içe süreç − A: ΔAUC +0,030 [−0,013; +0,079], ΔBrier beceri +0,026 [−0,009; +0,084]: sıfırı kapsıyor → aynı gün için **iyileşme gösterilemedi**. Dağıtılan model tur 1-2 ile katsayı düzeyinde aynıdır (fark 0,0); `data/model.json` sürüm 4 yalnız meta alanları günceller. JS = Python farkı 5e-13 (`node scripts/test_model.js`).

Ufuklar (A, dağıtılan): aynı gün 0,590; +24 sa 0,575; +48 sa 0,462; +72 sa 0,432 (tur 2 ile aynı). **Keşifsel (ön kayıtta h=0'a bağlı olduğu için dağıtılmadı, düzeltilmemiş çoklu karşılaştırma, tek olay):** +24 sa ufkunda iç içe süreç AUC 0,648 [0,544-0,774], Brier beceri +0,087; A'dan ΔAUC +0,073 [+0,016; +0,129], ΔBrier beceri +0,054 [+0,013; +0,120]; bu, bölüm 13 madde 5'in sayısal ölçütünü karşılar ama aynı gün sonucu ve ufuklar arası tutarsız seçimler (h=2'de Y, h=3'te Z) nedeniyle kanıt sayılmaz; bağımsız bir olayla sınanacak hipotezdir. +48/+72 sa'te hiçbir küme şansın üstüne çıkmadı (iç içe AUC 0,47; 0,42). Etiket eşiği duyarlılığı (A, AUC): 0,1 km² 0,54; 0,25 km² 0,47; 0,5 km² 0,59; 1 km² 0,40 (kırılgan).

## 16. Tur 3 sınırlar ve doğrulanmayanlar
- Tek olay/tek yıl/tek deniz değişmedi; eğitim yılı sayısı artmadı (etiketsiz yıllar etiket vermez). Marmara kimyası eğitime girmedi.
- CCMP analiz ürünüdür (ERA5 arka planlı), MODIS klorofili %7,2 geçerli piksel ve mücilaj tarafından etkilenebilir (karıştırıcı; t-1…t-7 kullanıldı ama mücilaj günlerce kalır), CPC nehir debisi değildir ve gün sınırı UTC 00-24 değildir.
- Doğrulanmadı: Sentinel-2 etiketlerinin gerçek mücilaja örtüşmesi (22 Nisan 2021 yanlış-negatif işareti), CCMP'nin kıyı rüzgârıyla uyumu, CPC'nin havza ölçeğinde doğruluğu, SeaDataNet CDI kayıtlarının içeriği ve lisansı (indirilemedi).
- Hiçbir kimlik bilgisi kullanılmadı; bot doğrulaması aşılmadı. Sayfa yalnızca ekiplere haber verir; denize madde bırakmaz; önleme iddiası yoktur.
- Yeniden üretim: `scripts/15_indir_tur3.sh`, `16`…`22`, `21_ozellikler_tur3.py`, `egit_v4.py`, `08_replay.py`, `09_kaynak.py`; `HAM3` ham klasörü gösterir (EMODnet/CDI betikleri doğrudan ağdan okur).

---

# TUR 4 (derin veri taraması, ikinci olay, olaylar arası aktarım)

## 17. Tur 4 önceden kayıt (pre-registration): sonuçlara bakmadan yazıldı
Bu bölüm, `scripts/egit_v5.py` yazılmadan/çalıştırılmadan ve yeni özelliklerle hiçbir model değerlendirilmeden önce ayrı bir commit olarak kaydedildi. Yeni özelliklerin yalnızca betimsel özetleri (eksik oranı, değer aralığı, başka verilerle uyum) görüldü; etiketle ilişkileri bakılmadı. Görülen betimsel kontroller (etiketsiz): Marmara'da ERA5 rüzgârı CCMP ile r=0,93, GSOD kıyı rüzgârıyla r=0,60; ERA5 hava sıcaklığı/basıncı GSOD ile r=0,985/0,995; MODIS R2022SQ klorofil, tur 3'ün R2018 klorofiliyle r=0,84; tur 3'ün CPC yağışı aynen yeniden üretildi (r=1,00). Etiketli satırlarda eksik oranı: Marmara nFLH 0,38, MUR 0,32, MODIS klorofil/POC/Kd490 ~0,09-0,10, OC-CCI 0,003; Adriyatik'te OISST 0,081 (3 kıyı hücresi OISST kara maskesinde; 17 satır), MUR 0,13, nFLH 0,14, MODIS ~0,07, ERA5/POWER/CPC 0.

**Etiketler.** (1) Marmara 2021: tur 1-3 ile aynı (297 hücre-gün, 59 pozitif, 19 tarih; Sentinel-2 alanı ≥ 0,5 km²; PrattSAVI/Musilaj). (2) YENİ, AYRI olay Kuzey Adriyatik Haziran-Temmuz 2024 (`scripts/23_adriyatik_etiket.py`): germanasergi/mucilage-detection (commit cf07976) depo yazarının Sentinel-2 yamalarını (256x256 piksel, T32TQQ ve T32TQR, 16 tarih) tek tek gözle etiketlemesi (`src/notebooks/labeling.ipynb`; temiz su=0, müsilaj=1; bulut/aykırı/tortu/alg atılır). İki depo dosyası (`patches_final.csv`, `patches_valid.csv`) 14 yamada çelişir; çelişen yamalar atıldı, 1 425 yama kullanıldı (220 müsilaj). Yama merkezi → UTM 32N → enlem/boylam → 0,25° OISST hücresi (Sentinel-2 döşeme sol-üst köşesi varsayımı: ±5 km hata 0,25° hücre için ihmal edildi). Hücre-gün etiketi: o gün hücredeki yamalardan en az biri müsilaj ise 1, yalnız temiz su varsa 0. 211 hücre-gün, 89 pozitif, 20 hücre, 16 tarih; OISST'nin kara maskelediği 3 hücrede 17 satır olduğundan modelde 194 satır kalır. **Bu iki etiket aynı tanımı paylaşmaz** (Marmara: ≥0,5 km² alan, otomatik sınıflandırma; Adriyatik: ≥1 yamada gözle müsilaj, hücre başına ortalama 6,8 yama; yama sayısı etiketi etkiler). Olay gerçekliği bağımsız bir kaynakla doğrulanır: Totti & Ubaldi 2024, Harmful Algae News 77, doi:10.5281/zenodo.14363935 (CC BY 4.0, s. 9-10): "Haziran 2024'te Rovinj yakınında başladı, Trieste körfezi, Venedik lagünü, Emilia-Romagna ve Marche kıyılarından Apulia'ya yayıldı, yaklaşık üç ay sürdü". Etiket kalitesi (tek gözlemci, doğruluk raporu yok, lisans belirtilmemiş) doğrulanmadı.

**Özellik aileleri** (tümü yalnız t günü ve öncesini kullanır; tanımlar `scripts/25_ozellikler_tur4.py`):
- O (OISST, her iki olay): sst, anom, sst_d7, anom7. G (GSOD kıyı istasyonu, yalnız Marmara): ruzgar3, ruzgar7, hava3, basinc3. **A = O + G** (tur 1-3 modeli).
- EW (Open-Meteo ERA5 rüzgâr): era_w3, era_w7, era_calm7 (son 7 günde günlük ortalama rüzgârı < 3 m/s olan gün oranı). ET: era_t3, era_msl3. ER: era_rad7 (7 gün ort. kısa dalga ışınım).
- AE (NASA POWER aerosol): pw_aod3 (AOD_55, 3 gün). PR (CPC yağış): yag7, yag30 (tur 3 ile aynı tanım; Adriyatik için kutu 43,8-46,5 K, 7,0-13,5 D).
- MU (MUR SST 0,01°): mur_grad3, mur_std3 (hücre içi SST gradyan büyüklüğü ve standart sapması, 3 gün).
- CH (MODIS R2022SQ klorofil): chl7n. OP (MODIS R2022SQ diğer): poc7n, kd7n, nflh7n. CC (ESA OC-CCI v6 birleşik sensör): cci_chl7, cci_adg7, cci_bbp7. (Hepsi t-7…t-1 ortalaması, en az 2 geçerli gün.)
Eğitim ortalamasıyla doldurulabilen (eksik olabilen) özellikler yalnızca CH, OP, CC ve MU aileleridir; diğerlerinde eksik satır atılır.
Tur 3'te sayfaya konan CCMP, ICOADS, altimetri kanalları ortak (iki olaylı) kümelere GİRMEZ (Adriyatik 2024 için yoktur / tarih uyumsuz).

**Deney 1 (E1): Marmara içi, dağıtılan model kararı.** Doğrulama tur 1-3 ile aynı: ay bloğu dışarıda bırakma (Oca-Şub, Nis, May, Haz, Tem), ±7 gün arındırma, C iç içe seçilir (ızgara 0,01-3), tarih-bootstrap 2000 (tohum 12345), aynı 297 satır. Seçilebilir kümeler: A; X1 = A'da GSOD'un ruzgar3, ruzgar7, hava3, basinc3 sütunlarının ERA5 karşılığıyla (era_w3, era_w7, era_t3, era_msl3) değişimi; X2 = A + era_calm7 + era_rad7; X3 = A + pw_aod3; X4 = A + MU; X5 = A + CH + OP; X6 = A + CC; X7 = A + era_calm7 + era_rad7 + pw_aod3 + MU + CH + OP + CC + yag7 + yag30 (22 girdi). **Tek seçim kuralı (aynı gün, h=0, yalnız log kaybı):** A dışındaki en düşük dışarıda-bırakma log kaybı LL'li küme S* olsun; yalnızca LL_A − LL_S* ≥ 0,01 VE eşleşik tarih-bootstrap'ta (2000) LL_A − LL_S* farkının **%0,7'nci yüzdelik değeri** > 0 ise (7 aday için Bonferroni: %5/7) S* seçilir; aksi halde A korunur. İç içe (nested) tahmin tur 3 ile aynı (iç 300 bootstrap, aynı %0,7). İyileşme iddiası için ΔAUC (S* veya iç içe − A) %95 aralığı 0'ı dışlamalı VE ΔBrier beceri > 0 olmalı; aksi halde "gösterilemedi". Seçilen küme sayfaya gömülü yeniden oynatma verisinde bulunmayan özellik içeriyorsa, yeni özellikler `replay.json`'a eklenir; A korunursa hiçbir şey değişmez.

**Deney 2 (E2): olaylar arası aktarım (Marmara 2021 ↔ Adriyatik 2024).** Ortak kümeler (her ikisi de tüm olaylarda tanımlı özellikler): S0 = O; S1 = O + EW + ET (9); S2 = S1 + ER; S3 = S1 + PR; S4 = S1 + AE; S5 = S1 + MU; S6 = S1 + CH + OP; S7 = S1 + CC; S8 = S1 + ER + PR + AE + MU + CH + OP + CC (22). Bir olayın tüm etiketli satırlarında eğitilir (C, o olay içinde ay/tarih bloklu iç içe çapraz doğrulamayla seçilir), diğer olayın tüm satırlarında sınanır; iki yön. Ana ölçüt AUC (taban oranlar olaylar arasında çok farklıdır: Marmara %20, Adriyatik %46; Brier beceri yalnız bilgi için, eğitim olayının taban oranına göre). Güven aralığı: sınanan olayda tarihe göre bootstrap (2000); 9 küme için Bonferroni: **%99 aralık** (0,5 ve 99,5'inci yüzdelik). **Aktarılabilirlik iddiası:** aynı küme için iki yönde de %99 aralığın alt sınırı > 0,5 ise. Aksi halde "aktarılabilirlik gösterilemedi". Tahmin kural tabanı: kalıcılık (aynı hücrede ≤21 gün önceki son gözlenmiş etiket) ve eğitim taban oranı.

**Deney 3 (E3): iki olaylı havuzlu eğitim.** Bloklar: Marmara 5 ay bloğu; Adriyatik 4 ardışık tarih bloğu (1-16 Haz; 18-28 Haz; 6-18 Tem; 21-31 Tem). Her blok sırayla dışarıda bırakılır; eğitim = kalan bütün bloklar (iki olay birlikte; aynı olay içinde test tarihlerinin ±7 gün komşuluğu atılır); C iç içe seçilir. İki varyant: havuz (olay göstergesiz) ve havuz+olay göstergesi (0/1 sütun). Yalnızca S1 ve S8 kümeleri. Karşılaştırma: aynı küme, yalnız o olayın bloklarıyla (tek olaylı) eğitilmiş model; aynı bloklarda eşleşik ΔAUC ve ΔBrier beceri. **İyileşme iddiası:** Marmara satırlarında ΔAUC'nin %97,5 tarih-bootstrap aralığı (2 küme için Bonferroni) 0'ı dışlar VE ΔBSS > 0 ise. Adriyatik satırları ikincil, aynı kural.

**Ablasyon (aile düzeyinde, ortak S8 kümesi üzerinde).** 10 aile (O, EW, ET, ER, AE, PR, MU, CH, OP, CC): her aile için (a) yalnız o aile, (b) S8'den o aileyi çıkarma; E1 (Marmara blokları ve Adriyatik blokları ayrı ayrı), E2 (iki yön) ve E3 (havuz) için AUC ve ΔAUC (S8'e göre) tarih-bootstrap %95 aralığıyla. Ayrıca özellik başına tek değişkenli AUC (yön, iki olayda) ve işaret uyumu tablosu. Bilgi amaçlı: rastgele orman (300 ağaç, min_samples_leaf=5) S8 girdileriyle E1/E2/E3. Aday seçimi bu tablolardan yapılmaz.

**Genel kurallar.** Test kümesi üzerinde ayar yok: C ızgarası, ağaç sayısı, eşikler, etiket tanımları, özellik tanımları bu bölümden sonra değiştirilmez. Yalnızca bilgi için (seçime girmeyen) duyarlılık analizleri: Adriyatik etiketi için "en az 3 yamalı hücre-gün" ve "yamaların ≥%25'i müsilaj" tanımları; Marmara eşiği 0,1/0,25/0,5/1 km². E1'de hiçbir aday kuralı geçmezse mevcut model (A) korunur ve bu açıkça yazılır; E2/E3 iddiaları yalnızca yukarıdaki sayısal ölçütleri geçerse yapılır.

## 18. Tur 4: derin veri taraması, ne bulundu, ne engelli (erişim 2026-12-03)
Tarama Zenodo (REST), PANGAEA (arama ve jsonld üstverisi), Dryad, Harvard Dataverse, Mendeley (public-api), GitHub (raw.githubusercontent.com; API'nin depo uç noktaları bu oturumda kapalı), OBIS, GBIF, NOAA ERDDAP sunucuları (coastwatch.pfeg, erddap.emodnet), Open-Meteo, NASA POWER ve WebSearch ile yapıldı. **Katalog (`data/VERI_KATALOGU.md`, `data/veri_katalogu.json`): 72 kaynak grubu; her biri gerçekten açıldı ya da indirilmesi denendi; lisans, kapsam, değişken, çözünürlük, indirme sonucu, karar (KULLANILDI 17, BAĞLAM 7, ELENDİ 39, ERİŞİLEMEDİ 9) ve neden yazılı.** Zenodo/PANGAEA için lisans ve kapsam açık API anlık görüntüsünden alındı (`data/veri_katalogu_ustveri.json`).

| İstenen | Sonuç |
|---|---|
| 1. Ek müsilaj etiketi / olay tablosu | **BULUNDU (kısmen).** Kuzey Adriyatik Haziran-Temmuz 2024: GitHub `germanasergi/mucilage-detection`, depo yazarının 2 Sentinel-2 döşemesinde (T32TQQ, T32TQR; 12,3-12,95°D, 44,1-45,6°K) 16 tarihte 256x256 yamayı gözle etiketlemesi (1 425 yama, 220 müsilaj). Olayın varlığı Totti & Ubaldi 2024 (HAN 77, CC BY 4.0) ile bağımsız doğrulanır. 211 hücre-gün (89 pozitif), OISST maskesi sonrası 194 satır (86 pozitif). Lisans yok, tek gözlemci, doğruluk raporu yok; yalnızca ayrı deneyde. **Bulunamadı:** Marmara 2007/2008/2022-2025 hücre düzeyi etiketi, Ege/Karadeniz 2021 etiketi, Adriyatik 1988-2012 olayları için tarihli/yerli tablo (yalnızca yıl listesi var; Zenodo, PANGAEA, Dryad, Dataverse, OSF, figshare'de etiket tablosu yok). Mendeley'de 2021 olayının mikrobiyal topluluk verisi (222g3wvcb2) var ama dosyalar S3 yönlendirmesinde engelli ve etiket değil. Küresel bloom Rrs veri seti (Zenodo 22897105, 143 olay) Türkiye/İtalya/Hırvatistan/Yunanistan'dan olay içermiyor. |
| 1b. Pratt etiketlerinin bağımsız kontrolü | **YAPILDI.** Abacı vd. SPIE 2022 el maskeleri (8 döşeme-tarih, 9-19 Mayıs 2021) döşeme ızgarasına konumlandırıldı (su maskeleriyle coğrafya doğrulandı). Ortak 3 tarihte 17 hücre-günde Spearman rho 0,86; ama 0,5 km² eşiğinde ikili uyum %53; el maskesi 15, Pratt 7 pozitif; toplam alan 79 km² (el) / 26 km² (Pratt). Pratt müsilajı eksik saptıyor: negatif etiketlerin bir kısmı yanlış-negatif. |
| 2. In-situ kimya (Marmara 2021 pH, nitrat, fosfat, O₂, klorofil) | **Yine bulunamadı.** PANGAEA, Zenodo, Dryad, Dataverse'te Oca-Tem 2021 Marmara kimyası yok. Bulunanlar (bağlam): Nisan 2021 Kapıdağ oksijeni; ASTRA 2025; PHYCOB Eylül 2021 (Karadeniz); BRIDGE-BS 2022-2024; Marmara fitoplankton Nisan/Ekim 2008 (PANGAEA 849264/849278, CC BY 3.0, 2008 olayı dönemi); Kuzey Adriyatik 2011-2017 biyojeokimya (PANGAEA 846015, 916129, 846034). GLODAP (NCEI) 503 döndü. SeaDataNet CDI değerleri giriş ister (kullanılmadı). |
| 3. Atmosfer / okyanus girdileri | **ALINDI:** Open-Meteo ERA5 (saatlik rüzgâr, sıcaklık, basınç, ışınım, yağış, bulut), NASA POWER (AOD_55 aerosol, ışınım vb.), MUR SST 0,01°, Aqua MODIS R2022SQ (klorofil, POC, Kd490, nFLH), ESA OC-CCI v6 (klorofil, CDOM+detritus soğurma, partikül geri saçılım), CPC 2024, OISST Adriyatik 2024. **Engelli/elendi:** SMOS tuzluluğu, VIIRS klorofil, DINEOF boşluksuz ürünler, ACSPO SST (ERDDAP coastwatch.noaa.gov'a yönleniyor, host kapalı); Open-Meteo Marine (Marmara 2021 değerleri boş); Open-Meteo Flood (GloFAS) ve Air Quality API (host kapalı); ASCAT (2022'de bitiyor). |
| 4. Nehir, besin yükü, nüfus/atıksu, arazi örtüsü | **Bulunamadı / erişilemedi.** GRDR (1984-2018), DOORS nehir akıları (model, 2015'te biter) 2021/2024'ü kapsamaz; GHSL, WorldPop, SEDAC, EEA/Corine, Copernicus Land, GEBCO hostları bağlantı kurulamadı. ETOPO180 (ERDDAP) erişilebilir ama statiktir. |
| 5. Girdili kaynaklar | Copernicus Marine/CDS/Earthdata/CDSE/GEE/Kaggle: kural gereği kullanılmadı; çoğuna bağlantı da kurulamadı. oceancolor.gsfc.nasa.gov bu istemciye 444 döndürdü; tarayıcı kimliği taklit edilmedi. |

## 19. Tur 4 sonuçları (bölüm 17'deki önceden kayıtlı kurallara göre; `scripts/egit_v5.py`, `data/model_metrikleri_v5.json`)
**Düzeltme (önceden kayıt metninde):** Adriyatik taban oranı "%46" yazılmıştı; doğrusu 86/194 = %44 (OISST'siz 17 satır atılmadan 89/211 = %42). Marmara %20. Karar kuralları etkilenmedi.
Satırlar: Marmara 297 (59 pozitif, 19 tarih; tur 3 ile aynı), Adriyatik 194 (86 pozitif, 16 tarih, 17 hücre). Etiketler farklı tanımlıdır; sonuçlar Marmara değeri olarak okunmamalıdır.

**E1: Marmara içi seçim (aynı gün, ay-bloğu dışarıda bırakma; A, tur 3 sonuçlarını aynen yeniden üretti).**

| Küme | AUC [%95] | Brier beceri [%95] | Log kaybı |
|---|---|---|---|
| A (tur 1-3, 8 girdi) | 0,59 [0,48; 0,71] | 0,043 [-0,09; 0,12] | 0,5116 |
| X1 (A, GSOD yerine ERA5, 8) | 0,54 [0,43; 0,68] | -0,127 [-0,41; 0,04] | 0,5961 |
| X2 (A + ERA5 sakin gün + ışınım, 10) | 0,59 [0,47; 0,72] | -0,042 [-0,31; 0,09] | 0,5439 |
| X3 (A + POWER aerosol, 9) | 0,59 [0,48; 0,71] | 0,039 [-0,11; 0,12] | 0,5116 |
| X4 (A + MUR, 10) | 0,58 [0,48; 0,70] | 0,042 [-0,08; 0,12] | 0,5079 |
| X5 (A + MODIS klorofil/POC/Kd490/nFLH, 12) | 0,62 [0,48; 0,73] | 0,049 [-0,14; 0,16] | 0,5074 |
| X6 (A + OC-CCI, 11) | 0,58 [0,46; 0,71] | -0,006 [-0,18; 0,09] | 0,5231 |
| X7 (A + tüm yeni girdiler, 22) | 0,63 [0,52; 0,74] | 0,006 [-0,19; 0,11] | 0,5258 |
| Seçim süreci (iç içe) | 0,63 [0,52; 0,74] | -0,002 [-0,21; 0,12] | — |

**Karar: A korundu.** En iyi aday X5: LL_A − LL_X5 = 0,0043 (< 0,01); eşleşik bootstrap %0,7'nci yüzdelik -0,027 (< 0). X5'in kendi ΔAUC'si 0,029 [-0,08; 0,10], ΔBrier beceri 0,006 [-0,07; 0,06] (sıfırı kapsıyor, iyimser). İç içe süreç − A: ΔAUC 0,036 [-0,02; 0,09], ΔBrier beceri -0,044 [-0,15; 0,02]: ΔAUC aralığı sıfırı kapsıyor ve ΔBSS negatif, yani **aynı gün için iyileşme gösterilemedi**. En yüksek tek AUC X7'de (0,63 [0,52-0,74]) ama kendi kural ölçütünü (log kaybı) geçmedi. `data/model.json` DEĞİŞMEDİ (sürüm 4, katsayılar aynı); `node scripts/test_model.js`: JS = Python farkı 5e-13.

**Taban çizgileri.** Eğitim taban oranı (Brier beceri referansı) ve kalıcılık (aynı hücrede ≤21 gün önceki son gözlenmiş etiket, etiket geçmişini kullanır): **Marmara kalıcılık AUC 0,70 [0,64; 0,76] (n=228, doğruluk %79), model A 0,59'dan yüksektir**; Adriyatik kalıcılık AUC 0,59 [0,50; 0,68] (n=177). Yani yalnızca çevre verisiyle çalışan model, "orası geçen hafta müsilajlıydı" bilgisinden daha zayıftır (kalıcılık bir uydu saptama geçmişi gerektirir; çevre modelinde yoktur).

**E2: olaylar arası aktarım (AUC; %99 aralık; Bonferroni 9 küme).** Bir olayda eğitilir, diğerinde sınanır:

| Küme | Marmara→Adriyatik | Adriyatik→Marmara | Marmara içi | Adriyatik içi |
|---|---|---|---|---|
| S0 yalnız OISST (4) | 0,48 [0,25; 0,69] | 0,50 [0,27; 0,70] | 0,42 | 0,31 |
| S1 OISST+ERA5 rüzgâr/sıcaklık/basınç (9) | 0,50 [0,30; 0,65] | 0,43 [0,22; 0,63] | 0,53 | 0,35 |
| S2 S1+ışınım (10) | 0,49 [0,29; 0,65] | 0,41 [0,21; 0,63] | 0,55 | 0,32 |
| S3 S1+CPC yağış (11) | 0,59 [0,46; 0,71] | 0,58 [0,36; 0,70] | 0,56 | 0,40 |
| S4 S1+POWER aerosol (10) | 0,50 [0,30; 0,65] | 0,42 [0,22; 0,64] | 0,55 | 0,36 |
| S5 S1+MUR (11) | 0,51 [0,36; 0,65] | 0,44 [0,24; 0,63] | 0,59 | 0,35 |
| S6 S1+MODIS klorofil/POC/Kd490/nFLH (13) | 0,50 [0,33; 0,66] | 0,44 [0,24; 0,64] | 0,51 | 0,33 |
| S7 S1+OC-CCI (12) | 0,49 [0,29; 0,66] | 0,42 [0,22; 0,62] | 0,55 | 0,34 |
| S8 hepsi (22) | 0,59 [0,47; 0,71] | 0,48 [0,29; 0,68] | 0,58 | 0,35 |

**Karar: hiçbir küme "aktarılabilir" ölçütünü (iki yönde de %99 alt sınır > 0,5) geçmedi; olaylar arası aktarılabilirlik gösterilemedi.** En yakın olanlar ablasyon kümeleri (seçilemez, sonradan bakıldı): yalnız CPC yağış (Marmara→Adriyatik 0,72 [0,50; 0,88], Adriyatik→Marmara 0,67 [0,45; 0,82]), yalnız ERA5 rüzgâr (0,58 [0,46; 0,71] ve 0,72 [0,57; 0,86]), OISST'siz S8 (0,64 [0,52; 0,76] ve 0,59 [0,43; 0,77]); hiçbirinde iki yön birden eşiği geçmiyor. Rastgele orman (S8, bilgi): Marmara içi 0,62 [0,53; 0,69], Adriyatik içi 0,33, Marmara→Adriyatik 0,44, Adriyatik→Marmara 0,44.
Adriyatik içi blok doğrulamada AUC hemen her kümede 0,5'in altında (S8: 0,35 [0,20; 0,53]). Bu bir gözlemdir; olası neden 16 tarihte güçlü mevsimsel eğilim ve tarihler arası otokorelasyondur (post-hoc tanılama: Adriyatik'te "yalnız tarih" AUC 0,63; SST/hava sıcaklığı tarihle ρ=+0,6…+0,75, 30 günlük yağış ρ=−0,97; `data/zaman_kontrol_v5.json`, `scripts/egit_v5_zaman_kontrol.py`), ama bu sınanmadı.

**E3: iki olaylı havuz.** Marmara blokları için havuz − yalnız-Marmara ΔAUC (%97,5 aralık): S1 -0,032 [-0,17; 0,11] (ΔBSS 0,161), S8 0,042 [-0,10; 0,16] (ΔBSS 0,049); olay göstergeli varyant S1 0,004 [-0,15; 0,14], S8 0,058 [-0,19; 0,25]. Aralıkların hepsi sıfırı kapsıyor: **ikinci olayla havuzlu eğitimin iyileştirdiği gösterilemedi.** (Adriyatik blokları ikincil: S1 0,194 [-0,02; 0,40], S8 0,225 [0,03; 0,40].)

**Ablasyon: hangi veri işe yarıyor?** S8'den aile çıkarınca eşleşik ΔAUC (%95 tarih-bootstrap; negatif = aile işe yarıyor; ayrıntı sayfada ve `model_metrikleri_v5.json`):
- **Rüzgâr (ERA5 EW):** çıkarınca Marmara içi -0,11 [-0,21; -0,00], Adriyatik→Marmara -0,03 [-0,06; -0,00]. Tek değişkenli AUC (iki olay): ERA5 3 günlük rüzgâr Marmara 0,27 [0,17; 0,38], Adriyatik 0,41 [0,31; 0,51]; GSOD ruzgar3 0,26 [0,20; 0,34] (Marmara); sakin gün oranı 0,66 / 0,54. Az rüzgâr, çok müsilaj: iki olayda aynı yön, Marmara'da güçlü, Adriyatik'te zayıf (aralık 0,5'in hemen altında kalıyor).
- **CPC yağış (PR):** çıkarınca Marmara→Adriyatik -0,07 [-0,14; -0,01], Adriyatik→Marmara -0,09 [-0,17; -0,01]: iki yönde de aktarımı düşüren tek aile; ama 30 günlük yağış Adriyatik'te tarihle ρ=−0,97 (mevsimsel kuruma), yani büyük olasılıkla bir zaman vekilidir (sınanmadı).
- **OISST (O):** çıkarınca Adriyatik→Marmara 0,11 [0,03; 0,23]: SST aktarımı **kötüleştiriyor** (yalnız-SST AUC Marmara içi 0,42, Adriyatik içi 0,31).
- **MUR (MU):** çıkarınca Marmara içi -0,04 [-0,08; -0,01] (küçük, tek ortam); diğer ortamlarda katkı yok.
- **Katkı yok (aralıklar sıfırı kapsıyor ya da ΔAUC ≈ 0):** ERA5 sıcaklık/basınç (ET), ERA5 ışınım (ER), POWER aerosol (AE), MODIS klorofil (CH), MODIS POC/Kd490/nFLH (OP), ESA OC-CCI (CC).
Bu ablasyon önceden kayıtlı seçimin parçası değildir, 10 aile × 6 ortam = 60 karşılaştırmadır (düzeltilmemiş çoklu karşılaştırma): **hipotez üretir, kanıt değildir.**

**Adriyatik etiket tanımı duyarlılığı (bilgi).** "≥3 yamalı hücre-gün" (n=165, 81 pozitif): S1 Marmara→Adriyatik 0,47, Adriyatik→Marmara 0,41; S8 0,56 / 0,45. "Yamaların ≥%25'i müsilaj" (194 satır, 51 pozitif): S1 0,49 / 0,42; S8 0,61 / 0,51. Sonuç etiket tanımına göre değişiyor; aktarılabilirlik hiçbirinde görülmüyor. Marmara 0,5 km² eşiği duyarlılığı tur 3'te yapıldı (A: 0,1→0,54; 0,25→0,47; 0,5→0,59; 1,0→0,40); A değişmediğinden yeniden hesaplanmadı.

**Etiket kontrolü (bilgi, eğitime girmedi).** Abacı vd. (SPIE 2022) el maskeleri (T35TPE/TPF, 9, 12, 14, 17, 19 Mayıs 2021) döşeme ızgarasına konumlandırıldı; su maskeleri Marmara kıyı geometrisine oturuyor (TPE: 40,37-40,64°K, 28,18-29,11°D; TPF: 40,56-41,54°K, 28,19-29,50°D). Pratt ile ortak 3 tarihte 17 hücre-gün: Spearman ρ=0,86 (p<0,001); 0,5 km² eşiğinde ikili uyum %53 (el maskesi 15, Pratt 7 pozitif; Pratt pozitiflerinin hepsi el maskesinde de pozitif); toplam alan 79 km² (el) ve 26 km² (Pratt). Pratt çokgenleri müsilajın yaklaşık üçte birini yakalıyor; negatif etiketlerin bir kısmı yanlış-negatif. (El maskesindeki 0 "etiketsiz"dir; ayrıca 9 ve 12 Mayıs Pratt'ta yoktur: 11 hücre-gün, 6 el-pozitif; `data/etiket_capraz_kontrol.json`.) Adriyatik yamalarının konumlandırılması (T32TQQ/TQR sol-üst köşeleri) için akıl yürütme: yama merkezlerinin en batı boylamı kıyı şeridini enlem boyunca izliyor (44,2°K'de 12,38°D, 44,4°K'de 12,32°D, 45,2°K'de 12,33°D); bu bir makul-lük kontrolüdür, kanıt değildir.

**Sonuç (tur 4).** (1) Dağıtılan model değişmedi (A; aynı gün AUC 0,59 [0,48-0,71], Brier beceri +0,043; 48/72 saatte şans düzeyinde). (2) Yedi yeni aday küme önceden kayıtlı kuralı geçmedi. (3) İkinci olayla bile olaylar arası aktarılabilirlik ve havuzlu eğitimin üstünlüğü gösterilemedi. (4) Marmara'da kalıcılık tabanı modelden iyidir. (5) Çevre verileri arasında yalnızca rüzgâr (ve olasılıkla zaman vekili olan yağış) sinyal taşıyor; SST aktarımı kötüleştiriyor; okyanus rengi (klorofil, POC, Kd490, nFLH, OC-CCI), aerosol, ışınım, sıcaklık ve basınç katkısız.

## 20. Tur 4 sınırlar ve doğrulanmayanlar
- Hâlâ yalnızca iki olay (iki deniz, iki yıl, her biri tek mevsim). Olay-bloklu doğrulama ancak iki olayla ve yalnız iki yönle yapılabilir; üçüncü bir olay olmadığı için "ablasyondan çıkan rüzgâr hipotezi" sınanamadı.
- Marmara etiketleri bağımsız el maskesine göre müsilajı eksik saptıyor (yanlış-negatif). Adriyatik etiketleri tek gözlemcinin gözle etiketlemesidir (doğruluk raporu yok; lisans belirtilmemiş; Sentinel-2 döşeme köşesi varsayımı). İki etiketin tanımı aynı değildir; Adriyatik hücre-gün başına ortalama 6,8 yamaya dayanır, yama sayısı etiketi etkiler.
- Marmara 2021 pH/nitrat/fosfat/O₂/klorofil ölçümü yine bulunamadı; kimya eğitime girmedi. Nehir debisi, nüfus/atıksu ve arazi örtüsü için erişilebilir veri yok (hostlar kapalı).
- ERA5, POWER ve OC-CCI/MODIS analiz/uydu ürünleridir (0,25°, 0,5°×0,625°, 4 km); kıyı hücreleri karışık kara-deniz piksellerini içerir. MUR ve OC-CCI hücre geçerlilik oranı değişkendir (MUR hücrelerin %32'sinde Marmara'da boş).
- Doğrulanmadı: Pratt ve Adriyatik etiketlerinin gerçek müsilajla örtüşmesi (yalnızca Mayıs 2021'in 3 ortak tarihinde el maskesiyle kısmi kontrol); Open-Meteo ERA5 değerlerinin kıyı rüzgârıyla uyumu (Marmara'da GSOD ile r=0,60); olayın dışındaki başka yıllarda (2022-2025) herhangi bir şey.
- Sayfa yalnızca ekiplere haber verir; denize madde bırakmaz; önleme iddiası yoktur.

## 21. Tur 4 yeniden üretim
`scripts/23_adriyatik_etiket.py`, `24_indir_tur4.py` (`HAM4` ham klasör), `25_ozellikler_tur4.py`, `29_etiket_capraz_kontrol.py`, `26_katalog_ustveri.py`, `27_katalog.py`, `egit_v5.py` (~45 dk tek çekirdek), `egit_v5_zaman_kontrol.py`, `28_sayfa_tur4.py`, `30_kaynaklar_tur4.py`, `08_replay.py` (sayfaya gömer), `node scripts/test_model.js`. Bağımlılıklar: pandas, numpy, scikit-learn, netCDF4, pyproj, shapely, scipy, Pillow.

---

# TUR 5 (Sentinel-2'den etiket genişletme, literatür olayları, çok olaylı doğrulama, proxy ön eğitim, model aileleri)

## 22. Tur 5 önceden kayıt A: Sentinel-2 müsilaj sınıflandırıcısı (2026-12-03; hiçbir doğrulama metriği görülmeden yazıldı)
**Bu bölüm, sınıflandırıcının doğrulama sahneleri üzerinde hiçbir metrik hesaplanmadan önce ayrı bir commit olarak kaydedilir.** Görülenler: yalnızca EĞİTİM döşeme-tarihlerinde (aşağıda) bantların betimsel özeti (müsilaj pikselleri su pikselinden B03/B04/B08'de 2-4 kat parlak, NDWI düşük) ve SCL sınıf dağılımı (el maskesi pozitiflerinin %90+'ı SCL=6 "su", ~%3-15'i SCL=11 "kar/buz"; yani Sen2Cor müsilajı bulut diye maskelemiyor). Doğrulama döşeme-tarihleri okundu (önbelleğe indirildi) ama sınıflandırıcıyla puanlanmadı, özetlenmedi.

**Veri.** Element84 Earth Search v1 `sentinel-2-l2a` (STAC) ve açık COG'lar (`sentinel-cogs.s3.us-west-2.amazonaws.com`, anonim, giriş yok). Tam sahne indirilmez; COG overview'larından 60 m (10980/6=1830 piksel; 10 m bantlar `average`, SCL `mode`) okunur: B02, B03, B04, B05, B06, B08, B11, B12 ve SCL. Aynı edinim için birden çok işleme sürümü varsa en yüksek işleme taban çizgisi seçilir. **Veri sorunu (bulundu, düzeltildi):** STAC üstverisi taban çizgisi ≥ 04.00 için offset −0,1 bildirir, ama arşivde bazı sahnelerde DN'ye +1000 eklenmiş (Şubat 2022), bazılarında eklenmemiştir (Mayıs 2021, Temmuz 2022, 2024); üstverideki offset körü körüne uygulanınca su yansımaları negatif çıkar. Offset sahne başına veriden saptanır: B08 ve B12 DN'lerinin %1'lik yüzdeliği ≥ 800 ise 1000 çıkarılır, değilse çıkarılmaz (`scripts/s2oku.py`). Yansıma = DN·1e-4.

**Özellikler (sabit, 13).** B02, B03, B04, B05, B06, B08, B11, B12 (0,0005'e alttan kırpılmış yansıma), NDVI=(B08−B04)/(B08+B04), FAI=B08−[B04+(B11−B04)(842−665)/(1610−665)], NDWI=(B03−B08)/(B03+B08), B04/B03, B03/B02. Başka özellik denenmeyecek.

**Geçerli piksel.** Statik su maskesi ∧ SCL ∉ {0,1,3,8,9,10} ∧ 8 bandın hepsi sonlu. SCL=11 maskelenmez (denizde kar yoktur; bulut kenarı/köpük/müsilaj yanlış sınıflanır). Statik su maskesi, döşeme başına, Nisan-Ekim 2016-2025 arasında en fazla %15 bulutlu 24 sahneden (tarihe eşit aralıklı) SCL∈{4,5,6} gözlemleri içinde SCL=6 sıklığı ≥ 0,5 olan (en az 8 gözlem) pikseldir, sonra karaya komşu pikseller 1 piksel aşındırılır (ikili aşınma, 8 komşuluk). Maske etiketlerden bağımsızdır (yalnızca SCL kullanır) ve hem doğrulamada hem uygulamada aynıdır.

**Eğitim/doğrulama ayrımı (döşeme+tarih bazlı, sabit).**
- Marmara el maskeleri (Abacı vd., SPIE 2022; 10 m PNG, 0=etiketsiz, >0=müsilaj): EĞİTİM = T35TPE 9 Mayıs, T35TPF 9 Mayıs, T35TPF 12 Mayıs, T35TPE 17 Mayıs 2021. DOĞRULAMA = T35TPE ve T35TPF 14 Mayıs ve 19 Mayıs 2021 (4 döşeme-tarih). 60 m piksel etiketi: 6×6 el maskesi pikselinin ≥ %50'si pozitif ise 1; hiç pozitif yoksa 0; 0<oran<%50 eğitimde atılır, doğrulamada 0 sayılır. El maskesindeki "etiketsiz" bölge negatif varsayıldığı için duyarlılık-kesinlik tahminleri, eksik elle etiketlemeden dolayı kesinlik yönünde KÖTÜMSER olabilir (not düşülür). Tarihler birbirine 2-5 gün yakındır: zamansal-uzamsal otokorelasyon nedeniyle doğrulama, yeni bir yıl için bağımsız sayılmaz (ikinci doğrulama: Adriyatik, aşağıda).
- Adriyatik 2024 yamaları (germanasergi/mucilage-detection; `patches_final.csv` ve `patches_valid.csv` etiketleri uyuşan 1 425 yama; 256×256 piksel = 10 m, sol-üst köşe (x,y)): tarih sırasına göre 0-tabanlı indeksi mod 3 = 2 olan tarihler DOĞRULAMA (16 tarihin 5'i: 2024-06-16, 2024-07-06, 2024-07-11, 2024-07-21, 2024-07-28; her iki döşeme), geri kalan 11 tarih EĞİTİM (yalnızca τ_yama kalibrasyonu için). Yama penceresi 60 m ızgarasında sütun ⌊x/6⌋…⌊(x+255)/6⌋, satır ⌊y/6⌋…⌊(y+255)/6⌋. Döşeme sol-üst köşeleri STAC'tan okunur (T32TQQ: 699960/5000040; T32TQR: 699960/5100000; tur 4'teki 40 m'lik sapma ihmal edilebilir).

**Model ailesi ve seçim (yalnızca eğitim döşeme-tarihlerinde, bırak-bir-döşeme-tarih-dışarıda çapraz doğrulama).** M1: L2 lojistik regresyon (özellikler eğitim ortalaması/SS ile standartlaştırılır, C ∈ {0,01; 0,1; 1; 10}, sınıf ağırlıklı); M2: HistGradientBoostingClassifier (max_depth=3, max_iter=150, learning_rate=0,1, l2_regularization=1,0, random_state=12345, sınıf ağırlıklı). Eğitim satırları: eğitim döşeme-tarihlerindeki geçerli piksellerden tüm pozitifler ve rastgele (tohum 12345) en çok 200 000 negatif. Seçim ölçütü: bırak-bir-dışarıda tahminlerinin birleşiminde, olasılık eşiği ızgarasında (0,05…0,95, adım 0,05) en yüksek piksel-F1 (pozitif sınıf); model ve eşik θ buradan, bir kez seçilir. Doğrulama sahnelerine bakarak model, özellik, C, θ ya da başka bir şey değiştirilmez. Seçilen modelle son eğitim = tüm eğitim döşeme-tarihleri.

**Doğrulama ölçütleri (tek seferlik).** (V1) Marmara doğrulama döşeme-tarihleri, birleşik piksel düzeyi: kesinlik, duyarlılık, F1, IoU; %95 aralık = 6 km (100×100 piksel) kare blokların bootstrap'i (1000). El maskesi pozitiflerinin geçerli-piksel maskesince dışarıda bırakılan payı ayrıca yazılır. (V2) Adriyatik: yama skoru = yama penceresindeki geçerli su pikselleri içinde işaretli (p ≥ θ) piksel oranı (pencerede geçerli piksel < %50 ise yama dışarıda, sayısı yazılır). τ_yama ∈ {0,005; 0,01; 0,02; 0,05; 0,10; 0,20; 0,30}: Adriyatik EĞİTİM tarihlerinde yama-F1'i en yüksek olan (eşitlikte büyük) seçilir; DOĞRULAMA tarihlerinde yama kesinliği, duyarlılığı, özgüllüğü, F1 ve skorun AUC'si; aralık: (döşeme,tarih) birimleriyle bootstrap (1000). (V3, bilgi, seçime girmez) hücre-gün düzeyi (0,25° OISST hücresi): el maskesinden ve sınıflandırıcıdan hücre-gün alanı, ≥ 0,5 km² uyumu (tüm 8 el maskesi sahnesi; doğrulama ayrı raporlanır); Pratt çokgenlerinin pozitif hücre-günlerinin sınıflandırıcıca yakalanma oranı (2021'in tüm Pratt tarihleri).

**Kabul kuralı (sayılar sonuç görülmeden):** (G1) Marmara: V1 piksel-F1 ≥ 0,60 (nokta tahmini) ise sınıflandırıcı Marmara için "kabul edilebilir"; aksi halde Marmara'ya UYGULANMAZ, sebep yazılır, ve başka kural denenmez. (G4) Adriyatik: G1 geçer VE V2 yama-F1 ≥ 0,60 VE özgüllük ≥ 0,90 ise Adriyatik için kabul edilebilir; aksi halde Adriyatik'e uygulanmaz. Her iki durumda doğruluk sayfada ve raporda "Sentinel-2'den türetilmiş, sınıflandırıcı doğruluğu F1 = X (aralık)" biçiminde, yalnızca V1/V2 değerleriyle yazılır.

**Türetilmiş etiket kuralı (kabul edilirse uygulanır; eşikler sabit).** Tarama: Marmara döşemeleri T35TNE, T35TNF, T35TPE, T35TPF, Mart-Ekim 2016-2025; Adriyatik T32TQQ, T32TQR, Nisan-Ekim 2017-2025 (STAC `eo:cloud_cover` ≤ %60 sahneler; (döşeme, tarih) başına en yüksek işleme sürümü). Her döşeme yalnızca kendi 100 km karesini (sol-üst köşeden ilk 1667 piksel sütun/satır) sayar; böylece döşeme örtüşmeleri iki kez sayılmaz. Hücre-gün (0,25° OISST hücresi; Marmara 22 hücre, Adriyatik 20 hücre) büyüklükleri: geçerli su piksel sayısı n_gecerli, hücredeki statik su piksel sayısı n_su, kapsama k = n_gecerli/n_su, işaretli piksel alanı A = n_isaret·0,0036 km². Etiket: POZİTİF ⇔ A ≥ 0,5 km² (Marmara 2021'deki Pratt eşiğiyle aynı); NEGATİF ⇔ A < 0,5 km² VE k ≥ 0,5 VE A/k < 0,5 km²; diğer her şey BİLİNMİYOR (bulut/kısmi kapsama; asla negatif sayılmaz). Aynı gün birden çok döşeme varsa sayımlar toplanır. Bu etiket "türetilmiş etiket"tir (insan etiketi değildir); doğruluğu yalnızca V1/V2/V3 ile tanımlıdır; müsilaj dışı yüzey olayları (kokolitofor patlaması, parlama, nehir tortusu, köpük, gemi) yanlış pozitif verebilir ve bunun oranı doğrulanmamıştır.

## 23. Tur 5 sonuçları A: Sentinel-2 sınıflandırıcısı, Marmara taraması ve türetilmiş etiketin gözle denetimi (bölüm 22 kuralına göre)
**Sınıflandırıcı doğrulaması (tek seferlik, `scripts/32_s2_siniflandirici.py`, `data/s2_siniflandirici.json`).** Seçilen model M2 (HistGradientBoosting), θ = 0,95 (yalnız eğitim döşeme-tarihlerinde seçildi). (V1) Marmara, görülmemiş 4 döşeme-tarihte (T35TPE/T35TPF, 14 ve 19 Mayıs 2021) piksel düzeyi: kesinlik 0,538, duyarlılık 0,739, **F1 0,623 [0,544; 0,689]** (6 km blok bootstrap), IoU 0,452, AUC 0,989; döşeme-tarih bazında F1 0,63 / 0,26 / 0,82 / 0,52 (T35TPF 14 Mayıs'ta kesinlik 0,15: çok değişken). El maskesi pozitiflerinin yalnız %1,3'ü geçerli-piksel maskesi dışında kaldı. **G1 (F1 ≥ 0,60) nokta tahmininde ancak geçti**; alt sınır 0,60'ın altındadır. (V2) Adriyatik, 5 doğrulama tarihinde yama düzeyi (388 yama): kesinlik 0,756, duyarlılık 0,466, özgüllük 0,965, **F1 0,576 [0,40; 0,72]**; **G4 (F1 ≥ 0,60 ve özgüllük ≥ 0,90) F1 yüzünden GEÇMEDİ**, sınıflandırıcı Adriyatik'e uygulanmadı. (V3, bilgi) 28 el maskesi hücre-gününde uyum %96, Spearman 0,92. El maskesindeki etiketsiz bölge negatif sayıldığından kesinlik kötümser olabilir. Doğruluk ibaresi: **"Sentinel-2'den türetilmiş, sınıflandırıcı doğruluğu F1 0,62 [0,54; 0,69] (Marmara, 2021 Mayıs)".**

**Tarama (`scripts/33_s2_tarama.py`, `data/s2_tarama_marmara_<döşeme>.csv`).** T35TNE, T35TNF, T35TPE, T35TPF; Mart-Ekim 2016-2025 istendi (STAC `eo:cloud_cover` ≤ %60); bu döşemeler için 2016'da L2A sahnesi bulunamadı, ilk sahne 2017-03-01; 2 364 sahne okundu (1 sahne okuma hatası, dışarıda), 951 farklı tarih; 267 sahnede offset belirsiz (B08/B12 %1 yüzdeliği 500-800 DN arasında) olduğundan o sahneler `bilinmiyor` sayıldı. 22 hücre × gün: **15 087 hücre-gün; türetilmiş pozitif 1 260, negatif 7 127, bilinmiyor 6 700** (`data/s2_turetilmis_etiket_marmara.csv`, `scripts/38_turetilmis_etiket.py`). Yıllara göre (hücre-gün: pozitif / negatif / bilinmiyor): 2017 603: 86/209/308; 2018 1 674: 173/753/748; 2019 1 818: 193/797/828; 2020 1 784: 91/879/814; 2021 1 772: 277/749/746; 2022 1 775: 124/866/785; 2023 1 501: 116/709/676; 2024 1 966: 93/1 054/819; 2025 2 194: 107/1 111/976.

**Gözle denetim (`scripts/44_etiket_denetim.py`, `scripts/39_denetim_montaj.py`, `data/s2_denetim_sonuc.json`).** Tabakalı rastgele örnek (tohum 12345), RGB kesitlerinde işaretli pikseller kırmızı çerçeveyle; **değerlendiren model tabanlı yazardır, bağımsız insan denetimi değildir; öznel ve küçük örnektir.** Pencere dışı (2021-03-01..06-30 dışı) türetilmiş pozitiflerden 16 kesit: **0 müsilaj benzeri, 12 yanlış pozitif (bulut kenarı/parlama, kıyı şeridi, lagün, yoğun bulut), 4 belirsiz (bulanık turkuaz su, yüzey filmi çizgileri)**. Pencere içi 8 kesit: 5 müsilaj benzeri (rüzgâr yönünde parlak şeritler), 2 yanlış pozitif (kıyı şeridi), 1 belirsiz. Türetilmiş negatiflerden 8 kesit: hiçbirinde gözle müsilaj yok (bazılarında bulut ya da parlama var). Aynı hücre-günde Pratt ile çapraz tablo (2021, türetilmiş etiketi bilinen 240 hücre-gün): Pratt pozitif ∧ türetilmiş pozitif 47, Pratt pozitif ∧ türetilmiş negatif 9, Pratt negatif ∧ türetilmiş pozitif 44, Pratt negatif ∧ türetilmiş negatif 140; yani Pratt çokgenleri müsilajı eksik saptıyor (tur 4 etiket kontrolüyle tutarlı) ve türetilmiş etiket Pratt'tan fazla pozitif veriyor.

**Karar (bölüm 24'te önceden yazılmıştır).** Kabul edilen etiket `y_acc`: türetilmiş negatif her yıl negatif; türetilmiş pozitif YALNIZ belgelenmiş 2021 penceresinde pozitif (188 hücre-gün), pencere dışında "bilinmiyor" (1 072 hücre-gün); bilinmiyor asla negatif sayılmaz. **Sonuç: etiket genişletme yeni bir pozitif olay üretmedi** (2017-2025 arası 2021 dışındaki hiçbir yıl için doğrulanmış pozitif yok); yalnız (i) 2021 için 937 hücre-günlük türetilmiş etiket (188 pozitif) ve (ii) 2021 dışı yıllarda 6 378 hücre-gün güvenilir negatif (kapsama ≥ 0,5, işaretli alan < 0,5 km²) kazanıldı. Negatiflerin gözle kontrolü hiçbir müsilaj göstermedi, ama sınıflandırıcının duyarlılığı 0,74 olduğundan zayıf müsilaj negatif sayılmış olabilir.

## 24. Tur 5 önceden kayıt B: çok yıllı negatiflerle iyileşme testi, proxy ön-eğitim, model aileleri, kural taban çizgisi (2026-12-03; hiçbir aday modelin skoru görülmeden yazıldı)
**Bu bölüm, `scripts/41_cok_olay.py` çalıştırılmadan önce ayrı bir commit olarak kaydedilir.** Görülenler: yalnız (i) Sentinel-2 taramasının ilerleme sayacı, (ii) türetilmiş etiketin gözle denetimi (RGB kesitleri; bölüm 23): taramada 2016-2019 ve 2022-2025'te "pozitif" çıkan hücre-günlerin çoğunun tortu/bulanık su/parlama olduğu görüldü, bu yüzden kabul edilen etiket `y_acc` yalnız belgelenmiş pencerede (2021-03-01..2021-06-30) türetilmiş pozitifi kabul eder, pencere dışı pozitifler BİLİNMİYOR sayılır; bu karar görüntü denetimiyle alındı, model skoruna bakılarak değil. Hiçbir aday için AUC, Brier, POD/FAR hesaplanmadı.

**24.1 Kümeler.** P (ana ölçüt test kümesi, tur 1-4 ile aynı): Marmara 2021 Pratt etiketli hücre-gün, 297 satır, 59 pozitif (alan ≥ 0,5 km²), 19 tarih (2021-01-22..07-16), özellikleri eksiksiz. OY (yalnız eğitim, test değil): `y_acc = 0` olan 2016-2025 (2021 dışı) Marmara hücre-günleri (S2 türetilmiş negatif: A < 0,5 km², kapsama ≥ 0,5, A/k < 0,5). D21: 2021 türetilmiş hücre-günler (`y_acc ≥ 0`; pozitif yalnız pencerede). Özellik tablosu F: 22 Marmara OISST hücresi × gün (2002-06..2025-12): OISST v2.1 (sst, anom, sst_d7, anom7), Open-Meteo ERA5 günlük (era_w3, era_w7, era_calm7, era_t3, era_msl3), MODIS R2022SQ klorofil (chl7n, t-7..t-1 ortalaması). Hiçbir özellik t gününden sonrasını içermez.

**24.2 Adaylar (sabit liste; başka aday denenmez).** Tümü ay bloğu dışarıda bırakma (Oca-Şub, Nis, May, Haz, Tem), ±7 gün arındırma, C ∈ {0,01..3} yalnız eğitim kümesinde iç içe seçilir; HGB sabit (max_depth 2, max_iter 100, learning_rate 0,05, min_samples_leaf 20, l2 1,0, sınıf ağırlıklı, tohum 12345). Olasılıklar, eğitim kümesindeki 2021 taban oranına uyan tek bir sabit logit kaymasıyla (yalnız eğitim verisinden; sıralamayı bir katlama içinde değiştirmez) hizalanır, çünkü OY negatifleri taban oranı bozar.

| Ad | Eğitim | Özellik | Model |
|---|---|---|---|
| C0 | P (yalnız 2021 Pratt) | tur 1-4 modeli: sst, anom, sst_d7, anom7, ruzgar3, ruzgar7, hava3, basinc3 | L2 lojistik (referans; yayımlanmış AUC 0,590 ile doğrulanır) |
| C1 | P | G1 = OISST 4 + era_w3, era_w7, era_calm7 | L2 lojistik (yalnız özellik kaynağı değişir) |
| C2 | P + OY | G1 | L2 lojistik |
| C3 | P + OY | G2 = G1 + era_t3, era_msl3 | L2 lojistik |
| C4 | P + OY | G3 = G2 + chl7n | L2 lojistik |
| C5 | P + OY | G3 | HistGradientBoosting (JS'e sığmaz; tek geçerse sayfaya konmaz) |
| C6 | D21 + OY (türetilmiş 2021) | G3 | L2 lojistik (test yine P Pratt etiketleri) |
| C7 | P + OY | G2 + proxy_skor (24.5) | L2 lojistik |

**24.3 Ana ölçüt ve karar kuralı (sayılar sonuç görülmeden sabit).** Ana ölçüt: P üzerinde aynı gün ROC AUC. Yedi aday için Bonferroni: ΔAUC = AUC(aday) − AUC(C0) aralığı, aynı tarih-kümeli bootstrap örneklemlerinde (2000, tohum 12345) %99,29 iki yanlı (yüzdelik 0,357-99,643). Bir aday ancak dört koşulun HEPSİ sağlanırsa "iyileşme" sayılır: (a) ΔAUC ≥ +0,05 (nokta); (b) ΔAUC aralığının alt sınırı > 0; (c) adayın kendi AUC'sinin %95 aralığının alt sınırı > 0,5; (d) Brier beceri skoru ≥ C0'ınki. "Taban üstünlüğü" ayrıca: aynı aralık tipiyle ΔAUC alt sınırı > 0 olmak üzere iklimatoloji (yılın günü ±15 gün, eğitim blokları), kalıcılık (hücrede son 21 gün içindeki son gözlenen etiket; gözlemi olmayan satırlar dışarıda) ve "ısı dalgası + durgun rüzgâr" kuralına karşı. Bir aday geçerse en büyük ΔAUC'li LR aday seçilir (HGB tek geçerse seçilmez); ancak o zaman `data/model.json` yeniden dışa aktarılır. Hiçbiri geçmezse model.json DEĞİŞMEZ ve bu açıkça yazılır. Tek olay (2021, 19 tarih kümesi) olduğundan olay-kümeli aralık hesaplanamaz; bu sınır raporda yazılır.

**24.4 İkincil analizler (hüküm vermez; yorum kuralı sabit).** (S1) D21'de (türetilmiş 2021 etiketleri; ay bloğu dışarıda bırakma) aynı gün ve ONSET: özellikler h = 0, 1, 2, 3 gün geriden (0/24/48/72 saat), onset hücre-günü = önceki 14 günde bilinen etiketlerin hepsi 0 ve en az biri var olan satırlar; adaylar C1-C5, C7; taban çizgileri: iklimatoloji ve kural. (S2) Marmara→Adriyatik 2024 aktarımı (Marmara+OY eğitimi, Adriyatik 2024 hücre-günlerinde AUC, %99 aralık; C0/C6/C7 Adriyatik'te uygulanmaz). (S3) Literatür-ay kontrolü: Işınıbilir Okyar vd. 2015 ve HAN 36/79'a göre adı geçen müsilaj ayları (2007-10, 2008-01, 2008-10, 2008-11; ay düzeyi, bölüm `data/edebiyat_olaylari.json`) ile aynı takvim ayının diğer yılları (2003-2025; olay ve belirsiz aylar dışlanır; "raporlanmış olay yok", belgelenmiş yokluk DEĞİL): ay ortalaması risk skorunun karşılaştırma ayları içindeki yüzdelik sırası, 4 ayın ortalaması; 0,5 = beceri yok; aralık: karşılaştırma aylarının bootstrap'i. Yorum kuralı: bir aktarım/literatür/onset beceri iddiası ancak ilgili aralığın alt sınırı 0,5'in üstündeyse yazılır; aksi halde "kanıtlanamadı". (S4) Güvenilirlik (kalibrasyon): beş eşit-sayılı kutu, tahmin ortalaması ve gözlenen oran.

**24.5 Proxy ön-eğitim (D).** Proxy müsilaj DEĞİL, klorofil-a (MODIS) "bloom rejimi"dir: ay-bazlı 0,90 yüzdeliğini (2003-2018 eğitim yılları) aşan hücre-gün (Mart-Ekim). Eğitim 2003-2018 (G2 özellikleri, L2 lojistik, C = 0,3 sabit), doğrulama 2019-2020 (tarih-bootstrap %95 alt sınır > 0,5 ise proxy "geçerli"). Son proxy modeli 2003-2020 ile eğitilir; 2021 ve sonrası proxy eğitiminde YOK (sızıntı yok). `proxy_skor` = bu modelin logit çıktısı; yalnız C7'de tek ek özellik olarak girer. Proxy "geçerli" değilse C7 yine raporlanır ama yorumlanmaz. Proxy 24.3'ün dört koşulunu geçmedikçe özellik olmaz.

**24.6 Kural tabanlı rejim uyarısı (F; eşikler sabit, veriden ayarlanmaz).** Skor = [7 gün ort. SST anomalisi ≥ +1,0 °C] + [3 gün ort. rüzgâr ≤ 3,0 m/s] (0, 1, 2). Dayanak (kaynak metinleri, `data/edebiyat_olaylari.json`): "Our data indicate that the temperature values in 2008 were warmer when compared to 2001-2002 values ..., with average temperatures up to 2 °C above the previous temperatures" (Işınıbilir Okyar vd. 2015); "The first mucilage was observed in mid-autumn 2007 ... It extended from Izmit Bay to the Dardanelles during the calm weather period" (HAN 36, 2008); "Warmer temperatures in the region are believed to favor mucilage production [10], but additional factors may be required to precondition an outbreak" (HAN 79, 2025). **Dürüst not:** kaynaklarda +1,0 °C ya da 3 m/s sayısı YOKTUR; +1,0 °C, yazarın "2 °C'ye kadar" üst sınırın yarısı olarak önceden seçtiği sabit değerdir, 3 m/s ise tur 4'te `era_calm7` için önceden kaydedilen "durgun gün" tanımıdır. Bu kural ilişki kuran bir model değil, nitel literatürden esinlenmiş basit rejim kuralıdır; POD, FAR, lift ve aralıkları P (297 satır) üzerinde skor ≥ 1 ve skor ≥ 2 için raporlanır; başka eşik denenmez.

**24.7 Yapılmayacaklar.** P (test) etiketlerine bakarak aday, özellik, C ızgarası, eşik, kural ya da hüküm değiştirilmez; bütün adaylar (iyi ve kötü) raporlanır; model.json yalnız 24.3'e göre değişir; sayfada hiçbir sayı, `data/model_metrikleri_v6.json` dışında bir yerden alınmaz; müsilaj önleme iddiası, denize otomatik madde bırakma yoktur.

**24.8 Düzeltme (2026-12-03, aday modeller çalıştırılmadan): meteoroloji kaynağı.** 24.1'de yazılan Open-Meteo ERA5 günlük arşivi kullanılamadı: bu oturumdaki önceki toplu istekler günlük kotayı doldurdu ve API "Daily API request limit exceeded. Please try again tomorrow." (HTTP 429) yanıtı verdi; kota ertesi UTC gününde yenilenir. Bu yüzden rüzgâr, hava sıcaklığı ve basınç **NASA POWER günlük nokta API'sinden (MERRA-2 yeniden analizi; WS10M, T2M, PS; power.larc.nasa.gov, açık)** alındı (Marmara 22 hücre, 2002-06-01..2025-12-31; Adriyatik 20 hücre, 2024-04-01..08-05). Özellik adları `era_*` yerine `met_*` oldu ve tanımlar aynı kaldı, tek fark basınçtır: `met_dps3` = PS'in 3 günlük ortalaması eksi önceki 30 günün ([t-32, t-3]) ortalaması (hPa); çünkü PS yüzey basıncıdır ve hücreden hücreye yükseklik ofseti taşır (ham deniz seviyesi basıncı `era_msl3` yerine). Karşılaştırma bilgisi (2021, 5 346 hücre-gün, etiketten bağımsız): MERRA-2 ile ERA5 3 günlük rüzgâr korelasyonu 0,81, sıcaklık 0,99; OISST (sst, anom) tur 1-4 değerleriyle birebir aynı; klorofil `chl7n` tur 4 ile aynı (r = 1,00). Adaylar, karar kuralı, kural eşikleri (+1,0 °C; 3,0 m/s, artık `met_w3`), proxy ve diğer her şey 24.2-24.7'deki gibi KALIR; M→A (S2) deneyinde Adriyatik de aynı kaynaktan (POWER) beslenir, böylece eğitim ve test özellikleri aynı yeniden analizden gelir. Bu kaynak değişikliği sonuçlara bakılmadan, yalnız kota nedeniyle yapılmıştır.

## 25. Tur 5 sonuçları B: çok yıllı negatiflerle iyileşme testi (bölüm 24 kuralına göre; `scripts/41_cok_olay.py` bir kez, önceden kayıtlı haliyle çalıştı; çıktı `data/model_metrikleri_v6.json`)
**Karar: hiçbir aday bölüm 24.3'teki dört koşulun hepsini sağlamadı; "iyileşme" YOKTUR. `data/model.json` DEĞİŞMEDİ** (referans C0: AUC 0,590 [0,48; 0,71], yayımlanmış değerle birebir; JS testi fark 5e-13). Tüm adaylar aşağıda, iyi ve kötü, çalıştırma sırasıyla raporlanmıştır.

**25.1 Ana ölçüt (P: 297 Pratt hücre-günü, 59 pozitif, 19 tarih; ay bloğu dışarıda bırakma, ±7 gün arındırma, iç içe C seçimi; aralıklar 2000 tarih-kümeli bootstrap).** Koşullar: (a) ΔAUC ≥ +0,05; (b) ΔAUC alt sınırı (%99,29) > 0; (c) adayın AUC alt sınırı (%95) > 0,5; (d) Brier beceri skoru ≥ C0.

| Aday | Eğitim, özellik, model | AUC [%95] | ΔAUC − C0 [%99,29] | Brier beceri [%95] | a | b | c | d | Karar |
|---|---|---|---|---|---|---|---|---|---|
| C0 | P; tur 1-4 modeli (8 girdi); LR | 0,590 [0,480; 0,705] | referans | 0,043 [−0,090; 0,122] | | | | | referans |
| C1 | P; OISST + MERRA-2 rüzgâr (7); LR | 0,510 [0,377; 0,691] | −0,080 [−0,206; 0,063] | −0,035 [−0,209; 0,050] | hayır | hayır | hayır | hayır | geçmedi |
| C2 | P + çok yıllı negatifler (özellikleri eksiksiz 6 352 hücre-gün); C1 girdileri; LR | 0,638 [0,531; 0,758] | +0,048 [−0,118; 0,270] | 0,073 [0,004; 0,202] | hayır | hayır | evet | evet | geçmedi |
| C3 | P + OY; G2 (9: + hava sıcaklığı, basınç değişimi); LR | 0,594 [0,461; 0,732] | +0,004 [−0,188; 0,241] | 0,057 [−0,010; 0,180] | hayır | hayır | hayır | evet | geçmedi |
| C4 | P + OY; G3 (10: + MODIS klorofil); LR | 0,608 [0,478; 0,739] | +0,017 [−0,188; 0,272] | 0,063 [0,000; 0,181] | hayır | hayır | hayır | evet | geçmedi |
| C5 | P + OY; G3; HistGradientBoosting | 0,486 [0,381; 0,601] | −0,104 [−0,327; 0,132] | −0,159 [−0,266; 0,052] | hayır | hayır | hayır | hayır | geçmedi |
| C6 | D21 (türetilmiş 2021) + OY; G3; LR | 0,544 [0,449; 0,670] | −0,046 [−0,224; 0,211] | 0,042 [−0,033; 0,118] | hayır | hayır | hayır | hayır | geçmedi |
| C7 | P + OY; G2 + proxy skoru (10); LR | 0,610 [0,481; 0,739] | +0,020 [−0,176; 0,265] | 0,063 [−0,001; 0,185] | hayır | hayır | hayır | evet | geçmedi |

Okuma: en yüksek aday C2'nin nokta artışı (+0,048) eşiğin (+0,05) 0,002 altındadır ve ΔAUC aralığı sıfırı geniş biçimde kapsar (alt sınır −0,118); yani hem (a) hem (b) başarısızdır, eşik gevşetilmemiştir. C1 (aynı özellikler, yalnız rüzgâr kaynağı ERA5 yerine MERRA-2 ve iki girdi eksik) AUC'yi −0,080 oynattı: bu, 19 tarihlik tek olayda ±0,05-0,10 mertebesindeki farkların ölçüm gürültüsü içinde kaldığını gösterir. C5'te HGB, eğitim kümesinin çok yıllı negatifleriyle dengesiz hâle gelip hiç pozitif uyarı üretmedi (TP 0, FP 0, log kayıp 1,20): bu aile bu veride uygun değildir.

**25.2 Taban çizgileri (aynı P satırları; ΔAUC = aday − taban, %99,29 aralık; hiçbir ΔAUC alt sınırı > 0 değildir, yani hiçbir aday herhangi bir tabana göre üstünlük gösteremedi).**
- İklimatoloji (yılın günü ±15 gün): AUC 0,425 [0,257; 0,662]. Kalıcılık (hücrede son 21 gündeki son gözlenen etiket, 228 satır): **AUC 0,703 [0,635; 0,765]**. "Isı dalgası + durgun rüzgâr" kuralı: AUC 0,564 [0,438; 0,666].
- ΔAUC(aday − kalıcılık): C0 −0,142 [−0,323; 0,034]; C2 −0,071 [−0,227; 0,150]; C5 −0,235 [−0,404; 0,004]. Hiçbir aday kalıcılığa karşı anlamlı olarak daha iyi ya da daha kötü değildir (aralıklar 0'ı kapsar), ama nokta tahminlerinin hepsi negatiftir. Kalıcılık, son 21 günde bir uydu gözlemi gerektirir; yani operasyonel olarak "gözlenmemiş gün" için çalışmaz ve gerçek bir önceden uyarı değildir (bu sınır bölüm 20'de de yazılıdır).
- ΔAUC(aday − iklimatoloji): C2 +0,213 [−0,062; 0,514]; C0 +0,165 [−0,239; 0,435]. İklimatolojiden iyi olduğu da aralıkla gösterilemedi.

**25.3 Kural tabanlı rejim uyarısı (24.6; eşikler değişmedi; P üzerinde).** Skor ≥ 1: TP 48, FP 167, FN 11, TN 71; POD 0,81 [0,59; 0,96], FAR 0,78 [0,66; 0,88], taban oranı 0,199, lift 1,12. Skor ≥ 2: TP 10, FP 30, FN 49, TN 208; POD 0,17 [0,00; 0,35], FAR 0,75 [0,56; 1,00], lift 1,26. AUC 0,564 (25.2). Yorum: kural pozitifleri kaçırmıyor ama her pozitif uyarıya yaklaşık 3,5 yanlış alarm düşüyor (skor ≥ 1) ve taban oranının yalnızca 1,1-1,3 katı; bu, kanıtlanmış bir uyarı değil, en iyi durumda zayıf bir rejim göstergesidir. Literatür-ay kontrolünde (25.5) kuralın sıcaklık bileşeninin tersine sıralama verdiği görülür.

**25.4 Güvenilirlik (kalibrasyon; beş eşit sayılı kutu, ortalama tahmin / gözlenen oran).** C0: 0,094/0,150; 0,198/0,119; 0,252/0,203; 0,301/0,271; 0,386/0,250. C2: 0,013/0,033; 0,080/0,136; 0,129/0,356; 0,188/0,203; 0,302/0,267. C0 en düşük kutuda eksik, diğer dört kutuda aşırı tahmin eder; C2 ilk dört kutuda eksik, en üst kutuda aşırı tahmin eder ve üçüncü kutuda gözlenenin (0,356) çok altında kalır. Tahmin aralığı dar (en yüksek ortalama 0,30-0,39): modeller yüksek olasılık üretecek ayırt edicilikte değildir. Olasılıklar "risk skoru" olarak okunmalıdır, kalibre edilmiş olasılık olarak değil.

**25.5 İkincil analizler (24.4; hüküm vermez).**
- (S1, D21: türetilmiş 2021 etiketi, n = 937, 188 pozitif; onset: n = 604-608, 30-32 onset.) Tüm satırlar için aynı gün AUC: C1 0,608 [0,484; 0,741], C2 0,578, C3 0,562, C4 0,533, C5 0,373, C7 0,553; hiçbirinin %95 alt sınırı 0,5'i geçmez. ONSET AUC (özellikler h = 0, 1, 2, 3 gün geriden): C1 0,778 / 0,863 / 0,891 / 0,871; C2 0,764 / 0,797 / 0,817 / 0,821; C3 0,748 / 0,800 / 0,818 / 0,830; C4 0,704 / 0,755 / 0,752 / 0,730; C7 0,739 / 0,793 / 0,817 / 0,832; C5 0,42-0,58. C1-C4 ve C7'nin %95 alt sınırı her ufukta 0,5'in üstündedir; yani önceden yazılmış yorum kuralı biçimsel olarak onset becerisi iddiasına izin verirdi. **Bu iddia yapılmıyor**, çünkü aşağıdaki post-hoc kontrol (önceden kayıtlı DEĞİL; hiçbir aday, kural, eşik ya da hükmü değiştirmedi, `scripts/45_onset_mevsim_kontrol.py`, `data/onset_mevsim_kontrol.json`) onset üstünlüğünün mevsimsellikle karıştığını gösterir: onset satırlarında pozitifler yalnız Nisan-Haziran (32 pozitif), negatifler ağırlıkla Temmuz-Ekim'dedir (445 satır, hiç pozitif yok). Tek değişkenli mevsimsel skorlar aynı düzeyde AUC verir: −yılın günü 0,848 [0,742; 0,935], −SST 0,815 [0,700; 0,915] (h = 0). Aynı takvim ayı içinde (yalnız Nisan: 82 satır/17 pozitif ve Haziran: 44/11 yeterli) C1'in onset AUC'si ay ağırlıklı 0,41 (aynı gün), 0,48 (24 sa), 0,64 (48 sa), 0,69 (72 sa) bulundu; bu, kanıt olarak okunamayacak kadar küçük ve değişken bir örnektir. Önceden kayıtlı iklimatoloji tabanı (yılın günü ±15 gün, ay bloğu dışarıda bırakıldığı için komşu aylardan öğrenemez) onset AUC'sini yalnız 0,55-0,58 buldu; yani bu taban mevsimselliği yakalamadığından "modeller iklimatolojiyi geçti" okuması yanıltıcı olurdu. Sonuç: onset becerisi gösterilmedi.
- (S2, Marmara → Kuzey Adriyatik 2024; n = 194 hücre-gün, 86 pozitif; %99 aralık.) C1 0,521 [0,285; 0,702]; C2 0,482 [0,253; 0,669]; C3 0,465 [0,240; 0,661]; C4 0,462 [0,233; 0,678]; C5 0,437 [0,197; 0,643]. **Aktarım gösterilemedi** (tüm nokta tahminleri 0,5 civarında ya da altında; alt sınırlar çok düşük). C0, C6, C7 Adriyatik'te uygulanmadı.
- (S3, literatür ayları: Ekim 2007, Ocak 2008, Ekim 2008, Kasım 2008; karşılaştırma = aynı takvim ayının 2003-2025'teki diğer yılları, olay ve belirsiz aylar dışlanmış; her ay için 20-21 karşılaştırma ayı.) Ortalama yüzdelik sıra (0,5 = beceri yok): C1 0,714 [0,619; 0,798]; C2 0,726 [0,631; 0,810]; C3 0,690 [0,595; 0,786]; C4 0,726 [0,643; 0,810]; C7 0,714 [0,631; 0,810]; yalnız durgun-rüzgâr tabanı 0,618 [0,522; 0,714]; yalnız anom7 tabanı 0,286 [0,202; 0,382]. Önceden yazılmış koşul (alt sınır > 0,5) C1-C4 ve C7 için biçimsel olarak sağlanır. Yine de bu **olay düzeyi kanıt değildir**: (i) yalnız dört ay, hepsi aynı 2007-2008 olay döneminden (otokorelasyonlu); (ii) sıralamanın büyük kısmı Ocak 2008'den gelir (yüzdelik sıra tüm adaylarda 1,0; onu dışarıda bırakınca C1 ortalaması 0,619, C2 0,635, C3 0,587, C4 0,635, C7 0,619, basit aritmetik, post-hoc); (iii) aralık yalnız karşılaştırma aylarının örneklemesini yansıtır, dört olay ayının belirsizliğini içermez; (iv) basit durgun-rüzgâr tabanı da 0,62 verir; (v) modeller Mart-Ekim ağırlıklı verilerle eğitildiğinden Kasım-Ocak bir dışa-aktarımdır ve yıllar arası eğilim (2003-2025'te ısınma) kontrol edilmemiştir. Anom7 tabanının 0,29 olması, olay aylarında 7 günlük SST anomalisinin aynı aydaki diğer yıllardan yüksek OLMADIĞINI gösterir: kuralın sıcaklık bileşeni bu kontrolle desteklenmedi. Kısacası S3 "zayıf, tutarlı bir ipucu"dur, model hükmünü (24.3) etkilemez.
- (S4, kalibrasyon) bkz. 25.4.

**25.6 Proxy ön-eğitim (D).** Hedef müsilaj değil, MODIS klorofil "bloom rejimi" (ay-bazlı 0,90 niceli aşımı, Mart-Ekim). Eğitim 2003-2018 (40 604 hücre-gün, pozitif oranı 0,100), doğrulama 2019-2020 (5 042 hücre-gün): AUC 0,585 [0,508; 0,654]; alt sınır 0,5'in üstünde olduğundan proxy "geçerli" ama zayıftır. Proxy skorunu tek ek özellik olarak alan C7: AUC 0,610, ΔAUC +0,020 [−0,176; 0,265]: **ön-eğitim iyileşme getirmedi.**

**25.7 Etiket genişletmenin ölçülebilir sonucu (bölüm 23).** Marmara'da yeni bir pozitif olay yok; kazanılan yalnızca 6 378 hücre-gün güvenilir negatif (2017-2020, 2022-2025) ve 2021 için 188 türetilmiş pozitifli 937 hücre-gün. Çok yıllı negatiflerin eklenmesi (C2) en yüksek nokta tahminini verdi ama eşiği geçmedi (25.1). Negatiflerin eklenmesi olasılık ölçeğini de kaydırır; bu, hizalama (24.2) ile onarıldı, ama kalibrasyon (25.4) yine zayıf kalır.

## 26. Tur 5 sınırlar ve doğrulanmayanlar
- **Tek olay.** Ana ölçütte test hâlâ tek olaydır: Marmara 2021, 19 tarih. Aralıklar tarih-kümeli bootstrap'tir; aynı olayın içindeki otokorelasyonu tam yakalamaz, gerçek belirsizlik raporlananlardan büyük olabilir (olay-kümeli aralık hesaplanamaz). 297 satırda 59 pozitifle ΔAUC ±0,05-0,10 oynaklığı gözlendi (C1).
- **Etiketler.** Pratt etiketi müsilajı eksik saptar (bölüm 18-19: Abacı el maskelerine göre 0,5 km² eşiğinde uyum %53). Türetilmiş etiket bir sınıflandırıcı çıktısıdır (Marmara F1 0,62 [0,54; 0,69], ancak 4 eğitim ve 4 doğrulama döşeme-tarihiyle; tek tarih-döşemede F1 0,26'ya düşer; Adriyatik F1 0,58 eşiği geçmedi). Doğrulama ve gözle denetim aynı yazara/modele aittir; **bağımsız insan denetimi yoktur**. Pencere dışı (2021-03-01..06-30 dışı) pozitiflerin denetlenen 16 kesitinde müsilaj benzeri görüntü bulunmadı (12 yanlış pozitif, 4 belirsiz), bu yüzden pozitifler yalnız belgelenmiş pencerede kabul edildi; pencerenin kendisi literatür ve Pratt tarihlerine dayanır. Negatiflerde sınıflandırıcının duyarlılığı 0,74 olduğundan zayıf müsilaj negatif sayılmış olabilir.
- **Çok yıllı negatifler dağılım kaymasıdır.** OY negatifleri 2017-2025'in çoğunlukla yaz-sonbahar aylarını kapsar; 2021'deki Pratt pozitifleri ilkbahardadır. Modeller bu nedenle mevsim bilgisini öğrenebilir (S1 post-hoc kontrol bunun onset için gerçekleştiğini gösterir). Taban oranı hizalaması (sabit logit kayması) bu kaymayı gidermez.
- **Meteoroloji kaynağı değişti** (Open-Meteo kotası → NASA POWER MERRA-2, bölüm 24.8). MERRA-2 ızgarası kaba (0,5°×0,625°); ERA5 ile 3 günlük rüzgâr korelasyonu 0,81, tur 1-4'ün GSOD istasyon rüzgârıyla farkı da vardır (C0 istasyon rüzgârı kullanır, C1-C7 yeniden analiz). Hava sıcaklığı/basınç değişimi (G2) yalnız 2021 dışı yıllara aktarılabilir olduğu ölçüde kullanıldı.
- **Klorofil** 4 km ve bulut nedeniyle seyrektir (kıyıya yakın hücrelerde eksik, ortalama t-7..t-1).
- **Literatür olayları ay düzeyindedir** (gün ve mekân bilinmez); karşılaştırma ayları "raporlanmış olay yok" aylarıdır, belgelenmiş yokluk değildir.
- **Kalıcılık tabanı** yalnız son 21 günde etiketi olan 228 satırda hesaplanabilir (modeller 297 satırda); iki ölçüt aynı satır kümesinde değildir. Aynı gün tespiti "uyarı" değildir.
- **Doğrulanmadı:** modelin bugünkü ya da gelecek bir olayda çalışacağı; Adriyatik'e aktarım; herhangi bir ek müsilaj olayı (2017-2025 Marmara taramasında 2021 dışı hiçbir doğrulanmış pozitif çıkmadı); gerçek zamanlı kullanım; pH/azot/fosfat/oksijen (bu veriler hâlâ yok). Open-Meteo kotası ve Copernicus Marine ERDDAP erişilemezliği (iki denemede bağlantı kurulamadı) bu oturumda ek veri almayı engelledi.
- Sayfa yalnızca ekiplere haber verir; denize madde bırakmaz; önleme iddiası yoktur.

## 27. Tur 5 değerlendirme anlatısı ve yeniden üretim
**Ne yapıldı.** Altı yol önceden kayıtlı kurallarla denendi: (A) Sentinel-2'den etiket genişletme: açık COG arşivi, 2 364 sahne/951 tarih/15 087 hücre-gün (2017-2025); (B) literatür olayları: 2007-2008 Marmara olayından 4 olay ayı (2021 ve 2025 ayları karşılaştırmadan dışlandı), ay düzeyinde; (C) çok olaylı doğrulama: Marmara 2021 ve Adriyatik 2024; (D) proxy ön-eğitim: MODIS klorofil bloom rejimi; (E) model aileleri: L2 lojistik, HGB; (F) kural tabanlı rejim uyarısı ve kalibrasyon. Her adım, sonuç görülmeden önce ayrı commit'lerle kayıt altına alındı (357c736 A kaydı, 8791d1b B kaydı); eşik, aday ve hüküm sonuçtan sonra değiştirilmedi; her aday raporlandı.

**Kanıtlanan.**
- Sentinel-2 L2A açık verisinden Marmara için piksel sınıflandırıcısı, görülmemiş 4 döşeme-tarihte F1 0,62 [0,54; 0,69] verdi (eşik 0,60'ın nokta tahminiyle geçişi, sınırda). Bu, "Sentinel-2'den türetilmiş, sınıflandırıcı doğruluğu F1 0,62" olarak anılan bir etiket kaynağı sağlar.
- Çok yıllı (2017-2025) güvenilir negatif örnek (6 378 hücre-gün) ve 2021 için 937 hücre-günlük türetilmiş etiket elde edildi.
- Tek bir ürün hatasının (arşivde sahne başına değişen DN ofseti) sınıflandırıcıyı bozacağı bulundu ve sahne başına veriden saptamayla giderildi.
- Referans model (C0) yeniden üretildi (AUC 0,590 = Python = JS) ve bütün adaylar aynı protokolde kıyaslandı.

**Kanıtlanmayan.**
- Yerel modelin iyileştiği: hiçbir aday önceden yazılmış iyileşme kuralını geçmedi (en iyi C2: ΔAUC +0,048 [−0,118; +0,270], eşik +0,05 ve alt sınır > 0). Model.json değişmedi.
- Modelin bir tabandan üstün olduğu: kalıcılık tabanı (AUC 0,70 [0,64; 0,76], 228 satır) nokta tahminle tüm adaylardan yüksektir; iklimatoloji ve kural tabanlarına karşı da üstünlük gösterilemedi.
- Başka bir olaya aktarım (Marmara → Adriyatik AUC 0,44-0,52); onset becerisi (post-hoc mevsim kontrolü onset AUC'sini mevsimsellikle açıkladı); literatür aylarında olay düzeyi beceri (yalnız zayıf, tek olay dönemine bağlı bir ipucu); proxy ön-eğitimin katkısı; kural tabanlı uyarının yararı (lift 1,12-1,26, FAR 0,75-0,78); kalibre edilmiş olasılık.
- Sınıflandırıcının Adriyatik'te çalıştığı (F1 0,58 < 0,60).
- 2021 dışı hiçbir yılda doğrulanmış müsilaj olayı (taramada çıkan pencere dışı pozitiflerin denetlenen kesitleri müsilaj benzeri değildi).

**Sonraki ölçümler (öncelik sırasıyla).**
1. En az 5-10 bağımsız olay için gözle ya da el maskesiyle etiketlenmiş müsilaj haritaları (2007-2008, 2025, diğer denizler); olay-kümeli aralık ancak o zaman hesaplanabilir.
2. Türetilmiş etiketin bağımsız insan denetimi (en az 300 kesit, uzman gözü, çok gözlemcili); sınıflandırıcıyı daha çok el maskesiyle yeniden eğitme.
3. Gerçek ileri doğrulama: modeli ve kuralı şimdiden dondurmak (commit ile), 2027 sezonunda Sentinel-2'den türetilmiş etiketler ve gözle denetimle sınamak.
4. Mevsimselliği kontrol eden onset testi: en az 30 onset ve ≥ 3 olay; aynı takvim ayı içinde karşılaştırma.
5. Yerinde ölçüm (pH, nitrat, fosfat, çözünmüş oksijen, klorofil) için kurumlarla veri paylaşımı veya şamandıra; kimya hiçbir modelde yok.
6. Kalıcılık tabanını geçmek için, son etiketten bağımsız (gözlenmemiş günler için) ileri tahmin metriği.

**Yeniden üretim.** Bağımlılıklar: pandas, numpy, scikit-learn, netCDF4, pyproj, shapely, scipy, Pillow, Playwright (yalnız sayfa kontrolü). Hepsi `python3 -I` ile çalıştırılır; ham klasörler `HAM4`, `HAM5`, `S2ONBELLEK`, `SU_MASKE` ortam değişkenleriyle verilir. Sıra: `scripts/31_su_maskesi.py` → `32_s2_siniflandirici.py` (tek seferlik doğrulama) → `33_s2_tarama.py` (döşeme başına; saatler sürer) → `38_turetilmis_etiket.py` → `44_etiket_denetim.py` ve `39_denetim_montaj.py` (denetim örneği) → `34_indir_tur5.py oisst chl power` → `35_ozellikler_tur5.py` → `36_edebiyat_olaylari.py` → `41_cok_olay.py` (~12 dk; `SMOKE=1` yalnız kod denemesi) → `45_onset_mevsim_kontrol.py` (post-hoc) → `43_sayfa_tur5.py` → `27_katalog.py`, `28_sayfa_tur4.py` → `08_replay.py` (sayfaya gömer) → `node scripts/test_model.js`. Önceden kayıtlar: bölüm 22 (A) ve 24 (B).
