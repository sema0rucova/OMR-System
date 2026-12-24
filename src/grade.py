"""Okuma ve notlandırma (NumPy ile elle yazıldı).

read_sheet : düzleştirilmiş gri sayfa -> ikilileştir -> 20x5 doluluk matrisi -> her soru için karar
grade      : cevaplar + durumlar + cevap anahtarı -> doğru / yanlış / boş / geçersiz sayıları ve puan
Puanlama: her doğru cevap 1 puan (yanlış, boş ve geçersiz 0 puan); toplam NUM_QUESTIONS üzerinden, bir de yüzde veriyoruz.
"""
import csv

import numpy as np

from . import binarize as Bz
from . import bubbles as Bu
from . import config as C

CORRECT, WRONG, BLANK, INVALID = "correct", "wrong", "blank", "invalid"


def read_binary(flat, method=None, size=61, c=0.15, t=None):
    """Düz gri sayfa -> ikili görüntü. 'otsu' eşiğini sadece cevap alanından hesaplıyoruz ki çerçeve ve başlık eşiği bozmasın."""
    method = C.BINARIZE_METHOD if method is None else method
    if method == "otsu":
        return Bz.binarize(flat, "otsu", t=t, mask=Bu.answer_area_mask(flat.shape))
    return Bz.binarize(flat, method, t=t, size=size, c=c)


def read_sheet(flat, method=None, frac=None, t_fill=None, rel=None, **bin_kw):
    """Düz gri sayfa -> (answers[20 str], statuses[20 str], matrix (20,5), binary)."""
    binary = read_binary(flat, method, **bin_kw)
    matrix = Bu.fill_matrix(binary, frac)
    answers, statuses = Bu.decide_all(matrix, t_fill, rel)
    return answers, statuses, matrix, binary


def grade(answers, statuses, key=None):
    """Cevapları anahtarla karşılaştırır.
    answers : 20 str ('' boş, 'B' tek, 'CD' çoklu); statuses: Bu.SINGLE / Bu.BLANK / Bu.MULTIPLE
    Döndürür: dict(per_question, correct, wrong, blank, invalid, score, max_score, percent)
      Boş soru BLANK, çoklu işaret INVALID (puan yok); tek işaret anahtarla aynıysa CORRECT, değilse WRONG."""
    key = C.ANSWER_KEY if key is None else key
    if len(answers) != len(key) or len(statuses) != len(key):
        raise ValueError("answers, statuses and key must have the same length")
    per = []
    for a, s, k in zip(answers, statuses, key):
        if s == Bu.BLANK:
            per.append(BLANK)
        elif s == Bu.MULTIPLE:
            per.append(INVALID)
        else:
            per.append(CORRECT if a == k else WRONG)
    n = len(key)
    res = dict(per_question=per, correct=per.count(CORRECT), wrong=per.count(WRONG), blank=per.count(BLANK), invalid=per.count(INVALID))
    res.update(score=res["correct"], max_score=n, percent=100.0 * res["correct"] / n)
    return res


def format_report(res, answers=None, key=None):
    """Sonucu insanın okuyabileceği bir metne çevirir."""
    key = C.ANSWER_KEY if key is None else key
    L = [f"Correct: {res['correct']}  Wrong: {res['wrong']}  Blank: {res['blank']}  Invalid (multiple marks): {res['invalid']}",
         f"Score: {res['score']} / {res['max_score']}  ({res['percent']:.0f}%)"]
    if answers is not None:
        sym = {CORRECT: "✓", WRONG: "✗", BLANK: "·", INVALID: "?"}
        for q, (a, st) in enumerate(zip(answers, res["per_question"])):
            L.append(f"  {q + 1:2d}. read={a or '-':<3} key={key[q]} {sym[st]}")
    return "\n".join(L)


def grade_sheet(flat, key=None, **kw):
    """Baştan sona (düz sayfa -> puan): (result, answers, statuses, matrix, binary) döndürür."""
    answers, statuses, matrix, binary = read_sheet(flat, **kw)
    return grade(answers, statuses, key), answers, statuses, matrix, binary


def load_ground_truth(path="data/ground_truth.csv"):
    """CSV'yi okur -> {foto_adı(.jpg'siz): [20 str]}; boş hücre boş cevap, 'CD' çift işaret demek."""
    gt = {}
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            gt[r["file"].rsplit(".", 1)[0]] = ["".join(sorted(r[f"q{i}"].strip())) for i in range(1, C.NUM_QUESTIONS + 1)]
    return gt


def compare_with_ground_truth(answers, truth):
    """Okunan cevapları elle girdiğimiz doğru cevaplarla soru soru karşılaştırır. Döndürür: (eşleşme listesi, doğruluk 0..1)."""
    ok = ["".join(sorted(a)) == t for a, t in zip(answers, truth)]
    return ok, float(np.mean(ok))


if __name__ == "__main__":
    # Kullanım: python -m src.grade outputs/flat/sheetD_flat_flat.png   (düzleştirilmiş 850x1100 sayfayı okuyup notlandırıyor)
    import sys
    from .alignment import load_gray_png
    if len(sys.argv) != 2:
        raise SystemExit("usage: python -m src.grade <flat_page.png>")
    res, ans, st, M, b = grade_sheet(load_gray_png(sys.argv[1]))
    print(format_report(res, ans))
