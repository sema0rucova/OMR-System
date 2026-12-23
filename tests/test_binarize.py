"""İkilileştirme testleri. Çalıştırma: python -m tests.test_binarize"""
import numpy as np

from src import binarize as B


def test_histogram_counts_and_clipping():
    h = B.histogram(np.array([[0, 0, 5], [255, 300, -4]], dtype=float))
    assert h.shape == (256,) and h[0] == 3 and h[5] == 1 and h[255] == 2 and h.sum() == 6


def test_fixed_threshold_strict_less_and_dtype():
    b = B.threshold_fixed(np.array([[10.0, 127.9, 128.0, 200.0]]), 128.0)
    assert b.dtype == np.uint8 and b.tolist() == [[1, 1, 0, 0]]


def test_otsu_bimodal_separates_exactly():
    img = np.r_[np.full(500, 50.0), np.full(500, 200.0)].reshape(25, 40)
    t = B.otsu_threshold(img)
    assert 50 < t <= 200
    b = B.threshold_fixed(img, t)
    assert b.sum() == 500 and b.reshape(-1)[:500].all() and not b.reshape(-1)[500:].any()


def _otsu_bruteforce(vals):
    """Referans hesap: sınıf içi varyans toplamını (ω0σ0²+ω1σ1²) en küçük yapan eşik. Doğrudan tanımdan, döngüyle buluyoruz."""
    best, best_k = None, None
    for k in range(255):
        a, b = vals[vals <= k], vals[vals > k]
        if len(a) == 0 or len(b) == 0:
            continue
        w = len(a) / len(vals)
        within = w * a.var() + (1 - w) * b.var()
        if best is None or within < best - 1e-9:
            best, best_k = within, k
    return best_k + 1.0


def test_otsu_matches_bruteforce_on_random_mixtures():
    rng = np.random.default_rng(3)
    for mu1, mu2, s in [(60, 190, 15), (90, 140, 10), (30, 220, 25), (110, 130, 6)]:
        vals = np.rint(np.clip(np.r_[rng.normal(mu1, s, 4000), rng.normal(mu2, s, 6000)], 0, 255))
        t = B.otsu_threshold(vals.reshape(100, 100))
        ref = _otsu_bruteforce(vals)
        assert abs(t - ref) <= 1.0, (mu1, mu2, t, ref)


def test_otsu_constant_image_does_not_crash():
    t = B.otsu_threshold(np.full((10, 10), 120.0))
    b = B.threshold_fixed(np.full((10, 10), 120.0), t)
    assert np.isfinite(t) and b.sum() == 0             # düz görüntüde koyu piksel yok, hepsi aydınlık sınıf


def test_otsu_mask_ignores_masked_out_pixels():
    img = np.full((40, 40), 200.0)
    img[:, :4] = 0.0                                   # koyu çerçeve
    img[10:20, 10:20] = 120.0                          # asıl işaret (daha açık)
    full = B.otsu_threshold(img)
    mask = np.zeros_like(img, bool); mask[5:35, 5:35] = True
    roi = B.otsu_threshold(img, mask)
    assert full <= 1.0 and B.threshold_fixed(img, full)[15, 15] == 0     # maskesiz: çerçeve baskın geliyor, işaret kaçıyor
    assert roi == 121.0 and B.threshold_fixed(img, roi)[15, 15] == 1      # maskeli: işaret yakalanıyor


def test_integral_image_box_sum():
    rng = np.random.default_rng(0)
    a = rng.random((9, 11))
    S = B.integral_image(a)
    assert S.shape == (10, 12) and abs(S[-1, -1] - a.sum()) < 1e-9
    assert abs((S[5, 7] - S[2, 7] - S[5, 3] + S[2, 3]) - a[2:5, 3:7].sum()) < 1e-9


def test_local_mean_matches_bruteforce_including_borders():
    rng = np.random.default_rng(1)
    a = rng.random((12, 15)) * 255
    for size in (1, 3, 5):
        r = size // 2
        pad = np.pad(a, r, mode="edge")
        ref = np.array([[pad[y:y + size, x:x + size].mean() for x in range(a.shape[1])] for y in range(a.shape[0])])
        assert np.allclose(B.local_mean(a, size), ref)


def test_local_mean_vs_scipy_uniform_filter():
    from scipy.ndimage import uniform_filter
    rng = np.random.default_rng(2)
    a = rng.random((30, 40)) * 255
    assert np.allclose(B.local_mean(a, 7), uniform_filter(a, 7, mode="nearest"))


def test_local_mean_rejects_even_size():
    try:
        B.local_mean(np.zeros((5, 5)), 4)
    except ValueError:
        return
    raise AssertionError


def test_adaptive_handles_illumination_gradient():
    """Soldan sağa 230'dan 90'a inen bir ışık eğimi ve koyu noktalar (ışığın yüzde 50'si): sabit eşik kaçırıyor ya da taşıyor, yerel eşik tam yakalıyor."""
    H, W = 80, 200
    light = np.tile(np.linspace(230, 90, W), (H, 1))
    img = light.copy()
    dots = [(40, 20), (40, 100), (40, 180)]
    for y, x in dots:
        img[y - 4:y + 5, x - 4:x + 5] = 0.5 * light[y - 4:y + 5, x - 4:x + 5]
    want = np.zeros((H, W), np.uint8)
    for y, x in dots:
        want[y - 4:y + 5, x - 4:x + 5] = 1
    fixed = B.threshold_fixed(img, 128.0)
    adapt = B.adaptive_threshold(img, size=41, c=0.15)
    assert (fixed != want).sum() > 500                         # sağ taraf tamamen "koyu" sayılıyor
    # kenarlarda pencere nokta yığınına ya da kenara değdiği için küçük sapma olabilir; nokta içi tam, arka plan en az yüzde 99 doğru
    assert adapt[want == 1].mean() > 0.95 and adapt[want == 0].mean() < 0.01


def test_adaptive_flat_image_is_all_background():
    assert B.adaptive_threshold(np.full((30, 30), 180.0), size=9, c=0.1).sum() == 0
    assert B.adaptive_threshold(np.full((30, 30), 180.0), size=9, c=5, relative=False).sum() == 0


def test_binarize_dispatch_and_errors():
    img = np.r_[np.full(50, 40.0), np.full(50, 210.0)].reshape(10, 10)
    for m in ("fixed", "otsu", "adaptive"):
        b = B.binarize(img, m)
        assert b.dtype == np.uint8 and set(np.unique(b)) <= {0, 1}
    assert B.binarize(img, "fixed", t=30).sum() == 0
    try:
        B.binarize(img, "nope")
    except ValueError:
        return
    raise AssertionError


if __name__ == "__main__":
    n = 0
    for k, v in sorted(globals().items()):
        if k.startswith("test_") and callable(v):
            v(); print("OK  ", k); n += 1
    print(f"\n{n} test geçti")
