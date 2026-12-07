"""Aşama 6 deneyleri (#22 bilinear interpolasyon): en yakın komşu / bilinear / ön küçültme karşılaştırması.

Çalıştırma (proje klasöründen):  python -m src.experiments_stage6      (~1-2 dk)
Çıktılar: outputs/stage6_*.csv, outputs/stage6_fig*.png (altyazılı), outputs/stage6_results.md

İki deney:
  A) SENTETİK, GERÇEK REFERANSLI: kusursuz düz şablon (data/template_filled.png) bilinen homografiyle "fotoğrafa" çevrilir
     (kamera piksel alanını taklit eden alt örneklemeyle), sonra köşeler bilinerek geri düzleştirilir ve şablonla karşılaştırılır.
  B) GERÇEK FOTOĞRAFLAR (14): gerçek referans yok; referans = 4x4 alt örnekli (piksel alanı ortalaması) bilinear warp.
     Köşeler Aşama 2 kenar haritasından kaba bulunur (YALNIZCA demo; Roujina'nın #14–#16'sının yerine geçmez) —
     burada köşe doğruluğu değil, ÖRNEKLEME yöntemlerinin farkı ölçülür.
Warp kodu src/warp.py'den gelir (elle yazıldı). scipy kullanılmaz. matplotlib yalnızca çizim, PIL yalnızca dosya okuma içindir.
"""
import csv
import glob
import math
import os
import time

import numpy as np
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from . import config as C
from . import homography as Hm
from . import preprocess as P
from . import warp as W
from .experiments_stage2 import load_small
from .experiments_stage5 import PRESETS, PAPER, crude_paper_corners, bubble_centers

OUT = "outputs"
os.makedirs(OUT, exist_ok=True)
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, MUTED = "#191919", "#666666"


# --------------------------------------------------------------------------
# Ölçütler
# --------------------------------------------------------------------------
def mae(a, b):
    return float(np.abs(a - b).mean())


def psnr(a, b):
    mse = float(((a - b) ** 2).mean())
    return float("inf") if mse == 0 else 10.0 * math.log10(255.0 ** 2 / mse)


def box_blur(a, k=3):
    """k x k ortalama süzgeç (kenar kopyalamalı) — yalnızca TANI için: keskin şablonu kameranın ~1 piksellik yumuşatmasına yaklaştırır."""
    p = np.pad(a, k // 2, mode="edge"); o = np.zeros_like(a, dtype=np.float64)
    for dy in range(k):
        for dx in range(k):
            o += p[dy:dy + a.shape[0], dx:dx + a.shape[1]]
    return o / (k * k)


def sharpness(a):
    """Ortalama Sobel gradyan büyüklüğü (Aşama 2 kodu): yüksek = keskin, düşük = yumuşak."""
    from . import edges as E
    gx, gy = E.sobel_gradients(a)
    return float(np.hypot(gx, gy).mean())


_B = bubble_centers()


def bubble_means(flat, frac=0.6):
    """Her baloncuğun merkez diskindeki (yarıçap = frac·R) ortalama gri değeri: sonraki aşamanın (doluluk ölçümü) özelliği."""
    r = C.BUBBLE_R * frac
    ri = int(math.ceil(r)) + 1
    yy, xx = np.mgrid[-ri:ri + 1, -ri:ri + 1]
    disc = (xx ** 2 + yy ** 2) <= r * r
    out = []
    for cx, cy in _B:
        cx, cy = int(round(cx)), int(round(cy))
        win = flat[cy - ri:cy + ri + 1, cx - ri:cx + ri + 1]
        out.append(win[disc].mean())
    return np.array(out)


def bubble_mae(a, b):
    return float(np.abs(bubble_means(a) - bubble_means(b)).mean())


# --------------------------------------------------------------------------
# Deney A: sentetik, gerçek referanslı
# --------------------------------------------------------------------------
def render_photo(template, quad, pw, ph, ss, chunk_rows=128):
    """Şablonu bilinen bir homografiyle 'fotoğraf'a çevirir: her foto pikseli ss x ss alt örnekle alınıp ortalanır
    (kamera sensörünün piksel alanını ortalamasını taklit eder). Şablon dışı = beyaz kâğıt (255).
    Kâğıt köşeleri: quad (foto) <-> a4_paper_corners_in_sheet (şablon)."""
    H = Hm.compute_homography(quad, PAPER)                           # foto -> şablon
    offs = (np.arange(ss) + 0.5) / ss - 0.5
    photo = np.zeros((ph, pw))
    gx = np.arange(pw, dtype=np.float64)
    for r0 in range(0, ph, chunk_rows):
        r1 = min(ph, r0 + chunk_rows)
        gy = np.arange(r0, r1, dtype=np.float64)
        X, Y = np.meshgrid(gx, gy)
        acc = np.zeros(X.shape)
        for sy in offs:
            for sx in offs:
                q = Hm.apply_homography(H, np.c_[(X + sx).ravel(), (Y + sy).ravel()])
                v = W.bilinear_sample(template, q[:, 0].reshape(X.shape), q[:, 1].reshape(X.shape), fill=255.0)
                acc += v
        photo[r0:r1] = acc / (ss * ss)
    return photo


def exp_synthetic():
    template = np.asarray(Image.open("data/template_filled.png").convert("L"), dtype=np.float64)
    tblur = box_blur(template, 3)
    rows = []
    for scale_name, k, ss in (("960x1280", 1.0, 3), ("1920x2560", 2.0, 2)):
        pw, ph = int(960 * k), int(1280 * k)
        for pname, quad in PRESETS.items():
            q = quad * k
            photo = render_photo(template, q, pw, ph, ss)
            for method in ("nearest", "bilinear"):
                t = time.time()
                flat = W.warp_perspective(photo, q, interpolation=method, prefilter=None)
                dt = time.time() - t
                rows.append(dict(photo_scale=scale_name, preset=pname, method=method, mae=mae(flat, template),
                                 psnr=psnr(flat, template), bubble_mae=bubble_mae(flat, template), seconds=dt,
                                 mae_blur3=mae(flat, tblur), sharp=sharpness(flat)))
    return rows, template


# --------------------------------------------------------------------------
# Deney B: gerçek fotoğraflar, referans = 4x4 alt örnekli bilinear
# --------------------------------------------------------------------------
def native_corners(path):
    """Kaba köşeler küçültülmüş (<=640 px) görüntüde bulunur; yerel çözünürlüğe geri ölçeklenir (blok merkezi düzeltmesiyle)."""
    native = P.load_gray(path)
    k = max(1, math.ceil(max(native.shape) / 640))
    small = load_small(path)
    c = crude_paper_corners(small) * k + (k - 1) / 2.0
    return native, c, k


def exp_real(photos):
    rows, store = [], {}
    for p in photos:
        name = os.path.basename(p)[:-4]
        native, c, _ = native_corners(p)
        t = time.time(); ref = W.warp_perspective(native, c, prefilter=None, supersample=4); t_ref = time.time() - t
        res = {}
        for label, kw in (("nearest", dict(interpolation="nearest", prefilter=None)),
                          ("bilinear", dict(interpolation="bilinear", prefilter=None)),
                          ("bilinear + ön küçültme", dict(interpolation="bilinear", prefilter="auto"))):
            t = time.time(); flat = W.warp_perspective(native, c, **kw); dt = time.time() - t
            res[label] = flat
            rows.append(dict(photo=name, native=f"{native.shape[1]}x{native.shape[0]}", method=label,
                             mae_vs_ref=mae(flat, ref), bubble_mae_vs_ref=bubble_mae(flat, ref), seconds=dt))
        H = Hm.compute_homography(c, PAPER)
        rows.append(dict(photo=name, native=f"{native.shape[1]}x{native.shape[0]}", method="referans (4x4 alt örnek)",
                         mae_vs_ref=0.0, bubble_mae_vs_ref=0.0, seconds=t_ref))
        store[name] = dict(native_shape=native.shape, corners=c, ref=ref, res=res, k=W.choose_prefilter_factor(H))
    return rows, store


# ==========================================================================
# Şekiller
# ==========================================================================
def save(fig, name, cap):
    fig.text(0.5, 0.0, cap, ha="center", va="top", fontsize=8, color=INK, wrap=True)
    fig.savefig(f"{OUT}/{name}", dpi=130, bbox_inches="tight")
    plt.close(fig)
    print("  ", name)


def fig1_all(store):
    names = list(store)
    fig, axs = plt.subplots(4, 4, figsize=(13, 17.4))
    for ax in axs.ravel():
        ax.axis("off")
    for ax, n in zip(axs.ravel(), names):
        flat = store[n]["res"]["bilinear + ön küçültme"]
        ax.imshow(flat, cmap="gray", vmin=0, vmax=255)
        ax.scatter(_B[:, 0], _B[:, 1], s=3, c=ORANGE, linewidths=0)
        ax.set_title(f"{n}  (ön küçültme k={store[n]['k']})", fontsize=8, color=INK)
    save(fig, "stage6_fig1_warped_all.png",
         "Şekil 1. 14 fotoğrafın düzleştirilmiş çıktısı (850×1100; bilinear, otomatik ön küçültme). Turuncu noktalar config.bubble_center'ın 100 baloncuk merkezi. "
         "Köşeler kaba demo yöntemiyle bulunduğu için bazı sayfalarda birkaç piksellik kayma görülür; bu, Roujina'nın köşe bulucusuyla giderilecek (Aşama 4: köşe hatası ≈ baloncuk kayması).")


def fig2_zoom(store, name="sheetA_flat"):
    s = store[name]
    sl = (slice(255, 395), slice(150, 440))
    ref = s["ref"]
    cols = [("en yakın komşu", s["res"]["nearest"]), ("bilinear", s["res"]["bilinear"]),
            ("bilinear + ön küçültme", s["res"]["bilinear + ön küçültme"]), ("referans (4×4 alt örnek)", ref)]
    fig, axs = plt.subplots(2, 4, figsize=(15, 4.4))
    for j, (t, im) in enumerate(cols):
        axs[0, j].imshow(im[sl], cmap="gray", vmin=0, vmax=255, interpolation="nearest")
        axs[0, j].set_title(f"{t}\nMAE={mae(im, ref):.2f}", fontsize=9, color=INK); axs[0, j].axis("off")
        axs[1, j].imshow(np.abs(im - ref)[sl], cmap="Blues", vmin=0, vmax=60, interpolation="nearest"); axs[1, j].axis("off")
        axs[1, j].set_title("|fark| (açık=0, koyu=60+)", fontsize=8, color=MUTED)
    save(fig, "stage6_fig2_interp_zoom.png",
         f"Şekil 2. Örnekleme yöntemlerinin yakın görünümü ({name}, 3024×4032 orijinal; 2 baloncuk satırı). Alt satır: referanstan mutlak fark. "
         "En yakın komşu halkaları tırtıklı ve kayık bırakır; bilinear daha düzgün; büyük fotoğrafta ön küçültme (blok ortalama) örtüşmeyi azaltır ve referansa en yakın sonucu verir.")


def grouped_bars(ax, groups, series, colors, ylabel, fmt="{:.2f}"):
    x = np.arange(len(groups)); w = 0.8 / len(series)
    ymax = max(max(v) for v in series.values())
    for i, (name, vals) in enumerate(series.items()):
        bars = ax.bar(x + (i - (len(series) - 1) / 2) * w, vals, w, color=colors[i], label=name)
        for b in bars:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + ymax * 0.01, fmt.format(b.get_height()), ha="center", fontsize=7, color=INK)
    ax.set_xticks(x); ax.set_xticklabels(groups, fontsize=8, color=MUTED)
    ax.set_ylabel(ylabel, color=MUTED); ax.set_ylim(0, ymax * 1.18)
    for sp in ("top", "right"): ax.spines[sp].set_visible(False)
    ax.legend(frameon=False, fontsize=8)


def fig3_accuracy(syn, real):
    fig, axs = plt.subplots(1, 3, figsize=(19, 4.8))
    groups = [f"{r['photo_scale'][:4]}\n{r['preset'].split(' ')[0]}" for r in syn if r["method"] == "nearest"]
    for ax, key, ttl in ((axs[0], "mae", "A1) sentetik: KESKİN şablona göre MAE"),
                         (axs[1], "mae_blur3", "A2) sentetik: 3×3 yumuşatılmış şablona göre MAE (tanı)")):
        series = {m: [r[key] for r in syn if r["method"] == m] for m in ("nearest", "bilinear")}
        grouped_bars(ax, groups, series, [BLUE, ORANGE], "gri seviye hatası (MAE)")
        ax.set_title(ttl, fontsize=9, color=INK)
    big = {"3024x4032"}
    methods = ["nearest", "bilinear", "bilinear + ön küçültme"]
    def avg(sel, m):
        return float(np.mean([r["mae_vs_ref"] for r in real if r["method"] == m and sel(r["native"])]))
    groups2 = ["3 orijinal (3024×4032)", "11 sıkıştırılmış (960×1280)"]
    series2 = {m: [avg(lambda n: n in big, m), avg(lambda n: n not in big, m)] for m in methods}
    grouped_bars(axs[2], groups2, series2, [BLUE, ORANGE, AQUA], "MAE (4×4 alt örnek referansa göre)")
    axs[2].set_title("B) gerçek fotoğraflar: referansa göre fark", fontsize=9, color=INK)
    save(fig, "stage6_fig3_accuracy.png",
         "Şekil 3. A1: keskin şablona göre bilinear, en yakın komşudan biraz DAHA YÜKSEK hata verir; çünkü fotoğraf zaten kamera ortalamasıyla yumuşaktır ve bilinear bir yumuşatma daha ekler (keskinlik: Tablo 1). "
         "A2: kameranın yumuşatmasına benzetilmiş (3×3) şablona göre bilinear çok daha iyidir (tanı amaçlı; 960 ölçeğinde anlamlı). "
         "B: gerçek fotoğraflarda 4×4 alt örnek (piksel alanı ortalaması) referansına bilinear 2–10 kat daha yakındır; referans bilinear tabanlı olduğundan bu karşılaştırma bilinear lehine hafif yanlıdır. Küçük fotoğrafta ön küçültme devreye girmez (k=1).")


# ==========================================================================
def write_csv(name, rows):
    with open(f"{OUT}/{name}", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


SHARP_T = 0.0


def write_results(syn, real):
    L = ["# Aşama 6 · Bilinear interpolasyon (#22) deney sonuçları (otomatik üretildi: `python -m src.experiments_stage6`)", ""]
    L += ["## Tablo 1 · Sentetik, gerçek referanslı (düzleştirilmiş çıktı ile kusursuz şablon karşılaştırması; köşeler kusursuz)", "",
          "| fotoğraf ölçeği | eğiklik | yöntem | MAE (keskin şablon) | PSNR (dB) | MAE (3×3 yumuşak şablon, tanı) | keskinlik (Sobel; şablon=%.1f) | baloncuk ort. hatası | süre (sn) |" % SHARP_T, "|---|---|---|---|---|---|---|---|---|"]
    for r in syn:
        L.append(f"| {r['photo_scale']} | {r['preset']} | {r['method']} | {r['mae']:.2f} | {r['psnr']:.1f} | {r['mae_blur3']:.2f} | {r['sharp']:.1f} | {r['bubble_mae']:.2f} | {r['seconds']:.3f} |")
    L += ["", "## Tablo 2 · Gerçek fotoğraflar: yöntem farkı (referans: 4×4 alt örnekli bilinear = piksel alanı ortalaması), grup ortalaması", "",
          "| grup | yöntem | MAE vs referans | baloncuk hatası vs referans | süre (sn) |", "|---|---|---|---|---|"]
    for grp, sel in (("3 orijinal (3024×4032)", lambda n: n == "3024x4032"), ("11 sıkıştırılmış (960×1280)", lambda n: n != "3024x4032")):
        for m in ("nearest", "bilinear", "bilinear + ön küçültme"):
            rr = [r for r in real if r["method"] == m and sel(r["native"])]
            L.append(f"| {grp} | {m} | {np.mean([r['mae_vs_ref'] for r in rr]):.2f} | {np.mean([r['bubble_mae_vs_ref'] for r in rr]):.2f} | {np.mean([r['seconds'] for r in rr]):.3f} |")
        rr = [r for r in real if r["method"].startswith("referans") and sel(r["native"])]
        L.append(f"| {grp} | referans (4×4 alt örnek) | 0 | 0 | {np.mean([r['seconds'] for r in rr]):.3f} |")
    L += ["", "## Tablo 3 · Fotoğraf bazında (MAE vs referans)", "",
          "| fotoğraf | boyut | nearest | bilinear | bilinear + ön küçültme |", "|---|---|---|---|---|"]
    for n in dict.fromkeys(r["photo"] for r in real):
        d = {r["method"]: r["mae_vs_ref"] for r in real if r["photo"] == n}
        nat = next(r["native"] for r in real if r["photo"] == n)
        L.append(f"| {n} | {nat} | {d['nearest']:.2f} | {d['bilinear']:.2f} | {d['bilinear + ön küçültme']:.2f} |")
    L.append("")
    open(f"{OUT}/stage6_results.md", "w").write("\n".join(L))
    print("   stage6_results.md")


def main():
    photos = sorted(glob.glob("data/photos/*.jpg"))
    print("Deney A: sentetik (gerçek referanslı) ...")
    global SHARP_T
    syn, tmpl = exp_synthetic(); write_csv("stage6_synthetic.csv", syn); SHARP_T = sharpness(tmpl)
    print("Deney B: gerçek fotoğraflar ...")
    real, store = exp_real(photos); write_csv("stage6_real.csv", real)
    write_results(syn, real)
    print("şekiller:")
    fig1_all(store); fig2_zoom(store); fig3_accuracy(syn, real)


if __name__ == "__main__":
    main()
