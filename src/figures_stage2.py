"""Kenar tespiti bölümünün şekilleri (altyazılı). Çalıştırma: python -m src.figures_stage2
Önce `python -m src.experiments_stage2` çalışmış olmalı, CSV'leri oradan okuyoruz.
matplotlib sadece çizim için; görüntü işleme kodu src/edges.py ve src/morphology.py'de.
"""
import csv
import glob
import os
from collections import defaultdict

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from . import config as C
from . import edges as E
from . import morphology as M
from . import preprocess as P
from .experiments_stage2 import OUT, load_small, edge_density, isolated_fraction, thick_fraction

BLUE, ORANGE = "#257de0", "#f47230"
INK, MUTED = "#191919", "#666666"


def final_edges(img):
    """Seçilen varsayılan zincir: blur -> Sobel -> NMS -> Otsu -> closing."""
    b, mag, thr = E.edge_map(img, sigma=C.EDGE_SIGMA, t=C.EDGE_THRESHOLD, relative=C.EDGE_THRESHOLD is not None,
                             nms=C.EDGE_NMS)
    if C.EDGE_CLOSING:
        b = M.closing(b, M.structuring_element(*C.EDGE_CLOSING))
    return b, mag, thr


def save(fig, name, cap):
    fig.text(0.5, 0.0, cap, ha="center", va="top", fontsize=8, color=INK, wrap=True)
    fig.savefig(f"{OUT}/{name}", dpi=130, bbox_inches="tight")
    plt.close(fig)
    print("  ", name)


def panel(ax, im, title, cmap="gray", **kw):
    ax.imshow(im, cmap=cmap, interpolation="antialiased", **kw)
    ax.set_title(title, fontsize=8, color=INK)
    ax.axis("off")


def fig1_pipeline(photo="sheetA_right_tilt"):
    img = load_small(f"data/photos/{photo}.jpg")
    blur = P.gaussian_blur(img, C.EDGE_SIGMA)
    gx, gy, mag, ang = E.sobel(blur)
    thr_b = E.threshold_edges(mag)
    thin, _, thr = E.edge_map(img, sigma=C.EDGE_SIGMA, nms=True)
    fin, _, _ = final_edges(img)
    hsv = matplotlib.colors.hsv_to_rgb(np.dstack([(ang + np.pi) / (2 * np.pi), np.ones_like(mag),
                                                   np.clip(mag / np.percentile(mag, 99), 0, 1)]))
    fig, axs = plt.subplots(2, 4, figsize=(13, 7.2))
    panel(axs[0, 0], img, "1) gray image", vmin=0, vmax=255)
    panel(axs[0, 1], blur, f"2) Gaussian blur σ={C.EDGE_SIGMA}", vmin=0, vmax=255)
    panel(axs[0, 2], np.abs(gx), "3) |Gx| (vertical edges)", vmax=np.percentile(np.abs(gx), 99))
    panel(axs[0, 3], np.abs(gy), "4) |Gy| (horizontal edges)", vmax=np.percentile(np.abs(gy), 99))
    panel(axs[1, 0], mag, "5) magnitude √(Gx²+Gy²)", vmax=np.percentile(mag, 99))
    panel(axs[1, 1], hsv, "6) direction (colour) × magnitude (brightness)", cmap=None)
    panel(axs[1, 2], thr_b, f"7) Otsu threshold (t={E.otsu_threshold(mag):.0f}), no NMS")
    panel(axs[1, 3], fin, "8) NMS + Otsu + closing (final map)")
    save(fig, "stage2_fig1_pipeline.png",
         f"Figure 1. Edge-detection chain ({photo}.jpg, longest side 640 px). Steps 3-4: Sobel Gx/Gy; 5: gradient magnitude; "
         "6: direction as colour (the gradient is perpendicular to the edge); 7: the Otsu threshold gives a thick band; 8: NMS thins the edge to 1 pixel and closing bridges small gaps.")


def fig2_sigma(photo="sheetB_shadow"):
    img = load_small(f"data/photos/{photo}.jpg")
    fig, axs = plt.subplots(1, 4, figsize=(14, 3.9))
    for ax, s in zip(axs, (0, 1, 1.5, 3)):
        b, _, _ = E.edge_map(img, sigma=s, nms=False)
        panel(ax, 1 - b, f"σ={s}  yoğunluk={edge_density(b):.3f}  kalınlık={thick_fraction(b):.2f}", vmin=0, vmax=1)
    save(fig, "stage2_fig2_sigma.png",
         f"Şekil 2. Blur σ etkisi ({photo}.jpg, Otsu, NMS yok). σ küçükse kâğıt dokusu ve baskı gürültüsü kenar sayılır; "
         "σ büyükse kenarlar kalınlaşır ve köşeler yuvarlanır. σ=1.5 ikisinin ortasıdır.")


def fig3_threshold(photo="sheetB_shadow"):
    img = load_small(f"data/photos/{photo}.jpg")
    g = P.gaussian_blur(img, C.EDGE_SIGMA)
    mag = E.sobel(g)[2]
    fig = plt.figure(figsize=(14, 6.4))
    gs = fig.add_gridspec(2, 5, height_ratios=[1, 0.8])
    configs = [("Otsu", None, False), ("sabit oran 0.10", 0.10, True), ("sabit oran 0.20", 0.20, True),
               ("sabit oran 0.30", 0.30, True), ("sabit oran 0.50", 0.50, True)]
    for i, (name, t, rel) in enumerate(configs):
        b = E.threshold_edges(mag, t, rel)
        ax = fig.add_subplot(gs[0, i]); panel(ax, 1 - b, f"{name}\nyoğunluk={b.mean():.3f}", vmin=0, vmax=1)
    ax = fig.add_subplot(gs[1, :])
    ax.hist(mag.ravel(), bins=200, color=BLUE)
    ax.set_yscale("log")
    ax.axvline(E.otsu_threshold(mag), color=ORANGE, lw=2)
    ax.text(E.otsu_threshold(mag) * 1.03, ax.get_ylim()[1] * 0.3, f"Otsu eşiği = {E.otsu_threshold(mag):.0f}",
            color=INK, fontsize=9)
    ax.set_xlabel("gradyan büyüklüğü", color=MUTED); ax.set_ylabel("piksel sayısı (log)", color=MUTED)
    for sp in ("top", "right"): ax.spines[sp].set_visible(False)
    save(fig, "stage2_fig3_threshold.png",
         f"Şekil 3. Eşik seçimi ({photo}.jpg). Üst: farklı eşiklerle kenar haritaları. Alt: büyüklük histogramı; piksellerin çoğu düz bölgededir "
         "(küçük değerler), kenarlar uzun kuyruktadır. Otsu iki yığını ayıran eşiği kendisi bulur; sabit oran ise ışığa göre değişir.")


def fig4_nms(photo="sheetA_flat"):
    img = load_small(f"data/photos/{photo}.jpg")
    h, w = img.shape
    sl = (slice(0, int(h * 0.35)), slice(0, int(w * 0.4)))                    # sol üst köşe
    fig, axs = plt.subplots(1, 3, figsize=(12.5, 4.4))
    panel(axs[0], img[sl], "gri (sol üst köşe)", vmin=0, vmax=255)
    for ax, nms, name in ((axs[1], False, "NMS yok"), (axs[2], True, "NMS var")):
        b, _, _ = E.edge_map(img, sigma=C.EDGE_SIGMA, nms=nms)
        panel(ax, 1 - b[sl], f"{name}: yoğunluk={edge_density(b):.3f}, kalınlık={thick_fraction(b):.2f}", vmin=0, vmax=1)
    save(fig, "stage2_fig4_nms.png",
         f"Şekil 4. Non-maximum suppression ({photo}.jpg, sol üst köşe büyütüldü). NMS olmadan kenar birkaç piksel kalın bant; "
         "NMS ile 1 piksel ince çizgi olur. İnce çizgi köşe bulmayı kolaylaştırır ama küçük kopukluklar oluşabilir (closing bunları kapatır).")


def fig5_morph(photo="sheetB_flat"):
    img = load_small(f"data/photos/{photo}.jpg")
    b0, _, _ = E.edge_map(img, sigma=1.0, nms=False)                       # gürültüye bilerek açık bıraktığımız ayar
    h, w = b0.shape
    sl = (slice(int(h * 0.30), int(h * 0.60)), slice(int(w * 0.15), int(w * 0.55)))
    sq3, cr3 = M.structuring_element("square", 3), M.structuring_element("cross", 3)
    variants = [("başlangıç (σ=1, Otsu)", b0), ("opening kare 3×3", M.opening(b0, sq3)),
                ("closing kare 3×3", M.closing(b0, sq3)), ("dilation kare 3×3", M.dilate(b0, sq3)),
                ("erosion kare 3×3", M.erode(b0, sq3)), ("closing + opening(artı)", M.opening(M.closing(b0, sq3), cr3))]
    fig, axs = plt.subplots(2, 3, figsize=(12.5, 7.2))
    for ax, (name, b) in zip(axs.ravel(), variants):
        panel(ax, 1 - b[sl], f"{name}\nyoğ.={edge_density(b):.3f} tek={isolated_fraction(b):.4f}", vmin=0, vmax=1)
    save(fig, "stage2_fig5_morphology.png",
         f"Şekil 5. Morfolojik operasyonlar ({photo}.jpg, orta bölge büyütüldü; tek = yalnız duran kenar pikseli oranı). Opening küçük lekeleri siler, "
         "closing çizgi kopukluklarını kapatır ama bitişik şekilleri birleştirir, dilation her şeyi şişirir, erosion ince çizgileri yok eder.")


def fig6_all():
    photos = sorted(glob.glob("data/photos/*.jpg"))
    fig, axs = plt.subplots(4, 7, figsize=(15, 11.5))
    for ax in axs.ravel(): ax.axis("off")
    for i, p in enumerate(photos):
        img = load_small(p); b, _, _ = final_edges(img)
        name = os.path.basename(p)[:-4]
        r, c = divmod(i, 7)
        panel(axs[r * 2 // 2 if False else (i // 7) * 2, c], img, name, vmin=0, vmax=255)
        panel(axs[(i // 7) * 2 + 1, c], 1 - b, f"kenar yoğ.={edge_density(b):.3f}", vmin=0, vmax=1)
    save(fig, "stage2_fig6_all_photos.png",
         "Şekil 6. 14 test fotoğrafında seçilen varsayılan zincir (σ=1.5, Sobel, NMS, Otsu, closing 3×3). Üstte gri görüntü, altında kenar haritası. "
         "Eğik, gölgeli ve düşük ışıklı fotoğraflarda da kâğıt çerçevesi görünür; kâğıt üstündeki baloncuklar iç gürültü olarak kalır (sonraki aşamada en büyük dış çerçeve seçilecek).")


def agg(rows, keys, vals):
    d = defaultdict(list)
    for r in rows:
        d[tuple(r[k] for k in keys)].append([float(r[v]) for v in vals])
    return {k: np.mean(v, axis=0) for k, v in d.items()}


def bars(ax, labels, a, b, la, lb, ylabel, ymax=1.12):
    x = np.arange(len(labels)); w = 0.38
    ba = ax.bar(x - w / 2, a, w, color=BLUE, label=la)
    bb = ax.bar(x + w / 2, b, w, color=ORANGE, label=lb)
    for bar in list(ba) + list(bb):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + ymax * 0.01, f"{bar.get_height():.2f}",
                ha="center", fontsize=7, color=INK)
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=8, color=MUTED); ax.set_ylabel(ylabel, color=MUTED)
    ax.set_ylim(0, ymax)
    for sp in ("top", "right"): ax.spines[sp].set_visible(False)
    ax.legend(frameon=False, fontsize=8)


def fig7_synthetic():
    g = list(csv.DictReader(open(f"{OUT}/stage2_synthetic_grid.csv", encoding="utf-8")))
    g = [r for r in g if r["case"] != "içerikli"]
    a = agg(g, ["sigma", "thr", "nms"], ["f1"])
    fig, axs = plt.subplots(1, 2, figsize=(13, 3.9))
    sig = ["0", "1", "1.5", "2", "3"]
    for ax, thr in zip(axs, ("Otsu", "rel 0.1")):
        bars(ax, [f"σ={s}" for s in sig], [a[(s, thr, "0")][0] for s in sig], [a[(s, thr, "1")][0] for s in sig],
             "NMS yok", "NMS var", "F1 (tolerans 2 px)")
        ax.set_title(f"eşik = {thr}", fontsize=9, color=INK)
    save(fig, "stage2_fig7_synthetic_f1.png",
         "Şekil 7. Sentetik kâğıt görüntülerinde (temiz, gürültülü, düşük kontrast; her biri 3 tohum; ortalama) kenar F1 skoru. "
         "Otsu her σ'da tutarlı; sabit oran 0.1 gürültüde çöker. NMS, büyük σ'nın yarattığı kalın banttan doğan precision kaybını giderir.")


def fig8_morph_scores():
    m = list(csv.DictReader(open(f"{OUT}/stage2_synthetic_morph.csv", encoding="utf-8")))
    a = agg(m, ["setting", "base", "variant"], ["precision", "gaps"])
    sname = [k for k in {r["setting"] for r in m} if k.startswith("gürültü")][0]
    variants = ["yok", "closing kare3", "closing kare5", "opening kare3", "dilation kare3"]
    fig, axs = plt.subplots(1, 2, figsize=(12, 3.9))
    bars(axs[0], variants, [a[(sname, "kalın", v)][0] for v in variants], [a[(sname, "ince/NMS", v)][0] for v in variants],
         "kalın harita (NMS yok)", "ince harita (NMS var)", "precision")
    axs[0].set_title("gürültüye açık ayar: sınıra uzak kenar piksellerini silme", fontsize=9, color=INK)
    plt.setp(axs[0].get_xticklabels(), rotation=15)
    ga = [a[(sname, "kalın", v)][1] for v in variants]; gb = [a[(sname, "ince/NMS", v)][1] for v in variants]
    bars(axs[1], variants, ga, gb, "kalın harita", "ince harita", "kopukluk sayısı", ymax=max(ga + gb) * 1.2 + 0.1)
    axs[1].set_title("sınır boyunca kalan kopukluk sayısı (ortalama; düşük iyi)", fontsize=9, color=INK)
    plt.setp(axs[1].get_xticklabels(), rotation=15)
    save(fig, "stage2_fig8_morph_scores.png",
         "Şekil 8. Morfolojinin sentetik, gürültüye açık kenar haritasındaki etkisi (12 görüntü ortalaması). Opening kalın haritada precision'ı 0.25'ten 0.97'ye çıkarır; "
         "closing ve dilation gürültüyü de şişirdiği için precision'ı düşürür; opening ince (1 piksel) haritada her şeyi sildiği için kullanılmaz.")


if __name__ == "__main__":
    print("şekiller:")
    fig1_pipeline(); fig2_sigma(); fig3_threshold(); fig4_nms(); fig5_morph(); fig6_all(); fig7_synthetic(); fig8_morph_scores()


def write_results_md():
    """CSV'lerden sonuç tablolarını outputs/stage2_results.md içine yazar."""
    L = ["# Aşama 2 · Deney sonuçları (otomatik üretildi: `python -m src.figures_stage2`)", ""]
    g = [r for r in csv.DictReader(open(f"{OUT}/stage2_synthetic_grid.csv", encoding="utf-8")) if r["case"] != "içerikli"]
    a = agg(g, ["sigma", "thr", "nms"], ["f1", "precision", "recall"])
    L += ["## Tablo 1 · Sentetik görüntüler: kenar F1 (temiz + gürültülü + düşük kontrast, 9 görüntü ortalaması, tolerans 2 px)", "",
          "| σ | eşik | F1 (NMS yok) | F1 (NMS var) | precision (NMS yok) | recall (NMS yok) |", "|---|---|---|---|---|---|"]
    for s in ["0", "1", "1.5", "2", "3"]:
        for thr in ["Otsu", "rel 0.1", "rel 0.2", "rel 0.3"]:
            n0, n1 = a[(s, thr, "0")], a[(s, thr, "1")]
            L.append(f"| {s} | {thr} | {n0[0]:.2f} | {n1[0]:.2f} | {n0[1]:.2f} | {n0[2]:.2f} |")
    m = list(csv.DictReader(open(f"{OUT}/stage2_synthetic_morph.csv", encoding="utf-8")))
    am = agg(m, ["setting", "base", "variant"], ["precision", "recall", "f1", "gaps", "isolated", "density"])
    for sname in sorted({r["setting"] for r in m}):
        L += ["", f"## Tablo 2 · Morfoloji (sentetik, {sname}; 12 görüntü ortalaması)", "",
              "| başlangıç haritası | işlem | precision | recall | F1 | sınırda kopukluk | tek kalan piksel oranı | yoğunluk |",
              "|---|---|---|---|---|---|---|---|"]
        for base in ("kalın", "ince/NMS"):
            for v in ["yok", "closing kare3", "closing disk5", "closing kare5", "closing kare9", "opening kare3",
                      "dilation kare3", "closing kare3 + opening cross3"]:
                x = am[(sname, base, v)]
                L.append(f"| {base} | {v} | {x[0]:.2f} | {x[1]:.2f} | {x[2]:.2f} | {x[3]:.2f} | {x[4]:.3f} | {x[5]:.3f} |")
    r = list(csv.DictReader(open(f"{OUT}/stage2_real_metrics.csv", encoding="utf-8")))
    ar = agg(r, ["sigma", "thr", "nms"], ["density", "isolated", "thick", "seconds"])
    L += ["", "## Tablo 3 · 14 gerçek fotoğraf (en uzun kenar ≤ 640 px), ortalama", "",
          "| σ | eşik | NMS | kenar yoğunluğu | tek kalan oranı | kalınlık göstergesi | süre (sn) |", "|---|---|---|---|---|---|---|"]
    for (s, thr, nms), x in ar.items():
        L.append(f"| {s} | {thr} | {'var' if nms == '1' else 'yok'} | {x[0]:.3f} | {x[1]:.4f} | {x[2]:.2f} | {x[3]:.3f} |")
    c = list(csv.DictReader(open(f"{OUT}/stage2_real_connectivity.csv", encoding="utf-8")))
    ac = agg(c, ["variant"], ["edge_px", "largest", "n_comp20"])
    L += ["", "## Tablo 4 · Gerçek fotoğraflarda kenar haritasının bağlantılılığı (σ=1.5, Otsu; 8-komşuluk bileşenleri)", "",
          "| varyant | kenar piksel sayısı | en büyük bileşen (px) | ≥20 px bileşen sayısı |", "|---|---|---|---|"]
    for (v,), x in ac.items():
        L.append(f"| {v} | {x[0]:.0f} | {x[1]:.0f} | {x[2]:.1f} |")
    rm = list(csv.DictReader(open(f"{OUT}/stage2_real_morph.csv", encoding="utf-8")))
    arm = agg(rm, ["variant"], ["density", "isolated", "thick", "seconds"])
    L += ["", "## Tablo 5 · Gerçek fotoğraflarda morfoloji (σ=1.5, Otsu, NMS yok başlangıç haritası)", "",
          "| işlem | yoğunluk | tek kalan oranı | kalınlık göstergesi | süre (sn) |", "|---|---|---|---|---|"]
    for (v,), x in arm.items():
        L.append(f"| {v} | {x[0]:.3f} | {x[1]:.4f} | {x[2]:.2f} | {x[3]:.4f} |")
    open(f"{OUT}/stage2_results.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("   stage2_results.md")


if __name__ == "__main__":
    write_results_md()
