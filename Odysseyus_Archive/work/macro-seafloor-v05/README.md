# Odysseyus Macro Seafloor V05

Kullanıcı düzeltmesi: istenen, yüzeyi küçük secondary şekillerle doldurmak değil; ortadaki büyük yükselti, plato, vadi ve çukurların sol alttaki boş alanda da bulunmasıdır.

V05 secondary sistemi tamamen kaldırır: 12/13/14 node grupları ve Secondary Strength, Secondary Density, Sediment Variation kontrolleri bu dosyada yoktur. V03/V04 dosyaları ve açık oturumun `inputs/Active_V04_before_macro_revision.blend` yedeği korunur.

Mevcut 08 / Structural amplification grubuna güneybatı ana oluşumları eklendi:

- Birbirinden farklı konturlu üç büyük plato/yükselti; yaklaşık 1–2 km ölçek.
- Kuzey-güney yönünde kıvrılan geniş vadi ve derin kanyon.
- Ana havzaya yönelen enine kol ve derin çanak.
- Büyük oluşumların sınırlarında seed kontrollü kıvrımlar; tüm yüzeyi kaplayan ek küçük detay katmanı yok.

Üstten görünümde sol alt, dünya koordinatlarında güneybatıdır. Yeni oluşumlar bu bölgeye odaklanır. Ortadaki/eski ana jeoloji ve geçiş bölgeleri maskeyle korunur; doğu yüzeyi secondary öncesi makro haline döner. Ana makro modelde zaten bulunan kaya yüzeyi detayları korunur.

Aynı MACRO_SEAFLOOR ve aynı WORLD_GENERATOR kullanılır. Yeni geometri parçası veya grid yoktur. Ek oluşumlar ölçüm ve geçiş gruplarından önce işlenir; depth_m, slope, curvature, rock_exposure, canyon_depth gibi alanlar nihai ana araziyi izler. `macro_expansion` yalnız eklenen ana oluşumların etki alanıdır.

WORLD_SEED, World Size, Macro Height, Plateau Density, Valley Density ve Canyon Density yeni ana oluşumları da etkiler. Diğer mevcut kullanıcı ayarları korunur. Geçişler mevcut oturumda Transition Strength=0 nedeniyle kapalıdır.

10×10 km alan, 801 çözünürlük ve 55–345 m yüzey sınırları korunur. `expand_macro.py` V03/V04 açıkken çalıştırılır; aynı V05 üzerine tekrar çalıştırılmaz. Komşu V02/V01 Python yardımcılarını kullanır; kaydedilmiş blend kendi başına çalışır.

`validate_macro_expansion.py` secondary sisteminin kaldırılmasını, gerçek geometride güneybatı rölyefini, doğu tarafının korunmasını, topolojiyi, sınırları ve seed davranışını ölçer.
