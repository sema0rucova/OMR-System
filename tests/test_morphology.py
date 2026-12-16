"""Morfoloji testleri.  Çalıştırma (proje klasöründen):  python -m tests.test_morphology

Not: scipy'ı sadece bu testte, kendi kodumuzu bağımsız bir yöntemle doğrulamak için kullanıyoruz.
"""
import numpy as np
from scipy import ndimage as ndi          # sadece doğrulama için
from src import morphology as M


def _rand(seed=0, shape=(30, 40), p=0.4):
    return (np.random.RandomState(seed).rand(*shape) < p).astype(np.uint8)


def test_structuring_elements():
    assert M.structuring_element("square", 3).tolist() == [[1] * 3] * 3
    assert M.structuring_element("cross", 3).tolist() == [[0, 1, 0], [1, 1, 1], [0, 1, 0]]
    assert M.structuring_element("disk", 5).sum() == 13          # yarıçapı 2 olan daire 13 piksel
    assert M.structuring_element("disk", 5)[0, 0] == 0            # köşe dışarıda kalıyor


def test_hand_computed_erosion_dilation():
    b = np.zeros((5, 5), np.uint8); b[1:4, 1:4] = 1               # 3x3 dolu kare
    se = M.structuring_element("square", 3)
    e = M.erode(b, se)
    assert e.sum() == 1 and e[2, 2] == 1                          # sadece merkez kalıyor
    d = M.dilate(b, se)
    assert d.sum() == 25                                          # 5x5'in tamamı doluyor
    dc = M.dilate(b, M.structuring_element("cross", 3))
    assert dc.sum() == 9 + 12 and dc[0, 0] == 0                   # köşeler dolmuyor


def test_matches_scipy_all_shapes():
    for seed in range(4):
        b = _rand(seed)
        for shape in ("square", "cross", "disk"):
            for size in (3, 5):
                se = M.structuring_element(shape, size)
                st = se.astype(bool)
                assert np.array_equal(M.dilate(b, se),
                                      ndi.binary_dilation(b, st, border_value=0).astype(np.uint8))
                assert np.array_equal(M.erode(b, se),
                                      ndi.binary_erosion(b, st, border_value=0).astype(np.uint8))
    # opening ve closing'i tanımdan (erosion ile dilation'ın birleşimi) doğruluyoruz
    b = _rand(9); se = M.structuring_element("disk", 5); st = se.astype(bool)
    ref_open = ndi.binary_dilation(ndi.binary_erosion(b, st, border_value=0), st, border_value=0)
    assert np.array_equal(M.opening(b, se), ref_open.astype(np.uint8))
    ref_close = ndi.binary_erosion(ndi.binary_dilation(b, st, border_value=0), st, border_value=1)
    assert np.array_equal(M.closing(b, se), ref_close.astype(np.uint8))


def test_nonsymmetric_se_matches_scipy():
    """Simetrik olmayan yapı elemanında yansıma doğru mu? (dilation'da kaymanın yönüne bakıyoruz)"""
    st = np.array([[0, 0, 0], [0, 1, 1], [0, 0, 0]], dtype=bool)   # merkez + sağ komşu
    b = _rand(5, (12, 12), 0.3)
    assert np.array_equal(M.dilate(b, st.astype(np.uint8)),
                          ndi.binary_dilation(b, st, border_value=0).astype(np.uint8))
    assert np.array_equal(M.erode(b, st.astype(np.uint8)),
                          ndi.binary_erosion(b, st, border_value=0).astype(np.uint8))


def test_opening_removes_noise_keeps_square():
    b = np.zeros((20, 20), np.uint8); b[5:15, 5:15] = 1
    b[1, 1] = 1; b[18, 3] = 1; b[2, 17] = 1                       # tek piksel gürültü
    o = M.opening(b, M.structuring_element("square", 3))
    assert o[1, 1] == 0 and o[18, 3] == 0 and o[2, 17] == 0
    assert np.array_equal(o[5:15, 5:15], np.ones((10, 10)))       # kare olduğu gibi kaldı


def test_closing_fills_gap_in_line():
    b = np.zeros((9, 15), np.uint8); b[4, :] = 1; b[4, 7] = 0      # çizgide 1 piksellik bir kopukluk
    c = M.closing(b, M.structuring_element("square", 3))
    assert c[4, 7] == 1 and c.sum() == 15


def test_closing_keeps_line_touching_border():
    """Kenara değen çizgi closing'de kısalmamalı (border=1 kullanmamızın sebebi bu)."""
    b = np.zeros((7, 9), np.uint8); b[3, :] = 1
    c = M.closing(b, M.structuring_element("square", 3))
    assert c[3, 0] == 1 and c[3, 8] == 1


def test_idempotent_and_ordering():
    b = _rand(7); se = M.structuring_element("square", 3)
    o = M.opening(b, se); c = M.closing(b, se)
    assert np.array_equal(M.opening(o, se), o)                    # açmayı iki kere uygulayınca sonuç değişmiyor
    assert np.array_equal(M.closing(c, se), c)
    assert (o <= b).all() and (c >= b).all()                      # açma küçültüyor, kapama büyütüyor
    assert (M.erode(b, se) <= b).all() and (M.dilate(b, se) >= b).all()


def test_dtype_and_shape():
    b = _rand(1)
    for f in (M.erode, M.dilate):
        out = f(b, M.structuring_element("cross", 3))
        assert out.dtype == np.uint8 and out.shape == b.shape


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t(); print("OK  ", t.__name__)
    print(f"\n{len(tests)} test geçti")
