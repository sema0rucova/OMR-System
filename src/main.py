"""Uçtan uca OMR: fotoğraf -> puan.   Çalıştırma:  python -m src.main foto.jpg [seçenekler]

Hat (#29): fotoğraf -> gri -> kenar -> morfoloji -> kâğıt köşeleri -> düzleştirme -> ince hizalama -> ikilileştirme
           -> baloncuk doluluğu -> karar -> not. Her aşama kendi modülündedir; burada yalnızca sırayla çağrılır.

Hata yönetimi: kâğıt bulunamazsa (`PaperNotFound`) veya sayfa şablonla eşleşmezse (`SheetMismatch`) anlaşılır bir mesajla
çıkılır; sessizce yanlış puan üretilmez. Okuması belirsiz sorular (yarım dolu işaretler) ayrıca listelenir.
"""
import argparse
import json
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

from . import alignment as A
from . import bubbles as Bu
from . import config as C
from . import grade as G
from . import paper as PP
from . import preprocess as P
from . import register as R
from . import warp as W
from .paper import PaperNotFound

TEMPLATE_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "template_blank.png")
AMBIGUOUS_LO, AMBIGUOUS_HI = 0.20, 0.75          # en dolu şık bu aralıktaysa işaret yalnızca kısmen dolu: okuma belirsiz diye bildirilir (karar kuralından bağımsız uyarı)


class SheetMismatch(Exception):
    """Kâğıt bulundu ama düzleştirilince baloncuk düzeni şablonla eşleşmiyor (yanlış form, çok bulanık, kırpılmış)."""


def load_reference(path=TEMPLATE_PATH):
    return A.load_gray_png(path)


def choose_orientation(gray, corners, reference, accept_ncc=0.6, accept_valid=0.8, min_ncc=0.5):
    """Köşelerin 4 döngüsel kaymasından hangisi şablonla eşleşiyor? (kâğıt yan/ters tutulmuş olabilir)

    Köşelerden kâğıdın hangi ucunun "üst" olduğu anlaşılmaz; 4 olasılığı denemek en sağlam çözümdür. Doğru yönde ham
    düzleştirmede bile medyan NCC ≈ 0.8–0.9 ve geçerli baloncuk oranı 1.0; yanlış yönlerde ≈ 0.17 ve 0 (14 fotoğrafta ölçüldü).
    Önce r=0 denenir; yeterliyse diğerlerine bakılmaz (hız). Döndürür: (corners_ordered, rotation, medyan NCC).
    """
    best = None
    for r in range(4):
        c = np.roll(corners, -r, axis=0)
        flat = W.warp_perspective(gray, c)
        rep, _, _, _ = A.check_alignment(flat, reference)
        score = (rep["valid_frac"], rep["median_ncc"])
        if best is None or score > best[0]:
            best = (score, c, r, rep["median_ncc"], rep["valid_frac"])
        if r == 0 and rep["median_ncc"] >= accept_ncc and rep["valid_frac"] >= accept_valid:
            break
    _, c, r, ncc, valid = best
    if ncc < min_ncc or valid < 0.5:
        raise SheetMismatch(f"A paper was found but its bubble layout does not match the template (similarity {ncc:.2f}). "
                            "Is it the right answer sheet, photographed sharply and fully in frame?")
    return c, r, ncc


def process_gray(gray, key=None, corners=None, refine=True, method=None, reference=None, search_orientation=True, progress=None):
    """Gri fotoğraf -> sonuç sözlüğü. corners verilirse (4,2; TL,TR,BR,BL) köşe bulma atlanır.

    Sonuç: corners, rotation, flat, answers, statuses, matrix, binary, grade (dict), alignment (rapor), uncertain (soru no listesi),
    warnings (metin listesi), seconds (aşama süreleri).
    progress: isteğe bağlı fonksiyon; her aşama başlarken progress("corners"|"orientation"|"warp"|"alignment"|"read") çağrılır (arayüz için).
    """
    def tick(name):
        if progress is not None:
            progress(name)

    ref = load_reference() if reference is None else reference
    t = {}
    clock = time.time()
    warns = []
    tick("corners")
    if corners is None:
        corners = PP.find_paper_corners(gray)
    else:
        corners = np.asarray(corners, dtype=np.float64)
        if corners.shape != (4, 2):
            raise ValueError("corners must be (4,2): TL, TR, BR, BL")
    t["corners"] = time.time() - clock; clock = time.time()
    rot = 0
    tick("orientation")
    if search_orientation:
        corners, rot, _ = choose_orientation(gray, corners, ref)
        if rot:
            warns.append(f"The sheet was photographed rotated; corner order shifted by {rot} step(s).")
    t["orientation"] = time.time() - clock; clock = time.time()
    tick("warp")
    if refine:
        flat, rinfo = R.refine_registration(gray, corners, ref)
        if not rinfo["applied"]:
            warns.append("Fine registration could not be applied (" + (rinfo["note"] or "reason unknown") + "); the raw straightened page was used.")
    else:
        flat = W.warp_perspective(gray, corners)
    t["warp"] = time.time() - clock; clock = time.time()
    tick("alignment")
    rep, _, _, _ = A.check_alignment(flat, ref)
    if not rep["aligned"]:
        warns.append(f"The straightened page could not be aligned exactly with the template (mean offset {rep['mean_px']:.1f} px); please check the results.")
    t["alignment"] = time.time() - clock; clock = time.time()
    tick("read")
    answers, statuses, matrix, binary = G.read_sheet(flat, method=method)
    res = G.grade(answers, statuses, key)
    top = matrix.max(axis=1)
    uncertain = [q for q in range(C.NUM_QUESTIONS) if AMBIGUOUS_LO <= top[q] < AMBIGUOUS_HI]
    if uncertain:
        warns.append("Questions with an uncertain reading (half-filled mark): " + ", ".join(str(q + 1) for q in uncertain))
    t["read"] = time.time() - clock
    return dict(corners=corners, rotation=rot, flat=flat, answers=answers, statuses=statuses, matrix=matrix, binary=binary,
                grade=res, alignment=rep, uncertain=uncertain, warnings=warns, seconds=t)


def process_file(path, **kw):
    """Fotoğraf dosyası -> sonuç sözlüğü (+ photo_shape)."""
    gray = P.load_gray(path)
    out = process_gray(gray, **kw)
    out["photo_shape"] = gray.shape
    out["gray"] = gray
    return out


# --------------------------------------------------------------------------
# Çıktılar
# --------------------------------------------------------------------------
def overlay_image(result, key=None):
    """Düz sayfa üstüne okunan işaretleri çizer: yeşil = doğru, kırmızı = yanlış, turuncu = çoklu/geçersiz, gri halka = boş şık."""
    key = C.ANSWER_KEY if key is None else key
    img = Image.fromarray(np.clip(result["flat"], 0, 255).astype(np.uint8), mode="L").convert("RGB")
    d = ImageDraw.Draw(img)
    green, red, orange, gray = (0, 160, 90), (214, 48, 49), (244, 114, 48), (150, 150, 150)
    for q in range(C.NUM_QUESTIONS):
        marked = set(result["answers"][q])
        for o, letter in enumerate(C.OPTIONS):
            cx, cy = C.bubble_center(q, o)
            r = C.BUBBLE_R + 5
            if letter in marked:
                if result["statuses"][q] == Bu.MULTIPLE:
                    col = orange
                else:
                    col = green if letter == key[q] else red
                d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=3)
            elif result["statuses"][q] == Bu.BLANK and letter == key[q]:
                d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=gray, width=1)     # boş bırakılan sorunun doğru şıkkı
    g = result["grade"]
    d.text((20, 20), f"Puan: {g['score']}/{g['max_score']}", fill=(0, 0, 0))
    return img


def corners_overlay(result):
    """Fotoğrafın (küçültülmüş) üstüne bulunan kâğıt köşelerini çizer."""
    gray = result["gray"]
    k = max(1, int(np.ceil(max(gray.shape) / 800)))
    small = P.shrink(gray, 800) if k > 1 else gray
    img = Image.fromarray(np.clip(small, 0, 255).astype(np.uint8), mode="L").convert("RGB")
    d = ImageDraw.Draw(img)
    c = (result["corners"] - (k - 1) / 2.0) / k
    pts = [tuple(p) for p in c] + [tuple(c[0])]
    d.line(pts, fill=(0, 200, 140), width=3)
    for name, p in zip(("TL", "TR", "BR", "BL"), c):
        d.ellipse([p[0] - 6, p[1] - 6, p[0] + 6, p[1] + 6], fill=(214, 48, 49))
        d.text((p[0] + 8, p[1] + 8), name, fill=(255, 255, 0))
    return img


def save_debug(result, outdir, name, key=None):
    os.makedirs(outdir, exist_ok=True)
    paths = {}
    paths["flat"] = A.save_gray(result["flat"], os.path.join(outdir, f"{name}_flat.png"))
    A.save_gray(result["binary"] * 255.0, os.path.join(outdir, f"{name}_binary.png"))
    overlay_image(result, key).save(os.path.join(outdir, f"{name}_result.png"))
    corners_overlay(result).save(os.path.join(outdir, f"{name}_corners.png"))
    with open(os.path.join(outdir, f"{name}_result.json"), "w", encoding="utf-8") as f:
        json.dump(to_jsonable(result), f, ensure_ascii=False, indent=1)
    return paths


def to_jsonable(result):
    g = result["grade"]
    return dict(corners=np.round(result["corners"], 2).tolist(), rotation=result["rotation"], answers=result["answers"],
                statuses=result["statuses"], per_question=g["per_question"], correct=g["correct"], wrong=g["wrong"],
                blank=g["blank"], invalid=g["invalid"], score=g["score"], max_score=g["max_score"],
                fill_ratios=np.round(result["matrix"], 3).tolist(), alignment_mean_px=round(result["alignment"]["mean_px"], 2),
                aligned=bool(result["alignment"]["aligned"]), uncertain=[q + 1 for q in result["uncertain"]],
                warnings=result["warnings"], seconds={k: round(v, 3) for k, v in result["seconds"].items()})


def format_result(result, key=None, path=None):
    L = []
    if path:
        L.append(f"File: {path}")
    L.append(G.format_report(result["grade"], result["answers"], key))
    for w in result["warnings"]:
        L.append("WARNING: " + w)
    L.append(f"Alignment: mean offset {result['alignment']['mean_px']:.2f} px; total time {sum(result['seconds'].values()):.1f} s")
    return "\n".join(L)


def parse_key(s):
    s = s.strip().upper()
    if len(s) != C.NUM_QUESTIONS or any(ch not in C.OPTIONS for ch in s):
        raise argparse.ArgumentTypeError(f"the answer key must be {C.NUM_QUESTIONS} letters from {C.OPTIONS}; given: {s!r}")
    return list(s)


def parse_corners(s):
    v = [float(x) for x in s.replace(";", ",").split(",")]
    if len(v) != 8:
        raise argparse.ArgumentTypeError("--corners expects 8 numbers: x1,y1,x2,y2,x3,y3,x4,y4 (TL,TR,BR,BL)")
    return np.array(v).reshape(4, 2)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m src.main", description="Reads and grades the optical answer sheet in a photo.")
    ap.add_argument("photo", nargs="+", help="answer sheet photo(s)")
    ap.add_argument("--key", type=parse_key, help="answer key, 20 letters (default config.ANSWER_KEY)")
    ap.add_argument("--out", help="save intermediate images and JSON to this folder (straightened page, binary, marked result, corners)")
    ap.add_argument("--corners", type=parse_corners, help="give the corners manually: x1,y1,...,x4,y4 (TL,TR,BR,BL); skips automatic detection")
    ap.add_argument("--no-refine", action="store_true", help="turn off fine registration")
    ap.add_argument("--method", default=None, choices=["otsu", "adaptive", "fixed"], help="binarization method (default: config.BINARIZE_METHOD = adaptive)")
    ap.add_argument("--json", action="store_true", help="print the result as JSON")
    a = ap.parse_args(argv)
    ref = load_reference()
    code = 0
    for path in a.photo:
        try:
            res = process_file(path, key=a.key, corners=a.corners, refine=not a.no_refine, method=a.method, reference=ref)
        except (PaperNotFound, SheetMismatch) as e:
            print(f"ERROR ({path}): {e}", file=sys.stderr)
            code = 2
            continue
        except (OSError, ValueError) as e:
            print(f"ERROR ({path}): the photo could not be read/processed: {e}", file=sys.stderr)
            code = 2
            continue
        if a.json:
            print(json.dumps(dict(file=path, **to_jsonable(res)), ensure_ascii=False))
        else:
            print(format_result(res, a.key, path))
        if a.out:
            save_debug(res, a.out, os.path.splitext(os.path.basename(path))[0], a.key)
    return code


if __name__ == "__main__":
    sys.exit(main())
