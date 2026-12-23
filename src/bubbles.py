"""Baloncuk ölçüm alanları, doluluk oranı ve karar kuralı (NumPy ile elle yazıldı).

Üç adım var:
- Ölçüm alanı: config.bubble_center(q, o) çevresinde, yarıçapı FILL_DISC_FRAC*BUBBLE_R olan bir daire.
  Basılı halka (2 px kalınlığında, yarıçap yaklaşık 10-12) dairenin dışında kalıyor. Böylece boş baloncukta
  ölçüm sıfıra, dolu baloncukta bire yakın çıkıyor; dışarı taşan kalem izi de sonucu etkilemiyor.
- Doluluk oranı: dairenin içindeki koyu piksellerin oranı. 20 soru x 5 şıkkın hepsi için bir matris çıkıyor.
- Karar: en dolu şık ve bir minimum eşik. Boş ve çift işaretli soruları buradan ayırıyoruz.

Girdi: ikili görüntü (H,W), uint8 0/1, 1 koyu (binarize.py çıktısı), düzleştirilmiş 850x1100 sayfa.
"""
import numpy as np

from . import config as C

BLANK, SINGLE, MULTIPLE = "blank", "ok", "multiple"


def bubble_roi(q, o, frac=None):
    """(cx, cy, r): q. sorunun o. şıkkının ölçüm diski (düzleştirilmiş sayfa koordinatında, x=sütun, y=satır)."""
    frac = C.FILL_DISC_FRAC if frac is None else frac
    cx, cy = C.bubble_center(q, o)
    return float(cx), float(cy), frac * C.BUBBLE_R


def bubble_window(q, o, pad=4):
    """Baloncuğu çevreleyen kare pencere (x0, y0, x1, y1), x1/y1 dahil değil. Kırpmak ve çizmek için kullanıyoruz."""
    cx, cy = C.bubble_center(q, o)
    h = C.BUBBLE_R + pad
    return int(round(cx)) - h, int(round(cy)) - h, int(round(cx)) + h + 1, int(round(cy)) + h + 1


def disc_offsets(r):
    """Merkez (0,0) çevresinde yarıçapı r olan diskin (dy, dx) tamsayı ofsetleri."""
    n = int(np.ceil(r))
    yy, xx = np.mgrid[-n:n + 1, -n:n + 1]
    m = (xx ** 2 + yy ** 2) <= r * r
    return yy[m], xx[m]


def fill_ratio(binary, cx, cy, r):
    """(cx,cy) merkezli r yarıçaplı diskteki koyu piksel oranı (0..1). Merkezi en yakın piksele yuvarlıyoruz, görüntü dışına taşan pikselleri saymıyoruz."""
    dy, dx = disc_offsets(r)
    ys, xs = int(round(cy)) + dy, int(round(cx)) + dx
    ok = (ys >= 0) & (ys < binary.shape[0]) & (xs >= 0) & (xs < binary.shape[1])
    if not ok.any():
        return 0.0
    return float(binary[ys[ok], xs[ok]].mean())


def fill_matrix(binary, frac=None):
    """(NUM_QUESTIONS, len(OPTIONS)) doluluk oranı matrisi."""
    return np.array([[fill_ratio(binary, *bubble_roi(q, o, frac)) for o in range(len(C.OPTIONS))]
                     for q in range(C.NUM_QUESTIONS)])


def decide(ratios, t_fill=None, rel=None):
    """Tek soru için karar.
    ratios : 5 şıkkın doluluk oranı
    t_fill : minimum doluluk; en dolu şık bundan azsa soru boş sayılıyor
    rel    : en dolunun rel katından az dolu şıklar "işaret" sayılmıyor (hafif leke ya da silinmiş iz görmezden geliniyor)
    Döndürür (cevap, durum): ('B','ok') | ('','blank') | ('CD','multiple'). Çoklu işarette işaretli şıklar harf sırasıyla birleştirilir.
    """
    t_fill = C.FILL_THRESHOLD if t_fill is None else t_fill
    rel = C.FILL_REL if rel is None else rel
    r = np.asarray(ratios, dtype=np.float64)
    top = r.max()
    if top < t_fill:
        return "", BLANK
    marked = [C.OPTIONS[i] for i in range(len(r)) if r[i] >= max(t_fill, rel * top)]
    if len(marked) == 1:
        return marked[0], SINGLE
    return "".join(marked), MULTIPLE


def decide_all(matrix, t_fill=None, rel=None):
    """(20 satırlık matris) -> (answers: list[str], statuses: list[str])."""
    out = [decide(row, t_fill, rel) for row in matrix]
    return [a for a, _ in out], [s for _, s in out]


def answer_area_mask(shape=None, margin=24):
    """Tüm baloncukları kapsayan dikdörtgen maske. Otsu eşiğini sadece bu alandan hesaplayalım diye var; koyu çerçeve ve başlık eşiği bozmasın."""
    shape = (C.WARP_H, C.WARP_W) if shape is None else shape
    pts = np.array([C.bubble_center(q, o) for q in range(C.NUM_QUESTIONS) for o in range(len(C.OPTIONS))], dtype=float)
    x0, y0 = pts.min(0) - (C.BUBBLE_R + margin)
    x1, y1 = pts.max(0) + (C.BUBBLE_R + margin)
    m = np.zeros(shape, dtype=bool)
    m[max(int(y0), 0):int(y1) + 1, max(int(x0), 0):int(x1) + 1] = True
    return m
