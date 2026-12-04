"""Aşama 2 deneyleri: parametre seçimi + alternatiflerin karşılaştırması + nicel ölçümler.

Çalıştırma (proje klasöründen):   python -m src.experiments_stage2
Çıktılar:  outputs/stage2_*.png (altyazılı şekiller), outputs/stage2_metrics.csv,
           outputs/stage2_results.md (rapora konacak tablolar)

Kenar/morfoloji algoritmaları src/edges.py ve src/morphology.py'den gelir (elle yazıldı).
matplotlib yalnızca ŞEKİL ÇİZMEK için, PIL yalnızca sentetik test görüntüsü çizmek için kullanılır.
"""
import csv
import glob
import math
import os
import time

import numpy as np
from PIL import Image, ImageDraw
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from . import preprocess as P
from . import edges as E
from . import morphology as M

OUT = "outputs"
MAX_SIDE = 640            # deneylerde fotoğraflar en uzun kenarı ~640 piksel olacak şekilde küçültülür
os.makedirs(OUT, exist_ok=True)


# ==========================================================================
# Ölçütler
# ==========================================================================
def edge_density(b):
    """Kenar piksellerinin tüm piksellere oranı (çok yüksek = gürültü, çok düşük = kenar kaçırma)."""
    return float(b.mean())


def isolated_fraction(b):
    """Hiç 8-komşusu kenar olmayan (tek başına) kenar piksellerinin oranı = gürültü göstergesi."""
    se = M.structuring_element("square", 3)
    n = M.dilate(b, se).astype(np.int64)
    # komşu sayısı: 3x3 toplam - kendisi
    h, w = b.shape
    p = np.pad(b.astype(np.int64), 1)
    s = sum(p[1 + dy:1 + dy + h, 1 + dx:1 + dx + w] for dy in (-1, 0, 1) for dx in (-1, 0, 1)) - b
    tot = b.sum()
    return float(((b > 0) & (s == 0)).sum() / tot) if tot else 0.0


def thick_fraction(b):
    """3x3'lük dolu bloğun içinde kalan kenar pikselleri oranı = kenarın 'kalınlık' göstergesi.
    İnce (1-2 px) çizgide ~0; kalın bantta yüksek."""
    tot = b.sum()
    if not tot:
        return 0.0
    return float(M.erode(b, M.structuring_element("square", 3)).sum() / tot)


def border_scores(pred, gt, tol=2):
    """Sentetik test için: pred (tahmin) ile gt (gerçek sınır) karşılaştırması.
    tol piksel toleransıyla  precision / recall / F1  (kenar eşleştirme).
    Tolerans bölgesi morfolojideki elle yazdığımız dilation ile üretilir."""
    se = M.structuring_element("square", 2 * tol + 1)
    gt_zone = M.dilate(gt, se)
    pred_zone = M.dilate(pred, se)
    tp_p = ((pred > 0) & (gt_zone > 0)).sum()
    tp_r = ((gt > 0) & (pred_zone > 0)).sum()
    prec = tp_p / max(pred.sum(), 1)
    rec = tp_r / max(gt.sum(), 1)
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return float(prec), float(rec), float(f1)


def gap_count(pred, path_xy, tol=1):
    """Gerçek sınır boyunca sıralı noktalar (path_xy) üzerinde kaç tane KOPUKLUK var?
    Nokta, tol piksel içinde bir kenar pikseli varsa 'kapsanmış' sayılır;
    ardışık kapsanmamış noktalar tek bir kopukluk."""
    zone = M.dilate(pred, M.structuring_element("square", 2 * tol + 1))
    cov = np.array([zone[y, x] > 0 for x, y in path_xy])
    gaps = 0
    prev = True
    for c in cov:
        if not c and prev:
            gaps += 1
        prev = c
    return gaps, float(cov.mean())


# ==========================================================================
# Sentetik test görüntüsü (gerçek kenar konumu BİLİNİYOR)
# ==========================================================================
def make_synthetic(seed=0, w=480, h=360, content=False, shadow=True, noise=8.0, low_contrast=False,
                   weak_top=0.0):
    """Eğik duran bir 'kâğıt' (dörtgen) + koyu zemin + gürültü + yumuşak gölge.
    Döndürür: gri görüntü, gerçek sınır haritası (0/1), sınır boyunca sıralı noktalar."""
    rs = np.random.RandomState(seed)
    quad = [(70, 50), (410, 70), (390, 310), (50, 285)]
    mask_img = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask_img).polygon(quad, fill=255)
    mask = (np.asarray(mask_img) > 0)
    bg, paper = (120.0, 175.0) if low_contrast else (70.0, 225.0)
    img = np.where(mask, paper, bg)
    if content:                                           # kâğıdın üstünde balon/yazı benzeri koyu şekiller
        c = Image.fromarray(img.astype(np.uint8))
        d = ImageDraw.Draw(c)
        for i in range(12):
            for j in range(5):
                x, y = 110 + j * 52 + i * 1.5, 100 + i * 15
                d.ellipse([x, y, x + 20, y + 20], outline=int(paper - 150), width=2)
        img = np.asarray(c).astype(np.float64)
        img = np.where(mask, img, bg)
    if weak_top:                                          # üst kenarın bir kısmında zemin kâğıda yakın parlaklıkta
        yy, xx = np.mgrid[0:h, 0:w]                       # (parlak bir yansıma/ışık lekesi): kenar zayıflar, kopar
        patch = float(weak_top) * np.exp(-(((xx - 235) / 55.0) ** 2 + ((yy - 52) / 30.0) ** 2))
        img = img + np.where(mask, 0.0, patch)
    if shadow:                                            # soldan sağa yumuşak aydınlık değişimi
        xs = np.linspace(0.78, 1.05, w)[None, :]
        img = img * xs
    img = img + rs.normal(0, noise, img.shape)
    img = np.clip(img, 0, 255)
    # gerçek sınır: maskenin iç sınırı (kendisi 1, 4-komşularından biri 0)
    p = np.pad(mask, 1)
    inner = mask & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])
    # sıralı sınır noktaları: köşeler arası doğru parçaları boyunca örnekle
    path = []
    for k in range(4):
        (x0, y0), (x1, y1) = quad[k], quad[(k + 1) % 4]
        n = int(max(abs(x1 - x0), abs(y1 - y0)))
        for t in np.linspace(0, 1, n, endpoint=False):
            path.append((int(round(x0 + (x1 - x0) * t)), int(round(y0 + (y1 - y0) * t))))
    return img, inner.astype(np.uint8), path


# ==========================================================================
# Yardımcılar
# ==========================================================================
def load_small(path):
    return P.shrink(P.load_gray(path), MAX_SIDE)


def run_edges(img, sigma, thr, nms):
    """thr: 'otsu' | ('rel', oran) -> edge_map çağrısı"""
    if thr == "otsu":
        return E.edge_map(img, sigma=sigma, t=None, nms=nms)
    return E.edge_map(img, sigma=sigma, t=thr[1], relative=True, nms=nms)


def thr_name(thr):
    return "Otsu" if thr == "otsu" else f"rel {thr[1]:g}"


def save_fig(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=130, bbox_inches="tight")
    plt.close(fig)


def show(ax, im, title, cmap="gray", vmin=None, vmax=None):
    ax.imshow(im, cmap=cmap, vmin=vmin, vmax=vmax, interpolation="nearest")
    ax.set_title(title, fontsize=8)
    ax.axis("off")


def caption(fig, text):
    fig.text(0.5, -0.02, text, ha="center", va="top", fontsize=8, wrap=True)


# ==========================================================================
# Deney 1: sentetik, parametre taraması (sigma x eşik x NMS)
# ==========================================================================
SIGMAS = [0, 1, 1.5, 2, 3]
THRS = ["otsu", ("rel", 0.1), ("rel", 0.2), ("rel", 0.3)]


def exp_synthetic_grid():
    rows = []
    cases = {"temiz": dict(content=False, noise=8.0),
             "gürültülü": dict(content=False, noise=25.0),
             "içerikli": dict(content=True, noise=8.0),
             "düşük kontrast": dict(content=False, noise=12.0, low_contrast=True)}
    for cname, kw in cases.items():
        for seed in range(3):
            img, gt, path = make_synthetic(seed=seed, **kw)
            for s in SIGMAS:
                for thr in THRS:
                    for nms in (False, True):
                        b, _, _ = run_edges(img, s, thr, nms)
                        pr, rc, f1 = border_scores(b, gt)
                        rows.append(dict(case=cname, seed=seed, sigma=s, thr=thr_name(thr), nms=int(nms),
                                         precision=pr, recall=rc, f1=f1, isolated=isolated_fraction(b),
                                         thick=thick_fraction(b)))
    return rows


def mean_by(rows, keys, val):
    groups = {}
    for r in rows:
        groups.setdefault(tuple(r[k] for k in keys), []).append(r[val])
    return {k: float(np.mean(v)) for k, v in groups.items()}


# ==========================================================================
# Deney 2: sentetik, morfoloji (kopukluk kapatma / gürültü silme)
# ==========================================================================
MORPH_VARIANTS = {
    "yok": lambda b: b,
    "closing kare3": lambda b: M.closing(b, M.structuring_element("square", 3)),
    "closing disk5": lambda b: M.closing(b, M.structuring_element("disk", 5)),
    "closing kare5": lambda b: M.closing(b, M.structuring_element("square", 5)),
    "closing kare9": lambda b: M.closing(b, M.structuring_element("square", 9)),
    "opening kare3": lambda b: M.opening(b, M.structuring_element("square", 3)),
    "dilation kare3": lambda b: M.dilate(b, M.structuring_element("square", 3)),
    "closing kare3 + opening cross3": lambda b: M.opening(M.closing(b, M.structuring_element("square", 3)),
                                                          M.structuring_element("cross", 3)),
    "closing disk5 + opening cross3": lambda b: M.opening(M.closing(b, M.structuring_element("disk", 5)),
                                                          M.structuring_element("cross", 3)),
}


MORPH_SETTINGS = {
    # ad: (sigma, eşik, gürültü std) -> iyi ayarlı: kenar haritası zaten temiz; zayıf ayarlı: gürültüye açık
    "iyi ayarlı (σ=2, rel 0.3, gürültü 14)": (2, ("rel", 0.3), 14.0),
    "gürültüye açık (σ=1, rel 0.15, gürültü 30)": (1, ("rel", 0.15), 30.0),
}


def exp_synthetic_morph():
    """Kenar haritasında kopukluk/gürültü düzeltme testi.
    Zorlu görüntü: üst kenarın bir bölümünde ışık lekesi (kenar zayıf -> eşiklemede kopar) + gürültü.
    İki ayar (temiz / gürültüye açık) x iki başlangıç haritası (KALIN: NMS yok, İNCE: NMS var)."""
    rows = []
    for sname, (sigma, thr, noise) in MORPH_SETTINGS.items():
        for seed in range(12):
            amp = (95.0, 105.0, 115.0)[seed % 3]            # üç farklı zayıflık -> farklı kopukluk boyları
            img, gt, path = make_synthetic(seed=seed, content=False, noise=noise, weak_top=amp)
            for base_name, nms in (("kalın", False), ("ince/NMS", True)):
                b0, _, _ = run_edges(img, sigma, thr, nms)
                for name, f in MORPH_VARIANTS.items():
                    b = f(b0)
                    pr, rc, f1 = border_scores(b, gt)
                    gaps, cov = gap_count(b, path, tol=1)
                    rows.append(dict(setting=sname, base=base_name, variant=name, seed=seed, precision=pr,
                                     recall=rc, f1=f1, gaps=gaps, coverage=cov, isolated=isolated_fraction(b),
                                     thick=thick_fraction(b), density=edge_density(b)))
    return rows


def exp_real_morph(photos, sigma=1.5):
    """Gerçek fotoğraflarda: Otsu kenar haritasına (NMS'siz, σ=sigma) morfoloji varyantları uygula."""
    rows = []
    for p in photos:
        img = load_small(p)
        b0, _, _ = run_edges(img, sigma, "otsu", False)
        for name, f in MORPH_VARIANTS.items():
            t = time.time(); b = f(b0); dt = time.time() - t
            rows.append(dict(photo=os.path.basename(p), variant=name, density=edge_density(b),
                             isolated=isolated_fraction(b), thick=thick_fraction(b), seconds=dt))
    return rows


# ==========================================================================
# Deney 3: gerçek fotoğraflar (14 adet)
# ==========================================================================
def exp_real(photos, sigma, thr, nms):
    rows, maps = [], {}
    for p in photos:
        img = load_small(p)
        t = time.time()
        b, mag, used = run_edges(img, sigma, thr, nms)
        dt = time.time() - t
        rows.append(dict(photo=os.path.basename(p), sigma=sigma, thr=thr_name(thr), nms=int(nms),
                         density=edge_density(b), isolated=isolated_fraction(b), thick=thick_fraction(b),
                         seconds=dt, shape=f"{img.shape[1]}x{img.shape[0]}"))
        maps[os.path.basename(p)] = (img, b, mag)
    return rows, maps



# ==========================================================================
# Bağlantılılık ölçüsü (gerçek fotoğraflar): 8-komşuluklu bağlı bileşenler (elle yazılmış BFS)
# ==========================================================================
def component_sizes(b):
    from collections import deque
    h, w = b.shape
    seen = np.zeros((h, w), dtype=bool)
    sizes = []
    for y, x in zip(*np.nonzero(b)):
        if seen[y, x]:
            continue
        seen[y, x] = True
        q = deque([(y, x)]); n = 0
        while q:
            cy, cx = q.popleft(); n += 1
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < h and 0 <= nx < w and b[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True; q.append((ny, nx))
        sizes.append(n)
    return sorted(sizes, reverse=True)


def exp_real_connectivity(photos, sigma=1.5):
    """Kâğıt çerçevesi kopuk mu? Varyant başına: kenar piksel sayısı, en büyük bileşen (px), >=20 px bileşen sayısı."""
    variants = {
        "kalın (NMS yok)": (False, None),
        "ince (NMS), closing yok": (True, None),
        "ince (NMS) + closing kare 3": (True, ("square", 3)),
        "ince (NMS) + closing kare 5": (True, ("square", 5)),
    }
    rows = []
    for p in photos:
        img = load_small(p)
        for name, (nms, cl) in variants.items():
            b, _, _ = run_edges(img, sigma, "otsu", nms)
            if cl:
                b = M.closing(b, M.structuring_element(*cl))
            s = component_sizes(b)
            rows.append(dict(photo=os.path.basename(p), variant=name, edge_px=int(b.sum()), largest=s[0],
                             n_comp20=sum(1 for v in s if v >= 20)))
    return rows


def main():
    photos = sorted(glob.glob("data/photos/*.jpg"))
    log = []

    print("Deney 1: sentetik parametre taraması ...")
    g = exp_synthetic_grid()
    with open(f"{OUT}/stage2_synthetic_grid.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(g[0])); w.writeheader(); w.writerows(g)

    print("Deney 2: sentetik morfoloji ...")
    m = exp_synthetic_morph()
    with open(f"{OUT}/stage2_synthetic_morph.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(m[0])); w.writeheader(); w.writerows(m)

    r = exp_real_morph(photos)
    with open(f"{OUT}/stage2_real_morph.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(r[0])); w.writeheader(); w.writerows(r)

    c = exp_real_connectivity(photos)
    with open(f"{OUT}/stage2_real_connectivity.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(c[0])); w.writeheader(); w.writerows(c)

    print("Deney 3: gerçek fotoğraflar (sigma taraması) ...")
    real_rows = []
    for s in (0, 1, 1.5, 2, 3):
        r, _ = exp_real(photos, s, "otsu", False)
        real_rows += r
    for thr in THRS[1:]:
        r, _ = exp_real(photos, 2, thr, False)
        real_rows += r
    r, _ = exp_real(photos, 2, "otsu", True)
    real_rows += r
    with open(f"{OUT}/stage2_real_metrics.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(real_rows[0])); w.writeheader(); w.writerows(real_rows)
    print("kaydedildi: CSV'ler")
    return g, m, real_rows


if __name__ == "__main__":
    main()
