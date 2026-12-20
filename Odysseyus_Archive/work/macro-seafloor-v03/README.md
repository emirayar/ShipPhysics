# Odysseyus — ikincil ve üçüncül jeoloji, V03

Ana dosya: **Odysseyus_Macro_Seafloor_v03.blend**.

Bu sürüm açık V02 sahnesinin alınmış kopyası üzerinden hazırlanır. Aynı **MACRO_SEAFLOOR**, aynı mesh, aynı **WORLD_GENERATOR** ve önceki bütün node grupları korunur. Yeni katman V02'nin çıkışından sonra çalışır; yeni grid, arazi parçası veya dekor objesi yaratmaz.

## Yapılan değişiklik

Makro yapılar arasına 50–500 m ölçeğinde alçak kaya sırtları, uzamış kaya kümeleri, sığ çanaklar, kısa oyulmalar, ana kanyonların kenarlarına bağlanan yan vadiler ve sediment dalgaları eklenir. Bazı uzun sırtlar 500–1000 m'ye uzanır. Bunların tamamı mevcut yüzeyin parçasıdır; ayrı kaya assetleri değildir.

Geniş sakin bölgelerde düşük genlikli sediment dalgalanması vardır. Detay yoğunluğu kilometre ölçeğinde yumuşak bölgesel geçişlerle değişir. V02'deki ana kanyonlar, yükseltiler, faylar, dramatik çukurlar ve üç açık geçiş ağzı koruma maskesiyle sabit tutulur.

### Ölçek ve sınırlar

- **X/Y:** −5000…5000 m; 10.000 × 10.000 m.
- **Deniz yüzeyi:** Z = 0. İlk 50 m tamamen boş.
- **Mevcut yüzey aralığı:** −345…−55 m. Geçiş duvarlarının alt halkaları −349 m.
- Yeni düşey değişim mevcut sınırların yakınında sürekli olarak sıfıra iner; sınır değerleri değiştirilmez.
- Yatay noktalar, yüz bağlantıları ve açık geçiş topolojisi V02 ile aynıdır.
- Ana örnekleme 12,5 m'dir. Mikro yüzey dokusu, biyoloji, mercan, Neralit, mağara veya dekor bu aşamaya dahil değildir.

Derinliklerin 50–100 / 100–180 / 180–260 / 260–350 m aralıkları birer özellik yönlendirmesidir; zorunlu yatay bant veya alan kotası uygulanmaz. V02'nin mevcut batimetrisi korunur. Sakin bir sediment ovası derinde de bulunabilir; sığlık ile sakinlik aynı sınıflama değildir. Yeni detayın genliği derinlikle sürekli değişir.

## Blender'da kullanım

**MACRO_SEAFLOOR → Modifiers → WORLD_GENERATOR**.

V02'deki tüm kontroller yerindedir. Eklenen kontroller:

| Kontrol | Varsayılan | Davranış |
| --- | --- | --- |
| Secondary Strength | 1 | Yeni detayların tümünü ayarlar; **0 tam V02 geometrisini geri verir** |
| Secondary Density | 1 | Geniş sakin alanlar ile ikincil oluşum alanlarının dağılımını değiştirir |
| Sediment Variation | 1 | Sakin alanlardaki düşük genlikli sediment dalgalarını ayarlar |

Bu kontroller 0–1,5 aralığındadır. `WORLD_SEED` ortak dünya seed'idir; yeni jeoloji de aynı seed sistemine bağlıdır. `Resolution` yalnız örnekleme yoğunluğudur; 801 teslim ayarıdır.

## Modüler gruplar ve saklanan alanlar

Yeni gruplar:

1. **12 / Secondary geology zoning and macro protection** — mevcut kaya, kanyon, fay, eğim ve geçiş alanlarından koruma; bölgesel sakin/ikincil dağılım.
2. **13 / Low ridges hollows and connected side valleys** — uzamış düşük sırtlar, kaya mercekleri, çanaklar, yan oyulmalar ve sediment dalgaları.
3. **14 / Secondary and tertiary geology - preserved macro** — sınırlı düşey değişimi mevcut mesh'e uygular ve ölçüm alanlarını saklar.

| Named attribute | Anlam |
| --- | --- |
| primary_protection | 1 olan noktalar aynen korunur; 0–1 kenar geçişi |
| GEOLOGY_ZONE | 0 sakin sediment, 1 ikincil jeoloji, 2 korunan makro, 3 korunan dramatik |
| secondary_density | Bölgesel 0–1 yoğunluk alanı |
| secondary_delta_m | Bu katmanın uyguladığı düşey değişim, metre |
| secondary_source_z_m | V02 kaynak vertex yüksekliği |
| surface_slope | Yeni yüzeyin ölçülen eğimi, derece |
| depth_m | Son geometrinin gerçek derinliği, metre |

`TRANSITION_CANDIDATE`, `transition_mouth`, `portal_province`, eski `slope`, `curvature`, `canyon_depth`, `fault_density`, `geological_activity`, `rock_exposure`, `local_depression` ve `sediment_plain` V02 makro/katman alanları olarak korunur. Güncel detay eğimi için `surface_slope` kullanılır. Aday maskesi yenilenen sediment dalgalarından yeni mağara adayları üretmez.

Dört yoğunluk sınıfı birbirini dışlar; ölçülen yatay alan üzerinden hesaplanır. Makro/dramatik sınıflar mevcut şekilleri tanımlar. Sakin ve ikincil sınıflar gerçekten farklı genliklerde detay uygulanmasını yönetir; yalnız görsel etiket değildir.

## Kaynak ve yeniden üretim

`inputs/Existing_Terrain_v02_snapshot.blend` açık oturumdan alınan kopyadır. Alındığı anda geometrisinin SHA-256 değeri önceki doğrulanmış V02 ile birebir eşleşmiştir (`source_state.json`). Kaynak V02 dosyası değişmez.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background 'C:\Users\emira\Documents\ChatGPT\Odysseyus\work\macro-seafloor-v03\inputs\Existing_Terrain_v02_snapshot.blend' --python-exit-code 1 --python 'C:\Users\emira\Documents\ChatGPT\Odysseyus\work\macro-seafloor-v03\enrich_secondary.py' -- --render
```

- `survey_secondary.py`: gerçek evaluated mesh ve named attribute ölçümleri; `--render` yakın inceleme kamerası ve renderını üretir.
- `plot_secondary.py`: ortak ışık/derinlik ölçeğinde önce–sonra, yoğunluk haritası ve batı yakın planı.
- `validate_secondary.py`: gerçek V02 ve V03 dosyalarını karşılaştırır; koruma, sınır, alan payı, seed ve parametre davranışını denetler.
- `provenance.json`: korunan eski node ve kaynak kayıtları.

Haritalardaki geçiş açıklıkları NaN bırakılır. Görünüm ışıklandırması için hesaplanan gölgeleme yeni geometri değildir; derinlik ölçeği ve dünya geometrisi abartılmaz. Seed veya ayar değişince önizlemeler otomatik güncellenmez; yeniden survey ve plot çalıştırılır.
