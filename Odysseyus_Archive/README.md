# Odysseyus

Blender kaynak modelleri, varlık üretim betikleri, konseptler ve görsel kontrol çıktıları için çalışma klasörü. Bu klasör bir Unity projesi değildir; burada `Assets`, `Packages` ve `ProjectSettings` bulunmaz.

## Dosya rehberi

| Konum | İçerik |
| --- | --- |
| `research_vessel_blockout_v01.blend` | İlk gemi blok modeli |
| `research_vessel_blockout_v02_walkthrough.blend` | Gemi gezinme blok modeli |
| [work/sonar-device](work/sonar-device/) | Sonar v01/v02 Blender kaynakları, FBX, önizlemeler ve dışa aktarma betikleri |
| [work/neralit](work/neralit/README.md) | Altı Neralit oluşum modeli, Blender kaynağı ve karşılaştırma renderı |
| [work/macro-seafloor-v01](work/macro-seafloor-v01/README.md) | Aşama 01: 10×10 km makro deniz tabanı; canlı WORLD_SEED Geometry Nodes, derinlik haritası ve doğrulama |
| [work/macro-seafloor-v02](work/macro-seafloor-v02/README.md) | Mevcut tabanın güçlendirmesi: dik platolar/kanyonlar, üç açık geçiş ağzı ve TRANSITION_CANDIDATE haritası |
| [work/macro-seafloor-v03](work/macro-seafloor-v03/README.md) | İkincil jeoloji kaynakları ve önceki sakin bölge dağılımı |
| [work/macro-seafloor-v04](work/macro-seafloor-v04/README.md) | Önceki secondary kapsam denemesi; kullanıcı tarafından sonraki sürümde kaldırıldı |
| [work/macro-seafloor-v05](work/macro-seafloor-v05/README.md) | Geri alınan özel güneybatı oluşumu denemesi |
| [work/macro-seafloor-v06](work/macro-seafloor-v06/README.md) | Korunan doğal referans: eski makro oluşum mantığı, zorunlu sediment boşluğu kaldırılmış durumda |
| [work/macro-seafloor-v07](work/macro-seafloor-v07/README.md) | Geri alındı: hücresel dağılım eski doğallığı kaybettirdi; kullanılmamalı |
| [work/macro-seafloor-v08](work/macro-seafloor-v08/README.md) | Güncel: eski doğal biçimleri koruyan seed kontrollü yayılım; Regional Spread=0 ile V06 karşılaştırması |
| [work/upper-shelf-life](work/upper-shelf-life/README.md) | Üst raf canlıları v01, dokular ve 12 FBX |
| [work/upper-shelf-life/revision_v02](work/upper-shelf-life/revision_v02/README.md) | Kabuk kolonisi iyileştirmeleri ve v02 çıktıları |
| [work/seafloor-1km](work/seafloor-1km/) | Deniz tabanı genel görünüm ve tünel önizlemeleri |
| [outputs/concepts](outputs/concepts/) | Tarihe göre gruplandırılmış konsept görselleri |
| [outputs/previews/ship](outputs/previews/ship/) | Gemi, kamera ve köprü camı kontrolleri |
| [outputs/previews/hull](outputs/previews/hull/) | Gövde yüzey ve normal kontrolleri |
| [outputs/previews/water](outputs/previews/water/) | Su ve sualtı görüntüleri |
| [archive/blender-backups](archive/blender-backups/) | Önceki otomatik Blender yedekleri |
| [docs/maintenance](docs/maintenance/) | Düzenleme kayıtları ve dosya doğrulama envanteri |

`work/inspect_blend.py` açık Blender dosyasını inceleyen betiktir. `work/underwater-map-baseline.json` geçmiş bir Unity dosya hash envanteridir; güncel proje durumu olarak yorumlanmamalıdır.

## Çalışma düzeni

- Yeni model, betik, doku ve o modele ait dışa aktarmaları `work/<varlık-adı>/` altında birlikte tut.
- Genel ekran görüntülerini `outputs/previews/<konu>/`, konseptleri `outputs/concepts/<konu-tarih>/` içine kaydet.
- Kaynak modelleri ve anlamlı sürümleri koru. `.blend1` dosyaları otomatik yedeklerdir; temizlerken arşivle.
- Mevcut model paketlerinin yollarını değiştirmeden önce betiklerdeki mutlak yolları ve Blender kaynak bağlantılarını kontrol et. Kökteki iki Blender kaynağı bu düzenlemede yerinde bırakıldı.
- Üretim betiklerini çalıştırmadan önce paket README dosyasını oku; bazıları boş Blender sahnesi gerektirir.

13 Eylül 2026 düzenlemesi: [işlem kaydı](docs/maintenance/cleanup-2026-09-13.md).
