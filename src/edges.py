"""Aşama 2a · Kenar tespiti (görevler #10, #11, #12).

Hepsi sadece NumPy ile elle yazıldı: cv2, skimage, scipy.ndimage KULLANILMADI.
Convolution için Aşama 1'deki elle yazılmış `convolve2d` kullanılır.

Veri formatı (INTERFACE.md ile aynı):
    gri görüntü   = np.ndarray (H, W), float64, 0-255
    kenar haritası = np.ndarray (H, W), uint8, 0 ya da 1
"""
import numpy as np

from .preprocess import convolve2d

# --------------------------------------------------------------------------
# #10  Sobel maskeleri
# --------------------------------------------------------------------------
# Gx: soldan sağa parlaklık ARTARSA pozitif (dikey kenarları yakalar)
# Gy: yukarıdan aşağıya parlaklık ARTARSA pozitif (yatay kenarları yakalar)
# (görüntüde y ekseni aşağı doğrudur)
SOBEL_X = np.array([[-1, 0, 1],
                    [-2, 0, 2],
                    [-1, 0, 1]], dtype=np.float64)
SOBEL_Y = np.array([[-1, -2, -1],
                    [0, 0, 0],
                    [1, 2, 1]], dtype=np.float64)


def sobel_gradients(img, padding="replicate"):
    """#10 · Sobel ile Gx ve Gy üretir.

    Sobel = "yumuşatma x türev": bir yönde fark alır (-1, 0, +1),
    dik yönde (1, 2, 1) ile ortalama alır. Böylece hem kenarı bulur
    hem de gürültüye tek pikselli fark almaktan daha az duyarlıdır.

    `convolve2d` kernel'i 180° çevirdiği için maskeyi önceden çeviriyoruz;
    sonuçta işaret "parlaklık artışı = pozitif" olur.
    """
    img = np.asarray(img, dtype=np.float64)
    gx = convolve2d(img, SOBEL_X[::-1, ::-1], padding)
    gy = convolve2d(img, SOBEL_Y[::-1, ::-1], padding)
    return gx, gy


# --------------------------------------------------------------------------
# #11  Gradyan büyüklüğü ve yönü
# --------------------------------------------------------------------------
def gradient_magnitude(gx, gy):
    """Kenar kuvveti: sqrt(Gx^2 + Gy^2)."""
    return np.sqrt(gx * gx + gy * gy)


def gradient_direction(gx, gy):
    """Gradyan yönü (radyan, -pi..pi): arctan2(Gy, Gx).

    Gradyan, parlaklığın en hızlı arttığı yönü gösterir; kenara DİKTİR.
    """
    return np.arctan2(gy, gx)


def sobel(img, padding="replicate"):
    """INTERFACE.md imzası: (gx, gy, magnitude, direction) döndürür."""
    gx, gy = sobel_gradients(img, padding)
    return gx, gy, gradient_magnitude(gx, gy), gradient_direction(gx, gy)


# --------------------------------------------------------------------------
# #12  Eşikleme -> ikili kenar haritası (+ isteğe bağlı NMS)
# --------------------------------------------------------------------------
def otsu_threshold(values, bins=256):
    """Otsu yöntemi: değerleri iki gruba böleceği öyle bir eşik seçer ki
    iki grup arasındaki varyans (ayrım) en büyük olsun.

    Elle yazıldı: histogram np.bincount ile, en iyi eşik tüm adaylar denenerek.
    """
    v = np.asarray(values, dtype=np.float64).ravel()
    lo, hi = v.min(), v.max()
    if hi <= lo:
        return float(lo)
    q = np.minimum(((v - lo) / (hi - lo) * bins).astype(np.int64), bins - 1)
    hist = np.bincount(q, minlength=bins).astype(np.float64)
    p = hist / hist.sum()
    centers = lo + (np.arange(bins) + 0.5) * (hi - lo) / bins
    w0 = np.cumsum(p)                       # alt grubun ağırlığı
    m = np.cumsum(p * centers)              # alt grubun ağırlıklı toplamı
    mt = m[-1]                              # genel ortalama
    w1 = 1.0 - w0
    with np.errstate(divide="ignore", invalid="ignore"):
        between = (mt * w0 - m) ** 2 / (w0 * w1)
    between[~np.isfinite(between)] = -1.0
    k = int(np.argmax(between))
    # eşik: k. kutunun üst kenarı (k. kutu "alt grup"ta)
    return float(lo + (k + 1) * (hi - lo) / bins)


def non_max_suppression(magnitude, direction):
    """İnce kenar için: her pikseli gradyan yönündeki iki komşusuyla kıyaslar,
    yerel maksimum değilse siler. Böylece birkaç piksel kalınlığındaki kenar
    1 piksele iner.

    Yön 4 dilime bölünür (0°, 45°, 90°, 135°). Eşitlikte tek piksel kalsın
    diye: önceki komşudan KESİN büyük, sonrakinden büyük-eşit olmalı.
    """
    h, w = magnitude.shape
    ang = np.degrees(direction) % 180.0          # yönün işareti önemsiz
    sector = np.zeros((h, w), dtype=np.int64)    # 0: yatay gradyan (dikey kenar)
    sector[(ang >= 22.5) & (ang < 67.5)] = 1     # 45°  : (+x,+y) çaprazı
    sector[(ang >= 67.5) & (ang < 112.5)] = 2    # 90°  : dikey gradyan
    sector[(ang >= 112.5) & (ang < 157.5)] = 3   # 135° : (-x,+y) çaprazı

    p = np.pad(magnitude, 1, mode="constant", constant_values=0.0)
    c = p[1:-1, 1:-1]

    def shifted(dy, dx):
        return p[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]

    # her dilim için (önceki komşu, sonraki komşu) ofsetleri (dy, dx)
    pairs = {0: ((0, -1), (0, 1)),
             1: ((-1, -1), (1, 1)),
             2: ((-1, 0), (1, 0)),
             3: ((-1, 1), (1, -1))}
    keep = np.zeros((h, w), dtype=bool)
    for s, (a, b) in pairs.items():
        sel = sector == s
        keep |= sel & (c > shifted(*a)) & (c >= shifted(*b))
    return np.where(keep, magnitude, 0.0)


def threshold_edges(magnitude, t=None, relative=False):
    """#12 · Büyüklük haritasını ikili (0/1) kenar haritasına çevirir.

    t=None            : Otsu ile otomatik eşik
    t sayı, relative=False : mutlak eşik (magnitude > t)
    t sayı, relative=True  : maksimumun oranı (örn. 0.2 -> max'ın %20'si)
    """
    magnitude = np.asarray(magnitude, dtype=np.float64)
    if t is None:
        thr = otsu_threshold(magnitude)
    elif relative:
        thr = float(t) * magnitude.max()
    else:
        thr = float(t)
    return (magnitude > thr).astype(np.uint8)


def edge_map(img, sigma=2.0, t=None, relative=False, nms=False,
             padding="replicate"):
    """Tüm zincir: (blur) -> Sobel -> (NMS) -> eşik -> ikili kenar haritası.

    Döndürür: (binary, magnitude, threshold_used)
    """
    from .preprocess import gaussian_blur
    g = gaussian_blur(img, sigma, padding=padding) if sigma and sigma > 0 else img
    gx, gy, mag, ang = sobel(g, padding)
    m = non_max_suppression(mag, ang) if nms else mag
    # Eşik NMS'den ÖNCE, tüm büyüklük haritasından hesaplanır. (Otsu'yu NMS'den sonra kalan
    # piksellerden hesaplamak eşiği yükseltiyor, kâğıdın zayıf dış kenarı kesik kesik çıkıyordu.)
    if t is None:
        thr = otsu_threshold(mag)
    elif relative:
        thr = float(t) * mag.max()
    else:
        thr = float(t)
    return (m > thr).astype(np.uint8), mag, thr
