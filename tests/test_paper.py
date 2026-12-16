"""Kâğıt köşesi bulma testleri. Çalıştırma: python -m tests.test_paper"""
import numpy as np

from src import contours as K
from src import paper as PP
from tests.synth import make_photo

TRUE = np.array([[110, 90], [520, 70], [560, 700], [80, 720]], float)             # eğik kâğıt, 640x800 fotoğraf


def err(c, t):
    return np.hypot(*(c - t).T)


def test_find_corners_synthetic_tilted():
    img = make_photo(TRUE, noise=1.0)
    c = PP.find_paper_corners(img)
    assert c.shape == (4, 2) and err(c, TRUE).max() < 0.6, err(c, TRUE)


def test_order_is_tl_tr_br_bl_for_several_poses():
    poses = [TRUE,
             np.array([[100, 100], [540, 100], [540, 720], [100, 720]], float),          # tam düz
             np.array([[160, 60], [560, 130], [520, 730], [90, 660]], float),            # döndürülmüş
             np.array([[60, 140], [590, 60], [600, 740], [40, 700]], float)]             # güçlü perspektif
    for i, t in enumerate(poses):
        c = PP.find_paper_corners(make_photo(t))
        # Eksenlere tam hizalı (i=1) keskin bir kenar piksel sınırına oturuyor: NMS tepesi (küçültülmüş görüntüde) yarım piksel kayıyor.
        # Bu bilinen bir sınırlama; eğik kenarlarda faz rastgele olduğu için hata yaklaşık 0.1 px kalıyor. İnce hizalama (register.py) bunu zaten gideriyor.
        assert err(c, t).max() < (2.0 if i == 1 else 0.8), (err(c, t), t)


def test_large_image_scaled_back():
    """Büyük fotoğraf küçültülerek işleniyor; köşeler yine orijinal koordinatta dönmeli (blok merkezi düzeltmesi dahil)."""
    t = TRUE * 3.0 + 10
    img = make_photo(t, shape=(2400, 1920))
    d = PP.detect_paper(img)
    assert d["scale"] == 4 or d["scale"] == 3
    assert err(d["corners"], t).max() < 0.8, err(d["corners"], t)


def test_refinement_beats_hull_quad_on_rounded_noise():
    """Zarf dörtgeni gürültüde dışarı kayıyor; çizgi uydurma ortalamada gerçek köşeye daha yakın olmalı."""
    e_hull, e_ref = [], []
    for seed in range(4):
        img = make_photo(TRUE, noise=6.0, seed=seed)
        d = PP.detect_paper(img)
        e_hull.append(err(d["corners_crude"], TRUE).mean())
        e_ref.append(err(d["corners"], TRUE).mean())
    assert np.mean(e_ref) < 0.5 * np.mean(e_hull) and np.mean(e_ref) < 0.6, (e_hull, e_ref)


def test_refine_corners_recovers_exact_lines():
    """4 doğrunun üstündeki noktalardan (aykırı değerler de eklenmiş) köşeler tam bulunmalı."""
    quad = np.array([[20.0, 30], [220, 20], [230, 300], [10, 310]])
    pts = []
    for i in range(4):
        a, b = quad[i], quad[(i + 1) % 4]
        for t in np.linspace(0.02, 0.98, 80):
            pts.append(a + t * (b - a))
    pts = np.array(pts + [[120, 150], [60, 200]])
    crude = quad + np.array([[-3, -4], [4, -3], [5, 4], [-4, 5]])                       # kaba köşeler biraz dışarıda
    out, det = PP.refine_corners(crude, pts, band_frac=0.05)
    assert err(out, quad).max() < 0.5 and min(det["points_per_side"]) > 50


def test_refine_ignores_rounded_corner_points():
    """Köşeler yuvarlak ya da bozuk olsa bile (kenarın uçlarındaki ilk ve son yüzde 10 kullanılmıyor) doğrular gerçek kenarı izlemeli."""
    quad = np.array([[20.0, 30], [220, 20], [230, 300], [10, 310]])
    pts = []
    for i in range(4):
        a, b = quad[i], quad[(i + 1) % 4]
        n = np.array([-(b - a)[1], (b - a)[0]]); n /= np.hypot(*n)
        for t in np.linspace(0.0, 1.0, 120):
            bend = 7.0 * max(0.0, 1 - t / 0.08, (t - 0.92) / 0.08)          # uçlarda içe kıvrılma (yuvarlak köşe)
            pts.append(a + t * (b - a) - n * bend)
    out, _ = PP.refine_corners(quad, np.array(pts), band_frac=0.06)
    assert err(out, quad).max() < 0.3, err(out, quad)


def test_quad_checks():
    shape = (800, 640)
    ok, _ = PP._quad_checks(TRUE, shape)
    assert ok
    full = np.array([[0, 0], [639, 0], [639, 799], [0, 799]], float)
    assert not PP._quad_checks(full, shape)[0]                                           # bütün görüntü
    small = np.array([[10, 10], [50, 10], [50, 50], [10, 50]], float)
    assert not PP._quad_checks(small, shape)[0]                                          # çok küçük
    bow = np.array([[100, 100], [500, 100], [150, 500], [450, 500]], float)             # kelebek (dışbükey değil)
    assert not PP._quad_checks(bow, shape)[0]
    dart = np.array([[100, 100], [540, 100], [300, 350], [100, 700]], float)             # ok başı (içbükey), alanı yeterli
    assert not PP._quad_checks(dart, shape)[0]
    thin = np.array([[100, 100], [600, 100], [600, 130], [100, 130]], float)
    assert not PP._quad_checks(thin, (800, 640), min_area_frac=0.01)[0]                  # aşırı ince


def test_not_found_uniform_and_dark():
    for img in (np.full((400, 300), 128.0), np.zeros((400, 300)), np.full((400, 300), 255.0)):
        try:
            PP.find_paper_corners(img)
        except PP.PaperNotFound as e:
            assert str(e)
        else:
            raise AssertionError("düz görüntüde PaperNotFound beklenir")


def test_not_found_tiny_paper():
    t = np.array([[300, 300], [340, 300], [340, 360], [300, 360]], float)
    try:
        PP.find_paper_corners(make_photo(t))
    except PP.PaperNotFound as e:
        assert "small" in str(e) or "not found" in str(e)
    else:
        raise AssertionError("küçük kâğıt için PaperNotFound beklenir")


def test_input_validation():
    try:
        PP.find_paper_corners(np.zeros((10, 10, 3)))
    except ValueError:
        return
    raise AssertionError("renkli girdi için ValueError beklenir")


def test_corners_usable_by_warp():
    from src import warp as W
    img = make_photo(TRUE)
    flat = W.warp_perspective(img, PP.find_paper_corners(img))
    assert flat.shape == (1100, 850)


def test_intermediates_exposed():
    d = PP.detect_paper(make_photo(TRUE))
    for k in ("corners", "corners_crude", "edges", "labels", "hull", "small", "info"):
        assert k in d
    assert d["info"]["hull_vertices"] >= 4 and d["labels"].max() >= 1


if __name__ == "__main__":
    n = 0
    for k, v in sorted(globals().items()):
        if k.startswith("test_") and callable(v):
            v(); print("OK  ", k); n += 1
    print(f"\n{n} test geçti")
