# Aşama 8 · İkilileştirme, doluluk ölçümü, karar kuralı ve notlandırma (görevler #24–#28)

Rapordaki *Methodology*, *Experiments* ve *Challenging cases* bölümlerinin taslağı (Sama'nın kısmı).
Kod: `src/binarize.py` (#24), `src/bubbles.py` (#25–#27), `src/grade.py` (#28). Testler: `tests/test_binarize.py` (13), `tests/test_bubbles.py` (12), `tests/test_grade.py` (10). Deneyler/şekiller: `src/experiments_stage8.py`. Tablolar: `outputs/stage8_results.md`.
Kısıt: hazır fonksiyon yok (`cv2.threshold`, `skimage.filters.threshold_otsu` vb. kullanılmadı); NumPy ile elle yazıldı. scipy yalnızca testte bağımsız doğrulama için (`uniform_filter`).

## 1. İkilileştirme (#24)
Çıktı: `uint8` 0/1, **1 = koyu** (mürekkep/işaret). Üç yöntem karşılaştırıldı:
1. **Sabit eşik** (`threshold_fixed`): piksel < t. Parametre ışığa bağımlı.
2. **Otsu** (`otsu_threshold`): histogram `np.bincount` ile; her k için sınıf-arası varyans σ_b²(k) = (μ_T·ω(k) − μ(k))² / (ω(k)(1−ω(k))) hesaplanır, en büyüğü seçilir. Eşik **yalnızca cevap alanından** (`answer_area_mask`) alınabilir: kalın siyah çerçeve ve başlık, tüm sayfa histogramında baskın olup eşiği işaretlerin altına çekebilir (testte gösterildi: maskesiz eşik 1, maskeli 121).
3. **Yerel ortalama eşik** (`adaptive_threshold`): piksel < yerel_ortalama·(1−c). Yerel ortalama **integral görüntü** ile (4 okuma/piksel, pencere boyutundan bağımsız maliyet); kenarlarda replicate dolgu (Roujina'nın `pad_image`'ı).

Doğrulama: Otsu, sınıf-içi varyansı en küçük yapan eşiği doğrudan tanımdan (döngüyle) bulan referansla ±1 seviye uyuşuyor (4 farklı karışım); yerel ortalama, kaba kuvvet döngüsü ve `scipy.ndimage.uniform_filter(mode='nearest')` ile birebir aynı; ışık eğimli sentetik görüntüde sabit eşik 500+ piksel yanlışken yerel eşik noktaları yakalıyor. İki mutasyon (Otsu paydası, integral görüntü işareti) testleri kırdı.

## 2. Baloncuk ROI'si ve doluluk oranı (#25, #26)
Her baloncuk için `config.bubble_center(q, o)` çevresinde **disk** (yarıçap 0.6·R = 7.2 px, 161 piksel). Halka (2 px, yarıçap ≈10–12) diskin dışında kalır; böylece boş baloncukta oran ≈ 0, dolu baloncukta ≈ 1 ve kenara taşan kalem izi ölçümü etkilemez. Doluluk oranı = diskteki koyu piksel oranı. Çıktı 20×5 matris.
Testler: boş şablonda tüm oranlar tam 0; dolu şablonda 100 baloncuğun oranı, işaretlenen şıklar için tam 1 / diğerleri 0; disk piksel sayısı kaba kuvvet sayımıyla aynı; kenar durumları; ROI'nin halkaya ve komşuya değmediği.

## 3. Karar kuralı (#27)
`decide(oranlar, t_fill, rel)`:
- en dolu şık < `t_fill` ise soru **boş**;
- aksi halde `max(t_fill, rel·en_yüksek)` üstündeki şıklar işaretli sayılır: biri → **tek cevap**, birden fazlası → **çoklu işaret** (geçersiz; harfler sırayla, ör. "CD").
`rel` kuralı, belirgin bir işaret yanında hafif lekeyi (ör. 0.95 ve 0.5) çift işaret saymamak içindir. Sınır değeri dahil (≥). Parametreler: `config.FILL_THRESHOLD`=0.40, `FILL_DISC_FRAC`=0.6, `FILL_REL`=0.7.

## 4. Notlandırma (#28)
`grade(cevaplar, durumlar, anahtar)`: boş → **boş**; çoklu işaret → **geçersiz** (puan yok, doğru şık dahil olsa da); tek işaret → anahtarla aynıysa **doğru**, değilse **yanlış**. Puan = doğru sayısı / 20 (+ yüzde); yanlış cevap için ceza yok. `format_report` soru bazında özet yazar. Komut satırı: `python -m src.grade outputs/flat/sheetD_flat_flat.png`.
Karşılaştırma: `compare_with_ground_truth` okunan cevabı `data/ground_truth.csv` ile soru bazında karşılaştırır (boş = '', çift işaret harf sırasından bağımsız).

## 5. Deneyler (`outputs/stage8_results.md`)
Girdi: #23'teki 14 düz sayfa (kaba demo köşeleriyle; hizalama kayması ≈ 5 px). 280 soru.

**İkilileştirme yöntemleri** (disk 0.6·R, t_fill 0.40, rel 0.7):
- Sabit eşik ışığa çok duyarlı: t=100 → %53.6, t=128 → %95.7, t=160 → %99.6. En iyi değer test setine uydurulmuş olur; yeni ışıkta tutmayabilir.
- Otsu (cevap alanı) %99.6 (279/280); tüm sayfa Otsu %99.3. Yerel ortalama (61, c=0.15) %99.6; pencere/c değişince %99.3–99.6. Yani Otsu ile yerel eşik aynı doğrulukta; Otsu ≈ 3 kat hızlı (0.006 sn vs 0.021 sn) ve ayarlanacak parametresi yok → **varsayılan Otsu (cevap alanı)**. Sabit eşik yalnızca eğitim amaçlı karşılaştırma için tutuldu.
- Gözlem (Şekil 1): gölge ve açık kurşun kalemde sabit 128 dolguları delikli yakalıyor, Otsu ve yerel eşik tamamını yakalıyor. Bu veride oran farkı küçük çünkü karar eşiği zaten 0.40; zor ışıkta fark artar.

**Seçilen ayar sonucu:** 279/280 soru (%99.6) doğru; 13/14 sayfada okunan puan gerçek puanla aynı (Tablo 2). Tek hata: sheetE_left_tilt q7 (yarım doldurulmuş, oran 0.33 < eşik) boş okundu → puan 19 yerine 20. Eşik: 0.20–0.75 aralığında doğruluk %98–100, yani sonuç eşiğe duyarsız (Şekil 3, Tablo 3–4). Zirve (t=0.30, %100) yerine **plato ortası 0.40** seçildi: 0.30, boş şıklardaki halka sızıntısının en yükseği olan 0.35'in hemen altında; yeni sayfalarda boş şık yanlış işaretli sayılma riski taşır.
**Uyarı:** parametreler bu 14 fotoğrafta seçildi (3 parametre, geniş plato); bağımsız test seti yok. Yeni sayfalarda doğruluk bundan düşük olabilir; raporda "test seti ayarlama için de kullanıldı" diye yazılmalı.

**Oran dağılımı (Şekil 2):** 1120 işaretsiz şığın en yükseği 0.35; 280 işaretli şığın 276'sı ≥0.77, kalan 4'ü 0.33–0.53 (E sayfasındaki yarım dolgular). İki grup arasındaki boşluk eşiği güvenle koyma imkânı veriyor; yarım dolgular bu boşluğun içinde, yani sorun eşikte değil işaretin kendisinde belirsizlik.
**Halka sızıntısı:** boş şıklardaki yüksek oranların nedeni #23'te bulunan sistematik ≈(−4, −2) px kaymadır; o şıklarda koyu pikseller diskin sağ-alt kenarında toplanıyor (halkanın bir kısmı disk içine giriyor). Hizalama düzeltilirse sızıntı azalır ve eşik marjı genişler.

**Hizalama hatasına dayanıklılık (Şekil 4, Tablo 5):** temiz sentetik sayfa, 12 px'e kadar kaymada %100 doğru okunuyor; boş şığın oranı en çok 0.22, dolu şığın oranı 0.47'ye iniyor. Bu temiz bir üst sınırdır (gürültü, gölge, yarım dolgu yok); gerçek fotoğraflarda marj daha dar.

## 6. Zor durumlar (rapor için)
- **Gölge / düşük ışık / kurşun kalem** (sheetB_shadow, sheetA_dim_light, sheetF_*): Otsu ile hepsi doğru okundu.
- **Çift işaret** (sheetD): 3/3 doğru ayrıldı (geçersiz). **Boş** (sheetC): 3/3 doğru boş okundu. **Taşan işaret** (A, C, F): disk halkanın içinde kaldığı için etkilenmedi.
- **Yarım dolgu** (sheetE q7, q14): q14 iki sayfada, q7 bir sayfada doğru; sheetE_left_tilt q7 oran 0.33 ile kaçtı. Çözüm: hizalamayı iyileştirmek (daha az sızıntı → daha düşük eşik güvenle kullanılabilir) veya "belirsiz" durumu ekleyip kullanıcıya göstermek.

## 7. Sınırlamalar
- Test seti küçük (14 sayfa, 6 farklı cevap kâğıdı × 2–3 çekim); aynı sayfanın farklı çekimleri bağımsız değil.
- Parametre seçimi ve değerlendirme aynı veride.
- Kaba demo köşeleri kullanıldı; Roujina'nın #14–#16 çıktısıyla sonuçlar yeniden üretilmeli (`python -m src.experiments_stage7` sonra `python -m src.experiments_stage8`).
- Puanlama kuralı (çoklu işaret = geçersiz, ceza yok) varsayım; öğretmen farklı isterse `grade` tek yerde değişir.

## 8. Şekiller
`outputs/stage8_fig1_binarization.png` (3 koşulda 4 görünüm), `fig2_fill_ratios` (oran dağılımı), `fig3_parameter_sweeps` (eşik × disk × rel), `fig4_shift_robustness` (kayma dayanıklılığı), `fig5_graded_overlay` (uçtan uca örnek). Altyazılar şekillerin içindedir.

> **Update (Stage 9):** the default binarisation was later changed from Otsu to adaptive local mean because Otsu failed silently under gradient shadows; see `report/stage9_notes.md`. Numbers above are the Otsu-era results.
