# Aşama 6 · Warping: bilinear interpolasyon (görev #22)

Rapordaki *Methodology* ve *Experiments* bölümlerinin taslağı (Sama'nın kısmı).
Kod: `src/warp.py` (`bilinear_sample`, `nearest_sample`, `block_downscale`, `warp_perspective`). Testler: `tests/test_warp.py` (33). Deneyler/şekiller: `src/experiments_stage6.py`. Tablolar: `outputs/stage6_results.md`.
Kısıt: hazır fonksiyon yok (`cv2.remap`, `scipy.ndimage.map_coordinates` vb. kullanılmadı; scipy yalnızca testte bağımsız doğrulama için). Tüm örnekleme NumPy dizi işlemleriyle elle yazıldı.

## 1. Amaç
#21'de her çıktı pikseli için fotoğraftaki kaynak koordinat (u, v) bulundu; bu koordinat genelde tamsayı değildir (ör. 120.3, 87.8). Bu görevde o noktadaki gri değer çevredeki piksellerden hesaplanır ve düzleştirilmiş 850×1100 görüntü elde edilir.

## 2. Yöntem
**Bilinear interpolasyon.** (u, v) için x0 = ⌊u⌋, y0 = ⌊v⌋, fx = u − x0, fy = v − y0 ve dört komşu a = I(y0,x0), b = I(y0,x0+1), c = I(y0+1,x0), d = I(y0+1,x0+1):

`I(u,v) = (1−fx)(1−fy)·a + fx(1−fy)·b + (1−fx)fy·c + fx·fy·d`

Ağırlıklar toplamı 1'dir ve her ağırlık ilgili komşuya olan "yakınlık" ile orantılıdır. Doğrusal bir görüntüyü (I = αx + βy + γ) tam doğru yeniden üretir (testle doğrulandı).
- Sınır: koordinat [0, W−1]×[0, H−1] dışındaysa `fill` (varsayılan 255 = beyaz kâğıt) yazılır; 1e-6 tolerans + kenara sıkıştırma kayan nokta hatasından kaynaklanan yanlış "dışarıda" kararlarını önler. NaN (geçersiz) koordinatlar da `fill` alır.
- Alternatif: **en yakın komşu** (`floor(x+0.5)`): en hızlı, ama bir piksellik basamaklar bırakır.

**Küçültmede ön süzgeç.** Büyük fotoğrafta (3024×4032) yerel ölçek 1.2–2.8'dir (Aşama 5): her çıktı pikseli birden çok kaynak pikseli kapsar ama bilinear yalnızca 4 tanesine bakar → örtüşme. Çözüm: önce `k = max(1, ⌊medyan yerel ölçek⌋)` ile k×k blok ortalama (Aşama 1'in `shrink` fikri) uygulanır, köşeler `x' = (x − (k−1)/2)/k` ile yeni piksel merkezlerine taşınır (yarım piksel düzeltmesi yoksa tüm sayfa kayar; test mutasyonuyla doğrulandı). Küçük fotoğrafta k = 1, yani ön süzgeç devreye girmez.

**Referans (yalnızca deney için):** `supersample=n` her çıktı pikselini n×n alt örnekle alıp ortalar (piksel alanı ortalaması; yavaş).

## 3. Doğrulama (`python -m tests.test_warp`, 33 test)
- Elle hesap: [[0,10],[20,30]] üzerinde (0.5, 0.5) → 15, (0.25, 0.75) → 17.5 vb.
- Doğrusal rampada tam doğruluk (kayan nokta hatası düzeyinde); `scipy.ndimage.map_coordinates(order=1)` ile rastgele noktalarda aynı sonuç (yalnızca testte).
- Kimlik ve öteleme warp'ı; doğrusal bir fonksiyonu perspektifle düzleştirince beklenen fonksiyonun çıkması (uçtan uca).
- Sınır/dolgu, NaN, nearest, `block_downscale`, köşe dönüşümü, supersample, maske, hata durumları, gerçek şablon şekli.
- Mutasyon kontrolü: bozuk ağırlık ve eksik yarım piksel düzeltmesi testleri kırdı.

## 4. Deneyler (`outputs/stage6_results.md`)
**A) Sentetik, gerçek referanslı.** Kusursuz şablon (`template_filled.png`) bilinen homografiyle "fotoğraf"a çevrildi (3×3 / 2×2 alt örnekle: kameranın piksel ortalaması taklit edilir), sonra bilinen köşelerle geri düzleştirildi. 3 eğiklik × 2 ölçek (960×1280, 1920×2560).
- Keskin şablona göre MAE: nearest 3.9–4.9, bilinear 4.7–5.8 (960 ölçeği); 2.0–2.5 / 2.4–3.0 (1920 ölçeği). Yani **bu ölçütle bilinear biraz daha kötü**. Neden: fotoğraf zaten ≈1 piksel yumuşak; bilinear bir yumuşatma daha ekler (Sobel keskinliği: şablon 58.6, nearest 51.5, bilinear 48.1) ve MAE keskin kenarı olan referansta bulanıklığı cezalandırır. PSNR (büyük hatalara daha duyarlı) bilinear'da hafifçe daha yüksektir.
- Tanı: şablon 3×3 ortalama ile yumuşatılırsa (kameranın etkisine yaklaştırma; kaba bir kabul) bilinear 1.1–1.8, nearest 3.1–3.5 MAE verir (960 ölçeği). 1920 ölçeğinde fark daha küçük (2.1–2.6 / 3.2). Bu sonuç "bilinear daha doğru" kanıtı değil, "farkın yönü referansın keskinliğine bağlı" bulgusudur.
- Köşeler kusursuz olduğunda baloncuk ortalaması hatası iki yöntemde de 0.00 (baloncuk içi düzgün). Köşe 0.5 px kaydırılınca iki yöntem benzer bozulur (6.2 vs 6.6 MAE; tek preset üzerinde tanı ölçümü).

**B) 14 gerçek fotoğraf.** Gerçek referans yok; referans = 4×4 alt örnekli warp (piksel alanı ortalaması). Köşeler kaba demo yöntemiyle bulundu, bu yüzden burada köşe doğruluğu değil örnekleme farkı ölçülür.
- 960×1280 (11 foto): nearest 2.46, bilinear 0.24, bilinear+ön küçültme 0.24 (k = 1 olduğu için aynı).
- 3024×4032 (3 foto): nearest 3.72, bilinear 1.83, bilinear+ön küçültme 1.60. Ön küçültme en çok büyük fotoğrafta işe yarar (k = 2).
- Baloncuk özelliği (merkez disk ortalaması) farkı referansa göre: nearest 0.85–0.93, bilinear 0.16–0.31 gri seviye; yani sonraki aşamanın girdisi (doluluk) için fark küçük ama nearest'ta yaklaşık 3–6 kat büyük.
- Süre (850×1100): nearest ≈ 0.05 sn, bilinear ≈ 0.1 sn, bilinear+ön küçültme 3024×4032'de ≈ 0.23 sn, 4×4 alt örnek referans 1.4–1.7 sn.
- Uyarı: referans bilinear tabanlı olduğu için bu karşılaştırma bilinear lehine hafif yanlıdır.

## 5. Sonuç ve seçim
Varsayılan: **bilinear + otomatik ön küçültme**. Gerekçe: nearest'ın bir piksellik basamaklarını/kaymalarını önler, gerçek fotoğraflarda piksel alanı ortalamasına en yakın sonucu verir, büyük fotoğrafta örtüşmeyi azaltır, maliyeti küçüktür (≈ 0.1–0.2 sn). Ödünleşim: hafif bulanıklaştırır; keskin kenarlı sentetik referansa göre MAE'si nearest'tan yüksek olabilir. Baloncuk doluluğu gibi bölgesel ortalamalar için bu bulanıklık zararsızdır.

## 6. Sınırlamalar
- Sentetik "fotoğraf" ve 3×3 yumuşatma kabulü basit modellerdir (lens bozulması, gürültü, JPEG yok).
- Gerçek fotoğraflarda doğru (ground truth) düz görüntü yoktur; yalnızca yöntemler arası fark ölçüldü.
- Köşeler kaba demo yöntemiyle bulundu; gerçek köşe doğruluğu Roujina'nın #14–#16 çıktısıyla ölçülecek.

## 7. Şekiller
`outputs/stage6_fig1_warped_all.png` (14 düzleştirilmiş sayfa + baloncuk merkezleri), `fig2_interp_zoom` (yakın görünüm ve fark haritaları), `fig3_accuracy` (sentetik ve gerçek sonuçlar). Altyazılar şekillerin içindedir.
