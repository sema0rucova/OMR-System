"""Notlandırma ve okuma testleri. Çalıştırma: python -m tests.test_grade"""
import os
import tempfile

import numpy as np
from PIL import Image

from src import bubbles as Bu
from src import config as C
from src import grade as G
from src.make_template import draw_sheet, sample_answers

KEY = C.ANSWER_KEY


def _st(a):
    return [Bu.BLANK if x == "" else (Bu.MULTIPLE if len(x) > 1 else Bu.SINGLE) for x in a]


def test_grade_all_correct():
    r = G.grade(list(KEY), _st(KEY))
    assert (r["correct"], r["wrong"], r["blank"], r["invalid"], r["score"], r["percent"]) == (20, 0, 0, 0, 20, 100.0)


def test_grade_counts_each_category():
    a = list(KEY)
    a[0] = "E" if KEY[0] != "E" else "A"            # yanlış
    a[1] = ""                                       # boş
    a[2] = KEY[2] + ("A" if KEY[2] != "A" else "B")  # çoklu işaret (doğru şık içinde olsa bile geçersiz)
    a[3] = "".join(sorted(["A", "B"]))              # çoklu
    r = G.grade(a, _st(a))
    assert (r["correct"], r["wrong"], r["blank"], r["invalid"]) == (16, 1, 1, 2)
    assert r["per_question"][:4] == [G.WRONG, G.BLANK, G.INVALID, G.INVALID]
    assert r["score"] == 16 and abs(r["percent"] - 80.0) < 1e-12
    assert r["correct"] + r["wrong"] + r["blank"] + r["invalid"] == 20


def test_grade_all_blank_and_all_wrong():
    blank = [""] * 20
    assert G.grade(blank, _st(blank))["blank"] == 20 and G.grade(blank, _st(blank))["score"] == 0
    wrong = ["A" if k != "A" else "B" for k in KEY]
    r = G.grade(wrong, _st(wrong))
    assert r["wrong"] == 20 and r["score"] == 0


def test_grade_custom_key_and_length_check():
    r = G.grade(["A", "B"], [Bu.SINGLE, Bu.SINGLE], key=["A", "C"])
    assert (r["correct"], r["wrong"], r["max_score"]) == (1, 1, 2)
    try:
        G.grade(["A"], [Bu.SINGLE], key=["A", "B"])
    except ValueError:
        return
    raise AssertionError


def test_read_sheet_reads_template_exactly_with_every_method():
    ans = sample_answers()
    img = np.asarray(draw_sheet(ans).convert("L"), dtype=np.float64)
    want = ["".join(sorted(x or "")) for x in ans]
    for method in ("fixed", "otsu", "adaptive"):
        got, st, M, b = G.read_sheet(img, method)
        assert got == want, method
        assert b.dtype == np.uint8 and M.shape == (20, 5)


def test_read_sheet_robust_to_gain_offset_and_noise():
    """Düşük ışık ve gürültü: Otsu ve yerel eşik doğru okuyor (sabit eşik bozulabilir)."""
    ans = sample_answers()
    img = np.asarray(draw_sheet(ans).convert("L"), dtype=np.float64)
    rng = np.random.default_rng(0)
    dark = np.clip(0.5 * img + 10 + rng.normal(0, 6, img.shape), 0, 255)       # 0.5 kazanç: kâğıt yaklaşık 138, işaret yaklaşık 17
    want = ["".join(sorted(x or "")) for x in ans]
    assert G.read_sheet(dark, "otsu")[0] == want
    assert G.read_sheet(dark, "adaptive")[0] == want


def test_grade_sheet_end_to_end_on_template():
    ans = sample_answers()
    img = np.asarray(draw_sheet(ans).convert("L"), dtype=np.float64)
    res, got, st, M, b = G.grade_sheet(img)
    want = ["".join(sorted(x or "")) for x in ans]
    assert got == want
    # beklenen: örnek öğrencide 3 yanlış, 1 boş ve 1 çift işaret var, yani 15 doğru
    exp = G.grade(want, _st(want))
    assert res["correct"] == exp["correct"] and res["blank"] == 1 and res["invalid"] == 1


def test_load_ground_truth_and_compare():
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "gt.csv")
        row = ["x.jpg"] + ["A"] * 17 + ["", "DC", "B"] + ["note"]
        with open(p, "w") as f:
            f.write("file," + ",".join(f"q{i}" for i in range(1, 21)) + ",note\n" + ",".join(row) + "\n")
        gt = G.load_ground_truth(p)
    t = gt["x"]
    assert len(t) == 20 and t[17] == "" and t[18] == "CD" and t[19] == "B"            # harf sırası düzeltilmiş
    ok, acc = G.compare_with_ground_truth(["A"] * 17 + ["", "CD", "A"], t)
    assert ok[17] and ok[18] and not ok[19] and abs(acc - 19 / 20) < 1e-12
    ok2, _ = G.compare_with_ground_truth(["A"] * 17 + ["", "DC", "B"], t)           # okuyucu harfleri sırasız verse de eşleşiyor
    assert all(ok2)


def test_real_ground_truth_file_is_consistent():
    gt = G.load_ground_truth()
    assert len(gt) == 14 and all(len(v) == 20 for v in gt.values())
    assert gt["sheetA_flat"] == list(C.ANSWER_KEY)                                  # A sayfası anahtarla aynı
    assert sum(1 for s in gt["sheetD_flat"] if len(s) > 1) == 3 and sum(1 for s in gt["sheetC_flat"] if s == "") == 3


def test_format_report_contains_counts():
    a = list(KEY)
    r = G.grade(a, _st(a))
    txt = G.format_report(r, a)
    assert "Correct: 20" in txt and "Score: 20 / 20" in txt and txt.count("✓") == 20


if __name__ == "__main__":
    n = 0
    for k, v in sorted(globals().items()):
        if k.startswith("test_") and callable(v):
            v(); print("OK  ", k); n += 1
    print(f"\n{n} test geçti")
