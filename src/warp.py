"""Aşama 5 · Warping (görev #21: ters eşleme / inverse mapping).

Düzleştirilmiş sayfanın HER çıktı pikseli için "fotoğrafta nereden alınacak?" sorusunu cevaplar.
Piksel değerini okuma ve interpolasyon (bilinear) #22'nin işidir; burada sadece KOORDİNAT haritası üretilir.

Neden ters eşleme?  İleri yönde (her fotoğraf pikselini çıktıya atmak) çıktıda hiç değer atanmayan
"delikler" kalır (kâğıt büyütülürken) ya da aynı piksele birden çok değer düşer. Ters yönde her çıktı
pikseli tam bir kez ele alınır, delik olmaz. (Deney: src/experiments_stage5.py)

Hazır fonksiyon yok: cv2.warpPerspective kullanılmadı; her şey NumPy dizi işlemleriyle yazıldı.
Koordinat sözleşmesi: (x = sütun, y = satır); piksel merkezleri tam sayı koordinatlardadır.
"""
import numpy as np

from . import config as C
from .homography import compute_homography, invert_homography, target_corners


def output_grid(out_w=None, out_h=None):
    """Çıktı piksel koordinatları: gx[y, x] = x, gy[y, x] = y (her biri (out_h, out_w))."""
    w = C.WARP_W if out_w is None else out_w
    h = C.WARP_H if out_h is None else out_h
    gx, gy = np.meshgrid(np.arange(w, dtype=np.float64), np.arange(h, dtype=np.float64))
    return gx, gy


def inverse_map(H, out_w=None, out_h=None):
    """#21 · Her çıktı pikseli için kaynak (fotoğraf) koordinatını hesaplar.

    H: kaynak -> çıktı yönünde homografi (dst ~ H src), yani compute_homography(köşeler, hedef_köşeler).
    Her çıktı pikseli (x, y) için:   [sx·w, sy·w, w]ᵀ = H⁻¹ · [x, y, 1]ᵀ,   (sx, sy) = (sx·w / w, sy·w / w)

    Döndürür: (map_x, map_y) -- ikisi de (out_h, out_w) float64.
    Geçerli olmayan pikseller (w ~ 0 ya da kameranın "arkasına" düşenler, yani w işareti
    sayfa merkezindekinden farklı olanlar) NaN olur; normal köşe seçiminde hiç NaN çıkmaz.
    """
    Hi = invert_homography(H)
    gx, gy = output_grid(out_w, out_h)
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


def in_bounds(map_x, map_y, src_w, src_h):
    """Kaynak koordinatı fotoğrafın içinde mi? [0, src_w-1] x [0, src_h-1]; NaN -> False.
    (Bilinear interpolasyon #22'de dört komşu piksel gerekir; sınır payı orada ayrıca ele alınır.)"""
    with np.errstate(invalid="ignore"):
        return (map_x >= 0) & (map_x <= src_w - 1) & (map_y >= 0) & (map_y <= src_h - 1)


def local_scale(map_x, map_y):
    """Çıktının her noktasında kaynak koordinatın yerel ölçeği: |∂(sx,sy)/∂(x,y)| determinantının karekökü.
    1'den büyük -> fotoğraf o noktada çıktıdan daha ÇOK ayrıntılı (küçültme; örtüşme/aliasing riski);
    1'den küçük -> büyütme (interpolasyon gerekir). Sonlu farklarla (np.gradient) hesaplanır."""
    dxdx = np.gradient(map_x, axis=1); dxdy = np.gradient(map_x, axis=0)
    dydx = np.gradient(map_y, axis=1); dydy = np.gradient(map_y, axis=0)
    det = dxdx * dydy - dxdy * dydx
    return np.sqrt(np.abs(det))
