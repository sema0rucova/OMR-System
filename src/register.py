"""İnce hizalama (registration): şablon halkalarına bakarak düzleştirmeyi düzeltme.

Neden gerekli? Köşelerden hesaplanan homografi, kâğıdın A4 olduğunu ve şablonun kâğıda TAM nominal ölçekle ve
kenar boşluğuyla basıldığını varsayar (homography.a4_paper_corners_in_sheet). Gerçekte yazıcı sayfayı birkaç piksel
kaydırır ve yüzde bir mertebesinde ölçekler (Aşama 3 deneyi: 14 fotoğrafta yatay ölçek ≈ −%0,9, dikey kayma ≈ −5 px,
afin kalan hata ≈ 0,5 px, yani kayma sayfa genelinde düzgün/doğrusal). Bu, köşe bulmanın hatası değil baskının geometrisidir.

Yöntem (iki adım; 1 tur yeterli, 2. ölçüm doğrulamadır):
    1) düzleştir -> #23'teki halka eşleştirme ile 100 baloncuğun kaymasını ölç
    2) kaymaya afin model d(p) = M p + a uydur (güvenilir baloncuklarla), düzleştirmenin HEDEF köşelerini düzelt, yeniden düzleştir
Kâğıt köşeleri fotoğrafta sabit kalır; yalnızca "bu köşeler şablon koordinatında nerede" bilgisi gerçeğe yaklaştırılır,
dolayısıyla yine tek bir homografi kullanılır (perspektif doğru kalır).

Güvenlik: yeterli sayıda baloncuk eşleşmezse (örn. şablon farklı/çok bulanık) düzeltme UYGULANMAZ ve ham düzleştirme döner.
"""
import numpy as np

from . import alignment as A
from . import warp as W
from .homography import a4_paper_corners_in_sheet


def _inv2(M):
    det = M[0, 0] * M[1, 1] - M[0, 1] * M[1, 0]
    if abs(det) < 1e-9:
        raise ValueError("singular affine")
    return np.array([[M[1, 1], -M[0, 1]], [-M[1, 0], M[0, 0]]]) / det


def corrected_target(target, coef):
    """Kayma modeli d(p) = M p + a ile hedef köşeleri düzeltir.

    Ölçüm: baloncuk gerçekte q = p + d(p) konumunda, olması gereken p. Düzeltilmiş düz görüntü eski görüntüyü g(p) = (I+M)p + a
    noktalarından örnekler; köşeler fotoğrafta sabit kaldığından eski hedef T, yeni hedef g⁻¹(T) = (I+M)⁻¹ (T − a) olur.
    coef: (2,3) [M | a] (fit_affine_offsets çıktısı).
    """
    T = np.asarray(target, dtype=np.float64)
    Mx = np.eye(2) + coef[:, :2]
    a = coef[:, 2]
    return (T - a) @ _inv2(Mx).T


def refine_registration(gray, corners, reference, iters=1, search=14, min_valid_frac=0.5, min_valid=20, target=None):
    """Köşelerden başlayıp şablonla ince hizalanmış düz sayfa üretir.

    Döndürür: (flat, info) — info: target (son hedef köşeler), applied (düzeltme uygulandı mı), history (her turda ölçülen
    ortalama kayma, px; history[0] ham düzleştirmenin kaymasıdır, history[-1] SON düzeltmeden sonraki ölçümdür), note.
    """
    T = a4_paper_corners_in_sheet() if target is None else np.asarray(target, dtype=np.float64)
    centers = A.all_bubble_centers()
    flat = W.warp_perspective(gray, corners, target=T)
    info = dict(target=T, applied=False, history=[], note="")
    best_T, best_flat = T, flat
    for it in range(iters + 1):
        off, ncc, edge = A.bubble_offsets(flat, reference, centers, search=search)
        ok = (ncc >= 0.35) & ~edge
        mag = np.hypot(off[:, 0], off[:, 1])
        info["history"].append(float(mag[ok].mean()) if ok.any() else float("nan"))
        if ok.sum() < max(min_valid, min_valid_frac * len(centers)):
            info["note"] = f"not enough bubbles matched ({int(ok.sum())}/{len(centers)}); no correction applied"
            break
        if it == iters:
            break
        coef, _ = A.fit_affine_offsets(centers, off, ok)
        T = corrected_target(T, coef)
        flat = W.warp_perspective(gray, corners, target=T)
        # her tur için ölçüm döngünün başında yapılır; son tur yalnızca doğrulama ölçümüdür
        best_T, best_flat = T, flat
        info["applied"] = True
    info["target"] = best_T
    if info["applied"] and np.isfinite(info["history"][-1]) and np.isfinite(info["history"][0]) \
            and info["history"][-1] > info["history"][0]:
        # düzeltme kaymayı kötüleştirdiyse (beklenmez) ham sonucu döndür
        info.update(applied=False, note="the correction did not reduce the offset; the raw straightened page was returned")
        T0 = a4_paper_corners_in_sheet() if target is None else np.asarray(target, dtype=np.float64)
        return W.warp_perspective(gray, corners, target=T0), info
    return best_flat, info
