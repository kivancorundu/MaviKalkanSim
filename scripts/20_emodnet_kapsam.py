"""EMODnet Chemistry "European seas, DIVAnd 4D monthly analysis ... 1960/2023 v2024 [observations]" gözlem konumu listelerinden Marmara kapsamını sayar.
Bu listeler (ERDDAP @ erddap.emodnet.eu, oceanbrowser_opendap_*) analizde kullanılan gözlemlerin YALNIZCA zaman/enlem/boylam/derinliğini içerir (değer yok); amaç, EMODnet Chemistry'nin
birleştirilmiş veri setlerinde Marmara için 2015-2023 gözlemi olup olmadığını saptamaktır. Lisans notu (ERDDAP): serbest kullanım/dağıtım, garanti yok; atıf: EMODnet Chemistry (DG MARE, EASME/EMFF/2020/3.1.11 Lot 5).
Marmara kutusu: 40,2-41,2 K, 26,5-30,0 D. Akış halinde okunur (ham dosya saklanmaz). Çıktı: data/emodnet_gozlem_kapsam.json."""
import os, sys, json, csv, ssl, urllib.request, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
SETLER = {"DIN (nitrat+nitrit+amonyum)": "b600_1f93_4a8a", "fosfat": "b5af_c754_5058", "klorofil-a": "2fe6_fb7f_9405", "cozunmus_oksijen": "65a4_6bce_c857", "silikat": "0c83_3fe5_2760", "amonyum": "4bbe_6e20_612e"}
KUTU = {"marmara": (40.2, 41.2, 26.5, 30.0), "karadeniz_bati_tr_kiyi": (41.0, 42.5, 28.0, 31.0)}
if __name__ == "__main__":
    ctx = ssl.create_default_context(cafile="/root/.ccr/ca-bundle.crt")
    sonuc = {}
    for ad, kod in SETLER.items():
        url = f"https://erddap.emodnet.eu/erddap/griddap/oceanbrowser_opendap_{kod}.csv?obstime,obslat,obslon,obsdepth"
        yil = {k: collections.Counter() for k in KUTU}; toplam = collections.Counter(); n = 0
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client/1.0"}), context=ctx, timeout=600) as r:
            for i, satir in enumerate(csv.reader((l.decode("utf-8") for l in r))):
                if i < 2: continue
                _, t, la, lo, z = satir; la = float(la); lo = float(lo); y = t[:4]; n += 1; toplam[y] += 1
                for k, (a, b, c, d) in KUTU.items():
                    if a <= la <= b and c <= lo <= d: yil[k][y] += 1
        sonuc[ad] = {"erddap_veri_seti": f"oceanbrowser_opendap_{kod}", "toplam_gozlem": n, "toplam_2015_2023": int(sum(v for y, v in toplam.items() if "2015" <= y <= "2023")),
                     "kutular": {k: {"toplam": int(sum(v.values())), "yillik_2013_2023": {y: int(v[y]) for y in sorted(v) if "2013" <= y <= "2023"}} for k, v in yil.items()}}
        print(ad, n, {k: sonuc[ad]["kutular"][k]["yillik_2013_2023"] for k in KUTU}, flush=True)
    json.dump({"kutu_tanimi": {k: {"enlem": [a, b], "boylam": [c, d]} for k, (a, b, c, d) in KUTU.items()}, "erisim_tarihi": "2026-12-02", "veri_setleri": sonuc},
              open(os.path.join(VERI, "emodnet_gozlem_kapsam.json"), "w"), ensure_ascii=False, indent=1)
