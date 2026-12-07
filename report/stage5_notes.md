# Aşama 5 · Warping: ters eşleme (görev #21)

Rapordaki *Methodology* ve *Experiments* bölümlerinin taslağı (Sama'nın kısmı).
Kod: `src/warp.py` (+ `a4_paper_corners_in_sheet` in `src/homography.py`). Testler: `tests/test_warp.py`. Deneyler/şekiller: `src/experiments_stage5.py`. Tablolar: `outputs/stage5_results.md`.
Bu görevde yalnızca KOORDİNAT haritası üretilir; piksel okuma ve bilinear interpolasyon #22'dir.
Kısıt: hazır fonksiyon yok (`cv2.warpPerspective` vb. kullanılmadı); NumPy dizi işlemleri ve Aşama 4'te elle yazılan homografi kodu kullanıldı.

## 1. Amaç
Düz sayfanın (850×1100) her pikseli için "fotoğrafta nereden alınmalı?" sorusunu cevaplamak.

## 2. Yöntem
Her çıktı pikseli (x, y) için homojen koordinatla `[u, v, w]ᵀ = H⁻¹ · [x, y, 1]ᵀ`, kaynak koordinat `(u/w, v/w)`.
H: fotoğraf → şablon yönünde (`dst ~ H src`), `invert_homography` ile tersi alınır. Hesap tüm sayfa için vektörel yapılır (döngü yok); 850×1100 için ≈ 15–18 ms.
- Geçersiz pikseller NaN olur: `|w| ≈ 0` ya da `w` işareti sayfa merkezindekinden farklı (nokta kameranın "arkasında"). Normal köşelerde hiç NaN çıkmaz.
- `in_bounds`: koordinat fotoğrafın içinde mi? `local_scale`: yerel ölçek (kaynak piksel / çıktı piksel), Jacobian determinantının karekökü (sonlu farklarla).

### Neden ters eşleme (alternatif: ileri eşleme)
İleri eşlemede her fotoğraf pikseli H ile çıktıya atılır. Büyütmede çıktıda hiç atanmayan **delikler**, küçültmede aynı piksele **çoklu isabet** olur. Ters eşlemede her çıktı pikseli tam bir kez ele alınır.
Deney (Tablo 1, `outputs/stage5_results.md`):
- 960×1280 fotoğrafta (yerel ölçek 0.4–0.9, yani büyütme) ileri eşleme çıktının **%56–66'sını boş** bırakıyor; ters eşlemede 0%. Gerçek bir fotoğrafta (Şekil 3) %91'e çıktı.
- 3024×4032 orijinalde (ölçek 1.2–2.8, küçültme) delik yok ama piksellerin %85–100'ü birden çok kaynak piksel alıyor: ileri eşleme son yazanı tutar, ortalama almaz.

## 3. Önemli tasarım bulgusu: hedef, A4 kâğıdın şablon koordinatındaki yeridir
`make_template.a4_pdf` şablonu A4'e 15 mm kenar boşluğuyla basar. Şablonun siyah çerçevesi kâğıdın kenarı DEĞİL; kâğıt şablondan büyüktür.
Fotoğraftaki *kâğıt* köşelerini 850×1100 dikdörtgenin köşelerine göndermek baloncuk ızgarasını kaydırırdı.
Doğrusu: kâğıt köşeleri → `a4_paper_corners_in_sheet()` = (−70.7, −70.7), (920.7, −70.7), (920.7, 1330.7), (−70.7, 1330.7) (şablon pikseli; negatif değerler normal). Çıktı yine şablon bölgesi [0,850)×[0,1100) olarak örneklenir.
Bu hedefle (Şekil 1) 100 baloncuk merkezi gerçek fotoğrafta baloncukların üstüne düşüyor.
Bağımlılık: şablon `answer_sheet.pdf` ile %100 ölçekte, 15 mm kenar boşluğuyla basılmalı. Alternatif: kâğıt yerine basılı siyah çerçevenin köşelerini bulmak (baskı ölçeğinden bağımsız, ama çift kenar çizgisi yüzünden bulması daha zor). Karar Roujina ile verilecek (`find_paper_corners` ne döndürecek?).

## 4. Doğrulama (15 test geçti, `python -m tests.test_warp`)
- Elle hesap: kimlik, öteleme, 2 kat ölçek, 90° dönme.
- Çıktının 4 köşe pikseli fotoğraftaki 4 köşeye gidiyor (hata < 1e-8 px); tüm sayfada H ile ileri götürünce çıktı koordinatı geri geliyor (ileri-geri hata ≈ 1e-12 px); bağımsız `np.linalg.inv` ile 7 noktada aynı.
- Homografi özellikleri: çıktıdaki düz satırlar kaynakta da düz; eğik çekimde aralıklar eşit değil, tam dikdörtgende eşit.
- Sınır ve hata durumları: fotoğraf dışına taşan köşeler `in_bounds=False`; `w` işareti değişen bölge NaN; program çökmüyor.
- Testlerin işe yaradığı kontrol edildi: `H⁻¹` yerine `H` kullanılınca testler kırıldı.

## 5. Gerçek fotoğraf kontrolü (14 fotoğraf, en uzun kenar ≤ 640 px)
Köşeler için kaba bir demo yöntemi kullanıldı: Aşama 2 kenar haritasının uç noktaları (Roujina'nın #14–#16'sının yerine GEÇMEZ). "İsabet" ölçütü: tahmin edilen merkezin çevresindeki halka, dışındaki kâğıttan koyu mu?
- Kaba köşelerle ortalama isabet %71 (en düşükleri eğik çekimler: sheetC_top_tilt ve sheetE_left_tilt %32, sheetA_right_tilt ve sheetB_left_tilt %53; en yükseği %100).
- Köşeler rastgele yerel aramayla en çok 5.2 px (640 ölçeğinde) oynatılınca **14 fotoğrafın hepsinde %100**. Yani ters eşleme ve A4→şablon hedefi tutarlı; düşük isabet kaba köşelerden geliyor. Bu, Aşama 4'te bulunan "köşeler 2–3 px içinde olmalı" hedefiyle uyumlu.
- Dikkat: bu arama isabetin kendisini iyileştirdiği için bir doğruluk ölçümü değil, geometrinin tutarlılık testidir. Gerçek köşe doğruluğu Roujina'nın köşeleriyle ölçülecek.

## 6. Yerel ölçek ve #22 için çıkarım
- 960×1280'de yerel ölçek < 1 (büyütme): bilinear interpolasyon yeterli.
- 3024×4032 orijinalde ölçek 1.2–2.8 (küçültme): tek başına bilinear örtüşme (aliasing) yapar. #22'de ya fotoğraf önce Aşama 1'deki `shrink` (blok ortalama) ile ~1000 px'e indirilecek ya da küçültmede ön süzgeç uygulanacak. Önerilen: warp'tan önce fotoğrafı ölçek ≈ 1'e yakın olacak şekilde küçültmek.

## 7. Sınırlamalar
- Kâğıdın düz ve lens bozulmasının olmadığı varsayılır.
- Halka isabeti kaba bir ölçüt (16 nokta, en yakın komşu okuma, 640 px ölçeği).
- Bu aşamada çıktı görüntüsü (piksel değerleri) üretilmiyor; #22 ile tamamlanacak.

## 8. Şekiller
`outputs/stage5_fig1_overlay.png` (gerçek fotoğrafta kontrol), `fig2_maps` (koordinat haritaları ve yerel ölçek), `fig3_forward_vs_inverse` (ileri eşlemede delikler). Altyazılar şekillerin içindedir.
