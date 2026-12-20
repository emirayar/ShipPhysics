# Odysseyus mürettebat gövdesi — v02

Bu sürüm v01'in el/parmak ve kıyafet uyum revizyonudur. Blender MCP ile hazırlanmıştır. Baş, yüz, saç, kask yoktur. Unity projesine henüz yerleştirilmemiştir.

## Değişiklikler

- İki el yeniden modellendi: avuç, parmak araları ve başparmak kökü kesintisiz tek yüzeydir. Ayrı duran silindir parmaklar kaldırıldı.
- Avuç genişliği ve kalınlığı değişir; parmaklar farklı uzunluklarda, yuvarlak uçlu ve eklem çevresinde destek döngülüdür. Eldivenlerin avuç içi kauçuk, sırtı kumaş materyallidir.
- Parmak kemiklerinin konumları yeni geometriye uyarlandı. Başparmağın üç rig kemiği metakarpal taban ve iki falanksı temsil eder; kavrama pozunda avuca karşı döner. El başına 15 parmak kemiği korunur.
- Göğüs ve yan cepler ince kumaş yamaları ve cep ağızları olarak yeniden kuruldu. Yüzeyleri gerçek ceket/pantolon eğimini izler; aynı ağırlıklarla hareket eder ve Blender'da son yüzey takibi kullanır.
- Reflektörler, fermuar, diz kumaş takviyeleri ve manşetler kumaşa oturtuldu. Kalın dışa taşan kapaklar, el üstü yüzen takviyeler ve halka biçimli kalın manşetler kaldırıldı.
- Odysseyus yazısı ve isimlik tabanı kaldırıldı.
- Alet kemeri, tokası, kemer çantaları, alet halkaları ve örnek çekiç/keski kaldırıldı. Sonradan hazırlanacak ekipman için beş bağlantı noktası korunur; bunlar renderda görünmeyen kemik/empty nesneleridir.

## Kullanım

Ana dosya `Odysseyus_Crew_Body_v02.blend`. `Crew_RIG` üzerinde Pose Mode'a geçin; `CTRL_Hand.L/R` kolları IK ile yönlendirir. Parmaklar FK'dır. Zaman çizelgesinde 1 açık/rahat el, 25 tek el kavrama, 50/70 sağ/sol bele erişim, 95 çift el kavrama, 115/135 kaldırma/yaklaştırma pozları vardır. Alet geometrisi içermez; tutuş pozları son alet sapına göre ayarlanabilir.

Bağlantılar: `ATTACH_Waist`, `ATTACH_Hand.L/R`, `ATTACH_Belt.L/R`. Dosyada kafa veya boyun kemiği bulunmadığından Unity rig tipi **Generic** olmalıdır.

Kameralar: `CAM | Crew three quarter`, `CAM | Glove close inspection`, `CAM | Grip close inspection`, `CAM | First person look down`. Birinci şahıs kamera yüksekliği 1,65 m, FOV 75°, aşağı bakış 85°, gözün gövdeye göre öne mesafesi 22 cm. Cep karşılaştırmasında v01 ile aynı kamera kullanılmıştır; görüş iyileştirmesi kamera uzaklaştırılarak yapılmamıştır.

Blender'daki yüzey takip kısıtları ve IK, Unity'ye canlı kısıt olarak aktarılmaz. FBX materyal renklerini, kemikleri ve bake edilen poz geçişlerini içerir; gerçek oyun içinde deformasyon/animasyon kontrolü gereklidir. Kumaş mikro dokusu Blender prosedürel shader'ıdır.

## Doğrulama

`validation.json`: iki elin bağlı yüzey/manifold kontrolü, tüm vertex ağırlıkları, 7 pozdaki el hedefleri ve ceplerin kumaşa mesafeleri. Görsel kontroller: açık el, kavrama, genel görünüş ve aynı kamera ile aşağı bakış.

`inputs/Before_v02_live.blend` işlem öncesindeki canlı dosyanın güvenlik kopyasıdır; v01 dosyaları korunmuştur. `revise_body.py` ve `fit_cuffs.py` değişikliklerin kaynak betikleridir.

## Kullanılan kaynaklar

- American Society for Surgery of the Hand — [Joints](https://assh.my.site.com/handcare/safety/joints): parmak MCP/PIP/DIP eklemleri, başparmak CMC hareketi ve iki falanks yapısı.
- Blender Manual — [Shrinkwrap](https://docs.blender.org/manual/en/5.0/modeling/modifiers/deform/shrinkwrap.html): kumaş üzerindeki yüzeyleri hedef geometriye oturtma.
- Blender Manual — [Armature Deform Parent](https://docs.blender.org/manual/en/5.0/animation/armatures/skinning/parenting.html): kemik ağırlıkları ve elle düzeltme gereksinimi.

Referanslar anatomi ve deformasyon yaklaşımı için kullanıldı; üçüncü taraf mesh indirilmedi.
