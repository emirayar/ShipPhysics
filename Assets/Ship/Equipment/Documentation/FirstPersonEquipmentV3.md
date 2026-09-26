# First-person grip and pickup revision V3

- Sol elin keski ve numune kabı bağlantı eksenleri düzeltildi. Başparmak üstte; parmaklar sapı sarar. Sol tutuş açısı sağ elden bağımsızdır.
- Fener tutuşunda bilek sapın altına alındı. Fener ışını bakış yönüne hizalı kalır.
- FirstPersonBeltLook: aşağı bakarken kamera ileri ofseti 0.22 m'den -0.035 m'ye çekilir (45–70 derece arasında). Böylece yan yuvalar gözün arkasında kalmaz.
- Kemer incelenirken FPS elleri cepleri kapatmamak için aşağı çekilir; normal bakışta yüksek el pozları korunur.
- E ile alma yaklaşık 0.52 saniyelik uzanma / kavrama / geri çekme hareketidir. Nesne ilk yüzde 38 boyunca dünyada kalır; kavrama anında Carried olur. Animasyon sırasında yeniden alma, kuşanma, yuva değiştirme ve başka etkileşim engellenir.
- Taşıma halen crosshair önündedir; yalnız Tool kuşanabilir. Alma hareketi normal CarryableItem nesnelerinde de çalışır.
- Kavramadan önce kesilen alma hareketi nesnenin önceki fizik durumunu geri yükler.

## Doğrulama
Gerçek oyuncu kamera konumu ve normal 85 derece bakış sınırı kullanıldı; serbest Camera.LookAt ile bu sınır aşılmadı.
- Yuva 1: yaw +28, pitch 72.3 derece — E ile yerleştirme geçti.
- Yuva 2: yaw -28, pitch 71.1 derece — E ile yerleştirme geçti.
- Yuva 3: yaw +76, pitch 69.0 derece — E ile yerleştirme geçti.
- Yuva 4: yaw -76, pitch 69.0 derece — E ile yerleştirme geçti.
- E ile alma başlatıldığında nesne World kaldı; el ilk uzanmada 7.5 cm ilerledi.
- Kavrama eşiğinde nesne Carried oldu; geri çekme tamamlanınca normal nesne yine kuşanılamadı.
- Yarım kalan uzanmada nesnenin Rigidbody ve collider durumu geri yüklendi.
- Sol/sağ kavrama ve fener gerçek FPS kamera renderlarıyla incelendi.

Referans görseller yalnızca tutuş yönü ve okunabilirlik için kullanıldı; üzerlerindeki yazılar talimat olarak alınmadı.
Bu not V2'nin aşağı bakışta ellerin daima görünür kalacağı davranışını değiştirir: kemer incelenirken eller cepleri açmak için çekilir.
