# v02 su altı optimizasyonu

Çalışılan sahne: `Assets/Scenes/Odysseyus_UnderwaterMap_v02.unity`.
Sahne yedeği: `Assets/Scenes/BeforeEcologyOptimization.unity`.

## Karşılaştırma

Unity Editor Play Mode, 1280×720 render hedefi, aynı iki kamera konumu ve aynı fener ayarları. Her konumda 45 ısınma karesinden sonra 80 kare örneklendi. Kamera konumları `Views.json`, ham ölçümler `Before.txt` ve `After.txt` dosyalarında. Bunlar bağımsız oyun build'i veya bütün haritada minimum FPS garantisi değildir.

| Ölçüm | Önce | Sonra |
|---|---:|---:|
| Üst bölüm medyan kare süresi | 162,02 ms | 33,45 ms |
| Üst bölüm yaklaşık FPS | 6,2 | 29,9 |
| Alt bölüm medyan kare süresi | 134,72 ms | 35,81 ms |
| Alt bölüm yaklaşık FPS | 7,4 | 27,9 |
| Üst bölüm üçgen sayacı | 5.373.312 | 779.792 |
| Alt bölüm üçgen sayacı | 17.129.632 | 1.911.276 |

Üçgen sayacı render geçişlerini de içerebilir; benzersiz sahne geometrisi miktarı değildir. Draw Calls sayacı bu oturumda sıfır döndüğü için geçerli bir draw-call ölçümü olarak kullanılmadı. FPS değerleri medyan kare süresinin tersinden hesaplandı.

## Yapılanlar

- Üst koloniler 1.208 → 540; alt koloniler 4.200 → 1.956.
- Çalılar 2.000 → 658; yoğun, çok gövdeli varyantlar 473 → 56. Büyük örnekler korundu, dağılımda yoğun kümeler ve boş bölgeler ayrıldı.
- 1.285 kabartı tabakası korundu. Görünen üst yüz ve kenar geometrisi değiştirilmedi; kayanın içine gömülü alt kapak yalnızca çizim kopyasından çıkarıldı. Kapalı kaynak mesh'leri korundu. Tabaka çizim geometrisi 7.362.992 → 4.500.274 üçgen.
- Her tabaka kendi kayasının LOD0 grubuna bağlandı; kaya düşük detaya geçtiğinde ayrı tabaka da kapanıyor.
- Küçük canlıların LOD geçişleri erkene alındı, gölge çizimleri kapatıldı. Üst habitat chunk'larının görünme mesafesi 65 m.
- `EcologyDistanceCulling`: tek bir yönetici ve Unity CullingGroup ile 1.435 kaya ve 2.614 canlı LOD grubu yönetiliyor. Kaya küresine 35 m'den uzakta düşük detay, 110 m'den uzakta çizim kapalı; canlı küresine 50 m'den uzakta çizim kapalı. Mesafeler nesnenin sınırlayıcı küresinin yüzeyine göredir. Kamera değişimi takip edilir; bileşen kapanınca çizim durumları geri yüklenir.
- Culling yalnızca çizimi etkiler. Nesneler, kaya collider'ları, sonar ve maden verileri aktif kalır. 48 pembe Neralit kristali dört grupta korundu.
- Canlı generator'larının ayarları ve son işlem LOD ayarları güncellendi; yeniden üretimde culling referansları yenilenir.

## Doğrulama ve sınırlar

`Validation.txt`: kapalı kaynak kabuklar, çizim kopyalarının üst ve kenar yüzleri, kabuk-kaya LOD sahipliği, çalı ankrajları, culling referansları ve Play Mode sonrası görünürlük kontrolü geçti. `../LowerGardenLife/Verify.txt`: 48 kristalin ve 1.956 alt koloninin yüzeye oturması geçti. Console'da son kontrolde hata yok; v02 kaydedildi.

Bu bir demo optimizasyonudur. 10×10 km chunk streaming, varlıkların bellekten boşaltılması, GPU üzerinden prosedürel çizim ve 60 FPS hedefinin hedef donanımdaki build testi henüz yapılmadı. Sahnedeki dekorların tamamı hâlâ bellekte bulunur. Uzaklık/LOD geçişleri şu an keskindir; son sualtı görüş mesafesine göre görsel geçiş ayarı gerekir.

Unity menüsü: `Tools > Odysseyus > Optimization`. Yoğunluk azaltma menüsü tek seferliktir; aynı dağılımı tekrar seyreltmeyi önleyen koruma vardır. Kaya veya kabukları yeniden üretirsen `3 Optimize Renderers` ile kabuk LOD eşlemesini tekrar kur. Eski `Ecology Expansion / 7 Final Surface Fit` işlemi eski uzun menzilli LOD ayarını geri getirir; sonrasında da Optimize Renderers çalıştırılmalıdır.

Önce/sonra görüntüleri: `Before_0.png`, `After_0.png` (üst); `Before_1.png`, `After_1.png` (alt).
