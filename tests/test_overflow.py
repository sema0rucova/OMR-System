"""Taşma deneyinin (src/experiment_overflow.py) bilinen davranışlarını doğrular (sentetik şablon, hızlı çalışıyor)."""
from src import experiment_overflow as X


def _only(kind, e, method="adaptive"):
    counts, spur, spur_n, n = X.run_step(kind, e, method)
    assert n == 60 and sum(counts.values()) == n
    return counts, spur


def test_no_overflow_reads_everything_correctly():
    counts, spur = _only("grow", 0)
    assert counts["correct"] == 60 and spur == 0


def test_small_shift_is_tolerated_large_shift_reads_blank():
    assert _only("shift", 5)[0]["correct"] == 60
    assert _only("shift", 25)[0]["blank"] == 60              # işaret kendi ölçüm diskinden çıktı, komşuya da varmadı


def test_shift_onto_neighbour_reads_wrong_option():
    assert _only("shift", 52)[0]["wrong_option"] == 60


def test_big_blob_invalidates_with_otsu_and_thick_line_is_multiple():
    assert _only("grow", 20, "otsu")[0]["correct"] == 60
    assert _only("grow", 50, "otsu")[0]["multiple"] == 60
    assert _only("linew", 3)[0]["correct"] == 60
    assert _only("linew", 14)[0]["multiple"] == 60
