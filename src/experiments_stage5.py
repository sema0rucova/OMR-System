"""Aşama 5 deneyleri (#21 ters eşleme): ileri eşleme ile karşılaştırma, yerel ölçek, süre, gerçek fotoğraf kontrolü.

Çalıştırma (proje klasöründen):  python -m src.experiments_stage5
Çıktılar: outputs/stage5_*.csv, outputs/stage5_fig*.png (altyazılı), outputs/stage5_results.md

Ters eşleme kodu src/warp.py'den gelir (elle yazıldı). Burada piksel okuma "en yakın komşu" yalnızca GÖSTERİM/ölçüm içindir
(bilinear interpolasyon #22'nin işi). matplotlib yalnızca çizim içindir.
NOT: `crude_paper_corners` Roujina'nın köşe bulma görevinin (#14–#16) yerine GEÇMEZ; yalnızca gerçek fotoğrafta
#21'i görsel olarak denemek için kullanılan kaba bir yardımcıdır.
"""
import csv
import glob
import os
import time

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from . import config as C
from . import homography as Hm
from . import warp as W
from .experiments_stage2 import load_small
from .figures_stage2 import final_edges

OUT = "outputs"
os.makedirs(OUT, exist_ok=True)
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, MUTED = "#191919", "#666666"

PRESETS = {                      # 960x1280 fotoğrafta TL, TR, BR, BL (Aşama 4 ile aynı)
    "düz (hafif dönük)": np.array([[150, 170], [810, 186], [796, 1120], [140, 1104]], float),
    "orta eğik": np.array([[190, 150], [770, 170], [850, 1130], [100, 1110]], float),
    "güçlü eğik": np.array([[300, 120], [720, 200], [900, 1150], [60, 1050]], float),
}
PAPER = Hm.a4_paper_corners_in_sheet()


def bubble_centers():
    return np.array([C.bubble_center(q, o) for q in range(C.NUM_QUESTIONS) for o in range(len(C.OPTIONS))], float)


# --------------------------------------------------------------------------
# İleri eşleme (alternatif): her kaynak pikseli çıktıya at
# --------------------------------------------------------------------------
def forward_map_hits(H, src_w, src_h, out_w, out_h):
    """Her fotoğraf pikseli H ile çıktıya atılır, en yakın çıktı pikseline yuvarlanır.
    Döndürür: hits[y, x] = o çıktı pikseline düşen kaynak piksel sayısı."""
    gx, gy = np.meshgrid(np.arange(src_w, dtype=np.float64), np.arange(src_h, dtype=np.float64))
    q = Hm.apply_homography(H, np.c_[gx.ravel(), gy.ravel()])
    ox = np.rint(q[:, 0]).astype(np.int64); oy = np.rint(q[:, 1]).astype(np.int64)
    ok = (ox >= 0) & (ox < out_w) & (oy >= 0) & (oy < out_h)
    hits = np.zeros((out_h, out_w), dtype=np.int64)
    np.add.at(hits, (oy[ok], ox[ok]), 1)
    return hits


def forward_warp_nn(img, H, out_w, out_h):
    """GÖSTERİM: ileri eşleme ile en yakın komşu çıktı. Atanmayan pikseller NaN (delik)."""
    h, w = img.shape
    gx, gy = np.meshgrid(np.arange(w, dtype=np.float64), np.arange(h, dtype=np.float64))
    q = Hm.apply_homography(H, np.c_[gx.ravel(), gy.ravel()])
    ox = np.rint(q[:, 0]).astype(np.int64); oy = np.rint(q[:, 1]).astype(np.int64)
    ok = (ox >= 0) & (ox < out_w) & (oy >= 0) & (oy < out_h)
    out = np.full((out_h, out_w), np.nan)
    out[oy[ok], ox[ok]] = img.ravel()[ok]
    return out


def inverse_warp_nn(img, mx, my):
    """GÖSTERİM: ters eşleme ile en yakın komşu çıktı (bilinear değil; #22 onu yapacak)."""
    h, w = img.shape
    ok = W.in_bounds(mx, my, w, h)
    out = np.full(mx.shape, np.nan)
    xi = np.rint(np.where(ok, mx, 0)).astype(np.int64); yi = np.rint(np.where(ok, my, 0)).astype(np.int64)
    out[ok] = img[yi[ok], xi[ok]]
    return out


# --------------------------------------------------------------------------
# Deney 1: delik / çoklu isabet / kapsama, iki fotoğraf ölçeği
# --------------------------------------------------------------------------
def exp_holes():
    rows = []
    for scale_name, k in (("960x1280", 1.0), ("3024x4032", 3.15)):
        sw, sh = int(960 * k), int(1280 * k)
        for pname, quad in PRESETS.items():
            q = quad * k
            H = Hm.compute_homography(q, PAPER)
            hits = forward_map_hits(H, sw, sh, C.WARP_W, C.WARP_H)
            mx, my = W.inverse_map(H)
            ib = W.in_bounds(mx, my, sw, sh)
            sc = W.local_scale(mx, my)
            rows.append(dict(photo_scale=scale_name, preset=pname,
                             forward_hole_frac=float((hits == 0).mean()),
                             forward_multi_frac=float((hits > 1).mean()),
                             inverse_hole_frac=float((~ib).mean()),
                             scale_min=float(sc.min()), scale_mean=float(sc.mean()), scale_max=float(sc.max())))
    return rows


# --------------------------------------------------------------------------
# Deney 2: süre ve ileri-geri tutarlılık
# --------------------------------------------------------------------------
def exp_timing():
    rows = []
    for pname, quad in PRESETS.items():
        H = Hm.compute_homography(quad, PAPER)
        ts = []
        for _ in range(5):
            t = time.time(); mx, my = W.inverse_map(H); ts.append(time.time() - t)
        pts = np.c_[mx.ravel(), my.ravel()]
        back = Hm.apply_homography(H, pts)
        gx, gy = W.output_grid()
        err = np.maximum(np.abs(back[:, 0] - gx.ravel()), np.abs(back[:, 1] - gy.ravel())).max()
        rows.append(dict(preset=pname, seconds_median=float(np.median(ts)), roundtrip_err_max=float(err)))
    return rows


# --------------------------------------------------------------------------
# Deney 3: gerçek fotoğraf kontrolü (kaba köşelerle)
# --------------------------------------------------------------------------
def crude_paper_corners(img):
    """YALNIZCA DEMO: Aşama 2 kenar haritasındaki uç noktalar: TL=min(x+y), TR=max(x-y), BR=max(x+y), BL=min(x-y).
    Kâğıt koyu zeminde en dışta olduğu için bu ucuz yöntem çoğu fotoğrafta işe yarar ama güvenilir bir köşe bulucu DEĞİLDİR
    (Roujina'nın #14–#16'sı yerine geçmez)."""
    b, _, _ = final_edges(img)
    ys, xs = np.nonzero(b)
    idx = (np.argmin(xs + ys), np.argmax(xs - ys), np.argmax(xs + ys), np.argmin(xs - ys))
    return np.array([[xs[i], ys[i]] for i in idx], float)


def ring_hit_rate(img, Hinv, centers, r_ring=None, r_out_extra=7, n_ang=16, min_contrast=10.0):
    """Tahmin edilen baloncuk merkezleri gerçekten baloncuğun üstüne mi düşüyor?
    Şablon koordinatında merkez çevresinde yarıçap r_ring'de (siyah halka) ve r_ring+extra'da (boş kâğıt) n_ang nokta alınır,
    fotoğrafa H⁻¹ ile taşınıp en yakın piksel okunur. Halka çevresinden `min_contrast` gri seviye daha koyuysa "isabet".
    (Kaba ölçüt: köşe hatası da buna karışır; #21'in tek başına doğruluğu değil, uçtan uca makullük kontrolüdür.)"""
    r = C.BUBBLE_R if r_ring is None else r_ring
    th = np.linspace(0, 2 * np.pi, n_ang, endpoint=False)
    h, w = img.shape
    def sample(rad):
        pts = (centers[:, None, :] + rad * np.stack([np.cos(th), np.sin(th)], 1)[None]).reshape(-1, 2)
        p = Hm.apply_homography(Hinv, pts)
        x = np.clip(np.rint(p[:, 0]).astype(int), 0, w - 1); y = np.clip(np.rint(p[:, 1]).astype(int), 0, h - 1)
        return img[y, x].reshape(len(centers), n_ang).mean(axis=1)
    ring = sample(r); out = sample(r + r_out_extra)
    return float(((out - ring) > min_contrast).mean())


def exp_real(photos):
    rows, store = [], {}
    B = bubble_centers()
    for p in photos:
        img = load_small(p)
        c = crude_paper_corners(img)
        H = Hm.compute_homography(c, PAPER)
        Hinv = Hm.invert_homography(H)
        t = time.time(); mx, my = W.inverse_map(H); dt = time.time() - t
        ib = W.in_bounds(mx, my, img.shape[1], img.shape[0])
        name = os.path.basename(p)[:-4]
        rows.append(dict(photo=name, hit_rate=ring_hit_rate(img, Hinv, B), inbounds_frac=float(ib.mean()),
                         convex=int(Hm.is_convex_quad(c)), seconds=dt))
        store[name] = (img, c, H, Hinv, mx, my)
    return rows, store


def exp_refine(store, iters=400, step=3.0):
    """TANI: kaba köşeler birkaç piksel oynatılırsa halka isabeti ne olur? (rastgele yerel arama, köşe başına ±step px.)
    İsabet ~%100'e çıkıyorsa ters eşleme ve A4->şablon hedefi doğrudur; düşük isabetin sebebi kaba köşelerdir.
    (Not: arama isabetin kendisini en iyileştirdiği için bu bir 'doğruluk ölçümü' değil, geometrinin tutarlılık testidir.)"""
    B = bubble_centers()
    rows = []
    for name, (img, c, H, Hinv, mx, my) in store.items():
        def score(cc):
            return ring_hit_rate(img, Hm.invert_homography(Hm.compute_homography(cc, PAPER)), B)
        s0 = score(c); best, bs = c.copy(), s0
        rs = np.random.RandomState(0)
        for _ in range(iters):
            k = rs.randint(4); cand = best.copy(); cand[k] += rs.uniform(-step, step, 2)
            sc = score(cand)
            if sc > bs:
                best, bs = cand, sc
        rows.append(dict(photo=name, hit_before=s0, hit_after=bs, max_corner_shift_px=float(np.abs(best - c).max())))
    return rows


# ==========================================================================
# Şekiller
# ==========================================================================
def save(fig, name, cap):
    fig.text(0.5, 0.0, cap, ha="center", va="top", fontsize=8, color=INK, wrap=True)
    fig.savefig(f"{OUT}/{name}", dpi=130, bbox_inches="tight")
    plt.close(fig)
    print("  ", name)


def fig1_overlay(rows, store):
    names = ["sheetA_dim_light", "sheetA_flat", "sheetA_right_tilt", "sheetB_left_tilt", "sheetC_top_tilt", "sheetF_tilt_shadow"]
    B = bubble_centers()
    hr = {r["photo"]: r["hit_rate"] for r in rows}
    fig, axs = plt.subplots(2, 3, figsize=(13, 11.5))
    for ax, n in zip(axs.ravel(), names):
        img, c, H, Hinv, _, _ = store[n]
        P = Hm.apply_homography(Hinv, B)
        ax.imshow(img, cmap="gray", vmin=0, vmax=255)
        q = np.vstack([c, c[0]]); ax.plot(q[:, 0], q[:, 1], color=BLUE, lw=1)
        ax.scatter(P[:, 0], P[:, 1], s=7, c=ORANGE)
        ax.set_title(f"{n}\nisabet {100 * hr[n]:.0f}%", fontsize=8, color=INK); ax.axis("off")
    save(fig, "stage5_fig1_overlay.png",
         "Şekil 1. Ters eşlemenin gerçek fotoğrafta kontrolü. Şablondaki 100 baloncuk merkezi (config.bubble_center), kâğıt köşelerinden (mavi dörtgen; KABA uç-nokta yöntemiyle bulundu) "
         "kurulan H'nin tersiyle fotoğrafa taşındı (turuncu). Başlıktaki isabet: merkez çevresindeki halka, dışındaki kâğıttan koyu olan baloncukların oranı. "
         "Bazı fotoğraflarda (özellikle eğik olanlarda) düşük: sebep kaba köşelerdeki birkaç piksellik hata; köşeler oynatılınca hepsi %100'e çıkıyor (Tablo 4).")


def fig2_maps():
    quad = PRESETS["güçlü eğik"]
    H = Hm.compute_homography(quad, PAPER)
    mx, my = W.inverse_map(H)
    sc = W.local_scale(mx, my)
    fig, axs = plt.subplots(1, 3, figsize=(13.5, 5.2))
    ext = (0, C.WARP_W, C.WARP_H, 0)
    for ax, (arr, title, cmap) in zip(axs, ((mx, "kaynak x (fotoğraf sütunu)", "Blues"), (my, "kaynak y (fotoğraf satırı)", "Blues"),
                                            (sc, "yerel ölçek (kaynak px / çıktı px)", "Blues"))):
        im = ax.imshow(arr, cmap=cmap, extent=ext); ax.set_title(title, fontsize=9, color=INK)
        if arr is not sc:
            ax.contour(np.linspace(0, C.WARP_W, arr.shape[1]), np.linspace(0, C.WARP_H, arr.shape[0]), arr,
                       levels=np.arange(0, 1300, 100), colors="white", linewidths=0.6)
        fig.colorbar(im, ax=ax, fraction=0.046, pad=0.02)
        ax.tick_params(labelsize=7, colors=MUTED)
    save(fig, "stage5_fig2_maps.png",
         "Şekil 2. Ters eşleme çıktısı (güçlü eğik sentetik dörtgen, 960×1280 fotoğraf). Sol/orta: 850×1100 çıktının her pikseli için fotoğraftaki x ve y koordinatı "
         "(beyaz çizgiler her 100 piksel). Çizgiler eğik ve eşit aralıksız: perspektifin izi. Sağ: yerel ölçek; 1'den küçük = fotoğraf çıktıdan daha az ayrıntılı (büyütme, interpolasyon gerekir).")


def fig3_holes(store):
    img, c, H, Hinv, mx, my = store["sheetA_right_tilt"]
    fw = forward_warp_nn(img, H, C.WARP_W, C.WARP_H)
    iv = inverse_warp_nn(img, mx, my)
    sl = (slice(640, 760), slice(120, 300))                       # birkaç soru satırı (büyütülmüş kırpma)
    fig, axs = plt.subplots(1, 3, figsize=(13.5, 4.4))
    for ax, im, t in ((axs[0], np.nan_to_num(fw, nan=255), "İLERİ eşleme (her kaynak pikseli çıktıya)"),
                      (axs[1], iv, "TERS eşleme (her çıktı pikseli kaynaktan)")):
        ax.imshow(im[sl], cmap="gray", vmin=0, vmax=255, interpolation="nearest"); ax.set_title(t, fontsize=9, color=INK); ax.axis("off")
    hole = np.isnan(fw)
    axs[2].imshow(hole[sl], cmap="Blues", interpolation="nearest")
    axs[2].set_title(f"ileri eşlemede delikler (tüm sayfada %{100 * hole.mean():.0f})", fontsize=9, color=INK); axs[2].axis("off")
    save(fig, "stage5_fig3_forward_vs_inverse.png",
         "Şekil 3. Neden ters eşleme? Aynı fotoğraf (en uzun kenarı 640 px'e küçültülmüş, kâğıt çıktıdan küçük) ve aynı H ile 850×1100 sayfa üretildi; baloncuk satırlarının büyütülmüş kırpması. "
         "Sol: ileri eşlemede atanmayan pikseller (beyaz) ızgara gibi delikler bırakıyor. Orta: ters eşlemede her piksel dolu. Sağ: deliklerin yeri (koyu mavi = delik). "
         "Gösterimde en yakın komşu okuma kullanıldı; bilinear interpolasyon #22'de.")


def write_csv(name, rows):
    with open(f"{OUT}/{name}", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def write_results(holes, timing, real, refine):
    L = ["# Aşama 5 · Ters eşleme (#21) deney sonuçları (otomatik üretildi: `python -m src.experiments_stage5`)", ""]
    L += ["## Tablo 1 · İleri ve ters eşleme: delik, çoklu isabet, kapsama (çıktı 850×1100)", "",
          "| fotoğraf ölçeği | eğiklik | ileri: delik oranı | ileri: ≥2 isabet oranı | ters: geçersiz piksel oranı | yerel ölçek min / ort. / maks. |",
          "|---|---|---|---|---|---|"]
    for r in holes:
        L.append(f"| {r['photo_scale']} | {r['preset']} | {100 * r['forward_hole_frac']:.1f}% | {100 * r['forward_multi_frac']:.1f}% | "
                 f"{100 * r['inverse_hole_frac']:.1f}% | {r['scale_min']:.2f} / {r['scale_mean']:.2f} / {r['scale_max']:.2f} |")
    L += ["", "## Tablo 2 · Süre ve tutarlılık (tam boyut 850×1100)", "",
          "| eğiklik | süre (sn, medyan) | ileri-geri hatası (en büyük, piksel) |", "|---|---|---|"]
    for r in timing:
        L.append(f"| {r['preset']} | {r['seconds_median']:.3f} | {r['roundtrip_err_max']:.1e} |")
    L += ["", "## Tablo 3 · 14 gerçek fotoğraf, kaba köşelerle uçtan uca makullük (en uzun kenar ≤ 640 px)", "",
          "| fotoğraf | halka isabet oranı | kaynak içinde kalan piksel | köşeler dışbükey | süre (sn) |", "|---|---|---|---|---|"]
    for r in real:
        L.append(f"| {r['photo']} | {100 * r['hit_rate']:.0f}% | {100 * r['inbounds_frac']:.1f}% | {'evet' if r['convex'] else 'HAYIR'} | {r['seconds']:.3f} |")
    L += ["", "## Tablo 4 · Tanı: kaba köşeler birkaç piksel oynatılırsa isabet (rastgele yerel arama, her köşe ±3 px adımlarla)", "",
          "| fotoğraf | isabet (kaba köşe) | isabet (oynatılmış köşe) | en büyük köşe kayması (px, 640 ölçeğinde) |", "|---|---|---|---|"]
    for r in refine:
        L.append(f"| {r['photo']} | {100 * r['hit_before']:.0f}% | {100 * r['hit_after']:.0f}% | {r['max_corner_shift_px']:.1f} |")
    L += ["", f"Ortalama isabet: {100 * np.mean([r['hit_rate'] for r in real]):.0f}% (14 fotoğraf, 100 baloncuk).", ""]
    open(f"{OUT}/stage5_results.md", "w").write("\n".join(L))
    print("   stage5_results.md")


def main():
    photos = sorted(glob.glob("data/photos/*.jpg"))
    print("Deney 1: ileri / ters eşleme ...")
    holes = exp_holes(); write_csv("stage5_holes.csv", holes)
    print("Deney 2: süre ...")
    timing = exp_timing(); write_csv("stage5_timing.csv", timing)
    print("Deney 3: gerçek fotoğraflar ...")
    real, store = exp_real(photos); write_csv("stage5_real.csv", real)
    print("Tanı: köşe oynatma ...")
    refine = exp_refine(store); write_csv("stage5_refine.csv", refine)
    write_results(holes, timing, real, refine)
    print("şekiller:")
    fig1_overlay(real, store); fig2_maps(); fig3_holes(store)


if __name__ == "__main__":
    main()
