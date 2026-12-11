"""Aşama 3 · Kontur ve geometri araçları (görevler #14, #15).

Kenar haritasından (Aşama 2) "kâğıdın dış çizgisi"ne giden yol:
    1) bağlantılı bileşenler  -> birbirine değen kenar pikselleri tek parça sayılır
    2) en büyük parça         -> kâğıdın dış çerçevesi (içindeki yazılar/baloncuklar ayrı küçük parçalardır)
    3) dışbükey zarf (hull)   -> parçayı saran en küçük dışbükey çokgen
    4) en büyük dörtgen       -> zarfın köşelerinden alan olarak en büyük 4'lü

Hepsi NumPy ve düz Python ile yazıldı: cv2.findContours, cv2.convexHull, cv2.approxPolyDP, scipy.ndimage.label KULLANILMADI
(bunlar yalnızca testlerde bağımsız doğrulama için kullanılır).

Koordinat sözleşmesi: nokta = (x=sütun, y=satır).
"""
import numpy as np

_N8 = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
_N4 = [(-1, 0), (0, -1), (0, 1), (1, 0)]


# --------------------------------------------------------------------------
# #14  Bağlantılı bileşenler
# --------------------------------------------------------------------------
def label_components(binary, connectivity=8):
    """İkili görüntüde (1 = ön plan) bağlantılı bileşenleri etiketler.

    Yalnızca ön plan piksellerini gezen genişlik öncelikli arama (BFS). Her ön plan pikselinden bir kez geçilir:
    O(ön plan piksel sayısı). Kenar haritasında ön plan çok azdır (genelde %1–3), bu yüzden hızlıdır.

    connectivity = 8: çapraz komşular da "değiyor" sayılır (ince, 1 piksel kalınlığında çizgiler için gerekli;
    4'lü komşulukta çapraz giden bir kenar parçalara bölünür).

    Döndürür: (labels, n) — labels: int32 (H,W), 0 = arka plan, 1..n = bileşenler.
    """
    b = np.asarray(binary) != 0
    h, w = b.shape
    labels = np.zeros((h, w), dtype=np.int32)
    nbrs = _N8 if connectivity == 8 else _N4
    ys, xs = np.nonzero(b)
    n = 0
    for y0, x0 in zip(ys.tolist(), xs.tolist()):
        if labels[y0, x0]:
            continue
        n += 1
        labels[y0, x0] = n
        stack = [(y0, x0)]
        while stack:
            y, x = stack.pop()
            for dy, dx in nbrs:
                yy, xx = y + dy, x + dx
                if 0 <= yy < h and 0 <= xx < w and b[yy, xx] and not labels[yy, xx]:
                    labels[yy, xx] = n
                    stack.append((yy, xx))
    return labels, n


def component_sizes(labels, n):
    """Her bileşenin piksel sayısı: dizi uzunluğu n+1, [0] = arka plan."""
    return np.bincount(labels.ravel(), minlength=n + 1)


def component_points(labels, k):
    """k. bileşenin piksellerinin (x, y) koordinatları, (N,2) float64."""
    ys, xs = np.nonzero(labels == k)
    return np.column_stack([xs, ys]).astype(np.float64)


def largest_components(labels, n, count=3):
    """En büyük `count` bileşenin etiketleri (büyükten küçüğe)."""
    if n == 0:
        return []
    sizes = component_sizes(labels, n)[1:]
    order = np.argsort(-sizes, kind="stable")[:count]
    return [int(i) + 1 for i in order]


# --------------------------------------------------------------------------
# Dışbükey zarf (Andrew'un monoton zincir algoritması)
# --------------------------------------------------------------------------
def _cross(o, a, b):
    """(a-o) x (b-o): >0 ise o->a->b sola (matematik ekseninde saat yönünün tersine) döner."""
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def convex_hull(points):
    """Noktaların dışbükey zarfı: köşeler, (M,2), saat yönünün tersine (y yukarı eksende).

    Andrew'un monoton zinciri: noktaları (x, y) sırala; alt ve üst zinciri kur, her yeni noktada
    "sağa dönen" (cross <= 0) son noktayı at. Doğrusal (üç nokta aynı doğru üstünde) noktalar atılır.
    O(N log N). Görüntü ekseninde (y aşağı) aynı sıra ekranda saat yönü görünür.
    """
    pts = sorted(set(map(tuple, np.asarray(points, dtype=np.float64).tolist())))
    if len(pts) <= 2:
        return np.array(pts, dtype=np.float64).reshape(-1, 2)
    lower = []
    for p in pts:
        while len(lower) >= 2 and _cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and _cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return np.array(lower[:-1] + upper[:-1], dtype=np.float64)


def polygon_area(poly):
    """Ayakkabı bağı (shoelace) formülüyle işaretli alan: köşeler saat yönünün tersineyse (y yukarı) pozitif."""
    p = np.asarray(poly, dtype=np.float64)
    x, y = p[:, 0], p[:, 1]
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


# --------------------------------------------------------------------------
# #15  Zarfın içinden en büyük dörtgen
# --------------------------------------------------------------------------
def best_quadrilateral(hull):
    """Dışbükey zarfın köşelerinden alanı en büyük 4 köşeyi seçer. Döndürür: (4,2), zarf sırasıyla.

    Neden "en büyük alan"? Kâğıt dörtgendir; zarfın fazladan köşeleri (yuvarlak köşe, gürültü, gölge çıkıntısı)
    kâğıdın 4 gerçek köşesinden çok daha az alan katar. Alanı en büyük 4'lü gerçek köşeleri seçer.

    Yöntem: köşegen (i, k) sabitlenir; dışbükey çokgende köşegenin iki yanındaki en uzak köşeler (j, l)
    bağımsız seçilebilir, çünkü dörtgenin alanı = iki üçgenin alanı toplamı. Her köşegen için iki
    vektörlü maksimum: toplam O(M^2) köşegen x O(M) = O(M^3) (M = zarf köşe sayısı, genelde < 200).
    """
    h = np.asarray(hull, dtype=np.float64)
    m = len(h)
    if m < 4:
        raise ValueError(f"a quadrilateral needs at least 4 hull corners, got {m}")
    if m == 4:
        return h.copy()
    best, best_idx = -1.0, None
    x, y = h[:, 0], h[:, 1]
    for i in range(m - 2):
        for k in range(i + 2, m):
            if i == 0 and k == m - 1:
                continue
            # i -> k köşegeninin iki yanı: j in (i, k), l in (k, i) (dönerek)
            # 2*alan(i,j,k) = |cross|, işareti taraf belirler (zarf saat yönünün tersine, ilk taraf pozitif)
            cj = (x[i + 1:k] - x[i]) * (y[k] - y[i]) - (y[i + 1:k] - y[i]) * (x[k] - x[i])
            idx_l = np.concatenate([np.arange(k + 1, m), np.arange(0, i)])
            if len(idx_l) == 0 or len(cj) == 0:
                continue
            cl = (x[idx_l] - x[i]) * (y[k] - y[i]) - (y[idx_l] - y[i]) * (x[k] - x[i])
            # j tarafı için cross işareti negatif (zarf CCW), l tarafı pozitif: ikisinde de büyüklüğü al
            jj = int(np.argmax(np.abs(cj)))
            ll = int(np.argmax(np.abs(cl)))
            area = 0.5 * (abs(cj[jj]) + abs(cl[ll]))
            if area > best:
                best, best_idx = area, (i, i + 1 + jj, k, int(idx_l[ll]))
    idx = sorted(best_idx)
    return h[idx]


def order_corners(quad):
    """Dörtgenin köşelerini TL, TR, BR, BL sırasına koyar (görüntü ekseni: x sağa, y aşağı).

    Önce ekranda saat yönüne çevir (işaretli alan, y aşağı eksende pozitif = saat yönü), sonra TL = x+y'si en küçük köşe
    olacak şekilde başlat. (Kâğıdın hangi ucunun "üst" olduğu köşe noktalarından anlaşılamaz; yan/ters tutulmuş
    kâğıt `paper.py` içindeki şablon karşılaştırmasıyla ayrıca denenir.)
    """
    q = np.asarray(quad, dtype=np.float64)
    if len(q) != 4:
        raise ValueError("4 corners needed")
    # Ekranda (y aşağı) saat yönü: shoelace değeri POZİTİF çıkar (y ekseni ters olduğu için)
    if polygon_area(q) < 0:
        q = q[::-1]
    start = int(np.argmin(q[:, 0] + q[:, 1]))
    q = np.roll(q, -start, axis=0)
    return q


# --------------------------------------------------------------------------
# Doğru uydurma (köşeleri inceltmek için)
# --------------------------------------------------------------------------
def fit_line(points):
    """Noktalara en küçük kareler (toplam dik uzaklık, TLS) doğrusu uydurur.

    Döndürür: (n, c) — doğru:  n · p = c,  n birim normal. Yön, kovaryans matrisinin
    büyük özvektörüdür; 2x2 için kapalı biçim: açı = 0.5 · atan2(2 sxy, sxx − syy).
    (np.polyfit y=ax+b düşey doğrularda patlar; TLS her yönde çalışır.)
    """
    p = np.asarray(points, dtype=np.float64)
    if len(p) < 2:
        raise ValueError("a line needs at least 2 points")
    mu = p.mean(axis=0)
    d = p - mu
    sxx, syy, sxy = (d[:, 0] ** 2).sum(), (d[:, 1] ** 2).sum(), (d[:, 0] * d[:, 1]).sum()
    th = 0.5 * np.arctan2(2 * sxy, sxx - syy)           # doğrunun yön açısı
    n = np.array([-np.sin(th), np.cos(th)])
    return n, float(n @ mu)


def fit_line_robust(points, tol=2.0, iters=4):
    """Aykırı noktalara dayanıklı doğru: uydur, `tol` pikselden uzak olanları at, yeniden uydur."""
    p = np.asarray(points, dtype=np.float64)
    n, c = fit_line(p)
    for _ in range(iters):
        keep = np.abs(p @ n - c) <= tol
        if keep.sum() < 2 or keep.all():
            break
        n, c = fit_line(p[keep])
    return n, c


def intersect_lines(l1, l2):
    """İki doğrunun (n·p = c biçiminde) kesişimi; paralelse ValueError."""
    (n1, c1), (n2, c2) = l1, l2
    det = n1[0] * n2[1] - n1[1] * n2[0]
    if abs(det) < 1e-9:
        raise ValueError("the lines are parallel")
    return np.array([(c1 * n2[1] - c2 * n1[1]) / det, (n1[0] * c2 - n2[0] * c1) / det])


def point_segment_distance(points, a, b):
    """Noktaların [a,b] doğru parçasına uzaklığı ve parça üzerindeki konumları t in [0,1] (dışa taşan t kırpılmaz)."""
    p = np.asarray(points, dtype=np.float64)
    a, b = np.asarray(a, float), np.asarray(b, float)
    ab = b - a
    t = ((p - a) @ ab) / (ab @ ab)
    tc = np.clip(t, 0.0, 1.0)
    proj = a + tc[:, None] * ab
    return np.sqrt(((p - proj) ** 2).sum(axis=1)), t
