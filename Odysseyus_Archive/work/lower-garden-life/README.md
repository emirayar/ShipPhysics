# Odysseyus — Lower Garden Life v01

Orta kaya katmanının altındaki kurgusal, renkli ekosistem için ayrı Blender varlık paketi.

## İçerik
- Turuncu yelpaze kolonisi: 3 varyasyon.
- Kobalt/turkuaz tüp sünger: 3 varyasyon.
- Mor/altın tüylü koloni: 3 varyasyon.
- Mint uçlu taç polipleri: 3 varyasyon.
- Kehribar ağızlı mor tulumsu koloniler: 3 varyasyon.

15 ayrı model, her biri LOD0 ve LOD1 FBX olarak exports klasöründe. Ölçek metre, bağlantı noktası model tabanıdır. Blender sahnesindeki dizilim yalnızca sunum içindir; FBX'ler sıfır konumundan dışa aktarılmıştır. Stüdyo, kaideler ve yazılar dışa aktarıma dahil değildir.

## Malzemeler ve hafif ışıma
10 sade malzeme; dış texture bağımlılığı yoktur. Renk değerleri materials.json içinde lineer RGBA olarak kayıtlıdır. Yalnızca poliplerin küçük uç yüzeyleri (0.18) ve tulumsu kolonilerin ağız halkaları (0.12) emissive kullanır. Diğer gövdeler ışık altında görünür. Bunlar Blender shader değerleridir; Unity'de URP malzemelerine ayrıca aktarılıp oyun pozlamasında ayarlanmalıdır. Modele bağlı Point Light yoktur.

## Unity aktarımı
Henüz Unity demo sahnesine eklenmemiştir. FBX ithalatında metre ölçeği, Y-up yönü, taban pivotu ve malzeme eşlemesi kontrol edilmelidir. LODGroup, habitat dağılımı ve gerekli collider kararları Unity entegrasyonu sırasında verilecektir. FBX tek başına Blender emission görünümünü garanti etmez.

## Kontrol dosyaları
- LowerGarden_Overview.png: aydınlık stüdyo önizlemesi.
- LowerGarden_Dark.png: çok düşük dış ışık altında ışıma önizlemesi; oyun içi ekran görüntüsü değildir.
- manifest.json: boyutlar ve üçgen sayıları. Toplam LOD0: 48.356 üçgen.
- validation.json: kaydedilen Blender dosyasını yeniden açma ve LOD1 geometri kontrolleri.
- build_lower_pack.py: üretim kaynağı; yalnızca boş/başlangıç sahnesi koşulunda çalışır, mevcut projeleri silerek çalıştırılmamalıdır.

Bu ilk sürüm stilize organik geometridir; gerçek türlerin birebir bilimsel rekonstrüksiyonu değildir. Animasyon ve oyun içi yerleşim bu pakete dahil değildir.
