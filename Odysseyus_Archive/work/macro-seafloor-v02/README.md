# Odysseyus — mevcut makro terrain'in jeolojik güçlendirmesi, v02

Ana dosya: **Odysseyus_Macro_Seafloor_v02.blend**.

Bu dosya v01 açılarak düzenlendi. **MACRO_SEAFLOOR** nesnesi, onun mesh verisi, **WORLD_GENERATOR**, mevcut 36 ana node ve sekiz node grubu korundu. Yeni bir sahne veya taban grid'i oluşturulmadı. Ek gruplar mevcut yüzeyin vertexlerini yeniden konumlandırır, jeolojik alanları ölçer ve seçilmiş geçiş ağızlarını açar. V01 kaynak dosyası değişmedi; SHA-256 kanıtı `provenance.json` içindedir.

## Değişen arazi

- Var olan ana kanyon, yan kollar ve doğu trench'i aynı bölgesel seed koordinatlarını izler. Daha belirgin, genişliği değişen duvarlar ve çöküntülerle güçlendirildi.
- Kuzeybatı, kuzey, orta/doğu ve güneyde düzensiz plato blokları, uzun kaya yükseltileri ve sert fay basamakları eklendi. Ana formlar yaklaşık 0,5–5 km ölçeğindedir.
- Orta ölçekli 50–500 m kırılmalar kaya bölgelerinde tutuldu. Mikro doku ve dekor üretilmedi.
- Batı ve güneybatıda geniş, sakin sediment alanı korunur.
- Üç seyrek yapısal konumda yüzey gerçekten açılır. Ağızlar kanyon duvarı/kırılma hattıyla birleşir; açık alt halkaya kadar dik kaya duvarları vardır. Mağara odası veya tünel yoktur.

## Ölçek

| Özellik | Varsayılan |
| --- | --- |
| Alan | X/Y = −5.000…5.000 m, toplam 10 × 10 km |
| Birim | Metric; 1 Blender birimi = 1 m |
| Deniz yüzeyi | Z = 0 |
| Üst taban | 55–345 m derinlik |
| Geçişlerin açık alt bağlantısı | 349 m derinlik |
| Gemi açıklığı | İlk 50 m boş; en sığ geometride en az 5 m ek pay |
| Örnekleme | 801 × 801 başlangıç grid'i, 12,5 m aralık |

Bu sürüm önceki **350 m alt sınırını korur**. Geçiş ağzının altında henüz Middle Layer bulunmaz. Dış dünya kenarı ve üç geçişin alt halkası bilinçli olarak açık topolojik sınırlardır.

## Canlı Geometry Nodes kontrolleri

Nesneyi seç → **Modifiers → WORLD_GENERATOR**.

| Kontrol | Varsayılan | Etki |
| --- | --- | --- |
| WORLD_SEED | 849231 | Ortak jeolojik yön, konum ve deformasyon; aynı seed tekrar aynı sonucu verir |
| World Size | 10000 m | Yatay boyut; ana jeolojik oranlar birlikte ölçeklenir |
| Macro Height | 290 m | Deniz seviyesini değiştirmeden toplam makro düşey aralığı ayarlar |
| Canyon Density | 1 | Ana ve yan kanyon oyulmasının etkisi |
| Valley Density | 1 | Geniş vadiler, batı buzul vadisi ve çöküntüler |
| Trench Density | 1 | Doğu trench'inin etkisi |
| Plateau Density | 1 | Kaya/plato bölgelerinin etkisi |
| Terrain Roughness | 0,65 | Yalnız kaya bölgelerindeki orta ölçekli kırılmalar |
| Fault Influence | 1 | Fay oyulması, yoğunluğu ve jeolojik etkinlik |
| Transition Density | 1 | Üç jeolojik aday bölgenin genişliği; 0 açıklıkları ve adayları kapatır |
| Transition Depth | 349 m | Geçiş duvarlarının alt bağlantı kotu; 346–350 m aralığı |
| Transition Strength | 1 | Çökme ve aday puanı; 0 geçiş açıklıklarını kapatır |
| Resolution | 801 | Kenar başına örnek sayısı; 201 hızlı inceleme, 801 teslim çözünürlüğü |

V01'den kalan **Relief strength** eski taban alanının kontrolüdür; varsayılan 1 tutuldu. Güncel ana düşey kontrol **Macro Height** değeridir. Density kontrolleri kurallı jeolojik bölgelere etki eder; rastgele yeni dekor objeleri dağıtmaz.

## TRANSITION_CANDIDATE veri sözleşmesi

`TRANSITION_CANDIDATE`, Geometry Nodes çıkış mesh'inde **POINT / FLOAT / 0…1** named attribute olarak saklanır. Bağımsız `10 / TRANSITION_CANDIDATE - independent cave input` grubunda hesaplanır; sonraki Cave Generator tarafından Named Attribute ile okunabilir.

Sekiz faktörün tümü puana katılır:

| Alan | Anlam |
| --- | --- |
| depth_m | Gerçek vertex derinliği, pozitif metre; duvarlardan sonra tekrar ölçülür |
| slope | Yüzey normali üzerinden eğim, derece |
| canyon_depth | Yerel kanyon oyulmasını temsil eden derinlik alanı, metre |
| fault_density | Yapısal fay yakınlığı/yoğunluğu, 0…1 |
| geological_activity | Kaya, kırılma ve trench etkinliği, 0…1 |
| curvature | Yüzeyde 150 m yakın çevre örneklerinden eğrilik büyüklüğü |
| rock_exposure | Sedimentsiz, açığa çıkmış kaya ağırlığı, 0…1 |
| local_depression | Gerçek yakın çevre örnek ortalamasına göre çöküntü, metre |

Ağırlıklı puan, yalnız üç anlamlı yapısal konumda yüksek olan `portal_province` ve sedimentsiz alanla çarpılır. Böylece her kanyonun sonunda geçiş oluşmaz. **0,65 ve üzeri**, haritada yüksek adaylık için kullanılan inceleme eşiğidir. Gerçek ağız silme seçimi ayrı `transition_mouth` alanından gelir; aday haritasının tamamı bir deliğe dönüşmez.

`transition_wall` bir FACE alanıdır; gelecekteki bağlantı işlemleri için dik geçiş duvarlarını tanımlar. Duvarlar aday ve jeolojik alanları üst ağızdan devralır. Üç açıklık alt halka bırakır; bunlar gelecekteki katmanın eşleşeceği geometri sınırlarıdır.

## Dosyalar ve tekrar üretim

- `revise_macro.py`: v01'i açmış Blender sürecinde mevcut graph'ı genişletir.
- `survey_revision.py`: gerçek evaluated mesh'i örnekler ve Blender renderlarını alır.
- `survey.npz`: batimetri ve bütün maskeler; açıklık içleri NaN bırakılır.
- `plot_revision.py`: batimetri, ayrı geçiş aday haritası ve v01/v02 karşılaştırması.
- `validate_revision.py`: gerçek mesh, topoloji, alanlar, seed ve kontrol etkilerini sınar.
- `provenance.json`: v01 kaynak hash'i ve korunan node/nesne bilgileri.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background 'C:\Users\emira\Documents\ChatGPT\Odysseyus\work\macro-seafloor-v01\Odysseyus_Macro_Seafloor_v01.blend' --python-exit-code 1 --python 'C:\Users\emira\Documents\ChatGPT\Odysseyus\work\macro-seafloor-v02\revise_macro.py'
```

Canlı seed/parametre değişiminden sonra önizleme dosyaları kendiliğinden yenilenmez. Yeni değerlendirme için `survey_revision.py`, ardından `plot_revision.py` çalıştırılır. PNG inceleme ışığı ve materyali kullanır; sahnede su hacmi, biyoloji, Neralit, hidrotermal sistem ve dekoratif asset bulunmaz.

## Son dosyada doğrulanan sonuçlar

`validation_v02.json`: **133 kontrol geçti**. Geometri ve `TRANSITION_CANDIDATE` aynı seed ile tekrarlanabilir; üç farklı seed ve bütün yeni kontrollerin etkisi ayrı ayrı sınandı. Inputlar geri getirildiğinde geometri hash'i birebir eşleşti.

- 641.010 vertex, 639.259 yüz; yatay sınırlar tam 10.000 × 10.000 m.
- Gerçek geometri 55–349 m derinlikte. Dış kenar ve üç açık alt halka dışında açıklık yok; nonmanifold/dejenere/ters yüz yok.
- 1 km aralıklı yükseklik farklarının 90. yüzdeliği **84,88 m → 126,05 m**: yaklaşık **%48,5 artış**. Bu ölçüm mikro pürüzlülükten bağımsız büyük topografik değişimi gösterir.
- Yüksek adaylık (`>0,65`) yaklaşık **1,16 km²** yatay yüzey alanında; güçlü sediment alanı yaklaşık **%16,48**. Harita üzerindeki örnek oranı ile gerçek yüz alanı ağırlıklı oran çok az farklılaşır.

| Geçiş | Yaklaşık dünya X/Y | Kenar derinliği | Dik duvar yüksekliği |
| --- | --- | --- | --- |
| G1 / kuzeybatı kanyon kırığı | −1452 / 2035 m | 105,61–345 m | 4–243,39 m; medyan 214,69 m |
| G2 / doğu trench yamacı | 2794 / −1381 m | 185,15–345 m | 4–163,85 m; medyan 52,67 m |
| G3 / güney kanyon sonu | 32 / −1750 m | 312,84–326,18 m | 22,82–36,16 m; medyan 31,78 m |

Bütün alt halkalar 349 m'dedir; gerçek vertex eşleştirmeleri `opening_walls.json` içindedir. Ağız kenarlarında 12,5 m taban örneklemesi okunur: bunlar bu aşamanın makro bağlantı geometrisidir, son mağara girişinin ayrıntılı kayası değildir.

Görseller: `Macro_Overview_v02.png`, `Transition_Mouth_Close.png`, `Macro_Bathymetry_v02.png`, `Transition_Candidate_Map.png`, `Before_After_v01_v02.png`.
