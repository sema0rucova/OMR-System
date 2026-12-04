# Aşama 2 · Kenar tespiti ve morfoloji (görevler #10–#13)

Bu not rapordaki *Methodology* ve *Experiments* bölümlerinin Aşama 2 taslağıdır.
Kod: `src/edges.py`, `src/morphology.py`. Testler: `tests/test_edges.py`, `tests/test_morphology.py`.
Deneyler: `src/experiments_stage2.py`, şekiller: `src/figures_stage2.py`, tüm tablolar: `outputs/stage2_results.md`.

Kısıt: hazır görüntü işleme fonksiyonu yok. Her şey NumPy ile elle yazıldı; convolution Aşama 1'deki `convolve2d`'dir.
scipy yalnızca testlerde bağımsız doğrulama için kullanıldı.

## 1. Amaç

Fotoğraftaki kâğıdın dış çerçevesini bulmak için önce "kenar haritası" (kenar piksellerinin 1, diğerlerinin 0 olduğu görüntü) gerekir.
Sonraki aşama (#14–#16) bu haritadan kâğıdın 4 köşesini çıkarır.

## 2. Yöntem

### #10 Sobel (Gx, Gy)
İki 3×3 maske kullanılır. Gx soldan sağa parlaklık değişimini, Gy yukarıdan aşağıya değişimi ölçer.
Her maske "bir yönde fark al, dik yönde (1-2-1) ağırlıklı ortalama al" demektir; böylece tek piksel gürültüye daha az duyarlıdır.
Maskeler `convolve2d` kernel'i çevirdiği için önceden çevrilerek verilir; sonuçta "parlaklık artışı = pozitif" işaret kuralı korunur (testle doğrulandı).

### #11 Gradyan büyüklüğü ve yönü
`büyüklük = sqrt(Gx² + Gy²)` kenarın ne kadar güçlü olduğunu, `yön = arctan2(Gy, Gx)` parlaklığın en hızlı arttığı yönü verir.
Gradyan kenara diktir. Görüntüde y ekseni aşağı doğrudur.

### #12 Eşikleme ve NMS
- **Eşik:** büyüklüğü bir eşiğin üstünde olan pikseller kenar sayılır. Üç seçenek uygulandı: sabit değer, maksimumun oranı, **Otsu**.
  Otsu, büyüklük değerlerini iki gruba öyle böler ki gruplar arası varyans en büyük olur (histogram `np.bincount` ile, tüm adaylar denenir).
- **NMS (non-maximum suppression, isteğe bağlı):** her piksel, gradyan yönündeki iki komşusuyla kıyaslanır; yerel maksimum değilse silinir.
  Böylece birkaç piksel kalınlığındaki kenar 1 piksele iner. Yön 4 sektöre bölünür (0°, 45°, 90°, 135°).
  Eşitlikte tek piksel kalsın diye önceki komşudan *kesin* büyük, sonrakinden büyük-eşit koşulu kullanıldı.

### #13 Morfoloji
Yapı elemanları: kare, artı, daire (`structuring_element`). Dört işlem: dilation (genişletme), erosion (aşındırma), opening (açma = erosion→dilation), closing (kapama = dilation→erosion).
Hız için döngü piksellerde değil yapı elemanının noktalarındadır: dilation = kaydırılmış kopyaların OR'u, erosion = AND'i.
Sınır kararı: erosion'da görüntü dışı 0 sayılır (standart tanım); closing'in erosion adımında 1 sayılır, aksi halde kenara değen çizgi kısalırdı (testle doğrulandı).

## 3. Doğrulama (testler)

20 test geçti (`python -m tests.test_edges`, `python -m tests.test_morphology`).
- Sobel çıktısı scipy `correlate` ile birebir aynı (rastgele görüntü). Düşey kenarda Gx = 800 elle hesaplandı ve eşleşti.
- Yön testleri: sağa artan kenar 0°, aşağı artan kenar +90°, ters kenar 180°, çapraz rampa 45°.
- Düz görüntüde büyüklük 0; Otsu sahte kenar üretmiyor. Transpoze görüntüde büyüklük transpoze çıkıyor.
- Otsu iki kümeli (ve gürültülü iki kümeli) veride doğru bölgede.
- NMS her satırda kenarı tam 1 piksele indiriyor, en güçlü pikseli koruyor.
- Morfoloji: dilation/erosion üç şekil × iki boyut için scipy ile birebir; simetrik olmayan yapı elemanı dahil; opening/closing tanımdan doğrulandı;
  idempotans ve sıralama özellikleri (`opening ⊆ görüntü ⊆ closing`) sağlandı.

## 4. Parametre seçimi ve alternatifler

Değerlendirme iki yerde yapıldı:
1. **Sentetik görüntüler** (kâğıt dörtgeni + gürültü + gölge; gerçek sınır *bilinir*): precision / recall / F1, 2 piksel toleransla.
   Parametre taraması dört durumda: temiz, gürültülü (gürültü std 25), düşük kontrast, içerikli (kâğıt üstünde baloncuklar; bunda iç daireler 'yanlış pozitif' sayıldığı için sadece recall=1.00 anlamlı, Tablo 1'e girmedi). Morfoloji deneyinde ek olarak kenarın bir bölümünde ışık lekesi var.
2. **14 gerçek fotoğraf** (en uzun kenar ≤ 640 px): kenar yoğunluğu, tek başına kalan piksel oranı, kalınlık göstergesi, bağlı bileşenler, süre.
   Gerçek fotoğraflarda kâğıt köşelerinin gerçek konumu henüz elle işaretlenmedi; gerçek köşe hatası Aşama 3'te ölçülecek.

| Karar | Seçilen | Alternatifler ve gerekçe |
|---|---|---|
| Blur σ | **1.5** | σ=0–1'de kâğıt dokusu/gürültü kenar olur (gerçek fotoğrafta kalınlık düşük ama tek pikseller artar); σ=3'te NMS'siz F1 0.79'a düşer, kenar kalınlaşır ve köşeler yuvarlanır. σ=1–1.5 sentetikte F1≈1.00 |
| Eşik | **Otsu** | Sabit oran 0.1 her σ'da zayıf (F1 0.25–0.58); 0.3 iyi ama ışığa bağlı bir ayar. Otsu ayar gerektirmeden σ=1–2'de F1≥0.93 (σ=0'da gürültü yüzünden 0.42) |
| NMS | **açık** | NMS'siz harita kalın bant (kalınlık göstergesi 0.39–0.62, σ büyüdükçe artar); NMS 1 piksel verir (gösterge 0.00). Büyük σ'da NMS F1'i 0.79→1.00'a çıkarır. Maliyet: küçük kopukluklar → closing |
| Son işlem | **closing kare 3×3** | closing yok: en büyük bileşen 1643 px; kare 3: 3938 px (kopuklar kapandı); kare 5: 5848 px ama iç/dış çerçeveleri ve yazıyı da birleştiriyor |

Sonuç zinciri: `gri → Gaussian σ=1.5 → Sobel → NMS → Otsu → closing 3×3` (`src/config.py` içinde `EDGE_*`).

### Morfoloji bulguları (sentetik, gürültüye açık kenar haritası)
- **Opening 3×3** kalın haritada precision'ı **0.24 → 0.97**, F1'i 0.39 → 0.98 yaptı (tek piksel lekeler silindi); bedeli: çerçevede ortalama 2 küçük kopukluk.
- **Closing** ve **dilation** gürültüyü de şişirdiği için bu ayarda precision'ı düşürdü (0.24 → 0.19 ve 0.09).
- **İnce (NMS'li) haritada opening kullanılmaz**: 1 piksellik çizgiyi tamamen siler (F1 = 0). Bu yüzden ince haritaya yalnızca closing uygulanır.
- İyi ayarlı kenar haritasında (σ=2, rel 0.3) morfoloji neredeyse etkisiz; yani morfoloji kötü ayarı kurtarmak için değil, küçük kopuk/leke temizliği içindir.
- Gerçek fotoğraflarda closing kare 3×3 kalınlık göstergesini 0.39 → 0.60, opening 0.39 → 0.44 yaptı; hepsi 1 ms civarı (640 px).

## 5. Sonuçlar

- 14 fotoğrafın tamamında kâğıdın dış çerçevesi seçilen zincirle **sürekli bir çizgi** olarak çıkıyor (Şekil 6, ve 640 px'te doğrudan kontrol).
  Eğik, gölgeli ve düşük ışıklı fotoğraflar dahil.
- Kenar yoğunluğu 0.023–0.030 (tüm piksellerin %2–3'ü). Süre: 640 px görüntüde blur + Sobel + NMS + eşik ≈ 0.05 sn.
- Kâğıt üstündeki baloncuklar, yazılar ve basılı iç çerçeve de kenar olarak çıkar (iç çerçeve çift çizgi: mürekkebin iki yanı).
  Dış çerçeveyi bunlardan ayırmak Aşama 3'ün (#14–#15) işidir: en büyük/dıştaki bağlı bileşen seçilecek.

## 6. Hatalar ve çıkarılan ders (dürüst kayıt)
- İlk sürümde Otsu eşiği NMS'den *sonra* kalan piksellerden hesaplanıyordu; eşik yükseldi ve kâğıdın zayıf dış kenarı kesik kesik çıktı.
  Eşik artık NMS'den *önce* tüm büyüklük haritasından hesaplanıyor.
- Şekillerde 1 piksellik çizgiler küçültülünce kesik görünüyordu (yeniden örnekleme sorunu, algoritma hatası değil); `antialiased` çizimle giderildi, gerçek çözünürlükte kontrol edildi.

## 7. Sınırlamalar (raporun *Discussion* bölümü için)
- Sentetik "kâğıt kenarı" kolay bir problem; F1 1.00'a doyuyor, bu yüzden sentetik sonuçlar parametreleri *ayırmaktan* çok kötü ayarları *elemek* için kullanıldı.
- Gerçek fotoğraflarda gerçek köşe konumu yok; seçilen değerler **geçicidir**, Aşama 3'te köşe hatası (px) ölçülünce gerekirse güncellenecek.
- Otsu tek eşik kullanır; çok güçlü gölge/parlama olan fotoğrafta zayıf kenarı kaçırabilir (sentetik ışık lekesi deneyinde kopukluk gözlendi). Çift eşikli (histerezis) eşikleme olası iyileştirmedir.
- NMS yönü 4 sektöre yuvarlıyor; çok yumuşak kenarda 1–2 piksel kayma olabilir.

## 8. Şekiller
`outputs/stage2_fig1_pipeline.png` (zincir), `fig2_sigma`, `fig3_threshold`, `fig4_nms`, `fig5_morphology`, `fig6_all_photos` (14 fotoğraf), `fig7_synthetic_f1`, `fig8_morph_scores`. Altyazılar şekillerin içindedir.
