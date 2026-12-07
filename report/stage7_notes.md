# Aşama 7 · Düzleştirilmiş görüntüyü kaydet ve şablonla hizasını kontrol et (görev #23)

Rapordaki *Methodology* ve *Experiments* bölümlerinin taslağı (Sama'nın kısmı).
Kod: `src/alignment.py`. Testler: `tests/test_alignment.py` (14). Deneyler/şekiller: `src/experiments_stage7.py`. Tablolar: `outputs/stage7_results.md`. Kaydedilen düz görüntüler: `outputs/flat/<foto>_flat.png` (850×1100, 8 bit).
Kısıt: hazır fonksiyon yok (`cv2.matchTemplate` vb. kullanılmadı); NumPy ile elle yazıldı, PIL yalnızca PNG yazma/okuma için.

## 1. Amaç
Task listesindeki tanım: "Düzleştirilmiş (top-down) görüntüyü kaydet ve şablonla hizasını kontrol et". İki iş:
1. `warp_perspective` çıktısını diske yazmak (sonraki aşamalar ve rapor için).
2. Düz görüntüdeki baloncukların şablondaki (`config.bubble_center`) yerinde olup olmadığını **sayısal** ölçmek. Aşama 4'te kayma/hata ilişkisi bulunmuştu: köşe hatası ~1–1.5 katı baloncuk kayması yapar; yarıçap 12 px olduğu için birkaç pikselin üstü sonraki aşamaların (doluluk ölçümü) hatalı sonuç vermesine yol açar. Bu kontrol, o hatayı pipeline içinde görünür kılar.

## 2. Yöntem
Her baloncuk için şablondaki halka (`template_blank.png`, dolu işaret yok) ±14 px kaydırılarak düz görüntüyle karşılaştırılır; ölçüt **normalleştirilmiş çapraz korelasyon (NCC)**:

`NCC = Σ M·(F−F̄)·(R−R̄) / sqrt( Σ M·(F−F̄)² · Σ M·(R−R̄)² )`

- M: halka maskesi (yarıçap 8–17 px). İç kısım dışarıda bırakılır; çünkü dolu işaret, rakam ve gürültü içeride. Dolu baloncuklarda güven yine de düşer (≈0.5–0.6), konum bozulmaz (testle doğrulandı).
- NCC parlaklık ve kontrast değişimine bağışıktır (gölge, düşük ışık). Testle doğrulandı: 0.6 kazanç + 30 parlaklık kaymasında konum aynı.
- En iyi kaymanın etrafına 3 noktalı parabol uydurulur → alt piksel konum. Tepe arama penceresinin kenarındaysa "kenar" işaretlenir ve güvenilmez sayılır.
- Çıktı: 100 baloncuk için (dx, dy) = gerçek konum − beklenen konum, güven (NCC).

**Rapor** (`alignment_report`): geçerli baloncuk = NCC ≥ 0.35 ve kenarda değil. Ortalama kayma büyüklüğü, ≤3 px ve ≤6 px (yarıçapın yarısı) oranı, medyan global kayma, ve kaymanın **afin** fonksiyonla ([x y 1]·a) uydurulduktan sonra kalan ortalaması (normal denklemler + elle Gauss eliminasyonu). `aligned` = ortalama ≤ 3 px ve ≥%90 baloncuk ≤ 6 px ve geçerli oran ≥ %50. Bu eşikler benim seçimim (yarıçap 12; doluluk ölçüm diski ≈ 0.6R; Aşama 4'te "köşe 2–3 px içinde"), parametre olarak değiştirilebilir.

## 3. Doğrulama (14 test, `python -m tests.test_alignment`)
- Aynı görüntü → kayma 0; dolu şablon, boş şablonla karşılaştırıldığında da 0.
- Tam sayı (±13 px) ve alt piksel (0.4, −1.3, 2.6…) kaymalar geri bulunuyor (<0.2 px). Arama aralığını aşan (20 px) kayma "hizasız" ve güvenilmez işaretleniyor. Boş kâğıtta güven düşük.
- Uçtan uca: bilinen homografiyle sentetik foto → köşelere 3–4 px hata → düzleştir → ölçülen kayma, geometriden **hesaplanan gerçek** kaymayla karşılaştırıldı (ortalama fark < 0.6 px; deneylerde ≈ 0.04 px).
- Mutasyon kontrolü: parabola işareti ve beklenen merkez ofseti bozulunca testler kırıldı.

## 4. Deneyler (`outputs/stage7_results.md`)
**A) Ölçüm aracının doğruluğu (sentetik).** Kusursuz şablondan 3 eğiklik × köşe hatası σ ∈ {0, 1, 2, 3, 5, 8} px, her σ için 4 deneme. Ölçülen ortalama kayma gerçek olanla örtüşüyor; baloncuk başına ölçüm hatası ≈ 0.03–0.06 px. Kayma ±14 px aralığını aşınca (σ=8'de 2/12 deneme) bazı baloncuklar ölçülemiyor; bu durum "geçerli baloncuk oranı" ve `aligned=False` ile görünür olur.
Köşe hatası → kayma: σ=1 px köşe hatası ortalama **1.55 px**, σ=3 px → **4.2 px** baloncuk kayması yaptı (Aşama 4'teki 1.1–1.4σ bulgusuyla aynı mertebe). 'Hizalı' oranı σ=1'de %92, σ=2'de %67, σ=3'te %42.

**B) 14 gerçek fotoğraf** (kaba demo köşeleri; Roujina'nın #14–#16'sı yerine geçmez; 3 orijinal 3024×4032 + 11 küçük). Düz görüntü kaydedildi, kayıt dosyasından okunup ölçüldü.
- Ortalama kayma **5.2 px** (2.9–7.1); yalnızca **1/14** fotoğraf `aligned` (sheetD_flat). ≤6 px oranı %13–%100.
- Kayma sistematik: tüm fotoğraflarda ortalama merkez kayması ≈ (−4.1, −2.4) px ve afin terimleri hep aynı işaretli (≈ −0.003 px/px). Afin düzeltme sonrası kalan ortalama **0.9 px**: yani hata sayfa genelinde tutarlı bir kayma/ölçek hatası, baloncuğa özgü bozulma değil.
- Sebep bu veriyle kesinleşmedi. İki aday: (i) kaba demo köşeleri (kenar haritasının uç noktaları) kâğıdın gerçek köşelerinden sistematik olarak dışarıda kalıyor olabilir; (ii) baskı ölçeği/kenar boşluğu %100 / 15 mm varsayımından farklı olabilir. Ayırmak için Roujina'nın köşeleri ve baskının gerçek ölçüsü gerekir.
- Süre: ≈ 0.8 sn/foto (100 baloncuk × 29×29 kayma).

## 5. Sonuç ve çıkarım
- Düz görüntüler kaydedildi ve hizalama ölçümü hazır; pipeline'a bir **kalite kapısı** olarak eklenebilir (ör. `aligned=False` ise uyarı ver).
- Mevcut kaba köşelerle hizalama yetersiz (1/14). Kayma büyük ölçüde afin olduğundan, ölçülen kaymaya bakıp H'yi düzeltmek (şablon tabanlı iyileştirme) hem Roujina'nın köşe hatasını hem baskı ölçeği farkını telafi edebilir. Bu #23'ün kapsamı dışında; ayrı bir karar olarak sunuldu.

## 6. Sınırlamalar
- Şablon halkası sentetik (PIL ile çizilmiş); gerçek baskıda halka kalınlığı/yazıcı farkı NCC'yi biraz değiştirebilir (ölçüm yine de 14 gerçek fotoğrafta tutarlı sonuç veriyor).
- Arama yarıçapı ±14 px; daha büyük kayma güvenilir ölçülemez (bilinçli olarak işaretlenir).
- Eşikler (3/6 px, NCC 0.35) deneyseldir; dolu baloncuklarda güven düşer.
- Gerçek fotoğraflarda gerçek doğru konum bilinmez: ölçüm şablona göre göreli kaymadır, sentetik doğrulama aracın kendisini sınar.

## 7. Şekiller
`outputs/stage7_fig1_offset_fields.png` (14 fotoğraf: kayma okları), `fig2_validation` (ölçüm aracı doğrulaması), `fig3_zoom_overlay` (en iyi/ortanca/en kötü: şablon daireleri düz görüntünün üstünde). Altyazılar şekillerin içindedir.
