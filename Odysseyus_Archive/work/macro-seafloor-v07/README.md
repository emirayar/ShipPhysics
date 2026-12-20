# V07 — ana generator'da coğrafi kısıtların kaldırılması

**GERİ ALINDI.** Kullanıcı, hücresel dağılımın eski doğal oluşum karakterini kaybettirdiğini belirtti. Aktif sahne V06'ya, `build_macro.py` ve `revise_macro.py` kaynakları da V07 öncesi yedeklerine döndürüldü. Aşağıdaki metin reddedilen denemenin tarihsel kaydıdır. `update_sources.py` veya `rebuild_generator.py` tekrar çalıştırılmamalı. Tüm haritaya doğal makro dağılım isteği henüz çözülmüş sayılmaz.

Boşluk maskesini kaldırmak yeterli değildi: ana oluşumlar sabit merkezli elips/poligonlara, vadiler ise belirli uzunluk aralıklarına bağlıydı. Bunlar dışında ana rölyef üretimi zayıftı.

Ana kaynaklar artık tüm XY alanında aynı seed kontrollü jeolojik ağı kullanır:

- `../macro-seafloor-v01/build_macro.py`: ana temel arazi fonksiyonları; sabit coğrafi merkezler ve bölge elipsleri kaldırıldı.
- `../macro-seafloor-v01/macro_network.py`: ortak, seed ile değişen büyük kaya blokları ve bağlantılı vadiler. Yaklaşık 1–3 km ölçek; tüm alanda süreklidir.
- `../macro-seafloor-v02/revise_macro.py`: ana plato/kanyon güçlendirmesi; dört sabit poligon ve kanyon uzunluk kapıları kaldırıldı.

Yeni dağılım, seed ile kaydırılıp bükülen hücresel tektonik sınırlardan türetilir. Hücrelerin içleri yüksek platolar, sınırları bağlantılı vadiler ve kanyonlardır. Değişen blok kotları ve bölgesel hendek şiddeti tekdüzeliği azaltır. Rastgele tek tek yerleştirilmiş objeler yoktur; aynı sürekli ana mesh üzerinde çalışır. Sol alt için özel koordinat, boş bölge kotası veya secondary sistemi yoktur. Ana dağılım değiştiği için merkezdeki eski yerleşim de değişir.

Mevcut kaya üst yüzeyi pürüzlülüğü ana kayalara bağlı kalır. WORLD_SEED, World Size, Macro Height, Relief strength, Plateau/Valley/Canyon/Trench Density ve diğer kontroller çalışır. Yoğunluklar 0'da ilgili ana oluşumu kapatır, 1 ve üzeri tam şiddettir; eski kullanıcı değerleri korunmuştur.

Geçiş ağızları açılırsa mevcut geçiş mekanizması yeni kanyon ağına bağlı seed kontrollü seyrek adayları kullanır. Eski üç sabit konum artık geçerli değildir. Kullanıcının mevcut Transition Strength=0 ayarı korunmuştur.

V06 oturumu ve önceki ana kaynak betikleri `inputs/` altında yedeklendi. `rebuild_generator.py`, güncellenmiş ana kaynaklardan 02–06 ve 08 gruplarını derler; 01 koordinatlar, 07 güvenlik, 09 analiz, 10 aday skoru, 11 açıklık işlemi ve mevcut mesh korunur. V07 açıldığında Python çalıştırmak gerekmez; WORLD_GENERATOR canlıdır.

`validate_distribution.py` gerçek mesh üzerinde haritanın 4×4 büyük bölgesini, özellikle güneybatıda yüksek/alçak yüzeyleri, üç seed'i, kontrol davranışını ve derinlik sınırlarını denetler. Sadece global hash'in değişmesi yeterli sayılmaz.
