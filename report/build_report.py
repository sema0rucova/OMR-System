"""Builds report/OMR_Report.pdf (CENG471 term project report).

Run from the repository root:   python report/build_report.py
Edit the TEAM dictionary below (names, IDs, group, semester, contributions), then run it again.
Placeholders are shown in red in the PDF so that nothing is forgotten.
"""
import os
import sys

from PIL import Image
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, Image as RLImage, KeepTogether, PageBreak,
                                PageTemplate, Paragraph, Preformatted, Spacer, Table, TableStyle)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "outputs")
PDF = os.path.join(ROOT, "report", "OMR_Report.pdf")

# ---------------------------------------------------------------- EDIT HERE
TEAM = {
    "course": "CENG471 Digital Image Processing",
    "semester": "[SEMESTER, e.g. 2026-2027 Fall]",
    "group": "[GROUP NUMBER]",
    "title": "ID8 – Automated Optical Mark Recognition (OMR) for Multiple-Choice Answer Sheets",
    "members": [("Sema [SURNAME]", "[STUDENT ID]"), ("Roujina Ghasemi", "[STUDENT ID]")],
    "instructor": "[INSTRUCTOR NAME]",
    "date": "December 2026",
}
# ------------------------------------------------------------------------

for name, f in (("DV", "DejaVuSans.ttf"), ("DV-B", "DejaVuSans-Bold.ttf"), ("DV-I", "DejaVuSans-Oblique.ttf"),
                ("DV-BI", "DejaVuSans-BoldOblique.ttf"), ("DVM", "DejaVuSansMono.ttf")):
    pdfmetrics.registerFont(TTFont(name, "/usr/share/fonts/truetype/dejavu/" + f))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DV-B", italic="DV-I", boldItalic="DV-BI")

S = {
    "body": ParagraphStyle("body", fontName="DV", fontSize=9.4, leading=13.2, alignment=TA_JUSTIFY, spaceAfter=5),
    "h1": ParagraphStyle("h1", fontName="DV-B", fontSize=14.5, leading=18, spaceBefore=12, spaceAfter=7, textColor=colors.HexColor("#12355b")),
    "h2": ParagraphStyle("h2", fontName="DV-B", fontSize=11, leading=14, spaceBefore=9, spaceAfter=4, textColor=colors.HexColor("#12355b")),
    "cap": ParagraphStyle("cap", fontName="DV-I", fontSize=8.2, leading=10.5, alignment=TA_CENTER, spaceAfter=9, textColor=colors.HexColor("#333333")),
    "bul": ParagraphStyle("bul", fontName="DV", fontSize=9.4, leading=13, leftIndent=14, bulletIndent=3, alignment=TA_JUSTIFY, spaceAfter=2.5),
    "cell": ParagraphStyle("cell", fontName="DV", fontSize=7.6, leading=9.6),
    "cellb": ParagraphStyle("cellb", fontName="DV-B", fontSize=7.6, leading=9.6),
    "title": ParagraphStyle("title", fontName="DV-B", fontSize=21, leading=27, alignment=TA_CENTER, textColor=colors.HexColor("#12355b")),
    "center": ParagraphStyle("center", fontName="DV", fontSize=11, leading=16, alignment=TA_CENTER),
    "centerb": ParagraphStyle("centerb", fontName="DV-B", fontSize=12, leading=17, alignment=TA_CENTER),
    "kw": ParagraphStyle("kw", fontName="DV-I", fontSize=9.2, leading=12.5, spaceAfter=6),
    "ref": ParagraphStyle("ref", fontName="DV", fontSize=8.4, leading=11.3, leftIndent=14, firstLineIndent=-14, spaceAfter=3.5),
    "code": ParagraphStyle("code", fontName="DVM", fontSize=7.6, leading=9.6, leftIndent=8, backColor=colors.HexColor("#f3f3f3"), spaceAfter=7, spaceBefore=2),
    "eq": ParagraphStyle("eq", fontName="DV", fontSize=9.6, leading=14, alignment=TA_CENTER, spaceAfter=6, spaceBefore=2),
}


def ph(text):
    """Placeholder: red so it cannot be missed."""
    return f'<font color="#c00000"><b>[{text}]</b></font>'


story = []
P = lambda t, st="body": story.append(Paragraph(t, S[st]))
H1 = lambda t: story.append(Paragraph(t, S["h1"]))
H2 = lambda t: story.append(Paragraph(t, S["h2"]))
EQ = lambda t: story.append(Paragraph(t, S["eq"]))
BUL = lambda items: [story.append(Paragraph(i, S["bul"], bulletText="•")) for i in items]
CODE = lambda t: story.append(Preformatted(t, S["code"]))
fig_no = [0]
tab_no = [0]


def FIG(fname, caption, width=16.2, maxh=17.5):
    path = os.path.join(OUT, fname)
    w, h = Image.open(path).size
    wcm = width
    hcm = wcm * h / w
    if hcm > maxh:
        hcm = maxh
        wcm = hcm * w / h
    fig_no[0] += 1
    story.append(KeepTogether([RLImage(path, width=wcm * cm, height=hcm * cm),
                               Paragraph(f"<b>Figure {fig_no[0]}.</b> {caption}", S["cap"])]))


def TAB(rows, caption, widths=None, header=1):
    tab_no[0] += 1
    data = [[Paragraph(str(c), S["cellb"] if i < header else S["cell"]) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * cm for w in widths] if widths else None, repeatRows=header)
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#999999")),
                           ("BACKGROUND", (0, 0), (-1, header - 1), colors.HexColor("#dfe8f3")),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    story.append(Paragraph(f"<b>Table {tab_no[0]}.</b> {caption}", ParagraphStyle("tc", parent=S["cap"], alignment=0, spaceAfter=3, fontName="DV-B", fontSize=8.2)))
    story.append(t)
    story.append(Spacer(1, 9))


# ================================================================== COVER
story.append(Spacer(1, 3.2 * cm))
P(TEAM["course"], "centerb")
story.append(Spacer(1, 0.6 * cm))
P("Term Project Report", "center")
story.append(Spacer(1, 1.4 * cm))
P(TEAM["title"], "title")
story.append(Spacer(1, 1.8 * cm))
rows = [["Name", "Student ID"]] + [[n, i] for n, i in TEAM["members"]]
for k in range(1, len(rows)):
    rows[k] = [rows[k][0], rows[k][1]]
cover_rows = [[Paragraph(f"<b>{a}</b>" if i == 0 else a, S["center"]), Paragraph(f"<b>{b}</b>" if i == 0 else b, S["center"])]
              for i, (a, b) in enumerate(rows)]
t = Table(cover_rows, colWidths=[8 * cm, 5 * cm])
t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, 0), 0.8, colors.black), ("TOPPADDING", (0, 0), (-1, -1), 4)]))
story.append(t)
story.append(Spacer(1, 1.2 * cm))
P(f"Group: {TEAM['group']}", "center")
P(f"Semester: {TEAM['semester']}", "center")
P(f"Instructor: {TEAM['instructor']}", "center")
P(TEAM["date"], "center")
story.append(Spacer(1, 1.6 * cm))
P("<i>Placeholders written in red must be completed by the team before submission.</i>", "center")
story.append(PageBreak())

# ================================================================== ABSTRACT
H1("Abstract")
P("We present a complete optical mark recognition (OMR) pipeline that grades a 20-question, five-option multiple-choice answer sheet "
  "from an ordinary smartphone photograph. The sheet may be tilted, shadowed or dimly lit. The system finds the paper by Gaussian smoothing, "
  "Sobel edges, non-maximum suppression, Otsu thresholding and morphological closing; extracts its four corners by connected components, a "
  "convex hull and a robust line fit; estimates a homography with the direct linear transform (DLT); rectifies the page by inverse mapping with "
  "bilinear interpolation; refines the registration against the printed template; binarises the page; measures the fill ratio of every bubble; "
  "and applies a decision rule that separates blank, single and multiple marks. All image-processing steps are written from scratch with NumPy; "
  "no OpenCV or scikit-image routine is used.")
P("On 14 photographs of six differently filled sheets (280 questions) the system reads 280/280 answers correctly and reproduces all 14 scores, "
  "with a mean bubble misalignment of 0.57 px after registration, in about 3–6 s per photograph on one CPU core. A stress test with 22 "
  "synthetic degradations on three photographs (66 runs) gave 46 correct readings and 20 explicit error messages; no run produced a silent wrong "
  "grade. A key finding is that, after the corners were found accurately, the remaining misalignment came from the printing geometry of the sheet, "
  "not from corner errors, which motivated a template-based fine registration step. All parameters were tuned on the same 14 photographs, so the "
  "reported accuracy is optimistic for unseen sheets.")
P("<b>Keywords:</b> optical mark recognition, homography, perspective correction, Sobel, Otsu thresholding, adaptive thresholding, image registration, document image analysis.", "kw")

# ================================================================== 1 INTRODUCTION
H1("1. Introduction")
P("Multiple-choice exams are graded by dedicated optical scanners that need special forms and calibrated hardware. A phone camera is cheaper and "
  "always at hand, but photographs introduce perspective distortion, uneven illumination, shadows, blur and compression noise. The goal of this "
  "project (assignment topic ID8, <i>Automated OMR System</i>) is to read and grade a printed answer sheet from such a photograph using classical "
  "image-processing techniques taught in the course, implemented by ourselves rather than called from a library.")
P("<b>Problem statement.</b> Given one photograph of a printed sheet with 20 questions (two columns of ten) and five options A–E per question, "
  "output for each question the marked option (or <i>blank</i> / <i>multiple</i>), and the score against an answer key.")
P("<b>Contributions of this work.</b>")
BUL(["A complete, tested, from-scratch Python/NumPy pipeline from photograph to score (about 2,100 lines of pipeline code, 2,800 lines of experiment scripts, 180 automated tests).",
     "A paper-detection stage that combines edge maps, connected components, a convex hull, a maximum-area quadrilateral and a robust TLS line fit, with explicit validity checks and error messages.",
     "An empirical finding that the dominant residual error after perspective correction was print geometry (≈ 0.9 % horizontal scale error and a vertical offset), not corner localisation, and a template-based affine fine registration that removes it (5.2 px → 0.57 px mean misalignment).",
     "A stress-test study of 22 degradations and a geometry sweep that identified a silent failure of global Otsu thresholding under gradient shadows, leading to an adaptive local-mean default.",
     "Honest reporting of limitations, including that tuning and evaluation share the same photographs."])
P("<b>Organisation.</b> Section 2 reviews related work; Section 3 describes the method; Section 4 the data; Section 5 the implementation; Section 6 "
  "the experiments; Section 7 discusses them; Section 8 states individual contributions; Section 9 concludes.")

# ================================================================== 2 RELATED WORK
H1("2. Related Work")
P("Research on OMR spans scanner-based systems for massive exams and camera-based systems for single sheets. We discuss the sources most relevant "
  "to ours analytically, and then the open-source repositories we inspected. We did not copy code from any of them.")
H2("2.1 Academic work")
BUL([
    "<b>Hernández-Mier et al. (2025)</b> propose an unsupervised OMR pipeline for massive printed multiple-choice tests that uses Otsu thresholding, "
    "homography-based alignment and morphological circle detection on scanned sheets. On 6,029 sheets they report 96.15 % of exams without any error "
    "and 99.95 % of answers correct at about 1.04 s per sheet. Their input is a flatbed scan, so perspective is mild; they note dataset-specific fallbacks as a limitation. "
    "Our work shares the Otsu/homography/morphology vocabulary but targets uncontrolled phone photographs and a much smaller dataset.",
    "<b>Arias Fisteus, Pardo and Fernández García (2013)</b> describe <i>Eyegrade</i>, which grades exams from a low-cost webcam. They use adaptive thresholding "
    "and Hough-line analysis to find the sheet and report 97.0 % of decisions correct with a median processing time of 7.73 s. This is the closest "
    "setting to ours (camera, not scanner); in contrast to Eyegrade we replace the Hough transform by connected components and a line fit on the hull, and we add a template-based refinement.",
    "<b>Afifi and Hussain (2017/2019)</b> use image registration followed by a machine-learned classifier of the answer boxes, which gains flexibility in the sheet layout at the price of training data. "
    "We use a fixed template and a hand-set decision rule, which is simpler but less flexible.",
    "<b>Hafeez et al. (2024)</b> study a fault-tolerant OMR algorithm for smartphone cameras and <b>Gyamfi and Missah (2017)</b> a pixel-based unsupervised classification for OMR sheets; "
    "we have read only the abstracts of these two papers and the Turkish mobile-form system of <b>Yüksel et al. (2016)</b>, so we cite them for context but do not compare against their reported figures.",
])
H2("2.2 Tutorials and open-source projects")
TAB([["Project", "URL", "Authors", "License", "Files / approach inspected", "Code reused"],
     ["OMRChecker", "github.com/Udayraj123/OMRChecker", "U. Deshmukh (Udayraj123)", "MIT", "README and described pipeline (OpenCV page cropping, alignment, template-driven bubble reading)", "No (ideas only)"],
     ["Open-MCR", "github.com/iansan5653/open-mcr", "Ian Sanders", "GPL-3.0", "README (OpenCV/Python bubble-sheet scorer)", "No"],
     ["tsauvine/omr", "github.com/tsauvine/omr", "GitHub user tsauvine", "GPL-3.0", "README (threshold-based bubble analysis)", "No"],
     ["PyImageSearch tutorial", "pyimagesearch.com (2016/10/03, bubble-sheet scanner and test grader)", "Adrian Rosebrock", "Web tutorial (license not checked)", "Article text: contour of the paper, four-point transform, contour-based bubble detection", "No"]],
    "Open-source and tutorial resources inspected. Licenses were read from the repository pages (October 2026).",
    widths=[2.3, 4.2, 2.2, 1.5, 4.3, 1.7])
P("The OpenCV-based projects among these (as far as their README pages show) rely on OpenCV for the geometric steps (<font name='DVM'>findContours</font>, <font name='DVM'>getPerspectiveTransform</font>, "
  "<font name='DVM'>warpPerspective</font>, <font name='DVM'>threshold</font>). The course requirement of this project is the opposite: we implement each step. "
  "The tutorial pipeline detects bubbles as contours in the rectified image, whereas we measure fill inside fixed template positions after registration; "
  "this is what makes the template-based registration step in Section 3.7 worthwhile.")
H2("2.3 Positioning")
P("Compared with the surveyed work, our contributions are (i) a fully from-scratch implementation of the classical pipeline, (ii) a quantitative analysis of how corner error, "
  "print geometry and thresholding propagate to read errors, and (iii) a failure-mode study showing which degradations lead to explicit rejection instead of silent errors. "
  "We make no claim of beating the published accuracy figures, which were obtained on different and much larger datasets.")

# ================================================================== 3 METHODOLOGY
H1("3. Methodology")
FIG("stage3_fig1_pipeline.png", "Pipeline stages on one photograph (edges, components, hull and quadrilateral, refined corners, rectified page). Panel labels are in Turkish, the team language of the code and figures.", maxh=11)
P("The pipeline has nine steps. Images are float arrays in 0–255 ('gray'); binary images are 0/1 arrays; corner arrays have shape (4, 2) in the order "
  "top-left, top-right, bottom-right, bottom-left. For speed, steps 1–5 run on a copy shrunk by block averaging so that the longest side is at most 640 px; "
  "the corners are then mapped back to full resolution with <font name='DVM'>c·k + (k−1)/2</font>, where k is the integer shrink factor and the half-pixel term accounts for block-mean pixel centres.")
H2("3.1 Pre-processing")
P("The photograph is converted to gray with the luminance weights 0.299 R + 0.587 G + 0.114 B and smoothed by a separable Gaussian filter (σ = 1.5 px, kernel size 2⌈3σ⌉+1) "
  "with replicate padding. Convolution is our own implementation (<font name='DVM'>convolve2d</font>). Smoothing suppresses sensor noise and paper texture that would otherwise become edges.")
H2("3.2 Edge map")
P("Sobel masks give the horizontal and vertical derivatives G<sub>x</sub> and G<sub>y</sub>; the gradient magnitude and direction are")
EQ("|∇I| = √(G<sub>x</sub>² + G<sub>y</sub>²),     θ = atan2(G<sub>y</sub>, G<sub>x</sub>)")
P("Non-maximum suppression (NMS) compares each pixel with its two neighbours along the gradient direction (quantised to 0°, 45°, 90°, 135°) and keeps only local maxima, thinning edges to one pixel. "
  "The edge threshold is chosen automatically with Otsu's method on the magnitude histogram:")
EQ("t* = argmax<sub>t</sub> ω<sub>0</sub>(t) ω<sub>1</sub>(t) [μ<sub>0</sub>(t) − μ<sub>1</sub>(t)]²")
P("The threshold is computed <i>before</i> NMS on all magnitudes; computing it from the thinned map (our first version) pushed it up and broke the weak outer border into pieces. "
  "A 3×3 square morphological closing (dilation followed by erosion) then bridges one-pixel gaps. Opening was rejected for thin edges because it deletes one-pixel lines entirely (F1 = 0 in our synthetic test).")
H2("3.3 Paper localisation")
P("Edge pixels are labelled with 8-connected components (breadth-first search). The three largest components are candidates; for each, the convex hull is built with Andrew's monotone chain and the "
  "quadrilateral of maximum area among all vertex 4-tuples of the hull is selected (O(M³) in the number M of hull vertices, which is small). A candidate is accepted only if it passes validity checks: "
  "area between 10 % and 99.5 % of the image, convexity, and a long-to-short side ratio of at most 6. If no candidate passes, a clear <i>paper not found</i> error is raised.")
P("The hull quadrilateral snaps to hull vertices, so a rounded paper corner biases it. We therefore refine each side: edge points lying within a band of 2 % of the image diagonal around the side "
  "(excluding the 10 % at each end) are fitted by a total-least-squares line, n·p = c, with four rounds of outlier rejection at 1.5 px. Adjacent fitted lines are intersected to give the four corners, "
  "which are ordered clockwise starting from the corner with the smallest x + y.")
H2("3.4 Homography estimation")
P("A homography maps photo points (x, y) to template points (x′, y′):")
EQ("x′ = (h<sub>11</sub>x + h<sub>12</sub>y + h<sub>13</sub>) / (h<sub>31</sub>x + h<sub>32</sub>y + 1),     y′ = (h<sub>21</sub>x + h<sub>22</sub>y + h<sub>23</sub>) / (h<sub>31</sub>x + h<sub>32</sub>y + 1)")
P("Multiplying out the denominator gives two linear equations per correspondence, so four corners give an 8×8 linear system in the eight unknowns (h<sub>33</sub> = 1), set up by the direct linear transform (DLT). "
  "We solve it with our own Gaussian elimination with partial pivoting. Following Hartley, points are first normalised (centroid at the origin, mean distance √2); this does not change the exact four-point solution "
  "but lowers the condition number of the system from 4·10⁶–1.3·10⁷ to about 3.4. The target is the A4 sheet in template coordinates. Because the template (850×1100 px) is printed inside a 15 mm margin of the A4 paper, "
  "the paper corners map to (−70.7, −70.7), (920.7, −70.7), (920.7, 1330.7), (−70.7, 1330.7); mapping them to the template rectangle instead shifts the whole bubble grid.")
H2("3.5 Warping")
P("For each output pixel (x, y) of the 850×1100 rectified page we compute the source position [u, v, w]ᵀ = H⁻¹[x, y, 1]ᵀ, (u/w, v/w) (<i>inverse mapping</i>). Forward mapping leaves holes when enlarging "
  "(56–66 % of the output on 960×1280 photographs, up to 91 % on a real photo) and multiple hits when reducing. The grey value at the non-integer source point is obtained by bilinear interpolation:")
EQ("I(u, v) = (1−f<sub>x</sub>)(1−f<sub>y</sub>) a + f<sub>x</sub>(1−f<sub>y</sub>) b + (1−f<sub>x</sub>) f<sub>y</sub> c + f<sub>x</sub> f<sub>y</sub> d")
P("with f<sub>x</sub> = u − ⌊u⌋, f<sub>y</sub> = v − ⌊v⌋ and a, b, c, d the four neighbouring pixels. For 12-megapixel photographs the local scale is 1.2–2.8 source pixels per output pixel, so a prefilter (block mean with k = ⌊median scale⌋) "
  "is applied first to avoid aliasing; the corners are transformed by (x − (k−1)/2)/k.")
H2("3.6 Orientation check")
P("The sheet could be photographed rotated by 90° or 180°. The four cyclic shifts of the corner order are tried; for each, the page is rectified and the normalised cross-correlation (NCC) of the bubble rings with the "
  "blank template is computed (Section 3.7). A rotation is accepted if its median NCC is clearly the best (correct orientation: median NCC ≥ 0.82 with all bubbles valid; wrong orientation: ≈ 0.17 with none valid, "
  "measured on 6 photographs). If even the best orientation has NCC &lt; 0.5 or fewer than 50 % valid bubbles, the program raises a <i>sheet does not match the template</i> error instead of grading.")
H2("3.7 Template-based fine registration")
P("For each of the 100 bubbles the ring of the blank template is shifted over ±14 px in the rectified page and the shift maximising")
EQ("NCC = Σ M (F − F̄)(R − R̄) / √( Σ M (F − F̄)² · Σ M (R − R̄)² )")
P("is found (M = ring mask of radius 8–17 px, which excludes the interior where marks are; sub-pixel position by a three-point parabola). NCC is invariant to brightness and contrast changes. "
  "An affine displacement field d(p) = Mp + a is fitted to the reliable bubbles (NCC ≥ 0.35, not at the search limit), the target corners are corrected as T′ = (I + M)⁻¹(T − a), and the page is warped once more. "
  "The result is kept only if enough bubbles are valid and the measured misalignment decreases. The same measurement is reported to the user as an alignment quality indicator.")
H2("3.8 Binarisation, fill ratio and decision rule")
P("<b>Binarisation.</b> Two methods were implemented. Otsu thresholding restricted to the answer area (the thick frame and title otherwise dominate the histogram) and an adaptive local-mean threshold, "
  "dark if I &lt; (1 − c)·mean<sub>w×w</sub>(I) with w = 61 and c = 0.15, where the local mean is computed with an integral image so the cost does not depend on w. The default is the adaptive method (Section 6.5).")
P("<b>Fill ratio.</b> For every bubble the fraction of dark pixels inside a disk of radius 0.6 R = 7.2 px (R = 12 px is the printed radius) is measured; the printed ring (radius ≈ 10–12 px) is thus excluded. This gives a 20×5 matrix.")
P("<b>Decision.</b> For a question with fill ratios r<sub>1..5</sub>: if max r &lt; t<sub>fill</sub> = 0.40 the answer is <i>blank</i>; otherwise every option with r ≥ max(t<sub>fill</sub>, 0.7·max r) counts as marked; one option gives a "
  "<i>single answer</i>, more than one a <i>multiple mark</i>. The relative term prevents a light smudge next to a firm mark from being counted as a double mark. A question is flagged <i>uncertain</i> if the best ratio lies in [0.20, 0.75).")
P("<b>Grading.</b> Blank = no credit, multiple = invalid (no credit even if the key option is among them), single = correct if equal to the key; score = number correct / 20; no negative marking. "
  "This policy is our assumption and is implemented in one function.")

# ================================================================== 4 DATA
H1("4. Datasets and Preparation")
P("<b>Answer sheet.</b> A one-page A4 PDF was generated by our own script (<font name='DVM'>make_template.py</font>): a thick black frame, a header, 20 questions in two columns of ten, five circular bubbles (A–E) per question "
  "with radius 12 px on an 850×1100 px template grid (≈ 15 mm print margin). All bubble centres are computed by a single function so that the drawn and the read coordinates cannot diverge.")
P("<b>Photographs.</b> The team printed the sheet and photographed 14 filled sheets (data/photos): 3 originals of 3024×4032 px and 11 of about 960×1280 px (JPEG, phone camera). "
  "There are six differently filled sheets (A–F) with 2–3 shots each (flat, tilted left/right/top, shadow, dim light). The filling plan deliberately contains hard cases: marks overflowing the bubble (A, C, F), "
  "wrong answers (B, C), blank answers (C), double marks (D), half-filled bubbles (E, questions 7 and 14) and pencil marks with random answers (F).")
P("<b>Ground truth.</b> The ground-truth file (data/ground_truth.csv, 280 answers) was written from the team's filling plan, i.e. what was intended to be marked on each printed sheet, and not from the output of the algorithm. "
  f"{ph('TEAM: confirm that this file was checked by hand against the physical sheets')}")
P("<b>Synthetic data.</b> For controlled experiments we generate synthetic photographs from the template (known homography, optional gradient shadows, noise, blur, print scale error); and degrade real photographs "
  "(noise, blur, darkness, contrast, shadow, resolution, rotation, covered corner, cropped edge, no paper). Synthetic data are used for tests and sensitivity studies only, never for tuning the decision threshold.")
P("<b>Preparation.</b> No labelling of corners was done; the corner accuracy is assessed indirectly through bubble alignment, because ground-truth corner positions do not exist for real photographs "
  "(Section 6.2 discusses the consequence).")

# ================================================================== 5 IMPLEMENTATION
H1("5. Implementation")
P("<b>Language and libraries.</b> Python 3.13, NumPy 2.5, Pillow 12.3 (JPEG/PNG input and output, drawing the printable sheet and overlays only), Matplotlib 3.11 (figures), SciPy 1.18 (<i>tests only</i>, "
  "as an independent check, e.g. <font name='DVM'>scipy.ndimage.correlate</font> and <font name='DVM'>map_coordinates</font>). OS: Linux; hardware for the timings: 2 vCPU Intel Xeon 2.3 GHz, 7 GB RAM, single process. "
  "No function from OpenCV or scikit-image is used anywhere in <font name='DVM'>src/</font>; NumPy is used for array arithmetic only (no <font name='DVM'>numpy.linalg</font> in the pipeline).")
TAB([["Module", "Content"],
     ["preprocess.py / edges.py / morphology.py", "gray conversion, convolution, Gaussian, Sobel, magnitude/direction, Otsu, NMS, dilation/erosion/opening/closing"],
     ["contours.py / paper.py", "connected components, convex hull, best quadrilateral, robust line fit, paper detection with validity checks"],
     ["homography.py / warp.py", "DLT 8×8 system, Gaussian elimination, normalisation, inverse mapping, bilinear and nearest sampling, block prefilter"],
     ["alignment.py / register.py", "ring NCC offsets, alignment report, affine fine registration"],
     ["binarize.py / bubbles.py / grade.py", "Otsu, fixed and adaptive thresholds, fill ratios, decision rule, grading, ground-truth comparison"],
     ["main.py", "end-to-end program, orientation search, error handling, command-line interface, debug images"],
     ["tests/ (180 tests)", "unit tests against hand calculations and scipy, mutation checks, end-to-end tests with synthetic photographs"],
     ["experiments_stage*.py", "scripts that regenerate every table and figure in this report"]],
    "Source layout.", widths=[5.2, 11.0])
H2("5.1 Installation and execution")
CODE("""pip install -r requirements.txt            # numpy, Pillow, matplotlib (scipy only for the tests)
python -m src.main data/photos/sheetA_right_tilt.jpg                 # grade one photo
python -m src.main data/photos/*.jpg --out outputs/demo              # + debug images (flat, binary, result, corners)
python -m src.main photo.jpg --key BADCEABDCEEBCADBACDE --json       # custom key, machine-readable
python -m tests.run_all                     # 180 tests, about 2 minutes
python -m src.experiments_stage9 e2e|params|stress|geometry|report   # regenerate Section 6 tables""")
P("The program prints per-question answers, statuses (<i>ok / blank / multiple</i>), the score, the alignment quality, warnings (e.g. uncertain or misaligned questions) and the time. "
  "Failures (paper not found, sheet does not match the template, unreadable file) produce a message on standard error and exit code 2.")
H2("5.2 Verification")
P("Every module has unit tests that compare against hand-calculated values or an independent implementation (SciPy), and we ran <i>mutation checks</i>: deliberately breaking a sign or an index and verifying that at least one test fails. "
  "Examples are the half-pixel term of the shrink back-transformation, the line-pairing in the corner intersection, the sign of the parabola vertex and the use of H instead of H⁻¹ in the warp. "
  "A few mutants survived because they were equivalent (e.g. trimming of the line-fit band end points, which the robust fit makes redundant); these are documented in the stage notes.")

# ================================================================== 6 EXPERIMENTS
H1("6. Experiments and Results")
P("All numbers below are produced by the scripts in <font name='DVM'>src/experiments_stage*.py</font>. <b>Important caveat:</b> the 14 photographs were used both to choose parameters and to evaluate, and photographs "
  "of the same sheet are not independent. The results show that the method works on this set and how sensitive it is; they do not estimate accuracy on unseen sheets.")
H2("6.1 Edge detection and morphology (intermediate stage)")
FIG("stage2_fig1_pipeline.png", "From the gray photograph to the edge map: Gaussian smoothing, Sobel magnitude, NMS and closing.", maxh=9)
FIG("stage2_fig2_sigma.png", "Effect of the Gaussian σ on edges (labels in Turkish). Small σ keeps paper texture, large σ thickens edges and rounds corners.", maxh=6)
P("Parameter choices were evaluated on synthetic paper images with known borders (precision/recall/F1 with 2 px tolerance) and on the real photographs. σ = 1.5 with Otsu and NMS reaches F1 ≈ 1.0 on clean and noisy synthetic images; "
  "a fixed relative threshold of 0.1 was weak (F1 0.25–0.58) and 0.3 depends on the lighting. Without NMS the edge map is a thick band; with NMS it is 1 px wide. On a thick, noisy edge map opening 3×3 raised precision from 0.24 to 0.97, "
  "but on the thin NMS map it erases the border, so only closing is used. On all 14 photographs the outer paper border appears as a continuous line (edge density 2.3–3.0 % of pixels, 0.05 s at 640 px).")
FIG("stage2_fig5_morphology.png", "Morphological operations on a noisy edge map: opening removes isolated noise, closing and dilation inflate it.", maxh=8)
H2("6.2 Paper corners and registration")
P("We compared four ways of obtaining the corners on all 14 photographs by measuring the mean displacement of the 100 bubbles from the template after warping, and the read accuracy.")
TAB([["Corner method", "mean misalignment (px)", "aligned sheets (mean ≤ 3 px, ≥ 90 % ≤ 6 px)", "answers correct", "exact scores"],
     ["Crude (end points of the edge map)", "5.21", "1 / 14", "99.6 %", "13 / 14"],
     ["Hull quadrilateral", "7.43", "0 / 14", "99.6 %", "13 / 14"],
     ["Hull + line fit (Section 3.3)", "6.90", "0 / 14", "99.6 %", "13 / 14"],
     ["Hull + line fit + fine registration (final)", "0.57", "14 / 14", "100 %", "14 / 14"]],
    "Corner-finding variants (14 photographs). Corner finding itself takes 0.09 s on average (0.12 s maximum).", widths=[5.0, 2.8, 4.2, 2.2, 2.0])
P("<b>The surprising result</b> is that the more careful corner finders did <i>not</i> improve alignment (hull 7.4 px, line fit 6.9 px, versus 5.2 px for the crude method). The displacement was systematic: median offsets of −3 to −5 px in x and −3 to −6 px in y depending on the method, with an affine part. "
  "We tested two explanations. If the corners were wrong, the 'true' corner implied by each photograph's measured shift would scatter across photographs; instead the scatter was 2.1–2.8 px for all methods, "
  "and the offsets were consistent from photograph to photograph. Measured against the template, the print has a horizontal scale error of about −0.9 % and a vertical offset of about −5 px (an affine fit leaves 0.55 px residual); "
  "the printer did not print the 850×1100 template at exactly 100 % scale inside the 15 mm margin. Registration against the printed ring therefore corrects the print geometry and not only the camera pose, which reduces the misalignment to 0.57 px and fixes the last misread answer.")
P("<i>Caveat.</i> After registration, the alignment metric is partly self-referential, because the registration optimises the same NCC offsets that the metric reports. The independent evidence is the read accuracy (100 %, up from 99.6 %) and the 0.0 maximum fill ratio of unmarked bubbles in Section 6.4.")
FIG("stage3_fig2_corners_all.png", "Detected corners on all 14 photographs (crude end points vs the final method).", maxh=14)
FIG("stage3_fig3_alignment.png", "Bubble misalignment per photograph for the four corner methods.", maxh=6)
H2("6.3 Homography, warping and alignment measurement")
P("<b>Homography.</b> On 200 random skew quadrilaterals the DLT solution recovers the true H (corner error &lt; 10⁻⁸ px) and equals NumPy's solver. A pitfall found by test: cyclically shifting the corner order gives a "
  "<i>perfect</i> reprojection error of 0 but a page rotated by 90°; reprojection cannot detect it, which is why the NCC orientation check (Section 3.6) exists. "
  "An affine transformation fitted to perfect corners deviates by 64–83 px on moderately and 171–214 px on strongly skewed pages (bubble radius 12 px), so a full homography is necessary for hand-held photographs.")
FIG("stage4_fig2_noise.png", "Corner error σ versus resulting bubble displacement: the displacement is about 1.1–1.4 σ, independent of tilt.", width=9, maxh=7)
TAB([["Corner error σ", "mean bubble shift", "bubbles beyond the radius (12 px)"],
     ["1 px", "1.1–1.4 px", "0 %"], ["2 px", "2.3–2.7 px", "0 %"], ["3 px", "3.4–4.1 px", "0–0.5 %"], ["5 px", "5.7–6.8 px", "4–11 %"]],
    "Synthetic study: Gaussian error added to each corner coordinate (960×1280 scale).", widths=[3.5, 4.2, 5.5])
P("<b>Forward vs inverse mapping, interpolation.</b> Forward mapping leaves 56–66 % of the output undefined on 960×1280 photographs; inverse mapping leaves none. On 11 real photographs of 960×1280 the mean absolute difference from a 4×4 supersampled reference "
  "is 2.46 grey levels for nearest-neighbour and 0.24 for bilinear; on three 12-megapixel photographs 3.72, 1.83, and 1.60 with the block prefilter. With respect to a sharp synthetic reference, nearest-neighbour has a "
  "<i>lower</i> mean absolute error than bilinear (3.9–4.9 vs 4.7–5.8), because the photograph is already soft and bilinear blurs it further; when the reference is smoothed like a camera image the order reverses (1.1–1.8 vs 3.1–3.5). "
  "We keep bilinear because it removes one-pixel staircases and, for fill ratios, the extra blur is harmless; this choice is supported by the reference-based comparison, not by the sharp-reference MAE.")
FIG("stage5_fig3_forward_vs_inverse.png", "Forward mapping leaves holes (white) while inverse mapping covers the whole output.", maxh=5)
FIG("stage6_fig2_interp_zoom.png", "Nearest-neighbour versus bilinear interpolation (zoom and difference maps).", maxh=6)
FIG("stage7_fig2_validation.png", "Validation of the NCC alignment measurement on synthetic pages with known shifts: the measurement error per bubble is 0.03–0.06 px.", maxh=6)
H2("6.4 End-to-end accuracy and decision threshold")
TAB([["Quantity", "Result (14 photographs, 280 questions)"],
     ["Answers read correctly", "280 / 280 (100 %)"],
     ["Scores identical to ground truth", "14 / 14"],
     ["Mean misalignment after registration", "0.45–0.68 px per photograph; all 14 photographs aligned"],
     ["Lowest fill ratio of any marked answer (per-photo minimum)", "0.61 (half-filled bubbles in sheet E)"],
     ["Highest fill ratio of any unmarked bubble", "0.00"],
     ["Time per photograph", "≈ 3 s (1 MP) to ≈ 4–6 s (12 MP), including Python start-up, one core"]],
    "End-to-end result of the final configuration (adaptive threshold, fine registration).", widths=[7.0, 9.2])
P("Before registration (Stage 8, Otsu, crude corners) 279/280 answers were correct; the single error was half-filled question 7 of the left-tilted sheet E, whose fill ratio of 0.33 fell below the 0.40 threshold. "
  "After registration the half-filled bubbles measure 0.61–0.63. The threshold sweep (Table 6) shows zero errors for any t<sub>fill</sub> from 0.05 to 0.60 and any relative factor 0.5–0.9; errors begin at 0.70 where the half-filled marks are lost. "
  "We keep 0.40, the middle of the plateau, because the plateau reflects the large gap between the largest unmarked ratio (0.00) and the smallest marked ratio (0.61) <i>on this set</i>; before registration the unmarked maximum was 0.35 because of ring leakage, which shows how a "
  "different print or camera could narrow the gap.")
TAB([["t_fill", "0.05–0.60", "0.70", "0.80", "0.90"], ["errors in 280 questions (rel = 0.5, 0.7, 0.9 identical)", "0", "4", "4", "5"]],
    "Decision-threshold sweep after fine registration.", widths=[7.2, 2.4, 2.2, 2.2, 2.2])
FIG("stage9_fig2_threshold.png", "Errors versus the fill threshold after fine registration (labels in Turkish).", width=9, maxh=7)
FIG("stage8_fig2_fill_ratios.png", "Distribution of fill ratios of marked and unmarked bubbles before registration (Stage 8): the two groups are separated by a gap; half-filled bubbles fall in it.", maxh=6)
FIG("stage8_fig5_graded_overlay.png", "Graded result drawn on a rectified page: green = correct, red = wrong, other markers = blank or multiple.", width=11, maxh=11)
H2("6.5 Binarisation methods and illumination")
TAB([["Method (after registration)", "Errors in 280 questions", "Accuracy"],
     ["Otsu (answer area)", "0", "100 %"], ["Adaptive local mean (61, c = 0.15) – default", "0", "100 %"],
     ["Fixed 100", "121", "56.8 %"], ["Fixed 128", "15", "94.6 %"], ["Fixed 160", "0", "100 %"]],
    "Binarisation methods on the 14 registered pages.", widths=[8.0, 4.2, 3.0])
P("Fixed thresholds depend strongly on illumination (121 errors at 100, none at 160, which merely fits this set), so they are kept only as a baseline. Otsu and the adaptive threshold are equally accurate on the real photographs. "
  "We nevertheless switched the default from Otsu to the adaptive threshold after the stress test below, which is a decision influenced by an evaluation set and is reported as such. "
  "The cost is about 0.02 s per page.")
FIG("stage8_fig1_binarization.png", "Binarisation under three conditions (normal, shadow, dim light): fixed 128, Otsu and local mean (labels in Turkish).", maxh=8.5)
H2("6.6 Challenging cases: stress test")
P("To probe robustness, three photographs (sheets D, B, F: flat, left tilt, tilted with shadow) were degraded in 22 ways and processed end to end (66 runs). A run is classified as <i>ok</i> (all 20 answers correct), "
  "<i>explicit error</i> (the program refuses with a message) or <i>silent misread</i> (a score is given although at least one answer is wrong). The last class is the dangerous one.")
FIG("stage9_fig1_stress.png", "Stress-test outcomes per degradation and photograph (labels in Turkish; grey = explicit error message, green = all answers correct). No cell shows a silent misread.", width=11.5, maxh=15.5)
TAB([["Degradation", "Outcome (3 photographs each)"],
     ["Gaussian noise σ = 10, 25, 50; salt-and-pepper 5 %", "all correct"],
     ["Blur σ = 2 px", "all correct"],
     ["Blur σ = 4 and 6 px", "explicit error (sheet does not match the template)"],
     ["Darkness ×0.5, ×0.25, ×0.12; contrast ×0.4", "all correct"],
     ["Gradient shadow (50 %, 80 % darkening on one side)", "all correct with the adaptive threshold; global Otsu failed silently (accuracy 0.5) on 4 of the 6 shadow cases"],
     ["Resolution 480 px (longest side)", "all correct"],
     ["Resolution 320 and 200 px", "explicit error"],
     ["Rotation by 90° and 180°", "all correct (orientation search)"],
     ["Object covering one corner", "1 of 3 correct, 2 of 3 explicit error"],
     ["Top 25 % of the paper cropped out; no paper (flat texture)", "explicit error"]],
    "Summary of the 22 degradations (46 correct, 20 explicit errors, 0 silent misreads).", widths=[7.2, 9.0])
P("The shadow finding is the main lesson: a global Otsu threshold computed on the answer area is pulled by the shadow gradient so that shaded bubbles are misread, without any warning, while the registration and NCC checks still succeed "
  "(NCC is invariant to the illumination). The adaptive method and a flat-field correction both read all shadow cases correctly. Because the decision to change the default was taken <i>after</i> seeing this test set, the 100 % figure for shadows "
  "is not an independent validation. The top-edge crop initially did nothing at 12 %; the test was changed to 25 % so that a border is actually missing.")
H2("6.7 Geometry sweep and sensitivity to parameters")
P("A synthetic sweep with known geometry (the template rendered under controlled projective poses on a dark background, adaptive default) gave 100 % correct reading for keystone ratios (top/bottom width) 1.0, 0.85, 0.70, 0.55, 0.40; "
  "in-plane rotations 0°, 10°, 20°, 30°, 45°, 60°, 90°, 135°, 180°; and paper filling 95 %, 60 % and 40 % of the frame (corner error 0.04–1.03 px). With the paper occupying only 30 % of the frame the program reports that "
  "no paper was found (minimum area 10 % of the frame at the working scale). A first version of this sweep falsely failed at rotations ≥ 20° because the synthetic paper extended outside the frame; this was a test bug and was fixed.")
TAB([["Setting", "paper found", "max corner shift vs default (px)", "answers correct"],
     ["Gaussian σ = 1.0", "14/14", "0.62", "100 %"], ["σ = 2.0", "14/14", "0.25", "100 %"], ["σ = 3.0", "14/14", "0.72", "100 %"], ["σ = 4.0", "14/14", "1.04", "100 %"],
     ["no closing", "14/14", "0.00", "100 %"], ["closing 5×5 square / disk", "14/14", "0.02 / 0.00", "100 %"],
     ["NMS off", "14/14", "3.56", "100 %"], ["edge threshold 10 % of maximum instead of Otsu", "14/14", "0.00", "100 %"]],
    "Sensitivity of corner finding to the edge-stage parameters (default σ = 1.5, NMS on, closing 3×3, Otsu).", widths=[7.4, 2.5, 4.2, 2.3])
P("Corner finding is insensitive to these parameters because the later stages (line fit, registration) absorb the differences: the largest change in corners is 3.6 px with NMS off, and the final answers are unaffected in all cases.")

# ================================================================== 7 DISCUSSION
H1("7. Discussion")
P("<b>What worked.</b> The classical chain edge map → components → hull → homography → inverse warp → fill ratio is sufficient for tilted, shaded and dim photographs of a printed sheet; "
  "the correct reading in all 14 real photographs rests mainly on a large margin between the fill of marked and unmarked bubbles once the page is registered to 0.6 px.")
P("<b>What did not work as expected.</b> (i) Better corner estimation did not improve alignment, because print geometry dominated; the clue was that the offset was the same in every photograph. "
  "(ii) Global Otsu thresholding was not robust to shadows. (iii) Our first synthetic geometry sweep and our first top-edge-crop test were flawed, not the system. We kept these episodes in the report because they show how easily an unchecked experiment can mislead.")
P("<b>Limitations.</b>")
BUL(["<b>Evaluation:</b> 14 photographs of 6 sheets, one printer and one phone; tuning and evaluation on the same set; ground truth from a plan; stress degradations are synthetic; the shadow is a linear gradient. Accuracy on new sheets may be lower.",
     "<b>Layout:</b> the template is fixed (20×5); other layouts need the template generator and the reference image changed. A different printer scale would be handled by the registration only within ±14 px.",
     "<b>Geometry:</b> the paper must be flat and visible with four corners; a torn or covered corner, a heavily cropped page or a very small paper (&lt; 10 % of the frame) are rejected, not repaired. Lens distortion and curled paper are not modelled.",
     "<b>Focus:</b> blur with σ ≥ 4 px and resolution ≤ 320 px are rejected; with σ = 2 the system still reads correctly.",
     "<b>Marks:</b> half-filled bubbles are decided by a threshold (0.40) and flagged as uncertain when the fill lies between 0.20 and 0.75; very light pencil or erased marks may be misjudged.",
     "<b>Speed:</b> about 3–6 s per photograph in pure NumPy; the O(M³) quadrilateral search and the 100-bubble NCC search dominate and could be vectorised or restricted."])
P("<b>Possible improvements.</b> Hysteresis edge thresholding; a flat-field correction before thresholding; sub-pixel corner refinement on the original-resolution image; using the printed frame as a second registration source; "
  "an independent test set with a second phone and printer; and a confidence output that combines NCC, misalignment and fill-ratio margins.")

# ================================================================== 8 CONTRIBUTIONS
H1("8. Individual Contributions and Learning Outcomes")
P("The table lists the work packages of the task plan. "
  f"{ph('TEAM: the contribution statement must describe who actually wrote, tested and can explain each module; complete or correct every cell before submission')}")
TAB([["Work package", "Modules / tests", "Written by", "Can explain"],
     ["Image loading, gray conversion, convolution, Gaussian", "preprocess.py", ph("name"), ph("names")],
     ["Sobel, magnitude/direction, Otsu, NMS", "edges.py", ph("name"), ph("names")],
     ["Morphology (dilation, erosion, opening, closing)", "morphology.py", ph("name"), ph("names")],
     ["Connected components, hull, quadrilateral, paper detection", "contours.py, paper.py", ph("name"), ph("names")],
     ["Fine registration, main program, error handling", "register.py, main.py", ph("name"), ph("names")],
     ["Homography (DLT), warping, interpolation", "homography.py, warp.py", ph("name"), ph("names")],
     ["Alignment measurement, binarisation, bubbles, decision, grading", "alignment.py, binarize.py, bubbles.py, grade.py", ph("name"), ph("names")],
     ["Experiments, figures, report, presentation", "experiments_stage*.py, report/", ph("name"), ph("names")]],
    "Contribution statement (to be completed by the team).", widths=[5.4, 4.8, 3.0, 3.0])
P(f"<b>Tools and assistance.</b> {ph('TEAM: state here, as the course integrity policy requires, which external tools and assistants were used (for example an AI coding assistant) and for which parts, as well as who reviewed and understood every part')}")
P("<b>Learning outcomes.</b> " f"{ph('TEAM: each member writes 3–5 sentences in their own words')} "
  "Topics that the work covered, as a checklist: separable convolution and padding; Sobel gradients; Otsu's criterion; non-maximum suppression; morphological operators; connected-component labelling; "
  "convex hulls; total least squares line fitting; projective geometry and the DLT; inverse mapping and interpolation; template matching by normalised cross-correlation; adaptive thresholding with integral images; "
  "and experimental method, in particular the difference between tuning and evaluation data and the value of tests that can fail.")

# ================================================================== 9 CONCLUSION
H1("9. Conclusion and Future Work")
P("We built and evaluated, entirely from basic array operations, an OMR system that grades a phone photograph of a 20-question sheet. On our 14 photographs it read all 280 answers correctly after rectification and template-based registration, "
  "and in 66 stress runs it either read correctly or refused with a message. The most instructive findings were that print geometry, not corner detection, limited alignment and that global thresholding failed silently under shadows. "
  "Future work should evaluate on an independent set of sheets, phones and printers, support configurable layouts, and speed up the implementation.")

# ================================================================== REFERENCES
H1("References")
refs = [
    "Afifi, Hussain (2017; v9 2019). The achievement of higher flexibility in multiple choice-based tests using image classification techniques. arXiv:1711.00972.",
    "Andrew, A. M. (1979). Another efficient algorithm for convex hulls in two dimensions. <i>Information Processing Letters</i>, 9(5), 216–219.",
    "Arias Fisteus, Pardo, Fernández García (2013). Grading multiple choice exams with low-cost and portable computer-vision techniques. <i>Journal of Science Education and Technology</i>, 22(4), 560–571. doi:10.1007/s10956-012-9414-8.",
    "Bradley, D., Roth, G. (2007). Adaptive thresholding using the integral image. <i>Journal of Graphics Tools</i>, 12(2), 13–21.",
    "Canny, J. (1986). A computational approach to edge detection. <i>IEEE Transactions on Pattern Analysis and Machine Intelligence</i>, 8(6), 679–698.",
    "Crow, F. C. (1984). Summed-area tables for texture mapping. <i>SIGGRAPH Computer Graphics</i>, 18(3), 207–212.",
    "Deshmukh, U. OMRChecker. https://github.com/Udayraj123/OMRChecker (MIT license).",
    "Duda, R. O., Hart, P. E. (1973). <i>Pattern Classification and Scene Analysis</i>. Wiley.",
    "Gonzalez, R. C., Woods, R. E. (2018). <i>Digital Image Processing</i>, 4th ed. Pearson.",
    "Gyamfi, E., Missah, Y. M. (2017). Pixel-based unsupervised classification approach for information detection on optical markup recognition sheet. <i>Advances in Science, Technology and Engineering Systems Journal</i>, 2(4), 121–132. doi:10.25046/aj020417.",
    "Hafeez, Aslam, Aziz, Aldehim (2024). An enhanced fault tolerance algorithm for optical mark recognition using smartphone cameras. <i>IEEE Access</i>, 12, 121305–121319. doi:10.1109/ACCESS.2024.3451972. (Abstract only was read.)",
    "Hartley, R. I. (1997). In defense of the eight-point algorithm. <i>IEEE Transactions on Pattern Analysis and Machine Intelligence</i>, 19(6), 580–593.",
    "Hartley, R., Zisserman, A. (2004). <i>Multiple View Geometry in Computer Vision</i>, 2nd ed. Cambridge University Press.",
    "Hernández-Mier et al. (2025). Unsupervised optical mark recognition on answer sheets for massive printed multiple-choice tests. <i>Journal of Imaging</i>, 11(9), 308. doi:10.3390/jimaging11090308.",
    "Otsu, N. (1979). A threshold selection method from gray-level histograms. <i>IEEE Transactions on Systems, Man, and Cybernetics</i>, 9(1), 62–66.",
    "Rosebrock, A. (2016). Bubble sheet multiple choice scanner and test grader using OMR, Python, and OpenCV. PyImageSearch, 3 October 2016. https://pyimagesearch.com/2016/10/03/bubble-sheet-multiple-choice-scanner-and-test-grader-using-omr-python-and-opencv/",
    "Sanders, I. Open-MCR. https://github.com/iansan5653/open-mcr (GPL-3.0).",
    "tsauvine (GitHub user). omr. https://github.com/tsauvine/omr (GPL-3.0).",
    "Yüksel, Çankaya, Yalçınkaya, Ateş (2016). Mobil tabanlı optik form değerlendirme sistemi. <i>Pamukkale Üniversitesi Mühendislik Bilimleri Dergisi</i>, 22(2), 94–99. (Abstract only was read.)",
]
for i, r in enumerate(refs, 1):
    story.append(Paragraph(f"[{i}] {r}", S["ref"]))

# ================================================================== APPENDIX
H1("Appendix A. Per-photograph results")
TAB([["Photograph", "Size", "Answers correct", "Score (true)", "Mean misalignment (px)"],
     ["sheetA_dim_light", "960×1280", "20/20", "20 (20)", "0.53"], ["sheetA_flat", "3024×4032", "20/20", "20 (20)", "0.67"], ["sheetA_right_tilt", "3024×4032", "20/20", "20 (20)", "0.64"],
     ["sheetB_flat", "3024×4032", "20/20", "16 (16)", "0.53"], ["sheetB_left_tilt", "960×1280", "20/20", "16 (16)", "0.64"], ["sheetB_shadow", "960×1280", "20/20", "16 (16)", "0.45"],
     ["sheetC_flat", "960×1280", "20/20", "15 (15)", "0.62"], ["sheetC_top_tilt", "960×1280", "20/20", "15 (15)", "0.68"],
     ["sheetD_flat", "960×1280", "20/20", "17 (17)", "0.47"], ["sheetD_right_tilt", "960×1280", "20/20", "17 (17)", "0.56"],
     ["sheetE_flat", "960×1280", "20/20", "20 (20)", "0.55"], ["sheetE_left_tilt", "960×1280", "20/20", "20 (20)", "0.59"],
     ["sheetF_flat", "960×1280", "20/20", "7 (7)", "0.42"], ["sheetF_tilt_shadow", "960×1280", "20/20", "7 (7)", "0.60"]],
    "Per-photograph results of the final configuration (the size column is the nominal size; the 11 small photographs are 960×1280 or 990×1280).", widths=[4.2, 2.6, 3.0, 3.0, 3.4])
H1("Appendix B. How to regenerate this report")
CODE("python -m src.experiments_stage9 report     # tables\npython report/build_report.py             # this PDF (edit the TEAM block and red placeholders first)")


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("DV", 7.5)
    canvas.setFillColor(colors.HexColor("#555555"))
    canvas.drawString(2 * cm, 1.2 * cm, "CENG471 · ID8 Automated OMR System")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {doc.page}")
    canvas.restoreState()


doc = BaseDocTemplate(PDF, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=1.9 * cm,
                      title=TEAM["title"], author="")
doc.addPageTemplates([PageTemplate(id="p", frames=[Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f")], onPage=footer)])
doc.build(story)
print("written", PDF)
