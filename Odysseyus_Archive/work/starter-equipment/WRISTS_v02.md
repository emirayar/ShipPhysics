# Bilek revizyonu — v02

Güncel dosya: `Odysseyus_Starter_Equipment_v02.blend`. Bu dosya karakterin bilek revizyonunu kemer ve aletlerle birlikte içerir.

İki eldivende bilek kalınlaştırıldı, eldivenin bağlı yüzeyi manşetin içine 8 cm uzatıldı. El–önkol ağırlıkları 8,4 cm'lik bölgede yumuşak geçişle yeniden dağıtıldı. Kol ağzı daraltıldı ve manşetin altına çekildi; lacivert manşetler ve ince reflektör şeritleri oval kesitlerle yeniden modellendi. Manşetin içindeki ceket yüzeyi aynı ağırlıkları kullanır.

Avuç ve parmak tutuş merkezleri, el soketleri, kemer ve dört alet korunmuştur. Ana karakter kaynak dosyasına yazılmadı; önceki ekipman v01 dosyası korunur. Unity'ye aktarım yapılmadı.

Dosya 95. karede iki elli kavrama önizlemesiyle açılır. 1. kare açık el, 25 fener, 75 numune kabı, 115 çekici kaldırma, 135 yaklaşma pozudur.

Kontrol: iki eldiven de tek bağlı ve kapalı manifold yüzey; maksimum ağırlık toplamı hatası 0,00000003. Sekiz mevcut pozda deforme geometri kontrolü; açık el, kavrama ve çekici kaldırma pozlarında görsel inceleme yapıldı. Ayrıntılar `validation_wrists_v02.json` dosyasındadır. Yeniden üretim betiği `refine_wrists.py`, ekipman v01 dosyasından çalıştırılır.
