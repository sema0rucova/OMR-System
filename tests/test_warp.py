"""Warping (#21 ters eşleme) testleri.  Çalıştırma (proje klasöründen):  python -m tests.test_warp

NOT: numpy.linalg SADECE bu testte, kodumuzu bağımsız bir yöntemle doğrulamak için kullanılır.
"""
import time
import numpy as np
from src import config as C
from src import homography as Hm
from src import warp as W

QUAD = np.array([[300, 120], [720, 200], [900, 1150], [60, 1050]], float)       # güçlü eğik, 960x1280 fotoğraf


def test_output_grid():
    gx, gy = W.output_grid(5, 3)
    assert gx.shape == (3, 5) and gy.shape == (3, 5)
    assert gx[0].tolist() == [0, 1, 2, 3, 4] and gy[:, 0].tolist() == [0, 1, 2]
    gx, gy = W.output_grid()
    assert gx.shape == (C.WARP_H, C.WARP_W)


def test_identity_homography_gives_grid():
    mx, my = W.inverse_map(np.eye(3), 7, 4)
    gx, gy = W.output_grid(7, 4)
    assert np.allclose(mx, gx) and np.allclose(my, gy)


def test_translation_by_hand():
    """Kaynak -> çıktı: (+5, -3) öteleme. Çıktı (x,y) pikseli kaynakta (x-5, y+3)'ten gelmeli."""
    H = np.array([[1, 0, 5], [0, 1, -3], [0, 0, 1.0]])
    mx, my = W.inverse_map(H, 6, 6)
    gx, gy = W.output_grid(6, 6)
    assert np.allclose(mx, gx - 5) and np.allclose(my, gy + 3)


def test_scale_by_hand():
    """Kaynak -> çıktı 2 kat büyütme: çıktı (10, 6) pikseli kaynakta (5, 3)."""
    H = np.array([[2, 0, 0], [0, 2, 0], [0, 0, 1.0]])
    mx, my = W.inverse_map(H, 20, 12)
    assert mx[6, 10] == 5.0 and my[6, 10] == 3.0


def test_rotation_by_hand():
    """Kaynak -> çıktı 90° (x,y) -> (-y, x) + öteleme: çıktı (x,y) kaynakta (y_k, ...) vs. elle kontrol."""
    H = np.array([[0, -1, 9], [1, 0, 0], [0, 0, 1.0]])                           # (sx,sy) -> (9-sy, sx)
    mx, my = W.inverse_map(H, 10, 10)
    # çıktı (x=2, y=7): 9-sy = 2 -> sy = 7 ; sx = 7  -> kaynak (7, 7)
    assert np.isclose(mx[7, 2], 7) and np.isclose(my[7, 2], 7)
    # çıktı (x=0, y=3): sy = 9, sx = 3
    assert np.isclose(mx[3, 0], 3) and np.isclose(my[3, 0], 9)


def test_corners_map_to_photo_corners():
    """Çıktının 4 köşe pikseli, fotoğraftaki 4 köşeye gitmeli (en önemli doğruluk testi)."""
    mx, my, H = W.inverse_map_from_corners(QUAD)
    h, w = C.WARP_H, C.WARP_W
    got = np.array([[mx[0, 0], my[0, 0]], [mx[0, w - 1], my[0, w - 1]],
                    [mx[h - 1, w - 1], my[h - 1, w - 1]], [mx[h - 1, 0], my[h - 1, 0]]])
    assert np.abs(got - QUAD).max() < 1e-8


def test_forward_inverse_consistency():
    """H ile ileri götürülen kaynak koordinatı, çıktı piksel koordinatını geri vermeli (tüm sayfa)."""
    mx, my, H = W.inverse_map_from_corners(QUAD, 120, 160)
    pts = np.c_[mx.ravel(), my.ravel()]
    back = Hm.apply_homography(H, pts)
    gx, gy = W.output_grid(120, 160)
    assert np.abs(back[:, 0] - gx.ravel()).max() < 1e-6 and np.abs(back[:, 1] - gy.ravel()).max() < 1e-6


def test_matches_numpy_inverse():
    """H⁻¹ yerine np.linalg.inv ile ve piksel piksel (yavaş yol) hesaplanan sonuçla karşılaştır."""
    H = Hm.compute_homography(QUAD, Hm.target_corners(60, 80))
    mx, my = W.inverse_map(H, 60, 80)
    Hi = np.linalg.inv(H)
    for (x, y) in [(0, 0), (59, 0), (59, 79), (0, 79), (30, 40), (7, 63), (51, 12)]:
        q = Hi @ np.array([x, y, 1.0])
        assert np.allclose([mx[y, x], my[y, x]], q[:2] / q[2], atol=1e-7)


def test_straight_lines_stay_straight():
    """Çıktıdaki düz bir doğru (örn. 3. satır) kaynakta da düz bir doğrudur (homografi özelliği)."""
    mx, my, _ = W.inverse_map_from_corners(QUAD, 100, 130)
    for row in (0, 40, 129):
        p0 = np.array([mx[row, 0], my[row, 0]]); p1 = np.array([mx[row, 99], my[row, 99]])
        d = p1 - p0
        for x in (10, 50, 80):
            r = np.array([mx[row, x], my[row, x]]) - p0
            assert abs(d[0] * r[1] - d[1] * r[0]) / np.hypot(*d) < 1e-6


def test_perspective_nonuniform_spacing():
    """Eğik çekimde eşit aralıklı çıktı pikselleri kaynakta eşit aralıklı OLMAZ (perspektif); düz çekimde olur."""
    mx, my, _ = W.inverse_map_from_corners(QUAD, 100, 130)
    d = np.hypot(np.diff(mx[0]), np.diff(my[0]))                                 # üst satırda komşu adım uzunlukları
    assert d.max() / d.min() > 1.02
    flat = np.array([[100, 100], [700, 100], [700, 900], [100, 900]], float)     # tam dikdörtgen
    mx, my, _ = W.inverse_map_from_corners(flat, 100, 130)
    d = np.hypot(np.diff(mx[0]), np.diff(my[0]))
    assert d.max() / d.min() < 1 + 1e-9


def test_in_bounds():
    mx = np.array([[-0.1, 0.0, 9.0, 9.5, np.nan]]); my = np.zeros((1, 5))
    assert W.in_bounds(mx, my, 10, 5).tolist() == [[False, True, True, False, False]]


def test_quad_outside_photo_reports_invalid():
    """Köşeler fotoğraf dışındaysa o pikseller in_bounds=False olmalı."""
    quad = np.array([[-200, 50], [500, 50], [500, 700], [-200, 700]], float)      # sol tarafı taşıyor
    mx, my, _ = W.inverse_map_from_corners(quad, 100, 130)
    ib = W.in_bounds(mx, my, 960, 1280)
    assert not ib.all() and ib.any()
    assert not ib[:, 0].any() and ib[:, -1].all()


def test_degenerate_w_marks_nan():
    """Çıktının bir kısmı 'sonsuzdan' / kameranın arkasından geliyorsa (w işareti değişir) o pikseller NaN olmalı, program çökmemeli."""
    Hd = np.array([[1.0, 0, 0], [0, 1.0, 0], [-0.02, 0, 1.0]])                      # H⁻¹: w = 1 - 0.02 x  (x=50'de 0, sonrası negatif)
    mx, my = W.inverse_map(np.linalg.inv(Hd), 80, 10)                               # inverse_map içeride H'yi tersler -> Hd
    assert not np.isnan(mx[:, :49]).any()                                           # w > 0 bölgesi geçerli
    assert np.isnan(mx[:, 50:]).all() and np.isnan(my[:, 50:]).all()                # w <= 0 bölgesi geçersiz


def test_local_scale():
    H = np.array([[2, 0, 0], [0, 2, 0], [0, 0, 1.0]])                              # 2 kat büyütme -> ölçek 0.5
    mx, my = W.inverse_map(H, 40, 30)
    s = W.local_scale(mx, my)
    assert np.allclose(s, 0.5)
    mx, my, _ = W.inverse_map_from_corners(QUAD)
    s = W.local_scale(mx, my)
    assert s.min() > 0 and np.isfinite(s).all()


def test_full_size_runtime():
    t = time.time()
    mx, my, _ = W.inverse_map_from_corners(QUAD)
    dt = time.time() - t
    assert mx.shape == (C.WARP_H, C.WARP_W) and not np.isnan(mx).any()
    assert dt < 2.0, dt


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t(); print("OK  ", t.__name__)
    print(f"\n{len(tests)} test geçti")
