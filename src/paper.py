"""Fotoğraftan kâğıdın dört köşesini bulur.

Tüm zincir (hepsi bu depodaki elle yazılmış kodla):
    gri fotoğraf -> (gerekirse küçült) -> Gaussian blur -> Sobel -> NMS -> Otsu -> closing   [preprocess, edges, morphology]
    -> bağlantılı bileşenler -> en büyük parçalar -> dışbükey zarf -> en büyük dörtgen         [contours.py]
    -> dört kenara doğru uydur, komşu doğruları kesiştir (köşeleri inceltmek için)             [contours.py]
    -> TL, TR, BR, BL sırası, sonra orijinal çözünürlüğe geri ölçekle

Kâğıt bulunamazsa `PaperNotFound` hatası veriyoruz; sessizce yanlış köşe döndürmüyoruz.
Köşeler (4,2) float64, (x=sütun, y=satır), sıra TL, TR, BR, BL.
"""
import math

import numpy as np

from . import config as C
from . import contours as K
from . import edges as E
from . import morphology as M
from . import preprocess as P

WORK_SIDE = 640                 # köşe bulma bu boyutta çalışıyor (en uzun kenar), sonuç sonra orijinal çözünürlüğe ölçekleniyor


class PaperNotFound(Exception):
    """Fotoğrafta kâğıdı (dörtgeni) güvenilir şekilde bulamadık."""


def edge_image(small):
    """Kenar deneylerinde seçtiğimiz varsayılan zincir: blur -> Sobel -> NMS -> Otsu -> closing. İkili kenar haritası döndürür."""
    b, _, _ = E.edge_map(small, sigma=C.EDGE_SIGMA, t=C.EDGE_THRESHOLD, relative=C.EDGE_THRESHOLD is not None,
                         nms=C.EDGE_NMS)
    if C.EDGE_CLOSING:
        b = M.closing(b, M.structuring_element(*C.EDGE_CLOSING))
    return b


def _quad_checks(quad, shape, min_area_frac=0.10, max_area_frac=0.995, min_ratio=1.0, max_ratio=2.6):
    """Bu dörtgen kâğıt olabilir mi? (alan oranı, dışbükeylik, kenar uzunluğu oranı). Döndürür: (ok, neden)."""
    h, w = shape
    area = abs(K.polygon_area(quad))
    frac = area / float(h * w)
    if frac < min_area_frac:
        return False, f"quadrilateral too small ({100 * frac:.1f}% of the image; at least {100 * min_area_frac:.0f}% needed)"
    if frac > max_area_frac:
        return False, f"quadrilateral covers the whole image ({100 * frac:.1f}%); the paper may be merged with the outer frame"
    from .homography import is_convex_quad
    if not is_convex_quad(quad):
        return False, "quadrilateral is not convex"
    sides = np.sqrt(((np.roll(quad, -1, axis=0) - quad) ** 2).sum(axis=1))
    long_, short_ = max(sides.max(), 1e-9), max(sides.min(), 1e-9)
    if long_ / short_ > 6.0:
        return False, "one side of the quadrilateral is much shorter than the others"
    return True, ""


def refine_corners(quad, points, band_frac=0.02, t_lo=0.10, t_hi=0.90, tol=1.5, min_points=12):
    """Köşeleri inceltir: dörtgenin her kenarı için yakınındaki kenar piksellerine doğru uydurup komşu doğruları kesiştirir.

    Neden böyle yapıyoruz? Zarfın en dış noktaları gürültü ya da yuvarlak köşe yüzünden dışarı kayabiliyor.
    Kenarın ortasındaki yüzlerce piksele uydurduğumuz doğru çok daha kararlı; köşe de iki doğrunun kesişimi oluyor.
    quad: TL..BL sırasında (4,2); points: bileşenin tüm (x,y) pikselleri.
    Döndürür: (corners (4,2), ayrıntı sözlüğü). Yeterli noktası olmayan kenar için dörtgenin kendi kenarını kullanıyoruz.
    """
    diag = float(np.hypot(*(quad.max(axis=0) - quad.min(axis=0))))
    band = band_frac * diag
    lines, used = [], []
    for i in range(4):
        a, b = quad[i], quad[(i + 1) % 4]
        d, t = K.point_segment_distance(points, a, b)
        sel = (d <= band) & (t >= t_lo) & (t <= t_hi)
        if sel.sum() >= min_points:
            lines.append(K.fit_line_robust(points[sel], tol=tol))
            used.append(int(sel.sum()))
        else:
            ab = b - a
            n = np.array([-ab[1], ab[0]]) / np.hypot(*ab)
            lines.append((n, float(n @ a)))
            used.append(0)
    out = np.array([K.intersect_lines(lines[i - 1], lines[i]) for i in range(4)])   # köşe i, (i-1). kenarla i. kenarın kesişimi
    return out, dict(points_per_side=used)


def detect_paper(gray, work_side=WORK_SIDE, refine=True, n_candidates=3):
    """Kâğıdı bulur ve ara sonuçları da (çizim için) döndürür.

    Sözlükte şunlar var: corners (orijinal çözünürlükte, TL,TR,BR,BL), corners_crude (zarf dörtgeni),
    scale (küçültme faktörü), small, edges, labels, component (seçilen etiket), hull, info.
    """
    gray = np.asarray(gray, dtype=np.float64)
    if gray.ndim != 2:
        raise ValueError("expected a grayscale (H,W) image")
    k = max(1, math.ceil(max(gray.shape) / work_side))
    small = P.shrink(gray, work_side)
    edges = edge_image(small)
    labels, n = K.label_components(edges, 8)
    if n == 0:
        raise PaperNotFound("Paper not found: the image has no edges and is almost flat (it may be blank, too dark or too bright).")
    cand = K.largest_components(labels, n, count=n_candidates)
    best, reasons = None, []
    for lab in cand:
        pts = K.component_points(labels, lab)
        if len(pts) < 50:
            reasons.append(f"component {lab}: too small ({len(pts)} pixels)")
            continue
        hull = K.convex_hull(pts)
        if len(hull) < 4:
            reasons.append(f"component {lab}: hull has fewer than 4 corners")
            continue
        quad = K.order_corners(K.best_quadrilateral(hull))
        ok, why = _quad_checks(quad, small.shape)
        if not ok:
            reasons.append(f"component {lab}: {why}")
            continue
        area = abs(K.polygon_area(quad))
        if best is None or area > best["area"]:
            best = dict(label=lab, pts=pts, hull=hull, quad=quad, area=area)
    if best is None:
        raise PaperNotFound("Paper not found. " + "; ".join(reasons))
    quad = best["quad"]
    info = dict(n_components=int(n), candidates=[int(c) for c in cand], hull_vertices=int(len(best["hull"])))
    corners_small = quad
    if refine:
        try:
            ref, det = refine_corners(quad, best["pts"])
            ref = K.order_corners(ref)
            ok, why = _quad_checks(ref, small.shape, min_area_frac=0.05, max_area_frac=2.0)
            drift = float(np.max(np.hypot(*(ref - quad).T)))
            diag = float(np.hypot(*small.shape))
            if ok and drift < 0.05 * diag:
                corners_small = ref
                info.update(det, refined=True, drift_px=drift)
            else:
                info.update(refined=False, refine_rejected=why or f"offset of {drift:.1f}px is too large")
        except ValueError as e:
            info.update(refined=False, refine_rejected=str(e))
    # küçültülmüş piksel koordinatını orijinale çeviriyoruz; blok ortalaması merkezi (k-1)/2 kaydırıyor
    scale = lambda c: c * k + (k - 1) / 2.0
    return dict(corners=scale(corners_small), corners_crude=scale(quad), scale=k, small=small, edges=edges,
                labels=labels, component=best["label"], hull=best["hull"], quad_small=quad,
                corners_small=corners_small, info=info)


def find_paper_corners(gray, **kw):
    """Fotoğraftaki kâğıdın 4 köşesi: (4,2) float64, (x,y), sıra TL, TR, BR, BL. `warp_perspective` bunu olduğu gibi kullanıyor.

    Bulamazsa PaperNotFound atar.
    """
    return detect_paper(gray, **kw)["corners"]
