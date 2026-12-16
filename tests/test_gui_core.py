"""Arayüzün tkinter'sız kısmının (src/gui_core.py) testleri."""
import base64
import io
import os

import numpy as np
from PIL import Image

from src import gui_core as GC
from src import main as M
from src.paper import PaperNotFound

PHOTO = os.path.join(GC.ROOT, "data", "photos", "sheetD_flat.jpg")
NO_PAPER = os.path.join(GC.ROOT, "data", "demo", "no_paper.jpg")


def test_parse_key_text():
    assert GC.parse_key_text(" badceabdceebcadbacde ")[0] == list("BADCEABDCEEBCADBACDE")      # küçük harf ve boşluk sorun değil
    assert GC.parse_key_text("ABC")[0] is None and "20" in GC.parse_key_text("ABC")[1]
    k, err = GC.parse_key_text("BADCEABDCEEBCADBACDX")
    assert k is None and "X" in err
    assert GC.parse_key_text("")[0] is None


def test_friendly_error_messages_are_plain():
    for exc, word in ((PaperNotFound("x"), "Paper not found"), (M.SheetMismatch("y"), "does not match"),
                      (OSError("z"), "could not be opened"), (RuntimeError("w"), "Unexpected")):
        title, msg = GC.friendly_error(exc)
        assert word in title and "Traceback" not in msg and len(msg) > 20


def test_fit_png_keeps_aspect_and_limits():
    img = Image.fromarray((np.random.rand(1100, 850) * 255).astype(np.uint8))
    b64, (w, h) = GC.fit_png_base64(img, 400, 400)
    assert w <= 400 and h <= 400 and abs(w / h - 850 / 1100) < 0.02
    back = Image.open(io.BytesIO(base64.b64decode(b64)))
    assert back.size == (w, h)
    assert GC.fit_png_base64(img, 1, 1)[1] == (1, 1)                         # çok küçük kutuda da çökmüyor
    assert GC.fit_png_base64(Image.new("L", (10, 10)), 1000, 1000)[1] == (20, 20)  # en fazla 2 kat büyütüyor


def test_analyze_success_and_failure():
    d = GC.analyze(PHOTO)
    assert d["ok"] and d["score"] == 17 and d["max_score"] == 20
    assert d["counts"] == dict(correct=17, wrong=0, blank=0, invalid=3)
    assert len(d["rows"]) == 20 and d["rows"][3][3] == GC.STATUS_TEXT["invalid"]
    assert d["sheet_img"].size == (850, 1100)
    bad = GC.analyze(NO_PAPER)
    assert not bad["ok"] and bad["title"] and bad["message"]
    assert not GC.analyze(os.path.join(GC.ROOT, "README.md"))["ok"]            # görüntü olmayan bir dosya


def test_custom_key_changes_score():
    other = list("A" * 20)
    d = GC.analyze(PHOTO, other)
    assert d["ok"] and d["score"] != 17 and d["key"] == other


def test_progress_callback_reports_all_stages_in_order():
    seen = []
    d = GC.analyze(PHOTO, None, seen.append)
    assert d["ok"] and seen == GC.STAGE_KEYS


def test_thumbnail_and_question_box_and_levels():
    b64, (w, h) = GC.thumbnail_b64(PHOTO, 70, 92)
    assert w <= 70 and h <= 92 and Image.open(io.BytesIO(base64.b64decode(b64))).size == (w, h)
    x1, y1, x2, y2 = GC.question_box(0)
    assert x1 < x2 and y1 < y2 and 0 <= x1 and x2 <= 850 and y2 <= 1100
    assert GC.score_level(100) == "good" and GC.score_level(79) == "mid" and GC.score_level(49) == "bad"
