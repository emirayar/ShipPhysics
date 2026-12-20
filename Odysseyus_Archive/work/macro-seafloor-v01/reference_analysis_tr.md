# Neralit referans görseli: okuma ve ilk aşama kapsamı

Kaynak: kullanıcının eklediği görsel; kalıcı kopyası bu klasörde `Reference_World.png`.

Bu not, görseldeki okunabilir metinlerin dökümünü ve ilk üretim aşaması için kompozisyon gözlemlerini içerir. Görsel bir tasarım referansıdır; görsel üzerindeki açıklamalar, kullanıcının bu aşama için verdiği açık sınırların yerine geçmez.

## 1. Görseldeki metinler

### Sol üst: dünya haritası

- **NERALİT**
- **DÜNYA HARİTASI (ÜSTTEN GÖRÜNÜM)**
- **10 km x 10 km**
- Kuzey işareti: **N**
- **Üst Ortam** — **(sığ, soğuk, cansız)**
- **Orta Kaya Katmanı** — **(mağaralar, yarıklar)**
- **Alt Ortam** — **(derin, canlı, renkli)**
- **Araştırma Gemisi**
- **Önemli Konum**
- **Mağara / Geçit**
- **Neralit Bölgesi**
- Ölçek çubuğu etiketleri: **0**, **2**, **5**, **10 km**
- **AYNI OKYANUS, DAHA DERİN SIRLAR.**

### Sağ üst: dünya kesiti

Başlık: **DÜNYA KESİTİ (YAN GÖRÜNÜM)**

**Yüzey**

- **(Buzlar, Araştırma Gemisi)**

**Üst Ortam**

- **0 - 350 m**
- **Soğuk**
- **Puslu**
- **Cansız**
- **Düşük Neralit**

**Orta Kaya Katmanı**

- **350 - 1500 m**
- **Kalın kaya kütlesi**
- **Mağaralar ve yarıklar**
- **Geçiş noktaları**

**Alt Ortam**

- **1500 m+**
- **Canlı**
- **Renkli**
- **Yoğun yaşam**
- **Yüksek Neralit**

### Alt sıranın sol paneli

**ÜST ORTAM**

**Sığ, Soğuk, Cansız**

- **Buzul etkisi**
- **Sediment taban**
- **Seyrek bitki ve mercan**
- **Küçük Neralit parçaları**

### Alt sıranın orta paneli

**ORTA KAYA KATMANI**

**Mağaralar, Yarıklar, Geçişler**

- **Kalın kaya kütlesi**
- **Fay hatları ve çatlaklar**
- **Mağaralar ve tüneller**
- **Üst ve alt ortamı birbirine bağlayan geçişler**

### Alt sıranın sağ paneli

**ALT ORTAM**

**Derin, Canlı, Renkli**

- **Yoğun yaşam**
- **Mercan ormanları**
- **Hidrotermal bölgeler**
- **Büyük ve saf Neralit oluşumları**

### En alttaki örnekler ve imza

Başlık: **ÖNEMLİ KONUM ÖRNEKLERİ**

Soldan sağa okunabilir etiketler:

1. **Araştırma Gemisi (Başlangıç)**
2. **Buzul Bölgesi**
3. **Kanyon**
4. **Mağara Girişi**
5. **Dikey Yarık**
6. **Hidrotermal Bölge**
7. **Neralit Alanı**
8. Etiketsiz mor kristal görseli.
9. **Mercan Ormanı**

Sağ alt imza: **NERALİT** — **DAHA DERİN YARINLAR İÇİN**

## 2. Bu aşamada uygulanacak sınırlar

- Yatay dünya alanı tam **10.000 m × 10.000 m** olacaktır.
- Görselde üç düşey ortam anlatılır. Bu üretim yalnız **üst ortamın makro deniz tabanını** kapsar.
- Kullanıcının gemi güvenliği şartı nedeniyle deniz yüzeyinden itibaren **ilk 50 metre bütünüyle boş** bırakılır. Üretilecek jeolojik geometri **50–350 m derinlik aralığında** kalır.
- Açık koordinat kabulü: deniz yüzeyi **Z = 0 m**; aşağı yön negatif Z. Deniz tabanı ve büyük jeolojik oluşumların sınırları **Z = −350 m ile Z = −50 m** arasındadır. **−50 m < Z ≤ 0 m** aralığına geometri konulmaz.
- Oluşturulacak içerik: geniş sediment düzlükleri, kilometre ölçeğinde yükseltiler, derin çukurlar, uzun kanyonlar, geniş vadiler, uçurum ve fay basamakları, trench/oluk bölgeleri, ana tabanla ilişkili büyük kaya kütleleri ve deformasyon alanları.
- **350–1500 m orta kaya katmanı**, onun kapalı mağara/tünel sistemleri ve **1500 m+ alt ortam** bu aşamanın kapsamında değildir.
- Görselde gösterilseler bile bitki, mercan, canlı, balık, Neralit, küçük kaya, araştırma gemisi, buz parçaları, dekoratif nesneler ve hidrotermal efektler bu aşamada üretilecek varlıklar değildir.
- Görselin üst ortam panelindeki “Seyrek bitki ve mercan” ve “Küçük Neralit parçaları” ifadeleri, kullanıcının açık dışlamaları nedeniyle uygulanmaz.
- Procedural üretimin ana kontrolü **WORLD_SEED** olacaktır. Seed, ana sistemin bağlantılarını bozmadan makro şekillerin yerini, yönünü ve karakterini değiştirmelidir.
- Arazi yalnız her yere eşit dağıtılmış gürültüden oluşmamalıdır. Geniş sakin bölgelerle yapısal olarak yoğun bölgeler farklılaşmalı; kilometre ölçeğindeki formlar ortak jeolojik doğrultular ve havzalarla ilişkilendirilmelidir.

## 3. Üstten kompozisyon ve büyük jeolojik ilişkiler

1. **Kuzeyde daha geniş açık alan vardır.** Haritanın üst bölümünde açık mavi, daha kesintisiz bir saha görülür. Araştırma gemisi kuzey-orta/kuzeydoğuya yakın bu açıklıkta yer alır. Makro iskelette bunun karşılığı geniş ve sakin bir sediment düzlüğü olabilir.
2. **Haritanın ortasında enine bir kaya eşiği vardır.** Gri kaya alanları batı kenarından merkeze, ardından doğu kenarına uzanan düzensiz bir bant oluşturur. Bu, birbirinden kopuk dağlar yerine ilişkili bir yükselti/fay kuşağı için kompozisyon referansıdır.
3. **Güney yarısı daha parçalıdır.** Merkezden güneye doğru koyu mavi açıklıklar, gri kaya adaları ve dar boğazlar daha sıklaşır. İlk aşamada bu yoğunluk, birbirini kesen kanyonlar, oluklar ve bloklu yükseltilerle karşılanabilir.
4. **Doğu tarafında uzunlamasına bir koridor okunur.** Haritanın orta-doğu kesiminden güneydoğuya uzanan koyu mavi alan ve çevresindeki gri kütleler, kuzey-güney yönüne yakın uzun bir vadi/oluk için referanstır. Bu gözlem ölçekli bir kot ölçümü değildir.
5. **Batı ve güneybatıda geniş kaya sınırları görülür.** Kıyı/buz çerçevesine komşu gri kütleler, içteki mavi çanaklarla birlikte basamaklı bir geçiş oluşturur. Makro modelde sert eşiklerin geniş yamaç ve sediment etekleriyle bağlanması bu ilişkiyi korur.
6. **Çukurların boyutları ve biçimleri aynı değildir.** Kuzeybatıda daha küçük bir koyu çanak, orta-batıda uzun bir boşluk ve güneyde farklı genişliklerde derin alanlar bulunur. Yinelenen aynı krater şekli yerine birkaç farklı havza karakteri kullanılmalıdır.
7. **Kaya ve boşluk oranları eşit dağılmaz.** Kuzeydeki geniş açıklık ile güneydeki daha karmaşık alan arasındaki fark, kullanıcının bazı bölgeleri geniş ve boş bırakma isteğiyle uyumludur.
8. **Harita bir konsept şemasıdır.** Gri katman, mavi boşluk ve mor işaretler farklı derinlik katmanlarını üst üste anlatır. Bu şekillerin tamamını aynı derinlikte birebir kabartmaya çevirmek doğru bir kapsam aktarımı olmaz.
9. **Kesit çizimi düşey açıdan şematiktir.** Çizimde dik zirveler, büyük kemerler ve çok derin mağara katları vardır. Bunlar üst ortamın 50–350 m sınırına aynı oranlarda taşınamaz; bu aşamada yatay mesafe kilometrelerle, toplam düşey aralık ise en fazla 300 m ile sınırlıdır.

## 4. Görselden üretime aktarılacak temel fikir

Görselin sakin ve yoğun bölge ayrımı üretime aktarılmıştır: mevcut seed'de batı/güneybatıda geniş sediment ovası, kuzeyde sakin sahanlık, orta/doğuda ilişkili yükseltiler, dallanan kanyon ve uzun trench bulunur. Bu, konseptin aynı derinliğe birebir kopyası değil, 50–350 m sınırına uyarlanmış bir **kutba yakın deniz tabanı iskeletidir**. Görselin dekoratif renkleri, kristalleri, canlıları ve çok katlı derin dünyası ileriki aşamalara aittir. Görseldeki rota işaretleri ve önemli konum simgeleri de arazi geometrisi değildir.
