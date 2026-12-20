# V06 — original generator, flat reserve removed

Kullanıcının istediği kaynak kuralı `work/macro-seafloor-v01/build_macro.py` içinde bulundu:

```python
reserve = f.ellipse(u, v, -2700., -1600., 2550., 3050., mesa=True)
raw = f.mix(raw, plain, rg.outputs['Sediment'])
```

Bu maske batı/güneybatıdaki büyük bir bölgeyi seed değişse bile düz sediment tabanına zorluyordu. `reserve` üretimi ve hesaplanan jeolojiyi `plain` ile değiştiren karışım kaldırıldı. Sediment çıkışı geriye uyumluluk için sabit 0 kaldı. Derinlik güvenlik sınırları korunur.

Asıl `build_macro.py` ve blend içindeki gömülü kopyası düzeltildi. Betiğin eski kopyası `inputs/build_macro_before_reserve_removal.py` içindedir. Canlı Geometry Nodes karşılığı da aynı şekilde güncellendi.

V05'te eklenen özel güneybatı şekilleri kullanılmaz. Bunun için V05 öncesindeki kayıt `../macro-seafloor-v05/inputs/Active_V04_before_macro_revision.blend` kaynak alınır. V03/V04 secondary node grupları ve üç kontrolü de kaldırılır. Yeni plateau, canyon, noise veya dağılım katmanı eklenmez.

Mevcut 01–11 makro grupları, WORLD_SEED sistemi ve kullanıcı parametreleri korunur. Bu değişiklik zorunlu boş alanı kaldırır; kalan kod hâlâ mevcut bölgesel plato/kanyon tanımlarını kullanır. Her noktaya aynı miktarda rölyef uygulanacağı veya yoğunluk kotası doldurulacağı iddia edilmez.

`remove_flat_reserve.py` kaynak snapshot açıkken V06'yı üretir. `validate_reserve_removal.py` maske değerini, seed değişimlerini, artık özel yapı/secondary kalmadığını, mesh sınırlarını ve topolojiyi denetler.
