#!/bin/bash
# Tur 3 ham veri indirme komutları (erişim tarihi 2026-12-02). Ham dosyalar $HAM3 altında, her indirme kendi klasöründe; depoya konmaz.
# Kullanım: HAM3=/yol/veri_ham3 bash scripts/15_indir_tur3.sh   (bir sunucu reddederse ~30 sn bekleyip yeniden dene; proxy'yi atlama)
set -u
HAM3=${HAM3:?HAM3 ortam değişkeni gerekli}
E=https://coastwatch.pfeg.noaa.gov/erddap/griddap
mkdir -p "$HAM3"/{ccmp_31,modis_chla_1day,cpc_precip,pangaea_964633,pangaea_963988,pangaea_963977,pangaea_991564,zenodo_13224761,zenodo_15100739}
# 1) RSS CCMP V3.1 6 saatlik 10 m rüzgâr hızı (ws), 0,25 derece, CC BY 4.0 (ERDDAP ccmp_31); Marmara kutusu
for m in "2020-11-20T00:00:00Z 2020-12-31T18:00:00Z a" "2021-01-01T00:00:00Z 2021-03-31T18:00:00Z b" "2021-04-01T00:00:00Z 2021-06-30T18:00:00Z c" "2021-07-01T00:00:00Z 2021-09-01T18:00:00Z d"; do set -- $m
  curl -s --retry 3 --retry-delay 5 -m 300 "$E/ccmp_31.csv?ws%5B($1):1:($2)%5D%5B(39.875):1:(41.125)%5D%5B(26.875):1:(30.125)%5D" -o "$HAM3/ccmp_31/ws_$3.csv"; done
# 2) NASA/NOAA SWFSC ERD: Aqua MODIS günlük klorofil-a 4 km (erdMH1chla1day, bilim kalitesi 2003-2022); Marmara kutusu
for m in "2020-11-20 2020-12-31 1" "2021-01-01 2021-02-28 2" "2021-03-01 2021-04-30 3" "2021-05-01 2021-06-30 4" "2021-07-01 2021-08-31 5"; do set -- $m
  curl -s --retry 3 --retry-delay 5 -m 400 "$E/erdMH1chla1day.nc?chlorophyll%5B($1T00:00:00Z):1:($2T23:59:59Z)%5D%5B(41.25):1:(40.2)%5D%5B(26.8):1:(30.2)%5D" -o "$HAM3/modis_chla_1day/chla_$3.nc"; done
# 3) NOAA PSL CPC Global Unified Gauge-Based Analysis of Daily Precipitation (0,5 derece, günlük; 2021 dosyası 60 MB)
for y in 2020 2021; do curl -s --retry 3 -m 300 "https://downloads.psl.noaa.gov/Datasets/cpc_global_precip/precip.$y.nc" -o "$HAM3/cpc_precip/precip.$y.nc"; done
# 4) PANGAEA (CC BY 4.0): PHYCOB 2021 besin/pH/DO (964633), klorofil+besin (963988), fiziksel (963977), ASTRA Eylül 2025 CTD+besin (991564)
for id in 964633 963988 963977 991564; do curl -s -m 120 -L "https://doi.pangaea.de/10.1594/PANGAEA.$id?format=textfile" -o "$HAM3/pangaea_$id/data.txt"; done
# 5) Zenodo: Karadurmuş & Sarı 2022 (CC BY 4.0) ve TÜBİTAK BRIDGE-BS 2022-2024 CTD+besin (CC BY 4.0)
curl -s -m 120 -L "https://zenodo.org/records/13224761/files/source.pdf?download=1" -o "$HAM3/zenodo_13224761/source.pdf"
curl -s -m 120 -L "https://zenodo.org/records/15100739/files/TUBITAK_CRUISE_DATA_2022-2024.xlsx?download=1" -o "$HAM3/zenodo_15100739/data.xlsx"
pdftotext -layout "$HAM3/zenodo_13224761/source.pdf" "$HAM3/zenodo_13224761/text.txt"
