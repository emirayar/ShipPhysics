# Odysseyus — araştırma mürettebatı gövdesi v01

Blender MCP ile modellenmiş, başsız birinci şahıs karakter varlığı. Kafa, yüz, saç, kask ve baş/boyun kemikleri yoktur. İş ceketi, pantolon, bel kemeri, cepler, beş parmaklı eldivenler ve botlar modele dahildir.

## İncelenen oyun yapısı

23 Eylül 2026 tarihinde `C:/Users/emira/ShipPhysics/Assets/Scenes/ShipWalkthrough.unity` ve `Assets/Ship/Scripts/ShipWalkthroughController.cs`, `PlayerInteractor.cs` okundu. Kapsül yüksekliği 1,80 m, kamera yüksekliği 1,65 m, FOV 75°, near clip 0,05 m; bakış sınırı ±85°. Oyuncu gemide yürüme, yüzme, merdiven ve gemi kontrolleriyle etkileşimi destekliyor. Bu varlık Unity projesine yerleştirilmedi.

Görsel yön: mevcut geminin turuncu endüstriyel vurguları ile uyumlu sade turuncu ceket, lacivert pantolon, grafit takviyeler. Gerçek koruyucu ekipman sertifikası veya dalış giysisi tasarımı değildir.

## Dosyalar

- `Odysseyus_Crew_Body_v01.blend`: düzenlenebilir kaynak, rig, poz denemeleri ve kameralar.
- `Odysseyus_Crew_Body_v01.fbx`: karakter, kemikler, bağlantı noktaları ve bake edilmiş poz geçişleri. Stüdyo ve test aletleri dışa aktarılmaz.
- `Crew_Overview.png`, `Crew_FirstPerson.png`, `Crew_LookDown.png`, `Crew_BeltReach.png`: Blender görsel kontrolleri.
- `validation.json`: ağırlık ve bağlantı doğrulaması, geometri sayıları.
- `inputs/Before_Crew_Active_Caves.blend`: işe başlanırken açık olan mağara sahnesinin kaydedilmemiş değişiklikleriyle alınan güvenlik kopyası.

## Rig kullanımı

`Crew_RIG` seçip Pose Mode'a geçin. `CTRL_Hand.L` ve `CTRL_Hand.R` kemiklerini taşıyıp döndürün. İki kemikli kol IK'sı dirseği çözer; el yönü kontrolü izler. Parmakların her birinde üç ayrı FK kemiği vardır. Omurga, kalça, köprücük kemikleri ve bacaklar FK'dır. Başsız rig 57 kemikten oluşur.

| Kare | Kontrol pozu |
|---|---|
| 1 | Dinlenme / referans |
| 25 | Sağ elde tek alet |
| 50 | Sağ kemere uzanma |
| 70 | Sol kemere uzanma |
| 95 | Sağ çekiç + sol keski |
| 115 | Çekici kaldırma |
| 135 | Çekici yaklaştırma |

Pozlar erişim ve tutuş denemesidir; tamamlanmış yürüyüş/darbe animasyonu veya çarpışma sistemi değildir. Kolların animasyon eğrileri mevcut olduğu için yeni poz üzerinde çalışırken otomatik keyframe kullanın veya demo action'ını ayırın.

`PROXIES | Grip testing only` koleksiyonunun görünürlüğünü açarak örnek aletleri inceleyin. Bunlar son oyun aletlerinin yerine geçen ölçü/tutuş deneme nesneleridir. El bağlantısında yerel +Y alet sapının uzun eksenidir; başlangıç noktası avuç tutuş merkezidir.

Bağlantılar: `ATTACH_Waist`, `ATTACH_Hand.L`, `ATTACH_Hand.R`, `ATTACH_Belt.L`, `ATTACH_Belt.R`. Her biri karşılık gelen `Socket_...` kemiğine bağlıdır. Alet/kemer eklentilerini bu noktalara takın; doğrudan mesh'e bağlamayın.

## Birinci şahıs ve Unity aktarımı

Blender ölçeği metre, ön -Y, yukarı +Z. FBX -Z forward / Y up ile dışa aktarılır. Kafa/boyun olmadığı için Unity Rig ayarı **Generic** olmalıdır; Humanoid otomatik eşleme beklenmez.

Önizleme göz yüksekliği 1,65 m'dir. Yaka gözü kapatmasın diye gövde gözden 22 cm geridedir: Unity'de kamera mevcut konumunda kalırken model kökü oyuncu ekseninde yaklaşık 0,22 m geriye yerleştirilmelidir. Gerçek kamera/ekipman hareketleriyle sahnede ayrıca ayarlanmalıdır. Aşağı bakış kamerası 85°, alet inceleme kamerası 45° aşağı bakar; ikisi de 75° FOV kullanır.

Blender IK kısıtları Unity'ye canlı kısıt olarak geçmez; FBX'te demo hareketleri bake edilmiştir. Oyun içi dinamik erişim için Generic rig üzerinde ayrıca IK/animasyon bağlama gerekir. Kumaşın prosedürel mikro kabartması Blender içindir; FBX temel renk ve materyal ayrımlarını taşır. Materyalleri Unity render pipeline'ına göre yeniden eşleyin.

Ana kıyafet yüzeyleri kaynakta birleştirilmiştir. Bu ilk rigli sürüm üçgenlenmiş yüzeyler ve ayrı aksesuar parçaları kullanır; üretim öncesi retopoloji, materyal atlası, mesh/draw-call birleştirmesi ve oyun içi deformasyon ayarı yapılabilir.

## Yeniden üretim

Önce açık dosyayı koruyun ve ayrı MCP çağrısında boş dosya açın. Ardından `build_crew.py`, `refine_crew.py`, `finalize_surfaces.py` sırasıyla çalıştırılır. Betikler oluşturma/iyileştirme geçmişidir; teslim edilen `.blend` sonraki kamera ve poz ayarlarını da içerir ve esas kaynaktır. `export_validate.py` açık teslim dosyasını doğrular ve FBX'i günceller.
