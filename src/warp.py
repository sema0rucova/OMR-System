"""Aşama 5 · Warping (görevler #21 ters eşleme, #22 bilinear interpolasyon).

Düzleştirilmiş sayfanın HER çıktı pikseli için "fotoğrafta nereden alınacak?" sorusunu cevaplar.
#21: KOORDİNAT haritası (inverse_map).  #22: bu koordinatlardan piksel değeri okuma (bilinear_sample) ve
tüm zincir (warp_perspective).

Neden ters eşleme?  İleri yönde (her fotoğraf pikselini çıktıya atmak) çıktıda hiç değer atanmayan
"delikler" kalır (kâğıt büyütülürken) ya da aynı piksele birden çok değer düşer. Ters yönde her çıktı
pikseli tam bir kez ele alınır, delik olmaz. (Deney: src/experiments_stage5.py)

Hazır fonksiyon yok: cv2.warpPerspective kullanılmadı; her şey NumPy dizi işlemleriyle yazıldı.
Koordinat sözleşmesi: (x = sütun, y = satır); piksel merkezleri tam sayı koordinatlardadır.
"""
import numpy as np

from . import config as C
from .homography import (a4_paper_corners_in_sheet, compute_homography, invert_homography, target_corners)


def output_grid(out_w=None, out_h=None, dx=0.0, dy=0.0):
    """Çıktı piksel koordinatları: gx[y, x] = x + dx, gy[y, x] = y + dy (her biri (out_h, out_w)).
    dx, dy: piksel-altı kayma (supersample için); varsayılan 0."""
    w = C.WARP_W if out_w is None else out_w
    h = C.WARP_H if out_h is None else out_h
    gx, gy = np.meshgrid(np.arange(w, dtype=np.float64) + dx, np.arange(h, dtype=np.float64) + dy)
    return gx, gy


def inverse_map(H, out_w=None, out_h=None, dx=0.0, dy=0.0):
    """#21 · Her çıktı pikseli için kaynak (fotoğraf) koordinatını hesaplar.

    H: kaynak -> çıktı yönünde homografi (dst ~ H src), yani compute_homography(köşeler, hedef_köşeler).
    Her çıktı pikseli (x, y) için:   [sx·w, sy·w, w]ᵀ = H⁻¹ · [x, y, 1]ᵀ,   (sx, sy) = (sx·w / w, sy·w / w)

    Döndürür: (map_x, map_y) -- ikisi de (out_h, out_w) float64.
    Geçerli olmayan pikseller (w ~ 0 ya da kameranın "arkasına" düşenler, yani w işareti
    sayfa merkezindekinden farklı olanlar) NaN olur; normal köşe seçiminde hiç NaN çıkmaz.
    """
    Hi = invert_homography(H)
    gx, gy = output_grid(out_w, out_h, dx, dy)
    # H⁻¹ · [x, y, 1] -- iki matris çarpımı yerine 3 satırı ayrı ayrı vektörel hesapla (belleği düşük tut)
    u = Hi[0, 0] * gx + Hi[0, 1] * gy + Hi[0, 2]
    v = Hi[1, 0] * gx + Hi[1, 1] * gy + Hi[1, 2]
    w = Hi[2, 0] * gx + Hi[2, 1] * gy + Hi[2, 2]
    ref = w[w.shape[0] // 2, w.shape[1] // 2]                  # sayfa merkezindeki w işareti referans
    ok = (np.abs(w) > 1e-12) & (np.sign(w) == np.sign(ref))
    safe = np.where(ok, w, 1.0)
    map_x = np.where(ok, u / safe, np.nan)
    map_y = np.where(ok, v / safe, np.nan)
    return map_x, map_y


def inverse_map_from_corners(corners, out_w=None, out_h=None, target=None):
    """Kolaylık: fotoğraftaki 4 köşeden (TL, TR, BR, BL) doğrudan koordinat haritası.
    target verilmezse hedef = düz dikdörtgenin köşeleri (config.WARP_W x WARP_H).
    Döndürür: (map_x, map_y, H)  -- H: foto -> düz yönünde homografi."""
    tgt = target_corners(out_w, out_h) if target is None else target
    H = compute_homography(corners, tgt)
    mx, my = inverse_map(H, out_w, out_h)
    return mx, my, H


def in_bounds(map_x, map_y, src_w, src_h, tol=1e-6):
    """Kaynak koordinatı fotoğrafın içinde mi? [0, src_w-1] x [0, src_h-1]; NaN -> False.
    tol: kayan nokta yuvarlama payı. Köşe pikseli matematiksel olarak tam sınırda olabilir (örn. 39.0000000001);
    bunu dışarıda saymak kenar pikselini boşa atardı. Örnekleyiciler koordinatı sınıra sıkıştırır."""
    with np.errstate(invalid="ignore"):
        return ((map_x >= -tol) & (map_x <= src_w - 1 + tol) & (map_y >= -tol) & (map_y <= src_h - 1 + tol))


def local_scale(map_x, map_y):
    """Çıktının her noktasında kaynak koordinatın yerel ölçeği: |∂(sx,sy)/∂(x,y)| determinantının karekökü.
    1'den büyük -> fotoğraf o noktada çıktıdan daha ÇOK ayrıntılı (küçültme; örtüşme/aliasing riski);
    1'den küçük -> büyütme (interpolasyon gerekir). Sonlu farklarla (np.gradient) hesaplanır."""
    dxdx = np.gradient(map_x, axis=1); dxdy = np.gradient(map_x, axis=0)
    dydx = np.gradient(map_y, axis=1); dydy = np.gradient(map_y, axis=0)
    det = dxdx * dydy - dxdy * dydx
    return np.sqrt(np.abs(det))


# ==========================================================================
# #22  Bilinear interpolasyon
# ==========================================================================
def bilinear_sample(img, map_x, map_y, fill=np.nan):
    """Gri görüntüden kesirli koordinatlarda değer okur (bilinear interpolasyon).

    Fikir: (x, y) dört komşu pikselin (x0,y0), (x1,y0), (x0,y1), (x1,y1) arasındadır; kesirli kısımlar
    fx = x - x0, fy = y - y0 ağırlık olur:
        değer = (1-fx)(1-fy)·I[y0,x0] + fx(1-fy)·I[y0,x1] + (1-fx)fy·I[y1,x0] + fx·fy·I[y1,x1]
    Önce x yönünde, sonra y yönünde doğrusal ortalama almakla aynıdır; doğrusal bir görüntüyü TAM verir.

    Geçerli bölge [0, W-1] x [0, H-1] (in_bounds, 1e-6 yuvarlama payıyla). Dışı ve NaN koordinatlar `fill` olur.
    x tam W-1 ise x1 = W-1 (fx = 0), taşma olmaz.
    """
    img = np.asarray(img, dtype=np.float64)
    h, w = img.shape
    ok = in_bounds(map_x, map_y, w, h)
    x = np.clip(np.where(ok, map_x, 0.0), 0.0, w - 1.0)
    y = np.clip(np.where(ok, map_y, 0.0), 0.0, h - 1.0)
    x0 = np.floor(x).astype(np.int64)
    y0 = np.floor(y).astype(np.int64)
    x1 = np.minimum(x0 + 1, w - 1)
    y1 = np.minimum(y0 + 1, h - 1)
    fx = x - x0
    fy = y - y0
    out = ((1 - fx) * (1 - fy) * img[y0, x0] + fx * (1 - fy) * img[y0, x1]
           + (1 - fx) * fy * img[y1, x0] + fx * fy * img[y1, x1])
    return np.where(ok, out, fill)


def nearest_sample(img, map_x, map_y, fill=np.nan):
    """Alternatif: en yakın komşu (koordinatı yuvarla, o pikseli al). Hızlı ama kenarlarda basamaklı."""
    img = np.asarray(img, dtype=np.float64)
    h, w = img.shape
    ok = in_bounds(map_x, map_y, w, h)
    xi = np.floor(np.clip(np.where(ok, map_x, 0.0), 0.0, w - 1.0) + 0.5).astype(np.int64)   # .5 hep yukarı (np.rint çift sayıya yuvarlar)
    yi = np.floor(np.clip(np.where(ok, map_y, 0.0), 0.0, h - 1.0) + 0.5).astype(np.int64)
    xi = np.minimum(xi, w - 1); yi = np.minimum(yi, h - 1)
    return np.where(ok, img[yi, xi], fill)


# --------------------------------------------------------------------------
# Büyük fotoğraflar için ön küçültme (örtüşme / aliasing önleme)
# --------------------------------------------------------------------------
def block_downscale(img, k):
    """k x k blokların ortalaması (Aşama 1'deki shrink ile aynı fikir, ama faktör doğrudan verilir).
    Yeni piksel i, eski piksellerin [i·k, i·k+k-1] bloğunu temsil eder; merkezi i·k + (k-1)/2'dir."""
    k = int(k)
    if k <= 1:
        return img
    h, w = img.shape
    h2, w2 = (h // k) * k, (w // k) * k
    return img[:h2, :w2].reshape(h2 // k, k, w2 // k, k).mean(axis=(1, 3))


def corners_after_downscale(corners, k):
    """block_downscale(img, k) sonrası eski koordinatın yeni karşılığı: x' = (x - (k-1)/2) / k."""
    return (np.asarray(corners, dtype=np.float64) - (k - 1) / 2.0) / k


def choose_prefilter_factor(H, out_w=None, out_h=None):
    """Yerel ölçeğin (kaynak px / çıktı px) medyanından tamsayı küçültme faktörü: k = max(1, floor(medyan)).
    Ölçek ~1'e indirilir; küçültme gerekmiyorsa (ölçek < 2) k = 1."""
    mx, my = inverse_map(H, out_w, out_h)
    s = local_scale(mx, my)
    s = s[np.isfinite(s)]
    if s.size == 0:
        return 1
    return max(1, int(np.floor(np.median(s))))


# --------------------------------------------------------------------------
# Tüm zincir
# --------------------------------------------------------------------------
def warp_perspective(gray, corners, out_w=None, out_h=None, target=None, interpolation="bilinear",
                     prefilter="auto", supersample=1, fill=255.0, return_mask=False):
    """Eğik fotoğraftaki kâğıdı düz sayfaya çevirir (INTERFACE.md'deki ana fonksiyon).

    gray     : (H, W) gri fotoğraf, float64 0-255
    corners  : fotoğraftaki 4 KÂĞIT köşesi (TL, TR, BR, BL), (x=sütun, y=satır)
    out_w/h  : çıktı boyutu (varsayılan config.WARP_W x WARP_H = 850 x 1100)
    target   : köşelerin ÇIKTI koordinatındaki yeri. Varsayılan: A4 kâğıdın şablon koordinatındaki yeri
               (a4_paper_corners_in_sheet; şablon A4'e kenar boşluğuyla basıldığı için). Çıktı boyutu config'ten
               farklıysa bu köşeler orantılı ölçeklenir.
    interpolation: "bilinear" (varsayılan) | "nearest"
    prefilter: "auto" -> yerel ölçeğe göre blok ortalama ile küçült (örtüşmeyi önler); tamsayı k -> k x k; None/1 -> kapalı
    supersample: n -> her çıktı pikseli n x n alt örnekle alınıp ortalanır (piksel alanı ortalaması; yavaş, referans kalitesi)
    fill     : fotoğraf dışına düşen çıktı pikselleri için değer (varsayılan 255 = beyaz kâğıt)
    Döndürür: flat (out_h, out_w) float64; return_mask=True ise (flat, mask) -- mask: değeri fotoğraftan gelen pikseller.
    """
    gray = np.asarray(gray, dtype=np.float64)
    corners = np.asarray(corners, dtype=np.float64)
    ow = C.WARP_W if out_w is None else int(out_w)
    oh = C.WARP_H if out_h is None else int(out_h)
    if target is None:
        target = a4_paper_corners_in_sheet() * np.array([ow / C.WARP_W, oh / C.WARP_H])
    target = np.asarray(target, dtype=np.float64)
    if interpolation not in ("bilinear", "nearest"):
        raise ValueError("interpolation: 'bilinear' veya 'nearest'")
    sampler = bilinear_sample if interpolation == "bilinear" else nearest_sample

    H = compute_homography(corners, target)
    if prefilter == "auto":
        k = choose_prefilter_factor(H, ow, oh)
    elif prefilter is None or prefilter is False:
        k = 1
    else:
        k = int(prefilter)
    if k > 1:
        gray = block_downscale(gray, k)
        corners = corners_after_downscale(corners, k)
        H = compute_homography(corners, target)

    n = max(1, int(supersample))
    offs = (np.arange(n) + 0.5) / n - 0.5                     # alt örnek kaymaları, piksel merkezine göre simetrik
    acc = np.zeros((oh, ow)); cnt = np.zeros((oh, ow))
    for sy in offs:
        for sx in offs:
            mx, my = inverse_map(H, ow, oh, dx=sx, dy=sy)
            v = sampler(gray, mx, my, fill=np.nan)
            good = ~np.isnan(v)
            acc[good] += v[good]; cnt[good] += 1
    mask = cnt > 0
    flat = np.where(mask, acc / np.maximum(cnt, 1), fill)
    return (flat, mask) if return_mask else flat
