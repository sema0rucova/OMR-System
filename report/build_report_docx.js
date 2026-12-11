// Builds report/OMR_Report.docx  (Times New Roman 12 pt).  Run from the repo root:  node report/build_report_docx.js
// Placeholders are written as [[...]] and appear in red; fill them in before submission.
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle,
  AlignmentType, TabStopType, LevelFormat, PageBreak, Footer, PageNumber, HeadingLevel, TableLayoutType, VerticalAlign,
} = require("docx");

const ROOT = path.resolve(__dirname, "..");
const OUT = path.join(ROOT, "outputs");
const FONT = "Times New Roman";
const BODY = 24;      // 12 pt
const SMALL = 20;     // 10 pt (tables, captions)
const TEXTW = 9026;   // A4, 1 inch margins, DXA

// ------------------------------------------------------------------ inline markup
function runs(text, o = {}) {
  const size = o.size || BODY;
  const parts = text.split(/(\*\*.+?\*\*|~~.+?~~|_\{.+?\}|\^\{.+?\}|\{\{.+?\}\}|\[\[.+?\]\])/);
  const out = [];
  for (const p of parts) {
    if (!p) continue;
    let m;
    if ((m = p.match(/^\*\*(.+)\*\*$/))) out.push(new TextRun({ text: m[1], bold: true, font: FONT, size, italics: o.italics }));
    else if ((m = p.match(/^~~(.+)~~$/))) out.push(new TextRun({ text: m[1], italics: true, font: FONT, size, bold: o.bold }));
    else if ((m = p.match(/^_\{(.+)\}$/))) out.push(new TextRun({ text: m[1], subScript: true, font: FONT, size, italics: o.italics, bold: o.bold }));
    else if ((m = p.match(/^\^\{(.+)\}$/))) out.push(new TextRun({ text: m[1], superScript: true, font: FONT, size, italics: o.italics, bold: o.bold }));
    else if ((m = p.match(/^\{\{(.+)\}\}$/))) out.push(new TextRun({ text: m[1], font: "Courier New", size: size - 2 }));
    else if ((m = p.match(/^\[\[(.+)\]\]$/))) out.push(new TextRun({ text: "[" + m[1] + "]", bold: true, color: "C00000", font: FONT, size }));
    else out.push(new TextRun({ text: p, font: FONT, size, italics: o.italics, bold: o.bold }));
  }
  return out;
}

const body = [];
const P = (t, o = {}) => body.push(new Paragraph({
  children: runs(t, o), alignment: o.align || AlignmentType.JUSTIFIED, spacing: { before: 0, after: o.after ?? 120, line: 264 },
  keepNext: o.keepNext, indent: o.indent,
}));
const H1 = (t) => body.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: t, font: FONT, bold: true, size: 28 })], keepNext: true, spacing: { before: 280, after: 120 } }));
const H2 = (t) => body.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: t, font: FONT, bold: true, size: 24 })], keepNext: true, spacing: { before: 200, after: 80 } }));
const BUL = (items) => items.forEach((t) => body.push(new Paragraph({
  numbering: { reference: "bul", level: 0 }, children: runs(t), alignment: AlignmentType.JUSTIFIED, spacing: { before: 0, after: 60, line: 264 },
})));
let eqNo = 0;
const EQ = (t) => { eqNo++; body.push(new Paragraph({
  tabStops: [{ type: TabStopType.CENTER, position: TEXTW / 2 }, { type: TabStopType.RIGHT, position: TEXTW }],
  children: [new TextRun({ text: "\t", font: FONT, size: BODY }), ...runs(t, { italics: true }), new TextRun({ text: "\t(" + eqNo + ")", font: FONT, size: BODY })],
  spacing: { before: 60, after: 140 }, keepLines: true,
})); };
const CODE = (lines) => lines.forEach((l, i) => body.push(new Paragraph({
  children: [new TextRun({ text: l, font: "Courier New", size: 19 })], spacing: { before: 0, after: i === lines.length - 1 ? 140 : 0, line: 240 },
  shading: { type: ShadingType.CLEAR, fill: "F2F2F2" }, indent: { left: 120 }, keepLines: true,
})));

let figNo = 0, tabNo = 0;
function pngSize(f) { const b = fs.readFileSync(f); return [b.readUInt32BE(16), b.readUInt32BE(20)]; }
function FIG(file, caption, widthCm, maxHcm = 17) {
  const f = path.join(OUT, file);
  const [w, h] = pngSize(f);
  let wc = widthCm, hc = wc * h / w;
  if (hc > maxHcm) { hc = maxHcm; wc = hc * w / h; }
  figNo++;
  body.push(new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 80, after: 40 },
    children: [new ImageRun({ type: "png", data: fs.readFileSync(f), transformation: { width: Math.round(wc * 37.795), height: Math.round(hc * 37.795) },
      altText: { title: "Figure " + figNo, description: caption, name: "fig" + figNo } })] }));
  body.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 0, after: 160 }, children: [new TextRun({ text: "Figure " + figNo + ". ", bold: true, font: FONT, size: SMALL }), ...runs(caption, { size: SMALL })] }));
}
const border = { style: BorderStyle.SINGLE, size: 4, color: "808080" };
const borders = { top: border, bottom: border, left: border, right: border };
function TAB(rows, caption, widths) {
  tabNo++;
  const total = widths.reduce((a, b) => a + b, 0);
  const sc = TEXTW / total;
  const cw = widths.map((w) => Math.floor(w * sc));
  cw[cw.length - 1] += TEXTW - cw.reduce((a, b) => a + b, 0);
  body.push(new Paragraph({ keepNext: true, spacing: { before: 100, after: 60 }, children: [new TextRun({ text: "Table " + tabNo + ". ", bold: true, font: FONT, size: SMALL }), ...runs(caption, { size: SMALL })] }));
  body.push(new Table({
    width: { size: TEXTW, type: WidthType.DXA }, columnWidths: cw, layout: TableLayoutType.FIXED,
    rows: rows.map((r, i) => new TableRow({ tableHeader: i === 0, cantSplit: true, children: r.map((c, j) => new TableCell({
      borders, width: { size: cw[j], type: WidthType.DXA }, verticalAlign: VerticalAlign.TOP,
      margins: { top: 40, bottom: 40, left: 80, right: 80 },
      shading: i === 0 ? { type: ShadingType.CLEAR, fill: "DDE6F2" } : undefined,
      children: [new Paragraph({ spacing: { before: 0, after: 0 }, children: runs(String(c), { size: SMALL, bold: i === 0 }) })],
    })) })),
  }));
  body.push(new Paragraph({ spacing: { before: 0, after: 120 }, children: [] }));
}

// ================================================================== COVER
const C = (t, size, bold, after) => body.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 0, after }, children: runs(t, { size, bold }) }));
body.push(new Paragraph({ spacing: { before: 1400, after: 0 }, children: [] }));
C("CENG471 – INTRODUCTION TO IMAGE PROCESSING (TECH. ELECT.)", 28, true, 120);
C("2026–2027 Fall Semester", 24, false, 120);
C("Term Project Report", 24, false, 700);
C("Automated Optical Mark Recognition (OMR) System for Multiple-Choice Answer Sheets", 40, true, 200);
C("Project ID8", 26, false, 800);
const cell = (t, w, b) => new TableCell({ width: { size: w, type: WidthType.DXA }, borders: { top: border, bottom: border, left: border, right: border }, margins: { top: 80, bottom: 80, left: 120, right: 120 },
  shading: b ? { type: ShadingType.CLEAR, fill: "DDE6F2" } : undefined, children: [new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 0, after: 0 }, children: runs(t, { bold: b }) })] });
body.push(new Table({ width: { size: 7200, type: WidthType.DXA }, columnWidths: [4200, 3000], alignment: AlignmentType.CENTER, rows: [
  new TableRow({ children: [cell("Student name", 4200, true), cell("Student ID", 3000, true)] }),
  new TableRow({ children: [cell("SAMA ORUJOVA", 4200), cell("23118080401", 3000)] }),
  new TableRow({ children: [cell("ROUJINA GHASEMI", 4200), cell("23118080406", 3000)] }),
] }));
body.push(new Paragraph({ spacing: { before: 400, after: 0 }, children: [] }));
C("Group: two-person group (Project ID8)", 24, false, 80);
C("Semester: 2026–2027 Fall", 24, false, 80);
C("December 2026", 24, false, 80);
body.push(new Paragraph({ children: [new PageBreak()] }));

// ================================================================== ABSTRACT
H1("Abstract");
P("We present a complete optical mark recognition (OMR) system that grades a 20-question, five-option multiple-choice answer sheet from an ordinary smartphone photograph. The photograph may be tilted, shadowed or dimly lit. The system smooths the image with a Gaussian filter, computes Sobel gradients, thins the edges by non-maximum suppression, selects a threshold with Otsu’s method and closes gaps morphologically. It then finds the paper by connected components, a convex hull and a robust line fit, estimates a homography with the direct linear transform (DLT), rectifies the page by inverse mapping with bilinear interpolation, refines the registration against the printed template, binarises the page, measures the fill ratio of every bubble and applies a decision rule that separates blank, single and multiple marks. All image-processing steps are written from scratch with NumPy; no OpenCV or scikit-image routine is used.");
P("On 14 photographs of six differently filled sheets (280 questions) the system read 280 of 280 answers correctly and reproduced all 14 scores, with a mean bubble misalignment of 0.42–0.68 px per photograph after registration, in about 3–6 s per photograph on one CPU core. A stress test with 22 synthetic degradations on three photographs (66 runs) gave 46 correct readings and 20 explicit error messages; no run produced a silent wrong grade. A central finding is that, once the corners were found accurately, the remaining misalignment came from the printing geometry of the sheet and not from corner errors, which motivated a template-based fine registration. All parameters were tuned on the same 14 photographs, so the reported accuracy is optimistic for unseen sheets.");
P("**Keywords:** optical mark recognition, homography, perspective correction, Sobel edge detection, Otsu thresholding, adaptive thresholding, image registration, document image analysis.");

// ================================================================== 1 INTRODUCTION
H1("1. Introduction");
H2("1.1 Motivation and problem definition");
P("Multiple-choice exams are usually graded by dedicated optical scanners that need special forms and calibrated hardware. A phone camera is cheaper and always at hand, but a photograph introduces perspective distortion, uneven illumination, shadows, blur and compression noise. The goal of this project (topic ID8, ~~Automated OMR System~~) is to read and grade a printed answer sheet from such a photograph using classical image-processing techniques from the course, implemented by ourselves instead of called from a library.");
P("**Input:** one photograph (JPEG) of a printed A4 sheet with 20 questions in two columns of ten and five options A–E per question. **Output:** for each question the marked option, or the status ~~blank~~ or ~~multiple~~, and a score against a hard-coded answer key. **Application context:** a teacher grading a small quiz with a phone. **Processing stages:** gray conversion and smoothing, edge detection, paper localisation, homography estimation, rectification, registration, binarisation, fill-ratio measurement, decision and grading.");
H2("1.2 Assumptions, constraints and success criteria");
BUL(["The sheet is printed from our own template (Section 4.1), lies flat and shows all four paper corners; the background is darker than the paper.",
     "The answer key is fixed in the program; the grading policy is ours: blank = no credit, multiple marks = invalid, no negative marking.",
     "Technical constraint: Python and NumPy only for image processing (no OpenCV, scikit-image or scipy.ndimage in {{src/}}).",
     "Success criteria: (a) all answers on the test photographs read correctly; (b) mean bubble misalignment well below the bubble radius of 12 px; (c) no silent wrong grade under degradations, i.e. a failure must produce an explicit error message; (d) a few seconds per photograph on a laptop CPU."]);
H2("1.3 Research and engineering questions");
TAB([["No.", "Question", "Measured by (Section)"],
     ["Q1", "How accurately can a hand-written pipeline find the paper corners and rectify the page?", "Bubble misalignment in px; corner-method comparison (6.2)"],
     ["Q2", "Which error source limits the alignment: corner localisation, interpolation or the printed sheet?", "Implied-corner scatter, affine analysis (6.2, 6.3)"],
     ["Q3", "How well does a fill-ratio decision rule separate marked, blank and multiple marks?", "Fill-ratio gap, threshold sweep, accuracy (6.4)"],
     ["Q4", "Which binarisation is robust to illumination changes and shadows?", "Otsu vs adaptive vs fixed threshold (6.5, 6.6)"],
     ["Q5", "Under which degradations does the system fail, and does it fail loudly or silently?", "Stress test, geometry sweep (6.6, 6.7)"]],
    "Research questions and how they are tested.", [1, 6, 4]);
H2("1.4 What we implemented and what is external");
P("Everything in {{src/}} that touches pixels is our own implementation: convolution, Gaussian and Sobel filters, non-maximum suppression, Otsu and adaptive thresholds, morphology, connected components, convex hull, line fitting, the DLT and its linear solver, inverse warping, bilinear interpolation, normalised cross-correlation, fill ratios and the decision rule. External dependencies are NumPy (array arithmetic), Pillow (reading and writing JPEG/PNG and drawing the printable sheet), Matplotlib (figures) and, for the tests only, SciPy as an independent reference. No third-party OMR code or pretrained model was used or adapted (Section 2.2).");
H2("1.5 Organisation of the report");
P("Section 2 reviews related work, Section 3 describes the methodology, Section 4 the data, Section 5 the implementation, Section 6 the experiments, Section 7 discusses them, Section 8 states the individual contributions and Section 9 concludes.");

// ================================================================== 2 RELATED WORK
H1("2. Related Work");
P("Research on OMR spans scanner-based systems for massive exams and camera-based systems for single sheets. We discuss the central studies analytically, compare the approaches and then document the repositories and tutorials we inspected.");
H2("2.1 Central studies");
P("**Hernández-Mier et al. [14].** ~~Objective:~~ unsupervised OMR for massive printed multiple-choice tests. ~~Methods:~~ Otsu thresholding, homography-based alignment and morphological circle detection. ~~Data:~~ 6,029 scanned answer sheets. ~~Findings:~~ 96.15 % of the exams were read without any error and 99.95 % of the answers were correct, at about 1.04 s per sheet. ~~Limitations:~~ flatbed scans (mild perspective) and dataset-specific fallbacks. ~~Relevance:~~ it confirms the Otsu–homography–morphology chain, but our input is an uncontrolled phone photograph and our dataset is far smaller.");
P("**Arias Fisteus, Pardo and Fernández García [3].** ~~Objective:~~ grade multiple-choice exams with a low-cost webcam (the ~~Eyegrade~~ system). ~~Methods:~~ adaptive thresholding and Hough-line analysis to find the sheet. ~~Findings:~~ 97.0 % of decisions correct with a median of 7.73 s per sheet. ~~Limitations:~~ a camera setup with constrained pose and a slow processing time. ~~Relevance:~~ it is the closest setting to ours (camera instead of scanner). We replace the Hough transform by connected components and a robust line fit on the hull, and add a template-based registration.");
P("**Afifi and Hussain [1].** They apply image registration and then a machine-learned classifier of the answer boxes, which gives flexibility in the sheet layout at the price of training data. We use a fixed template and a hand-set rule, which is simpler and needs no training data but is less flexible. We read only the abstract and the method outline of this paper. **Hafeez et al. [11]**, **Gyamfi and Missah [10]** and **Yüksel et al. [19]** address fault-tolerant smartphone OMR, pixel-based unsupervised classification and a Turkish mobile form-grading system; we read only their abstracts and therefore cite them for context and do not compare against their figures.");
P("Classical foundations used in our pipeline are the Sobel operator [8], Canny’s non-maximum suppression [5], Otsu’s threshold [15], Andrew’s convex-hull algorithm [2], Hartley’s point normalisation and the DLT [12, 13], adaptive thresholding with integral images [4, 6] and the textbook treatment in Gonzalez and Woods [9].");
H2("2.2 Existing projects and tutorials");
TAB([["Project", "Address", "Authors", "License", "Files / approach examined", "Reused?"],
     ["OMRChecker", "github.com/Udayraj123/OMRChecker", "Udayraj Deshmukh", "MIT", "README and described pipeline (OpenCV page cropping, alignment, template-driven bubble reading)", "No"],
     ["Open-MCR", "github.com/iansan5653/open-mcr", "Ian Sanders", "GPL-3.0", "README (Python bubble-sheet scorer)", "No"],
     ["omr", "github.com/tsauvine/omr", "GitHub user tsauvine", "GPL-3.0", "README (threshold-based bubble analysis)", "No"],
     ["PyImageSearch tutorial [16]", "pyimagesearch.com, 2016-10-03", "Adrian Rosebrock", "License not checked", "Article text: paper contour, four-point transform, contour-based bubble detection", "No"]],
    "Repositories and tutorials examined (licenses read from the repository pages). We read the documentation only; no code or model from these sources was copied, adapted or run as part of our system.", [2.2, 3.2, 2.2, 1.6, 4, 1.2]);
H2("2.3 Comparison of approaches");
TAB([["Design choice", "Alternative A", "Alternative B (ours)", "Trade-off"],
     ["Locating the sheet", "Hough lines on edges [3]", "Connected components, convex hull, best quadrilateral, line fit", "B needs no parameter space and is fast (0.09 s); A tolerates gaps in the border but costs more"],
     ["Reading bubbles", "Detect bubble contours in the rectified image [16]", "Measure fill at template positions after registration", "B is immune to bubble-shape errors but needs accurate registration (Section 3.7)"],
     ["Decision", "Machine-learned box classifier [1]", "Fill ratio and a threshold rule", "B needs no training data and is easy to explain; A adapts to other layouts"],
     ["Binarisation", "Global Otsu [15]", "Local mean via integral image [4, 6]", "B costs about 0.02 s more and resists shadows (Section 6.6)"]],
    "Comparison of alternative approaches for the main design choices.", [2, 3, 3.4, 4]);
P("Compared with the surveyed work, our contributions are (i) a fully from-scratch implementation of the classical pipeline, (ii) a quantitative analysis of how corner error, print geometry and thresholding propagate to read errors and (iii) a failure-mode study showing which degradations lead to an explicit rejection instead of a silent error. We make no claim of beating published accuracy figures, which come from other and larger datasets.");

// ================================================================== 3 METHODOLOGY
H1("3. Methodology");
FIG("stage3_fig1_pipeline.png", "Pipeline stages on one photograph: edge map, components, hull and quadrilateral, refined corners and rectified page. Panel labels are in Turkish, the team’s working language.", 15.5, 10);
P("The pipeline has nine steps (Table 4 maps each to its module). Images are float arrays in 0–255; binary images are 0/1 arrays; corner arrays have shape (4, 2) in the order top-left (TL), top-right (TR), bottom-right (BR), bottom-left (BL). For speed, steps 1–5 run on a copy shrunk by block averaging to at most 640 px on the longest side; the corners are mapped back with c·k + (k − 1)/2, where k is the integer shrink factor and the half-pixel term accounts for block-mean pixel centres.");
H2("3.1 Pre-processing");
P("The photograph is converted to gray with the luminance weights 0.299 R + 0.587 G + 0.114 B and smoothed by a separable Gaussian filter (σ = 1.5 px, kernel size 2⌈3σ⌉ + 1 = 11) with replicate padding. Smoothing suppresses sensor noise and paper texture that would otherwise become edges. Convolution is our own function; a separable kernel reduces the cost from O(N·k²) to O(N·k) for N pixels and kernel width k.");
H2("3.2 Edge map");
P("Sobel masks give the horizontal and vertical derivatives G_{x} and G_{y}. The gradient magnitude and direction are");
EQ("|∇I| = √(G_{x}^{2} + G_{y}^{2}),     θ = atan2(G_{y}, G_{x})");
P("Non-maximum suppression (NMS) compares each pixel with its two neighbours along the gradient direction (quantised to 0°, 45°, 90°, 135°) and keeps only local maxima, which thins edges to one pixel. The edge threshold is chosen automatically with Otsu’s criterion on the magnitude histogram, maximising the between-class variance");
EQ("t* = argmax_{t} ω_{0}(t) ω_{1}(t) [μ_{0}(t) − μ_{1}(t)]^{2}");
P("where ω and μ are the class probabilities and means below and above t. The threshold is computed ~~before~~ NMS on all magnitudes; computing it from the thinned map (our first version) pushed it up and broke the weak outer border. A 3 × 3 square morphological closing (dilation followed by erosion) then bridges one-pixel gaps. Opening was rejected: on the thin NMS map it deletes one-pixel lines (F1 = 0 in our synthetic test).");
H2("3.3 Paper localisation");
P("Edge pixels are labelled with 8-connected components (breadth-first search, O(N)). The three largest components are candidates. For each, the convex hull is built with Andrew’s monotone chain (O(M log M) for M points), and the quadrilateral of maximum area among all vertex 4-tuples of the hull is selected (O(H^{3}) for H hull vertices, which is small). A candidate is accepted only if it passes validity checks: area between 10 % and 99.5 % of the image, convexity, and a long-to-short side ratio of at most 6. Otherwise a clear ~~paper not found~~ error is raised.");
P("The hull quadrilateral snaps to hull vertices, so a rounded paper corner biases it. We therefore refine each side: edge points inside a band of 2 % of the image diagonal around the side (excluding 10 % at each end) are fitted by a total-least-squares line n·p = c, with four rounds of outlier rejection at 1.5 px. Adjacent fitted lines are intersected to give the corners, which are ordered clockwise starting from the corner with the smallest x + y.");
H2("3.4 Homography estimation");
P("A homography maps photo points (x, y) to template points (x′, y′):");
EQ("x′ = (h_{11}x + h_{12}y + h_{13}) / (h_{31}x + h_{32}y + 1),     y′ = (h_{21}x + h_{22}y + h_{23}) / (h_{31}x + h_{32}y + 1)");
P("Multiplying out the denominator gives two linear equations per correspondence, so four corners give an 8 × 8 linear system in the eight unknowns (h_{33} = 1), set up by the direct linear transform (DLT) and solved with our own Gaussian elimination with partial pivoting. Following Hartley [12], points are first normalised (centroid at the origin, mean distance √2); this lowers the condition number of the system from about 4·10^{6}–1.3·10^{7} to about 3.4. The target is the A4 paper in template coordinates: because the 850 × 1100 px template is printed inside a 15 mm margin, the paper corners map to (−70.7, −70.7), (920.7, −70.7), (920.7, 1330.7) and (−70.7, 1330.7). Mapping them to the template rectangle instead would shift the whole bubble grid.");
FIG("stage4_fig1_concept.png", "Homography concept: a perspective photograph (left, corners marked) is mapped to a top-down page whose bubble centres sit on the template grid (right).", 12.5, 7);
H2("3.5 Warping and interpolation");
P("For each pixel (x, y) of the 850 × 1100 rectified page we compute the source position [u, v, w]^{T} = H^{−1}[x, y, 1]^{T} and sample the photograph at (u/w, v/w) (~~inverse mapping~~). Forward mapping would leave holes when enlarging (56–66 % of the output on 960 × 1280 photographs) and multiple hits when reducing. The value at the non-integer source point is obtained by bilinear interpolation:");
EQ("I(u, v) = (1 − f_{x})(1 − f_{y}) a + f_{x}(1 − f_{y}) b + (1 − f_{x}) f_{y} c + f_{x} f_{y} d")
P("with f_{x} = u − ⌊u⌋, f_{y} = v − ⌊v⌋ and a, b, c, d the four neighbouring pixels. For 12-megapixel photographs the local scale is 1.2–2.8 source pixels per output pixel, so a block-mean prefilter with k = ⌊median scale⌋ is applied first to avoid aliasing; the corners are transformed by (x − (k − 1)/2)/k. Pixels falling outside the photograph are marked invalid.");
H2("3.6 Orientation check");
P("The sheet may be photographed rotated by 90° or 180°. The four cyclic shifts of the corner order are tried; for each, the page is rectified and the normalised cross-correlation (NCC) of the bubble rings with the blank template is computed (Section 3.7). A rotation is accepted if its median NCC is clearly the best (correct orientation: median NCC ≥ 0.82 with all bubbles valid; wrong orientation: about 0.17 with none valid, measured on 6 photographs). If even the best orientation has NCC < 0.5 or fewer than 50 % valid bubbles, the program raises a ~~sheet does not match the template~~ error instead of grading.");
H2("3.7 Template-based fine registration");
P("For each of the 100 bubbles the ring of the blank template is shifted over ±14 px in the rectified page and the shift maximising the normalised cross-correlation");
EQ("NCC = Σ M (F − F̄)(R − R̄) / √( Σ M (F − F̄)^{2} · Σ M (R − R̄)^{2} )")
P("is found (F: page patch, R: template patch, M: ring mask of radius 8–17 px, which excludes the interior where marks are; sub-pixel position by a three-point parabola). NCC is invariant to brightness and contrast. An affine displacement field d(p) = Mp + a is fitted to the reliable bubbles (NCC ≥ 0.35, not at the search limit), the target corners are corrected as T′ = (I + M)^{−1}(T − a), and the page is warped once more. The result is kept only if enough bubbles are valid and the measured misalignment decreases. The same measurement is reported to the user as an alignment-quality indicator.");
H2("3.8 Binarisation, fill ratio and decision rule");
P("**Binarisation.** Two methods were implemented and compared: Otsu thresholding restricted to the answer area (the thick frame and title would otherwise dominate the histogram), and an adaptive local-mean threshold, dark if I < (1 − c)·mean_{w×w}(I) with w = 61 and c = 0.15, where the local mean is computed with an integral image [4, 6] so that the cost does not depend on w. A fixed threshold serves as baseline. The default is the adaptive method (Section 6.5).");
P("**Fill ratio.** For every bubble the fraction of dark pixels inside a disk of radius 0.6R = 7.2 px (R = 12 px is the printed radius) is measured, which excludes the printed ring. This yields a 20 × 5 matrix r.");
P("**Decision.** For a question with fill ratios r_{1..5}: if max r < t_{fill} = 0.40 the answer is ~~blank~~; otherwise every option with r ≥ max(t_{fill}, 0.7·max r) counts as marked; one option gives a ~~single answer~~, more than one a ~~multiple mark~~. The relative term prevents a light smudge beside a firm mark from being counted as a double mark. A question is flagged ~~uncertain~~ if its best ratio lies in [0.20, 0.75). **Grading:** blank = no credit, multiple = invalid, single = correct if equal to the key; score = number correct out of 20. This policy is our assumption and is implemented in one function.");
TAB([["Step", "Operation", "Module / main functions", "Complexity"],
     ["1", "Gray conversion, Gaussian smoothing", "preprocess.py (to_gray, gaussian_blur)", "O(N k)"],
     ["2", "Sobel, NMS, Otsu, closing", "edges.py, morphology.py", "O(N)"],
     ["3", "Components, hull, quadrilateral, line fit", "contours.py, paper.py", "O(N) + O(H^{3})"],
     ["4", "DLT homography", "homography.py (find_homography)", "O(1) (8 × 8 system)"],
     ["5", "Inverse warp, bilinear interpolation", "warp.py", "O(output pixels)"],
     ["6", "Orientation check, fine registration", "alignment.py, register.py, main.py", "O(100 bubbles × search^{2})"],
     ["7", "Binarisation", "binarize.py", "O(N)"],
     ["8", "Fill ratio, decision, grading", "bubbles.py, grade.py", "O(100 × disk area)"],
     ["9", "End-to-end program, errors, CLI", "main.py", "–"]],
    "Pipeline steps, their implementation and complexity (N = number of pixels).", [0.8, 4, 4.4, 2.6]);

// ================================================================== 4 DATA
H1("4. Datasets and Preparation");
H2("4.1 Answer sheet template");
P("A one-page A4 PDF and an 850 × 1100 px reference image were generated by our own script ({{make_template.py}}): a thick black frame, a header, 20 questions in two columns of ten, and five circular bubbles (A–E) per question with a printed radius of 12 px on the template grid (about a 15 mm print margin). All bubble centres come from a single function, so the drawn and the read coordinates cannot diverge.");
H2("4.2 Self-collected photographs");
P("The team printed the sheet, filled it by hand according to a plan and photographed it with a phone. The data set is self-collected; there is no public benchmark for this sheet, so it is documented in Table 5 and Figure 3.");
TAB([["Property", "Value"],
     ["Name / source", "OMR test photographs (data/photos), taken by the project team; ground truth in data/ground_truth.csv"],
     ["Citation / restrictions", "Own data, no external source; no access restriction"],
     ["Number of images", "14 photographs of 6 differently filled sheets (A–F), 2–3 photographs each"],
     ["Resolution / format", "3 photographs of 3024 × 4032 px and 11 of 960 × 1280 or 990 × 1280 px; JPEG"],
     ["Conditions", "flat, tilted (left, right, top), shadow, dim light"],
     ["Labels", "20 answers per sheet: 280 labelled questions, 268 single answers (A 64, B 54, C 51, D 44, E 55), 6 blank, 6 multiple marks"],
     ["Deliberate hard cases", "marks overflowing the bubble (A, C, F), wrong answers (B, C), blank answers (C), double marks (D), half-filled bubbles (E), pencil marks with random answers (F)"],
     ["Partitions", "none: the system has no trained parameters. Parameters were chosen on all 14 photographs; there is no independent test set (Section 7)"]],
    "Documentation of the photograph set.", [3, 8]);
FIG("report_fig_dataset.png", "Representative input photographs, one per sheet: A flat, B left tilt, C top tilt, D right tilt, E left tilt, F tilted with shadow.", 11, 9.5);
P("**Ground truth.** The file {{data/ground_truth.csv}} was written from the team’s filling plan, that is, from what was intended to be marked on each printed sheet, and not from the output of the algorithm. [[TEAM: confirm that this file was checked by hand against the physical sheets]]");
H2("4.3 Preparation and synthetic data");
P("The photographs are used as taken; the only preparation is the EXIF-orientation correction on loading, gray conversion, and the shrink to 640 px inside the pipeline. No corner labels exist for real photographs, so corner accuracy is assessed indirectly through bubble alignment (Section 6.2). For controlled experiments we generate synthetic photographs from the template (known homography, optional gradient shadow, noise, blur, print-scale error) and degrade real photographs (noise, blur, darkness, contrast, shadow, resolution, rotation, covered corner, cropped edge, no paper). Synthetic data are used for tests and sensitivity studies only, never to choose the decision threshold.");

// ================================================================== 5 IMPLEMENTATION
H1("5. Implementation");
P("**Environment.** Python 3.13, NumPy 2.5, Pillow 12.3 (JPEG/PNG input and output, drawing the sheet and overlays), Matplotlib 3.11 (figures) and SciPy 1.18 (tests only, for example scipy.ndimage.correlate and map_coordinates as independent references). Operating system: Linux; timings were measured on 2 vCPU Intel Xeon 2.3 GHz with 7 GB RAM, one process. No function from OpenCV or scikit-image and no numpy.linalg call is used in {{src/}}.");
TAB([["Module", "Content"],
     ["preprocess.py, edges.py, morphology.py", "gray conversion, convolution, Gaussian, Sobel, magnitude and direction, Otsu, NMS, dilation, erosion, opening, closing"],
     ["contours.py, paper.py", "connected components, convex hull, best quadrilateral, robust line fit, paper detection with validity checks"],
     ["homography.py, warp.py", "DLT 8 × 8 system, Gaussian elimination, point normalisation, inverse mapping, bilinear and nearest sampling, block prefilter"],
     ["alignment.py, register.py", "ring NCC offsets, alignment report, affine fine registration"],
     ["binarize.py, bubbles.py, grade.py", "Otsu, fixed and adaptive thresholds, fill ratios, decision rule, grading, ground-truth comparison"],
     ["main.py, config.py", "end-to-end program, orientation search, error handling, command line, all parameters"],
     ["make_template.py", "generates the printable sheet and the reference image"],
     ["tests/ (185 tests)", "unit tests against hand calculations and SciPy, mutation checks, end-to-end tests on synthetic photographs"],
     ["experiments_stage*.py", "scripts that regenerate every table and figure of Section 6"]],
    "Source layout of the repository.", [4.2, 8]);
H2("5.1 Installation and execution");
CODE(["pip install -r requirements.txt     # numpy, Pillow, matplotlib (scipy only for the tests)",
      "python -m src.main data/photos/sheetA_right_tilt.jpg                # grade one photograph",
      "python -m src.main data/photos/*.jpg --out outputs/demo             # plus debug images",
      "python -m src.main photo.jpg --key BADCEABDCEEBCADBACDE --json      # custom key, JSON output",
      "python -m tests.run_all                                             # 185 tests, about 2 minutes",
      "python -m src.experiments_stage9 e2e|params|stress|geometry|report  # regenerate Section 6"]);
P("The program prints per-question answers and statuses (ok, blank, multiple), the score, the alignment quality, warnings (for example uncertain or misaligned questions) and the run time. Failures (paper not found, sheet does not match the template, unreadable file) print a message on standard error and exit with code 2. With {{--out}} it writes the rectified page, the binary image, the graded overlay, a corners overlay and a JSON result per photograph. The source code and the report refer to the same repository version (https://github.com/sema0rucova/omr-system).");
H2("5.2 Verification");
P("Every module has unit tests that compare against hand-calculated values or an independent implementation (SciPy). In addition we ran ~~mutation checks~~: deliberately breaking a sign or an index and verifying that at least one test fails. Examples are the half-pixel term of the shrink back-transformation, the line pairing in the corner intersection, the sign of the parabola vertex and the use of H instead of H^{−1} in the warp. A few mutants survived because they were equivalent (for example trimming of the line-fit band end points, which the robust fit makes redundant); they are documented in the stage notes of the repository.");

// ================================================================== 6 EXPERIMENTS
H1("6. Experiments and Results");
P("**Protocol.** All numbers are produced by {{src/experiments_stage*.py}} on the 14 photographs of Section 4 (and, where stated, on synthetic images with known geometry). The metrics are defined where they are used: read accuracy (fraction of the 280 answers equal to the ground truth), exact scores (photographs whose score equals the true score), mean bubble misalignment in px (mean distance between each template ring and its best-matching position in the rectified page), the fill-ratio margin between marked and unmarked bubbles, and run time. Precision/recall/F1 with a 2 px tolerance are used only for the edge map on synthetic images. **Caveat:** the same 14 photographs were used to choose parameters and to evaluate, and photographs of one sheet are not independent. The results show that the method works on this set and how sensitive it is; they do not estimate accuracy on unseen sheets.");
H2("6.1 Edge detection and morphology");
FIG("stage2_fig1_pipeline.png", "From the gray photograph to the edge map: Gaussian smoothing, Sobel magnitude, non-maximum suppression and closing.", 15, 9);
P("Parameters were compared on synthetic paper images with known borders and on the real photographs. σ = 1.5 with Otsu and NMS reaches F1 ≈ 1.0 on clean and noisy synthetic images; a fixed relative threshold of 0.1 was weak (F1 0.25–0.58) and 0.3 depends on the lighting. Without NMS the edge map is a thick band; with NMS it is one pixel wide. On a thick, noisy edge map an opening 3 × 3 raised precision from 0.24 to 0.97, but on the thin NMS map it erases the border, so only closing is used. On all 14 photographs the outer paper border appears as a continuous line (edge density 2.3–3.0 % of the pixels, 0.05 s at 640 px).");
H2("6.2 Paper corners and registration");
P("We compared four ways of obtaining the corners on all 14 photographs (Table 7): the crude end points of the edge map, the hull quadrilateral, the hull with the line fit of Section 3.3, and the line fit followed by the fine registration of Section 3.7.");
TAB([["Corner method", "Mean misalignment (px)", "Aligned sheets", "Answers correct", "Exact scores"],
     ["Crude (end points of the edge map)", "5.21", "1 / 14", "99.6 %", "13 / 14"],
     ["Hull quadrilateral", "7.43", "0 / 14", "99.6 %", "13 / 14"],
     ["Hull + line fit (Section 3.3)", "6.90", "0 / 14", "99.6 %", "13 / 14"],
     ["Hull + line fit + fine registration (final)", "0.57", "14 / 14", "100 %", "14 / 14"]],
    "Corner-finding variants on 14 photographs. “Aligned” means mean misalignment ≤ 3 px and at least 90 % of bubbles within 6 px. Corner finding itself takes 0.09 s on average (0.12 s maximum).", [5, 2.4, 2, 2.2, 2]);
P("**The surprising result** is that the more careful corner finders did ~~not~~ improve the alignment (hull 7.4 px, line fit 6.9 px, versus 5.2 px for the crude method). The displacement was systematic: median offsets of −3 to −5 px in x and −3 to −6 px in y depending on the method, with an affine part. We tested two explanations. If the corners were wrong, the “true” corner implied by each photograph’s measured shift would scatter across photographs; instead the scatter was 2.1–2.8 px for all methods and the offsets were consistent from photograph to photograph. Measured against the template, the print has a horizontal scale error of about −0.9 % and a vertical offset of about −5 px (an affine fit leaves a 0.55 px residual): the printer did not print the 850 × 1100 template at exactly 100 % inside the 15 mm margin. Registration against the printed rings therefore corrects the print geometry and not only the camera pose. It reduces the misalignment to 0.57 px and fixes the last misread answer.");
FIG("stage3_fig3_alignment.png", "Bubble misalignment per photograph for the four corner methods (labels in Turkish).", 12.5, 7);
P("~~Caveat.~~ After registration the alignment metric is partly self-referential, because the registration optimises the same NCC offsets that the metric reports. The independent evidence is the read accuracy (100 %, up from 99.6 %) and the 0.0 maximum fill ratio of unmarked bubbles in Section 6.4.");
H2("6.3 Homography, warping and interpolation");
P("**Homography.** On 200 random skew quadrilaterals the DLT solution recovers the true H (corner error below 10^{−8} px) and equals NumPy’s solver. A pitfall found by a test: cyclically shifting the corner order gives a perfect reprojection error of 0 but a page rotated by 90°; reprojection cannot detect it, which is why the NCC orientation check of Section 3.6 exists. An affine transformation fitted to perfect corners deviates by 64–83 px on moderately and 171–214 px on strongly skewed pages (bubble radius 12 px), so a full homography is necessary for hand-held photographs. A synthetic noise study (Gaussian error added to each corner coordinate, 960 × 1280 scale) shows that the bubble displacement is about 1.1–1.4 times the corner error: 1 px → 1.1–1.4 px, 3 px → 3.4–4.1 px, and at 5 px error (5.7–6.8 px shift) 4–11 % of the bubbles move farther than the radius.");
P("**Interpolation.** Forward mapping leaves 56–66 % of the output undefined on 960 × 1280 photographs; inverse mapping leaves none. On the 11 real photographs of about 960 × 1280 the mean absolute difference from a 4 × 4 supersampled reference is 2.46 gray levels for nearest-neighbour and 0.24 for bilinear; on three 12-megapixel photographs 3.72 (nearest), 1.83 (bilinear) and 1.60 (bilinear with the block prefilter). Against a sharp synthetic reference, nearest-neighbour has a lower mean absolute error than bilinear (3.9–4.9 against 4.7–5.8), because the photograph is already soft and bilinear blurs it further; when the reference is smoothed like a camera image the order reverses (1.1–1.8 against 3.1–3.5). We keep bilinear because it removes one-pixel staircases and the extra blur is harmless for fill ratios; the choice rests on the supersampled reference, not on the sharp-reference error.");
FIG("stage6_fig2_interp_zoom.png", "Nearest-neighbour and bilinear interpolation (zoom and difference maps; labels in Turkish).", 14, 7);
H2("6.4 End-to-end accuracy and decision threshold");
TAB([["Quantity", "Result (14 photographs, 280 questions)"],
     ["Answers read correctly", "280 / 280 (100 %)"],
     ["Scores identical to ground truth", "14 / 14"],
     ["Mean misalignment after registration", "0.42–0.68 px per photograph; all 14 photographs aligned"],
     ["Lowest fill ratio of a marked answer (per photograph)", "0.64 (half-filled bubbles of sheet E)"],
     ["Highest fill ratio of an unmarked bubble", "0.00"],
     ["Time per photograph", "about 3–6 s (1–12 MP), one core, including Python start-up"]],
    "End-to-end result of the final configuration (adaptive threshold, fine registration). Per-photograph values are in Appendix A.", [5, 6]);
P("Before registration (Stage 8: Otsu, crude corners) 279 of 280 answers were correct; the single error was the half-filled question 7 of the left-tilted sheet E, whose fill ratio of 0.33 fell below the 0.40 threshold. After registration the half-filled bubbles measure 0.64–0.65. A sweep of the decision threshold after registration (Figure 7) gives zero errors for any t_{fill} from 0.05 to 0.60 and any relative factor from 0.5 to 0.9; errors begin at 0.70, where the half-filled marks are lost. We keep 0.40, the middle of the plateau. The plateau reflects the large gap between the largest unmarked ratio (0.00) and the smallest marked ratio (0.64) ~~on this set~~; before registration the unmarked maximum was 0.35 because of ring leakage, which shows that a different print or camera could narrow the gap.");
FIG("stage9_fig2_threshold.png", "Number of errors versus the fill threshold after fine registration (labels in Turkish).", 9, 6.5);
H2("6.5 Binarisation methods");
TAB([["Method (after registration)", "Errors in 280 questions", "Accuracy"],
     ["Otsu (answer area)", "0", "100 %"], ["Adaptive local mean (w = 61, c = 0.15), default", "0", "100 %"],
     ["Fixed threshold 100", "121", "56.8 %"], ["Fixed threshold 128", "15", "94.6 %"], ["Fixed threshold 160", "0", "100 %"]],
    "Binarisation methods on the 14 registered pages.", [6, 3, 2]);
P("Fixed thresholds depend strongly on the illumination (121 errors at 100, none at 160, which merely fits this set), so they are kept only as a baseline. Otsu and the adaptive threshold are equally accurate on the real photographs. We nevertheless switched the default from Otsu to the adaptive threshold after the stress test of Section 6.6; this decision was influenced by an evaluation set and is reported as such. The cost is about 0.02 s per page.");
FIG("stage8_fig1_binarization.png", "Binarisation under normal light, shadow and dim light: fixed 128, Otsu and local mean (labels in Turkish).", 14.5, 8);
H2("6.6 Challenging cases: stress test");
P("To probe robustness, three photographs (sheets D flat, B left tilt, F tilted with shadow) were degraded in 22 ways and processed end to end (66 runs). A run is classified as ~~correct~~ (all 20 answers correct), ~~explicit error~~ (the program refuses with a message) or ~~silent misread~~ (a score is given although an answer is wrong). The last class is the dangerous one.");
TAB([["Degradation", "Outcome (3 photographs each)"],
     ["Gaussian noise σ = 10, 25, 50; salt-and-pepper 5 %", "all correct"],
     ["Blur σ = 2 px", "all correct"],
     ["Blur σ = 4 and 6 px", "explicit error (sheet does not match the template)"],
     ["Darkness ×0.5, ×0.25, ×0.12; contrast ×0.4", "all correct"],
     ["Gradient shadow (two strengths)", "all correct with the adaptive threshold; global Otsu failed silently (accuracy 0.5) in 4 of the 6 shadow cases"],
     ["Resolution 480 px (longest side)", "all correct"],
     ["Resolution 320 and 200 px", "explicit error"],
     ["Rotation by 90° and 180°", "all correct (orientation search)"],
     ["Object covering one corner", "1 of 3 correct, 2 of 3 explicit error"],
     ["Top 25 % of the paper cropped out; no paper", "explicit error"]],
    "Summary of the 22 degradations: 46 correct, 20 explicit errors, 0 silent misreads.", [6, 6]);
FIG("stage9_fig1_stress.png", "Stress-test outcome per degradation and photograph (labels in Turkish). No cell is a silent misread.", 8.5, 14);
P("The shadow finding is the main lesson: a global Otsu threshold computed on the answer area is pulled by the shadow gradient so that shaded bubbles are misread without any warning, while the registration and NCC checks still succeed because NCC is invariant to illumination. The adaptive method and a flat-field correction both read all shadow cases correctly. Because the decision to change the default was taken after seeing this test set, the 100 % result for shadows is not an independent validation. The top-edge crop initially did nothing at 12 %; the test was changed to 25 % so that a border is actually missing.");
H2("6.7 Geometry sweep and parameter sensitivity");
P("A synthetic sweep with known geometry (the template rendered under controlled projective poses on a dark background, adaptive default) gave 100 % correct reading for keystone ratios (top over bottom width) 1.0, 0.85, 0.70, 0.55 and 0.40; in-plane rotations 0°, 10°, 20°, 30°, 45°, 60°, 90°, 135° and 180°; and a paper filling 95 %, 60 % and 40 % of the frame. With the paper at 30 % of the frame the program reports that no paper was found (minimum area 10 % at the working scale). A first version of this sweep falsely failed at rotations of 20° and more because the synthetic paper extended outside the frame; this was a test bug and was fixed.");
TAB([["Setting", "Paper found", "Max corner shift vs default (px)", "Answers correct"],
     ["Gaussian σ = 1.0", "14/14", "0.62", "100 %"], ["σ = 2.0", "14/14", "0.25", "100 %"], ["σ = 3.0", "14/14", "0.72", "100 %"], ["σ = 4.0", "14/14", "1.04", "100 %"],
     ["No closing", "14/14", "0.00", "100 %"], ["Closing 5 × 5 square / disk", "14/14", "0.02 / 0.00", "100 %"],
     ["NMS off", "14/14", "3.56", "100 %"], ["Edge threshold 10 % of maximum instead of Otsu", "14/14", "0.00", "100 %"]],
    "Sensitivity of corner finding to the edge-stage parameters (default: σ = 1.5, NMS on, closing 3 × 3, Otsu).", [6, 2, 3.4, 2.4]);
P("Corner finding is insensitive to these parameters because the later stages (line fit, registration) absorb the differences: the largest change in the corners is 3.6 px with NMS off, and the final answers are unaffected in all cases.");

// ================================================================== 7 DISCUSSION
H1("7. Discussion");
P("**What worked.** The classical chain edge map, components, hull, homography, inverse warp and fill ratio is sufficient for tilted, shaded and dim photographs of a printed sheet. The correct reading of all 14 photographs rests mainly on the large gap between the fill of marked and unmarked bubbles once the page is registered to about 0.6 px.");
P("**What did not work as expected.** (i) Better corner estimation did not improve the alignment, because the print geometry dominated; the clue was that the offset was the same in every photograph. (ii) Global Otsu thresholding was not robust to shadows. (iii) Our first synthetic geometry sweep and our first top-edge-crop test were flawed, not the system. We kept these episodes in the report because they show how easily an unchecked experiment misleads.");
P("**Limitations.**");
BUL(["**Evaluation:** 14 photographs of 6 sheets, one printer and one phone; tuning and evaluation on the same set; ground truth from a plan; synthetic stress degradations; a linear shadow gradient. Accuracy on new sheets may be lower.",
     "**Layout:** the template is fixed (20 × 5). Other layouts need the generator and the reference image changed. A different printer scale is handled by the registration only within ±14 px.",
     "**Geometry:** the paper must be flat and visible with four corners. A torn or covered corner, a heavily cropped page or a very small paper (< 10 % of the frame) is rejected, not repaired. Lens distortion and curled paper are not modelled.",
     "**Focus:** blur with σ ≥ 4 px and resolution ≤ 320 px are rejected; with σ = 2 the system still reads correctly.",
     "**Marks:** half-filled bubbles are decided by one threshold (0.40) and flagged when the fill lies between 0.20 and 0.75; very light pencil or erased marks may be misjudged.",
     "**Speed:** about 3–6 s per photograph in pure NumPy; the O(H^{3}) quadrilateral search and the 100-bubble NCC search dominate and could be vectorised or restricted."]);
P("**Possible improvements.** Hysteresis edge thresholding; a flat-field correction before thresholding; sub-pixel corner refinement at the original resolution; the printed frame as a second registration source; an independent test set with a second phone and printer; and a confidence output that combines NCC, misalignment and fill-ratio margins.");

// ================================================================== 8 CONTRIBUTIONS
H1("8. Individual Contributions and Learning Outcomes");
P("Table 12 follows the task list of the project (task numbers #1–#34). It states the responsibility assigned to each member. Both members are accountable for the complete project and must be able to explain every module, including those assigned to the other member. [[TEAM: confirm or correct the “Written by” column so that it states who actually wrote, tested and documented each item]]");
TAB([["Task list", "Work package", "Responsible", "Modules / evidence"],
     ["#1–#5", "Language and library decision, repository, answer-sheet template and key, test photographs and ground truth, interface between the two parts", "Both", "config.py, make_template.py, data/, INTERFACE.md"],
     ["#6–#9", "Image loading, gray conversion, 2D convolution (zero / replicate padding), Gaussian kernel and blur", "Roujina Ghasemi", "preprocess.py, test_preprocess.py"],
     ["#10–#12", "Sobel gradients, magnitude and direction, thresholding with non-maximum suppression", "Roujina Ghasemi", "edges.py, test_edges.py"],
     ["#13", "Dilation, erosion, opening, closing", "Roujina Ghasemi", "morphology.py, test_morphology.py"],
     ["#14–#17", "Contours / connected components, largest quadrilateral, four ordered corners (hand-over to the homography), intermediate visualisations", "Roujina Ghasemi", "contours.py, paper.py, test_contours.py, test_paper.py, experiments_stage3.py"],
     ["#18–#20", "Target rectangle (A4 ratio), DLT system, solution of H and verification", "Sama Orujova", "homography.py, test_homography.py"],
     ["#21–#23", "Inverse mapping, bilinear interpolation with border handling, rectified image and alignment check", "Sama Orujova", "warp.py, alignment.py, test_warp.py, test_alignment.py"],
     ["#24–#28", "Binarisation, bubble grid and fill ratio, decision rule, grading against the key", "Sama Orujova", "binarize.py, bubbles.py, grade.py and their tests"],
     ["#29", "End-to-end program, orientation check, error handling, fine registration", "Both", "main.py, register.py, test_main.py, test_register.py"],
     ["#30–#31", "Accuracy measurement, parameter tuning, hard cases", "Both", "experiments_stage9.py, outputs/stage9_*"],
     ["#32–#34", "Report, README and code layout, presentation and live demo", "Both", "report/, README.md, presentation"]],
    "Contribution statement based on the task list.", [1.4, 5.2, 2, 4]);
P("[[TEAM: for each member, state in two or three sentences which research, data preparation, algorithm design, coding, experiments, documentation and presentation parts they personally did, as required by the guidelines. Also state which sections each member presents and who runs which part of the live demonstration]]");
P("**Tools and assistance.** [[TEAM: state here, as the course integrity policy requires, which external tools and assistants were used (for example an AI coding assistant) and for which parts, and who reviewed and understood every part]]");
P("**Learning outcomes (Roujina Ghasemi).** Topics covered by the assigned tasks: separable convolution and padding, Gaussian smoothing, Sobel gradients, Otsu’s criterion, non-maximum suppression, morphological operators, connected-component labelling, convex hulls and robust line fitting. [[TEAM: Roujina adds 3–5 sentences in her own words]]");
P("**Learning outcomes (Sama Orujova).** Topics covered by the assigned tasks: projective geometry and the DLT, solving linear systems, inverse mapping and interpolation, aliasing and prefiltering, normalised cross-correlation, binarisation, fill-ratio decisions and the evaluation of a grading system. [[TEAM: Sama adds 3–5 sentences in her own words]]");
P("**Shared learning outcomes.** Experimental method: the difference between tuning and evaluation data, the value of tests that can fail (mutation checks), and reporting negative results such as the failed corner-accuracy hypothesis and the silent Otsu failure under shadows.");

// ================================================================== 9 CONCLUSION
H1("9. Conclusion and Future Work");
P("We built and evaluated, entirely from basic array operations, an OMR system that grades a phone photograph of a 20-question sheet. On our 14 photographs it read all 280 answers correctly after rectification and template-based registration, and in 66 stress runs it either read correctly or refused with a message (Q1, Q3, Q5). The most instructive findings were that print geometry, not corner detection, limited the alignment (Q2) and that global thresholding failed silently under shadows (Q4). Future work should evaluate on an independent set of sheets, phones and printers, support configurable layouts and speed up the implementation.");

// ================================================================== REFERENCES
H1("References");
const refs = [
  "Afifi, M., Hussain, K. F. (2017; v9 2019). The achievement of higher flexibility in multiple choice-based tests using image classification techniques. arXiv:1711.00972.",
  "Andrew, A. M. (1979). Another efficient algorithm for convex hulls in two dimensions. ~~Information Processing Letters~~, 9(5), 216–219.",
  "Arias Fisteus, J., Pardo, A., Fernández García, N. (2013). Grading multiple choice exams with low-cost and portable computer-vision techniques. ~~Journal of Science Education and Technology~~, 22(4), 560–571. doi:10.1007/s10956-012-9414-8.",
  "Bradley, D., Roth, G. (2007). Adaptive thresholding using the integral image. ~~Journal of Graphics Tools~~, 12(2), 13–21.",
  "Canny, J. (1986). A computational approach to edge detection. ~~IEEE Transactions on Pattern Analysis and Machine Intelligence~~, 8(6), 679–698.",
  "Crow, F. C. (1984). Summed-area tables for texture mapping. ~~SIGGRAPH Computer Graphics~~, 18(3), 207–212.",
  "Deshmukh, U. OMRChecker. https://github.com/Udayraj123/OMRChecker (MIT license). Documentation read only.",
  "Duda, R. O., Hart, P. E. (1973). ~~Pattern Classification and Scene Analysis~~. Wiley.",
  "Gonzalez, R. C., Woods, R. E. (2018). ~~Digital Image Processing~~, 4th ed. Pearson.",
  "Gyamfi, E., Missah, Y. M. (2017). Pixel-based unsupervised classification approach for information detection on optical markup recognition sheet. ~~Advances in Science, Technology and Engineering Systems Journal~~, 2(4), 121–132. doi:10.25046/aj020417. (Abstract read.)",
  "Hafeez, Aslam, Aziz, Aldehim (2024). An enhanced fault tolerance algorithm for optical mark recognition using smartphone cameras. ~~IEEE Access~~, 12, 121305–121319. doi:10.1109/ACCESS.2024.3451972. (Abstract read.)",
  "Hartley, R. I. (1997). In defense of the eight-point algorithm. ~~IEEE Transactions on Pattern Analysis and Machine Intelligence~~, 19(6), 580–593.",
  "Hartley, R., Zisserman, A. (2004). ~~Multiple View Geometry in Computer Vision~~, 2nd ed. Cambridge University Press.",
  "Hernández-Mier et al. (2025). Unsupervised optical mark recognition on answer sheets for massive printed multiple-choice tests. ~~Journal of Imaging~~, 11(9), 308. doi:10.3390/jimaging11090308.",
  "Otsu, N. (1979). A threshold selection method from gray-level histograms. ~~IEEE Transactions on Systems, Man, and Cybernetics~~, 9(1), 62–66.",
  "Rosebrock, A. (2016). Bubble sheet multiple choice scanner and test grader using OMR, Python, and OpenCV. PyImageSearch, 3 October 2016. https://pyimagesearch.com/2016/10/03/bubble-sheet-multiple-choice-scanner-and-test-grader-using-omr-python-and-opencv/ (read only).",
  "Sanders, I. Open-MCR. https://github.com/iansan5653/open-mcr (GPL-3.0). Documentation read only.",
  "tsauvine (GitHub user). omr. https://github.com/tsauvine/omr (GPL-3.0). Documentation read only.",
  "Yüksel, Çankaya, Yalçınkaya, Ateş (2016). Mobil tabanlı optik form değerlendirme sistemi. ~~Pamukkale Üniversitesi Mühendislik Bilimleri Dergisi~~, 22(2), 94–99. (Abstract read.)",
  "Harris, C. R. et al. (2020). Array programming with NumPy. ~~Nature~~, 585, 357–362. (Software used: NumPy.)",
  "Hunter, J. D. (2007). Matplotlib: a 2D graphics environment. ~~Computing in Science & Engineering~~, 9(3), 90–95. (Software used for figures.)",
  "Pillow (PIL fork) documentation. https://python-pillow.org. (Software used for image file input/output and drawing.)",
];
refs.forEach((r, i) => body.push(new Paragraph({ alignment: AlignmentType.LEFT, spacing: { before: 0, after: 60, line: 252 }, indent: { left: 480, hanging: 480 }, children: runs("[" + (i + 1) + "]  " + r, { size: 22 }) })));

// ================================================================== APPENDIX
H1("Appendix A. Per-photograph results");
TAB([["Photograph", "Size", "Answers correct", "Score (true)", "Mean misalignment (px)", "Time (s)"],
     ["sheetA_dim_light", "960×1280", "20/20", "20 (20)", "0.53", "4.2"], ["sheetA_flat", "3024×4032", "20/20", "20 (20)", "0.67", "5.9"], ["sheetA_right_tilt", "3024×4032", "20/20", "20 (20)", "0.64", "6.0"],
     ["sheetB_flat", "3024×4032", "20/20", "16 (16)", "0.53", "4.8"], ["sheetB_left_tilt", "960×1280", "20/20", "16 (16)", "0.64", "3.8"], ["sheetB_shadow", "960×1280", "20/20", "16 (16)", "0.45", "4.6"],
     ["sheetC_flat", "960×1280", "20/20", "15 (15)", "0.62", "4.4"], ["sheetC_top_tilt", "990×1280", "20/20", "15 (15)", "0.68", "4.4"],
     ["sheetD_flat", "960×1280", "20/20", "17 (17)", "0.47", "4.2"], ["sheetD_right_tilt", "960×1280", "20/20", "17 (17)", "0.56", "4.5"],
     ["sheetE_flat", "960×1280", "20/20", "20 (20)", "0.55", "4.4"], ["sheetE_left_tilt", "960×1280", "20/20", "20 (20)", "0.59", "4.4"],
     ["sheetF_flat", "960×1280", "20/20", "7 (7)", "0.42", "3.8"], ["sheetF_tilt_shadow", "960×1280", "20/20", "7 (7)", "0.60", "4.3"]],
    "Per-photograph results of the final configuration. Times were measured while other jobs were running on the same machine.", [3.4, 2.2, 2.2, 2, 2.6, 1.4]);
FIG("stage8_fig5_graded_overlay.png", "Graded result drawn on a rectified page (Stage 8 version; labels in Turkish).", 9, 10);
H1("Appendix B. Reproducing this report");
P("All tables and figures can be regenerated with the commands of Section 5.1 ({{python -m src.experiments_stage9 report}} and the earlier stage scripts). The Word file is built by {{node report/build_report_docx.js}}.");

// ================================================================== DOCUMENT
const doc = new Document({
  creator: "", title: "Automated OMR System – CENG471 term project report",
  styles: {
    default: { document: { run: { font: FONT, size: BODY } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 28, bold: true }, paragraph: { spacing: { before: 280, after: 120 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 24, bold: true }, paragraph: { spacing: { before: 200, after: 80 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [{ reference: "bul", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] }] },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1440, right: 1440, bottom: 1300, left: 1440 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 20 })] })] }) },
    children: body,
  }],
});
Packer.toBuffer(doc).then((b) => { fs.writeFileSync(path.join(ROOT, "report", "OMR_Report.docx"), b); console.log("written, figures:", figNo, "tables:", tabNo); });
