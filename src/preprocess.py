"""Aşama 1 · Ön işleme (görevler #6, #7, #8, #9).

Hepsi sadece NumPy ile elle yazıldı: cv2, skimage, scipy.ndimage KULLANILMADI.
PIL yalnızca dosyayı açmak için (piksel verisini dizi olarak almak) kullanılır.

Veri formatı (INTERFACE.md ile aynı):
    gri görüntü = np.ndarray, shape (H, W), float64, değerler 0-255
"""
import math
import numpy as np
from PIL import Image, ImageOps


# --------------------------------------------------------------------------
# #6  Görüntü yükleme + RGB -> gri
# --------------------------------------------------------------------------
def rgb_to_gray(rgb):
    """(H, W, 3) renkli görüntüyü ağırlıklı ortalamayla (H, W) griye çevirir.

    Gözümüz yeşili daha parlak, maviyi daha az parlak görür; bu yüzden
    üç rengin ağırlığı eşit değil (standart ITU-R BT.601 ağırlıkları):
        gri = 0.299*R + 0.587*G + 0.114*B
    """
    rgb = np.asarray(rgb, dtype=np.float64)
    return 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]


def load_gray(path):
    """Fotoğrafı açıp gri matrise çevirir.

    Telefon fotoğraflarında "döndür" bilgisi (EXIF) dosyanın içinde saklanır;
    onu uygulamazsak görüntü yan çıkabilir. Bu yüzden exif_transpose çağrılır.
    """
    img = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    return rgb_to_gray(np.asarray(img))


def shrink(img, max_side):
    """Büyük fotoğrafı hızlandırmak için küçültür (blok ortalaması).

    Her faktor x faktor karelik bloğun ortalaması tek piksel olur.
    Görüntü zaten küçükse aynen döner.
    """
    h, w = img.shape
    factor = math.ceil(max(h, w) / max_side)
    if factor <= 1:
        return img
    h2, w2 = (h // factor) * factor, (w // factor) * factor
    blocks = img[:h2, :w2].reshape(h2 // factor, factor, w2 // factor, factor)
    return blocks.mean(axis=(1, 3))


# --------------------------------------------------------------------------
# #7  2B convolution (padding: zero / replicate)
# --------------------------------------------------------------------------
def pad_image(img, ph, pw, padding="replicate"):
    """Görüntünün etrafına ph satır, pw sütun ekler (kenar taşmasını önler).

    zero      : eklenen piksellerin hepsi 0
    replicate : eklenen pikseller en yakın kenar pikselinin kopyası
    """
    h, w = img.shape
    if padding == "zero":
        out = np.zeros((h + 2 * ph, w + 2 * pw))
        out[ph:ph + h, pw:pw + w] = img
        return out
    if padding == "replicate":
        rows = np.clip(np.arange(-ph, h + ph), 0, h - 1)   # taşan satır -> kenar satırı
        cols = np.clip(np.arange(-pw, w + pw), 0, w - 1)   # taşan sütun -> kenar sütunu
        return img[rows][:, cols]
    raise ValueError("padding must be 'zero' or 'replicate'")


def convolve2d(img, kernel, padding="replicate"):
    """Genel 2B convolution; çıktı girişle aynı boyutta ('same').

    Yaptığı şey: kernel'i (180 derece çevirip) her piksele oturtmak,
    üst üste gelen sayıları çarpıp toplamak.

    Hız için döngüyü piksellerde değil kernel elemanlarında kurduk:
    her kernel ağırlığı için görüntünün kaydırılmış kopyası o ağırlıkla
    çarpılıp toplanır. 5x5 kernel = sadece 25 adım (yine elle yazılmış convolution).
    """
    img = np.asarray(img, dtype=np.float64)
    k = np.asarray(kernel, dtype=np.float64)
    kh, kw = k.shape
    if kh % 2 == 0 or kw % 2 == 0:
        raise ValueError("kernel sizes must be odd numbers (3, 5, 7 ...)")
    h, w = img.shape
    padded = pad_image(img, kh // 2, kw // 2, padding)
    k = k[::-1, ::-1]                       # convolution = çevrilmiş kernel ile korelasyon
    out = np.zeros((h, w))
    for i in range(kh):
        for j in range(kw):
            if k[i, j] != 0:
                out += k[i, j] * padded[i:i + h, j:j + w]
    return out


# --------------------------------------------------------------------------
# #8  Gaussian kernel
# --------------------------------------------------------------------------
def gaussian_kernel_1d(size, sigma):
    """1B Gauss çanı; toplamı 1 olacak şekilde normalize."""
    r = size // 2
    x = np.arange(-r, r + 1, dtype=np.float64)
    g = np.exp(-(x ** 2) / (2.0 * sigma ** 2))
    return g / g.sum()


def gaussian_kernel(size, sigma):
    """2B Gaussian kernel: G(x,y) = exp(-(x^2+y^2) / (2 sigma^2)), toplamı 1.

    Toplamı 1 olmazsa blur sonrası görüntü parlaklaşır ya da kararır.
    size tek sayı olmalı. sigma büyüdükçe blur artar.
    """
    if size % 2 == 0:
        raise ValueError("size must be an odd number")
    r = size // 2
    y, x = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float64)
    g = np.exp(-(x ** 2 + y ** 2) / (2.0 * sigma ** 2))
    return g / g.sum()


# --------------------------------------------------------------------------
# #9  Gaussian blur
# --------------------------------------------------------------------------
def default_size(sigma):
    """Kernel'in sigma'nın ~3 katı kadar yayılması yeterli (dışı ~0)."""
    return 2 * math.ceil(3 * sigma) + 1


def gaussian_blur(img, sigma, size=None, padding="replicate", separable=True):
    """Gaussian blur uygular.

    separable=True : 2B Gauss = 1B Gauss (yatay) x 1B Gauss (dikey).
                     Önce satırlara, sonra sütunlara uygulanır; sonuç aynı,
                     iş çok daha az (k*k yerine 2*k çarpma).
    separable=False: tam 2B kernel ile tek convolution (karşılaştırma için).
    """
    if size is None:
        size = default_size(sigma)
    if separable:
        g = gaussian_kernel_1d(size, sigma)
        tmp = convolve2d(img, g.reshape(1, -1), padding)       # yatay
        return convolve2d(tmp, g.reshape(-1, 1), padding)      # dikey
    return convolve2d(img, gaussian_kernel(size, sigma), padding)
