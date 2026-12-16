"""Baştan sona testler. Çalıştırma: python -m tests.test_main"""
import io
import json
import os
import tempfile
from contextlib import redirect_stderr, redirect_stdout

import numpy as np

from src import config as C
from src import grade as G
from src import main as M
from src import make_template as MT
from src import paper as PP
from tests.synth import make_photo

CORN = np.array([[110, 90], [520, 70], [560, 700], [80, 720]], float)
REF = M.load_reference()
TRUE_ANS = ["" if a is None else "".join(sorted(a)) for a in MT.sample_answers()]       # template_filled.png'nin cevapları


def expected_grade():
    st = [("blank" if a == "" else "multiple" if len(a) > 1 else "ok") for a in TRUE_ANS]
    return G.grade(TRUE_ANS, st)


def test_synthetic_end_to_end():
    r = M.process_gray(make_photo(CORN, noise=1.0), reference=REF)
    assert r["answers"] == TRUE_ANS
    assert r["grade"]["score"] == expected_grade()["score"] and r["rotation"] == 0
    assert r["alignment"]["aligned"] and not r["warnings"]


def test_print_shift_is_corrected():
    r = M.process_gray(make_photo(CORN, print_shift=(3.0, -6.0), print_scale=(0.991, 1.0)), reference=REF)
    assert r["answers"] == TRUE_ANS and r["alignment"]["mean_px"] < 1.0


def test_gradient_shadow_default_method_reads_correctly():
    """Soldan sağa yüzde 80'e inen gölge: sabit ve Otsu eşik sağ sütunu bozuyor (stres testinde gördük), varsayılan yerel eşik bozmamalı."""
    photo = make_photo(CORN)
    h, w = photo.shape
    shaded = photo * (1 - 0.8 * np.linspace(0, 1, w))[None, :]
    assert C.BINARIZE_METHOD == "adaptive"
    r = M.process_gray(shaded, reference=REF)
    assert r["answers"] == TRUE_ANS
    r_otsu = M.process_gray(shaded, reference=REF, method="otsu")
    assert r_otsu["answers"] != TRUE_ANS                    # Otsu bu durumda yanılıyor, varsayılanın neden adaptive olduğunun kanıtı bu


def test_misalignment_warning_when_refinement_off():
    photo = make_photo(CORN, print_shift=(3.0, -6.0), print_scale=(0.991, 1.0))
    r = M.process_gray(photo, refine=False, reference=REF)
    assert not r["alignment"]["aligned"] and any("aligned exactly" in w for w in r["warnings"])
    assert M.process_gray(photo, refine=True, reference=REF)["warnings"] == []


def test_rotated_photos_are_reoriented():
    base = make_photo(CORN)
    for k in (1, 2, 3):
        r = M.process_gray(np.rot90(base, k).copy(), reference=REF)
        assert r["rotation"] != 0, k
        assert r["answers"] == TRUE_ANS, k


def test_manual_corners_skip_detection():
    base = make_photo(CORN)
    r = M.process_gray(base, corners=CORN + 0.0, reference=REF)
    assert r["answers"] == TRUE_ANS
    try:
        M.process_gray(base, corners=np.zeros((3, 2)), reference=REF)
    except ValueError:
        return
    raise AssertionError("yanlış şekilli köşelerde ValueError beklenir")


def test_no_paper_raises():
    try:
        M.process_gray(np.full((600, 480), 90.0), reference=REF)
    except PP.PaperNotFound:
        return
    raise AssertionError("PaperNotFound beklenir")


def test_wrong_form_raises_mismatch():
    """Kâğıt var ama üzerindeki baskı şablon değil (düz beyaz kâğıt): SheetMismatch hatası vermeli."""
    blank_paper = np.full((1100, 850), 255.0)
    blank_paper[:6] = 0; blank_paper[-6:] = 0; blank_paper[:, :6] = 0; blank_paper[:, -6:] = 0
    try:
        M.process_gray(make_photo(CORN, sheet=blank_paper), reference=REF)
    except M.SheetMismatch as e:
        assert "does not match the template" in str(e)
        return
    raise AssertionError("SheetMismatch beklenir")


def test_custom_key_changes_grade_only():
    r1 = M.process_gray(make_photo(CORN), reference=REF)
    key = list("A" * C.NUM_QUESTIONS)
    r2 = M.process_gray(make_photo(CORN), key=key, reference=REF)
    assert r1["answers"] == r2["answers"] and r1["grade"]["score"] != r2["grade"]["score"]
    assert r2["grade"]["score"] == sum(1 for a, s in zip(r2["answers"], r2["statuses"]) if a == "A" and s == "ok")


def test_real_photos_match_ground_truth():
    gt = G.load_ground_truth()
    for name in ("sheetE_left_tilt", "sheetB_shadow"):
        r = M.process_file(f"data/photos/{name}.jpg", reference=REF)
        assert r["answers"] == gt[name], name
        assert r["alignment"]["aligned"]
    # yarım dolu işaret (sheetE_left_tilt, 7. soru) belirsiz diye bildirilmeli
    r = M.process_file("data/photos/sheetE_left_tilt.jpg", reference=REF)
    assert 6 in r["uncertain"] and any("uncertain" in w for w in r["warnings"])


def test_parse_key_and_corners():
    assert M.parse_key("badceabdceebcadbacde") == list(C.ANSWER_KEY)
    for bad in ("ABC", "X" * 20, ""):
        try:
            M.parse_key(bad)
        except Exception as e:
            assert "20" in str(e) or "answer key" in str(e)
        else:
            raise AssertionError(bad)
    assert M.parse_corners("0,0;10,0;10,20;0,20").shape == (4, 2)
    try:
        M.parse_corners("1,2,3")
    except Exception:
        return
    raise AssertionError("8 sayı beklenir")


def run_cli(args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = M.main(args)
    return code, out.getvalue(), err.getvalue()


def test_cli_ok_json_and_debug_files():
    with tempfile.TemporaryDirectory() as d:
        code, out, err = run_cli(["data/photos/sheetA_flat.jpg", "--json", "--out", d])
        assert code == 0 and not err
        data = json.loads(out)
        assert data["score"] == 20 and len(data["answers"]) == 20
        files = sorted(os.listdir(d))
        assert files == ["sheetA_flat_binary.png", "sheetA_flat_corners.png", "sheetA_flat_flat.png",
                         "sheetA_flat_result.json", "sheetA_flat_result.png"], files


def test_cli_errors_are_clear_not_tracebacks():
    with tempfile.TemporaryDirectory() as d:
        from PIL import Image
        p = os.path.join(d, "gri.png")
        Image.fromarray(np.full((300, 200), 100, np.uint8)).save(p)
        code, out, err = run_cli([p])
        assert code == 2 and "Paper not found" in err and "Traceback" not in err and out == ""
        code, out, err = run_cli([os.path.join(d, "yok.jpg")])
        assert code == 2 and "ERROR" in err and "Traceback" not in err


def test_cli_multiple_files_continue_after_error():
    with tempfile.TemporaryDirectory() as d:
        from PIL import Image
        p = os.path.join(d, "gri.png")
        Image.fromarray(np.full((300, 200), 100, np.uint8)).save(p)
        code, out, err = run_cli([p, "data/photos/sheetA_flat.jpg"])
        assert code == 2 and "Score: 20 / 20" in out and "Paper not found" in err


if __name__ == "__main__":
    n = 0
    for k, v in sorted(globals().items()):
        if k.startswith("test_") and callable(v):
            v(); print("OK  ", k); n += 1
    print(f"\n{n} test geçti")
