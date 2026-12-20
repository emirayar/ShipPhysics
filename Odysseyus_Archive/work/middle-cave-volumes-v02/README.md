# Middle Cave Volumes V02

Bu sürüm açık V01 sahnesinin mevcut ağını korur. 8 ağ, 194 düğüm, 206 bağlantı ve graf üzerindeki 20 döngü yeniden planlanmadı. Merkez çizgilerinin koordinatları ve oda merkezleri giriş yedeğiyle karşılaştırıldı.

## Kullanım

`Odysseyus_Middle_Cave_Volumes_v02.blend` dosyasını açın. 3D Viewport → N → **Middle Caves**. Panel görünmüyorsa Text Editor içinde `volume_controls.py` metnini seçip **Run Script** çalıştırın. Bu yalnızca paneli kaydeder; ağı yeniden üretmez.

- **Update Cave Volumes**: mevcut grafın etrafındaki yarıçap ve oda hacimlerini günceller; V02 dosyasını kaydeder. SDF/Boolean hesaplaması nedeniyle güncelleme biraz sürebilir.
- **Switch Cave Inspection**: gerçek oyulmuş kaya sahnesi ile boşlukların renkli gösterimi arasında geçiş yapar. Renkli şekiller kaya veya nihai oyun objeleri değil, boşluğun sınırlarıdır.
- **Enter Cavern Camera**: büyük salonun içindeki doğrulanmış kameraya geçer. Bu kameranın en yakın duvara uzaklığı yaklaşık 173 metredir.
- **View Upper Entrance**: altı yüzey girişini sırayla gösterir; gerçek Upper ve oyulmuş kaya birlikte görünür.
- **Cave Scale**: hacimlerin genel boyutunu değiştirir, merkez çizgilerini taşımaz.
- **Tunnel Min/Max Radius**: yarıçap dağılımını metreyle ayarlar; çap değildir. Ölçek, bağlantı geçişleri ve kaya aralığı sınırları nihai boyutu etkiler.
- **Chamber Min/Max Size**: oda boyut dağılımını metreyle ayarlar. Düzensiz odalarda tek bir çap olmadığından nominal boyuttur.
- **Tunnel Width Variation / Chamber Size Variation**: boyut çeşitliliği, 0–1.
- **Cave Roughness**: yalnızca makro biçim bozulması; mikro kaya dokusu üretmez.
- **Cave Volume / Solid Rock Ratio**: birbirini tamamlayan yerel hedefler; 0.20 = %20. Güncellemede biri değiştiyse diğerine tamamlanır. İkisi de değiştirildiyse Cave Volume kullanılır. Bunlar tam doluluk garantisi değildir; kaya aralığı ve tavan koruması önceliklidir.
- **Rock Web Thickness / Roof Thickness**: komşu geçitler arasındaki ve Upper altındaki kaya koruması, metre.
- **Voxel Size**: büyük gövdeler için varsayılan 6 m. Dar girişler ayrıca 1.7 m çözünürlükte hesaplanır.

**Graph settings (future generation)** altında density, seed, tunnel length, branch/loop/dead-end/shaft/lower-exit olasılıkları korunur ve düzenlenebilir. Bunlar gelecekte graf yeniden üretildiğinde kullanılacak ayarlardır; mevcut grafı koruyan Volume Update bunları uygulamaz. Eski graf üreticisi ayrı V01 kaynaklarında tutulur. Yeni sürümde yanlışlıkla grafı yeniden üreten düğme yoktur.

## Yapı

`inputs/frozen_graph.json` ve orijinal Paths/Chambers objeleri merkez çizgisi grafıdır. `volume_fields.py`, bu grafın etrafındaki değişken yarıçap alanını ve bağlantılara uzanan asimetrik oda loblarını üretir. Yeni yardımcı objeler `VOLUME V02 / volume field helpers` koleksiyonundadır; bunlar yeni graf düğümleri değildir.

Geometry Nodes: değişken kesitli tüneller + oda lobları → sparse SDF → birleşim yumuşatma → Upper altında korunan gövde → ince çözünürlüklü girişlerle birleşim → kaya kütlesinden Boolean çıkarma. Sekiz mevcut VOID objesi ve 25 kaya modülünün asıl meshleri korunur; modifier katmanları güncellenir. Orijinal Upper generator değişmez. Ayrı `MIDDLE_ENTRY` modifier'ı altı mevcut lokal minimumda giriş açar.

Odalardaki genişleme fiziksel boşluk geometrisini değiştirebilir: graf bağlantıları aynı kalsa da yakın hacimler birleşebilir veya odalar içinde ek açıklıklar oluşabilir. SDF yüzeyindeki handle sayısı grafın döngü sayısıyla aynı ölçüm değildir.

## Ölçüm

Başlangıç ayarlarında toplam boşluk yaklaşık **4.48 km³**, önceki canlı sahnede **0.685 km³**: yaklaşık **6.54 kat**.

Yerel bölge: orijinal merkez çizgilerinin çevresindeki **sabit 400 m yarıçaplı bölgelerin birleşimi**, z=-1770..-350 m aralığında. Bu bölge Cave Scale ile büyümez. 30 m referans voxel çözünürlüğünde hacmi 23.92 km³; içinde kalan gerçek mağara boşluğu 4.21 km³: **%17.61 boşluk, %82.39 kaya**. Bölgeler ve boşluklar Boolean birleşimi/kesişimi ile ölçülür; üst üste gelen alanlar iki kez sayılmaz.

Tüm 10×10 km dünya kaya hacmine göre boşluk yaklaşık **%2.82**. Geniş ağ bounding box'larının birleşimine göre alternatif oran yaklaşık **%8.13**; bounding box'lar ağlar arasındaki büyük, tamamen kaya bölgelerini de içerir. Yerel hedef ile global oran aynı şey değildir.

Üst yüzeyin üstüne uzanan giriş kesici uçları nedeniyle global oran yaklaşık değerdir. Kontrolleri değiştirdikten sonra ölçüm sonuçları kendiliğinden yenilenmez; `validate_and_preview.py` yeni hacmi tekrar ölçer. Güncel teslim ölçümleri `validation.json` içindedir.

## Koruma ve doğrulama

- Orijinal dosya: `../middle-cave-network-v01/Odysseyus_Middle_Caves_v01.blend`.
- Bu işe başlamadan alınan açık sahne yedeği: `inputs/Middle_active_before_volume_upgrade.blend`.
- Merkez çizgisi hashleri ve obje isimleri: `inputs/frozen_state.json`.
- Upper koordinatları ve topology hashleri eşleşiyor.
- 2469 merkez çizgisi örneği boşluk içinde; sekiz ağın her biri tek bağlı hacim.
- Mağara hacimlerinde açık/nonmanifold kenar bulunmadı.
- Girişler mevcut altı lokal minimumda; yeni biyom, canlı, Neralit veya Lower katmanı eklenmedi.
- Mağara içi kamera gerçek kaya çıkarımı sahnesinde; `interior_validation.json` kaya ve giriş denetimini içerir.

Kaynak: `upgrade_volumes.py`, `volume_fields.py`, `volume_controls.py`. Makro biçim aşamasıdır; erozyon, kaya tabakaları ve mikro detay sonraki aşamaya bırakıldı.

## Upper bağlantısı düzeltmesi — 17 Eylül

Giriş kesicisinin eski üst kapağı, yalnızca giriş merkezindeki en dip yüzeyin 18 m üstünde bitiyordu. Çevredeki kabartı daha yüksek olduğunda giriş kesitinin bir bölümünü Upper kapatıyordu. Artık giriş yardımcı eğrisi, ağız çevresindeki en yüksek arazi örneğinin 35 m üstüne kadar devam eder. Mevcut yer altı merkez çizgisi, oda hacimleri ve bağlantılar korunur. Aynı güncellenmiş boşluk hem Upper giriş kesicisi hem Middle kaya çıkarımı tarafından kullanılır.

Bu davranış `upgrade_volumes.py` içindeki `surface_extension()` işlevindedir ve sonraki Volume Update işlemlerinde de uygulanır. Açık yüzey kesiti ve aşağıdaki geçiş denetimi `surface_connection_validation.json` dosyasındadır. Düzeltme öncesi V02 yedeği `inputs/V02_before_surface_connections.blend` olarak tutulur. Önceki hacim oranları, yüzey bağlantısı düzeltmesinden önceki ölçümlerdir.
