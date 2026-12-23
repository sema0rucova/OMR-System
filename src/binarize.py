"""İkilileştirme (binarization). Hepsini elle yazdık, cv2.threshold ya da skimage eşikleri yok.

Üç yöntem var, deneyde karşılaştırdık (outputs/stage8_results.md):
  1. threshold_fixed   : sabit eşik, en basiti ama ışığa çok duyarlı
  2. otsu_threshold    : global Otsu, sınıflar arası varyansı en büyük yapan eşik (histogram np.bincount ile)
  3. adaptive_threshold: yerel ortalama (integral görüntüyle kutu ortalaması), gölgeye ve ışık eğimine dayanıklı

Girdi gri float (H,W) 0-255, çıktı uint8 0/1; 1 koyu demek (mürekkep ya da işaret).
"""
import numpy as np

from .preprocess import pad_image


def histogram(img, levels=256):
    """Gri seviye histogramı (0..levels-1). Değerleri yuvarlayıp [0, levels-1] aralığına sıkıştırıyoruz."""
    idx = np.clip(np.rint(np.asarray(img, dtype=np.float64)), 0, levels - 1).astype(np.int64)
    return np.bincount(idx.ravel(), minlength=levels).astype(np.float64)


def otsu_threshold(img, mask=None, levels=256):
    """Otsu eşiği t: piksel < t ise koyu sınıf. Sınıflar arası varyansı σ_b²(k) = (μ_T ω(k) − μ(k))² / (ω(k)(1−ω(k)))
    en büyük yapan k seçiliyor.
    mask: (H,W) bool; verilirse histogram sadece o piksellerden çıkıyor (mesela sadece cevap alanı olsun, koyu çerçeve
    ve yazılar eşiği bozmasın). Görüntü düzse (tek gri seviye) t = o seviye dönüyor; kural piksel < t olduğu için hiçbir piksel
    koyu sayılmıyor, hepsi aydınlık sınıfa düşüyor (düz bir sayfada mürekkep yok; adaptive_threshold da aynı sonucu veriyor)."""
    img = np.asarray(img, dtype=np.float64)
    vals = img if mask is None else img[np.asarray(mask, dtype=bool)]
    h = histogram(vals, levels)
    p = h / h.sum()
    i = np.arange(levels, dtype=np.float64)
    omega = np.cumsum(p)                       # sınıf 0 (≤ k) olasılığı
    mu = np.cumsum(p * i)
    mu_t = mu[-1]
    denom = omega * (1.0 - omega)
    sigma_b = np.where(denom > 1e-12, (mu_t * omega - mu) ** 2 / np.where(denom > 1e-12, denom, 1.0), 0.0)
    if sigma_b.max() <= 0:
        return float(np.argmax(h > 0))             # düz görüntü: t = o seviye, hiçbir piksel < t değil
    k = float(np.argmax(sigma_b))              # eşitlikte ilk tepeyi alıyoruz
    return k + 1.0                             # ≤ k koyu sınıf  <=>  piksel < k+1


def threshold_fixed(img, t=128.0):
    """Sabit eşik: piksel < t -> 1 (koyu)."""
    return (np.asarray(img, dtype=np.float64) < t).astype(np.uint8)


def integral_image(img):
    """İntegral görüntü S (H+1, W+1): S[y,x] = img[:y,:x] toplamı. Böylece herhangi bir kutunun toplamı 4 okumayla bulunuyor."""
    S = np.zeros((img.shape[0] + 1, img.shape[1] + 1), dtype=np.float64)
    S[1:, 1:] = np.cumsum(np.cumsum(img, axis=0), axis=1)
    return S


def local_mean(img, size):
    """size x size (tek sayı) pencerede yerel ortalama; kenarlarda en yakın kenar pikselini kopyalıyoruz (replicate)."""
    if size % 2 == 0 or size < 1:
        raise ValueError("size must be odd and positive")
    r = size // 2
    P = pad_image(np.asarray(img, dtype=np.float64), r, r, "replicate")
    S = integral_image(P)
    H, W = img.shape
    box = S[size:size + H, size:size + W] - S[0:H, size:size + W] - S[size:size + H, 0:W] + S[0:H, 0:W]
    return box / float(size * size)


def adaptive_threshold(img, size=61, c=0.15, relative=True):
    """Yerel eşik: piksel < yerel_ortalama − fark ise 1 (koyu).
    relative=True: fark = c·yerel_ortalama (c bir oran, parlaklıkla birlikte ölçekleniyor, gölgede de çalışıyor);
    False: fark = c (doğrudan gri seviye).
    size baloncuk çapının 2-3 katı kadar olmalı, yoksa koyu bir yığının içinde ortalama aşırı düşüyor."""
    img = np.asarray(img, dtype=np.float64)
    m = local_mean(img, size)
    diff = c * m if relative else c
    return (img < m - diff).astype(np.uint8)


def binarize(img, method="otsu", t=None, mask=None, size=61, c=0.15):
    """Dışarıdan kullanılan tek fonksiyon. method: 'fixed' | 'otsu' | 'adaptive'. uint8 0/1 döndürür (1 = koyu). 'otsu' için mask verilebilir."""
    if method == "fixed":
        return threshold_fixed(img, 128.0 if t is None else t)
    if method == "otsu":
        return threshold_fixed(img, otsu_threshold(img, mask) if t is None else t)
    if method == "adaptive":
        return adaptive_threshold(img, size=size, c=c)
    raise ValueError(f"unknown method: {method}")
