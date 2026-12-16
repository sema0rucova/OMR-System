"""Kontur ve geometri testleri. Çalıştırma: python -m tests.test_contours
scipy'ı sadece sonucu bağımsız bir yolla doğrulamak için burada kullanıyoruz, src/ içinde yok."""
import itertools

import numpy as np
from scipy import ndimage
from scipy.spatial import ConvexHull

from src import contours as K


def same_partition(a, b):
    """İki etiketleme aynı bölümlemeyi veriyor mu? (etiket numaraları farklı olabilir)"""
    pairs = set(zip(a.ravel().tolist(), b.ravel().tolist()))
    return len({p[0] for p in pairs}) == len(pairs) == len({p[1] for p in pairs})


def test_label_known_shapes_8_vs_4():
    b = np.zeros((8, 8), np.uint8)
    b[1, 1] = b[2, 2] = b[3, 3] = 1          # çapraz çizgi
    b[6, 6] = 1
    l8, n8 = K.label_components(b, 8)
    l4, n4 = K.label_components(b, 4)
    assert n8 == 2 and n4 == 4
    assert l8[1, 1] == l8[3, 3] != l8[6, 6] and l8[0, 0] == 0


def test_label_matches_scipy_random():
    rng = np.random.RandomState(1)
    for dens in (0.1, 0.3, 0.5):
        b = (rng.rand(40, 50) < dens).astype(np.uint8)
        for conn, st in ((8, np.ones((3, 3))), (4, None)):
            ours, n = K.label_components(b, conn)
            ref, nref = ndimage.label(b, structure=st)
            assert n == nref and same_partition(ours, ref)
            assert (ours > 0).tolist() == (b > 0).tolist()


def test_label_empty_and_full():
    l, n = K.label_components(np.zeros((5, 5), np.uint8))
    assert n == 0 and l.sum() == 0
    l, n = K.label_components(np.ones((5, 5), np.uint8))
    assert n == 1 and (l == 1).all()


def test_sizes_and_largest():
    b = np.zeros((10, 10), np.uint8)
    b[0, :5] = 1; b[5, 5:7] = 1; b[9, 9] = 1
    l, n = K.label_components(b)
    s = K.component_sizes(l, n)
    assert s[1:].tolist() == [5, 2, 1] and s[0] == 100 - 8
    assert K.largest_components(l, n, 2) == [1, 2]
    assert K.component_points(l, 2).tolist() == [[5.0, 5.0], [6.0, 5.0]]


def hull_set(h):
    return {tuple(np.round(p, 9)) for p in h}


def test_hull_matches_scipy():
    rng = np.random.RandomState(2)
    for _ in range(20):
        pts = rng.rand(rng.randint(5, 80), 2) * 100
        ours = K.convex_hull(pts)
        ref = pts[ConvexHull(pts).vertices]
        assert hull_set(ours) == hull_set(ref)
        assert abs(K.polygon_area(ours) - ConvexHull(pts).volume) < 1e-6 and K.polygon_area(ours) > 0


def test_hull_degenerate():
    sq = np.array([[0, 0], [4, 0], [4, 4], [0, 4], [2, 2], [2, 0], [4, 2], [1, 1], [0, 0]], float)
    assert hull_set(K.convex_hull(sq)) == {(0.0, 0.0), (4.0, 0.0), (4.0, 4.0), (0.0, 4.0)}     # içteki ve aynı doğru üstündeki noktalar elenmiş
    assert len(K.convex_hull(np.array([[1.0, 1.0], [1.0, 1.0]]))) == 1
    assert len(K.convex_hull(np.array([[0.0, 0.0], [1.0, 1.0], [2.0, 2.0]]))) == 2             # hepsi aynı doğru üzerinde


def test_polygon_area_sign():
    ccw = np.array([[0, 0], [2, 0], [2, 1], [0, 1]], float)
    assert K.polygon_area(ccw) == 2.0 and K.polygon_area(ccw[::-1]) == -2.0


def brute_best(h):
    return max(abs(K.polygon_area(h[list(c)])) for c in itertools.combinations(range(len(h)), 4))


def test_best_quad_matches_bruteforce():
    rng = np.random.RandomState(3)
    for _ in range(25):
        pts = rng.rand(30, 2) * 100
        h = K.convex_hull(pts)
        if len(h) < 4:
            continue
        q = K.best_quadrilateral(h)
        assert abs(abs(K.polygon_area(q)) - brute_best(h)) < 1e-8, (len(h))
        assert all(tuple(p) in hull_set(h) or any(np.allclose(p, x) for x in h) for p in q)


def test_best_quad_ignores_spurious_vertices():
    quad = np.array([[10, 10], [90, 12], [88, 95], [8, 90]], float)
    extra = np.array([[50, 9.5], [89.5, 55], [48, 93.5], [9, 50]], float)     # kenarlardan hafifçe taşan 4 nokta
    h = K.convex_hull(np.vstack([quad, extra]))
    q = K.best_quadrilateral(h)
    assert len(h) >= 6
    assert abs(K.polygon_area(q)) >= abs(K.polygon_area(quad)) - 1e-9           # en az gerçek dörtgen kadar alan
    assert len(K.best_quadrilateral(quad)) == 4


def test_best_quad_needs_4():
    try:
        K.best_quadrilateral(np.array([[0, 0], [1, 0], [0, 1]], float))
    except ValueError:
        return
    raise AssertionError("3 köşede ValueError beklenir")


def test_order_corners_any_input_order():
    tl, tr, br, bl = np.array([[20, 30], [200, 10], [220, 300], [10, 280]], float)
    want = np.array([tl, tr, br, bl])
    # girdi dörtgenin çevre sırasında olmalı: döngüsel kaydırmalar ve ters yön
    cyc = [want[[(i + s) % 4 for i in range(4)]] for s in range(4)]
    for c in cyc + [x[::-1] for x in cyc]:
        assert np.allclose(K.order_corners(c), want)


def test_order_corners_rotated_paper():
    th = np.deg2rad(30)
    R = np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])
    base = np.array([[-50, -80], [50, -80], [50, 80], [-50, 80]], float) @ R.T + 200
    q = K.order_corners(base[[2, 3, 0, 1]])
    assert np.argmin(q[:, 0] + q[:, 1]) == 0                      # TL = x+y en küçük
    assert K.polygon_area(q) > 0                                  # ekranda saat yönü


def test_fit_line_directions():
    rng = np.random.RandomState(4)
    for ang in (0, 30, 90, 135, 179):
        t = np.deg2rad(ang)
        d = np.array([np.cos(t), np.sin(t)])
        n_true = np.array([-d[1], d[0]])
        s = rng.rand(200) * 100
        pts = np.array([50.0, 40.0]) + np.outer(s, d) + rng.randn(200, 1) * 0.0 * n_true
        n, c = K.fit_line(pts)
        assert abs(abs(n @ n_true) - 1) < 1e-9
        assert np.abs(pts @ n - c).max() < 1e-9


def test_fit_line_robust_outliers():
    rng = np.random.RandomState(5)
    x = rng.rand(300) * 100
    pts = np.column_stack([x, 0.3 * x + 10 + rng.randn(300) * 0.3])
    pts = np.vstack([pts, [[50, 80], [20, 90], [70, 0], [10, 70], [90, 5]]])
    n, c = K.fit_line_robust(pts, tol=1.5)
    n0, c0 = K.fit_line(pts)
    true_n = np.array([-0.3, 1.0]) / np.hypot(0.3, 1.0)
    err = lambda nn: np.degrees(np.arccos(min(1.0, abs(nn @ true_n))))
    assert err(n) < 0.3 and err(n) <= err(n0)


def test_intersect_lines():
    p = K.intersect_lines((np.array([1.0, 0.0]), 3.0), (np.array([0.0, 1.0]), -2.0))
    assert np.allclose(p, [3.0, -2.0])
    n1 = np.array([1.0, 1.0]) / np.sqrt(2); n2 = np.array([1.0, -1.0]) / np.sqrt(2)
    assert np.allclose(K.intersect_lines((n1, 4 / np.sqrt(2)), (n2, 0.0)), [2.0, 2.0])
    try:
        K.intersect_lines((np.array([1.0, 0.0]), 1.0), (np.array([1.0, 0.0]), 5.0))
    except ValueError:
        return
    raise AssertionError("paralel doğrularda ValueError beklenir")


def test_point_segment_distance():
    d, t = K.point_segment_distance(np.array([[5.0, 3.0], [-4.0, 0.0], [12.0, 0.0]]), (0, 0), (10, 0))
    assert np.allclose(d, [3.0, 4.0, 2.0]) and np.allclose(t, [0.5, -0.4, 1.2])


if __name__ == "__main__":
    n = 0
    for k, v in sorted(globals().items()):
        if k.startswith("test_") and callable(v):
            v(); print("OK  ", k); n += 1
    print(f"\n{n} test geçti")
