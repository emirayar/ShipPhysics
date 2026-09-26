# Odysseyus — birinci şahıs ekipman revizyonu

## Taşıma ve kuşanma
- CarryableItem: normal nesneler E/X ile alınır, crosshair önünde yaklaşık 0.85 m mesafede taşınır, G/R3 ile bırakılır. Duvara yaklaşınca taşıma mesafesi kısalır. Nesnenin ölçeği korunur.
- Tool, CarryableItem'dan türetilir. Yalnız Tool kuşanabilir. Q/Y taşıma ile kuşanma arasında geçer.
- Kuşanma sırasında nesne yaklaşık 0.24 saniyede ellere geçer; parmaklar eşzamanlı kapanır. Taşımaya dönünce parmaklar gevşer, nesne nişangâh önüne döner.
- Normal nesneler kuşanılamaz ve alet kemerine takılamaz. Kemer yalnız beltAttachable=true Tool kabul eder.
- Çekiç sağ, keski sol elde. İkisi tek Tool ve tek kemer yuvasıdır.
- Fener yalnız kuşanıldığında F/sağ tetik ile çalışır.
- Dört yuva: 1–2–3–4 / ↑→↓←. E/X boş fiziksel yuvaya takar. Dolu kemerden seçim eldeki nesneyi yere bırakır.
- Sonar ayar oturumu sırasında yön tuşları sonar içindir; kemer/kuşanma engellenir.

## Animasyon ve görünüm
FirstPersonEquipmentPose, mevcut Blender karakterinin rig ve FK parmak pozlarını kullanır. Dış animasyon veya Mixamo indirilmedi.
- Kameradan bağımsız dünya gövdesi ve kameraya bağlı ayrı skinned FPS kolları.
- Dirsek yönü belirlenmiş iki kemikli kol IK çözümü; kaynak grip socket eksenleri korunur.
- Parmaklar boşta, fener, numune kabı ve çekiç/keski FK pozlarına yumuşak geçer.
- Baş üstü/aşağı bakış dahil FPS elleri görüntüde kalır. Silah/alet kameranın alt köşelerinde okunabilir boyutta tutulur.
- Yürüme salınımı, küçük nefes/bakış hareketi; gövde yönünde yumuşak takip, omurgada dönüş ve procedural bacak yürüyüşü.
- Aşağı bakış gövde yönünü korur; kemer yuvaları yatay bakışla hedeflenebilir.
- URP overlay kamera kolları ve kuşanılmış aleti çizer. Taşınan nesne dünya katmanında kalır.
- Inspector: FirstPersonEquipmentPose üzerinde rigOffset, idleRight/Left, equippedRight/Left, poseSpeed, bodyTurnSpeed, walkBob. PlayerToolBelt üzerinde carryDistance/carryOffset, CarryableItem üzerinde presentationTime.

## Doğrulama — Unity MCP, Play Mode
- Üç alet için gerçek oyuncu kamerasından render alınıp tutuşlar incelendi.
- Taşıma crosshair anchor'ına, kuşanma el socket'lerine bağlı: geçti.
- Normal nesne taşınır; kuşanma ve kemere takma reddedilir: geçti.
- Parmak FK kapanması (>25 derece) ve boşta poza dönüşü (<1 derece hata): geçti.
- Kamera pitch -70 / 0 / +70 derecede iki el ekran içinde; fener doğrultusu bakışla hizalı: geçti.
- Gövde ani dönmez; 55 derece dönüşü yumuşak takip eder; aşağı bakışta yön korunur: geçti.
- Input System W girdisiyle procedural yürüyüş bacakları hareket eder: geçti.
- Çekiç/keski tek yuva, dolu kemerde normal nesneyi düşürme ve yeniden alma: geçti.
- Sonar bağlamında kemer/kuşanma engeli korunur: geçti.
- Test nesneleri Play Mode'da oluşturuldu; kayıtlı başlangıç sahnesine eklenmedi.

Bu revizyon tutuş/taşıma/kuşanma ve gövde animasyonudur. Kaya kırma/numune toplama kullanım eylemleri sonraki aşamaya bırakıldı.
