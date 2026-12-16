"""İnce hizalama (registration): şablon halkalarına bakarak düzleştirmeyi düzeltme.

Neden gerekli? Köşelerden hesapladığımız homografi, kâğıdın tam A4 olduğunu ve şablonun kâğıda nominal ölçekle,
doğru kenar boşluğuyla basıldığını varsayıyor (homography.a4_paper_corners_in_sheet). Gerçekte yazıcı sayfayı birkaç
piksel kaydırıyor ve yüzde bir civarında ölçekliyor (14 fotoğrafta yatay ölçek yaklaşık −%0,9, dikey kayma yaklaşık −5 px;
afin düzeltmeden sonra kalan hata yaklaşık 0,5 px, yani kayma sayfa boyunca düzgün ve doğrusal). Bu, köşe bulmanın
hatası değil baskının geometrisi.

Yöntem (iki adım; bir tur yeterli, ikinci ölçüm sadece doğrulama):
    1) düzleştir, alignment.py'deki halka eşleştirmeyle 100 baloncuğun kaymasını ölç
    2) kaymaya afin bir model d(p) = M p + a uydur (güvenilir baloncuklarla), düzleştirmenin hedef köşelerini düzelt ve yeniden düzleştir
Kâğıt köşeleri fotoğrafta aynı kalıyor; sadece "bu köşeler şablon koordinatında nerede" bilgisini gerçeğe yaklaştırıyoruz.
Yani hâlâ tek bir homografi kullanıyoruz ve perspektif doğru kalıyor.

Güvenlik: yeterince baloncuk eşleşmezse (şablon farklıysa ya da görüntü çok bulanıksa) düzeltmeyi uygulamıyoruz, ham düzleştirmeyi döndürüyoruz.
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

    Ölçümde baloncuk gerçekte q = p + d(p) konumunda, olması gereken yer ise p. Düzeltilmiş düz görüntü eski görüntüyü g(p) = (I+M)p + a
    noktalarından örnekliyor; köşeler fotoğrafta sabit kaldığı için eski hedef T'nin yerine yeni hedef g⁻¹(T) = (I+M)⁻¹ (T − a) oluyor.
    coef: (2,3) [M | a] (fit_affine_offsets çıktısı).
    """
    T = np.asarray(target, dtype=np.float64)
    Mx = np.eye(2) + coef[:, :2]
    a = coef[:, 2]
    return (T - a) @ _inv2(Mx).T


def refine_registration(gray, corners, reference, iters=1, search=14, min_valid_frac=0.5, min_valid=20, target=None):
    """Köşelerden başlayıp şablonla ince hizalanmış düz sayfa üretir.

    Döndürür: (flat, info). info içinde: target (son hedef köşeler), applied (düzeltme uygulandı mı), history (her turda ölçülen
    ortalama kayma, px; history[0] ham düzleştirmenin kayması, history[-1] son düzeltmeden sonraki ölçüm), note.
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
        # her turun ölçümü döngünün başında yapılıyor; son tur sadece doğrulama ölçümü
        best_T, best_flat = T, flat
        info["applied"] = True
    info["target"] = best_T
    if info["applied"] and np.isfinite(info["history"][-1]) and np.isfinite(info["history"][0]) \
            and info["history"][-1] > info["history"][0]:
        # düzeltme kaymayı kötüleştirdiyse (olmaması gerekir) ham sonucu döndürüyoruz
        info.update(applied=False, note="the correction did not reduce the offset; the raw straightened page was returned")
        T0 = a4_paper_corners_in_sheet() if target is None else np.asarray(target, dtype=np.float64)
        return W.warp_perspective(gray, corners, target=T0), info
    return best_flat, info
