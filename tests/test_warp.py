"""Warping (ters eşleme ve bilinear interpolasyon) testleri.  Çalıştırma (proje klasöründen):  python -m tests.test_warp

Not: numpy.linalg'i sadece bu testte, kendi kodumuzu bağımsız bir yöntemle doğrulamak için kullanıyoruz.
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
    """Kaynaktan çıktıya (+5, -3) öteleme. Çıktıdaki (x,y) pikseli kaynakta (x-5, y+3)'ten gelmeli."""
    H = np.array([[1, 0, 5], [0, 1, -3], [0, 0, 1.0]])
    mx, my = W.inverse_map(H, 6, 6)
    gx, gy = W.output_grid(6, 6)
    assert np.allclose(mx, gx - 5) and np.allclose(my, gy + 3)


def test_scale_by_hand():
    """Kaynaktan çıktıya 2 kat büyütme: çıktıdaki (10, 6) pikseli kaynakta (5, 3) olmalı."""
    H = np.array([[2, 0, 0], [0, 2, 0], [0, 0, 1.0]])
    mx, my = W.inverse_map(H, 20, 12)
    assert mx[6, 10] == 5.0 and my[6, 10] == 3.0


def test_rotation_by_hand():
    """Kaynaktan çıktıya 90° döndürme, (x,y) -> (-y, x), artı öteleme; sonucu elle kontrol ediyoruz."""
    H = np.array([[0, -1, 9], [1, 0, 0], [0, 0, 1.0]])                           # (sx,sy) -> (9-sy, sx)
    mx, my = W.inverse_map(H, 10, 10)
    # çıktı (x=2, y=7): 9-sy = 2 -> sy = 7 ; sx = 7  -> kaynak (7, 7)
    assert np.isclose(mx[7, 2], 7) and np.isclose(my[7, 2], 7)
    # çıktı (x=0, y=3): sy = 9, sx = 3
    assert np.isclose(mx[3, 0], 3) and np.isclose(my[3, 0], 9)


def test_corners_map_to_photo_corners():
    """Çıktının 4 köşe pikseli fotoğraftaki 4 köşeye gitmeli (en önemli doğruluk testi)."""
    mx, my, H = W.inverse_map_from_corners(QUAD)
    h, w = C.WARP_H, C.WARP_W
    got = np.array([[mx[0, 0], my[0, 0]], [mx[0, w - 1], my[0, w - 1]],
                    [mx[h - 1, w - 1], my[h - 1, w - 1]], [mx[h - 1, 0], my[h - 1, 0]]])
    assert np.abs(got - QUAD).max() < 1e-8


def test_forward_inverse_consistency():
    """Kaynak koordinatını H ile ileri götürünce çıktı piksel koordinatını geri vermeli (tüm sayfada)."""
    mx, my, H = W.inverse_map_from_corners(QUAD, 120, 160)
    pts = np.c_[mx.ravel(), my.ravel()]
    back = Hm.apply_homography(H, pts)
    gx, gy = W.output_grid(120, 160)
    assert np.abs(back[:, 0] - gx.ravel()).max() < 1e-6 and np.abs(back[:, 1] - gy.ravel()).max() < 1e-6


def test_matches_numpy_inverse():
    """H⁻¹ yerine np.linalg.inv kullanıp piksel piksel (yavaş yoldan) hesapladığımız sonuçla karşılaştırır."""
    H = Hm.compute_homography(QUAD, Hm.target_corners(60, 80))
    mx, my = W.inverse_map(H, 60, 80)
    Hi = np.linalg.inv(H)
    for (x, y) in [(0, 0), (59, 0), (59, 79), (0, 79), (30, 40), (7, 63), (51, 12)]:
        q = Hi @ np.array([x, y, 1.0])
        assert np.allclose([mx[y, x], my[y, x]], q[:2] / q[2], atol=1e-7)


def test_straight_lines_stay_straight():
    """Çıktıdaki düz bir doğru (mesela 3. satır) kaynakta da düz bir doğru olmalı (homografinin özelliği)."""
    mx, my, _ = W.inverse_map_from_corners(QUAD, 100, 130)
    for row in (0, 40, 129):
        p0 = np.array([mx[row, 0], my[row, 0]]); p1 = np.array([mx[row, 99], my[row, 99]])
        d = p1 - p0
        for x in (10, 50, 80):
            r = np.array([mx[row, x], my[row, x]]) - p0
            assert abs(d[0] * r[1] - d[1] * r[0]) / np.hypot(*d) < 1e-6


def test_perspective_nonuniform_spacing():
    """Eğik çekimde eşit aralıklı çıktı pikselleri kaynakta eşit aralıklı olmuyor (perspektif); düz çekimde oluyor."""
    mx, my, _ = W.inverse_map_from_corners(QUAD, 100, 130)
    d = np.hypot(np.diff(mx[0]), np.diff(my[0]))                                 # üst satırdaki komşu adımların uzunlukları
    assert d.max() / d.min() > 1.02
    flat = np.array([[100, 100], [700, 100], [700, 900], [100, 900]], float)     # tam bir dikdörtgen
    mx, my, _ = W.inverse_map_from_corners(flat, 100, 130)
    d = np.hypot(np.diff(mx[0]), np.diff(my[0]))
    assert d.max() / d.min() < 1 + 1e-9


def test_in_bounds():
    mx = np.array([[-0.1, 0.0, 9.0, 9.5, np.nan]]); my = np.zeros((1, 5))
    assert W.in_bounds(mx, my, 10, 5).tolist() == [[False, True, True, False, False]]


def test_quad_outside_photo_reports_invalid():
    """Köşeler fotoğrafın dışındaysa o pikseller in_bounds=False olmalı."""
    quad = np.array([[-200, 50], [500, 50], [500, 700], [-200, 700]], float)      # sol tarafı dışarı taşıyor
    mx, my, _ = W.inverse_map_from_corners(quad, 100, 130)
    ib = W.in_bounds(mx, my, 960, 1280)
    assert not ib.all() and ib.any()
    assert not ib[:, 0].any() and ib[:, -1].all()


def test_degenerate_w_marks_nan():
    """Çıktının bir kısmı "sonsuzdan" ya da kameranın arkasından geliyorsa (w işareti değişiyor) o pikseller NaN olmalı, program çökmemeli."""
    Hd = np.array([[1.0, 0, 0], [0, 1.0, 0], [-0.02, 0, 1.0]])                      # H⁻¹: w = 1 - 0.02 x  (x=50'de 0, sonrasında negatif)
    mx, my = W.inverse_map(np.linalg.inv(Hd), 80, 10)                               # inverse_map içeride H'nin tersini alıyor, o yüzden Hd veriyoruz
    assert not np.isnan(mx[:, :49]).any()                                           # w > 0 bölgesi geçerli
    assert np.isnan(mx[:, 50:]).all() and np.isnan(my[:, 50:]).all()                # w <= 0 bölgesi geçersiz


def test_local_scale():
    H = np.array([[2, 0, 0], [0, 2, 0], [0, 0, 1.0]])                              # 2 kat büyütme, ölçek 0.5 çıkıyor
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


# --- bilinear interpolasyon, ön küçültme, warp_perspective ---
def _ramp(h, w, a=2.0, b=-0.5, c=10.0):
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    return a * xx + b * yy + c


def test_bilinear_hand_computed():
    img = np.array([[0.0, 10.0], [20.0, 30.0]])
    mx = np.array([0.5, 0.5, 0.0, 1.0, 0.25]); my = np.array([0.5, 0.0, 0.5, 1.0, 0.75])
    got = W.bilinear_sample(img, mx, my)
    # (0.25, 0.75): 0.75*0.25*0 + 0.25*0.25*10 + 0.75*0.75*20 + 0.25*0.75*30 = 0.625 + 11.25 + 5.625 = 17.5
    assert np.allclose(got, [15.0, 5.0, 10.0, 30.0, 17.5])


def test_bilinear_integer_coords_return_pixels():
    img = np.random.RandomState(0).rand(7, 9) * 255
    gx, gy = np.meshgrid(np.arange(9.0), np.arange(7.0))
    assert np.allclose(W.bilinear_sample(img, gx, gy), img)


def test_bilinear_exact_on_linear_image():
    """Doğrusal bir görüntüde bilinear interpolasyon tam doğru sonucu veriyor (rastgele kesirli koordinatlarda)."""
    img = _ramp(20, 30)
    rs = np.random.RandomState(1)
    x = rs.rand(500) * 29; y = rs.rand(500) * 19
    assert np.allclose(W.bilinear_sample(img, x, y), 2.0 * x - 0.5 * y + 10.0, atol=1e-9)


def test_bilinear_matches_scipy():
    from scipy import ndimage as ndi                        # sadece doğrulama için
    img = np.random.RandomState(2).rand(40, 50) * 255
    rs = np.random.RandomState(3)
    x = rs.rand(400) * 49; y = rs.rand(400) * 39
    ref = ndi.map_coordinates(img, [y, x], order=1, mode="nearest")
    assert np.allclose(W.bilinear_sample(img, x, y), ref, atol=1e-9)


def test_bilinear_bounds_and_fill():
    img = np.arange(12.0).reshape(3, 4)                       # W=4, H=3
    mx = np.array([3.0, 3.0 + 1e-4, -1e-4, 0.0, np.nan, 1.0]); my = np.array([2.0, 2.0, 0.0, 2.0 + 1e-4, 1.0, np.nan])
    got = W.bilinear_sample(img, mx, my, fill=-1.0)
    assert got[0] == 11.0                                      # sağ alt köşedeki piksel geçerli, taşma yok
    assert W.bilinear_sample(img, np.array([3.0 + 1e-9]), np.array([2.0 + 1e-9]))[0] == 11.0   # yuvarlama payı içinde: geçerli sayılıyor ve sınıra sıkıştırılıyor
    assert got[1] == -1.0 and got[2] == -1.0 and got[3] == -1.0 and got[4] == -1.0 and got[5] == -1.0
    assert np.isnan(W.bilinear_sample(img, np.array([10.0]), np.array([0.0]))[0])     # varsayılan fill = NaN


def test_bilinear_smoother_than_nearest():
    img = np.zeros((10, 10)); img[:, 5:] = 100.0
    x = np.array([4.5]); y = np.array([3.0])
    assert W.bilinear_sample(img, x, y)[0] == 50.0
    assert W.nearest_sample(img, x, y)[0] == 100.0            # .5 yukarı yuvarlanıyor


def test_nearest_hand():
    img = np.array([[0.0, 10.0], [20.0, 30.0]])
    got = W.nearest_sample(img, np.array([0.4, 0.6, 0.5, 1.0]), np.array([0.4, 0.4, 0.5, 1.0]))
    assert got.tolist() == [0.0, 10.0, 30.0, 30.0]


def test_block_downscale():
    img = np.arange(36.0).reshape(6, 6)
    d = W.block_downscale(img, 3)
    assert d.shape == (2, 2) and d[0, 0] == img[:3, :3].mean() and d[1, 1] == img[3:, 3:].mean()
    assert W.block_downscale(img, 1) is img
    assert W.block_downscale(np.full((7, 8), 5.0), 2).shape == (3, 4)                 # artakalan satır ve sütun atılıyor
    ramp = _ramp(12, 12)                                       # doğrusal görüntüde blok ortalaması merkez değerine eşit
    d = W.block_downscale(ramp, 3)
    for j in range(4):
        for i in range(4):
            cx, cy = i * 3 + 1.0, j * 3 + 1.0
            assert abs(d[j, i] - (2.0 * cx - 0.5 * cy + 10.0)) < 1e-9


def test_corner_transform_after_downscale():
    k = 4
    c = np.array([[10.0, 20.0], [50.0, 21.0]])
    cn = W.corners_after_downscale(c, k)
    # eski x=1.5 (ilk bloğun merkezi) -> yeni x=0
    assert np.isclose(W.corners_after_downscale(np.array([[1.5, 1.5]]), 4)[0, 0], 0.0)
    assert np.allclose(cn, (c - 1.5) / 4)


def test_warp_identity():
    """Kaynak ile çıktı dikdörtgeni aynı, köşeler hedefle aynı: çıktı girdinin kendisi olmalı."""
    img = np.random.RandomState(4).rand(30, 40) * 255
    h, w = img.shape
    flat = W.warp_perspective(img, Hm.target_corners(w, h), w, h, target=Hm.target_corners(w, h), prefilter=None)
    assert np.allclose(flat, img, atol=1e-9)


def test_warp_integer_and_half_pixel_translation():
    img = np.random.RandomState(5).rand(30, 40) * 255
    sq = Hm.target_corners(40, 30)
    flat = W.warp_perspective(img, sq, 40, 30, target=sq + [3, 2], prefilter=None, fill=-1.0)     # içerik (+3,+2) kayıyor
    assert np.allclose(flat[2:, 3:], img[:-2, :-3], atol=1e-9)
    assert (flat[:2] == -1).all() and (flat[:, :3] == -1).all()
    flat = W.warp_perspective(img, sq, 40, 30, target=sq + [0.5, 0], prefilter=None, fill=-1.0)   # yarım piksel kayınca iki komşunun ortalaması çıkıyor
    assert np.allclose(flat[:, 1:], 0.5 * (img[:, 1:] + img[:, :-1]), atol=1e-9)


def test_warp_linear_function_exact_under_perspective():
    """Fotoğraf doğrusal bir fonksiyon olsun: perspektifli warp sonucu, fonksiyonun (map_x, map_y)'deki değerine tam eşit olmalı
    (bütün zinciri baştan sona doğruluyor: H, H⁻¹, koordinat haritası, bilinear örnekleme)."""
    img = _ramp(1280, 960)
    flat, mask = W.warp_perspective(img, QUAD, prefilter=None, return_mask=True)
    H = Hm.compute_homography(QUAD, Hm.a4_paper_corners_in_sheet())
    mx, my = W.inverse_map(H)
    assert mask.all()
    assert np.allclose(flat, 2.0 * mx - 0.5 * my + 10.0, atol=1e-8)


def test_warp_prefilter_preserves_linear_function():
    """Doğrusal bir görüntüde ön küçültme (blok ortalama ve köşe dönüşümü) sonucu değiştirmemeli; köşe kaydırma formülünü doğruluyor."""
    img = _ramp(1280, 960)
    a = W.warp_perspective(img, QUAD * 1.0, prefilter=None)
    for k in (2, 3):
        b = W.warp_perspective(img, QUAD, prefilter=k)
        assert np.abs(a - b).max() < 1e-6, k


def test_choose_prefilter_factor():
    H1 = Hm.compute_homography(QUAD, Hm.a4_paper_corners_in_sheet())                # 960x1280 ölçeğinde ölçek 1'den küçük
    assert W.choose_prefilter_factor(H1) == 1
    H3 = Hm.compute_homography(QUAD * 3.15, Hm.a4_paper_corners_in_sheet())          # 3024x4032 ölçeğinde ölçek yaklaşık 1.8
    assert W.choose_prefilter_factor(H3) == 1 or W.choose_prefilter_factor(H3) == 2
    H6 = Hm.compute_homography(QUAD * 6.0, Hm.a4_paper_corners_in_sheet())
    assert W.choose_prefilter_factor(H6) >= 3


def test_supersample_constant_and_linear():
    img = np.full((200, 160), 77.0)
    assert np.allclose(W.warp_perspective(img, QUAD * 0.15, out_w=100, out_h=130, supersample=3, prefilter=None), 77.0)
    ramp = _ramp(1280, 960)
    a = W.warp_perspective(ramp, QUAD, prefilter=None, supersample=1)
    b = W.warp_perspective(ramp, QUAD, prefilter=None, supersample=2)
    # doğrusal ama perspektifli: alt örneklerin ortalaması merkezdekinden çok az farklı olabilir
    assert np.abs(a - b).max() < 0.1


def test_warp_outside_photo_uses_fill_and_mask():
    img = np.full((100, 100), 10.0)
    quad = np.array([[-50, 10], [90, 10], [90, 90], [-50, 90]], float)               # sol kısmı fotoğrafın dışında
    flat, mask = W.warp_perspective(img, quad, out_w=85, out_h=110, prefilter=None, fill=255.0, return_mask=True)
    assert flat.shape == (110, 85) and flat.dtype == np.float64
    assert (flat[~mask] == 255.0).all() and np.allclose(flat[mask], 10.0, atol=1e-9)
    assert mask.any() and not mask.all()


def test_warp_bad_interpolation_raises():
    try:
        W.warp_perspective(np.zeros((10, 10)), QUAD * 0.01, interpolation="cubic")
    except ValueError:
        return
    raise AssertionError("bilinmeyen interpolasyon reddedilmeli")


def test_warp_real_template_roundtrip_shape():
    """Gerçek şablon üzerinde çıktı boyutu, dtype ve değer aralığı."""
    from PIL import Image
    t = np.asarray(Image.open("data/template_filled.png").convert("L"), dtype=np.float64)
    flat = W.warp_perspective(t, Hm.target_corners(t.shape[1], t.shape[0]), target=Hm.target_corners(), prefilter=None)
    assert flat.shape == (C.WARP_H, C.WARP_W)
    assert 0.0 <= flat.min() and flat.max() <= 255.0


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t(); print("OK  ", t.__name__)
    print(f"\n{len(tests)} test geçti")
