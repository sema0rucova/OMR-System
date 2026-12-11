# ID8 – Automated OMR System (CENG471 term project)

Reads a **photo** of a printed 20-question multiple-choice answer sheet (5 options, A–E), finds the paper, flattens it,
detects which bubbles are filled and prints the score.
Everything between "pixels in" and "score out" is implemented by hand with **NumPy** — no OpenCV, scikit-image or
`scipy.ndimage` in `src/` (Pillow is used only to read/write image files and to draw the printable sheet; SciPy is used only
inside `tests/` as an independent reference).

```
photo ──► gray ──► blur ► Sobel ► NMS ► Otsu ► closing ──► components ► hull ► best quad ► line fit ──► 4 corners
                                                                                                           │
score ◄── grade ◄── decide ◄── fill ratio ◄── binarize ◄── fine registration ◄── warp (H⁻¹, bilinear) ◄──┘
```

## Quick start
```bash
pip install -r requirements.txt            # numpy, Pillow (+ matplotlib for experiments, scipy for tests)
python -m src.main data/photos/sheetD_right_tilt.jpg
python -m src.main data/photos/*.jpg --out outputs/demo      # also saves flattened sheet, binary image, marked result, corners
python -m src.main photo.jpg --key BADCEABDCEEBCADBACDE --json
```
Window interface (tkinter, ships with Python; no extra package): `python -m src.gui` (Windows: `py -m src.gui`), optionally `python -m src.gui photo.jpg`; `--kis` starts in winter mode.
Press Esc or the red cancel button to stop a reading; you can pick another photo or change theme while it runs. Two light themes, switched with the "Tema" button or the T key: Renkli (animated pastel background) and Kış (falling snow). Reading progress is shown as a five-step indicator.
Pick a photo (or an example from the list) → the photo with the detected corners, the rectified sheet with marked answers (green correct, red wrong, orange multiple), the score and a per-question table appear side by side; results can be saved to `outputs/gui/`. Logic lives in `src/gui_core.py` (tested), the window in `src/gui.py`, colours in `src/gui_theme.py`.
Example output (sheet with 3 intentional double marks):
```
Correct: 17  Wrong: 0  Blank: 0  Invalid (multiple marks): 3        # (printed in Turkish by the program)
Score: 17 / 20  (85%)
```
Options: `--key` (20 letters, default `config.ANSWER_KEY`), `--corners x1,y1,...,x4,y4` (skip automatic paper detection),
`--no-refine` (skip fine registration), `--method otsu|adaptive|fixed`, `--out DIR`, `--json`.
Demo inputs: `data/demo/` holds degraded copies of project photos (strong shadow, 90° rotation, heavy blur, no paper), made by
`python -m src.make_demo_images`; e.g. `python -m src.main data/demo/blur6_sheetB.jpg` is rejected with a clear message.
Exit code 2 and a clear message (not a traceback) if the paper is not found, the sheet does not match the template or the file is unreadable.

Print the sheet from `data/answer_sheet.pdf` (A4, 100 % scale, 15 mm margins), mark it with a dark pen/pencil, photograph it.
The answer key lives in `src/config.py`.

## Repository layout
| Path | What it does | Task |
|---|---|---|
| `src/preprocess.py` | grayscale, 2-D convolution, Gaussian blur, padding, shrink | #6–#9 |
| `src/edges.py` | Sobel, magnitude/direction, Otsu threshold, non-maximum suppression, `edge_map` | #10–#12 |
| `src/morphology.py` | structuring elements, dilation, erosion, opening, closing | #13 |
| `src/contours.py` | connected components, convex hull (Andrew), best quadrilateral, line fitting | #14–#15 |
| `src/paper.py` | `find_paper_corners` / `detect_paper` (TL, TR, BR, BL), `PaperNotFound` | #15–#17 |
| `src/homography.py` | target rectangle, DLT 8×8 system with Hartley normalization, own Gauss solver | #18–#20 |
| `src/warp.py` | inverse mapping, bilinear interpolation, anti-alias prefilter, `warp_perspective` | #21–#22 |
| `src/alignment.py` | save flattened sheet, per-bubble template matching, alignment report | #23 |
| `src/register.py` | fine registration: corrects print scale/offset from the template rings | (extra) |
| `src/binarize.py` | fixed / Otsu / local-mean (integral image) thresholding | #24 |
| `src/bubbles.py` | bubble ROI, fill ratio, decision rule (blank / single / multiple) | #25–#27 |
| `src/grade.py` | answers → score, report, ground-truth comparison | #28 |
| `src/main.py` | end-to-end command line | #29 |
| `src/make_template.py`, `src/config.py` | answer-sheet template, geometry and all tunable parameters | – |
| `src/experiment_overflow.py` | synthetic overflow test (growing blob, shifted mark, pen line) → `outputs/overflow_results.md/.csv/_fig.png`; known limit: with the adaptive threshold a very large blob (≈6.6 mm overflow) reads blank | extra |
| `src/experiments_stage*.py`, `src/figures_stage2.py` | experiments → `outputs/*.csv`, `outputs/*.png`, `outputs/stage*_results.md` | #30–#31 |
| `tests/` | 191 tests (`python -m tests.run_all`, ~2 min; no pytest needed) | – |
| `data/` | `photos/` (14 test photos), `ground_truth.csv`, template, printable PDF | – |
| `report/` | per-stage technical notes (drafts of the report sections) | – |
| `INTERFACE.md` | data formats and function signatures between modules | – |

Conventions: gray image = `float64 (H,W)` in 0–255; binary = `uint8` 0/1 (1 = dark); corners = `(4,2)` array of `(x=col, y=row)` in order TL, TR, BR, BL.
Code comments and docstrings are in Turkish (team language); this README and the report are in English.

## Results (14 test photos, 280 questions)
| Check | Result |
|---|---|
| Answers read correctly (end to end) | 280 / 280 (100 %), 14 / 14 exact scores |
| Mean template misalignment after fine registration | 0.57 px (14 / 14 sheets aligned) |
| Run time per photo (12 MP phone photo / 1 MP) | ≈ 4–6 s / ≈ 3–4 s on 2 vCPU (1 core used), incl. Python start-up |
| Noise σ = 50, 5 % salt-and-pepper, brightness × 0.12, contrast × 0.4 | still 100 % |
| Gradient shadow (80 % darker on one side) | 100 % with the default local threshold (Otsu fails: 50 %) |
| Blur σ ≥ 4 px, resolution ≤ 320 px, top edge cropped out, no paper (and a covered corner in 2 of 3 photos) | clear error message, never a silent wrong score (66 stress runs: 46 correct, 20 errors, 0 silent misreads) |

**Caveat:** parameters and design choices were made on the same 14 photos (no independent test set), so accuracy on new sheets may be lower.
Details, tables and figures: `outputs/stage*_results.md`, `report/stage*_notes.md`.

## Reproducing the experiments
```bash
python -m tests.run_all                     # all tests (~2 min)
python -m src.experiments_stage2            # edge/morphology experiments (~40 s) + python -m src.figures_stage2
python -m src.experiments_stage4            # homography; stage5/6/7: warp, interpolation, alignment (flats saved to outputs/flat/)
python -m src.experiments_stage8            # binarization / fill / decision (needs outputs/flat/ from stage7)
python -m src.experiment_overflow           # overflow test: how far can a mark spill/shift before the reading breaks (~1.5 min; outputs/overflow_*)
python -m src.experiments_stage3            # paper corners + fine registration comparison (~75 s)
python -m src.experiments_stage9 e2e|params|stress|geometry|report   # end-to-end, sensitivity, stress tests, report tables
```
Tested with Python 3.13, NumPy 2.5, Pillow 12.3, Matplotlib 3.11, SciPy 1.18 on Linux (2 vCPU, 7 GB RAM).

## External components and attribution
- NumPy (arrays), Pillow (file I/O, drawing the printable sheet), Matplotlib (figures), SciPy (tests only).
- No third-party OMR code or pretrained model was used. Related open-source projects (OMRChecker, PyImageSearch tutorial) were read for orientation only; see the report's related-work section.
- Algorithms follow standard references (Gonzalez & Woods; Hartley & Zisserman; Otsu 1979; Andrew 1979); full list in the report.
