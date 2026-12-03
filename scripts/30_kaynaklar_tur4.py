"""data/KAYNAKLAR.md'ye 'TUR 4' bölümünü yazar (varsa yenisiyle değiştirir). Dosya sayıları, bayt toplamları ve SHA-256 özetleri data/sha256_tur4.json'dan hesaplanır
(özet = dosya yollarına göre sıralı SHA-256 değerlerinin birleşiminin SHA-256'sı; tek dosyada kendi SHA-256'sıdır; dosya başına değerler data/sha256_tur4.json içindedir)."""
import os, sys, json, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import VERI
S = json.load(open(os.path.join(VERI, "sha256_tur4.json"))); S = {k: v for k, v in S.items() if v["dosyalar"]}; json.dump(S, open(os.path.join(VERI, "sha256_tur4.json"), "w"), indent=1, ensure_ascii=False)
def ozet(k):
    f = S[k]["dosyalar"]; n = len(f); b = sum(x["bayt"] for x in f.values())
    h = list(f.values())[0]["sha256"] if n == 1 else hashlib.sha256("".join(f[p]["sha256"] for p in sorted(f)).encode()).hexdigest()
    return f"{n} dosya, {b/1e6:.1f} MB, SHA-256{'' if n == 1 else ' (özet)'} `{h}`"
oz = json.load(open(os.path.join(VERI, "ozellikler_tur4_ozet.json"))); ad = json.load(open(os.path.join(VERI, "adriyatik_etiket_ozet.json"))); xc = json.load(open(os.path.join(VERI, "etiket_capraz_kontrol.json")))
sec = f"""
## TUR 4 (erişim tarihi 2026-12-03; ham klasör `veri_ham4`, her indirme ayrı alt klasörde; dosya başına SHA-256 `data/sha256_tur4.json`; indirme `scripts/24_indir_tur4.py`, işleme `scripts/25_ozellikler_tur4.py`)
Veri paketlerinin tam listesi, lisansları ve kararları: `data/VERI_KATALOGU.md` (`data/veri_katalogu.json`; Zenodo/PANGAEA üstverisi `data/veri_katalogu_ustveri.json`).
### 18. Kuzey Adriyatik 2024 el etiketli yamalar (kullanıldı: yalnız ikinci olay deneyleri E2/E3)
- GitHub `germanasergi/mucilage-detection`, commit cf07976ef0401005dac4f48cdcb87e173a9ee98e (2026-01-21); `csv/patches_valid.csv`, `patches_final.csv`, `labels.csv`, `labels_corrected.csv` raw.githubusercontent.com'dan indirildi: {ozet('gh_germanasergi_mucilage-detection_cf07976')}. Lisans belirtilmemiş. Sentinel-2 L2A T32TQQ ve T32TQR, 16 tarih (1 Haz - 31 Tem 2024), 256x256 piksel yamalar (depo yazarının gözle etiketlemesi, `src/notebooks/labeling.ipynb`). Çıktı `data/adriyatik_hucre_gunluk.csv` ({ad['hucre_gun']} hücre-gün, {ad['pozitif_hucre_gun']} pozitif, {ad['hucre']} hücre; `scripts/23_adriyatik_etiket.py`); çelişen {ad['etiketi_celisen_atilan']} yama atıldı. Bağımsız olay doğrulaması: Totti & Ubaldi 2024, Harmful Algae News 77, doi:10.5281/zenodo.14363935 (CC BY 4.0): {ozet('zenodo_14363935_totti_ubaldi_han77')}.
### 19. Open-Meteo Historical Weather API, ERA5 (kullanıldı: aileler EW, ET, ER)
- https://archive-api.open-meteo.com/v1/archive, `models=era5`, saatlik UTC; rüzgâr hızı/yönü/hamle 10 m, sıcaklık 2 m, çiy noktası, yüzey ve deniz seviyesi basıncı, kısa dalga ışınım, yağış, bulut, bağıl nem. 22 Marmara + 20 Adriyatik hücre merkezi (ERA5 0,25° ızgara noktasına oturur; döndürülen enlem/boylam `era_grid_lat/lon` sütunlarında): {ozet('openmeteo_era5')}. Lisans: Open-Meteo CC BY 4.0, ticari olmayan kullanım; altta yatan Copernicus ERA5 lisansı (Contains modified Copernicus Climate Change Service information).
### 20. NASA POWER günlük nokta API (kullanıldı: aile AE, yalnız AOD_55)
- https://power.larc.nasa.gov/api/temporal/daily/point (community RE; ALLSKY_SFC_SW_DWN, CLRSKY_SFC_SW_DWN, T2M, WS10M, PRECTOTCORR, RH2M, PS, AOD_55); MERRA-2/SYN1deg kaynaklı. Aynı 42 nokta: {ozet('nasa_power')}. Lisans: NASA açık veri (atıf: NASA POWER). Kullanılan değişken yalnız AOD_55.
### 21. MUR SST v4.1 (kullanıldı: aile MU)
- NASA JPL; ERDDAP `jplMURSST41` (coastwatch.pfeg.noaa.gov), 0,01° günlük `analysed_sst`; Marmara kutusu 40,2-41,25 K, 26,8-30,2 D (2020-11-20…2021-08-31) ve Adriyatik kutusu 43,9-45,8 K, 12,0-13,3 D (2024-05-01…07-31): {ozet('erddap_mur_jplMURSST41')}. Lisans: NASA açık veri (PO.DAAC). Türetilen: hücre içi gradyan büyüklüğü (K/km) ve standart sapma.
### 22. Aqua MODIS R2022SQ günlük 4 km: klorofil-a, POC, Kd490, nFLH (kullanıldı: aileler CH, OP)
- ERDDAP `erdMH1chla1day_R2022SQ` (`chlor_a`), `erdMPOC1day_R2022SQ` (`poc`), `erdMH1kd4901day_R2022SQ` (`Kd_490`), `erdMH1cflh1day_R2022SQ` (`nflh`), NASA OBPG; iki olay kutusu: klorofil {ozet('erddap_chl_erdMH1chla1day_R2022SQ')}; POC {ozet('erddap_poc_erdMPOC1day_R2022SQ')}; Kd490 {ozet('erddap_kd490_erdMH1kd4901day_R2022SQ')}; nFLH {ozet('erddap_cflh_erdMH1cflh1day_R2022SQ')}. Lisans: NASA açık veri politikası.
### 23. ESA Ocean Colour CCI v6.0 günlük birleşik sensör (kullanıldı: aile CC)
- ERDDAP `pmlEsaCCI60OceanColorDaily` (Plymouth Marine Laboratory, ESA CCI), `chlor_a`, `adg_443`, `bbp_560`, 0,0417°: klorofil {ozet('erddap_ccichl_pmlEsaCCI60OceanColorDaily')}; adg_443 {ozet('erddap_cciadg_pmlEsaCCI60OceanColorDaily')}; bbp_560 {ozet('erddap_ccibbp_pmlEsaCCI60OceanColorDaily')}. Lisans: ESA CCI/EOCIS/C3S açık ve ücretsiz veri politikası (atıf: Ocean Colour Climate Change Initiative dataset, Version 6.0, ESA, https://climate.esa.int/en/projects/ocean-colour/).
### 24. NOAA PSL CPC küresel günlük yağış 2024 (kullanıldı: aile PR, Adriyatik)
- https://downloads.psl.noaa.gov/Datasets/cpc_global_precip/precip.2024.nc: {ozet('cpc_precip_2024')}. Adriyatik kutusu 43,8-46,5 K, 7,0-13,5 D kara hücreleri ortalaması. (2020-2021 dosyaları tur 3'te.)
### 25. NOAA OISST v2.1, Adriyatik 2024-05-01…07-31 (kullanıldı: aile O)
- AWS Açık Veri, aynı bucket (tur 1): {ozet('oisst_adr_2024')}.
### 26. Abacı vd. 2022 el etiketli maskeler (etiket çapraz kontrolü; eğitime girmedi)
- GitHub `MucilageDetection/mucilage_detection_spie22`, commit 58adfd877d7b84cbbbe0398165ec093e7d980795: `data/sentinel2/labels/*.png` (8 dosya) ve `mask/T35T??_WaterMask_20m.png` (2 dosya); SHA-256 `data/etiket_capraz_kontrol.json`. Tarihler: {', '.join(xc['tarihler_el_maskesi'])}. Sonuç: Pratt ile Spearman rho {xc['spearman_rho']:.2f} ({xc['hucre_gun_karsilastirma']} hücre-gün), 0,5 km² eşiğinde uyum %{100*xc['esik_0.5']['uyum']:.0f}. `scripts/29_etiket_capraz_kontrol.py`.
### 27. Katalogda incelenip kullanılmayanlar (ayrıntı `data/VERI_KATALOGU.md`)
Zenodo 22897105 (bloom taksonları Rrs; tablo {ozet('zenodo_22897105_bloom_taksonlari_tablo')}), Mendeley 222g3wvcb2 (dosya indirmesi S3 yönlendirmesinde engelli), PANGAEA 849264/849278/804038/804046/916129/846015/853605/964012/690568/683833 (zaman/alan uyuşmuyor), Dryad fqz612k0n, OBIS/GBIF Gonyaulax fragilis (seyrek varlık kaydı), SMOS SSS/VIIRS/DINEOF (coastwatch.noaa.gov yönlendirmesi engelli), Open-Meteo Marine (Marmara 2021 boş), Flood ve Air Quality API'leri (host engelli).
### Tur 4'te erişilemeyen sunucular
coastwatch.noaa.gov (ERDDAP yönlendirme hedefi), flood-api.open-meteo.com, air-quality-api.open-meteo.com, api.osf.io, api.figshare.com, jeodpp.jrc.ec.europa.eu, ghsl.jrc.ec.europa.eu, data.worldpop.org, sedac.ciesin.columbia.edu, www.eea.europa.eu, download.gebco.net, www.gebco.net, www.marineregions.org, land.copernicus.eu, www.emodnet-bathymetry.eu, www.emodnet-chemistry.eu, data.marine.copernicus.eu, cds.climate.copernicus.eu, urs.earthdata.nasa.gov, dataspace.copernicus.eu, www.kaggle.com, huggingface.co, journals.plos.org, pmc.ncbi.nlm.nih.gov, europepmc.org, api.crossref.org, api.openalex.org; 503 (bakım): www.ncei.noaa.gov/data/oceans (GLODAP), data.nodc.noaa.gov, mda.vliz.be, sdi.eea.europa.eu; GitHub API (repo uç noktaları) bu oturumda kapalı, raw.githubusercontent.com açık; data.mendeley.com dosya indirmeleri S3 hostuna yönlenir (engelli); oceancolor.gsfc.nasa.gov 444 döndürdü (tarayıcı kimliği taklit edilmedi).
"""
yol = os.path.join(VERI, "KAYNAKLAR.md"); s = open(yol, encoding="utf-8").read()
i = s.find("\n## TUR 4 ("); s = s[:i] if i >= 0 else s.rstrip("\n") + "\n"
open(yol, "w", encoding="utf-8").write(s.rstrip("\n") + "\n" + sec)
print("KAYNAKLAR.md tur 4 bölümü yazıldı;", len(sec), "karakter")
