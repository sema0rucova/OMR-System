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

### Roujina — `src/preprocess.py`, `src/edges.py`, `src/contour.py`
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
find_contours(binary) -> list[np.ndarray]
find_paper_corners(binary) -> corners       # (4,2), TL,TR,BR,BL   <-- DEVİR NOKTASI
```

### Sama — `src/homography.py`, `src/warp.py`, `src/grade.py`
```python
target_corners(w=None, h=None) -> (4,2)     # TL,TR,BR,BL = (0,0),(W-1,0),(W-1,H-1),(0,H-1); varsayılan config.WARP_W x WARP_H
compute_homography(src_pts, dst_pts, normalize=True) -> H   # (3,3), dst ~ H src; 8x8 sistem elle çözülür (Gauss, kısmi pivot)
apply_homography(H, pts) -> (N,2) ; invert_homography(H) -> H^-1 ; reprojection_error(H, src, dst)
# Warp için (#21): her çıktı pikseli için kaynak yer = apply_homography(compute_homography(target_corners(), corners), (x,y))
warp_perspective(gray, corners, out_w, out_h) -> flat   # config.WARP_W x WARP_H
binarize(flat) -> binary
read_answers(binary) -> list[str | None]    # 'A'..'E', None = boş, 'AB' = çift işaret
grade(answers, key) -> dict                 # correct, wrong, blank, invalid, score
```

## Ortak
```python
main.py:  python -m src.main data/photos/ornek.jpg  ->  puan + soru bazlı rapor
```

## Çok önemli
- Roujina bitene kadar Sama `data/template_filled.png` üzerinden ve **elle verilen köşelerle** çalışabilir.
- Bubble koordinatları yalnızca `config.bubble_center(q, o)` ile alınır. Elle sayı yazmayın.
- `data/answer_sheet.pdf` basılacak boş kağıt. Cevap anahtarı `config.ANSWER_KEY`.
