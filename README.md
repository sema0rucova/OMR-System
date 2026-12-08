# ID8 - Automated OMR System

Python + NumPy; hazır görüntü işleme kütüphanesi (cv2, skimage, scipy.ndimage) YOK.
PIL sadece dosya okuma/yazma ve şablon çizimi için.

Yapı: src/ (kod), data/ (şablon, fotoğraflar), outputs/ (ara çıktılar), report/ (rapor)
Arayüz sözleşmesi: INTERFACE.md

## Çalıştırma
    python -m tests.test_preprocess     # ön işleme testleri
    python -m src.demo_preprocess       # outputs/preprocess_demo.png üretir
    python -m tests.test_edges          # kenar tespiti testleri
    python -m tests.test_morphology     # morfoloji testleri
    python -m src.experiments_stage2    # Aşama 2 deneyleri -> outputs/stage2_*.csv (~40 sn)
    python -m src.figures_stage2        # Aşama 2 şekilleri + outputs/stage2_results.md
    python -m tests.test_homography     # homografi testleri
    python -m tests.test_warp           # ters eşleme + bilinear testleri
    python -m tests.test_alignment      # hizalama kontrolü testleri
    python -m tests.test_binarize       # ikilileştirme testleri
    python -m tests.test_bubbles        # baloncuk ROI / doluluk / karar testleri
    python -m tests.test_grade          # okuma + notlandırma testleri
    python -m src.experiments_stage5    # Aşama 5 deneyleri + şekiller + outputs/stage5_results.md (~15 sn)
    python -m src.experiments_stage6    # Aşama 6 deneyleri + şekiller + outputs/stage6_results.md (~40 sn)
    python -m src.experiments_stage8    # #24–#28: ikilileştirme, doluluk, karar, notlandırma (~10 sn; önce experiments_stage7)
    python -m src.grade outputs/flat/sheetD_flat_flat.png   # tek düz sayfayı oku ve notlandır
    python -m src.experiments_stage7    # #23: düz görüntüleri outputs/flat/'a kaydet + hizalama (~80 sn)
    python -m src.experiments_stage4    # Aşama 4 deneyleri + şekiller + outputs/stage4_results.md (~4 sn)

## Durum
- [x] Aşama 0: kurulum, şablon, arayüz, test veri seti
- [x] Aşama 1: ön işleme (grayscale, convolution, Gaussian blur) -> src/preprocess.py
- [x] Aşama 2: kenar tespiti (Sobel, büyüklük/yön, eşikleme, NMS) -> src/edges.py; morfoloji -> src/morphology.py
      (açıklama ve sonuçlar: report/stage2_notes.md, outputs/stage2_results.md)
- [x] Aşama 4 (kısmen): hedef dikdörtgen, DLT 8x8 sistemi, homografi -> src/homography.py (#18–#20); not: report/stage4_notes.md
- [x] Aşama 5: ters eşleme (#21) ve bilinear interpolasyon (#22) -> src/warp.py; notlar: report/stage5_notes.md, report/stage6_notes.md
- [x] Aşama 5 (#23): düz görüntüyü kaydet + şablonla hizayı ölç -> src/alignment.py; not: report/stage7_notes.md; düz görüntüler outputs/flat/
- [x] Aşama 6 (#24–#28): ikilileştirme (src/binarize.py), baloncuk ROI/doluluk/karar (src/bubbles.py), notlandırma (src/grade.py); not: report/stage8_notes.md
