"""Hizalama kontrolü testleri. Çalıştırma: python -m tests.test_alignment"""
import os
import tempfile

import numpy as np
from PIL import Image

from src import alignment as A
from src import config as C
from src import homography as Hm
from src import warp as W

BLANK = np.asarray(Image.open("data/template_blank.png").convert("L"), dtype=np.float64)
FILLED = np.asarray(Image.open("data/template_filled.png").convert("L"), dtype=np.float64)
CEN = A.all_bubble_centers()


def shifted(img, dx, dy):
    """Görüntüyü (dx,dy) kadar kaydırır: yeni(x,y) = eski(x-dx, y-dy) (bilinear, piksel altı). Baloncuk dx,dy kadar kayıyor."""
    h, w = img.shape
    gx, gy = np.meshgrid(np.arange(w, dtype=np.float64), np.arange(h, dtype=np.float64))
    return W.bilinear_sample(img, gx - dx, gy - dy, fill=255.0)


def test_centers_count_and_order():
    assert CEN.shape == (100, 2)
    assert tuple(CEN[0]) == tuple(C.bubble_center(0, 0)) and tuple(CEN[7]) == tuple(C.bubble_center(1, 2))


def test_identical_image_zero_offset():
    off, ncc, edge = A.bubble_offsets(BLANK, BLANK)
    assert np.abs(off).max() < 1e-6 and ncc.min() > 0.999 and not edge.any()


def test_filled_template_still_aligned():
    """Dolu işaretler (iç kısım) halka eşleşmesini bozmamalı."""
    off, ncc, _ = A.bubble_offsets(FILLED, BLANK)
    assert np.abs(off).max() < 0.2 and ncc.min() > 0.5      # dolgu halka maskesinin iç kenarına taşıyor: güven düşüyor ama konum bozulmuyor


def test_integer_shift_recovered_exactly():
    for dx, dy in [(5, 0), (0, -7), (-4, 9), (13, -13)]:
        off, ncc, edge = A.bubble_offsets(shifted(BLANK, dx, dy), BLANK)
        assert np.abs(off[:, 0] - dx).max() < 0.05 and np.abs(off[:, 1] - dy).max() < 0.05, (dx, dy)


def test_subpixel_shift_recovered():
    for dx, dy in [(0.4, 0.0), (-1.3, 2.6), (3.5, -0.5)]:
        off, _, _ = A.bubble_offsets(shifted(BLANK, dx, dy), BLANK)
        assert abs(np.median(off[:, 0]) - dx) < 0.2 and abs(np.median(off[:, 1]) - dy) < 0.2, (dx, dy, np.median(off, axis=0))


def test_shift_beyond_search_flagged_not_trusted():
    off, ncc, edge = A.bubble_offsets(shifted(BLANK, 20, 0), BLANK, search=14)
    rep = A.alignment_report(CEN, off, ncc, edge)
    assert not rep["aligned"]


def test_non_integer_expected_centers():
    """Beklenen merkez tam sayı değilse: görüntü şablonla aynı, beklenen +0.4 ise gerçek kayma -0.4 olarak ölçülmeli."""
    off, _, _ = A.bubble_offsets(BLANK, BLANK, centers=CEN + np.array([0.4, -0.3]))
    assert abs(np.median(off[:, 0]) + 0.4) < 0.1 and abs(np.median(off[:, 1]) - 0.3) < 0.1, np.median(off, axis=0)


def test_blank_paper_has_low_confidence():
    flat = np.full_like(BLANK, 230.0)
    off, ncc, edge = A.bubble_offsets(flat, BLANK)
    rep = A.alignment_report(CEN, off, ncc, edge)
    assert rep["n_valid"] == 0 and not rep["aligned"]


def test_gain_and_offset_invariance():
    """Parlaklık/kontrast değişimi (düşük ışık) konumu değiştirmemeli."""
    off, ncc, _ = A.bubble_offsets(0.6 * shifted(FILLED, 3, -2) + 30, BLANK)
    assert abs(np.median(off[:, 0]) - 3) < 0.2 and abs(np.median(off[:, 1]) + 2) < 0.2


def test_report_aligned_flag_and_thresholds():
    off, ncc, edge = A.bubble_offsets(BLANK, BLANK)
    assert A.alignment_report(CEN, off, ncc, edge)["aligned"]
    off2, ncc2, edge2 = A.bubble_offsets(shifted(BLANK, 8, 0), BLANK)
    r = A.alignment_report(CEN, off2, ncc2, edge2)
    assert not r["aligned"] and abs(r["global_dx"] - 8) < 0.2 and r["frac_ok"] == 0.0


def test_affine_fit_recovers_linear_field():
    rng = np.random.default_rng(0)
    d = np.c_[0.01 * CEN[:, 0] - 0.005 * CEN[:, 1] + 2, 0.002 * CEN[:, 0] + 0.01 * CEN[:, 1] - 3]
    coef, res = A.fit_affine_offsets(CEN, d)
    assert np.abs(res).max() < 1e-8
    assert np.allclose(coef, [[0.01, -0.005, 2], [0.002, 0.01, -3]], atol=1e-8)
    noisy = d + rng.normal(0, 0.3, d.shape)
    coef2, res2 = A.fit_affine_offsets(CEN, noisy)
    assert np.abs(res2).mean() < 0.5


def test_perspective_corner_error_matches_ground_truth():
    """Baştan sona: bilinen homografiyle fotoğraf üret, köşelere 4 px hata ekle, düzleştir; ölçülen kayma hesaplanan gerçek kaymaya eşit olmalı."""
    quad = np.array([[190, 150], [770, 170], [850, 1130], [100, 1110]], float)
    paper = Hm.a4_paper_corners_in_sheet()
    H = Hm.compute_homography(quad, paper)                           # fotoğraftan şablona
    gx, gy = np.meshgrid(np.arange(960, dtype=np.float64), np.arange(1280, dtype=np.float64))
    q = Hm.apply_homography(H, np.c_[gx.ravel(), gy.ravel()])
    photo = W.bilinear_sample(FILLED, q[:, 0].reshape(gx.shape), q[:, 1].reshape(gx.shape), fill=255.0)
    delta = np.array([[3, -2], [-2, 3], [4, 1], [-3, -3]], float)
    flat = W.warp_perspective(photo, quad + delta, prefilter=None)
    Hd = Hm.compute_homography(quad + delta, paper)
    # flat(x) = photo(Hd^-1 x) şablonda H·Hd^-1·x'i gösteriyor, yani şablon konumu b görüntüde x = Hd·H^-1·b noktasında görünüyor
    Hinv = Hm.invert_homography(H)
    true_pos = Hm.apply_homography(Hd, Hm.apply_homography(Hinv, CEN))
    true_off = true_pos - CEN
    off, ncc, edge = A.bubble_offsets(flat, BLANK)
    ok = (ncc >= 0.35) & ~edge
    assert ok.sum() > 90
    err = np.hypot(*(off[ok] - true_off[ok]).T)
    assert np.abs(true_off[ok]).max() > 3                          # kayma gerçekten var
    assert err.mean() < 0.6 and np.median(err) < 0.5, (err.mean(), np.median(err))


def test_save_and_load_roundtrip():
    img = np.linspace(0, 255, 40 * 30).reshape(40, 30)
    with tempfile.TemporaryDirectory() as d:
        p = A.save_gray(img, os.path.join(d, "x.png"))
        back = A.load_gray_png(p)
    assert back.shape == img.shape and np.abs(back - img).max() <= 0.5 + 1e-9


def test_save_clips_and_rounds():
    with tempfile.TemporaryDirectory() as d:
        back = A.load_gray_png(A.save_gray(np.array([[-5.0, 127.5, 300.0]]), os.path.join(d, "y.png")))
    assert back.tolist() == [[0.0, 128.0, 255.0]] or back.tolist() == [[0.0, 127.0, 255.0]]


if __name__ == "__main__":
    n = 0
    for k, v in sorted(globals().items()):
        if k.startswith("test_") and callable(v):
            v(); print("OK  ", k); n += 1
    print(f"\n{n} test geçti")
