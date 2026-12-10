# Stage 9 · End-to-end evaluation, parameter sensitivity, hard cases (tasks #29–#31)

Draft for the *Experiments* and *Discussion* sections. Code: `src/main.py`, `src/experiments_stage9.py`. Tables/figures: `outputs/stage9_results.md`, `outputs/stage9_fig1_stress.png`, `outputs/stage9_fig2_threshold.png`. CSVs: `outputs/stage9_*.csv`.

## 1. End to end (`python -m src.main`)
14 photos, 280 questions: **280/280 read correctly**, 14/14 exact scores, mean template misalignment 0.5–0.7 px, 14/14 sheets "aligned". Lowest fill ratio of any marked bubble 0.61; highest ratio of any unmarked bubble 0.00 → large margin around `FILL_THRESHOLD = 0.40`.
Time per photo: ≈ 3 s (1 MP) – 4.5 s (12 MP) including start-up.
Ground truth is the team's test plan (which bubbles were filled on the printed sheets), not an algorithm output; still to be re-checked by hand by the team.

## 2. Parameter sensitivity
- Gaussian σ = 1…4, closing none/square/disk, edge threshold 10 % of max: paper found 14/14 and answers 100 % in every case. Corner shift vs default ≤ 1.04 px (σ=4), NMS off ≤ 3.6 px.
- Fill threshold sweep (after fine registration): 0 errors for t ∈ [0.05, 0.60] and rel ∈ {0.5, 0.7, 0.9}; errors appear from t = 0.70 (half-filled marks have ratio ≈ 0.61–0.63). Default 0.40 sits inside the plateau.
- Binarisation: Otsu (answer area) and adaptive local mean both 280/280; fixed 128 → 15 errors, fixed 100 → 121 errors (illumination dependent), fixed 160 happened to work.

## 3. Hard cases
66 stress runs (3 photos × 22 degradations): 46 correct, 20 clear error messages (`PaperNotFound` / `SheetMismatch`), **0 silent misreads**.
- Correct: noise σ ≤ 50, salt-and-pepper 5 %, blur σ = 2, darkness ×0.12, contrast ×0.4, gradient shadow 50/80 %, resolution 480 px, rotation by 90°/180°.
- Rejected with an error: blur σ ≥ 4, resolution ≤ 320 px, top 25 % of paper cropped, no paper, covered corner (2 of 3).
- Synthetic geometry sweep (known corners): keystone ratios 1.0–0.4, in-plane rotations 0–180°, paper filling 95/60/40 % of frame all 100 %; at 30 % the paper is rejected (minimum area 10 % of the frame at the 640 px working scale).
- **Finding that changed a default:** with the original global Otsu threshold a gradient shadow made 4 of 6 shadow cases silently wrong (accuracy 0.5). Adaptive local-mean thresholding (window 61, c = 0.15) fixed all of them, so it became the default (`config.BINARIZE_METHOD`). Caveat: this decision was made after seeing the stress set. Stage 8 results (Otsu default) are kept in `outputs/stage9_*_otsu.csv`.
- A failed first geometry sweep at rotations ≥ 20° was a bug in the *test* (the synthetic paper left the frame), not in the pipeline.

## 4. Limitations
Tuning and evaluation on the same 14 photos (6 distinct sheets); stress degradations are synthetic; the shadow model is a linear gradient; a true photo of a covered or torn corner behaves like the "covered corner" cases (error, not repair).
