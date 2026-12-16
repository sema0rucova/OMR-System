"""Kenar tespiti testleri.  Çalıştırma (proje klasöründen):  python -m tests.test_edges

Not: scipy'ı sadece bu testte, kendi kodumuzu bağımsız bir yöntemle doğrulamak için kullanıyoruz.
"""
import numpy as np
from scipy import ndimage as ndi          # sadece doğrulama için
from src import edges as E


def _step(h=10, w=10, col=5, lo=20.0, hi=220.0):
    img = np.full((h, w), lo); img[:, col:] = hi
    return img


def test_sobel_matches_scipy():
    img = np.random.RandomState(1).rand(23, 31) * 255
    gx, gy = E.sobel_gradients(img, "replicate")
    # scipy.correlate ile Sobel maskesi: aynı işaret kuralı (artış pozitif)
    rx = ndi.correlate(img, E.SOBEL_X, mode="nearest")
    ry = ndi.correlate(img, E.SOBEL_Y, mode="nearest")
    assert np.allclose(gx, rx) and np.allclose(gy, ry)


def test_vertical_edge_hand_computed():
    """Düşey kenar: soldan sağa 20 -> 220. Kenardaki piksellerde Gx = 4*200 = 800, Gy = 0."""
    gx, gy, mag, ang = E.sobel(_step())
    assert np.allclose(gx[:, 4], 800) and np.allclose(gx[:, 5], 800)
    assert np.allclose(gx[:, :4], 0) and np.allclose(gx[:, 6:], 0)
    assert np.allclose(gy, 0)
    assert np.allclose(mag[:, 4], 800)
    assert np.allclose(ang[:, 4], 0.0)                 # gradyan sağa bakar


def test_horizontal_edge_direction():
    """Yatay kenar (üst koyu, alt açık): Gy pozitif, yön +90° (görüntüde aşağı)."""
    img = _step().T                                    # şimdi üst 20, alt 220
    gx, gy, mag, ang = E.sobel(img)
    assert np.allclose(gx, 0) and np.allclose(gy[4], 800)
    assert np.allclose(ang[4], np.pi / 2)


def test_opposite_edge_direction():
    """Sağdan sola doğru artan (açıktan koyuya) bir kenarda yön 180° (π) çıkmalı."""
    img = _step()[:, ::-1].copy()
    _, _, _, ang = E.sobel(img)
    assert np.allclose(np.abs(ang[:, 4]), np.pi)


def test_diagonal_direction():
    """Çapraz rampa: x ve y birlikte artıyor, gradyan 45° olmalı (Gx = Gy)."""
    yy, xx = np.mgrid[0:12, 0:12].astype(float)
    img = (xx + yy) * 10
    gx, gy, mag, ang = E.sobel(img)
    assert np.allclose(gx[3:-3, 3:-3], gy[3:-3, 3:-3])
    assert np.allclose(ang[3:-3, 3:-3], np.pi / 4)


def test_constant_image_no_edges():
    img = np.full((9, 9), 123.0)
    gx, gy, mag, ang = E.sobel(img)
    assert mag.max() == 0
    assert E.threshold_edges(mag).sum() == 0           # Otsu da sahte kenar üretmemeli


def test_magnitude_is_rotation_invariant():
    img = np.random.RandomState(2).rand(15, 15) * 255
    m1 = E.sobel(img)[2]
    m2 = E.sobel(img.T.copy())[2]                      # transpoze: Gx<->Gy
    assert np.allclose(m1, m2.T)


def test_otsu_two_clusters():
    v = np.concatenate([np.full(500, 10.0), np.full(500, 200.0)])
    t = E.otsu_threshold(v)
    assert 10 < t < 200
    # gürültülü iki küme
    rs = np.random.RandomState(3)
    v = np.concatenate([rs.normal(30, 5, 4000), rs.normal(180, 10, 1000)])
    t = E.otsu_threshold(v)
    assert 50 < t < 150, t


def test_threshold_modes():
    mag = np.array([[0, 10, 20], [30, 40, 50]], dtype=float)
    assert E.threshold_edges(mag, 25).tolist() == [[0, 0, 0], [1, 1, 1]]
    assert E.threshold_edges(mag, 0.5, relative=True).tolist() == [[0, 0, 0], [1, 1, 1]]
    assert E.threshold_edges(mag, 25).dtype == np.uint8


def test_nms_thins_edge():
    """Yumuşak (rampa) kenar birkaç piksel kalın; NMS her satırda onu 1 piksele indirmeli."""
    img = np.tile(np.array([0, 0, 0, 40, 100, 160, 200, 200, 200, 200], float), (8, 1))
    _, _, mag, ang = E.sobel(img)
    before = (mag > 0.5 * mag.max()).sum(axis=1)
    thin = E.non_max_suppression(mag, ang)
    after = (thin > 0).sum(axis=1)
    assert before.min() >= 2 and (after == 1).all()
    assert np.argmax(thin[3]) == np.argmax(mag[3])     # en güçlü piksel korunuyor


def test_edge_map_on_synthetic_sheet():
    """Beyaz zeminde koyu bir dikdörtgen: kenar haritası dikdörtgenin çevresinde olmalı."""
    img = np.full((60, 80), 230.0); img[15:45, 20:60] = 40.0
    b, mag, thr = E.edge_map(img, sigma=1.0)
    assert b.dtype == np.uint8 and set(np.unique(b)) <= {0, 1}
    assert b[30, 40] == 0                               # iç düz bölge
    assert b[5, 5] == 0                                 # dış düz bölge
    assert b[15, 40] == 1 and b[44, 40] == 1 and b[30, 20] == 1 and b[30, 59] == 1
    bn, _, _ = E.edge_map(img, sigma=1.0, nms=True)
    assert 0 < bn.sum() < b.sum()                       # NMS kenarı daha ince yapıyor


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t(); print("OK  ", t.__name__)
    print(f"\n{len(tests)} test geçti")
