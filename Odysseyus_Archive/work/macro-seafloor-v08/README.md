# V08 — doğal makro oluşumların seed ile yayılması

V07'nin hücresel dağılımı kullanılmaz. V06'daki doğal plato, masif, basamak, dallanan vadi, hendek, çanak ve kaya yüzeyi hesapları korunur. `revise_macro.py` içindeki eski `strengthen` fonksiyonu `_strengthen_kernel` adıyla aynı biçim hesaplarını tutar; eklenen Coverage çıkışı yalnız oluşumların etki alanını bildirir.

`../macro-seafloor-v02/distribute_macro.py`, bu aynı jeolojik bölge üreticisini seed'e bağlı dönüş, kayma ve eksen ölçekleriyle iki ek yönde değerlendirir. Önceden güçlü ana jeoloji olan noktalara müdahale edilmez. Boş alanların dolgusu ayrı yerleştirilmiş mesh veya sol alta sabitlenmiş bir yapı değildir; WORLD_SEED ile yerleşimi değişen aynı ana generator hesaplarıdır. Tek MACRO_SEAFLOOR mesh'i korunur.

**Regional Spread** 1 iken dağılım genişletilir; 0 iken tam V06 doğal referans geometriye dönülür. Diğer kontroller korunur. Secondary sistemi ve Voronoi/hücresel dağılım yoktur. Geçiş ağızları eski ana sistemdeki seyrek konumlarını korur; dağıtılan ek bölgeler yeni geçiş ağzı oluşturmaz.

Kaynaklar: `../macro-seafloor-v01/build_macro.py` (değişmedi), `../macro-seafloor-v02/revise_macro.py` ve `../macro-seafloor-v02/distribute_macro.py`. Kaynak V06 oturumu ve önceki betikler `inputs/` altında yedeklidir. `build_natural_spread.py` bu kaynaklardan V08 oluşturur.

`validate_natural_spread.py` gerçek mesh üzerinden kapalı yayılımın V06 ile birebir eşleşmesini, mevcut ana şekillerin korunmasını, eski boş alandaki büyük yükselme/alçalmayı, yerel seed değişimini, topoloji ve sınırları kontrol eder. `Natural_Reference_v06.png` ve `Natural_Overview_v08.png` aynı kamera ve ışık ayarlarıyla üretilir.

Teslim kontrolü: 49 kontrol geçti (`validation_v08.json`). Korunan 148.027 ana arazi noktasında en büyük fark 0,000046 m (sayısal yuvarlama düzeyi). Yayılım kapalıyken bütün vertex koordinatlarının hash'i V06 ile birebir eşleşir. Test edilen iki ek seed'de güneybatı yüksek/alçak yerleşim sınıfı yaklaşık %38 ve %52 oranında değişti. Geometrik kontroller görsel doğallığın kullanıcı değerlendirmesinin yerini tutmaz.
