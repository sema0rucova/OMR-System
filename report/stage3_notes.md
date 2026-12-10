# Aşama 3 · Kâğıt köşelerini bulma ve ince hizalama (görevler #14–#17)

Rapordaki *Methodology*, *Experiments* ve *Challenging cases* bölümlerinin taslağı. (#14–#17 görev listesinde Roujina'ya atanmıştı; kodu bu depoda Sama'nın isteğiyle yazıldı. Takım kodun tamamını açıklayabilmelidir; aşağıda her adımın "neden"i verildi.)
Kod: `src/contours.py` (#14–#15), `src/paper.py` (#15–#16), `src/register.py` (ince hizalama). Testler: `tests/test_contours.py` (16), `tests/test_paper.py` (12), `tests/test_register.py` (7). Deney/şekil: `src/experiments_stage3.py` → `outputs/stage3_*`.
Kısıt: hazır fonksiyon yok (`cv2.findContours/convexHull/approxPolyDP/minAreaRect`, `scipy.ndimage.label` kullanılmadı). scipy yalnızca testlerde bağımsız doğrulama için (`ndimage.label`, `spatial.ConvexHull`).

## 1. Yol haritası (#14 → #16)
Aşama 2'nin kenar haritasından kâğıdın 4 köşesine:
1. **Bağlantılı bileşenler** (`label_components`, 8 komşuluk, yığıtla BFS; yalnızca ön plan pikselleri gezilir). 8 komşuluk şart: 1 piksel kalınlıkta çapraz giden kenar 4 komşulukta parçalara bölünür (testte 2 vs 4 parça).
2. **En büyük parçalar** (`largest_components`, ilk 3): kâğıdın dış çerçevesi birbirine değen tek parçadır; içindeki yazılar, baloncuklar ve kalın iç çerçeve ayrı küçük parçalardır.
3. **Dışbükey zarf** (`convex_hull`, Andrew monoton zinciri, O(N log N)). Test: scipy `ConvexHull` ile köşe kümesi ve alan aynı (20 rastgele küme), doğrusal/yinelenen noktalar elenir.
4. **En büyük alanlı dörtgen** (`best_quadrilateral`): zarf köşelerinden alanı en büyük 4'lü. Köşegen sabitlenir, iki yandaki en uzak köşeler bağımsız seçilir (dörtgen alanı = iki üçgenin toplamı); O(M³), M = zarf köşe sayısı (bizde 12–28). Test: M ≤ 30 rastgele zarfta kaba kuvvet (tüm 4'lü kombinasyonlar) ile aynı alan.
5. **Geçerlilik kontrolü** (`_quad_checks`): görüntünün %10–99,5'i arasında alan, dışbükey, en uzun/en kısa kenar < 6. Geçmeyen aday atılır; hiçbiri geçmezse `PaperNotFound` (nedenleriyle birlikte). Sessizce yanlış köşe döndürmez.
6. **Köşe inceltme** (`refine_corners`): zarf dörtgeninin her kenarı için, kenarın ortasındaki %80'lik kısımda ve ±%2·köşegen bandındaki kenar pikselleri toplanır, **toplam en küçük kareler (TLS) doğrusu** uydurulur (`fit_line`; kapalı biçim açı = ½·atan2(2sxy, sxx−syy), düşey doğrularda da çalışır), 1,5 px'ten uzak aykırılar atılıp 4 tur yeniden uydurulur; komşu doğruların kesişimi köşe olur. Neden: zarfın en dış noktası gürültü/yuvarlak köşe yüzünden dışa kayar; kenarın ortasındaki yüzlerce pikselin doğrusu kararlıdır. Kayma > %5·köşegen ise inceltme reddedilir (zarf dörtgeni kullanılır).
7. **Sıralama** (`order_corners`): ekranda saat yönü (işaretli alan) + başlangıç = x+y en küçük köşe → TL, TR, BR, BL. Köşeler orijinal çözünürlüğe `k·c + (k−1)/2` ile taşınır (blok ortalamasının merkezi). Sınırlama: kâğıdın hangi ucunun "üst" olduğu yalnızca köşelerden anlaşılamaz; yan/ters tutulmuş sayfa için `main` şablonla 4 dönüşü dener (bkz. Aşama 9).
Çalışma çözünürlüğü: en uzun kenar ≤ 640 px (blok ortalaması); 4032×3024 fotoğrafta köşe bulma ≈ 0,1 s.

## 2. Sentetik doğrulama (tests/synth.py: şablon bilinen köşelerle koyu zemine yerleştirilir)
- Eğik kâğıt, σ=1 gürültü: dört köşe hatası ≤ 0,1 px; 4 farklı poz (düz, döndürülmüş, güçlü perspektif): < 0,8 px. 3× büyütülmüş 2400×1920 görüntüde (k=4) < 0,2 px (blok merkezi düzeltmesi testle korunuyor: düzeltme çıkarılınca test kırılıyor).
- σ=6 gürültüde zarf dörtgeni ortalama 2,2 px, çizgi uydurma 0,1–0,2 px hata.
- **Bilinen sınırlama:** tam eksen hizalı keskin kenar piksel sınırına oturduğunda NMS tepe konumu yarım (küçültülmüş) piksel kayar (testte 1,6 px'e kadar, `i==1` pozu). Gerçek fotoğrafta kenar hiç bu kadar hizalı olmaz ve ince hizalama zaten düzeltir.
- Hata durumları: düz gri/siyah/beyaz görüntü → `PaperNotFound`; çok küçük kâğıt → `PaperNotFound`; renkli girdi → `ValueError`.
Mutasyon denemeleri (kodu bilerek bozup testlerin kırıldığına bakıldı): kesişim eşleştirmesi (`lines[i-1], lines[i]`), blok merkezi düzeltmesi, en büyük alan seçimi, max alan oranı, içbükey dörtgen kontrolü, kenar-doğru oran kontrolü → hepsi yakalandı. Yakalanmayan: kenar uçlarını (t<0,1) dışlama — bu kodla aynı korumayı aykırı değer atma da sağlıyor (eşdeğer mutant).

## 3. Gerçek fotoğraflar (14) — ve beklenmedik bulgu
`outputs/stage3_results.md` Tablo 1 (köşe yöntemi → #23 hizalama ölçümü):

| Köşe yöntemi | ort. kayma | hizalı | okuma | tam puan |
|---|---|---|---|---|
| kaba uç nokta (Aşama 5 demo) | 5,21 px | 1/14 | %99,6 | 13/14 |
| zarf dörtgeni | 7,43 px | 0/14 | %99,6 | 13/14 |
| zarf + çizgi uydurma | 6,90 px | 0/14 | %99,6 | 13/14 |
| **+ ince hizalama (nihai)** | **0,57 px** | **14/14** | **%100** | **14/14** |

**Yorum (önemli):** gelişmiş köşe bulucu ham hizalamayı *iyileştirmedi*, hatta kaba yöntemden "kötü" göründü. Sebep köşe hatası değil **baskı geometrisi**: şablon A4'e nominal ölçek ve 15 mm kenar boşluğuyla basılıyor varsayılıyor, gerçekte yazıcı sayfayı kaydırıp ölçekliyor. Kaymayı afin modelle açıklayınca (her fotoğraf için) afin kalan hata yalnızca ≈ 0,55 px; yani kayma sayfa genelinde düzgün/doğrusal. 14 fotoğrafta ortalama: yatay ölçek ≈ −%0,9, dikey kayma ≈ −5 px (fotoğraf başına −1…−10). Kaba yöntemin uç noktaları kâğıdın köşelerinden dışa kayma eğiliminde olduğundan (nedeni ayrıca doğrulanmadı) bu hatanın bir kısmını tesadüfen dengelemiş olabilir.
Kanıt olarak: ölçülen kaymayı açıklayan "gerçek kâğıt köşesi"nin fotoğraflar arası standart sapması (baskı geometrisi sabit olduğundan küçük olması köşelerin tutarlı olduğunu gösterir): kaba 2,71 px, zarf 2,78 px, **çizgi uydurma 2,07 px**. Fark küçük ama çizgi uydurma tutarlılık açısından en iyi; kesin kanıt değil (gerçek köşe etiketimiz yok).

**Çözüm:** `register.refine_registration`: düzleştir → 100 baloncuk halkasını şablonla eşleştir (#23) → kaymaya afin model d(p)=Mp+a uydur → *hedef köşeleri* düzelt T' = (I+M)⁻¹(T−a) → yeniden düzleştir. Köşeler fotoğrafta sabit kaldığından yine tek homografi (perspektif doğru kalır). Bir tur yeterli (ikinci tur ölçümü değişmedi: 0,53 → 0,53). Güvenlik kapıları: eşleşen baloncuk < %50 ise düzeltme uygulanmaz (rastgele gürültüde ve ilgisiz görüntüde testle doğrulandı). Her fotoğraf ≈ 2 s (iki düzleştirme + iki hizalama ölçümü).
**Dürüstlük notu:** ince hizalama sonrası "hizalı 14/14" ölçümü, düzeltmenin kullandığı aynı ölçümdür (kendi kendini doğrulama). Bağımsız ölçüt **cevap okuma doğruluğu**dur: %99,6 → %100 (280/280), önceki tek hata (yarım dolu sheetE_left_tilt q7) da düzeldi. Ancak aynı 14 fotoğrafta ayarlandığı için bu da iyimser olabilir; bağımsız test seti yok.
Sentetik doğrulama: baskı %0,9 küçük ve (+3,−6) px kaymış sayfada ham kayma > 4 px → ince hizalama sonrası < 1 px.

## 4. Şekiller (`outputs/`)
- `stage3_fig1_pipeline.png`: 8 panelde bir fotoğrafın tüm hattı (gri → kenar → bileşenler → zarf+dörtgen → doğrular → köşeler → düz sayfa → şablonla kayma).
- `stage3_fig2_corners_all.png`: 14 fotoğrafta bulunan kenarlar (kaba vs çizgi uydurma).
- `stage3_fig3_alignment.png`: 4 yöntemin hizalaması ve sistematik kayma dağılımı.

## 5. Raporda söylenmesi gerekenler
- Alternatifler karşılaştırıldı: uç nokta / zarf dörtgeni / çizgi uydurma / + ince hizalama (Tablo 1).
- Zor durum: baskı geometrisi (ölçek %0,9, kayma 5 px) köşe bulmadan bağımsız bir hata kaynağıdır; ham homografiyle okuma doğruluğu yine yüksekti (%99,6) ama bu yalnızca baloncuk ölçüm diskinin (0,6R) kaymaya toleransı sayesindeydi.
- Sınırlamalar: üst/alt ayrımı köşelerden anlaşılmaz; kâğıt dışbükey zarfı görüntü kenarına taşarsa (kırpılmış fotoğraf) kenar haritasında kapalı çerçeve olmaz → `PaperNotFound`; kâğıtla zemin parlaklığı benzerse kenar zayıflar.
