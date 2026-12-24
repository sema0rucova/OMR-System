"""Kâğıt köşelerini bulma yöntemlerinin karşılaştırması.

Çalıştırma (proje klasöründen):  python -m src.experiments_stage3     (~1–2 dk)
Çıktılar: outputs/stage3_*.csv, outputs/stage3_fig*.png (altyazılı), outputs/stage3_results.md, outputs/flat_auto/*.png

Karşılaştırılan köşe yöntemleri (aynı 14 fotoğraf, aynı warp + hizalama ölçümü + okuma):
  A) kaba    : kenar haritasındaki uç noktalar (demolarda kullandığımız basit yöntem)
  B) zarf    : en büyük bileşen -> dışbükey zarf -> alanı en büyük 4 köşe
  C) çizgi   : B + dört kenara doğru uydur, kesiştir
  D) ince    : C + şablon halkalarıyla ince hizalama (register.py; nihai yöntem)
Ölçüt: hizalama kontrolü (şablona göre baloncuk kayması) ve cevap okuma doğruluğu (data/ground_truth.csv).
Not: yöntem seçimini ve eşikleri aynı 14 fotoğrafta yaptık, bağımsız bir test setimiz yok.
"""
import csv
import glob
import os
import time
import warnings

import numpy as np
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from . import alignment as A
from . import contours as K
from . import grade as G
from . import paper as PP
from . import preprocess as P
from . import register as R
from . import warp as W
from .homography import a4_paper_corners_in_sheet
from .experiments_stage6 import native_corners

warnings.filterwarnings("ignore", category=RuntimeWarning)
OUT = "outputs"
FLAT = f"{OUT}/flat_auto"
os.makedirs(FLAT, exist_ok=True)
BLUE, ORANGE, AQUA, RED = "#257de0", "#f47230", "#00b894", "#d63031"
INK, MUTED = "#191919", "#666666"
BLANK = np.asarray(Image.open("data/template_blank.png").convert("L"), dtype=np.float64)
GT = G.load_ground_truth()
METHODS = ["kaba (uç nokta)", "zarf dörtgeni", "zarf + çizgi uydurma", "zarf + çizgi + ince hizalama"]
METHOD_EN = {"kaba (uç nokta)": "coarse (extreme points)", "zarf dörtgeni": "hull quadrilateral", "zarf + çizgi uydurma": "hull + line fit", "zarf + çizgi + ince hizalama": "hull + line fit + fine registration"}   # açıklama (legend) etiketleri; CSV anahtarları olduğu gibi kalıyor
CEN = A.all_bubble_centers()
T_NOM = a4_paper_corners_in_sheet()


def evaluate(flat, truth):
    rep, off, ncc, edge = A.check_alignment(flat, BLANK)
    answers, statuses, matrix, binary = G.read_sheet(flat)
    ok, acc = G.compare_with_ground_truth(answers, truth)
    res = G.grade(answers, statuses)
    tr_res = G.grade(truth, [("blank" if t == "" else "multiple" if len(t) > 1 else "ok") for t in truth])
    return rep, acc, res["score"], tr_res["score"], off, ncc, edge, answers


def implied_corners(off, ncc, edge):
    """Ölçülen kaymayı afin modelle açıklayan "gerçek" kâğıt köşeleri (şablon koordinatında). Köşe hatası fotoğraftan fotoğrafa
    değişiyor ama baskı geometrisi (aynı çıktı) sabit; fotoğraflar arası standart sapma küçükse köşeler tutarlı demek."""
    ok = (ncc >= 0.35) & ~edge
    coef, _ = A.fit_affine_offsets(CEN, off, ok)
    return R.corrected_target(T_NOM, coef)


def run_all(photos):
    rows, store = [], {}
    for p in photos:
        name = os.path.basename(p)[:-4]
        gray = P.load_gray(p)
        t = time.time()
        d = PP.detect_paper(gray)
        t_find = time.time() - t
        _, crude, _ = native_corners(p)
        sets = {METHODS[0]: crude, METHODS[1]: d["corners_crude"], METHODS[2]: d["corners"], METHODS[3]: d["corners"]}
        store[name] = dict(gray_shape=gray.shape, d=d, crude=crude, implied={})
        for m, c in sets.items():
            t_reg = time.time()
            if m == METHODS[3]:
                flat, rinfo = R.refine_registration(gray, c, BLANK)
            else:
                flat = W.warp_perspective(gray, c, prefilter="auto")
            t_reg = time.time() - t_reg
            rep, acc, sc, tsc, off, ncc, edge, answers = evaluate(flat, GT[name])
            if m != METHODS[3]:
                store[name]["implied"][m] = implied_corners(off, ncc, edge)
            rows.append(dict(photo=name, method=m, mean_px=rep["mean_px"], frac_ok_3px=rep["frac_ok"],
                             frac_within_6px=rep["frac_near"], global_dx=rep["global_dx"], global_dy=rep["global_dy"],
                             affine_resid_px=rep["affine_resid_px"], aligned=int(rep["aligned"]),
                             read_acc=acc, score=sc, true_score=tsc, score_exact=int(sc == tsc),
                             find_seconds=t_find if m == METHODS[2] else float("nan"),
                             warp_seconds=t_reg))
            if m == METHODS[3]:
                A.save_gray(flat, f"{FLAT}/{name}_flat.png")
                store[name].update(flat=flat, off=off, ncc=ncc)
    return rows, store


def write_csv(rows, path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def consistency(store):
    """Her yöntem için fotoğraflar arası "gerçek köşe" standart sapması (px, 4 köşe ve 2 eksenin ortalaması)."""
    out = {}
    for m in METHODS[:3]:
        arr = np.array([s["implied"][m] for s in store.values()])      # (foto, 4, 2)
        out[m] = float(arr.std(axis=0).mean())
    return out


def summary(rows):
    out = []
    for m in METHODS:
        r = [x for x in rows if x["method"] == m]
        out.append(dict(method=m, mean_px=np.mean([x["mean_px"] for x in r]),
                        median_px=np.median([x["mean_px"] for x in r]),
                        aligned=sum(x["aligned"] for x in r), n=len(r),
                        frac_ok=np.mean([x["frac_ok_3px"] for x in r]),
                        acc=np.mean([x["read_acc"] for x in r]),
                        exact=sum(x["score_exact"] for x in r),
                        dx=np.mean([x["global_dx"] for x in r]), dy=np.mean([x["global_dy"] for x in r])))
    return out


# ==========================================================================
def save(fig, name, cap):
    fig.text(0.5, 0.0, cap, ha="center", va="top", fontsize=8, color=INK, wrap=True)
    fig.savefig(f"{OUT}/{name}", dpi=130, bbox_inches="tight")
    plt.close(fig)
    print("  ", name)


def panel(ax, im, title, cmap="gray", **kw):
    ax.imshow(im, cmap=cmap, interpolation="antialiased", **kw)
    ax.set_title(title, fontsize=8, color=INK)
    ax.axis("off")


def closed_poly(c):
    return np.vstack([c, c[:1]])


def fig1_pipeline(photo="sheetD_right_tilt"):
    gray = P.load_gray(f"data/photos/{photo}.jpg")
    d = PP.detect_paper(gray)
    small, lab = d["small"], d["labels"]
    rng = np.random.RandomState(3)
    colors = rng.rand(lab.max() + 1, 3) * 0.7 + 0.3
    colors[0] = 0
    sizes = K.component_sizes(lab, int(lab.max()))
    comp_img = colors[lab]
    comp_img[lab == d["component"]] = (1.0, 0.45, 0.1)
    fig, axs = plt.subplots(2, 4, figsize=(13, 7.4))
    panel(axs[0, 0], small, "1) gray\n(downscaled)", vmin=0, vmax=255)
    panel(axs[0, 1], d["edges"], "2) edge map\n(blur→Sobel→NMS→Otsu→closing)")
    panel(axs[0, 2], comp_img, f"3) connected components\n({int(lab.max())} parts; chosen one orange, {sizes[d['component']]} px)")
    ax = axs[0, 3]
    panel(ax, small, "4) convex hull (blue) and\nlargest quadrilateral (orange)", vmin=0, vmax=255)
    h = closed_poly(d["hull"])
    q = closed_poly(d["quad_small"])
    ax.plot(h[:, 0], h[:, 1], "-", color=BLUE, lw=1)
    ax.plot(q[:, 0], q[:, 1], "-", color=ORANGE, lw=1.6)
    ax.plot(d["hull"][:, 0], d["hull"][:, 1], ".", color=BLUE, ms=3)
    # 5) kenar piksellerine uydurduğumuz doğrular
    ax = axs[1, 0]
    panel(ax, np.zeros_like(small), "5) lines fitted to the 4 sides\n(white: chosen component)")
    pts = K.component_points(lab, d["component"])
    ax.plot(pts[:, 0], pts[:, 1], ",", color="white")
    cs = d["corners_small"]
    ax.plot(*closed_poly(cs).T, "-", color=AQUA, lw=1.4)
    ax.plot(*closed_poly(d["quad_small"]).T, "--", color=ORANGE, lw=1)
    # 6) köşeleri fotoğrafın üstüne çiz
    ax = axs[1, 1]
    panel(ax, small, "6) detected corners: TL, TR, BR, BL\n(green = line fit)", vmin=0, vmax=255)
    ax.plot(*closed_poly(cs).T, "-", color=AQUA, lw=1.2)
    for i, nm in enumerate(["TL", "TR", "BR", "BL"]):
        ax.plot(*cs[i], "o", color=AQUA, ms=5)
        ax.annotate(nm, cs[i], color=RED, fontsize=9, xytext=[(-16, 6), (6, 6), (6, -13), (-18, -13)][i], textcoords="offset points")   # etiketler köşe noktasına binmesin
    # 7) düzleştirilmiş sayfa
    flat = A.load_gray_png(f"{FLAT}/{photo}_flat.png")
    panel(axs[1, 2], flat, "7) rectified page with\nfine registration (850×1100)", vmin=0, vmax=255)
    rep, off, ncc, edge = A.check_alignment(flat, BLANK)
    ax = axs[1, 3]
    cen = A.all_bubble_centers()
    panel(ax, flat, f"8) offset from the template\n(arrows ×4); mean {rep['mean_px']:.1f} px", vmin=0, vmax=255)
    ax.quiver(cen[:, 0], cen[:, 1], off[:, 0] * 4, off[:, 1] * 4, angles="xy", scale_units="xy", scale=1, color=RED, width=0.003)
    fig.tight_layout()
    save(fig, "stage3_fig1_pipeline.png",
         f"Figure 1 - Finding the paper corners step by step ({photo}). 1-2: stages 1-2; 3: 8-connected component labelling; 4: hull by Andrew's monotone chain, "
         "then the largest-area 4-subset of the hull vertices; 5-6: intersection of the lines fitted along the sides; 7-8: result and offset from the template.")


def fig2_overlay(store):
    names = list(store)
    fig, axs = plt.subplots(3, 5, figsize=(14, 12))
    for ax, n in zip(axs.ravel(), names):
        s = store[n]
        d = s["d"]
        panel(ax, d["small"], n, vmin=0, vmax=255)
        k = d["scale"]
        crude_small = (s["crude"] - (k - 1) / 2.0) / k
        ax.plot(*closed_poly(crude_small).T, "--", color=ORANGE, lw=1)
        ax.plot(*closed_poly(d["corners_small"]).T, "-", color=AQUA, lw=1.2)
    for ax in axs.ravel()[len(names):]:
        ax.axis("off")
    fig.tight_layout()
    save(fig, "stage3_fig2_corners_all.png",
         "Figure 2 - Paper borders found on the 14 photographs. Orange dashed: coarse extreme-point method; green: hull + line fit. "
         "The difference is a few pixels; see the alignment measurement in Figure 3 to tell them apart.")


def fig3_compare(rows):
    names = sorted({r["photo"] for r in rows})
    fig, axs = plt.subplots(1, 2, figsize=(13, 4.4))
    w = 0.2
    cols = [ORANGE, BLUE, AQUA, INK]
    for j, m in enumerate(METHODS):
        v = [next(r for r in rows if r["photo"] == n and r["method"] == m)["mean_px"] for n in names]
        axs[0].bar(np.arange(len(names)) + (j - 1.5) * w, v, w, color=cols[j], label=METHOD_EN[m])
    axs[0].axhline(3, color=MUTED, ls=":", lw=1)
    axs[0].set_xlim(-0.7, len(names) + 0.6)
    axs[0].text(len(names) + 0.55, 3.1, "3 px", fontsize=7, color=MUTED, ha="right")   # çubukların sağındaki boşlukta
    axs[0].set_xticks(np.arange(len(names)))
    axs[0].set_xticklabels([n.replace("sheet", "") for n in names], rotation=60, ha="right", fontsize=7)
    axs[0].set_ylabel("mean bubble offset from the template (px)")
    axs[0].set_title("Alignment (low = good)", fontsize=9)
    axs[0].set_ylim(0, 11.5)                                                              # lejant için üstte boşluk
    axs[0].legend(fontsize=7, frameon=False, loc="upper center", ncol=2)
    for j, m in enumerate(METHODS):
        r = [x for x in rows if x["method"] == m]
        axs[1].scatter([x["global_dx"] for x in r], [x["global_dy"] for x in r], s=26, color=cols[j], label=METHOD_EN[m], alpha=0.85)
    axs[1].axhline(0, color=MUTED, lw=0.6)
    axs[1].axvline(0, color=MUTED, lw=0.6)
    axs[1].set_xlabel("median offset dx (px)")
    axs[1].set_ylabel("median offset dy (px)")
    axs[1].set_title("Systematic offset (one point per photograph)", fontsize=9)
    axs[1].set_aspect("equal")
    for a in axs:
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    save(fig, "stage3_fig3_alignment.png",
         "Figure 3 - Alignment of the four methods with the template (alignment measurement; low = good). Right: median (dx, dy) offset of each photograph. "
         "The corner methods (orange, blue, green) drift in the same direction (print geometry); fine registration removes it. "
         "Note: fine registration is corrected with the same measurement, so these bars are not independent evidence; the independent criterion is the answer-reading accuracy (Table 1).")


# ==========================================================================
def write_md(rows, summ, path, t_find, cons):
    L = ["# Aşama 3 sonuçları: kâğıt köşelerini bulma", "",
         "14 fotoğraf, aynı warp + hizalama ölçümü + cevap okuma. Yöntem seçimi aynı fotoğraflarda yapıldı (bağımsız test seti yok).", "",
         "## Tablo 1 — Yöntem karşılaştırması (14 fotoğraf)", "",
         "| Köşe yöntemi | ort. kayma (px) | medyan kayma (px) | hizalı (≤3 px, ≥%90 ≤6 px) | ≤3 px baloncuk oranı | okuma doğruluğu | tam puan |",
         "|---|---|---|---|---|---|---|"]
    for s in summ:
        L.append(f"| {s['method']} | {s['mean_px']:.2f} | {s['median_px']:.2f} | {s['aligned']}/{s['n']} | %{100 * s['frac_ok']:.0f} | "
                 f"%{100 * s['acc']:.1f} | {s['exact']}/{s['n']} |")
    L += ["", "Köşe tutarlılığı (aynı baskı geometrisi varsayımıyla): ölçülen kaymayı açıklayan 'gerçek kâğıt köşesi'nin fotoğraflar arası "
          "standart sapması (px; düşük = köşeler fotoğraftan fotoğrafa daha tutarlı): " +
          "; ".join(f"{m}: {v:.2f}" for m, v in cons.items()) + ".", "",
          f"Köşe bulma süresi (yük hariç): ortalama {np.mean(t_find):.2f} s, en yavaş {np.max(t_find):.2f} s.", "",
          "Sistematik kayma (14 fotoğrafın medyan dx, dy ortalaması): " +
          "; ".join(f"{s['method']}: ({s['dx']:+.2f}, {s['dy']:+.2f}) px" for s in summ), "",
          "## Tablo 2 — Fotoğraf bazında (nihai: zarf + çizgi + ince hizalama)", "",
          "| foto | ort. kayma (px) | ≤3 px oranı | dx | dy | hizalı | okuma | puan (doğru) |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        if r["method"] == METHODS[3]:
            L.append(f"| {r['photo']} | {r['mean_px']:.2f} | %{100 * r['frac_ok_3px']:.0f} | {r['global_dx']:+.2f} | {r['global_dy']:+.2f} | "
                     f"{'evet' if r['aligned'] else 'hayır'} | %{100 * r['read_acc']:.0f} | {r['score']} ({r['true_score']}) |")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


def main():
    photos = sorted(glob.glob("data/photos/*.jpg"))
    rows, store = run_all(photos)
    write_csv(rows, f"{OUT}/stage3_compare.csv")
    summ = summary(rows)
    t_find = [r["find_seconds"] for r in rows if r["method"] == METHODS[2]]
    cons = consistency(store)
    write_md(rows, summ, f"{OUT}/stage3_results.md", t_find, cons)
    print(cons)
    for s in summ:
        print(s)
    fig1_pipeline()
    fig2_overlay(store)
    fig3_compare(rows)


if __name__ == "__main__":
    main()
