# Odysseyus başlangıç ekipmanı prototipi

Sahne: Assets/Scenes/ShipWalkthrough.unity
Kaynak: Odysseyus/work/starter-equipment/Odysseyus_Starter_Equipment_v01.blend
Aktarım: Blender MCP FBX dışa aktarımı + Unity MCP. Kaynak .blend kaydedilerek değiştirilmedi.

## Kontroller

| İşlem | Klavye | Gamepad |
| --- | --- | --- |
| Yerdeki aleti al / boş fiziksel yuvaya tak / gemi kontrolü | E | X / kare |
| Taşıma ile kuşanma arasında geç | Q | Y / üçgen |
| Kemer yuvası seç | 1, 2, 3, 4 | Yukarı, sağ, aşağı, sol |
| Eldeki aleti yere bırak | G | Sağ çubuk basma |
| Kuşanılmış feneri aç/kapat | F | Sağ tetik |
| Sonar ayarını başlat/bitir | Düğmeye bak + E | Düğmeye bak + X / kare |
| Etkin sonar ayarını değiştir | Fare tekerleği | Yukarı/sağ artır, aşağı/sol azalt |

Aşağı bakarken gövde yönü korunur. Bakışı sağa/sola çevirerek farklı fiziksel yuvalara bakılabilir. Yukarı bakınca gövde yeniden oyuncu yönüne döner.
Sonar ayarından bakışı çevirerek veya etkileşim tuşuyla çıkılır. Etkin sonar ayarında kemer seçimi ve kuşanma engellenir.

## Durum kuralları

Tool: World, Carried, Belt, Equipped.
Yerden almak ve kemerden seçmek Carried durumuna getirir; ayrıca kuşanma gerekir.
Yalnız Tool bileşeni ve beltAttachable=true olan nesneler kemere kabul edilir.
Çekiç ve keski tek Tool'dur; bir yuvaya takılır, kuşanıldığında sağ/sol el bağlantılarına ayrılır.
Kemerde boş yer varsa seçim sırasında eldeki alet boş yuvaya geri takılır. Seçimden önce kemer doluysa eldeki alet fiziksel olarak yere bırakılır.
Fener yalnız Equipped durumunda çalışır. Eski kamera feneri sahnede devre dışıdır.
Üç başlangıç aleti oyuncunun ilk konumunun önünde güvertededir.

## Doğrulama

Unity Play Mode içinde MCP ile:
- Bakış ışını üzerinden yerdeki aleti hedefleme ve PlayerInteractor.TryInteract ile alma: geçti.
- Dört fiziksel yuvanın ayrı hedeflenebilmesi, boş yuvaya aynı etkileşim yolu üzerinden takma: geçti.
- Dolu yuvanın ve beltAttachable=false Tool'un reddedilmesi: geçti.
- Ayrı taşıma, kemer, kuşanma durumları; çekiç sağ/keski sol; tek yuva kullanımı: geçti.
- Dört dolu yuva + elde beşinci alet senaryosunda seçim, fiziksel düşürme ve yeniden alma: geçti.
- Input System'e sentetik gamepad olayları gönderilerek saat yönü 1–4 eşlemesi: geçti.
- Sonar oturumu sırasında D-pad'in kemeri değiştirmemesi, aynı girişin sonar ayarına gitmesi ve çıkış sonrası kemere dönmesi: geçti.
- Sentetik Q/F ve gamepad kuzey/sağ tetik olaylarıyla kuşanma ve fener kullanımı: geçti.
- Son fener pozunda ışının bakış doğrultusuyla skaler çarpımı >0.999; tutuş ekran içinde: geçti.
- RenderTexture ile gerçek oyuncu kamerasından iki elli set, kemer ve fener görselleri incelendi.
- Son kayıt: üç World Tool, dört boş yuva, oyuncu/etkileşim bileşenleri etkin, QA nesnesi yok, Console hata sayısı sıfır.

Fiziksel bir gamepad ile elle oynanış testi yapılmadı; gamepad doğrulaması Unity Input System olaylarıyla yapıldı.
Bu prototip ekipman alma/takma/kuşanma ve fener kullanımını kapsar. Numune toplama ve kaya kırma oyun mantığı henüz eklenmedi.
