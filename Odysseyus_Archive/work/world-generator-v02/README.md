# Neralit physical world — v02

Ana dosya: `Neralit_World_v02.blend`. Birim metre; deniz seviyesi Z=0; derinlik negatif Z.

## Dosyayı açınca

Dosya **02 / LOWER living mineral garden** sahnesinde, tabana yakın kamerayla açılır. Bitki, mercan ve Neralit modelleri görünür durumdadır. Üst çubuktaki Scene seçicisinden:

- **00 / WORLD 10km / geological structure**: 100 adet 1×1 km cell; hafif genel jeoloji. Kesit görünümünde ön çeyreğin üst/orta yüzeyleri gizlidir; geometri silinmemiştir.
- **01 / UPPER cold shelf**: aynı seed ve dünya koordinatlarından üretilen 240×240 m, 1 m örnekleme aralıklı üst habitat ve 1,2 km çevresi. Seyrek yaşam, soğuk sediment.
- **02 / LOWER living mineral garden**: aynı dünya alanlarının ayrıntılı alt habitat örneği; kümelenmiş canlılar, değişken boşluklar ve jeolojik maskeyle yerleşen mineral.

Yakın sahneler tam dünyadaki aynı koordinatların ayrıntı incelemeleridir. Aynı anda üst üste çizilmez; kilometrelik önizlemede metre ölçeğindeki canlıları aramayı gerektirmez. Su hacmi renderda açıktır, düzenleme görünümünde gizlidir. Kamera ışıkları görünüş incelemesi içindir; okyanusun fiziksel ışık taşınım simülasyonu değildir.

`Upper_Immersive.png` ve `Lower_Immersive.png` gerçek Blender renderlarıdır.

## Üretim mimarisi

Hibrit sistem: Python/NumPy global jeolojik alanı ve gerçek boşluk topolojisini hesaplar; Geometry Nodes mevcut modelleri yüzey maskelerine göre canlı olarak instance eder. Sadece node isimlerinden oluşan bir maket değildir, fakat seed değişince bütün jeolojiyi tek modifier içinde anında hesaplayan saf Geometry Nodes sistemi de değildir.

- `fields.py`: yeni v02 dünya kuralları. Buzul yönündeki üst sırtlar; değişken kalınlıklı orta kaya kökleri; bükülen riftler; dallanan mağaralar; alt kanyon/trench ve hidrotermal yükseltiler.
- `kernel.py`: seed kontrollü noise, Voronoi, fay uzaklığı ve kaynaklı marching-tetrahedra sayısal araçları.
- `library.py`: mevcut asset dosyalarının alınması, LOD türetilmesi, geometri/named-attribute ve Geometry Nodes yardımcıları.
- `build.py`: dünyayı ve iki yakın habitatı yeni Blender sürecinde kurar.
- `controls.py`: Neralit paneli, seed üretimi ve cell export.
- `validate.py`: gerçek dosyada sınır, seed, biyom, instance ve export kontrolleri.

WORLD_GENERATOR alt grupları Terrain, Geological, Fault, Cave, Biome, Hydrothermal, Landmark ve Cell alanlarını taşır; Coral / Plant / Rock / Neralit grupları gerçek Collection Info → yüzey dağılımı → varyasyon seçimi → normal yönelimi → ölçek/dönüş → instance hattıdır. Topoloji Python önbelleğindedir. Geometriyi değiştiren global parametreler yeniden üretim gerektirir; modifier üzerindeki Coral/Plant/Rock/Neralit Density ve Viewport Scatter canlıdır.

Macro rezerv alanı yaklaşık 1,35 km; habitat kümeleri yaklaşık 45 m; mikro kümeler yaklaşık 5 m alanlarından gelir. Biyom ağırlıkları normalize edilir ve keskin kimlik sınırları yerine karıştırılır. Neralit derinlik, fay, ana kaya, jeolojik aktivite, sıcaklık, hidrotermal etki ve noise çarpımından; kristal yerleşimi deforme eğimli mineral bantlarından örneklenir. Üst/alt yaşam farkı ayrı derinlik ağırlığıyla korunur. Bu bantlar mineral yerleşim maskesidir; ayrıntılı kapalı hacim halinde kesintisiz Neralit cevher gövdesi üretilmez.

## Mevcut modeller

`asset_bindings.json` kaynak dosyalarını ve nesneleri listeler. Üst raf v02, alt bahçe v01, çalı v02 ve pembe-kırmızı Neralit v02 modelleri kullanılır. Modeller yeniden yapılmaz. Kaya girdisi mevcut üst raf yerleşim çalışmasındaki kayadır; bir kaya varyasyonu bulunduğu için şekil çeşitliliği bu kategoride diğerlerinden daha sınırlıdır. Bitki, mercan ve mineralde çoklu modeller ve açık seed kontrollü varyasyon seçimi vardır.

INPUT koleksiyonları dünya sahnesine doğrudan bağlanmaz; Geometry Nodes girdisidir. Yakın inceleme LOD1 kaynakları kullanır. LOD0/1/2/3 kaynak kopyaları saklanır. Default dünya yoğunluğu bilerek düşük bir önizlemedir; yakın sahnelerde canlı maskeler tam yoğunlukta değerlendirilir.

## Kullanım

Blender Text Editor içinde `controls.py` seçip **Alt-P** ile çalıştırın. 3D View → N → **Neralit** paneli açılır. Yoğunluk düğmesi açık habitatı günceller. Başka seed oluşturma mevcut açık sahneyi değiştirmeden `seeds/<seed>/` altında yeni dosya üretir; durum `build.log` içindedir. Seed, arazi ve dağılım için ortaktır; sadece GN Seed değerini değiştirmek mevcut jeolojiyi yeniden kurmaz.

Terminalde yeniden üretim:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python build.py -- --world --render --seed 849231
```

Komutu bu klasörde çalıştırın. `--output` ayrı çıktı klasörü alır. Geological/Fault/Cave/Hydrothermal ve biyolojik çarpanlar `Config` üzerinden kodla kontrol edilir. Dünya boyutu bu sürümde istenen 10 km ve 100 cell olarak sabittir.

## Cell / Unity export

Panelden cell ve LOD seçilir. Örnek: `exports/CELL_04_05/LOD0`…`LOD3`.

- `cell.blend`: bağımsız düzenlenebilir jeoloji, GN ve bağlı asset verileri.
- `terrain.fbx`: üç katmanın arazi meshleri, metre ve Unity Y-up yön dönüşümü. Instance'lar bu FBX'e realize edilmez.
- `placements.json`: hangi kaynak assetin hangi dünya matrisiyle yerleştiği. Matrisler **Blender Z-up** koordinatlarındadır; Unity import tarafında eksen dönüşümü gerekir.
- `metadata.json`: cell, seed, baskın biyom, derinlik aralığı, Neralit/jeoloji/fay/mağara/yaşam yoğunlukları.
- `exports/prototypes`: yerleşim manifestlerinin işaret ettiği mevcut model FBX'leri.

LOD0/1/2/3 jeoloji örnekleme aralığı 25/50/100/200 metredir. Metre ölçeğindeki yakın habitat ayrı 1 m örnekleme kullanır. Aynı LOD komşuları ortak koordinatlarla dikişsizdir. Karışık LOD sınırları için geçiş meshleri/skirts bu sürümde yoktur; komşu cell'leri aynı jeoloji LOD'unda kullanın. 25 m'den küçük topolojik detayların cell exportunda korunması garanti edilmez. LOD seviyelerinde yüzey triangülasyonu değiştiği için instance noktaları da yeniden örneklenir; oyun sırasında sabit instance seti için LOD0 manifestini kullanın.

Unity projesine kurulum veya render-pipeline materyal dönüşümü yapılmamıştır. Blender prosedürel kaya shaderını birebir aktarmak için materyal bake/Unity shader eşlemesi gerekir. FBX ve instance manifestleri çevre aktarım girdileridir.

Gameplay, ekonomi, görev, oyuncu, araç veya progression sistemi yoktur.
