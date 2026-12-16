"""İnce hizalama testleri. Çalıştırma: python -m tests.test_register"""
import numpy as np
from PIL import Image

from src import alignment as A
from src import homography as Hm
from src import register as R
from src import warp as W
from tests.synth import make_photo

BLANK = np.asarray(Image.open("data/template_blank.png").convert("L"), dtype=np.float64)
CEN = A.all_bubble_centers()
CORN = np.array([[110, 90], [520, 70], [560, 700], [80, 720]], float)


def test_corrected_target_inverts_affine():
    """g(p) = (I+M)p + a ise düzeltilmiş hedef bunun tersi olmalı: T' = g^-1(T)."""
    coef = np.array([[-0.009, -0.002, 3.0], [0.001, -0.003, -6.0]])
    T = Hm.a4_paper_corners_in_sheet()
    Tp = R.corrected_target(T, coef)
    g = (np.eye(2) + coef[:, :2]) @ Tp.T + coef[:, 2:3]
    assert np.allclose(g.T, T, atol=1e-9)
    assert np.allclose(R.corrected_target(T, np.zeros((2, 3))), T)


def test_inv2():
    M = np.array([[2.0, 1.0], [0.5, 3.0]])
    assert np.allclose(R._inv2(M) @ M, np.eye(2))
    try:
        R._inv2(np.array([[1.0, 2.0], [2.0, 4.0]]))
    except ValueError:
        return
    raise AssertionError("tekil matriste ValueError beklenir")


def test_removes_simulated_print_error():
    """Baskı yatayda yüzde 0.9 küçük ve (+3,-6) px kaymış: ham düzleştirmede yaklaşık 5 px kayma olur, ince hizalama bunu 1 px'in altına indirir."""
    photo = make_photo(CORN, shape=(800, 640), print_shift=(3.0, -6.0), print_scale=(0.991, 1.0))
    raw = W.warp_perspective(photo, CORN)
    raw_off, raw_ncc, raw_edge = A.bubble_offsets(raw, BLANK)
    raw_mean = np.hypot(*raw_off.T).mean()
    flat, info = R.refine_registration(photo, CORN, BLANK)
    off, ncc, edge = A.bubble_offsets(flat, BLANK)
    mean = np.hypot(*off.T).mean()
    assert raw_mean > 4.0, raw_mean                      # sentetik hata gerçekten var
    assert mean < 1.0 and info["applied"], (mean, info)
    assert info["history"][0] > 4.0 and info["history"][-1] < 1.0


def test_already_aligned_stays_aligned():
    photo = make_photo(CORN, shape=(800, 640))
    flat, info = R.refine_registration(photo, CORN, BLANK)
    off, _, _ = A.bubble_offsets(flat, BLANK)
    assert np.hypot(*off.T).mean() < 0.8
    assert abs(info["history"][0]) < 1.0


def test_no_correction_when_reference_does_not_match():
    """Şablonla ilgisiz bir görüntüde (düz gri) yeterince baloncuk eşleşmiyor: düzeltme uygulanmamalı, ham sonuç dönmeli."""
    photo = np.full((800, 640), 120.0)
    flat, info = R.refine_registration(photo, CORN, BLANK)
    assert not info["applied"] and "not enough" in info["note"]
    assert np.allclose(flat, W.warp_perspective(photo, CORN))


def test_noise_image_rejected_by_confidence_gate():
    """Rastgele gürültüde en iyi eşleşme rastgele bir konumda çıkıyor; güven eşiği (NCC) düzeltmeyi engellemeli."""
    photo = np.random.RandomState(0).rand(800, 640) * 255
    flat, info = R.refine_registration(photo, CORN, BLANK)
    assert not info["applied"] and "not enough" in info["note"], info


def test_target_is_returned_and_reusable():
    photo = make_photo(CORN, print_shift=(2.0, 4.0))
    flat, info = R.refine_registration(photo, CORN, BLANK)
    again = W.warp_perspective(photo, CORN, target=info["target"])
    assert np.abs(again - flat).max() < 1e-6


if __name__ == "__main__":
    n = 0
    for k, v in sorted(globals().items()):
        if k.startswith("test_") and callable(v):
            v(); print("OK  ", k); n += 1
    print(f"\n{n} test geçti")
