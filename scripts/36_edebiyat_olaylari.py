"""Tur 5 B yolu: literatür olayları (açık erişim, CC BY 4.0, kaynak metni OKUNARAK; alıntılar aşağıda). Yalnızca tarihli aralık veren ifadeler kaydedilir; sınırlar AY düzeyindedir (gün düzeyi değil).
Çıktı: data/edebiyat_olaylari.json. Ham PDF'ler HAM5/zenodo_<kayıt>/ altında (depoya konmaz); SHA-256 buradan hesaplanır."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import VERI, sha256
HAM5 = os.environ.get("HAM5", "/tmp/claude-0/-home-user-MaviKalkanSim/b29f5572-d255-58b5-856d-61099332c843/scratchpad/veri_ham5")
HAM4 = os.environ.get("HAM4", "/tmp/claude-0/-home-user-MaviKalkanSim/b29f5572-d255-58b5-856d-61099332c843/scratchpad/veri_ham4")
KAYNAK = {
 "isinibilir2015": {"ad": "Işınıbilir Okyar ve ark. 2015, Turk J Zool 39, zooplankton 2008 müsilaj olayı (Marmara KD)", "doi": "10.3906/zoo-1308-11", "zenodo": "13193408", "lisans": "CC BY 4.0", "dosya": os.path.join(HAM5, "zenodo_13193408", "13193408.pdf")},
 "han36": {"ad": "UNESCO Harmful Algae News No. 36 (2008), 'Mucilage event associated with diatoms and dinoflagellates in Sea of Marmara, Turkey'", "doi": "10.5281/zenodo.7562301", "zenodo": "7562301", "lisans": "CC BY 4.0", "dosya": os.path.join(HAM5, "zenodo_7562301", "7562301.pdf")},
 "han79": {"ad": "Hadjal, Hu, Barnes 2025, Harmful Algae News No. 79, 'Will 2025 witness another extensive mucilage outbreak in the Marmara Sea?'", "doi": "10.5281/zenodo.15632998", "zenodo": "15632998", "lisans": "CC BY 4.0", "dosya": os.path.join(HAM5, "zenodo_15632998", "han79_12_13.pdf")},
 "han77": {"ad": "Totti & Ubaldi 2024, Harmful Algae News No. 77, 'Mucilage appearance in the Adriatic Sea during summer 2024'", "doi": "10.5281/zenodo.14363935", "zenodo": "14363935", "lisans": "CC BY 4.0", "dosya": os.path.join(HAM4, "zenodo_14363935", "han77.pdf")},
}
OLAY = [
 {"id": "M2007", "bolge": "Marmara", "baslangic": "2007-10", "bitis": None, "cozunurluk": "ay (başlangıç); bitiş belirtilmemiş ('birkaç ay sürdü')", "kaynak": ["isinibilir2015", "han36", "han79"], "etiket_olarak_kullanilir": "yalnız başlangıç ayı (Ekim 2007) ve 'Ekim 2007-Ocak 2008 arası birkaç ay' için ay düzeyi; kesin bitiş yok",
  "alinti": ["\"Mucilage aggregates were first observed in the Marmara Sea in October 2007 (Aktan et al., 2008). According to fishermen and local inhabitants, this was widely observed all over the Marmara Sea. The event lasted for several months, and the aggregates were observed throughout the water column.\" (Işınıbilir Okyar ve ark. 2015, Tartışma)",
            "\"The first mucilage was observed in mid-autumn 2007 along the northeastern part of Marmara Sea with temperatures 18.4±1.0 °C. It extended from Izmit Bay to the Dardanelles during the calm weather period\" (HAN 36, 2008)",
            "\"...notably in October 2007 and 2008\" (HAN 79, 2025)"]},
 {"id": "M2008a", "bolge": "Marmara", "baslangic": "2008-01", "bitis": "2008-01", "cozunurluk": "ay", "kaynak": ["isinibilir2015"], "etiket_olarak_kullanilir": "Ocak 2008 (İzmit ve Erdek Körfezi); ay düzeyi",
  "alinti": ["\"In January 2008, a second formation was observed in the Marmara Sea (especially at İzmit and in Erdek Bay).\" (Işınıbilir Okyar ve ark. 2015)"]},
 {"id": "M2008b", "bolge": "Marmara", "baslangic": "2008-10", "bitis": "2008-11", "cozunurluk": "ay", "kaynak": ["isinibilir2015", "han79"], "etiket_olarak_kullanilir": "Ekim-Kasım 2008; ay düzeyi",
  "alinti": ["\"In October–November 2008, a third mucilage aggregation was observed in the Marmara Sea.\" (Işınıbilir Okyar ve ark. 2015)", "\"...notably in October 2007 and 2008\" (HAN 79, 2025)"]},
 {"id": "M2021", "bolge": "Marmara", "baslangic": "2020-12 (su sütunu, Çanakkale Boğazı); 2021-03 (yüzey)", "bitis": "2021-06", "cozunurluk": "ay; tepe ~2021-05-04 (MODIS)", "kaynak": ["han79"], "etiket_olarak_kullanilir": "Marmara geneli Mart-Haziran 2021; gün düzeyi etiket zaten Pratt/el maskesi/türetilmiş etiketlerdedir",
  "alinti": ["\"Mucilage presence was initially reported in the water column in the Dardanelles Strait ... from December 2020 to March 2021. Large surface aggregations were also observed at this location in satellite imagery, starting in March 2021 ... Satellite observations show peak mucilage abundance around 4 May 2021 ..., with the event ending in June.\" (HAN 79)", "\"...the 2021 event represented a temporal (presence across ~three months) and a spatial (covered almost the entire region) record for the Marmara Sea\" (HAN 79)"]},
 {"id": "M2025", "bolge": "Marmara (Çanakkale Boğazı ve Gemlik)", "baslangic": "2024-12 (su sütunu, Çanakkale Boğazı)", "bitis": "2025-04 (21 Nisan 2025 yüzey görüntüsü; olay sürüyor olabilir)", "cozunurluk": "ay / tek tarih (2025-04-21)", "kaynak": ["han79"], "etiket_olarak_kullanilir": "yalnız 2025-04-21'de Çanakkale Boğazı ve Gemlik yakınında küçük yüzey birikimleri (Sentinel-2); Marmara geneli salgın değil",
  "alinti": ["\"For the current bloom, mucilage presence inside the water column was reported in December 2024 in the Dardanelles Strait ... and surface features were visible using satellite data covering the Strait in April 2025\"", "\"Additional satellite data collected on 21 April 2025 ... also show small mucilage features in the southeast of the Marmara Sea, near the city of Gemlik\" (HAN 79)"]},
 {"id": "A2024", "bolge": "Kuzey Adriyatik", "baslangic": "2024-06", "bitis": "2024-08/09 ('yaklaşık üç ay')", "cozunurluk": "ay", "kaynak": ["han77"], "etiket_olarak_kullanilir": "yalnız olayın varlığı; gün düzeyi etiket: germanasergi yamaları (tur 4)",
  "alinti": ["Haziran 2024'te Rovinj yakınında başladı, Trieste körfezi, Venedik lagünü, Emilia-Romagna ve Marche kıyılarından Apulia'ya yayıldı, yaklaşık üç ay sürdü (Totti & Ubaldi 2024; tur 4 raporu bölüm 17)"]},
]
NOT = ["Kaynaklarda Adriyatik 1988-2004 / Tireniyen / Ege olayları için tarihli aralık (başlangıç-bitiş) veren, açık erişimli (CC BY) bir kaynak metni bulunamadı: HAN 36 yalnız 'Adriyatik'te 1800'den beri dönemsel, 1990'larda büyük olaylar' der (yıl-ay yok). Bu nedenle bu olaylar etiket olarak KULLANILMADI.",
       "Ay düzeyindeki etiketlerin sınırı: olayın o ay içinde herhangi bir gün görüldüğü anlamına gelir; gün düzeyi başlangıç/bitiş ve mekânsal kapsam bilinmez. Etiketlenmemiş aylar 'müsilaj yok' DEĞİL, 'bilinmiyor'dur (raporlanmamış küçük olaylar olabilir).",
       "HAN 79 Fig. 2 (Gökçeada, Şubat 2025) deniz tabanındaki müsilajı gösterir; Marmara yüzey olayı etiketi olarak kullanılmadı."]
for k, v in KAYNAK.items(): v["sha256"] = sha256(v["dosya"]) if os.path.exists(v["dosya"]) else None; v["dosya"] = os.path.basename(v["dosya"])
json.dump({"erisim": "2026-12-03", "kaynaklar": KAYNAK, "olaylar": OLAY, "notlar": NOT}, open(os.path.join(VERI, "edebiyat_olaylari.json"), "w"), ensure_ascii=False, indent=1)
print({k: (v["sha256"] or "YOK")[:12] for k, v in KAYNAK.items()})
