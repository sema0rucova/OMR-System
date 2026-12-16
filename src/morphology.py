"""Morfolojik işlemler: dilation, erosion, opening, closing.

Hepsi NumPy ile elle yazıldı (cv2.morphologyEx ve scipy.ndimage.binary_* yok).
İkili görüntü: np.ndarray (H, W), uint8, 0 ya da 1.

Fikir şu: küçük bir şekli ("yapı elemanı") görüntünün üstünde gezdiriyoruz.
    dilation (genişletme): şeklin altında en az bir beyaz piksel varsa 1
    erosion  (aşındırma) : şeklin altındakilerin hepsi beyazsa 1
Hız için döngüyü piksellerde değil yapı elemanının noktalarında kuruyoruz: her nokta
için görüntünün kaydırılmış kopyasını alıp dilation'da OR, erosion'da AND ile birleştiriyoruz.
"""
import numpy as np


# --- Yapı elemanları ---
def structuring_element(shape="square", size=3):
    """Yapı elemanı üretir (size tek sayı olmalı, çıktı uint8 0/1 matris).

    square : dolu kare          -> her yöne eşit, köşeleri de kapsar
    cross  : artı işareti       -> sadece yatay+dikey komşular
    disk   : daire (yarıçap = size//2) -> yönden bağımsız (size=3'te artıyla aynı oluyor)
    """
    if size % 2 == 0 or size < 1:
        raise ValueError("size must be odd and positive")
    r = size // 2
    y, x = np.mgrid[-r:r + 1, -r:r + 1]
    if shape == "square":
        se = np.ones((size, size), dtype=bool)
    elif shape == "cross":
        se = (x == 0) | (y == 0)
    elif shape == "disk":
        se = (x * x + y * y) <= r * r
    else:
        raise ValueError("shape: square / cross / disk")
    return se.astype(np.uint8)


def _offsets(se):
    """Yapı elemanında 1 olan noktaların merkeze göre (dy, dx) kaymalarını verir."""
    se = np.asarray(se)
    cy, cx = se.shape[0] // 2, se.shape[1] // 2
    ys, xs = np.nonzero(se)
    return [(int(y) - cy, int(x) - cx) for y, x in zip(ys, xs)]


def _shifted(padded, dy, dx, pad, h, w):
    """Dolgulu görüntüden (dy, dx) kadar kaymış h x w'lik pencereyi keser."""
    return padded[pad + dy:pad + dy + h, pad + dx:pad + dx + w]


# --- Temel işlemler ---
def dilate(binary, se, border=0):
    """Genişletme: beyaz bölgeler yapı elemanı kadar büyür, küçük delikler kapanır.

    border: görüntü dışındaki piksellerin değeri (0 = siyah say).
    """
    b = (np.asarray(binary) > 0)
    h, w = b.shape
    offs = _offsets(se)
    pad = max(max(abs(dy), abs(dx)) for dy, dx in offs) if offs else 0
    p = np.pad(b, pad, mode="constant", constant_values=bool(border))
    out = np.zeros((h, w), dtype=bool)
    for dy, dx in offs:
        # simetrik yapı elemanlarında yansıma farkı yok; yine de tanım gereği -dy,-dx
        out |= _shifted(p, -dy, -dx, pad, h, w)
    return out.astype(np.uint8)


def erode(binary, se, border=0):
    """Aşındırma: beyaz bölgeler küçülür, ince çizgiler ve tek piksellik gürültü kaybolur.

    border: görüntü dışındaki piksellerin değeri. Varsayılan 0, yani kenara
    değen beyaz bölgeler kenardan da aşınır (standart tanım).
    """
    b = (np.asarray(binary) > 0)
    h, w = b.shape
    offs = _offsets(se)
    pad = max(max(abs(dy), abs(dx)) for dy, dx in offs) if offs else 0
    p = np.pad(b, pad, mode="constant", constant_values=bool(border))
    out = np.ones((h, w), dtype=bool)
    for dy, dx in offs:
        out &= _shifted(p, dy, dx, pad, h, w)
    return out.astype(np.uint8)


def opening(binary, se):
    """Açma: önce erosion, sonra dilation.
    Küçük beyaz lekeleri ve ince çıkıntıları siler, büyük şekilleri aşağı yukarı korur."""
    return dilate(erode(binary, se), se)


def closing(binary, se):
    """Kapama = önce dilation, sonra erosion.
    Beyaz çizgilerdeki küçük kopuklukları ve delikleri kapatır.

    Dilation'dan sonraki erosion'da dış sınırı 1 sayıyoruz (border=1); yoksa görüntü
    kenarındaki beyaz çizgi, sırf kenarda olduğu için aşınıp kısalırdı.
    """
    return erode(dilate(binary, se, border=0), se, border=1)
