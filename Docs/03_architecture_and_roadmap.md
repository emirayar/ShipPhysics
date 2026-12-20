# 03 — Teknik Mimari, Ajan Protokolü ve Yol Haritası

> **Aktif Proje Kökü:** `C:\Users\emira\ShipPhysics` (`ShipMechanics` branch) — **Aktif Sahne:** `Assets/Scenes/ShipWalkthrough.unity`  
> **Strateji:** Mevcut çalışan çekirdek sistemler (`Assets/Ship/`) korunup yeniden kullanılır; tüm yeni oyun döngüsü modülleri temiz `Assets/_Project/` altında yaşar.  
> **Amaç:** Dağınıklığı ve burnout döngüsünü önleyen **Unity 6 (`6000.7.1f1`, URP `17.7`)** mimarisi, **Antigravity + Resmi Unity CLI (`com.unity.pipeline 1.2`) + Blender 5.3.1 CLI** çalışma protokolü ve kalan `[VS]` çekirdek hedeflere odaklanan net yol haritası.

---

## 1. Temiz Unity 6 (URP) Klasör Yapısı

Her şey `Assets/_Project/` altında yaşar. Harici paketler ve Unity ayarları proje kodundan tamamen izole edilir. **Tek seferlik sahne kurucu AI script'leri proje içinde tutulmaz.** `[ALPHA]`/`[FULL]` etiketli klasörler `[VS]` bitmeden oluşturulmaz.

```text
Assets/
└── _Project/
    ├── Art/
    │   ├── Materials/          # Ortak retro/low-poly materyaller (Pas, Çelik, Buz, Neralit)
    │   ├── Models/
    │   │   ├── Ship/           # Gerçekten büyük, modüler low-poly gemi + kıç güverte ağır vinci
    │   │   ├── Lab/            # Islak Lab analog makineleri (yıkama tankı, spektrometre)
    │   │   ├── CommandRoom/    # [ALPHA] Köprü altı Komuta Odası (sonar, telsiz, osiloskop)
    │   │   ├── Minerals/       # Neralit kristal kümeleri (D–S tier)
    │   │   └── Environment/    # Buzullar, bazalt kayalar, [ALPHA] batık parçaları
    │   ├── Shaders/            # Neralit cam/ışıma, retro dither/su shader'ları
    │   └── Textures/           # Düşük çözünürlüklü pütürlü/paslı dokular (256–512px)
    ├── Audio/
    │   ├── Ambience/           # Rüzgar, dev gövde gıcırtısı, su altı uğultusu
    │   ├── SFX/                # Kazma, valf/düğme klikleri, kaynak, pas fırçası
    │   └── Radio/              # [ALPHA] Telsiz paraziti, bip, ses efektleri
    ├── Core/
    │   ├── Events/             # ScriptableObject Event Channel sınıfları
    │   ├── Interaction/        # IInteractable, PlayerInteractor
    │   ├── Save/               # JSON SaveData + SaveManager (Gün 1'den itibaren)
    │   └── Time/               # DayCycleManager, RealTimeTimer
    ├── Data/                   # ScriptableObject asset'leri (koda değil veriye dokun!)
    │   ├── Minerals/           # MineralSO (saflık, kütle, değer, kalibrasyon hedefi, süre)
    │   ├── Upgrades/           # UpgradeSO (maliyet, önkoşul, etki)
    │   ├── Radio/              # [ALPHA] RadioDialogueSO (seçimler, ilişkiler, bayraklar)
    │   └── Anomalies/          # [ALPHA] AnomalyEventSO (tetikleyici koşul, ses/sonar etkisi)
    ├── Diving/                 # Su altı yüzme, oksijen, soğuk, kazma, Neralit node'ları
    ├── Lab/                    # Oyunlaştırılmış analog makineler (Calibrate → Run → Done)
    ├── Maintenance/            # Fiziksel gövde bakımı (Pas silme, boyama, kaynak)
    ├── PowerGrid/              # Benzin tankı & şalterli güç dağıtımı (Isıtma, Elektrik, Sevk)
    ├── Survival/               # Kişisel rasyon/yiyecek, vücut ısısı ve hafif tüketim ritmi
    ├── Player/                 # FPS kontrolcü, envanter/elde taşıma, merdiven
    ├── CommandRoom/            # [ALPHA] Sonar, osiloskop, telsiz konsolu, bulmaca bağlantıları
    ├── Radio/                  # [ALPHA] Telsiz diyalog UI, seçim sistemi, anlatı bayrakları
    ├── Puzzles/                # [ALPHA]/[FULL] Batık kaset & rezonans bulmacaları
    ├── Submersible/            # [FULL] Ağır vinçten indirilen mini denizaltı + dönen kesici kol
    ├── Scenes/
    │   ├── Main_Arctic.unity   # TEK üretim sahnesi (yedekler sadece Git'te!)
    │   └── Sandbox_Test.unity  # Geçici izole test sahnesi (commit edilmez / opsiyonel)
    ├── Ship/                   # Büyük gemi kabuğu, kilitli odalar, (Alpha) Buoyancy/Helm
    └── UI/                     # Minimal diegetic + ekran üstü HUD (soğuk, O2, bakım %)
```

---

## 2. Sistem Mimarisi (Gevşek Bağlı / Event-Driven)

Sistemler birbirine doğrudan `FindObjectOfType` veya kırılgan referanslarla bağlanmaz. İletişim **ScriptableObject Event Channel'ları** ve küçük arayüzler (`IInteractable`) üzerinden akar.

```mermaid
flowchart TD
    subgraph DATA["Veri Katmanı (ScriptableObject)"]
        MSO["MineralSO"]
        USO["UpgradeSO"]
        RSO["[ALPHA] RadioDialogueSO"]
        ASO["[ALPHA] AnomalyEventSO"]
    end

    subgraph CORE["Çekirdek Katman [VS]"]
        INT["IInteractable<br/>& PlayerInteractor"]
        BUS["SO Event Channels<br/>(OnDayEnded, OnMineralSold,<br/>OnPowerChanged, OnMachineDone)"]
        SAVE["SaveManager (JSON)"]
        TIME["GameClock & DayState"]
    end

    subgraph GAMEPLAY["[VS] Saf Çekirdek Modülleri"]
        PLR["Player & Carry/Inventory"]
        DIV["Diving & Pickaxe<br/>(O2 / Cold / Nodes)"]
        LAB["Lab Machines FSM<br/>(Idle → Calibrate → Running → Done)"]
        MNT["Maintenance<br/>(Rust / Paint / Weld)"]
        PWR["PowerGrid & Survival<br/>(Fuel / Heating / Breakers / Rations)"]
    end

    subgraph LATER["[ALPHA] / [FULL] Yan & İleri Katmanlar"]
        CMD["[ALPHA] Command Room<br/>(Sonar / Telsiz / Osiloskop)"]
        RAD["[ALPHA] Radio & Anomalies<br/>& Puzzles"]
        SUB["[FULL] Davit Crane Mini-Sub<br/>& Rotary Cutter Arm"]
    end

    DATA --> GAMEPLAY
    DATA -.-> LATER
    INT --> PLR
    PLR --> DIV
    PLR --> LAB
    PLR --> MNT
    PLR -.-> CMD
    DIV --> BUS
    LAB --> BUS
    MNT --> BUS
    PWR --> BUS
    CMD -.-> BUS
    RAD -.-> BUS
    SUB -.-> BUS
    TIME --> BUS
    BUS --> SAVE
```

### Temel Tasarım Kuralları
- **Finite State Machine (Oyunlaştırılmış Lab Makineleri):** `Idle` → `SampleLoaded` → `Calibrating` (aktif valf/ibreli ayarlama) → `Processing` (gerçek zamanlı analiz bekleme sayacı + ses + ibre) → `Complete` → `Faulted` (elektrik/aşırı ısınma). Bu sayede bekleme süresinden önce oyuncu aktif dokunsal oyun oynar, sonra da pas silme/kaynak penceresi açılır.
- **Basit JSON Kayıt Şeması (Gün 1'den itibaren):** `DayNumber`, `Money`, `Fuel`, `ShipHullIntegrity`, `CleanedRustIDs[]`, `FixedLeakIDs[]`, `UnlockedUpgradeIDs[]`, (`[ALPHA]` eklentileri: `TriggeredAnomalyIDs[]`, `RadioRelationScore`, `RadioStoryFlags[]`).
- **Mekatronik Vitrini:** Analog ibreler, PID/yay sönümlemeli (damped) iğne hareketi, basınç/sıcaklık/frekans kalibrasyon dengesi ve `[FULL]` aşamasında ağır vinçten indirilen mini denizaltının balast fiziği + uzanan döner kesici kolu doğrudan mühendislik kasını gösterir.

---

## 3. "15 Revizyonu Önleme" Mühendislik Protokolü

1. **Tek Üretim Sahnesi + Git Kuralı:** `BeforeX.unity`, `Backup_v2.unity` gibi sahne kopyalamak **kesinlikle yasaktır.** Her çalışan kilometre taşı anlamlı bir Git commit'iyle (`feat(lab): add spectrometer calibration state`) kaydedilir; büyük deneyler ayrı branch'te yapılır.
2. **Tek Seferlik AI Editor Script Yasağı:** `ShipPhysics`'teki gibi sahne kuran/taşıyan 35 adet `Editor/*.cs` dosyası üretilmeyecek. Tekrar kullanılabilir küçük editör araçları dışında kurulumlar Prefab + `ScriptableObject` ile yapılır.
3. **Greybox Kapısı (Gate Rule):** Küpler, basit silindirler ve düz renklerle 1. Gün **saf çekirdek döngüsü** (Dal → Kaz → Oyunlaştırılmış Yıkama/Kalibrasyon → Beklerken Pas Sil/Kaynak Yap/Yakıt Ekle → Sat & Yükselt) baştan sona oynanıp keyif verene kadar **tek bir Blender modeli, su altı bitkisi, telsiz diyaloğu, anomali veya gelişmiş shader eklenmeyecek.**
4. **Kodu Sahiplenme Kuralı:** AI tarafından yazılan/değiştirilen her kritik sistem sonunda 3 maddede *"Neden bu mimari seçildi, veri akışı nasıl, performans/GC açısından neye dikkat edildi?"* özeti verir. Böylece mezuniyet portfolyonda ve mülakatta projenin **gerçek mühendisi** sen olursun.
5. **Resmi Unity CLI (`com.unity.pipeline`) & Blender 5.3.1 CLI Disiplini:**
   - **Unity CLI (MCP yerine resmi yol):** `unity status`, `unity command console status/get`, `unity command editor.playmode start`, `unity command capture game_view/scene_view`, `unity command script eval`, `unity command script run` (geçici builder script'ler `Assets/` **dışında** `AgentScripts/` klasöründe çalışır → sıfır `Assets/Editor/` çöplüğü!) ve `[MethodReload]` ile domain reload olmadan hızlı iterasyon.
   - **Blender 5.3.1 CLI (`blender --background --python`):** Sabit metrikli büyük low-poly gemi modülleri, kıç güverte ağır vinci, Neralit kristal kümeleri ve analog lab makine kabuklarını doğrudan `Assets/_Project/Art/Models/` klasörüne `.fbx` export etme (isteğe bağlı olarak canlı önizleme için `blender-mcp` de eklenebilir).

---

## 4. Kopyala-Yapıştır Hazır `GEMINI.md` Şablonu

Unity projesini oluşturduğun gün kök klasöre `GEMINI.md` adıyla doğrudan bu dosyayı koy:

```markdown
# Project NERALIT — Antigravity Engineering Rules

## Engine & Stack
- Unity 6 (`6000.7.1f1`, URP `17.7`, Input System `6.7`, Cinemachine `6.7`, Animation Rigging `6.7`, `com.unity.pipeline` `1.2`).
- Project root: `C:\Users\emira\ShipPhysics` (`ShipMechanics` branch).
- Single active scene: `Assets/Scenes/ShipWalkthrough.unity`.
- All new gameplay code lives under `Assets/_Project/`; existing verified systems stay in `Assets/Ship/`.

## Toolchain & CLI Discipline
- Drive the running Unity Editor via **Unity CLI** (`unity command ... --project-path C:\Users\emira\NERALIT --caller plugin --skill unity-cli`), NOT by hand-editing `.unity` or `.prefab` YAML while the Editor is open.
- Put any temporary bulk-construction C# scripts **outside** `Assets/` (e.g., `AgentScripts/`) and run them via `unity command script run` so `Assets/Editor/` never accumulates throwaway scripts.
- Export low-poly meshes via Blender 5.3.1 CLI (`C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe --background --python ...`) directly into `Assets/_Project/Art/Models/`.

## Hard Anti-Burnout Rules
1. NEVER create backup `.unity` scenes (use Git branches/commits).
2. NEVER generate one-off scene-builder scripts inside `Editor/`. Prefer Prefabs and ScriptableObjects.
3. Respect the Greybox Gate: do NOT build ecology, decorative shaders, or high-detail art until the `[VS]` core loop is playable end-to-end.
4. Respect Scope Tags: `[VS]` (Pure Core Gameplay Loop) > `[ALPHA]` (Radio, Anomalies, Puzzles, Ship Driving) > `[FULL]` (Davit Crane Mini-Sub + Rotary Cutter Arm, Full Story). Do NOT build Radio, Anomalies, or Puzzles during `[VS]`.
5. Keep `Update()` allocation-free; avoid `FindObjectOfType` in runtime code.

## Locked World & Architecture Decisions
- Ship scale is intentionally OVERSIZED (larger than a real research ship) for eerie isolation and future customization space; keep unused decks/corridors locked and dark during `[VS]`.
- Separate rooms: **Wet Lab** (washing + purity calibration/spectrometer) is strictly separate from **Command Room** (sonar, radio, oscilloscope — near/below the bridge).
- Late-game `[FULL]` mini-sub deploys from an exterior heavy **Davit Crane** on the aft deck (NO moonpool hangar) and mines directly using an extendable cable/arm with a spinning rotary cutter head.
- Lab machines require short active analog gameplay (valves/dials) BEFORE triggering the real-time analysis countdown timer. Timer durations live in ScriptableObjects (supporting long 5–10 min cycles in the full game and shorter presets for `[VS]` playtesting).
- **Separate Systems:** `PowerGrid` (single fuel reserve routed via breakers across Heating, Lab/Lighting Electricity, and `[ALPHA]` Propulsion) and `Survival` (personal food/rations & warmth) are decoupled from physical `Maintenance` (rust, paint, hull welding).

## Architecture Standards
- Interactables implement `IInteractable` (`PromptText`, `CanInteract`, `Interact(PlayerInteractor)`).
- Decouple cross-system signals via ScriptableObject Event Channels.
- All tunable data (minerals, upgrades, calibration targets) lives in ScriptableObjects under `Assets/_Project/Data/`.
- Use explicit finite state machines for lab machines (`Idle → SampleLoaded → Calibrating → Processing → Complete`), generator, and diving transition states.

## Engineering Ownership Protocol
- After every significant system change, briefly explain in Turkish (3 bullet points):
  1. Why this pattern/architecture was chosen,
  2. How data flows through it,
  3. Any edge case or performance detail to know for interviews.

## Art Direction Guardrail
- Visual style: Retro + Low-Poly leaning (Dredge / The Long Dark silhouettes + Voices of the Void analog consoles).
- Zero human character models or facial animations.
- Color anchor: pale-pink glassy Neralit (`#F4A7C3`) against cold slate-blue Arctic (`#223344`) and warm tungsten amber (`#F0A84B`).
```

---

## 5. Fazlara Bölünmüş Detaylı Yol Haritası & To-Do List

### Faz 0 — Kurulum & Altyapı (2–3 Gün) `[VS]` ✅ TAMAMLANDI (`C:\Users\emira\ShipPhysics`)
- [x] Unity 6 (URP) projesi (`C:\Users\emira\ShipPhysics` — `6000.7.1f1`, URP `17.7.0`, Input System `6.7.0`, Cinemachine `6.7.0`, Animation Rigging `6.7.0`).
- [x] Git repo + `.gitignore` + Git LFS + `unity vcs merge-setup` (`ShipMechanics` branch, restore point `4b87540`, temizlik `b67b72d`).
- [x] `GEMINI.md` dosyasını proje köküne ekle (mevcut `Assets/Ship/` sistemlerini koruyacak şekilde özelleştirildi).
- [x] **Resmi Unity CLI (`1.4.0` · `com.unity.pipeline 1.2.0`)** canlı Editor & Console bağlantısını doğrula *(Port `7800`, `state: ready`, 0 konsol hatası)*.
- [x] **Blender 5.3.1 CLI** (`--background --python`) kurulu ve `.fbx` export hattı doğrulandı.
- [x] `Assets/_Project/` yeni modül klasörleri, `ShipWalkthrough.unity` Build Settings kaydı ve `Core/Events/` SO Event Channel çekirdeği hazır.
- [x] Mevcut gemi (`Odysseyus v08`, `V05Materials`, 49 `Neralit - Upper Sparse` sahası) doğrulandı; kullanılmayan yedek sahne/model/`V03–V04` materyaller temizlendi.

### Faz 1 — Çekirdek Gemi & Sığ Dalış (`ShipPhysics` Mevcut Sistemler + Eksikler) `[VS]`
- [x] `ShipWalkthroughController` + `ShipInput` (FPS hareket, sprint, kamera, hareketli gemide yürüme — **mevcut!**).
- [x] `WorldInteractable` + `PlayerInteractor` (outline vurgu + scroll/D-pad `SupportsAdjustment` analog ayarı — **mevcut!**).
- [x] `ShipLadder` (gemi içi & güverte merdiven tırmanma — **mevcut!**).
- [x] `PlayerToolBelt` + `ToolBeltSlot` + `Tool` + `CarryableItem` + `FirstPersonArmRig` + `PlayerFlashlight` (fiziksel kemer, taşıma, IK kol, fener — **mevcut!**).
- [ ] Kilitli/Karanlık Bölme Kapıları (`[VS]` aktif alan sınırları ve dev gemi yalnızlık ölçeği).
- [x] `OdysseyusOcean` (`IsWater`/`IsDry`, `_WaterDryMatrix` kuru güverte maskesi) & suya giriş–çıkış geçişi (**mevcut!**).
- [x] Su altı 3D yüzme kontrolcüsü & su altı sis geçişi (`ShipWalkthroughController` — **mevcut!**).
- [ ] `Oksijen` (`O2`) sistemi ve dalış platformunda tüp dolum istasyonu.
- [ ] `Vücut Isısı (Soğuk)` sistemi ve sıcak gemi bölmelerinde toparlanma.
- [x] Sığ Arktik deniz tabanı (`WorldV02` + `Neralit - Upper Sparse` 49 saha — **mevcut!**).
- [ ] `MineralSO` & `MineralInstance` veri modeli (mevcut `NeralitDeposit` ile bağlanacak!).
- [ ] Elmas/buz kazması (`Tool` türevi) ile `NeralitDeposit` kırma + `CarryableItem` parça toplama.
- [ ] Faz 1 Entegrasyon Testi (Gemi → Sığ Dalış → Kazma → O2/Soğuk Baskısı → Numuneyle Dönüş).

### Faz 2 — Oyunlaştırılmış Analog Lab, Güç Dağıtımı & Bakım `[Greybox]` (Hafta 3–4) `[VS]`
- [ ] `MineralSO` veri yapısı (Ham → Yıkanmış → Analiz Edilmiş; Saflık D–C–B–A–S, hedef kalibrasyon parametreleri ve **ayarlanabilir analiz süresi** — `[VS]`'de kısa preset, tam oyunda 5–10 dk'ya kadar ölçeklenebilir).
- [ ] **Makine 1 — Tuz Arındırma & Yıkama Tankı (Oyunlaştırılmış):** FSM (`Idle → SampleLoaded → Calibrating → Processing → Complete`). Önce **su basıncı ve sıcaklık valfini** yeşil banda ayarla, sonra `ScriptableObject` tabanlı gerçek yıkama süresini başlat.
- [ ] **Makine 2 — Analog Saflık Spektrometresi (Oyunlaştırılmış):** Önce **frekans ve voltaj/kazanç düğmeleriyle** yay sönümlemeli analog ibreyi hedef banda kilitle (doğru ayar = tam saflık doğruluğu ve değer), ardından **ayarlanabilir uzun analiz bekleme süresini** başlat (yükseltmelerle kısalır).
- [ ] **Bakım 1 — Pas Temizleme Alanı (`Maintenance`):** Güverte/lab duvarında fırçayla/kazıyıcıyla temizlenen 3–5 pas noktası (görsel ilerleme yüzdesi).
- [ ] **Bakım 2 — Gövde Kaynaklama (`Maintenance`):** Su sızdıran/hasarlı 1 gövde noktası ve kaynak aracı etkileşimi.
- [ ] **Benzin & Güç Dağıtım Paneli (`PowerGrid` — Bakımdan Ayrı):** Tek benzin deposundan beslenen şalterli pano — **Isıtma**, **Islak Lab** ve **Koridor/Oda Aydınlatması** hatlarını ayrı ayrı aç/kapa + anlık yakıt tüketim ibresi ve bidonla dolum.
- [ ] **Kişisel Rasyon (`Survival` — Hafif Ritim):** Basit yiyecek/sıcak içecek tüketimi ve ikmal bağlantısı (cezalandırıcı değil, eve dönüş hissi).
- [ ] **Satış / Sipariş Terminali:** Analiz edilen Neralit'i para karşılığı teslim etme ve 1 adet örnek yükseltme (`UpgradeSO`: daha hızlı kazma, büyük O2 tüpü veya daha hızlı analiz ünitesi).
- [ ] *Greybox Kapısı Kontrolü:* 1. Gün **saf çekirdek döngüsü** baştan sona küplerle oynanıp keyif veriyor mu? Evetse Faz 3'e geç!

### Faz 3 — Retro Low-Poly Atmosfer & Ses (Hafta 5) `[VS]`
- [ ] **Retro Low-Poly Sanat Geçişi (Blender 5.3.1 CLI + Unity):**
  - Gerçekten büyük geminin modüler dış/iç low-poly kabukları + pütürlü paslı dokular (karanlık/kilitli alanlarla ürpertici ölçek).
  - Ayrı **Islak Lab** analog makineleri (yıkama tankı, valfler, ibreli spektrometre, sıcak tungsten lamba).
  - **Parlayan pembe camsı Neralit** shader/materyali ve buz/kayrak deniz tabanı.
  - Gökyüzü: Arktik alacakaranlık + hafif kuzey ışığı (aurora) + soğuk/sıcak kontrastı.
- [ ] **Ses Tasarımı Geçişi:** Kutup rüzgarı, devasa metal gövde gıcırtısı, su altı boğuk uğultusu, kazma kristal cam tınısı, valf/röle klikleri, makine uğultusu, pas fırçası ve kaynak arkı sesi.

### Faz 4 — Vertical Slice Cilası & Vitrin (Hafta 6) `[VS]`
- [ ] 1. Gün başlangıç/bitiş ekranı, basit ana menü, ayarlar (fare hassasiyeti, ses) ve JSON kayıt testi.
- [ ] Baştan sona 3 tam playtest (12–18 dk akış: kalibrasyon eğlencesi + bekleme süresinde bakım ritmi dengesi).
- [ ] Bugfix ve temiz build (`Windows x64`).
- [ ] **Vitrin:** 60 sn atmosferik gameplay videosu, itch.io sayfası ve GIF'li, teknik mimari açıklamalı temiz GitHub `README.md`.

---

### Milestone 2 — Alpha Demo: Komuta Odası, Telsiz & Anomaliler (VS Sonrası, +6–8 Hafta) `[ALPHA]`
- [ ] **Komuta Odası (Command Room)** cihazlarının aktifleşmesi: yeşil CRT sonar *(mevcut `SonarScreen`/`SonarSensor`/`SonarBathymetry`/`SonarContactAudio` yeniden kullanılacak!)*, osiloskop ve telsiz konsolu (köprüye yakın / alt güverte).
- [ ] **Telsiz Anlatısı (`RadioDialogueSO`):** *Firewatch* tarzı seçimli diyalog sistemi ve Nuuk'taki telsiz partneriyle ilk günlerin sohbetleri (Perde 1).
- [ ] **İlk Tekinsiz Anomaliler:** Sonarda beliren açıklanamaz blip'ler, telsizde kısa metalik/kristal parazit sesleri ve boş gemi koridorlarından gelen atmosferik olaylar.
- [ ] **Su Altı Batıkları & İlk Bulmacalar:** İlk batık gemi kalıntısı, kaset/ses kayıtları ve arşiv odası bağlantısı.
- [x] Sektörler arası **gemi sürüşü, dümen ve kaldırma kuvveti fiziği** (`ShipBuoyancy`, `ShipHelm`, `ShipDrive`, `ShipCameraRig` — **mevcut!**).
- [ ] Geliştirilmiş termal dalış takımı & pnömatik Neralit kırıcı (25–65m derinlik).
- [ ] Kilitli geniş gemi odalarının açılması (mürettabat kamarası, arşiv/kütüphane) ve **cozy eşya düzenleme**.

### Milestone 3 — Tam Oyun: Derinlik & Vinçli Mini Denizaltı (Alpha Sonrası) `[FULL]`
- [ ] **Kıç Güverte Ağır Vinci (Davit Crane) & Tek Kişilik Mini Denizaltı:** Özel moonpool hangarı yerine dış vinçten suya indirme/çıkarma, balast fiziği, çift far, sınırlı görüş ve sonar yön bulma.
- [ ] **Uzanan Döner Kesici Kol (Rotary Cutter Arm):** Denizaltıdan çıkan kablo/mekanik kol ve ucundaki **dönen kesici başlıkla** doğrudan derin Neralit damarlarını kazma sistemi.
- [ ] 65–250m derin Arktik çukurları, büyük saf Neralit damarları ve **S-Tier ("Cam Kalp")** örnekleri.
- [ ] Tam 3 perdelik **telsiz romantizm arkı**, Neralit'in gerçek doğası bulmacası ve Nuuk limanında kavuşma finali.
- [ ] Çoklu hava durumu (fırtına, ağır buzlanma, tam güneşsiz kutup gecesi) ve Steam çıkış paketi.
