"""Builds report/OMR_Presentation.pptx (python-pptx).  Run from the repo root:  python report/build_slides.py
10-minute talk: Roujina Ghasemi ~5 min (slides 1-6), Sama Orujova ~5 min (slides 7-11), then a shared live demo (slide 12).
Speaker notes hold the timing and key words; the full script is in report/OMR_Presentation_Prep.docx."""
import os

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "outputs")
NAVY = RGBColor(0x12, 0x35, 0x5B)     # Roujina
TEAL = RGBColor(0x0F, 0x76, 0x6E)     # Sama
INK = RGBColor(0x1F, 0x26, 0x33)
GREY = RGBColor(0x5A, 0x63, 0x70)
LIGHT = RGBColor(0xF1, 0xF4, 0xF8)
WHITE = RGBColor(255, 255, 255)
AMBER = RGBColor(0xB4, 0x53, 0x09)
FONT = "Calibri"
WHO = {"R": ("Roujina", NAVY), "S": ("Sama", TEAL), "B": ("Roujina + Sama", GREY)}

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
blank = prs.slide_layouts[6]
count = [0]


def text(s, x, y, w, h, lines, size=20, bold=False, color=INK, align=None, anchor=None, font=FONT):
    box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    if anchor:
        tf.vertical_anchor = anchor
    for i, line in enumerate(lines if isinstance(lines, list) else [lines]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run()
        r.text = line
        r.font.size, r.font.bold, r.font.name = Pt(size), bold, font
        r.font.color.rgb = color
        p.space_after = Pt(6)
        if align:
            p.alignment = align
    return box


def bullets(s, items, x, y, w, h, size=20):
    """items: str or (str, level) ; level 1 = sub point"""
    box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    for i, it in enumerate(items):
        t, lvl = (it, 0) if isinstance(it, str) else it
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run()
        r.text = ("•  " if lvl == 0 else "–  ") + t
        r.font.size = Pt(size if lvl == 0 else size - 3)
        r.font.name, r.font.color.rgb = FONT, INK if lvl == 0 else GREY
        p.level = 0
        p.space_after = Pt(7)
        if lvl:
            p.runs[0].text = "      " + p.runs[0].text
    return box


def new(title, who, notes):
    s = prs.slides.add_slide(blank)
    count[0] += 1
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(0.12))
    bar.fill.solid(); bar.fill.fore_color.rgb = WHO[who][1]; bar.line.fill.background()
    text(s, 0.6, 0.3, 10.2, 0.9, title, 30, True, NAVY)
    tag = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(10.9), Inches(0.38), Inches(1.95), Inches(0.42))
    tag.fill.solid(); tag.fill.fore_color.rgb = WHO[who][1]; tag.line.fill.background()
    tf = tag.text_frame; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    r = tf.paragraphs[0].add_run(); r.text = WHO[who][0]; r.font.size = Pt(14); r.font.bold = True; r.font.name = FONT; r.font.color.rgb = WHITE
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER
    text(s, 12.2, 7.0, 0.9, 0.4, str(count[0]), 12, False, GREY, PP_ALIGN.RIGHT)
    s.notes_slide.notes_text_frame.text = notes
    return s


def pic(s, fname, x, y, w, h):
    path = os.path.join(OUT, fname)
    iw, ih = Image.open(path).size
    sc = min(w / iw, h / ih)
    pw, ph = iw * sc, ih * sc
    s.shapes.add_picture(path, Inches(x + (w - pw) / 2), Inches(y), Inches(pw), Inches(ph))


def box(s, x, y, w, h, label, fill, size=16, color=WHITE, bold=True):
    b = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    b.fill.solid(); b.fill.fore_color.rgb = fill; b.line.fill.background()
    tf = b.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, ln in enumerate(label.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = ln; r.font.size = Pt(size if i == 0 else size - 3); r.font.bold = bold and i == 0
        r.font.name, r.font.color.rgb = FONT, color
    return b


def arrow(s, x, y, w=0.35):
    a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(0.3))
    a.fill.solid(); a.fill.fore_color.rgb = GREY; a.line.fill.background()


def table(s, rows, x, y, widths, size=15, rowh=0.5, bold_last=False):
    t = s.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(sum(widths)), Inches(rowh * len(rows))).table
    for j, w in enumerate(widths):
        t.columns[j].width = Inches(w)
    for i, r in enumerate(rows):
        for j, c in enumerate(r):
            cell = t.cell(i, j)
            cell.text = c
            cell.margin_left = cell.margin_right = Inches(0.08)
            for p in cell.text_frame.paragraphs:
                for run in p.runs:
                    run.font.size = Pt(size); run.font.name = FONT
                    run.font.bold = (i == 0) or (bold_last and i == len(rows) - 1)
                    run.font.color.rgb = WHITE if i == 0 else INK
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if i == 0 else (LIGHT if i % 2 else WHITE)
    return t


# ============================================================ 1 title (Roujina, 0:20)
s = prs.slides.add_slide(blank); count[0] += 1
s.background.fill.solid(); s.background.fill.fore_color.rgb = NAVY
text(s, 0.8, 1.5, 11.7, 1.3, "Automated OMR System", 50, True, WHITE)
text(s, 0.8, 2.8, 11.7, 1.2, "Grading a multiple-choice answer sheet from a phone photo — every image-processing step written from scratch in NumPy", 24, False, RGBColor(0xDD, 0xE6, 0xF2))
text(s, 0.8, 4.5, 11.7, 1.8, ["CENG471 Introduction to Image Processing · Project ID8 · 2026–2027 Fall",
                              "Roujina Ghasemi (23118080406) — pre-processing, edges, paper detection",
                              "Sama Orujova (23118080401) — homography, warping, reading and grading"], 19, False, RGBColor(0xDD, 0xE6, 0xF2))
s.notes_slide.notes_text_frame.text = ("[Roujina, 0:20] Introduce both of us and the split: I present the first half of the pipeline (photo to paper corners), Sama presents the second half "
                                       "(corners to score) and the results. Then we demo together. Full script: OMR_Presentation_Prep.docx.")

# ============================================================ 2 problem + pipeline (Roujina, 0:45)
s = new("Problem and pipeline", "R", "[Roujina, 0:45] Input one phone photo, output answer per question and score. Difficulties: perspective, shadow, blur, print errors. "
        "Our rule: image processing written by us, NumPy only, no OpenCV. Success criteria: all answers right, no silent wrong grade, few seconds per photo. "
        "Show the pipeline: blue boxes are my part, teal boxes are Sama's.")
bullets(s, ["Input: one phone photo of a printed 20-question sheet (options A–E)",
            "Output: answer per question (marked / blank / multiple) and a score",
            "Difficulty: tilt and perspective, shadows, dim light, blur, print errors",
            "Rule: NumPy only — no OpenCV, no scikit-image in src/",
            "Success: all answers correct and never a silent wrong grade"], 0.6, 1.3, 12.1, 3.2, 21)
xs = [0.55, 2.35, 4.15, 5.95, 7.75, 9.55, 11.35]
labels = [("Photo", GREY, ""), ("Edges", NAVY, "Gaussian · Sobel\nNMS · Otsu"), ("Paper corners", NAVY, "components · hull\nline fit"),
          ("Homography", TEAL, "DLT 8×8"), ("Rectified page", TEAL, "inverse map\nbilinear"), ("Fill ratio", TEAL, "adaptive\nthreshold"), ("Score", TEAL, "decision\ngrading")]
for x, (lab, col, sub) in zip(xs, labels):
    box(s, x, 4.9, 1.5, 1.35, lab + ("\n" + sub if sub else ""), col, 15)
for x in xs[:-1]:
    arrow(s, x + 1.52, 5.45, 0.26)
text(s, 0.6, 6.5, 12, 0.5, "Blue = Roujina (task list #6–#17)     Teal = Sama (#18–#28)     Both: template, data, main program, tuning, report, demo", 14, False, GREY)

# ============================================================ 3 related work (Roujina, 0:40)
s = new("Related work and our position", "R", "[Roujina, 0:40] Two central studies. Hernandez-Mier 2025: scanned sheets, Otsu + homography + morphology, 99.95 % of answers over 6029 sheets. "
        "Eyegrade 2013: webcam, adaptive threshold + Hough lines, 97 % of decisions, 7.7 s per sheet. Open-source OMR tools and the PyImageSearch tutorial use OpenCV for every geometric step; "
        "we only read their documentation and reused no code. Our position: same classical chain, written from scratch, for phone photos, plus an analysis of failure modes. "
        "We do not claim to beat their numbers: different, larger datasets.")
table(s, [["Work", "Input", "Method", "Reported result"],
          ["Hernández-Mier et al. 2025 (J. Imaging)", "6,029 flatbed scans", "Otsu, homography, morphology", "99.95 % answers, 1.04 s/sheet"],
          ["Arias Fisteus et al. 2013 (Eyegrade)", "webcam", "adaptive threshold, Hough lines", "97 % decisions, 7.7 s/sheet"],
          ["OMRChecker, Open-MCR, PyImageSearch", "photos / scans", "OpenCV based", "documentation read only; no code reused"]],
      0.6, 1.5, [4.1, 2.4, 3.1, 2.7], 16, 0.7)
bullets(s, ["Ours: the same classical chain, but written from scratch and aimed at phone photos",
            "Added: template-based registration and a failure-mode study (what breaks, and does it fail loudly?)",
            "Not claimed: beating published accuracy — their data sets are different and much larger"], 0.6, 4.7, 12.1, 2.2, 19)

# ============================================================ 4 data (Roujina, 0:30)
s = new("Data: 14 photos of 6 filled sheets", "R", "[Roujina, 0:30] Self-collected data, no public benchmark. We printed our own sheet, filled it according to a plan with deliberate hard cases "
        "and photographed it flat, tilted, in shadow and in dim light. Ground truth comes from the filling plan, not from the algorithm. There is no training, so no train/test split; "
        "we tuned and tested on the same 14 photos, which is a limitation we state in the report.")
pic(s, "report_fig_dataset.png", 0.5, 1.3, 6.6, 5.6)
bullets(s, ["14 photos (3 at 12 MP, 11 at ≈1 MP), 6 sheets A–F, 280 labelled questions",
            "Conditions: flat, tilted left / right / top, shadow, dim light",
            "Hard cases: overflowing marks, wrong, blank, double and half-filled bubbles, pencil",
            "Ground truth = our filling plan (268 single, 6 blank, 6 multiple)",
            "No training in the system → no split; tuned and tested on the same photos (limitation)"], 7.4, 1.5, 5.5, 5.2, 18)

# ============================================================ 5 edges (Roujina, 1:20)
s = new("Edge detection and morphology", "R", "[Roujina, 1:20] Gaussian smoothing with sigma 1.5 removes paper texture. Sobel gives horizontal and vertical derivatives; magnitude is the square root of the sum of squares. "
        "Non-maximum suppression keeps only local maxima along the gradient so edges are one pixel wide. Otsu picks the threshold automatically; important detail: it is computed BEFORE NMS, "
        "our first version did it after and lost the weak outer border. Closing 3x3 bridges one-pixel gaps. We tested opening too: on thin edges it deletes them (F1 dropped to 0), so only closing is used. "
        "Parameter study: sigma 1 to 4, closing variants and threshold choices all find the paper in 14 of 14 photos.")
pic(s, "stage2_fig1_pipeline.png", 0.5, 1.3, 7.3, 4.2)
bullets(s, ["Gray → Gaussian σ = 1.5 (separable, own convolution)",
            "Sobel: |∇I| = √(Gx² + Gy²), direction θ = atan2(Gy, Gx)",
            "Non-maximum suppression → 1-pixel edges",
            "Otsu threshold on the magnitudes — computed before NMS",
            "Closing 3×3 joins gaps; opening rejected (kills thin lines)"], 8.0, 1.4, 5.0, 4.6, 18)
text(s, 0.6, 5.9, 12.2, 0.9, "Checked: σ = 1…4, closing variants, NMS off → paper found in 14 / 14 photos; max corner shift ≤ 1 px (3.6 px with NMS off)", 17, True, TEAL)

# ============================================================ 6 paper (Roujina, 1:20)
s = new("Finding the paper: edges to four corners", "R", "[Roujina, 1:20] From the edge map: label 8-connected components with BFS, take the three largest. Convex hull with Andrew's monotone chain. "
        "Among hull vertices choose the 4 that give the largest-area quadrilateral. Validity checks: area 10 to 99.5 percent, convex, side ratio at most 6; otherwise we raise 'paper not found'. "
        "Then refine: a rounded paper corner would bias the hull, so we fit a total-least-squares line to the edge points of each side with outlier rejection and intersect neighbouring lines. "
        "Corners are ordered TL, TR, BR, BL and handed to Sama. Takes 0.09 seconds. Hand-over to Sama.")
pic(s, "stage3_fig1_pipeline.png", 0.5, 1.25, 7.6, 4.6)
bullets(s, ["8-connected components (BFS) → 3 largest",
            "Convex hull (Andrew) → best 4-vertex quadrilateral",
            "Checks: area 10–99.5 %, convex, side ratio ≤ 6, else 'paper not found'",
            "Line fit per side (TLS + outlier rejection) → intersect → corners",
            "Output: corners TL, TR, BR, BL → Sama"], 8.3, 1.4, 4.7, 4.6, 18)
text(s, 0.6, 6.0, 12.2, 0.9, "Corner finding: 0.09 s per photo.  Handing over to Sama →", 18, True, NAVY)

# ============================================================ 7 homography + warp (Sama, 1:15)
s = new("Homography and warping", "S", "[Sama, 1:15] Four corner pairs give eight linear equations: the DLT builds an 8x8 system, h33 fixed to 1, solved by our own Gaussian elimination with pivoting. "
        "Hartley normalization of the points lowers the condition number from about 10^7 to 3.4. Target: the whole A4 paper in template coordinates, because the template sits inside a 15 mm print margin. "
        "Warping uses inverse mapping: for each output pixel compute the source with H inverse. Forward mapping would leave 56 to 66 percent of the output empty. Bilinear interpolation, with a block prefilter for 12 MP photos "
        "to avoid aliasing. An affine map is not enough: on tilted pages the mean error is 64 to 214 px, bubble radius is 12 px. One pitfall: shifting the corner order gives zero reprojection error but a rotated page, "
        "so we test the four orientations with NCC.")
pic(s, "stage4_fig1_concept.png", 0.5, 1.3, 6.6, 4.4)
bullets(s, ["DLT: 4 point pairs → 8×8 system, own Gaussian elimination",
            "Hartley normalisation: condition number ≈10⁷ → 3.4",
            "Target = whole A4 paper in template coordinates (15 mm margin)",
            "Inverse mapping + bilinear: no holes (forward leaves 56–66 % empty)",
            "Affine is not enough: 64–214 px mean error on tilted pages (bubble radius 12 px)",
            "Corner order is checked by NCC (4 rotations)"], 7.3, 1.4, 5.7, 5.3, 18)
text(s, 0.6, 5.95, 6.4, 0.9, "src: homography.py, warp.py", 15, False, GREY)

# ============================================================ 8 print geometry (Sama, 1:00)
s = new("Finding: print geometry, not corners, limited alignment", "S", "[Sama, 1:00] We measured how far every bubble ring is from the template after warping. Expectation: better corners give better alignment. Result: no. "
        "Crude corners 5.2 px, hull 7.4, line fit 6.9. The offsets were the same in every photo, so they were systematic, not random corner noise. The printer had scaled the sheet by about minus 0.9 percent horizontally and shifted it about 5 px vertically. "
        "So we added a fine registration: compare each printed ring with the blank template by normalised cross-correlation, fit an affine displacement, correct the target and warp once more. Mean misalignment 0.57 px. "
        "Honest caveat: after registration the metric is partly self-referential; the independent evidence is read accuracy and the unmarked fill ratio of 0.00.")
table(s, [["Corner method", "Mean misalignment", "Wrong answers (of 280)", "Exact scores"],
          ["Crude end points", "5.21 px", "1", "13 / 14"],
          ["Hull quadrilateral", "7.43 px", "1", "13 / 14"],
          ["Hull + line fit", "6.90 px", "1", "13 / 14"],
          ["+ fine registration (final)", "0.57 px", "0", "14 / 14"]], 0.6, 1.4, [4.3, 2.8, 3.0, 2.0], 17, 0.65, True)
bullets(s, ["Offsets were the same in every photo → systematic, not random corner noise",
            "Cause: print scale ≈ −0.9 % horizontally and ≈ −5 px vertical offset",
            "Fix: compare printed rings with the template (NCC) → affine → warp again",
            "Caveat: after registration the metric is self-referential; independent evidence = reading accuracy and unmarked fill 0.00"], 0.6, 4.9, 12.1, 2.2, 19)

# ============================================================ 9 reading (Sama, 0:50)
s = new("Reading the bubbles and grading", "S", "[Sama, 0:50] On the registered page we binarise with an adaptive local mean: window 61, factor 0.15, computed with an integral image. "
        "Why adaptive: with global Otsu a shadow gradient misread bubbles silently; I show this on the results slide. Fill ratio: fraction of dark pixels inside a disk of 0.6 radius, so the printed ring is excluded. "
        "Decision: below 0.40 is blank; marked options are those at least 0.7 times the maximum; one means answer, several mean multiple, which is invalid. Score is correct out of 20. "
        "This grading policy is our assumption. Half-filled bubbles get flagged as uncertain between 0.20 and 0.75.")
bullets(s, ["Binarise: adaptive local mean (window 61, c = 0.15, integral image)",
            "Fill ratio = dark pixels in a disk of 0.6·R (ring excluded)",
            "Blank if max < 0.40; marked if ≥ max(0.40, 0.7·max)",
            "1 marked = answer · several = multiple (invalid) · none = blank",
            "Score = correct / 20; uncertain flag for fill in [0.20, 0.75)"], 0.6, 1.4, 7.2, 5.2, 19)
pic(s, "stage8_fig5_graded_overlay.png", 8.0, 1.3, 5.0, 5.4)

# ============================================================ 10 results (Sama, 1:00)
s = new("Results", "S", "[Sama, 1:00] 280 of 280 answers correct, all 14 scores exact, mean misalignment 0.57 px, 3 to 6 seconds per photo. Marked bubbles have fill at least 0.64, unmarked at most 0.00, "
        "so the threshold 0.40 sits in the middle of a plateau: zero errors from 0.05 to 0.60. Stress test: 3 photos, 22 degradations, 66 runs: 46 correct, 20 explicit error messages, zero silent wrong grades. "
        "Noise, blur sigma 2, darkness, contrast, 90 and 180 degree rotation are fine; blur sigma 4 and more, resolution 320 and below, cropped border are rejected with a message. "
        "Main lesson: with global Otsu a gradient shadow caused silent misreads in 4 of 6 cases; the adaptive threshold fixed it. We chose it after seeing this test, so that is not an independent validation. "
        "Same 14 photos were used for tuning and testing.")
text(s, 0.6, 1.3, 3.9, 1.0, "280 / 280", 46, True, TEAL)
text(s, 0.6, 2.2, 3.9, 0.5, "answers read correctly, 14 / 14 exact scores", 16, False, GREY)
text(s, 4.7, 1.3, 3.9, 1.0, "0.57 px", 46, True, TEAL)
text(s, 4.7, 2.2, 3.9, 0.5, "mean bubble misalignment", 16, False, GREY)
text(s, 8.8, 1.3, 4.3, 1.0, "0 silent", 46, True, TEAL)
text(s, 8.8, 2.2, 4.3, 0.5, "wrong grades in 66 stress runs", 16, False, GREY)
bullets(s, ["Stress test: 46 correct · 20 explicit error messages · 0 silent misreads",
            ("Fine: noise σ ≤ 50, blur σ = 2, dark ×0.12, low contrast, rotation 90°/180°, shadow", 1),
            ("Rejected with a message: blur σ ≥ 4, ≤ 320 px, cropped border, no paper", 1),
            "Threshold plateau: 0 errors for 0.05 … 0.60 (we use 0.40)",
            "Lesson: global Otsu failed silently under shadow → adaptive threshold (chosen after seeing this test)",
            "Honest caveat: tuned and tested on the same 14 photos"], 0.6, 3.0, 7.8, 4.0, 18)
pic(s, "stage9_fig2_threshold.png", 8.7, 3.0, 4.4, 3.4)

# ============================================================ 11 limits + learning (Sama, 0:45)
s = new("Limitations and what we learned", "S", "[Sama, 0:45] Limitations: 14 photos, one printer and one phone, no independent test set; fixed 20x5 layout; paper must be flat with four visible corners; "
        "half-filled marks depend on one threshold. Learning: better corners did not help because the print geometry dominated; a global threshold fails silently under shadow; "
        "and mutation checks, breaking code on purpose, show whether tests can fail. Each of us adds one personal sentence here. Then hand over to the demo.")
bullets(s, ["Limits: 14 photos / 1 printer / 1 phone; fixed 20×5 layout; flat paper with 4 visible corners",
            "Half-filled bubbles depend on one threshold (flagged as uncertain)",
            "Learned: measure before assuming — corner accuracy was not the bottleneck",
            "Learned: a failure must be loud — explicit errors beat silent wrong grades",
            "Learned: tests need mutation checks, and tuning data ≠ test data",
            "Next: independent test set, configurable layout, faster code"], 0.6, 1.4, 12.1, 4.2, 20)
text(s, 0.6, 5.9, 12.1, 0.9, "Learning outcomes — Roujina: [one sentence]    Sama: [one sentence]", 17, True, AMBER)

# ============================================================ 12 demo (both)
s = new("Live demo", "B", "[Both, ~3 min extra] Run on our laptop, offline. Roujina starts and shows the first half on a tilted photo (corners overlay). Sama runs the grading cases: double marks, half-filled, "
        "shadow, and the error cases. Backup if the run fails: outputs/demo images and the screenshots in the report. See the prep file for the exact commands and what to say.")
rows = [["Step", "Who", "Command (repo root)", "Show"],
        ["1", "Roujina", "python -m src.main data/photos/sheetB_left_tilt.jpg --out outputs/demo", "corners overlay, rectified page"],
        ["2", "Sama", "python -m src.main data/photos/sheetD_flat.jpg", "double marks → 'multiple', score 17/20"],
        ["3", "Sama", "python -m src.main data/photos/sheetE_left_tilt.jpg", "half-filled bubbles, uncertain flag"],
        ["4", "Roujina", "python -m src.main data/demo/shadow80_sheetF.jpg", "strong shadow still read correctly"],
        ["5", "Both", "python -m src.main data/demo/blur6_sheetB.jpg", "clear error message, exit code 2"]]
table(s, rows, 0.5, 1.4, [0.7, 1.3, 7.3, 3.7], 13, 0.7)
text(s, 0.6, 5.7, 12.2, 1.2, ["Code to open if asked: edges.py (sobel, non_max_suppression) · paper.py · homography.py (compute_homography) · warp.py (bilinear_sample) · bubbles.py (decide) · main.py (process_gray)"], 15, False, GREY)

prs.save(os.path.join(ROOT, "report", "OMR_Presentation.pptx"))
print("saved", count[0], "slides")
