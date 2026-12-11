"""Builds report/OMR_Presentation.pptx (python-pptx). Run: python report/build_slides.py
Edit TEAM below (red placeholders) and run again."""
import os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "outputs")
NAVY, INK, GREY, RED, LIGHT = RGBColor(0x12, 0x35, 0x5B), RGBColor(0x22, 0x28, 0x33), RGBColor(0x5A, 0x63, 0x70), RGBColor(0xC0, 0, 0), RGBColor(0xF4, 0xF6, 0xF9)
prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
blank = prs.slide_layouts[6]


def tb(slide, x, y, w, h, text, size=20, bold=False, color=INK, align=None, font="Calibri"):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    lines = text if isinstance(text, list) else [text]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run()
        r.text = line
        r.font.size, r.font.bold, r.font.name = Pt(size), bold, font
        r.font.color.rgb = (RGBColor(0xFF, 0xA0, 0xA0) if color == RGBColor(0xDD, 0xE6, 0xF2) else RED) if "[" in line and "]" in line and "TEAM" in line.upper() else color
        p.space_after = Pt(8)
        if align:
            p.alignment = align
    return box


def slide(title, notes="", n=[0]):
    s = prs.slides.add_slide(blank)
    n[0] += 1
    bar = s.shapes.add_shape(1, 0, 0, prs.slide_width, Inches(0.12))
    bar.fill.solid(); bar.fill.fore_color.rgb = NAVY; bar.line.fill.background()
    tb(s, 0.6, 0.3, 12.1, 0.9, title, 32, True, NAVY)
    tb(s, 12.2, 7.0, 0.9, 0.4, str(n[0]), 12, False, GREY, PP_ALIGN.RIGHT)
    s.notes_slide.notes_text_frame.text = notes
    return s


def pic(s, fname, x, y, w=None, h=None):
    path = os.path.join(OUT, fname)
    iw, ih = Image.open(path).size
    if w and h:
        sc = min(w / iw, h / ih); w, h = iw * sc, ih * sc
    elif w:
        h = w * ih / iw
    else:
        w = h * iw / ih
    s.shapes.add_picture(path, Inches(x), Inches(y), Inches(w), Inches(h))


def bullets(s, items, x=0.6, y=1.4, w=12.1, size=22):
    tb(s, x, y, w, 5.5, ["•  " + i for i in items], size)


# 1 title
s = prs.slides.add_slide(blank)
s.background.fill.solid(); s.background.fill.fore_color.rgb = NAVY
tb(s, 0.8, 1.6, 11.7, 1.8, "Automated OMR System", 48, True, RGBColor(255, 255, 255))
tb(s, 0.8, 3.0, 11.7, 1.2, "Grading a multiple-choice answer sheet from a phone photo, with image-processing steps written from scratch", 24, False, RGBColor(0xDD, 0xE6, 0xF2))
tb(s, 0.8, 5.0, 11.7, 1.6, ["CENG471 Introduction to Image Processing · Project ID8", "Sama Orujova (23118080401) · Roujina Ghasemi (23118080406)", "2026–2027 Fall"], 18, False, RGBColor(0xDD, 0xE6, 0xF2))
s.notes_slide.notes_text_frame.text = "Introduce the team and the topic (about 30 s). Speaker: [TEAM: assign who presents which slides]. Total plan: 10–12 minutes talk, then live demo, then Q&A."

# 2 problem
s = slide("The problem", "Why OMR: scanners need special hardware; a phone is enough but adds perspective, shadow, blur, noise. Our rule: no OpenCV/skimage in src/ — every step is ours. Input: one photo, 20 questions x 5 options. Output: answer per question (blank / multiple / marked), score.")
bullets(s, ["Input: one phone photo of a printed 20-question sheet (options A–E)",
            "Output: per question — marked option, blank, or multiple marks; score vs. answer key",
            "Difficulties: tilt and perspective, shadows, dim light, blur, noise, print errors",
            "Constraint: NumPy only. No OpenCV, no scikit-image in src/ (SciPy only in tests)",
            "Data: 14 photos of 6 differently filled sheets (280 questions), with deliberately hard cases"])

# 3 pipeline
s = slide("Pipeline", "Walk through the figure left to right: gray -> Gaussian -> Sobel -> NMS -> Otsu -> closing -> components -> hull -> quadrilateral -> corners -> homography -> warp -> registration -> fill ratio -> decision. Mention shrink to 640 px for speed and back-mapping with (k-1)/2.")
pic(s, "stage3_fig1_pipeline.png", 0.6, 1.3, w=12.1, h=5.5)

# 4 paper
s = slide("Finding the paper: edges to four corners", "Sobel gives gradient; NMS thins edges to 1 px; Otsu picks the threshold automatically (computed BEFORE NMS - our first version did it after and broke the border). Closing 3x3 bridges gaps (opening would delete 1 px lines). Components -> 3 largest -> convex hull (Andrew) -> max-area quadrilateral with validity checks -> robust line fit per side and intersection.")
pic(s, "stage2_fig1_pipeline.png", 0.5, 1.3, w=7.4)
bullets(s, ["Gaussian σ=1.5 → Sobel → NMS → Otsu → closing 3×3", "8-connected components → convex hull → best quadrilateral", "Checks: area 10–99.5 %, convex, side ratio ≤ 6 → else clear error", "Line fit per side (TLS + outlier rejection), intersect → corners"], x=8.1, y=1.4, w=4.8, size=18)

# 5 homography
s = slide("Homography and warping", "4 corners -> 8 equations -> 8x8 system, h33=1. Own Gaussian elimination with partial pivoting; Hartley normalisation lowers condition number from ~1e7 to ~3.4. Target = A4 paper corners in template coordinates (-70.7 ... 1330.7) because the template is printed inside a 15 mm margin. Inverse mapping avoids holes (forward mapping leaves 56-66 % empty); bilinear interpolation; prefilter on 12 MP photos to avoid aliasing. Pitfall: shifting the corner order gives zero reprojection error but a rotated page -> orientation check by NCC.")
pic(s, "stage4_fig1_concept.png", 0.5, 1.3, w=7.4)
bullets(s, ["DLT: 4 point pairs → 8×8 linear system, own Gaussian elimination", "Target: A4 corners in template coordinates (template has a 15 mm margin)", "Inverse mapping + bilinear interpolation (no holes)", "Orientation: 4 corner shifts tested by ring NCC; wrong ≈ 0.17, right ≥ 0.82"], x=8.1, y=1.4, w=4.8, size=18)

# 6 key finding
s = slide("Surprise: better corners did not give better alignment", "Table: crude 5.21 px, hull 7.43, line fit 6.90. Offsets were the same in every photo (systematic) -> not random corner noise. Implied-corner scatter 2.1-2.8 px. Cause: printer scale ~ -0.9 % horizontal, ~5 px vertical offset (affine residual 0.55 px). Fix: register against the printed rings (NCC), fit affine displacement, correct target, warp again -> 0.57 px. Caveat to say aloud: after registration this metric is self-referential; independent evidence is read accuracy and unmarked fill ratio 0.00.")
pic(s, "stage3_fig3_alignment.png", 0.5, 1.3, w=7.6)
tb(s, 8.3, 1.4, 4.7, 5.5, ["Mean bubble misalignment (14 photos)", "Crude end points: 5.21 px", "Hull quadrilateral: 7.43 px", "Hull + line fit: 6.90 px", "+ fine registration: 0.57 px", "", "Cause: print geometry (≈ −0.9 % scale, ≈ −5 px offset), not corner error", "Caveat: metric is self-referential after registration"], 18)

# 7 reading
s = slide("Reading the bubbles", "Binarise (adaptive local mean, window 61, c 0.15 via integral image; Otsu on answer area only is the alternative). Fill ratio = fraction of dark pixels in a disk of radius 0.6R, so the printed ring is excluded. Decision: below 0.40 blank; marked = ratio >= max(0.40, 0.7*max); one = single, several = multiple (invalid). Score = correct/20, no penalty. The grading policy is our assumption.")
pic(s, "stage8_fig5_graded_overlay.png", 7.4, 1.3, w=5.5, h=5.5)
bullets(s, ["Binarise: adaptive local mean (integral image)", "Fill ratio in a disk 0.6·R (ring excluded)", "Blank if max < 0.40; marked if ≥ max(0.40, 0.7·max)", "One mark → answer; several → multiple (invalid)", "Score = correct / 20, no negative marking"], x=0.6, y=1.4, w=6.8, size=20)

# 8 results
s = slide("Results on the 14 photos", "280/280 correct, 14/14 scores. Lowest marked fill 0.61, highest unmarked 0.00; the threshold sweep has zero errors from 0.05 to 0.60 so 0.40 sits mid-plateau. Before registration it was 279/280: half-filled q7 read 0.33. Say clearly: tuning and evaluation on the same photos, ground truth from the filling plan.")
pic(s, "stage9_fig2_threshold.png", 7.4, 1.3, w=5.5)
bullets(s, ["Answers read correctly: 280 / 280", "Scores identical to ground truth: 14 / 14", "Mean misalignment 0.57 px; all sheets aligned", "Marked min fill 0.61 · unmarked max 0.00", "Time ≈ 3–6 s per photo, one CPU core", "Caveat: tuned and tested on the same 14 photos"], x=0.6, y=1.4, w=6.7, size=20)

# 9 stress
s = slide("Stress test: 22 degradations × 3 photos", "46 correct, 20 explicit error messages, 0 silent misreads. Correct: noise up to sigma 50, salt-and-pepper, blur sigma 2, darkness x0.12, contrast x0.4, shadows, 480 px, rotation 90/180. Refused: blur sigma>=4, resolution <=320, top edge cropped, no paper, covered corner in 2 of 3. Important: refusing is the desired behaviour.")
pic(s, "stage9_fig1_stress.png", 0.5, 1.2, h=5.9)
bullets(s, ["46 correct · 20 clear error messages · 0 silent wrong grades", "Refused: blur σ ≥ 4, ≤ 320 px, cropped edge, no paper"], x=7.2, y=1.6, w=5.7, size=20)

# 10 lessons
s = slide("What went wrong, and what we learned", "1) Otsu computed after NMS broke borders. 2) Global Otsu silently misread under gradient shadows (accuracy 0.5 on 4 of 6) -> adaptive default; this decision was made after seeing the stress set. 3) Our first geometry sweep falsely failed because the synthetic paper left the frame - a test bug. 4) Mutation checks found tests that were too loose.")
bullets(s, ["Global Otsu failed silently under gradient shadows → adaptive threshold default (decided after seeing this test: not independent)",
            "Better corners did not help: the real error was print geometry",
            "Our own test bugs: a synthetic sweep that cropped the paper; tolerances that were too loose",
            "Mutation checks: break a sign on purpose and see whether a test fails"], size=22)

# 11 limits
s = slide("Limitations and future work", "Be honest: small data, one printer and phone, synthetic degradations, fixed layout, flat paper required, uncertain half-filled marks flagged [0.20, 0.75).")
bullets(s, ["14 photos of 6 sheets, one printer, one phone; no independent test set",
            "Fixed 20×5 template; paper must be flat with four visible corners",
            "Half-filled bubbles depend on one threshold (flagged as uncertain)",
            "Future: independent data set, hysteresis edges, flat-field correction, configurable layouts, faster code"], size=22)

# 12 demo
s = slide("Live demo", "Run on the presentation laptop, offline. Check beforehand: Python 3.13, numpy, Pillow, matplotlib installed (pip install -r requirements.txt); the repo folder; photos in data/photos. Fallback: show outputs/demo images if the live run fails. Also demo an error case (blurred or no paper).")
tb(s, 0.6, 1.4, 12.1, 5.5, ["1.  python -m src.main data/photos/sheetA_right_tilt.jpg --out outputs/demo",
                            "2.  python -m src.main data/photos/sheetD_flat.jpg        (double marks → invalid)",
                            "3.  python -m src.main data/photos/sheetE_left_tilt.jpg   (half-filled bubbles)",
                            "4.  A new photo taken now, or a degraded one (blur / no paper) → clear error message",
                            "",
                            "Show: corners overlay, rectified page, graded result, alignment warning"], 20, font="Consolas")

# 13 contributions
s = slide("Team contributions", "Both members must be able to explain all code. Fill this table with the real split. [TEAM]")
tb(s, 0.6, 1.4, 12.1, 5.5, ["Roujina Ghasemi (task list #6–#17): gray conversion, convolution, Gaussian, Sobel, NMS, morphology, contours and paper corners", "Sama Orujova (task list #18–#28): homography (DLT), inverse mapping, bilinear interpolation, binarisation, bubbles, decision, grading", "Both (#1–#5, #29–#34): template and data, end-to-end program, tuning, hard cases, report, demo", "[TEAM: confirm the split; assign who presents and who runs which demo step]", "[TEAM: tools and assistants used, as required by the course integrity policy]", "Thank you — questions?"], 22)

prs.save(os.path.join(ROOT, "report", "OMR_Presentation.pptx"))
print("saved")
