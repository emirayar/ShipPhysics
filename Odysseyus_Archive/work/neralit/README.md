# Neralit — pembe-kırmızı bağımsız maden v02

Güncel dosya: `Odysseyus_Neralit_Mineral_v02.blend`.
Önizleme: `previews/Neralit_Rose_Mineral_v02.png`.

Kullanıcının son yönlendirmesine göre v02 yalnızca maden geometrisi içerir; kaya, kabuk veya kaide modellere bağlı değildir. Oyun içindeki kayalara ayrıca yerleştirilmek üzere hazırlanmıştır. Renkler gül pembesi, kızıl ve koyu şarap kırmızısıdır.

Altı form: prizmatik küme, yassı yelpaze, iri tek kristal, radyal rozet, kırık mineral parçaları ve asimetrik dallanan kristaller. Her biri `NERALIT - mineral only` altında ayrı mesh ve koleksiyondur. `STUDIO` yalnızca sunum zemini, etiketler, ışıklar ve kamerayı içerir; v02'de sunum kaidesi de yoktur.

Üretim: `build_neralit_v02.py` aynı klasördeki v01 betiğinin geometri ve sunum yardımcılarını kullanır. Yeni Blender sürecinde `--background --factory-startup --python build_neralit_v02.py` ile çalıştırılır. Geometri raporu `model_inventory_v02.json` dosyasındadır. Blender prosedürel materyalleri kullanılır; Unity aktarımı ve materyal bake işlemi yapılmamıştır. UV'ler düzlemsel tekrar koordinatlarıdır. Meshler kapalı fakat kesişebilen ayrı adalar içerir. Form ve renk, oyun içi saflık derecesi belirlemez.

## Önceki çalışma v01

Odysseyus için gri-mavi hidrotermal kurgu mineralinin altı farklı oluşum biçimi.

- `Odysseyus_Neralit_Study_v01.blend`: altı ayrı model, materyaller, karşılaştırma sahnesi.
- `previews/Neralit_Six_Formations.png`: Blender kamera renderı.
- `model_inventory.json`: boyut, üçgen ve geometri kontrolü.
- `build_neralit.py`: sabit rastgelelik tohumu ile yeniden üretim betiği. Yalnızca yeni bir arka plan Blender sürecinde `--factory-startup` ile çalıştırılır.

| Model | Biçim |
| --- | --- |
| NER_01_Prismatic_Cluster | Kaya üzerinde farklı yönlerde büyüyen kalın kristaller |
| NER_02_Tabular_Fan | İnce, yassı kristallerden yelpaze |
| NER_03_Hydrothermal_Vein | İki kaya omzu arasında kristalli damar ve demir renkli ayrışma |
| NER_04_Crystal_Vug | İç yüzeyine kristaller büyümüş açık kaya boşluğu |
| NER_05_Weathered_Nodules | Koyu kabuklu, aşınmış parçalar ve taze kırık yüzeyler |
| NER_06_Branching_Aggregate | Dallanan, birbirine geçmiş kristal oluşumu |

Modeller `NERALIT - six formations` altında ayrı koleksiyonlarda, her biri tek mesh ve Asset Browser varlığıdır. Kristal parçaları mesh içinde ayrı bağlı adalar olarak düzenlenebilir. `STUDIO - presentation only` ışık, etiket ve kaideleri içerir.

Malzemeler Blender prosedürel düğümlerini kullanır; harici doku bağımlılığı yoktur. Emisyon kullanılmaz. UV'ler tekrarlı düzlemsel koordinatlardır; atlas/lightmap açılımı değildir. Bu paket biçim araştırmasıdır: Unity için materyal dönüşümü, bake, LOD ve dışa aktarma yapılmamıştır. Görünüm saflık sınıfını belirlemez; oyun içi saflık laboratuvar analizinden gelmelidir.

Sahne metre birimindedir; karşılaştırma modelleri yaklaşık 1–2 m genişlikte hazırlanmıştır. Numune veya küçük tortu parçaları için oyun ölçeği ayrıca belirlenebilir. Her modelin orijini taban merkezindedir. Kapalı mesh adaları birbirleriyle kesişebilir; modeller birleşik su geçirmez katı olarak boolean birleştirilmemiştir.
