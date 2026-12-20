# 02 — Oyun Tasarım Dokümanı (GDD): NERALIT

> **Tek Cümlelik Pitch:** Bağımsızlığını yeni kazanmış Grönland'ın hurdaya çıkmış **devasa** araştırma gemisinde tek başınasın; kuzey buzullarının altından camsı pembe **Neralit** çıkar, analog makineleri doğru ayarlarla çalıştırıp bekleme süresinde pası sil ve gövdeyi kaynakla — derinlere indikçe de boş geminin sessizliği yerini telsiz sesine ve karanlık gizemlere bıraksın.

**Kapsam Etiketleri:**
- `[VS]` — **Vertical Slice (Milestone 1):** 1 tam oyun günü (~12–18 dk), **yalnızca saf çekirdek oynanış döngüsü**. *(Telsiz anlatısı, anomaliler ve bulmacalar bu aşamada bilinçli olarak dışarıda bırakılır.)*
- `[ALPHA]` — **Itch.io Alpha Demo (Milestone 2):** 3–5 oyun günü, Komuta Odası'nın aktifleşmesi, *Firewatch* tarzı telsiz anlatısı, ilk anomaliler, batık gemi bulmacaları ve sektörler arası gemi sürüşü.
- `[FULL]` — **Tam Oyun (Milestone 3):** Kıç güverte ağır vincinden indirilen tek kişilik mini denizaltı (+ döner kesici kolla Neralit kazma), derin Arktik çukurlar, 3 perdelik telsiz romantizmi ve Neralit gizeminin finali.

---

## 1. Tasarım Sütunları (Design Pillars)

1. **Üretken Yalnızlık (Productive Isolation):** Bekleme süresi boşluk değil, oyuncuya gemiyi sahiplenme alanıdır. Eski ekipmanla **analiz süreleri tam oyunda 5–10 dakikaya kadar çıkabilir** (*Voices of the Void* ritmi; yükseltmelerle kısalır ve `ScriptableObject` üzerinden ayarlanır). Bu süre boyunca oyuncu pas siler, delik kaynaklar, enerji dağıtımını kontrol eder, çay/kahve alır ve gemiyi kendine ait bir yuvaya dönüştürür.
2. **Dokunsal Retro Teknoloji (Tactile Analog):** Parlak neon hologramlar yerine klikleyen şalterler, titreyen analog ibreler, yeşil CRT sonar ekranı ve düşük çözünürlüklü pütürlü yüzeyler.
3. **Cozy Baz, Tekinsiz Çatlak (Cozy-Uncanny):** Gemi sıcak, tanıdık ve düzenlenebilir bir sığınaktır. Gerilim jump-scare ile değil; o güvenli rutinin beklenmedik bir sonar blipi veya telsiz sesiyle hafifçe bozulmasıyla kurulur.
4. **Sesten Doğan Duygusal Bağ (Radio Intimacy):** Oyunda fiziksel olarak tek bir insan NPC bile yoktur. Hem tüm duygusal sıcaklık hem de anlatı/romantizm hattı, *Firewatch*'tan ilham alan seçimli telsiz sohbetleriyle taşınır.

---

## 2. Evren & Lore

Yakın alternatif gelecekte Grönland (*Kalaallit Nunaat*) tam bağımsızlığını kazanmıştır. Ancak ekonomisi kırılgandır ve dünyadaki büyük güçlerin gözü hâlâ adanın kuzey sularındadır. Sebebi tek bir maden: **Neralit**.

- **Neralit Nedir?** Sadece aşırı soğuk ve yüksek basınçlı Arktik deniz tabanında oluşan, açık pembe renkli, yarı saydam ve **camsı** bir kristal mineral. Kırıldığında hafif çan/cam tınısı verir ve yüksek saflıkta olağanüstü enerji/akustik rezonans özellikleri taşır.
- **Neden Tek Başınasın?** Hükûmetin araştırma bütçesi kısıtlıdır. Mürettabatlı modern bir gemi göndermek yerine, hurdaya ayrılmaktan son anda kurtarılan büyük bir araştırma gemisi ve tek bir saha araştırmacısı (sen) kuzeye gönderilir.
- **Kıyıdaki Tek Bağ:** Nuuk'taki küçük koordinasyon istasyonundan sana vardiya kontrolü yapan, raporlarını işleyen ve zamanla geceleri soğuğun ağırlığını paylaştığın telsiz operatörü (**Nivi** — çalışma ismi).
- **Derindeki Gizem:** Neralit saflığı arttıkça makinelerde tuhaf parazitler, düşük frekanslı yankılar ve buzların altında önceki keşiflerden kalan unutulmuş batıklar ortaya çıkmaya başlar.

---

## 3. Konsept Görseller (Sanat Yönü Referansları)

![Arktik alacakaranlıkta kuzey ışıkları altında gerçekten büyük, çok güverteli ve kıç vinçli Grönland araştırma gemisi](ConceptArt/concept_01_arctic_ship_exterior.png)

![Ayrı Islak Laboratuvar: sonar/telsiz olmadan sadece basınçlı yıkama tankı, kalibrasyon düğmeli analog spektrometre, pembe Neralit ve sıcak masa lambası](ConceptArt/concept_02_ship_lab_interior.png)

![Sığ dalış: elmas/buz kazmasıyla pembe Neralit kristallerini kırma ve yukarıda geminin paslı silüeti](ConceptArt/concept_03_neralit_dive.png)

![Geç oyun: tek kişilik sarı-paslı mini denizaltının uzanan kablo/kolu ve dönen kesici başlığıyla dev Neralit damarını kazması](ConceptArt/concept_04_minisub_abyss.png)

![Komuta Odası (ayrı oda): yeşil CRT sonar ekranı, analog osiloskop, deniz telsizi, Grönland haritaları ve sıcak tavan lambası](ConceptArt/concept_05_command_room.png)

![Karanlık dev gemi koridoru ve analog güç dağıtım/şalter panosu: benzin tasarrufu için kapatılmış ışıklar ve paslı çelik duvarlar](ConceptArt/concept_06_ship_corridor_power.png)

![Kıç güverte ve ağır vinç (davit crane): suya indirilen mini denizaltı, dalış merdiveni ve ekipman rafı](ConceptArt/concept_07_aft_deck_crane.png)

1. **Dış Görünüm (`[VS]`/`[ALPHA]`):** Gerçek bir araştırma gemisinden belirgin biçimde büyük, çok güverteli ve büyük bölümü karanlık gövde; kıç güvertede ağır vinç silüetiyle hem **ürpertici yalnızlık ölçeğini** hem de gelecekte kişiselleştirilebilir geniş alanı ilk saniyeden kurar.
2. **Ayrı Islak Laboratuvar (`[VS]`):** Sonar, telsiz ve osiloskoptan arındırılmış saf analiz odası. Sadece manuel valfli yıkama/tuz arındırma tankı, kalibrasyon düğmeli analog spektrometre, parlayan pembe Neralit ve sıcak masa lambası.
3. **Sığ Dalış & Kazma (`[VS]`):** Erken oyunun dokunsal eylemi. Buz kütlelerinin arasından süzülen turkuaz ışık ve yukarıda demirli dev geminin gölgesi oyuncuya hem özgürlük hem de hafif ürperti verir.
4. **Tek Kişilik Mini Denizaltı & Döner Kesici Kol (`[FULL]`):** İlerleyişin zirve fantezisi. Dış vinçten indirilen denizaltı, önünden uzanan kablo/mekanik kol ve ucundaki **dönen kesici başlıkla** dev pembe Neralit damarlarını doğrudan kazar.
5. **Ayrı Komuta Odası (`[ALPHA]`):** Köprüye yakın/bir alt güvertede yer alan elektronik ve haberleşme merkezi: yeşil CRT sonar, analog osiloskop, telsiz ve Grönland deniz haritaları (Islak Lab'dan tamamen izole).
6. **Büyük Koridor & Güç Dağıtım Panosu (`[VS]`):** Devasa geminin neden çoğunlukla karanlık ve ürpertici olduğunu mekanik olarak da anlamlandıran şalterli güç/ısı dağıtım panosu — benzin tasarrufu için kullanılmayan hatlar kapatılır.
7. **Kıç Güverte, Dalış Platformu & Ağır Vinç (`[VS]`/`[FULL]`):** Erken oyunda dalış merdiveni ve kazmayla suya girilen nokta, geç oyunda aynı güvertedeki ağır vince asılı mini denizaltının indirildiği merkez.

---

## 4. Çekirdek Oynanış Döngüsü

```mermaid
flowchart TD
    A["1. Hazırlık [VS]<br/>O2 / ısı / kazma & yakıt kontrolü"] --> B["2. Dalış & Neralit Çıkarma [VS]<br/>Sığ dalış + kazma<br/>[FULL] Vinçli mini denizaltı + döner kesici kol"]
    B --> C["3. Oyunlaştırılmış Lab Ayarı [VS]<br/>Yıkama valfleri + spektrometre<br/>analog kalibrasyonu (aktif oynanış)"]
    C --> D["4. Analiz Bekleme & Bakım [VS]<br/>Makine çalışırken pas silme,<br/>gövde kaynağı, yakıt ekleme"]
    D --> E["5. Saflık Onayı & Satış [VS]<br/>Ekipman / takım yükseltme"]
    E --> A
    D -.-> F["[ALPHA] Yan Katman:<br/>Komuta Odası, Telsiz,<br/>Anomali & Batık Bulmacaları"]
    F -.-> E
```

**Tipik 1. Gün Akışı — Saf Çekirdek Döngü (`[VS]`, ~12–18 dk):**
1. **00:00–02:00:** Devasa geminin içinde uyanış, Islak Lab ve dalış platformunu keşif, O2/soğuk ve jeneratör kontrolü.
2. **02:00–06:30:** Kıç platformdan soğuk sığ suya giriş, 3 adet Neralit nodunu kazmayla kırma, O2/soğuk baskısıyla gemiye dönüş.
3. **06:30–10:00:** Numuneleri **Yıkama Tankı**'na koyup basınç/sıcaklık valflerini ayarlama → yıkama çalışırken ilk bakım turu. Ardından **Spektrometre**'de frekans/voltaj ibresini yeşil banda kalibre edip analiz sayacını başlatma.
4. **10:00–13:30:** Analiz sürerken aktif bekleme penceresi: geminin pasını silme, sızan gövde deliğini kaynaklama ve jeneratöre yakıt ekleme.
5. **13:30–15:30:** Analiz çıktısını alma, satış terminalinden teslim etme, 1 yükseltme satın alma ve 1. Günü kapatma.

*(Not: Telsiz sohbetleri, anomaliler ve bulmacalar çekirdek döngüyü şişirmemek için bilinçli olarak `[ALPHA]` aşamasına bırakılmıştır.)*

---

## 5. Gemi Ölçeği, Yerleşimi & Açılan Bölümler

**Gemi Ölçeği Felsefesi:** Bu gemi **gerçek bir araştırma gemisinden belirgin biçimde daha büyüktür.** İki temel sebebi vardır:
1. Tek başına dev, yarı karanlık ve boş koridorlar arasında yürümenin yarattığı **yalnızlık ve ürperticilik hissini** maksimize etmek.
2. İleride (`[ALPHA]`/`[FULL]`) oyuncunun temizleyip boyayarak **kişiselleştirebileceği çok daha fazla yaşam/çalışma alanı** sunmak.

**Oda Ayrımı Kuralı:** Islak Laboratuvar ile elektronik/haberleşme ekipmanlarının bulunduğu Komuta Odası **kesinlikle ayrı mekanlardır.** Ayrıca geç oyun mini denizaltısı için özel bir iç hangar/moonpool yapılmaz; denizaltı güvertedeki **ağır dış vince (davit crane)** bağlı şekilde durur ve oradan suya indirilir.

| Bölüm | Durum | İşlevi |
| :--- | :---: | :--- |
| **Islak Laboratuvar (Wet Lab)** | `[VS]` | **Sadece maden işleme:** basınçlı yıkama tankı, kalibrasyonlu analog spektrometre, numune tezgâhı ve satış/veri kutusu. *(Sonar, radyo, telsiz, osiloskop burada değildir.)* |
| **Kıç Güverte / Dalış Platformu** | `[VS]` | Suya giriş–çıkış merdiveni, dalış ekipmanı askısı, kazma/fener şarjı. |
| **Jeneratör & Alt Gövde** | `[VS]` | Yakıt dolum tankı, sızdıran/kaynaklanacak gövde bölümü, sigorta paneli. |
| **Geniş Boş/Kilitli Koridorlar** | `[VS]` → `[FULL]` | `[VS]`'de büyük ölçeği ve yalnızlığı hissettiren karanlık/kilitli alanlar; ileride temizlenip açılan yaşam alanları. |
| **Komuta Odası (Command Room)** | `[ALPHA]` | **Köprüye yakın / bir alt güvertede ayrı oda:** yeşil CRT sonar ekranı, osiloskop, radyo, telsiz konsolu ve telemetri panelleri. |
| **Köprü / Dümen (Bridge)** | `[ALPHA]` | Sektörler arası gemi sürüşü, dümen, gaz kolu ve dış projektörler. |
| **Kilitli Mürettabat Kamaraları** | `[ALPHA]` | Geniş, birden fazla odaya yayılmış kişisel yaşam/yatak, poster, kupa, raf ve dekorasyon alanı. |
| **Arşiv / Kaset Odası** | `[ALPHA]` | Eski sefer kayıtlarının dinlendiği ve bulmaca notlarının dizildiği oda. |
| **Kıç Güverte Ağır Vinci (Davit Crane)** | `[FULL]` | Özel moonpool hangarı yerine **dış vince asılı duran** tek kişilik sarı mini denizaltının indirildiği, çekildiği ve bakımının yapıldığı nokta. |

---

## 6. Neralit Madeni & Analog Laboratuvar Makineleri

Bu bölüm, **mekatronik mühendisliği** kimliğinin doğrudan oyun mekaniğine dönüştüğü alandır.

### Neralit Saflık Dereceleri
| Sınıf | Görünüm & İşaret | Derinlik / Araç | Değer Çarpanı |
| :---: | :--- | :--- | :---: |
| **D — Bulanık** | Koyu gri-pembe damar, mat kırılma | 0–15m / Kazma `[VS]` | 1.0× |
| **C — Tuzlu** | Soluk pembe, yüzeyde tuz kabuğu | 10–25m / Kazma `[VS]` | 1.6× |
| **B — Saydam** | Parlak açık pembe, net cam yansıması | 25–50m / Termal + Pnömatik `[ALPHA]` | 2.8× |
| **A — Rezonant** | Nabız gibi hafif ışıma, vuruşta çınlama | 50–120m / Mini Denizaltı `[FULL]` | 4.5× |
| **S — Cam Kalp** | Saf kristal prizma, sonar/telsiz paraziti yaratır | 120m+ / Derin Çukur `[FULL]` | 8.0× |

### Oyunlaştırılmış Analog Laboratuvar Zinciri (2 Aşamalı Akış)

Makineler "at ve bekle" şeklinde pasif değildir. Her makine önce **kısa, dokunsal bir analog ayar/kalibrasyon mini-oyunu** ister; doğru ayar yapıldığında **otomatik analiz bekleme süresi** başlar ve oyuncuya pas silme/kaynak/yakıt için üretken zaman penceresi açılır:

1. **Tuz Arındırma & Yıkama Tankı (`[VS]`):**
   - *Aşama 1 — Aktif Ayar:* Numuneyi koy, manuel pirinç valflerle **su basıncını ve sıcaklığını** hedef yeşil banda getir (yanlış basınç yüzeyi aşındırıp değer düşürür).
   - *Aşama 2 — Bekleme Süresi (`ScriptableObject` ayarlı):* Su köpüğü, düşük devir motor uğultusu ve basınç ibresi eşliğinde kendi kendine yıkanır; oyuncu bu sırada pas siler/enerji dağılımını kontrol eder. *(Örn. `[VS]` testlerinde 45–90 sn; tam oyunda ilk ekipmanla daha uzun.)*
2. **Analog Saflık Spektrometresi (`[VS]`):**
   - *Aşama 1 — Aktif Kalibrasyon:* Numuneyi cam silindire kilitle, **frekans ve voltaj/kazanç düğmelerini** çevirerek yay sönümlemeli (damped) analog ibreyi rezonans bandında sabitle (ayar hassasiyeti = saflık ölçüm doğruluğu ve satış bonusu).
   - *Aşama 2 — Uzun Analiz Bekleme Süresi (`ScriptableObject` ayarlı):* Pembe ışık taraması, tıkırtılı röle sesleri ve kağıt şerit çıktısı sürerken oyuncu gemi bakımına ve günlük işlere vakit ayırır. **Tam oyunda eski cihazlarla analiz süresi 5–10 dakikayı bile bulabilir;** kesin süre dengesi playtestlerle verilir ve yükseltmelerle belirgin biçimde kısalır.
3. **Ultrasonik Ayırıcı (`[ALPHA]`):** Büyük damarlardan yüksek saflıklı çekirdeği bozmadan ayırır. Aşırı güç kristali çatlatır; doğru denge S/A potansiyelini korur.
4. **Hidrofon & Rezonans Testi (`[FULL]`):** A/S sınıfı Neralit'in yaydığı gizemli frekansları Komuta Odası'ndaki osiloskopla eşleştirip bulmacaları çözmeyi sağlar.

---

## 7. Dalıştan Tek Kişilik Denizaltıya Ölçeklenme

| Aşama | Kapsam | Ekipman & Araç | Derinlik | Erişilen İçerik |
| :--- | :---: | :--- | :---: | :--- |
| **Erken Oyun** | `[VS]` | Eski dalış takımı, kısa O2 tüpü, **elmas/buz kazması**, kafa feneri | 0–25m | Sığ buz altı rafları, D/C sınıfı küçük Neralit nodları |
| **Orta Oyun** | `[ALPHA]` | **Termal dalış takımı**, gelişmiş tüp/halat, **pnömatik kırıcı** | 25–65m | Eski batık gemiler, kaset kayıtları, B sınıfı damarlar |
| **Geç Oyun** | `[FULL]` | **Kıç vinçten indirilen tek kişilik mini denizaltı** (balast, çift far, CRT sonar, **uzanan kablo/mekanik kol ve ucunda dönen kesici başlık**) | 65–250m | Derin Arktik çukurlar, dev A/S sınıfı Neralit damarlarını doğrudan denizaltıdan keserek çıkarma, ana gizemin kalbi |

---

## 8. Gemi Bakımı, Benzin/Enerji Dağıtımı & Kişisel Rasyon

Bu üç sistem tasarım ve kod mimarisi olarak **birbirinden bilinçli biçimde ayrılmıştır.** Amaç hardcore bir hayatta kalma tablosu kurmak değil; oyuncuya keyifli, hafif planlama gerektiren bir gemi yaşam ritmi vermektir.

### 8.1 Fiziksel Gemi Bakımı (`Maintenance`)
- **Pas Silme & Boyama (`[VS]`):** Tel fırça/kazıyıcıyla paslı paneller temizlenir; temiz yüzey görsel olarak parlar ve geminin genel "bakım yüzdesini" yükseltir.
- **Gövde Kaynağı (`[VS]`):** Eski gövdede oluşan küçük çatlaklar ve su sızıntıları kaynak aparatıyla kapatılır (kıvılcım + ısı sesi).

### 8.2 Benzin & Hafif Enerji Dağıtımı (`PowerGrid` — Bakımdan Ayrı)
Benzin yalnızca gemiyi yürütmek için değil; **ısıtma** ve **elektrik şebekesini** de besleyen ortak kaynaktır:
- **Ortak Şalter Panosu (`[VS]`):** Oyuncu tek bir benzin deposundan **Isıtma**, **Islak Laboratuvar**, **Koridor/Oda Aydınlatması** ve (`[ALPHA]`'da) **Komuta Odası** ile **Ana Motor/Sevk** hatlarını ayrı ayrı açıp kapatabilir.
- **Hafif Taktiksel Planlama:** Oyuncuyu bunaltmayan ama küçük kararlar aldırtan denge: *"Kullanmadığım arka koridorun ışığını ve ısısını kapatayım", "Lab analizi sürerken gücü oraya yönlendireyim", "Benzin ikmaline şu kadar var, gereksiz tüketim yapmayayım."*
- **Atmosfer Sinerjisi:** Gereksiz yakıt harcamamak için dev geminin büyük kısmını karanlık ve soğuk bırakmak, hem mekaniği hem de yalnız/ürpertici sanat yönünü organik olarak birbirine bağlar.

### 8.3 Kişisel Rasyon & Cozy Yuvalanma (`Survival` & Nesting)
- **Yiyecek & Sıcak İçecek (`[VS]`/`[ALPHA]`):** Gemi bakımından bağımsız, hafif ikmal/tüketim döngüsü. Suda düşen vücut ısısı sıcak bir bölmede toparlanır; kupa kahve/çorba küçük ama sıcak bir mola ritüelidir (cezalandırıcı ani ölüm yok).
- **Yuvanı Kurma (`[ALPHA]`/`[FULL]`):** Satış gelirleriyle lamba, poster, bitki, plak/radyo kaseti ve depo rafı alıp devasa geminin geniş odalarını tamamen kendine göre düzenleme özgürlüğü.

---

## 9. Anlatı, Yan Gizemler & Telsiz Romantizmi (`[ALPHA]` / `[FULL]` — Çekirdek Döngü Sonrası Katman)

> **Kapsam Notu:** Telsiz sistemi, anomaliler ve bulmacalar teknik olarak ana oynanış döngüsünün dışında kalan yan/anlatı katmanlarıdır. Bu yüzden **`[VS]` aşamasında yapılmaz**; çekirdek döngü sağlamlaştıktan sonra `[ALPHA]` ve `[FULL]` fazlarında geminin Komuta Odası ile birlikte devreye girer.

- **Telsiz Partneri — Nivi (Nuuk Kıyı İstasyonu):** Esprili, yorgun, zaman zaman alaycı ama dikkatli bir operasyon sorumlusu. İlk başta sadece koordinat ve kota sorarken, geceleri yalnızlığın ortak paydasında gerçek bir bağ kurulur.
- **Diyalog Sistemi:** *Firewatch* tarzı, oyuncu hareket halindeyken veya Komuta Odası konsolu başındayken kısa zamanlı/esnek 2–3 yanıt seçimi; cevap vermemenin de (*sessizlik*) bir karşılığı vardır.
- **3 Perdelik Ark:**
  - **Perde 1 — Görev ve Rutin (`[ALPHA]`):** Komuta Odası'nın aktifleşmesi, Nivi ile resmiyetin kırılıp karşılıklı şakaların başlaması. İlk tuhaf sonar/hidrofon yankısı.
  - **Perde 2 — Buzun Altındaki Hafıza (`[ALPHA]`/`[FULL]`):** İlk batık gemi ve eski araştırmacıların kasetleri. Neralit'in sadece bir maden değil, derinlerde akustik bir rezonans ağı oluşturduğunu keşfetmek. Nivi'nin geceleri resmi mesaisi dışında seni araması, duygusal yakınlaşma ve kıyı istasyonundaki siyasi baskı.
  - **Perde 3 — Cam Kalp ve Kavuşma (`[FULL]`):** Vinçli mini denizaltı ve döner kesici kol ile en derin çukurdan S-sınıfı örneği çıkarma, fırtınalı kutup gecesinde geminin ve telsizin kritik sınavı; tüm gizemin çözülmesi ve görev sonunda **Nuuk limanında Nivi ile fiziksel kavuşma** finali (oyuncunun sadece sonunda yüz yüze geldiği sıcak kapanış).

---

## 10. Görsel Stil & Ses Tasarımı Rehberi

### Görsel Kurallar (Retro + Low-Poly)
- **Geometri:** Keskin, okunaklı low-poly silüetler; yüksek poligonlu organik detay yok.
- **Dokular:** Küçük çözünürlüklü (256–512px) pütürlü, hafif çizikli/paslı endüstriyel yüzeyler; uzak mesafede yumuşak sis.
- **Işık Kontrastı:** Dışarısı daima soğuk ve sisli, geminin içi ise küçük ama sıcak tungsten lambalarla aydınlatılmış.
- **Ekran İçi Retro Dokunuş:** Hafif film grain/dither ve yalnızca CRT/sonar yüzeylerinde tarama çizgisi (scanline).

### Ana Renk Paleti
| Rol | Renk Adı | Hex Kodu | Kullanım |
| :--- | :--- | :---: | :--- |
| Dış Ortam / Soğuk | Arktik Kayrak Mavisi | `#223344` | Gökyüzü sisi, buzul gölgeleri, gece suyu |
| Derin Su | Derin Deniz Petrolü | `#142F38` | Dalış ve mini denizaltı arka planı |
| Gemi / Eski Metal | Oksit Pas Turuncusu | `#9B4A2E` | Gemi gövdesi, pas lekeleri, vinçler |
| Sığınak / Cozy | Sıcak Tungsten Sarısı | `#F0A84B` | Masa lambası, köprü ışıkları, denizaltı farları |
| **İmza Vurgu (Hero)** | **Camsı Açık Pembe Neralit** | `#F4A7C3` | **Neralit kristalleri, spektrometre ışıması** |

### Ses Tasarımı Katmanları
1. **Dış Katman:** Kesintisiz ama dinamik kutup rüzgarı, buz kütlelerinin yavaş sürtünme sesi.
2. **Gemi Katmanı:** Metal gövdenin derinden gıcırdaması, jeneratörün sabit ritmik uğultusu, sıcak lamba/sigorta cızırtısı.
3. **İş & Dokunsal Sesler:** Kazmanın kristal üzerinde bıraktığı **cam tınısı**, pas fırçası hışırtısı, kaynak arkı çatırtısı, spektrometrenin mekanik röle klikleri.
4. **Su Altı:** Boğuk basınç uğultusu, nefes/regülatör ritmi, derinlerden gelen çok seyrek ve belirsiz balina/metal yankıları.
5. **Telsiz:** Çağrı açılış/kapanış bip sesi, ince beyaz gürültü ve sıcak, yakın insan sesi hissi.
