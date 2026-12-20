# Odysseyus Macro Seafloor V04

V03'teki geniş sakin/boş sediment bölgeleri kaldırıldı. Kaya sırtları, uzamış kaya mercekleri, çanaklar ve yan oyulmalar artık korunmuş makro oluşumların arasındaki tüm yüzeyde çalışır. Bölgesel yoğunluk yumuşak biçimde değişir; artık araziyi kapatan bir yoğunluk eşiği yoktur. Mevcut ana kanyon, plato, dik duvar ve geçiş koruması aynıdır.

Ana dosya: **Odysseyus_Macro_Seafloor_v04.blend**. Tek MACRO_SEAFLOOR ve canlı WORLD_GENERATOR kullanılır; yeni grid veya dekor objesi oluşturulmaz. V03 kaynak dosyaları değişmez.

## Açık oturumdan alınan ayarlar

Kaynak, Downloads/blenderOrtakDosya içindeki açık V03 oturumudur. Kaydedilmemiş durum `inputs/Active_V03_before_full_coverage.blend` kopyasına alındı; ayarlar `source_state.json` içindedir. Bu oturumda Secondary Strength=0, Canyon Density=100, Valley Density=100, Trench Density=20, Terrain Roughness=1, Fault Influence=0 ve Transition Strength=0 idi.

Yalnız **Secondary Strength 0 → 1** olarak etkinleştirildi. Diğer değerler korunur. Bu nedenle açık oturumdaki kapalı geçişler kapalı kalır; Transition Strength açılırsa önceki geçiş sistemi çalışır.

## Kontroller

- Secondary Strength: yeni şekillerin genliği; 0 altında yatan makro yüzeyi geri verir.
- Secondary Density: bölgesel yoğunluğun genel şiddeti; 0 dahil hiçbir değer artık boş bölge üretmez. Varsayılan 1'de alan 0.8–1.2 aralığındadır.
- Sediment Variation: jeolojik şekillerin altındaki düşük genlikli dalgalanma.
- WORLD_SEED ve diğer kontroller canlıdır. Teslim çözünürlüğü 801, alan 10×10 km, örnek aralığı 12.5 m.

GEOLOGY_ZONE: 1 ikincil jeoloji, 2 korunan makro, 3 korunan dramatik oluşum. Eski 0/sakin sınıfı kaldırıldı. secondary_density artık 0–1 olasılık maskesi değil, sürekli genlik katsayısıdır. Eski sediment_plain, fault_density ve TRANSITION_CANDIDATE alanları makro kaynak anlamlarını korur; güncel ayrıntı eğimi surface_slope içindedir.

XY, yüz bağlantıları, korunan ana jeoloji, 55–345 m yüzey zarfı ve mevcut geçiş mekanizması korunur. Eski node grubu gömülü referans olarak tutulur, deformasyon iki kere uygulanmaz.

## Yeniden üretim

Blender'da kaynak V03/snapshot açıkken `spread_geology.py` çalıştırılır. Betik V04'ü bu klasöre kaydeder. V04 üstüne tekrar çalıştırılması desteklenmez; V03 girdisi ister. Kod V03, V02 ve V01 komşu kaynak klasörlerindeki yardımcıları kullanır. Üretilmiş blend çalışırken bu Python dosyalarına ihtiyaç duymaz.

`validate_coverage.py` gerçek evaluated mesh üzerinde alan kapsamını, önceki sakin bölgelerdeki değişimi, korumayı, sınırları, aynı topolojiyi, seed ve kontrolleri sınar. Kontrol sonucu `validation_v04.json` içine yazılır. Eski V03'ün %25 sakin alan hedefi bu sürüm için geçerli değildir.
