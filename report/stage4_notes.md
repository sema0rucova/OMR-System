# Aşama 4 · Homografi (görevler #18, #19, #20)

Bu not rapordaki *Methodology* ve *Experiments* bölümlerinin taslağıdır (Sama'nın kısmı).
Kod: `src/homography.py`. Testler: `tests/test_homography.py`. Deneyler/şekiller: `src/experiments_stage4.py`. Tablolar: `outputs/stage4_results.md`.

Kısıt: hazır fonksiyon yok. `cv2.getPerspectiveTransform`, `np.linalg.solve/inv/svd` kodda KULLANILMADI; 8×8 sistemi kendi Gauss eliminasyonumuzla çözüyoruz.
`numpy.linalg` yalnızca testlerde ve koşul sayısı raporlamada bağımsız kontrol için kullanıldı.
Bu aşama Roujina'nın köşe bulma işinden (#14–#16) bağımsız geliştirildi; 4 köşe elle ya da sentetik verildi.

## 1. Amaç

Fotoğrafta eğik duran kâğıdı düz bir dikdörtgene çevirmek. Düz kâğıtta baloncuklar her zaman aynı yerdedir (`config.bubble_center`), böylece "hangi baloncuk nerede" sorusu çözülür.
Bunun için dört köşe çiftinden perspektif dönüşümünü (homografi) veren 3×3 bir matris H hesaplanır.

## 2. Yöntem

### #18 Hedef dikdörtgen
> **Düzeltme (Aşama 5'te bulundu):** 850×1100 dikdörtgen, A4 kâğıdın değil *şablonun* (basılı siyah çerçevenin) boyutudur. Şablon A4'e kenar boşluğuyla basıldığı için fotoğraftaki KÂĞIT köşeleri `target_corners()`'a değil `a4_paper_corners_in_sheet()`'e (şablon koordinatında (−70.7,−70.7) … (920.7,1330.7)) gönderilmelidir. Ayrıntı: `report/stage5_notes.md` §3.

`config.WARP_W × WARP_H = 850 × 1100` piksel (A4 oranı 1 : 1.294). Hedef köşeler TL, TR, BR, BL = (0,0), (849,0), (849,1099), (0,1099).
Piksel merkezleri tam sayı koordinatta olduğu için son piksel `w−1`, `h−1`'dir; çıktı tam 850×1100 piksel olur ve kâğıdın kenarları görüntü kenarına oturur.

### #19 DLT: 4 nokta → 8×8 doğrusal sistem
Homografi: `x' = (h11 x + h12 y + h13) / (h31 x + h32 y + 1)`, `y' = (h21 x + h22 y + h23) / (h31 x + h32 y + 1)` (h33 = 1 seçilir, çünkü H bir ölçek farkına kadar tanımlı: 8 bilinmeyen).
Paydayı çarpınca denklemler doğrusal olur:

    h11 x + h12 y + h13 − h31 x x' − h32 y x' = x'
    h21 x + h22 y + h23 − h31 x y' − h32 y y' = y'

Her köşe çifti 2 denklem verir; 4 çift = 8 denklem, 8 bilinmeyen (`build_dlt_system`). Sistemin satır yapısı testte elle kurulan denklemle karşılaştırıldı.

### #20 Çözüm ve doğrulama
- `solve_linear`: Gauss eliminasyonu + **kısmi pivotlama** (her adımda sütunda en büyük mutlak değerli satır pivot olur; küçük sayıya bölme yuvarlama hatasını büyütmesin diye). Tekil sistemde `ValueError`.
- `compute_homography`: varsayılan olarak **Hartley normalizasyonu** (noktaları merkeze taşı, ortalama uzaklığı √2 yap) uygular, sistemi çözer, H'yi geri dönüştürür.
- Doğrulama: `reprojection_error` = |H(köşe) − hedef|. `invert_homography`: 3×3 tersi (adjugate/determinant). Gidiş-dönüş kontrolü: sayfa içinden rastgele noktalar H ve H⁻¹ ile gidip gelir.

H yönü: `dst ~ H · src`. Warp (#21) için düz → foto yönü gerekir: `compute_homography(target_corners(), corners)`.

## 3. Doğrulama (testler)

18 test geçti (`python -m tests.test_homography`). Testlerin gerçekten işe yaradığı kontrol edildi: DLT'de bir işareti bozunca testler hata verdi.
- Çözücü, `np.linalg.solve` ile 60 rastgele sistemde aynı; pivotlama gerektiren iki özel durum; tekil sistemde hata; girdiyi bozmuyor.
- Elle hesaplanan durumlar: kimlik, öteleme (+5,−3), 2 kat büyütme.
- 200 rastgele eğik dörtgende bilinen H geri bulundu (köşe hatası < 1e-8 px; sayfa içi noktalarda gidiş-dönüş < 1e-7 px); aynı sistem `np.linalg.solve` ile çözülünce aynı H.
- Homografinin özellikleri: doğrusal noktalar doğrusal kalır, paralel çizgiler eğik çekimde paralel kalmaz.
- Hata durumları: dejenere köşeler (3 nokta aynı doğru üzerinde, hepsi aynı nokta) ve yanlış şekil reddedilir; çapraz/içbükey köşe sırası `is_convex_quad` ile yakalanır.
- **Önemli bulgu:** köşe sırası 1 kaydırılırsa H yine "kusursuz" çıkar (yeniden izdüşüm hatası 0) ama sayfa 90° dönmüş olur. Yani bu hata reprojection ile görünmez; köşe sırası (TL, TR, BR, BL) ayrıca garanti edilmeli.

## 4. Deneyler

Üç eğiklik düzeyi tanımlandı (960×1280 fotoğrafta; gerçek test fotoğraflarına benzer): düz (hafif dönük), orta eğik, güçlü eğik. Tüm deneyler `python -m src.experiments_stage4` ile 4 sn'de tekrarlanır.

**Tablo 1 · Sayısal doğruluk ve normalizasyon.** 300 rastgele dörtgen, iki fotoğraf ölçeği (960×1280 ve 3024×4032):
köşe hatası her durumda ~1e-12 piksel. Normalizasyon *doğruluğu* değiştirmedi (4 noktada çözüm zaten tam), ama sistemin koşul sayısını 4e6–1.3e7'den **3.4**'e indirdi.
Yani normalizasyon bu işte zorunlu değil, ucuz bir sigorta (süre ≈ 0.25 ms); fotoğraf ölçeği büyük/köşeler garip olursa güvenli taraftayız.

**Tablo 2 · Köşe hatası → baloncuk kayması** (en önemli sonuç, Roujina'nın köşe bulma doğruluğu için hedef verir).
Köşenin her koordinatına σ piksel hata eklenip baloncuk merkezlerinin düz sayfadaki kayması ölçüldü (baloncuk yarıçapı 12 px):

| köşe hatası σ | ortalama kayma | baloncuk yarıçapını aşan |
|---|---|---|
| 1 px | 1.1–1.4 px | %0 |
| 2 px | 2.3–2.7 px | %0 |
| 3 px | 3.4–4.1 px | %0–0.5 |
| 5 px | 5.7–6.8 px | %4–11 |

Kayma hata ile doğrusal artar, eğiklik etkisi küçüktür. Pratik hedef: köşeler **~2–3 px** içinde bulunursa baloncuklar güvenle okunur (fotoğraf 960×1280 ölçeğinde). Büyük fotoğrafta (4032 px) köşeler küçük ölçekte bulunup büyütülürse hata o oranda büyür.

**Tablo 3 · Alternatif: afin dönüşüm.** Aynı kusursuz köşelerle: 3 köşeye uydurulan afin ve 4 köşeye en küçük karelerle uydurulan afin ile homografi karşılaştırıldı.
Orta eğikte afin ortalama 64–83 px, güçlü eğikte 171–214 px sapıyor (baloncuk yarıçapı 12 px); homografide hata ~1e-13 px. Yalnızca neredeyse paralel çekimde (düz) afin kabul edilebilir (≈2 px).
Sonuç: gerçek çekimlerde (eğik, el ile) 4 köşe + homografi gerekli. (Şekil 3)

## 5. Şekiller
`outputs/stage4_fig1_concept.png` (fikir), `fig2_noise` (köşe hatası etkisi), `fig3_affine_vs_homography` (alternatif). Altyazılar şekillerin içindedir.

## 6. Sınırlamalar (raporun *Discussion* bölümü için)
- 4 nokta tam çözüm verir; fazlalık (redundancy) yoktur. Bir köşe yanlış bulunursa H yanlış olur ve bunu H'den anlamak zordur. Köşe bulmadan sonra mantık kontrolü önerilir: dışbükeylik (`is_convex_quad`), dörtgen alanı ve en/boy oranının A4'e yakınlığı.
- Köşe sırası kaydırma hatası reprojection ile yakalanmaz (bkz. §3).
- Kâğıdın düzlemsel olduğu ve lens bozulmasının (distorsiyon) olmadığı varsayılır; buruşuk kâğıt ve geniş açı bozulması modellenmedi.
- Deneyler sentetik dörtgenlerle; gerçek fotoğraflarda köşe konumu gerçeği (ground truth) yok. Gerçek fotoğraf testi Roujina'nın köşeleri veya elle seçilmiş köşeler hazır olunca warp (#21–#22) ile birlikte yapılacak.
