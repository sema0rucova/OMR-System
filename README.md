# ID8 - Automated OMR System

Python + NumPy; hazır görüntü işleme kütüphanesi (cv2, skimage, scipy.ndimage) YOK.
PIL sadece dosya okuma/yazma ve şablon çizimi için.

Yapı: src/ (kod), data/ (şablon, fotoğraflar), outputs/ (ara çıktılar), report/ (rapor)
Arayüz sözleşmesi: INTERFACE.md

## Çalıştırma
    python -m tests.test_preprocess     # ön işleme testleri
    python -m src.demo_preprocess       # outputs/preprocess_demo.png üretir

## Durum
- [x] Aşama 0: kurulum, şablon, arayüz, test veri seti
- [x] Aşama 1: ön işleme (grayscale, convolution, Gaussian blur) -> src/preprocess.py
