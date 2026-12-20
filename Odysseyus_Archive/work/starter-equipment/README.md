# Odysseyus başlangıç ekipmanları

`Odysseyus_Starter_Equipment_v01.blend` karakter, fiziksel kemer, dört yuva ve dört ayrı alet mesh'i içerir. Kaynak karakter: `work/crew-body-v02/Odysseyus_Crew_Body_v02.blend`. Ölçü birimi metre, karakter önü -Y.

## Yuvalar

1. Fener — 19 cm; sağ elde.
2. Numune kabı — 14 cm; sol elde.
3. Jeoloji takımı — 33,4 cm çekiç sağ elde, 29,4 cm keski sol elde. İki ayrı mesh aynı envanter yuvasını paylaşır.
4. Görünür boş yedek yuva.

## Önizleme

Zaman çizelgesinde kare 1: tüm aletler kemerde; 25: fener sağ elde; 75: numune kabı sol elde; 95: çekiç ve keski iki elde; 115/135: mevcut karakterin çekiç pozları; 145: kemere dönüş.

`KIT_CONTROL | equipment_mode 0-3` özel özelliği 0=kemer, 1=fener, 2=numune, 3=jeoloji takımı. Bu özellik zaman çizelgesinde anahtarlanmıştır. Serbest elle değiştirmek için ilgili animasyon kanalını susturun. `STOW` nesneleri kemer konumlarını; `EQUIP` nesneleri karakterin el soketlerine göre tutuş dönüşlerini taşır. Her alet mesh'inin merkezi avuç tutuş merkezidir; yerel +Z aletin uzun eksenidir.

`CAM | Equipment fitted` kemer yakın planı; `CAM | Equipment in hands` iki elde kullanım yakın planı. Dört alet `EQUIPMENT | Separate tools` koleksiyonunda ayrı seçilebilir. Kemer, tokalar ve yuvalar `EQUIPMENT | Belt and four docks` içindedir.

Dosya Blender model ve yerleşim teslimidir. Unity envanter kodu veya Unity animasyon kurulumu içermez. Blender constraint/driver geçişleri doğrudan FBX oyun mantığı olarak aktarılmaz; motor tarafında aynı soket ilişkileri kurulmalıdır. Numune kabının kapağı bu sürümde kabın mesh'ine dahildir, açılma animasyonu yoktur.

`validation.json`: dört slot, dört UV'li alet mesh'i, kapalı manifold alet bileşenleri ve yedi önizleme karesindeki soket dönüşleri doğrulanmıştır. Mesh'ler çok malzemeli ve birden fazla kapalı geometrik bileşen içerir.

Yeniden üretim: kaynak karakter dosyasını açın, `build_equipment.py`, ardından `finalize_equipment.py` çalıştırın. `render_previews.py` teslim edilen dosyadan görseller üretir.

