"""Testler için sentetik "fotoğraf" üretici: şablonu verilen köşelerle dörtgen bir kâğıda yerleştirip koyu zemine koyuyor."""
import numpy as np
from PIL import Image

from src import homography as Hm
from src import warp as W

FILLED = np.asarray(Image.open("data/template_filled.png").convert("L"), dtype=np.float64)


def make_photo(corners, shape=(800, 640), sheet=None, bg=45.0, noise=0.0, seed=0, print_shift=(0.0, 0.0), print_scale=(1.0, 1.0)):
    """corners: fotoğraftaki kâğıt köşeleri (TL,TR,BR,BL). Kâğıt A4 (şablon ve beyaz kenar boşluğu), zemin düz koyu gri.
    print_shift/print_scale: baskının kâğıda göre kayması ve ölçeği (şablon koordinatında); yazıcı hatasını taklit ediyor."""
    sheet = FILLED if sheet is None else sheet
    T = Hm.a4_paper_corners_in_sheet()
    Hs = Hm.compute_homography(np.asarray(corners, float), T)           # fotoğraftan nominal şablon koordinatına
    h, w = shape
    gx, gy = np.meshgrid(np.arange(w, dtype=np.float64), np.arange(h, dtype=np.float64))
    pts = np.column_stack([gx.ravel(), gy.ravel()])
    s = Hm.apply_homography(Hs, pts)
    inside = (s[:, 0] >= T[0, 0]) & (s[:, 0] <= T[1, 0]) & (s[:, 1] >= T[0, 1]) & (s[:, 1] <= T[2, 1])
    # baskı kayması: şablon kâğıda göre (sx*s + shift) konumuna basılmış gibi örnekleniyor
    u = (s[:, 0] - print_shift[0]) / print_scale[0]
    v = (s[:, 1] - print_shift[1]) / print_scale[1]
    val = W.bilinear_sample(sheet, u.reshape(h, w), v.reshape(h, w), fill=255.0).ravel()
    img = np.where(inside, val, bg).reshape(h, w)
    if noise:
        img = img + np.random.RandomState(seed).randn(h, w) * noise
    return np.clip(img, 0, 255)
