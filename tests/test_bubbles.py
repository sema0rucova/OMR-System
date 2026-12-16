"""Baloncuk ölçüm alanı, doluluk ve karar kuralı testleri. Çalıştırma: python -m tests.test_bubbles"""
import numpy as np

from src import binarize as B
from src import bubbles as Bu
from src import config as C
from src.make_template import draw_sheet, sample_answers


def _gray(answers=None):
    return np.asarray(draw_sheet(answers).convert("L"), dtype=np.float64)


def test_roi_center_matches_config_and_radius():
    for q, o in [(0, 0), (9, 4), (10, 0), (19, 4), (13, 2)]:
        cx, cy, r = Bu.bubble_roi(q, o)
        assert (cx, cy) == tuple(map(float, C.bubble_center(q, o)))
        assert abs(r - C.FILL_DISC_FRAC * C.BUBBLE_R) < 1e-12
    assert Bu.bubble_roi(0, 0, frac=0.5)[2] == 6.0


def test_roi_never_overlaps_neighbors_or_ring():
    """Ölçüm diski halkanın içinde kalıyor (iç kenar yaklaşık R-2) ve komşu baloncuğa değmiyor."""
    r = C.FILL_DISC_FRAC * C.BUBBLE_R
    assert r < C.BUBBLE_R - 2 - 1 and C.OPT_STEP > 2 * C.BUBBLE_R + 2 and C.ROW_STEP > 2 * C.BUBBLE_R + 2


def test_bubble_window_contains_whole_bubble_inside_sheet():
    for q in range(C.NUM_QUESTIONS):
        for o in range(len(C.OPTIONS)):
            x0, y0, x1, y1 = Bu.bubble_window(q, o)
            cx, cy = C.bubble_center(q, o)
            assert x0 <= cx - C.BUBBLE_R and x1 > cx + C.BUBBLE_R and y0 <= cy - C.BUBBLE_R and y1 > cy + C.BUBBLE_R
            assert 0 <= x0 and x1 <= C.WARP_W and 0 <= y0 and y1 <= C.WARP_H


def test_disc_offsets_match_bruteforce_count():
    for r in (1.0, 3.5, 7.2, 8.0):
        n = int(np.ceil(r))
        brute = sum(1 for y in range(-n, n + 1) for x in range(-n, n + 1) if x * x + y * y <= r * r)
        assert len(Bu.disc_offsets(r)[0]) == brute


def test_fill_ratio_empty_full_half():
    img = np.zeros((60, 60), np.uint8)
    assert Bu.fill_ratio(img, 30, 30, 7.2) == 0.0
    img[:] = 1
    assert Bu.fill_ratio(img, 30, 30, 7.2) == 1.0
    half = np.zeros((60, 60), np.uint8); half[:, :30] = 1          # sol yarı dolu (x<30)
    assert abs(Bu.fill_ratio(half, 30, 30, 7.2) - 0.5) < 0.12      # merkez sütunu (x=30) boş, yani oran yaklaşık yarım


def test_fill_ratio_handles_image_border():
    img = np.ones((20, 20), np.uint8)
    assert Bu.fill_ratio(img, 1, 1, 7.2) == 1.0                    # taşan kısım sayılmıyor
    assert Bu.fill_ratio(img, -50, -50, 7.2) == 0.0                # tamamen dışarıda


def test_blank_template_has_zero_fill_everywhere():
    """Boş şablonda halka ve rakamlar ölçüm diskinin dışında kalıyor, yani tüm oranlar 0 olmalı."""
    binary = B.threshold_fixed(_gray(None), 128.0)
    assert Bu.fill_matrix(binary).max() == 0.0


def test_filled_template_reads_back_sample_answers_exactly():
    ans = sample_answers()
    binary = B.threshold_fixed(_gray(ans), 128.0)
    M = Bu.fill_matrix(binary)
    assert M.shape == (C.NUM_QUESTIONS, len(C.OPTIONS))
    for q in range(C.NUM_QUESTIONS):
        for o, letter in enumerate(C.OPTIONS):
            want = 1.0 if (ans[q] and letter in ans[q]) else 0.0
            assert M[q, o] == want, (q, letter, M[q, o])
    got, status = Bu.decide_all(M)
    for q in range(C.NUM_QUESTIONS):
        want = ans[q] or ""
        assert got[q] == "".join(sorted(want)), (q, got[q], want)
    assert status.count(Bu.BLANK) == 1 and status.count(Bu.MULTIPLE) == 1


def test_decide_cases():
    assert Bu.decide([0, .9, 0, 0, 0]) == ("B", Bu.SINGLE)
    assert Bu.decide([0, 0.1, 0.05, 0, 0.2]) == ("", Bu.BLANK)
    assert Bu.decide([0, 0, .8, .85, 0]) == ("CD", Bu.MULTIPLE)
    assert Bu.decide([.9, 0, 0, 0, .9]) == ("AE", Bu.MULTIPLE)     # harf sırası: A..E


def test_decide_threshold_is_inclusive_and_rel_rule():
    assert Bu.decide([0, .45, 0, 0, 0], t_fill=0.45) == ("B", Bu.SINGLE)
    assert Bu.decide([0, .4499, 0, 0, 0], t_fill=0.45) == ("", Bu.BLANK)
    # leke durumu: 0.95 ve 0.5 için 0.5 < 0.7*0.95 olduğundan tek cevap; 0.95 ve 0.7 için çoklu
    assert Bu.decide([0.95, 0.5, 0, 0, 0], t_fill=0.45, rel=0.7) == ("A", Bu.SINGLE)
    assert Bu.decide([0.95, 0.7, 0, 0, 0], t_fill=0.45, rel=0.7) == ("AB", Bu.MULTIPLE)
    assert Bu.decide([0.95, 0.5, 0, 0, 0], t_fill=0.45, rel=0.4) == ("AB", Bu.MULTIPLE)


def test_decide_half_filled_single():
    """Yarım dolu tek şık (E sayfasındaki zor vaka): eşiğin üstündeyse tek cevap sayılmalı."""
    assert Bu.decide([0.05, 0, 0.55, 0.02, 0], t_fill=0.45) == ("C", Bu.SINGLE)


def test_answer_area_mask_covers_all_bubbles_not_frame():
    m = Bu.answer_area_mask()
    for q in range(C.NUM_QUESTIONS):
        for o in range(len(C.OPTIONS)):
            x, y = C.bubble_center(q, o)
            assert m[int(y) - C.BUBBLE_R:int(y) + C.BUBBLE_R + 1, int(x) - C.BUBBLE_R:int(x) + C.BUBBLE_R + 1].all()
    assert not m[:, :8].any() and not m[:200].any()                # kalın çerçeve ve başlık dışarıda kalıyor


if __name__ == "__main__":
    n = 0
    for k, v in sorted(globals().items()):
        if k.startswith("test_") and callable(v):
            v(); print("OK  ", k); n += 1
    print(f"\n{n} test geçti")
