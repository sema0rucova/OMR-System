"""Aşama 7 deneyleri (#23): düzleştirilmiş görüntüyü kaydet + şablonla hizayı ölç.

Çalıştırma (proje klasöründen):  python -m src.experiments_stage7      (~1-2 dk)
Çıktılar: outputs/flat/<foto>_flat.png (850x1100), outputs/stage7_*.csv, outputs/stage7_fig*.png (altyazılı), outputs/stage7_results.md

A) DOĞRULAMA (sentetik): kusursuz şablondan bilinen homografiyle "fotoğraf" üretilir, köşelere bilinen hata eklenir;
   ölçülen kayma, geometriden hesaplanan GERÇEK kaymayla karşılaştırılır -> ölçüm aracının kendisi sınanır.
B) GERÇEK FOTOĞRAFLAR (14): kaba demo köşeleriyle (Aşama 2 uç noktaları; Roujina'nın #14–#16'sı yerine geçmez) düzleştir, kaydet, hizayı ölç.
Hazır görüntü işleme fonksiyonu yok; matplotlib yalnızca çizim, PIL yalnızca dosya okuma/yazma içindir.
"""
import csv
import glob
import warnings
import os
import time

import numpy as np
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from . import alignment as A
from . import config as C
from . import homography as Hm
from . import warp as W
from .experiments_stage5 import PRESETS, PAPER
from .experiments_stage6 import render_photo, native_corners

warnings.filterwarnings("ignore", category=RuntimeWarning)
OUT = "outputs"
FLAT_DIR = f"{OUT}/flat"
os.makedirs(FLAT_DIR, exist_ok=True)
BLUE, ORANGE, AQUA, RED = "#257de0", "#f47230", "#00b894", "#d63031"
INK, MUTED = "#191919", "#666666"
BLANK = np.asarray(Image.open("data/template_blank.png").convert("L"), dtype=np.float64)
TEMPLATE = np.asarray(Image.open("data/template_filled.png").convert("L"), dtype=np.float64)
CEN = A.all_bubble_centers()


# --------------------------------------------------------------------------
# A) Doğrulama
# --------------------------------------------------------------------------
def true_offsets(quad, quad_used):
    """Köşeler `quad` yerine `quad_used` verilince şablon baloncuğunun düz görüntüde GERÇEKTE göründüğü yer - beklenen yer.
    flat(x) = photo(Hd^-1 x) ve photo(p) şablonda H p'yi gösterir -> b şablon konumu x = Hd H^-1 b'de görünür."""
    H = Hm.compute_homography(quad, PAPER)
    Hd = Hm.compute_homography(quad_used, PAPER)
    pos = Hm.apply_homography(Hd, Hm.apply_homography(Hm.invert_homography(H), CEN))
    return pos - CEN


def exp_validation(sigmas=(0, 1, 2, 3, 5, 8), trials=4, seed=7):
    rng = np.random.default_rng(seed)
    rows = []
    for pname, quad in PRESETS.items():
        photo = render_photo(TEMPLATE, quad, 960, 1280, 2)
        for s in sigmas:
            for t in range(1 if s == 0 else trials):
                d = rng.normal(0, s, (4, 2)) if s else np.zeros((4, 2))
                used = quad + d
                flat = W.warp_perspective(photo, used, prefilter=None)
                rep, off, ncc, edge = A.check_alignment(flat, BLANK)
                tr = true_offsets(quad, used)
                ok = (ncc >= 0.35) & ~edge
                err = np.hypot(*(off[ok] - tr[ok]).T) if ok.any() else np.array([np.nan])
                rows.append(dict(preset=pname, corner_sigma=s, trial=t, true_mean_px=float(np.hypot(*tr.T).mean()),
                                 measured_mean_px=rep["mean_px"], measure_error_px=float(np.nanmean(err)),
                                 valid_frac=rep["valid_frac"], aligned=int(rep["aligned"]), affine_resid_px=rep["affine_resid_px"]))
    return rows


# --------------------------------------------------------------------------
# B) Gerçek fotoğraflar
# --------------------------------------------------------------------------
def exp_real(photos):
    rows, store = [], {}
    for p in photos:
        name = os.path.basename(p)[:-4]
        native, c, _ = native_corners(p)
        flat = W.warp_perspective(native, c, prefilter="auto")
        path = A.save_gray(flat, f"{FLAT_DIR}/{name}_flat.png")
        back = A.load_gray_png(path)                                     # kaydedilen dosyadan oku: kayıt sonrası da ölçülür
        t = time.time(); rep, off, ncc, edge = A.check_alignment(back, BLANK); dt = time.time() - t
        rows.append(dict(photo=name, saved=os.path.basename(path), mean_px=rep["mean_px"], max_px=rep["max_px"],
                         frac_ok_3px=rep["frac_ok"], frac_within_6px=rep["frac_near"], valid_frac=rep["valid_frac"],
                         median_ncc=rep["median_ncc"], global_dx=rep["global_dx"], global_dy=rep["global_dy"],
                         affine_resid_px=rep["affine_resid_px"], aligned=int(rep["aligned"]), seconds=dt))
        store[name] = dict(flat=back, off=off, ncc=ncc, edge=edge, rep=rep)
    return rows, store


# ==========================================================================
def save(fig, name, cap):
    fig.text(0.5, 0.0, cap, ha="center", va="top", fontsize=8, color=INK, wrap=True)
    fig.savefig(f"{OUT}/{name}", dpi=130, bbox_inches="tight")
    plt.close(fig)
    print("  ", name)


def fig1_fields(store):
    names = list(store)
    fig, axs = plt.subplots(4, 4, figsize=(13, 17.4))
    for ax in axs.ravel():
        ax.axis("off")
    for ax, n in zip(axs.ravel(), names):
        s = store[n]; ax.imshow(s["flat"], cmap="gray", vmin=0, vmax=255)
        ok = (s["ncc"] >= 0.35) & ~s["edge"]
        mag = np.hypot(*s["off"].T)
        ax.quiver(CEN[ok, 0], CEN[ok, 1], 4 * s["off"][ok, 0], 4 * s["off"][ok, 1], mag[ok], cmap="autumn_r", clim=(0, 15),
                  angles="xy", scale_units="xy", scale=1, width=0.004, headwidth=3.5)
        ax.scatter(CEN[~ok, 0], CEN[~ok, 1], s=8, c=BLUE, marker="x", linewidths=0.6)
        r = s["rep"]
        ax.set_title(f"{n}\nort. kayma {r['mean_px']:.1f} px · ≤6 px: %{100 * r['frac_near']:.0f} · {'HİZALI' if r['aligned'] else 'hizasız'}",
                     fontsize=8, color=INK)
    save(fig, "stage7_fig1_offset_fields.png",
         "Şekil 1. Her baloncuk için ölçülen kayma (gerçek konum − şablon konumu); oklar 4 kat büyütülmüştür, renk büyüklüğü gösterir (sarı=0, kırmızı=15 px). "
         "Mavi × = güvenilmeyen ölçüm. Tüm sayfada benzer yöne bakan oklar sistematik bir kaymayı (kayma/ölçek) gösterir; kaba demo köşeleri ve/veya baskı ölçeği kaynaklı olabilir, bu veriyle ayrılamadı. Roujina'nın köşeleriyle yeniden ölçülecek.")


def fig2_validation(val):
    fig, axs = plt.subplots(1, 2, figsize=(13, 4.6))
    sig = sorted(set(r["corner_sigma"] for r in val))
    for pn, col in zip(PRESETS, (BLUE, ORANGE, AQUA)):
        pts = [(r["true_mean_px"], r["measured_mean_px"]) for r in val if r["preset"] == pn and not np.isnan(r["measured_mean_px"])]
        axs[0].plot([a for a, _ in pts], [b for _, b in pts], "o", color=col, label=pn, markersize=4, alpha=0.8)
    mx = max(axs[0].get_xlim()[1], axs[0].get_ylim()[1]); axs[0].plot([0, mx], [0, mx], "--", color=MUTED, linewidth=1, label="mükemmel ölçüm")
    axs[0].set_xlabel("GERÇEK ortalama kayma (px, geometriden hesaplandı)", color=MUTED)
    axs[0].set_ylabel("ÖLÇÜLEN ortalama kayma (px)", color=MUTED); axs[0].legend(frameon=False, fontsize=8)
    axs[0].set_title("A1) ölçüm aracı doğru mu?", fontsize=9, color=INK)
    x = np.arange(len(sig)); w = 0.8 / 3
    for i, (pn, col) in enumerate(zip(PRESETS, (BLUE, ORANGE, AQUA))):
        v = [np.nanmean([r["measure_error_px"] for r in val if r["preset"] == pn and r["corner_sigma"] == s and not np.isnan(r["measured_mean_px"])] or [np.nan]) for s in sig]
        axs[1].bar(x + (i - 1) * w, v, w, color=col, label=pn)
    axs[1].set_xticks(x); axs[1].set_xticklabels([f"σ={s}" for s in sig], fontsize=8, color=MUTED)
    axs[1].set_ylabel("ölçüm hatası (px): |ölçülen − gerçek| baloncuk ort.", color=MUTED); axs[1].set_title("A2) ölçüm hatası (köşe hatası σ'ya göre)", fontsize=9, color=INK)
    axs[1].legend(frameon=False, fontsize=8)
    for ax in axs:
        for sp in ("top", "right"): ax.spines[sp].set_visible(False)
    save(fig, "stage7_fig2_validation.png",
         "Şekil 2. Ölçüm aracının doğrulaması (sentetik, köşelere bilinen rastgele hata σ px eklendi; her σ için 4 deneme). Sol: her nokta bir deneme; ölçülen kayma geometriden hesaplanan gerçek kaymayla "
         "çakışıyor (kesikli çizgi = mükemmel). Sapan birkaç nokta, kaymanın ±14 px arama aralığını aşıp bazı baloncukların ölçülemediği (alt tarafa yanlı) denemelerdir; hiç ölçülemeyen denemeler çizilmedi. "
         "Sağ: ölçülebilen denemelerde baloncuk başına ölçüm hatası ≈ 0.03–0.06 px (alt piksel).")


def fig3_zoom(store, rows):
    order = sorted(rows, key=lambda r: r["mean_px"])
    pick = [order[0]["photo"], order[len(order) // 2]["photo"], order[-1]["photo"]]
    fig, axs = plt.subplots(1, 3, figsize=(16, 5.2))
    th = np.linspace(0, 2 * np.pi, 100)
    for ax, n in zip(axs, pick):
        s = store[n]
        ax.imshow(s["flat"], cmap="gray", vmin=0, vmax=255, interpolation="nearest")
        for cx, cy in CEN:
            ax.plot(cx + C.BUBBLE_R * np.cos(th), cy + C.BUBBLE_R * np.sin(th), color=ORANGE, linewidth=0.7)
        ax.set_xlim(120, 420); ax.set_ylim(520, 330); ax.axis("off")
        ax.set_title(f"{n}: ort. kayma {s['rep']['mean_px']:.1f} px", fontsize=9, color=INK)
    save(fig, "stage7_fig3_zoom_overlay.png",
         "Şekil 3. Şablonun beklenen baloncuk halkaları (turuncu daire, yarıçap 12 px) düzleştirilmiş görüntünün üstünde; soldan sağa: en iyi, ortanca ve en kötü hizalı fotoğraf. "
         "Turuncu daire siyah halkayla çakışıyorsa hizalama doğrudur; kayma büyüdükçe daire halkanın dışına çıkar.")


def write_csv(name, rows):
    with open(f"{OUT}/{name}", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def write_results(val, real):
    L = ["# Aşama 7 · Düz görüntüyü kaydet ve şablonla hizayı kontrol et (#23) deney sonuçları (otomatik üretildi: `python -m src.experiments_stage7`)", ""]
    L += ["## Tablo 1 · Doğrulama: köşe hatası σ → ölçülen / gerçek kayma (sentetik; 3 eğiklik × denemeler ortalaması)", "",
          "| köşe hatası σ (px) | gerçek ort. kayma (px) | ölçülen ort. kayma (px) | ölçüm hatası (px) | geçerli baloncuk | 'hizalı' oranı | ölçülemeyen deneme (kayma > ±14 px) |", "|---|---|---|---|---|---|---|"]
    for s in sorted(set(r["corner_sigma"] for r in val)):
        rr = [r for r in val if r["corner_sigma"] == s]
        bad = sum(1 for r in rr if np.isnan(r["measured_mean_px"]))
        good = [r for r in rr if not np.isnan(r["measured_mean_px"])]
        L.append(f"| {s} | {np.mean([r['true_mean_px'] for r in good]):.2f} | {np.mean([r['measured_mean_px'] for r in good]):.2f} | "
                 f"{np.nanmean([r['measure_error_px'] for r in good]):.2f} | %{100 * np.mean([r['valid_frac'] for r in rr]):.0f} | %{100 * np.mean([r['aligned'] for r in rr]):.0f} | {bad}/{len(rr)} |")
    L += ["", "## Tablo 2 · Gerçek fotoğraflar (kaba demo köşeleri; düz görüntü kaydedildi: `outputs/flat/<foto>_flat.png`)", "",
          "| fotoğraf | ort. kayma (px) | ≤3 px oranı | ≤6 px oranı | geçerli baloncuk | global (dx, dy) | afin düzeltme sonrası kalan (px) | hizalı mı |", "|---|---|---|---|---|---|---|---|"]
    for r in real:
        L.append(f"| {r['photo']} | {r['mean_px']:.1f} | %{100 * r['frac_ok_3px']:.0f} | %{100 * r['frac_within_6px']:.0f} | %{100 * r['valid_frac']:.0f} | "
                 f"({r['global_dx']:+.1f}, {r['global_dy']:+.1f}) | {r['affine_resid_px']:.1f} | {'evet' if r['aligned'] else 'hayır'} |")
    L += ["", f"Özet: {sum(r['aligned'] for r in real)}/{len(real)} fotoğraf 'hizalı'; ortalama kayma {np.nanmean([r['mean_px'] for r in real]):.1f} px; "
          f"afin düzeltme sonrası ortalama kalan {np.nanmean([r['affine_resid_px'] for r in real]):.1f} px. Ölçüm süresi ≈ {np.mean([r['seconds'] for r in real]):.1f} sn/foto.", ""]
    open(f"{OUT}/stage7_results.md", "w").write("\n".join(L))
    print("   stage7_results.md")


def main():
    photos = sorted(glob.glob("data/photos/*.jpg"))
    print("A) doğrulama (sentetik) ...")
    val = exp_validation(); write_csv("stage7_validation.csv", val)
    print("B) gerçek fotoğraflar: düzleştir, kaydet, hizayı ölç ...")
    real, store = exp_real(photos); write_csv("stage7_real.csv", real)
    write_results(val, real)
    print("şekiller:")
    fig1_fields(store); fig2_validation(val); fig3_zoom(store, real)


if __name__ == "__main__":
    main()
