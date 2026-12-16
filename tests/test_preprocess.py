"""Ön işleme testleri.  Çalıştırma (proje klasöründen):  python -m tests.test_preprocess

Not: scipy'ı sadece bu testte, kendi kodumuzu bağımsız bir yöntemle doğrulamak için kullanıyoruz.
Asıl kod (src/preprocess.py) scipy kullanmıyor.
"""
import time
import numpy as np
from src import preprocess as P


def test_gray_weights():
    red = np.array([[[255, 0, 0]]]); green = np.array([[[0, 255, 0]]]); white = np.array([[[255, 255, 255]]])
    assert abs(P.rgb_to_gray(red)[0, 0] - 76.245) < 1e-9
    assert abs(P.rgb_to_gray(green)[0, 0] - 149.685) < 1e-9
    assert abs(P.rgb_to_gray(white)[0, 0] - 255.0) < 1e-9          # beyaz beyaz kalmalı


def test_identity_kernel():
    img = np.random.RandomState(0).rand(7, 9) * 255
    k = np.zeros((3, 3)); k[1, 1] = 1
    assert np.allclose(P.convolve2d(img, k), img)


def test_hand_computed():
    """3x3 görüntü, 3x3 kernel; ortadaki pikseli elle hesapladık."""
    img = np.array([[1, 2, 3], [4, 5, 6], [7, 8, 9]], dtype=float)
    k = np.array([[0, 1, 0], [1, 0, -1], [0, -1, 0]], dtype=float)
    out = P.convolve2d(img, k, "zero")
    # Çevrilmiş kernel: [[0,-1,0],[-1,0,1],[0,1,0]]
    # orta = -2 -4 +6 +8 = 8
    assert out[1, 1] == 8
    # sol üst köşe (zero padding): üst ve sol komşu görüntünün dışında, yani 0
    # -0 -0 +img(0,1) +img(1,0) = 2 + 4 = 6
    assert out[0, 0] == 6


def test_sobel_sign_and_replicate():
    """Soldan sağa artan görüntüde Gx pozitif olmalı (kenar yönü doğru çıkıyor mu?)."""
    img = np.tile(np.arange(10, dtype=float) * 10, (6, 1))          # 0,10,...,90
    gx = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=float)
    # convolution kernel'i çevirdiği için Sobel'i çevrilmiş vermemiz gerekiyor:
    out = P.convolve2d(img, gx[::-1, ::-1], "replicate")
    assert np.all(out[:, 1:-1] == 80)                                # 4*(20)=80 her yerde
    assert np.all(out[:, 0] == 40) and np.all(out[:, -1] == 40)      # replicate kenarında değer yarıya düşüyor


def test_constant_image_padding():
    img = np.full((8, 8), 100.0)
    box = np.ones((5, 5)) / 25
    assert np.allclose(P.convolve2d(img, box, "replicate"), 100)     # replicate: değişmiyor
    z = P.convolve2d(img, box, "zero")
    assert z[4, 4] == 100 and z[0, 0] < 100                          # zero: kenar kararıyor


def test_against_scipy():
    from scipy import ndimage
    rs = np.random.RandomState(1)
    img = rs.rand(40, 53) * 255
    for shape in [(3, 3), (5, 5), (1, 7), (7, 1), (5, 3)]:
        k = rs.rand(*shape)                                          # simetrik olmayan bir kernel
        ours_z = P.convolve2d(img, k, "zero")
        ours_r = P.convolve2d(img, k, "replicate")
        assert np.allclose(ours_z, ndimage.convolve(img, k, mode="constant", cval=0.0))
        assert np.allclose(ours_r, ndimage.convolve(img, k, mode="nearest"))


def test_gaussian_kernel():
    g = P.gaussian_kernel(7, 1.5)
    assert abs(g.sum() - 1) < 1e-12
    assert np.allclose(g, g.T) and np.allclose(g, g[::-1, ::-1])      # simetrik
    assert g.argmax() == 24                                           # merkez (3*7+3)
    assert np.allclose(g, np.outer(P.gaussian_kernel_1d(7, 1.5), P.gaussian_kernel_1d(7, 1.5)))


def test_separable_equals_2d():
    img = np.random.RandomState(2).rand(50, 60) * 255
    for sigma in (0.8, 1.5, 3.0):
        a = P.gaussian_blur(img, sigma, separable=True)
        b = P.gaussian_blur(img, sigma, separable=False)
        assert np.allclose(a, b, atol=1e-9)


def test_blur_preserves_brightness_and_smooths():
    img = np.random.RandomState(3).rand(60, 60) * 255
    out = P.gaussian_blur(img, 2.0)
    assert abs(out.mean() - img.mean()) < 3                           # ortalama parlaklık korunuyor
    assert out.std() < img.std() / 2                                  # gürültü belirgin şekilde azalıyor


def test_shrink():
    img = np.arange(16, dtype=float).reshape(4, 4)
    s = P.shrink(img, 2)
    assert s.shape == (2, 2) and s[0, 0] == (0 + 1 + 4 + 5) / 4


def test_real_photo():
    t = time.time()
    gray = P.load_gray("data/photos/sheetA_flat.jpg")
    t_load = time.time() - t
    assert gray.ndim == 2 and gray.shape == (4032, 3024) and 0 <= gray.min() and gray.max() <= 255
    t = time.time(); blur = P.gaussian_blur(gray, 2.0); t_blur = time.time() - t
    assert blur.shape == gray.shape
    print(f"   gerçek foto {gray.shape}: yükleme {t_load:.1f} sn, blur(σ=2) {t_blur:.1f} sn")


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t(); print("OK  ", t.__name__)
    print(f"\n{len(tests)} test geçti")
