"""Düzleştirilmiş sayfanın şablonla ne kadar hizalı olduğunu ölçer ve düz görüntüyü kaydeder.

Fikir şu: düzleştirilmiş görüntüde her baloncuk halkası şablondaki yerinde (config.bubble_center) durmalı.
Her baloncuk için şablon halkasını (template_blank.png'den) ±search piksel kaydırarak görüntüyle karşılaştırıyoruz
(normalleştirilmiş çapraz korelasyon, NCC). En iyi kayma, o baloncuğun gerçek konumuyla beklenen konumu arasındaki fark.
Sonuçta 100 baloncuk için (dx, dy, güven) çıkıyor ve bunlardan bir hizalama raporu yapıyoruz (ortalama kayma,
"kullanılabilir" baloncuk oranı, afin düzeltmeden sonra kalan hata).

Hepsi NumPy ile elle yazıldı (cv2.matchTemplate gibi hazır fonksiyon yok); PIL sadece dosya yazmak için.
Yön: offset = (görüntüdeki gerçek konum) - (şablondaki konum), x = sütun, y = satır.
"""
import math

import numpy as np
from PIL import Image

from . import config as C
from .homography import solve_linear


def save_gray(img, path):
    """float (0-255) gri görüntüyü 8 bit PNG olarak kaydeder (yuvarlayıp 0-255'e sıkıştırıyoruz). PIL burada sadece dosya yazmak için."""
    a = np.clip(np.rint(np.asarray(img, dtype=np.float64)), 0, 255).astype(np.uint8)
    Image.fromarray(a, mode="L").save(path)
    return path


def load_gray_png(path):
    """Kaydedilmiş düz görüntüyü float64 (0-255) olarak geri okur."""
    return np.asarray(Image.open(path).convert("L"), dtype=np.float64)


def all_bubble_centers():
    """(100, 2) boyutunda, önce soruya sonra şıkka göre sıralı; (x, y) şablon koordinatı."""
    return np.array([C.bubble_center(q, o) for q in range(C.NUM_QUESTIONS) for o in range(len(C.OPTIONS))], dtype=np.float64)


def ring_mask(r_in=None, r_out=None):
    """Halka bölgesinin maskesi (kare pencere içinde). İç kısmı dışarıda bırakıyoruz ki dolu işaret ve rakamlar karşılaştırmayı bozmasın."""
    r_in = C.BUBBLE_R - 4 if r_in is None else r_in
    r_out = C.BUBBLE_R + 5 if r_out is None else r_out
    P = int(math.ceil(r_out)) + 1
    yy, xx = np.mgrid[-P:P + 1, -P:P + 1]
    rr = np.sqrt(xx ** 2 + yy ** 2)
    return ((rr >= r_in) & (rr <= r_out)).astype(np.float64), P


def bubble_offsets(flat, reference, centers=None, search=14):
    """Her baloncuk için gerçek konumun beklenen konumdan kayması.

    flat      : (1100, 850) düzleştirilmiş görüntü (float 0-255)
    reference : aynı boyutta şablon (template_blank: dolu işaret yok)
    centers   : (N,2) beklenen merkezler (varsayılan: 100 baloncuk)
    search    : arama yarıçapı (px); kayma bunun dışındaysa bulunamıyor (güven düşük ya da kenarda çıkıyor)
    Döndürür: offsets (N,2) = (dx, dy) piksel altı hassasiyetle; ncc (N,) en iyi korelasyon (-1..1); edge (N,) bool: tepe arama penceresinin kenarında mı.
    """
    flat = np.asarray(flat, dtype=np.float64)
    reference = np.asarray(reference, dtype=np.float64)
    centers = all_bubble_centers() if centers is None else np.asarray(centers, dtype=np.float64)
    M, P = ring_mask()
    n = M.sum()
    N = len(centers)
    ci = np.rint(centers).astype(int)
    S = int(search)
    H, W = flat.shape
    big = np.full((N, 2 * (P + S) + 1, 2 * (P + S) + 1), np.nan)      # arama penceresi (görüntü dışı NaN)
    for k, (cx, cy) in enumerate(ci):
        y0, y1, x0, x1 = cy - P - S, cy + P + S + 1, cx - P - S, cx + P + S + 1
        ys, xs = max(y0, 0), max(x0, 0)
        ye, xe = min(y1, H), min(x1, W)
        big[k, ys - y0:ye - y0, xs - x0:xe - x0] = flat[ys:ye, xs:xe]
    big = np.nan_to_num(big, nan=255.0)                                 # görüntü dışını beyaz sayıyoruz
    # şablon halkası (her baloncuk kendi çevresinden), maske içinde ortalaması çıkarılmış halde
    ref = np.zeros((N, 2 * P + 1, 2 * P + 1))
    for k, (cx, cy) in enumerate(ci):
        ref[k] = reference[cy - P:cy + P + 1, cx - P:cx + P + 1]
    mu = (ref * M).sum(axis=(1, 2)) / n
    refc = (ref - mu[:, None, None]) * M                                # ΣM·refc = 0
    var_r = (refc ** 2).sum(axis=(1, 2))
    size = 2 * S + 1
    score = np.full((N, size, size), -1.0)
    for sy in range(size):
        for sx in range(size):
            F = big[:, sy:sy + 2 * P + 1, sx:sx + 2 * P + 1]
            sf = (F * M).sum(axis=(1, 2))
            sff = ((F ** 2) * M).sum(axis=(1, 2))
            num = (F * refc).sum(axis=(1, 2))
            var_f = sff - sf ** 2 / n
            den = np.sqrt(np.maximum(var_f, 1e-9) * np.maximum(var_r, 1e-9))
            score[:, sy, sx] = np.where(var_f > 1e-6, num / den, -1.0)
    flatidx = score.reshape(N, -1).argmax(axis=1)
    by, bx = np.divmod(flatidx, size)
    ncc = score[np.arange(N), by, bx]
    off = np.zeros((N, 2))
    edge = (by == 0) | (by == size - 1) | (bx == 0) | (bx == size - 1)
    for k in range(N):
        dx, dy = bx[k] - S, by[k] - S
        if not edge[k]:                                                 # piksel altı hassasiyet: 3 noktaya parabol uyduruyoruz
            def peak(a, b, c):
                d = a - 2 * b + c
                return 0.0 if abs(d) < 1e-12 else 0.5 * (a - c) / d
            dx += peak(score[k, by[k], bx[k] - 1], score[k, by[k], bx[k]], score[k, by[k], bx[k] + 1])
            dy += peak(score[k, by[k] - 1, bx[k]], score[k, by[k], bx[k]], score[k, by[k] + 1, bx[k]])
        off[k] = (dx + (ci[k, 0] - centers[k, 0]), dy + (ci[k, 1] - centers[k, 1]))
    return off, ncc, edge


def fit_affine_offsets(centers, offsets, valid=None):
    """Kaymayı konumun afin fonksiyonu olarak uydurur: d(x,y) = [x y 1]·a (normal denklemler ve elle yazdığımız Gauss ile).
    Döndürür: coef (2,3) [dx için; dy için], residual (N,2) uydurmadan sonra kalan hata. Yani sayfa genelindeki kayma, dönme ve ölçek tek bir düzeltmeyle giderilebilir mi, buna bakıyoruz."""
    centers = np.asarray(centers, dtype=np.float64)
    offsets = np.asarray(offsets, dtype=np.float64)
    v = np.ones(len(centers), bool) if valid is None else np.asarray(valid, bool)
    A = np.c_[centers[v], np.ones(v.sum())]
    AtA = A.T @ A
    coef = np.zeros((2, 3))
    for j in range(2):
        coef[j] = solve_linear(AtA, A.T @ offsets[v, j])
    full = np.c_[centers, np.ones(len(centers))]
    res = offsets - full @ coef.T
    return coef, res


def alignment_report(centers, offsets, ncc, edge=None, min_ncc=0.35, ok_px=3.0, near_px=6.0, ok_fraction=0.9):
    """Hizalama özeti.
    valid     : güven (NCC) >= min_ncc ve arama penceresinin kenarında değil
    mean_px   : geçerli baloncuklarda ortalama kayma büyüklüğü
    frac_ok   : kayması <= ok_px olan geçerli baloncukların oranı;  frac_near: <= near_px (yarıçapın yarısı)
    global_dx/dy: medyan kayma;  affine_resid_px: afin düzeltmeden sonra kalan ortalama kayma (küçükse tek bir sayfa düzeltmesi yeter)
    aligned   : mean_px <= ok_px ve frac_near >= ok_fraction (ve geçerli baloncuk >= %50)
    (Eşikler: BUBBLE_R=12, doluluk ölçüm diski yaklaşık 0.6R; köşeler 2-3 px içinde olmalı.)"""
    centers = np.asarray(centers, dtype=np.float64)
    ok = np.asarray(ncc) >= min_ncc
    if edge is not None:
        ok &= ~np.asarray(edge)
    mag = np.hypot(offsets[:, 0], offsets[:, 1])
    rep = dict(n_valid=int(ok.sum()), valid_frac=float(ok.mean()), median_ncc=float(np.median(ncc)))
    if ok.sum() >= 6:
        coef, res = fit_affine_offsets(centers, offsets, ok)
        rep.update(mean_px=float(mag[ok].mean()), max_px=float(mag[ok].max()),
                   frac_ok=float((mag[ok] <= ok_px).mean()), frac_near=float((mag[ok] <= near_px).mean()),
                   global_dx=float(np.median(offsets[ok, 0])), global_dy=float(np.median(offsets[ok, 1])),
                   affine_resid_px=float(np.hypot(res[ok, 0], res[ok, 1]).mean()))
        rep["aligned"] = bool(rep["mean_px"] <= ok_px and rep["frac_near"] >= ok_fraction and rep["valid_frac"] >= 0.5)
    else:
        rep.update(mean_px=float("nan"), max_px=float("nan"), frac_ok=0.0, frac_near=0.0, global_dx=float("nan"),
                   global_dy=float("nan"), affine_resid_px=float("nan"), aligned=False)
    return rep


def check_alignment(flat, reference, **kw):
    """Tek çağrıda hem kaymayı hem raporu verir: (report, offsets, ncc, edge)."""
    centers = all_bubble_centers()
    off, ncc, edge = bubble_offsets(flat, reference, centers, search=kw.pop("search", 14))
    return alignment_report(centers, off, ncc, edge, **kw), off, ncc, edge
