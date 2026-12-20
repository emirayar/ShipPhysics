# 01 — Pazar, Referans ve Risk Analizi

> **Proje Çalışma Adı:** NERALIT  
> **Tür:** Cozy-Uncanny Job Sim / Atmosferik Keşif & Anlatı  
> **Hedef Platform & Motor:** PC (Steam / itch.io) — Unity 6 (URP)  
> **Geliştirme Modeli:** Solo geliştirici + AI ajan destekli temiz mimari  

---

## 1. Pazar Konumlandırması: "Cozy-Uncanny Job Sim" Nişi

Bağımsız oyun pazarında son yıllarda çok belirgin bir boşluk ve açlık oluştu: oyuncular ne klasik "jump-scare" korku yorgunluğunu istiyor, ne de çatışmasız/ruhsuz bir çiftlik simülatörünü. Asıl ilgi çeken kesişim şu formülde yatıyor:

> **Dokunsal & Meditatif İş Rutini** + **Kasıtlı Bekleme Süresi (Downtime)** + **Yuvanı Kurma / Temizlik (Nesting)** + **Tekinsiz Rutin Kırılması** + **Sıcak Bir Telsiz Bağı**

Bu nişin ticari ve topluluk açısından 3 büyük avantajı vardır:
1. **Yayıncı (Streamer / YouTube) Dostudur:** *Voices of the Void* ve *Dredge*'de olduğu gibi sakin bir pas silme ya da maden analizi anının ortasında sonarda/telsizde beliren açıklanamaz bir anomali, doğal ve viral "klip anları" üretir.
2. **Düşük Üretim Maliyeti, Yüksek Duygusal Etki:** Dev açık dünya, kalabalık NPC veya sinematik yüz animasyonu gerektirmez. Atmosfer; ışık, sis, analog sesler, kısıtlı görüş ve yalnızlık psikolojisiyle kurulur.
3. **Benzersiz Tema Kancası (Hook):** *"Bağımsızlığını yeni kazanmış, bütçesi kıt Grönland'ın hurdaya ayrılmış araştırma gemisinde tek başına çalışan bir maden araştırmacısı; pembe camsı Neralit madeni ve telsizdeki tek insan."* — Steam vitrininde tek cümleyle rakiplerden ayrışır.

---

## 2. Referans Oyun Karşılaştırma Tablosu

| Referans Oyun | Ne Alıyoruz? | Neden Uzak Duruyoruz? | Solo Geliştirici Dersi |
| :--- | :--- | :--- | :--- |
| **Voices of the Void** | Kasıtlı yavaş işleme süreleri (analiz/indirme beklerken gemiyi temizleme, tamir etme, düzenleme özgürlüğü); "evim/üssüm" hissi veren güvenli alanın ufak anomalilerle çatlatılması; dokunsal fiziksel objeler. | Aşırı dağınık sandbox karmaşası, rehbersiz bırakma, yüzlerce rastgele meme/şaka olayı ve sonsuz geliştirme süreci (alpha tuzağı). | Çekirdek döngüyü az ama yüksek kaliteli 2–3 dokunsal makineye sabitle; her temizlik/tamir eyleminin net bir görsel-işitsel geri bildirimi olsun. |
| **Firewatch** | Fiziksel olarak hiç görmediğimiz bir telsiz partneriyle kurulan sıcak, esprili ve duygusal ilişki; zamanlanmış/seçimli diyalog temposu; doğal seslendirme veya güçlü tipografi/telsiz efekti. | Yüksek bütçeli orman sanatı, profesyonel sinematik yürüyüş rotaları ve yoğun seslendirme maliyeti. | Sıfır insan karakter modeli ve sıfır yüz animasyonu ile en yüksek duygusal bağı kurmanın anahtarı **ses/metin ritmi ve telsizdeki samimiyettir.** |
| **Dredge** | Temiz low-poly silüetler, güçlü renk paleti (soğuk deniz vs. sıcak lamba), kısa ama tatmin edici döngü (çık → çıkar → dön → sat → geliştir), denizdeki gizemli/kozmik gerilim tonu. | Geniş açık deniz haritası, onlarca balık/envanter varyasyonu ve kompleks harita içi ticaret ağı. | Küçük ama yoğun tek bir koy/sektörle başla (`[VS]`); her yeni derinlik katmanı bir upgrade ödülü hissi versin. |
| **Subnautica: Below Zero** | Arktik buz altı ışık hüzmeleri, soğuk/ısı hayatta kalma duygusu, sığ dalıştan araçla derinliğe inme ölçeklenme hissi (dalış takımı → denizaltı). | Büyük stüdyo ölçeğinde biyom çeşitliliği, üs inşa etme sistemi, karmaşık düşman yapay zekası ve dev ekoloji yükü. | **Asla ekoloji ve biyom detayına ilk aşamada girme.** Az sayıda güçlü silüet (buzul, bazalt kaya, parlayan pembe Neralit damarı) yeterlidir. |
| **Iron Lung** | Kısıtlı görüş, analog ibreler, sesle yön bulma ve "dışarıda ne olduğunu tam görmemenin" yarattığı yoğun gerilim; tek bir dev mekanik alanın mükemmel kullanımı. | Aşırı cezalandırıcı ve tamamen klostrofobik tekdüzelik (bizde *cozy* nefes alma alanı korunmalı). | Derin su / tek kişilik denizaltı aşamasında kamerayı kısıtlamak ve analog sonar/hidrofon seslerine yaslanmak hem atmosferi uçurur hem sanat yükünü düşürür. |
| **The Long Dark** | Arktik yalnızlık, rüzgar/buz/fener sesi, sığınak sıcaklığı (türkiye/kuzey soğuğuna karşı içerideki sıcak lamba kontrastı), sade ama okunaklı arayüz. | Ağır hayatta kalma cezaları (ani donma, parazit, detaylı giysi kondisyon yönetimi). | Hayatta kalma metrikleri (oksijen, soğuk, yakıt, yemek) **oyuncuyu bezdirmek için değil, eve dönme ve ritim kurma hissi için** var olmalı. |

---

## 3. Psikolojik Döngü Analizi (Cozy-Uncanny Motoru)

Oyunun duygusal gücü, oyuncunun **rahatlama** ve **ürperme** duyguları arasında bilinçli bir sarkaç kurmasına dayanır.

```mermaid
flowchart LR
    A["Güvenli Baz<br/>(Cozy Baseline)<br/>Sıcak lamba, kahve, gemi"] --> B["Sığ/Derin Dalış<br/>& Neralit Çıkarma<br/>(Gerilim & Çaba)"]
    B --> C["Analog Lab İşleme<br/>(Kasıtlı Bekleme Süresi)"]
    C --> D["Üretken Yuvalanma<br/>(Pas sil, kaynak yap,<br/>yakıt ekle, düzenle)"]
    D --> E["Rutin Kırılması<br/>(Sonar blipi, telsiz paraziti,<br/>açıklanamaz ses)"]
    E --> F["Telsiz Çapası<br/>(Partnerle konuşma,<br/>duygusal rahatlama)"]
    F --> G["Satış & Yükseltme<br/>(Daha derin, daha saf Neralit)"]
    G --> A
```

**Tasarım Kuralı (Kademeli İnşa & Altın Oran):**  
- **Milestone 1 (`[VS]`) — Saf Çekirdek Döngü:** Önce yalnızca temel oynanış döngüsü (Devasa gemide dolaşma → Sığ dalış & Neralit kazma → Oyunlaştırılmış analog yıkama/kalibrasyon + bekleme süresi → Pas silme, kaynak & yakıt → Satış & yükseltme) baştan sona kusursuz ve keyifli hale getirilir. **Telsiz anlatısı, anomaliler ve bulmacalar bu aşamada bilinçli olarak dışarıda bırakılır.**
- **Milestone 2/3 (`[ALPHA]`/`[FULL]`) — Altın Oran:** Çekirdek döngü sağlamlaştıktan sonra oyuncunun %75'i **rahatlatıcı üretkenlik ve keşif**, %20'si **hafif yalnızlık/tekinsizlik** (devasa boş gemi + atmosfer), yalnızca %5'i **net anomali anı** olacak şekilde yan katmanlar eklenir. Sürekli korkutulan oyuncu alışır; güvende olduğunu hisseden oyuncu tek bir beklenmedik telsiz tıkırtısında bile gerilir.

---

## 4. `ShipPhysics` Otopsisi & Solo Risk Matrisi

Önceki proje olan `ShipPhysics` incelendiğinde, burnout'un fikirden değil **yanlış üretim sırasından** kaynaklandığı net şekilde görülmüştür.

| Risk / Burnout Tuzağı | `ShipPhysics`'te Ne Oldu? | NERALIT Projesinde Kesin Önlem |
| :--- | :--- | :--- |
| **1. Ekoloji & Cila Bataklığı** | Neralit, laboratuvar, pas temizleme veya telsiz henüz yokken `Assets/Ship/Editor/` altında 35+ tek seferlik AI ekoloji/mercan/kaya script'i (`CorallineRockCoating`, `LowerGardenDensityRevision`, `EcologyBenchmark`...) birikti. | **Greybox Kapısı:** 1. Gün çekirdek döngüsü (Dal → Kaz → Analiz Et → Pas Sil → Telsizde Konuş → Sat) tamamen küplerle baştan sona oynanmadan **sıfır** ekoloji, mercan, kaya shader'ı veya cila yapılacak. |
| **2. "15. Revizyon" ve Model Çalkantısı** | `Odysseyus_Ship_v04` → `v08` arasında sürekli yeni gemi modeli ve sahne değiştirme script'leri üretildi. | Tek bir sabit ölçekli greybox gemi yerleşimi (`Metric Grid`) kilitlenecek. Sanat geçişi tek seferde, low-poly modüler parçalarla yapılacak. |
| **3. Yedek Sahne Çöplüğü** | `BeforeEcologyOptimization`, `BeforeFullEcologyExpansion`, `ShipWalkthrough_BeforeSonar_*` gibi 10'dan fazla kopya `.unity` sahnesi oluştu. | **Tek Üretim Sahnesi** kuralı (`Main_Arctic.unity`). Yedek alma işi `.unity` kopyalayarak değil, yalnızca **Git commit / branch** ile yapılacak. |
| **4. Sanat / Animasyon Yükü** | Gerçekçi veya yüksek detaylı su altı dünyası solo geliştiriciyi hızla yorar. | **Retro + Low-Poly** sanat yönü, sıfır insan karakter modeli, sıfır yüz animasyonu. |
| **5. AI Koduna Yabancılaşma** | AI hızlı kod yazar; ancak mimari dağıldığında proje kontrolden çıkar ve mülakatta kodu açıklamak imkânsızlaşır. | `GEMINI.md` kuralı: Her sistem değişiminde 3 maddelik mimari özet zorunlu; veri `ScriptableObject`'lerde, davranış küçük tek-sorumluluklu C# sınıflarında tutulacak. |
| **6. Scope Şişmesi (Tam Oyun Baskısı)** | Denizaltı, batıklar, telsiz, bulmacalar, tüm gemi sürüşü ve romantizm arkı aynı anda düşünülünce "bitmeyecek" hissi doğar. | Her özellik `[VS]`, `[ALPHA]` veya `[FULL]` etiketi taşır. **`[VS]` yalnızca saf çekirdek oynanış döngüsünü içerir**; telsiz, anomaliler ve bulmacalar çekirdek döngü bittikten sonra `[ALPHA]`/`[FULL]` fazlarında eklenir. |

---

## 5. Oyun İsmi Adayları

| Aday İsim | Güçlü Yönü | Kullanım Notu |
| :--- | :--- | :--- |
| **NERALIT** | Kısa, akılda kalıcı, telaffuzu hem Türkçe hem İngilizcede aynı; doğrudan oyunun gizemli pembe madenine odaklanır. | Steam ve itch.io'da logo tipografisi pembe camsı dokularla çok şık durur. **(En güçlü aday)** |
| **68° North: Neralit** | Grönland / Arktik koordinat hissi verir, araştırma görevi atmosferini anında anlatır. | Biraz daha teknik/belgesel tınısı taşır. |
| **Pale Seam (Soluk Damar)** | Hem açık pembe Neralit damarına hem de buz/deniz altı çatlaklarına şiirsel bir gönderme yapar. | İngilizce pazarda *Dredge*/*Firewatch* tadında edebî bir isimdir. |
| **Frost & Glass (Buz ve Cam)** | Arktik soğuk ile camsı pembe madenin dokusal kontrastını vurgular. | Aramada biraz genel kalabilir; alt başlıkla güçlendirilebilir. |
| **Kalaallit Drift** | Grönland'ın yerel adı (*Kalaallit Nunaat*) ile yalnız sürüklenme hissini birleştirir. | Kültürel özgünlük yüksek ama global telaffuzda ilk bakışta zor olabilir. |
