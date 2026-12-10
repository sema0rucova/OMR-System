# Modüller arası arayüz (ID8 · OMR)

İki kişi paralel çalışsın diye bu sözleşme **sabit**. Değiştirmek gerekirse ikiniz birlikte karar verin ve bu dosyayı güncelleyin.

## Veri formatları

| Ne | Format |
|---|---|
| Gri görüntü | `np.ndarray`, shape `(H, W)`, dtype `float64`, değerler 0–255 |
| Binary görüntü | `np.ndarray`, shape `(H, W)`, dtype `uint8`, değerler 0 veya 1 (1 = işaretli/siyah) |
| Köşeler | `np.ndarray`, shape `(4, 2)`, her satır `(x, y)`, sıra: **TL, TR, BR, BL** (sol-üstten saat yönünde) |
| Koordinat | `x` = sütun, `y` = satır (matris indekslerinde `img[y, x]`) |

## Fonksiyon imzaları

### Roujina — `src/preprocess.py`, `src/edges.py`
```python
load_gray(path) -> gray                     # RGB -> grayscale, elle
convolve2d(img, kernel, padding="replicate") -> img
gaussian_kernel(size, sigma) -> kernel
gaussian_blur(img, sigma, size=None, padding="replicate", separable=True) -> img
sobel(img) -> (gx, gy, magnitude, direction)
threshold_edges(magnitude, t=None, relative=False) -> binary   # t=None: Otsu
edge_map(img, sigma, t=None, relative=False, nms=False) -> (binary, magnitude, threshold)
non_max_suppression(magnitude, direction) -> magnitude (ince kenar)
structuring_element(shape='square'|'cross'|'disk', size=3)
dilate(binary, se) / erode(binary, se) / closing(...) / opening(...)
```

### Sama — `src/homography.py`, `src/warp.py`, `src/grade.py`
```python
target_corners(w=None, h=None) -> (4,2)     # TL,TR,BR,BL = (0,0),(W-1,0),(W-1,H-1),(0,H-1); varsayılan config.WARP_W x WARP_H
compute_homography(src_pts, dst_pts, normalize=True) -> H   # (3,3), dst ~ H src; 8x8 sistem elle çözülür (Gauss, kısmi pivot)
apply_homography(H, pts) -> (N,2) ; invert_homography(H) -> H^-1 ; reprojection_error(H, src, dst)
a4_paper_corners_in_sheet() -> (4,2)        # KÂĞIT (A4) köşelerinin 850x1100 şablon koordinatındaki yeri (negatif değerler normal)
# ÖNEMLİ: fotoğrafta bulunan KÂĞIT köşeleri target_corners()'a DEĞİL, a4_paper_corners_in_sheet()'e gönderilir:
#   H = compute_homography(paper_corners_in_photo, a4_paper_corners_in_sheet())
# çünkü şablon A4'e kenar boşluğuyla basılır (kâğıt şablondan büyüktür). Çıktı yine 850x1100 şablon bölgesidir.
inverse_map(H, out_w, out_h) -> (map_x, map_y)   # #21: her çıktı pikseli için kaynak (x,y); H: foto->şablon yönü; geçersiz = NaN
inverse_map_from_corners(corners, out_w, out_h, target) -> (map_x, map_y, H) ; in_bounds(map_x, map_y, src_w, src_h) ; local_scale(map_x, map_y)
bilinear_sample(img, map_x, map_y, fill) -> görüntü ; nearest_sample(...) ; block_downscale(img, k)
warp_perspective(gray, corners, out_w=None, out_h=None, target=None, interpolation="bilinear", prefilter="auto", supersample=1, fill=255.0, return_mask=False) -> flat
# corners: fotoğraftaki KÂĞIT köşeleri (TL,TR,BR,BL). Varsayılan target = a4_paper_corners_in_sheet(); çıktı 850x1100 float64 0-255.
# prefilter="auto": büyük fotoğrafta blok ortalama (örtüşmeyi önler); köşeler otomatik dönüştürülür.
save_gray(img, path) ; load_gray_png(path) -> float 0-255            # src/alignment.py
check_alignment(flat, reference, search=14) -> (report, offsets, ncc, edge)   # offsets (100,2) = gerçek - şablon konumu (px); reference = template_blank
# report['aligned'] False ise uyar: baloncuk kayması doluluk ölçümünü bozar (Aşama 4: köşe hatası ≈ 1–1.5x baloncuk kayması)
# src/binarize.py (#24)
binarize(flat, method="otsu"|"fixed"|"adaptive", t=None, mask=None, size=61, c=0.15) -> binary   # uint8 0/1, 1 = koyu
otsu_threshold(img, mask=None) -> t ; threshold_fixed(img, t) ; adaptive_threshold(img, size, c) ; local_mean(img, size)
# src/bubbles.py (#25-#27)
bubble_roi(q, o, frac=None) -> (cx, cy, r)      # ölçüm diski; r = FILL_DISC_FRAC * BUBBLE_R
fill_ratio(binary, cx, cy, r) -> float 0..1 ; fill_matrix(binary, frac=None) -> (20, 5)
decide(oranlar, t_fill=None, rel=None) -> (cevap, durum)    # ('B','ok') | ('','blank') | ('CD','multiple')
decide_all(matrix, t_fill=None, rel=None) -> (answers[20], statuses[20]) ; answer_area_mask() -> bool (H,W)
# src/grade.py (#28)
read_sheet(flat, method="otsu", frac=None, t_fill=None, rel=None) -> (answers, statuses, matrix, binary)   # answers: '' boş, 'B' tek, 'CD' çoklu
grade(answers, statuses, key=None) -> dict      # per_question, correct, wrong, blank, invalid (çoklu işaret), score, max_score, percent
grade_sheet(flat, key=None, **kw) -> (result, answers, statuses, matrix, binary) ; format_report(result, answers)
load_ground_truth(path) -> {foto: [20 str]} ; compare_with_ground_truth(answers, truth) -> (ok[20], doğruluk)
```

### Köşe bulma ve ana akış (#14–#17, #29) — `src/contours.py`, `src/paper.py`, `src/register.py`, `src/main.py`
```python
# contours.py
label_components(binary, connectivity=8) -> (labels, n) ; largest_components(labels, n, count=3) ; convex_hull(points) -> (M,2)
polygon_area(poly) ; best_quadrilateral(hull) -> (4,2) ; order_corners(quad) -> TL,TR,BR,BL ; fit_line_robust(points, tol) ; intersect_lines(l1, l2)
# paper.py
detect_paper(gray, work_side=640, refine=True) -> dict(corners, corners_crude, scale, ... )   # corners orijinal çözünürlükte (4,2); PaperNotFound atar
find_paper_corners(gray) -> corners
# register.py  (ince kayıt: baskı geometrisini telafi eder)
refine_registration(gray, corners, reference, iters=1) -> (flat, info)
# main.py
process_gray(gray, key=None, corners=None, refine=True, method=None) -> dict(corners, rotation, flat, answers, statuses, matrix, grade, alignment, uncertain, warnings, seconds)
process_file(path, ...) ; SheetMismatch (şablon eşleşmedi) ; PaperNotFound (kâğıt bulunamadı)
# CLI: python -m src.main foto.jpg [foto2 ...] [--key ABCD...] [--out klasör] [--corners x,y,...] [--no-refine] [--method otsu|adaptive|fixed] [--json]
#      hata durumunda çıkış kodu 2 ve stderr'de anlaşılır mesaj
# config.BINARIZE_METHOD = "adaptive" (varsayılan; Otsu gölgede sessizce yanlış okur)
```

## Çok önemli
- Roujina bitene kadar Sama `data/template_filled.png` üzerinden ve **elle verilen köşelerle** çalışabilir.
- Bubble koordinatları yalnızca `config.bubble_center(q, o)` ile alınır. Elle sayı yazmayın.
- `data/answer_sheet.pdf` basılacak boş kağıt. Cevap anahtarı `config.ANSWER_KEY`.
