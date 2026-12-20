# Odysseyus — makro deniz tabanı, aşama 01

Bu çalışma, 10 × 10 km büyüklüğünde kutba yakın bir okyanusun makro jeolojik iskeletini üretir. Dünya geometrisi tek, kesintisiz ve açık bir deniz tabanı yüzeyidir. Sediment düzlükleri, büyük yükseltiler, havzalar, bağlantılı vadi ve kanyonlar, fay basamakları, uzun bir doğu oluğu ve yerel deformasyon alanları aynı procedural sisteme bağlıdır.

## Ölçek ve derinlik

| Özellik | Değer |
| --- | --- |
| Blender birimi | 1 birim = 1 metre; Metric, Unit Scale = 1 |
| Yatay sınır | X ve Y: −5.000…+5.000 m |
| Dünya alanı | 10.000 × 10.000 m |
| Deniz yüzeyi | Z = 0 m |
| Kullanıcının izin verdiği derinlik | 50–350 m |
| Generator derinlik zarfı | 55–345 m; Z = −345…−55 m |
| Varsayılan örnekleme | Kenar başına 801 vertex; 12,5 m aralık |
| Varsayılan WORLD_SEED | 849231 |

Son derinlik grubu `Z = −200 + 145 × tanh(Relief × Relief strength / 130)` uygular. Bu matematiksel zarf, üretilen yüzeyi izin verilen aralığın içinde tutar ve ilk 50 m için ayrıca 5 m pay bırakır. Zarf değerleri arazinin ölçülmüş minimum ve maksimumu değildir. Derinlik kuralı generator çıkışı ve varsayılan nesne dönüşümü içindir; nesneyi sonradan taşımak veya ölçeklemek dünya koordinatlarındaki sınırı değiştirir.

## Blender'da kullanım

1. Blender **5.2** ile `Odysseyus_Macro_Seafloor_v01.blend` dosyasını aç.
2. `01 / TERRAIN / only world geometry` koleksiyonundaki **MACRO_SEAFLOOR** nesnesini seç.
3. Modifiers panelinde **WORLD_GENERATOR → WORLD_SEED** değerini değiştir. Arazi canlı Geometry Nodes üzerinden yeniden hesaplanır; seed değiştirmek için script çalıştırmak gerekmez.
4. **Resolution**, her kenardaki vertex sayısını belirler: `501` → 20 m, `801` → 12,5 m, `1001` → 10 m. İnteraktif çalışırken daha düşük değer seçilebilir.
5. **Relief strength**, yükselti ve çukurların etkisini ayarlar; son derinlik zarfı bu kontrolden sonra uygulanır. Varsayılan `1.0`, aralık `0.1–1.5`.

Seed, ortak jeolojik koordinatların yönünü, konumunu ve geniş ölçekli deformasyonunu değiştirir. Aynı seed ve ayarlar aynı sistemi tekrar üretir. Ana vadi, ona bağlanan kanyonlar, kaya kütleleri ve sakin sediment bölgesi birlikte tanımlandığı için seed değişirken yapısal ilişkiler korunur.

**WORLD_GENERATOR** tamamen canlı bir Geometry Nodes ağıdır. Ana nesnenin temel mesh'i bir taşıyıcıdır; yüzey, modifier içindeki Grid ve alan hesaplarıyla oluşturulur. İnceleme için kullanılan kamera ve ışıklar **90 / REVIEW / cameras and light only** koleksiyonundadır; dünya arazisine dahil değildir. Bu aşamada su yüzeyi geometrisi bulunmaz.

## Modüler node grupları

Ana **WORLD_GENERATOR** grubu yedi alt grup kullanır:

| Grup | Görev |
| --- | --- |
| `01 / Seed and regional coordinates` | Seed, ortak koordinatlar, yön ve geniş deformasyon |
| `02 / Shelf and broad sediment basins` | Kuzey şelfi, geniş havzalar ve sakin sediment alanı |
| `03 / Connected bedrock massifs and escarpment` | Bağlantılı kaya kütleleri ve fay basamağı |
| `04 / Linked glacial valley and tributary canyons` | Ana buzul vadisi ve ona birleşen yan kanyonlar |
| `05 / Curved eastern trench and shoulders` | Uzun doğu oluğu ve kenar yükseltileri |
| `06 / Localized fold and fracture province` | Belirli kaya bölgelerinde kıvrım ve deformasyon |
| `07 / Final depth envelope - 50m shipping clearance` | Son derinlik ve gemi açıklığı sınırı |

Yüzeyde `bedrock`, `sediment_plain`, `canyon`, `trench` ve `depth_m` isimli sayısal alanlar saklanır. Malzeme, sediment ile açıkta kalan ana kayayı sade renklerle ayırır; küçük ölçekli doku veya dekor üretmez.

## Komut satırından yeniden üretme

PowerShell, Blender 5.2:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python 'C:\Users\emira\Documents\ChatGPT\Odysseyus\work\macro-seafloor-v01\build_macro.py' -- --seed 849231
```

Önizleme render'ı da üretmek için en sona `--render` ekle. Blend, script ile aynı klasörde **Odysseyus_Macro_Seafloor_v01.blend**; isteğe bağlı render ise **Macro_Overview.png** adıyla yazılır. Yeniden üretim bu aşamanın aynı adlı çıktı dosyalarını günceller. Ayrı Blender süreci ve `--factory-startup` kullanımı, açık kaynak projelerden bağımsız bir üretim sağlar; script mevcut gemi veya diğer kaynak varlıkları içe aktarmaz ve değiştirmez.

`build_macro.py`, bu README ve `reference_analysis_tr.md`, üretim sırasında blend dosyasının **Text Editor** bölümüne metin blokları olarak da eklenir. Bunlar dosyanın yanında bulunan kaynakların üretim anındaki kopyalarıdır. Tam sahneyi yeniden kurma komutu yukarıdadır; mevcut blend içindeki canlı arazi ayarları modifier panelinden değiştirilebilir.

## Bu aşamanın sınırları

- Yüzey tek bir yükseklik alanıdır: her X/Y konumunda bir Z değeri vardır. Kapalı mağara, tünel, kemer ve üst üste binen kaya/overhang geometrisi içermez.
- 350–1500 m orta kaya katmanı ve 1500 m+ alt ortam bu aşamada oluşturulmaz.
- Bitki, mercan, canlı, Neralit, küçük kaya, gemi, buz, dekoratif varlık ve hidrotermal efekt üretilmez.
- 10 km yatay boyuta karşılık en fazla 300 m düşey aralık, gerçek ölçekte genel görünümü yassı gösterir. Yükseklik abartısı uygulanmaz; vadi ve fayların okunması için daha yakın veya alçak açılı inceleme yararlıdır.
- Bu tek yüzeyli makro çalışma, sonraki detaylandırma aşamalarının temelidir. Oyun motoru için parçalara ayırma, LOD, collision ve aktarım işlemleri bu aşamaya dahil değildir.

Görsel üzerindeki metinler ve hangi fikirlerin bu aşamaya aktarıldığı için `reference_analysis_tr.md` dosyasına bak.

## Doğrulanmış teslim — 15 Eylül 2026

- Ana dosya: `Odysseyus_Macro_Seafloor_v01.blend`; Blender 5.2.1 içinde tekrar açıldı.
- Seed **849231**; gerçek X/Y sınırları **−5000…5000 m**; gerçek derinlik **59,4869…341,7715 m**. İlk 50 m tamamen boş.
- **641.601 vertex / 640.000 quad**, 12,5 m örnekleme. Dünya geometrisi tek kesintisiz yüzey; iç sınır/delik, ters veya dejenere yüz yok.
- `validation.json`: **56 kontrol geçti**. Üç alternatif seed farklı arazi üretti, aynı seed ve orijinal duruma dönüş hash ile doğrulandı. 201/401 çözünürlüklerinde 40.401 ortak XY noktasının yükseklik farkı **0 m**.
- Tam sediment maskesi içindeki komşu örneklerin yükseklik farkı en çok **0,511 m / 12,5 m**; rastgele vertex titreşimi kontrol edildi.

### İnceleme dosyaları

- `Macro_Overview.png`: gerçek ölçekte Blender genel görünüm renderı.
- `Macro_Close_View.png`: trench ve kaya kütlesine yakın Blender renderı.
- `Macro_Bathymetry.png`: gerçek evaluated mesh örneklerinden derinlik haritası ve iki kesit. Kesitlerin düşey ölçeği okunabilirlik için büyütülür; Blender geometrisine uygulanmaz.
- `survey.npz` / `survey.json`: ölçülmüş yükseklikler, jeolojik maskeler ve envanter.
- `Reference_World.png` / `reference_analysis_tr.md`: kullanıcının referansı ve üzerindeki yazıların dökümü.

Doğrulamayı yeniden çalıştırmak için final blend dosyasını Blender background ile açıp `--python-exit-code 1 --python validate_macro.py` kullan. `survey_macro.py` ölçümleri ve yakın renderı yeniler; `plot_survey.py` NumPy ve Matplotlib ile batimetri çıktısını üretir. Seed değişince bu önizlemeler otomatik yenilenmez; canlı Blender arazisi anında güncellenir.
