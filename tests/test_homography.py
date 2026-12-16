"""Homografi testleri.  Çalıştırma (proje klasöründen):  python -m tests.test_homography

Not: numpy.linalg'i sadece bu testte, kendi kodumuzu bağımsız bir yöntemle doğrulamak için kullanıyoruz.
"""
import numpy as np
from src import config as C
from src import homography as Hm


def _rand_quad(rs, w=960, h=1280):
    """Eğik duran, dışbükey, rastgele bir kâğıt dörtgeni üretir (TL, TR, BR, BL)."""
    cx, cy = w / 2, h / 2
    pts = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        pts.append([cx + sx * rs.uniform(0.28, 0.42) * w, cy + sy * rs.uniform(0.28, 0.42) * h])
    return np.array(pts)


def test_target_corners():
    t = Hm.target_corners()
    assert t.tolist() == [[0, 0], [C.WARP_W - 1, 0], [C.WARP_W - 1, C.WARP_H - 1], [0, C.WARP_H - 1]]
    assert Hm.target_corners(100, 50).tolist() == [[0, 0], [99, 0], [99, 49], [0, 49]]


def test_solver_matches_numpy():
    rs = np.random.RandomState(0)
    for n in (3, 6, 8):
        for _ in range(20):
            A = rs.randn(n, n); b = rs.randn(n)
            assert np.allclose(Hm.solve_linear(A, b), np.linalg.solve(A, b), atol=1e-9)


def test_solver_needs_pivoting():
    A = np.array([[0.0, 2.0], [3.0, 1.0]])                 # sol üst 0: pivotlama olmasaydı sıfıra bölme hatası olurdu
    assert np.allclose(Hm.solve_linear(A, [4.0, 5.0]), [1.0, 2.0])
    A = np.array([[1e-14, 1.0], [1.0, 1.0]])               # çok küçük pivot
    assert np.allclose(Hm.solve_linear(A, [1.0, 2.0]), np.linalg.solve(A, [1.0, 2.0]), atol=1e-9)


def test_solver_singular_raises():
    try:
        Hm.solve_linear([[1.0, 2.0], [2.0, 4.0]], [1.0, 2.0])
    except ValueError:
        return
    raise AssertionError("tekil sistem için hata beklenirdi")


def test_solver_does_not_modify_inputs():
    A = np.array([[2.0, 1.0], [1.0, 3.0]]); b = np.array([1.0, 2.0])
    A0, b0 = A.copy(), b.copy()
    Hm.solve_linear(A, b)
    assert np.array_equal(A, A0) and np.array_equal(b, b0)


def test_identity_and_translation_by_hand():
    sq = np.array([[0, 0], [10, 0], [10, 10], [0, 10]], float)
    H = Hm.compute_homography(sq, sq)
    assert np.allclose(H, np.eye(3), atol=1e-12)
    H = Hm.compute_homography(sq, sq + [5, -3])            # elle hesapladık: sadece öteleme
    assert np.allclose(H, [[1, 0, 5], [0, 1, -3], [0, 0, 1]], atol=1e-10)
    H = Hm.compute_homography(sq, 2 * sq)                  # elle hesapladık: 2 kat büyütme
    assert np.allclose(H, [[2, 0, 0], [0, 2, 0], [0, 0, 1]], atol=1e-10)


def test_dlt_system_structure():
    """Sistemin her satırı elle kurduğumuz denklemle aynı olmalı ve H'nin gerçek değerleri sistemi sağlamalı."""
    src = np.array([[1.0, 2.0], [5.0, 1.0], [6.0, 7.0], [0.0, 5.0]])
    Htrue = np.array([[1.1, 0.1, 3.0], [-0.05, 0.9, 2.0], [0.002, 0.001, 1.0]])
    dst = Hm.apply_homography(Htrue, src)
    A, b = Hm.build_dlt_system(src, dst)
    assert A.shape == (8, 8) and b.shape == (8,)
    x, y = src[0]; u, v = dst[0]
    assert np.allclose(A[0], [x, y, 1, 0, 0, 0, -x * u, -y * u]) and b[0] == u
    assert np.allclose(A[1], [0, 0, 0, x, y, 1, -x * v, -y * v]) and b[1] == v
    h = np.append(Htrue.ravel()[:8], [])
    assert np.allclose(A @ h, b, atol=1e-9)


def test_recovers_known_homography():
    """Bilinen bir H ile köşeleri dönüştür, H'yi geri bul; ek 30 noktada da uyuşmalı (köşelerden bağımsız bir kontrol)."""
    rs = np.random.RandomState(1)
    tc = Hm.target_corners()
    for _ in range(200):
        quad = _rand_quad(rs)
        H = Hm.compute_homography(quad, tc)                # fotoğraftan düz sayfaya
        assert Hm.reprojection_error(H, quad, tc).max() < 1e-8
        # kâğıdın içinden rastgele noktalar: H'nin tersiyle geri dönüyor
        Hi = Hm.invert_homography(H)
        pts = tc[0] + rs.rand(30, 2) * (tc[2] - tc[0])
        back = Hm.apply_homography(H, Hm.apply_homography(Hi, pts))
        assert np.abs(back - pts).max() < 1e-7


def test_matches_numpy_reference():
    """Aynı sistemi np.linalg.solve ile çözüp sonuçları karşılaştırır."""
    rs = np.random.RandomState(2)
    tc = Hm.target_corners()
    for _ in range(50):
        quad = _rand_quad(rs)
        A, b = Hm.build_dlt_system(quad, tc)
        ref = np.append(np.linalg.solve(A, b), 1.0).reshape(3, 3)
        H = Hm.compute_homography(quad, tc, normalize=False)
        assert np.allclose(H, ref, rtol=1e-6, atol=1e-9)


def test_normalize_same_result():
    rs = np.random.RandomState(3)
    tc = Hm.target_corners()
    for _ in range(50):
        quad = _rand_quad(rs)
        a = Hm.compute_homography(quad, tc, normalize=True)
        b = Hm.compute_homography(quad, tc, normalize=False)
        assert np.abs(Hm.apply_homography(a, quad) - Hm.apply_homography(b, quad)).max() < 1e-6


def test_invert():
    rs = np.random.RandomState(4)
    for _ in range(50):
        H = Hm.compute_homography(_rand_quad(rs), Hm.target_corners())
        P = H @ Hm.invert_homography(H)
        assert np.allclose(P / P[2, 2], np.eye(3), atol=1e-9)
        assert np.allclose(Hm.invert_homography(H), np.linalg.inv(H) / np.linalg.inv(H)[2, 2], atol=1e-9)


def test_homography_preserves_lines_not_parallels():
    """Doğru üstündeki noktalar doğru üstünde kalır (homografinin tanımı); paralel çizgiler eğik çekimde paralel kalmaz."""
    quad = np.array([[200, 100], [700, 100], [900, 1100], [0, 1100]], float)   # yamuk (üstü dar)
    H = Hm.compute_homography(Hm.target_corners(), quad)                        # düz sayfadan fotoğrafa
    p = np.array([[0, 0], [300, 400], [600, 800]], float)                       # düz bir doğru üzerinde
    q = Hm.apply_homography(H, p)
    cross = (q[1, 0] - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[1, 1] - q[0, 1]) * (q[2, 0] - q[0, 0])
    assert abs(cross) < 1e-6
    left = Hm.apply_homography(H, np.array([[0, 0], [0, 1099]]))
    right = Hm.apply_homography(H, np.array([[849, 0], [849, 1099]]))
    dl, dr = left[1] - left[0], right[1] - right[0]
    assert abs(dl[0] * dr[1] - dl[1] * dr[0]) > 1e-3                            # artık paralel değil


def test_degenerate_corners_raise():
    tc = Hm.target_corners()
    for bad in (np.array([[0, 0], [1, 1], [2, 2], [5, 0]], float),             # 3 nokta aynı doğru üzerinde
                np.zeros((4, 2))):                                             # hepsi aynı nokta
        try:
            Hm.compute_homography(bad, tc)
        except ValueError:
            continue
        raise AssertionError("dejenere köşeler için hata beklenirdi")


def test_bad_shape_raises():
    try:
        Hm.compute_homography(np.zeros((3, 2)), np.zeros((3, 2)))
    except ValueError:
        return
    raise AssertionError("(3,2) girişi reddedilmeli")


def test_convex_quad_check():
    quad = np.array([[100, 100], [800, 120], [780, 1000], [90, 980]], float)
    assert Hm.is_convex_quad(quad)
    assert Hm.is_convex_quad(quad[::-1])                                       # ters yön de geçerli bir çokgen
    assert not Hm.is_convex_quad(quad[[0, 2, 1, 3]])                           # çapraz sıra
    concave = np.array([[0, 0], [10, 0], [2, 2], [0, 10]], float)              # içe çökük
    assert not Hm.is_convex_quad(concave)


def test_corner_order_rotation_rotates_page():
    """Köşe sırası 1 kaydırılırsa H yine geçerli çıkıyor ama sayfa 90° dönmüş oluyor. Reprojection hatası bunu yakalamıyor,
    o yüzden köşe sırasını ayrıca doğrulamak gerekiyor (köşe sırası her yerde TL, TR, BR, BL)."""
    quad = np.array([[100, 100], [800, 120], [780, 1000], [90, 980]], float)
    tc = Hm.target_corners()
    H0 = Hm.compute_homography(quad, tc)
    H1 = Hm.compute_homography(np.roll(quad, -1, axis=0), tc)
    assert Hm.reprojection_error(H1, np.roll(quad, -1, axis=0), tc).max() < 1e-8   # hata yokmuş gibi görünüyor
    assert np.abs(Hm.apply_homography(H0, quad[0]) - Hm.apply_homography(H1, quad[0])).max() > 100


def test_affine_exact_for_affine_only():
    src = np.array([[0, 0], [10, 0], [10, 10]], float)
    dst = src @ np.array([[2, 0.5], [-0.3, 1.5]]).T + [4, 7]
    A = Hm.compute_affine(np.vstack([src, [0, 10]]), np.vstack([dst, [0, 0]]))
    assert np.allclose(Hm.apply_homography(A, src), dst, atol=1e-9)


def test_speed():
    import time
    tc = Hm.target_corners(); quad = _rand_quad(np.random.RandomState(5))
    t = time.time()
    for _ in range(200):
        Hm.compute_homography(quad, tc)
    per = (time.time() - t) / 200
    assert per < 0.01, per


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t(); print("OK  ", t.__name__)
    print(f"\n{len(tests)} test geçti")
