"""Aşama 4 deneyleri: homografi doğruluğu, normalizasyon, köşe gürültüsüne duyarlılık, afin ile karşılaştırma.

Çalıştırma (proje klasöründen):  python -m src.experiments_stage4
Çıktılar: outputs/stage4_*.csv, outputs/stage4_fig*.png (altyazılı), outputs/stage4_results.md

Homografi kodu src/homography.py'den gelir (elle yazıldı). numpy.linalg yalnızca KOŞUL SAYISINI
raporlamak için analizde kullanılır (kodun kendisi kullanmaz). matplotlib yalnızca çizim içindir.
"""
import csv
import os
import time

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from . import config as C
from . import homography as Hm

OUT = "outputs"
os.makedirs(OUT, exist_ok=True)
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, MUTED = "#191919", "#666666"
BUBBLE_R = C.BUBBLE_R

# Gerçek test fotoğraflarına benzeyen üç eğiklik düzeyi (960x1280 fotoğrafta TL, TR, BR, BL)
PRESETS = {
    "düz (hafif dönük)": np.array([[150, 170], [810, 186], [796, 1120], [140, 1104]], float),
    "orta eğik": np.array([[190, 150], [770, 170], [850, 1130], [100, 1110]], float),
    "güçlü eğik": np.array([[300, 120], [720, 200], [900, 1150], [60, 1050]], float),
}
NOISES = [0.0, 0.5, 1.0, 2.0, 3.0, 5.0]


def all_bubble_centers():
    return np.array([C.bubble_center(q, o) for q in range(C.NUM_QUESTIONS) for o in range(len(C.OPTIONS))], float)


def true_h(quad):
    """Gerçek (kusursuz) düz -> foto homografisi."""
    return Hm.compute_homography(Hm.target_corners(), quad)


# --------------------------------------------------------------------------
# Deney 1: sayısal doğruluk, normalizasyon var/yok, iki fotoğraf ölçeği
# --------------------------------------------------------------------------
def rand_quad(rs, w, h):
    cx, cy = w / 2, h / 2
    return np.array([[cx + sx * rs.uniform(0.28, 0.42) * w, cy + sy * rs.uniform(0.28, 0.42) * h]
                     for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])


def exp_numerics(trials=300):
    rows = []
    tc = Hm.target_corners()
    for scale_name, (w, h) in {"960x1280": (960, 1280), "3024x4032": (3024, 4032)}.items():
        rs = np.random.RandomState(0)
        for norm in (False, True):
            err_c, err_i, conds = [], [], []
            for _ in range(trials):
                quad = rand_quad(rs, w, h)
                H = Hm.compute_homography(quad, tc, normalize=norm)
                err_c.append(Hm.reprojection_error(H, quad, tc).max())
                pts = tc[0] + rs.rand(40, 2) * tc[2]                    # sayfa içinden rastgele noktalar
                back = Hm.apply_homography(H, Hm.apply_homography(Hm.invert_homography(H), pts))
                err_i.append(np.abs(back - pts).max())
                # analiz: sistem matrisinin koşul sayısı (numpy yalnızca burada, sadece raporlamak için)
                if norm:
                    Ts, _ = Hm._normalization(quad); Td, _ = Hm._normalization(tc)
                    s = (np.c_[quad, np.ones(4)] @ Ts.T)[:, :2]; d = (np.c_[tc, np.ones(4)] @ Td.T)[:, :2]
                else:
                    s, d = quad, tc
                A, _ = Hm.build_dlt_system(s, d)
                conds.append(np.linalg.cond(A))
            rows.append(dict(photo_scale=scale_name, normalize=int(norm), corner_err_max=float(np.max(err_c)),
                             corner_err_mean=float(np.mean(err_c)), roundtrip_err_max=float(np.max(err_i)),
                             cond_median=float(np.median(conds))))
    return rows


# --------------------------------------------------------------------------
# Deney 2: köşe konumundaki hatanın düzleştirilmiş sayfadaki etkisi
# --------------------------------------------------------------------------
def exp_noise(trials=300):
    """Roujina'nın köşeleri σ_c piksel hatalı bulursa, baloncuk merkezleri düz sayfada kaç piksel kayar?
    Gerçek H: düz->foto (kusursuz köşelerden). Tahmin: gürültülü köşelerden foto->düz.
    Hata = |H_tahmin(H_gerçek(b)) - b|, b = 100 baloncuk merkezi (warp piksel birimi; baloncuk yarıçapı 12)."""
    B = all_bubble_centers()
    rows = []
    tc = Hm.target_corners()
    for pname, quad in PRESETS.items():
        Ht = true_h(quad)
        P = Hm.apply_homography(Ht, B)                                   # baloncukların fotoğraftaki yeri
        for sig in NOISES:
            rs = np.random.RandomState(42)
            errs = []
            for _ in range(trials):
                noisy = quad + rs.normal(0, sig, quad.shape)
                He = Hm.compute_homography(noisy, tc)
                e = np.sqrt(((Hm.apply_homography(He, P) - B) ** 2).sum(axis=1))
                errs.append(e)
            e = np.concatenate(errs)
            rows.append(dict(preset=pname, corner_sigma_px=sig, mean=float(e.mean()), p95=float(np.percentile(e, 95)),
                             max=float(e.max()), frac_over_half_radius=float((e > BUBBLE_R / 2).mean()),
                             frac_over_radius=float((e > BUBBLE_R).mean())))
    return rows


# --------------------------------------------------------------------------
# Deney 3: afin dönüşüm (alternatif) ve homografi, kusursuz köşelerle
# --------------------------------------------------------------------------
def affine_lsq(src, dst):
    """Afin dönüşüm, 4 köşenin hepsiyle en küçük kareler: (AᵀA) x = Aᵀ b normal denklemleri (6x6), elle çözücüyle.
    3 köşe yerine 4 köşe kullanıldığından hata köşelere dağılır (daha adil bir afin alternatifi)."""
    A = np.zeros((8, 6)); b = np.zeros(8)
    for i in range(4):
        x, y = src[i]
        A[2 * i] = [x, y, 1, 0, 0, 0]; A[2 * i + 1] = [0, 0, 0, x, y, 1]
        b[2 * i], b[2 * i + 1] = dst[i]
    h = Hm.solve_linear(A.T @ A, A.T @ b)
    return np.array([[h[0], h[1], h[2]], [h[3], h[4], h[5]], [0.0, 0.0, 1.0]])


def exp_affine():
    B = all_bubble_centers()
    tc = Hm.target_corners()
    rows = []
    for pname, quad in PRESETS.items():
        Ht = true_h(quad)
        P = Hm.apply_homography(Ht, B)
        Hh = Hm.compute_homography(quad, tc)
        Ha = Hm.compute_affine(quad, tc)                                  # TL, TR, BR ile (ilk 3 nokta)
        Hl = affine_lsq(quad, tc)
        eh = np.sqrt(((Hm.apply_homography(Hh, P) - B) ** 2).sum(axis=1))
        ea = np.sqrt(((Hm.apply_homography(Ha, P) - B) ** 2).sum(axis=1))
        el = np.sqrt(((Hm.apply_homography(Hl, P) - B) ** 2).sum(axis=1))
        rows.append(dict(preset=pname, homography_mean=float(eh.mean()), homography_max=float(eh.max()),
                         affine3_mean=float(ea.mean()), affine3_max=float(ea.max()),
                         affine3_frac_over_radius=float((ea > BUBBLE_R).mean()),
                         affine4_mean=float(el.mean()), affine4_max=float(el.max()),
                         affine4_frac_over_radius=float((el > BUBBLE_R).mean())))
    return rows


def exp_speed():
    tc = Hm.target_corners(); quad = PRESETS["orta eğik"]
    t = time.time()
    for _ in range(500):
        Hm.compute_homography(quad, tc)
    return (time.time() - t) / 500


def write_csv(name, rows):
    with open(f"{OUT}/{name}", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


# ==========================================================================
# Şekiller
# ==========================================================================
def save(fig, name, cap):
    fig.text(0.5, 0.0, cap, ha="center", va="top", fontsize=8, color=INK, wrap=True)
    fig.savefig(f"{OUT}/{name}", dpi=130, bbox_inches="tight")
    plt.close(fig)
    print("  ", name)


def fig1_concept():
    quad = PRESETS["güçlü eğik"]
    Ht = true_h(quad)
    B = all_bubble_centers()
    P = Hm.apply_homography(Ht, B)
    tc = Hm.target_corners()
    fig, axs = plt.subplots(1, 2, figsize=(11, 5.6))
    ax = axs[0]
    q = np.vstack([quad, quad[0]])
    ax.plot(q[:, 0], q[:, 1], color=INK, lw=1.5)
    ax.scatter(P[:, 0], P[:, 1], s=9, color=BLUE)
    for name, (x, y) in zip(("TL", "TR", "BR", "BL"), quad):
        ax.annotate(name, (x, y), textcoords="offset points", xytext=(-14 if name in ("TL", "BL") else 6, 4), fontsize=9)
    ax.set_xlim(0, 960); ax.set_ylim(1280, 0); ax.set_aspect("equal")
    ax.set_title("fotoğraf (960×1280): eğik kâğıt, 4 köşe + baloncuklar", fontsize=9, color=INK)
    ax = axs[1]
    r = np.vstack([tc, tc[0]])
    ax.plot(r[:, 0], r[:, 1], color=INK, lw=1.5)
    ax.scatter(B[:, 0], B[:, 1], s=9, color=BLUE)
    for name, (x, y) in zip(("TL", "TR", "BR", "BL"), tc):
        ax.annotate(name, (x, y), textcoords="offset points", xytext=(-14 if name in ("TL", "BL") else 6, 4), fontsize=9)
    ax.set_xlim(-60, 910); ax.set_ylim(1160, -60); ax.set_aspect("equal")
    ax.set_title(f"düz kâğıt ({C.WARP_W}×{C.WARP_H}): baloncuklar sabit ızgarada", fontsize=9, color=INK)
    for a in axs:
        a.tick_params(labelsize=7, colors=MUTED)
        for sp in ("top", "right"): a.spines[sp].set_visible(False)
    fig.subplots_adjust(wspace=0.18)
    save(fig, "stage4_fig1_concept.png",
         "Şekil 1. Homografi fikri. Solda fotoğrafta eğik duran kâğıt ve 100 baloncuğun fotoğraftaki yeri; sağda aynı kâğıt 850×1100 düz dikdörtgen olarak. "
         "4 köşe çiftinden (TL→TL, TR→TR, BR→BR, BL→BL) hesaplanan H matrisi, soldaki her noktayı sağdaki yerine götürür. Eğik çekimde paralel kenarlar paralel kalmaz.")


def fig2_noise(rows):
    fig, ax = plt.subplots(figsize=(8, 4.6))
    colors = {"düz (hafif dönük)": BLUE, "orta eğik": ORANGE, "güçlü eğik": AQUA}
    marks = {"düz (hafif dönük)": "o", "orta eğik": "s", "güçlü eğik": "^"}
    for p, c in colors.items():
        r = [x for x in rows if x["preset"] == p]
        xs = [x["corner_sigma_px"] for x in r]
        ax.plot(xs, [x["mean"] for x in r], color=c, marker=marks[p], lw=2, ms=6, label=p)
        ax.plot(xs, [x["p95"] for x in r], color=c, lw=1, ls="--")
    ax.axhline(BUBBLE_R, color=MUTED, lw=1)
    ax.text(5.0, BUBBLE_R + 0.3, f"baloncuk yarıçapı = {BUBBLE_R} px", fontsize=8, color=MUTED, ha="right")
    ax.set_xlabel("köşe konumu hatası σ (fotoğraf pikseli, 960×1280)", color=MUTED)
    ax.set_ylabel("baloncuk merkezi kayması (düz sayfa pikseli)", color=MUTED)
    ax.legend(frameon=False, fontsize=8, title="düz çizgi: ortalama · kesikli: %95", title_fontsize=8, loc="center left", bbox_to_anchor=(0.0, 0.72))
    for sp in ("top", "right"): ax.spines[sp].set_visible(False)
    save(fig, "stage4_fig2_noise.png",
         "Şekil 2. Köşe hatasının düz sayfadaki etkisi (her nokta 300 deneme × 100 baloncuk). Köşelerin her koordinatı σ piksel yanlışsa baloncuklar yaklaşık "
         "1.1–1.4 katı kadar kayar; hata eğiklikle az artar (düz ve orta eğik çizgileri üst üste biner). Roujina'nın köşeleri birkaç piksel içinde bulması gerekir: 5 px hata baloncuk yarıçapının (12 px) yaklaşık yarısına ulaşır.")


def fig3_affine():
    tc = Hm.target_corners()
    gx, gy = np.meshgrid(np.linspace(0, C.WARP_W - 1, 85), np.linspace(0, C.WARP_H - 1, 110))
    G = np.c_[gx.ravel(), gy.ravel()]
    fig, axs = plt.subplots(1, 3, figsize=(13, 4.8))
    maps, vmax = [], 0
    for pname, quad in PRESETS.items():
        P = Hm.apply_homography(true_h(quad), G)
        Hl = affine_lsq(quad, tc)
        e = np.sqrt(((Hm.apply_homography(Hl, P) - G) ** 2).sum(axis=1)).reshape(gx.shape)
        maps.append((pname, e)); vmax = max(vmax, e.max())
    for ax, (pname, e) in zip(axs, maps):
        im = ax.imshow(e, cmap="Blues", vmin=0, vmax=vmax, extent=(0, C.WARP_W, C.WARP_H, 0))
        ax.set_title(f"{pname}\nsayfa ort. {e.mean():.1f} px · en büyük {e.max():.1f} px", fontsize=9, color=INK)
        ax.tick_params(labelsize=7, colors=MUTED)
    cb = fig.colorbar(im, ax=axs, fraction=0.025, pad=0.02)
    cb.set_label("afin dönüşümün konum hatası (px)", color=MUTED, fontsize=8)
    save(fig, "stage4_fig3_affine_vs_homography.png",
         "Şekil 3. Alternatif: afin dönüşüm (4 köşeye en küçük karelerle uydurulmuş; paralelliği korur). Renk, KUSURSUZ köşelerle bile afinin düz sayfadaki konum hatasını gösterir "
         "(baloncuk yarıçapı 12 px). Eğiklik arttıkça hata köşelerde yüzlerce piksele çıkar; homografide aynı koşulda hata ~1e-13 px'tir (Tablo 3).")


def write_results(num, noise, aff, speed):
    L = ["# Aşama 4 · Homografi deney sonuçları (otomatik üretildi: `python -m src.experiments_stage4`)", ""]
    L += ["## Tablo 1 · Sayısal doğruluk (300 rastgele dörtgen; köşe hatası = H(köşe) − hedef, piksel)", "",
          "| fotoğraf ölçeği | normalizasyon | köşe hatası (en büyük) | köşe hatası (ort.) | gidiş-dönüş hatası (en büyük) | sistem koşul sayısı (medyan) |",
          "|---|---|---|---|---|---|"]
    for r in num:
        L.append(f"| {r['photo_scale']} | {'var' if r['normalize'] else 'yok'} | {r['corner_err_max']:.1e} | "
                 f"{r['corner_err_mean']:.1e} | {r['roundtrip_err_max']:.1e} | {r['cond_median']:.1e} |")
    L += ["", "## Tablo 2 · Köşe hatası → baloncuk merkezi kayması (düz sayfa pikseli; 300 deneme × 100 baloncuk)", "",
          "| eğiklik | köşe σ (px) | ort. kayma | %95 kayma | en büyük | kayma > yarıçap/2 (6 px) | kayma > yarıçap (12 px) |", "|---|---|---|---|---|---|---|"]
    for r in noise:
        L.append(f"| {r['preset']} | {r['corner_sigma_px']:g} | {r['mean']:.2f} | {r['p95']:.2f} | {r['max']:.2f} | "
                 f"{100 * r['frac_over_half_radius']:.1f}% | {100 * r['frac_over_radius']:.1f}% |")
    L += ["", "## Tablo 3 · Homografi (4 köşe) ve afin alternatifleri, kusursuz köşelerle konum hatası (düz sayfa pikseli, 100 baloncuk)", "",
          "| eğiklik | homografi ort. | homografi en büyük | afin-3 köşe ort. | afin-3 en büyük | afin-4 köşe (en küçük kare) ort. | afin-4 en büyük | afin-4: kayma > 12 px baloncuk |",
          "|---|---|---|---|---|---|---|---|"]
    for r in aff:
        L.append(f"| {r['preset']} | {r['homography_mean']:.1e} | {r['homography_max']:.1e} | {r['affine3_mean']:.1f} | "
                 f"{r['affine3_max']:.1f} | {r['affine4_mean']:.1f} | {r['affine4_max']:.1f} | {100 * r['affine4_frac_over_radius']:.0f}% |")
    L += ["", f"Süre: `compute_homography` ≈ {speed * 1e6:.0f} µs / çağrı.", ""]
    open(f"{OUT}/stage4_results.md", "w").write("\n".join(L))
    print("   stage4_results.md")


def main():
    print("Deney 1: sayısal doğruluk ...")
    num = exp_numerics(); write_csv("stage4_numerics.csv", num)
    print("Deney 2: köşe gürültüsü ...")
    noise = exp_noise(); write_csv("stage4_noise.csv", noise)
    print("Deney 3: afin ile karşılaştırma ...")
    aff = exp_affine(); write_csv("stage4_affine.csv", aff)
    speed = exp_speed()
    write_results(num, noise, aff, speed)
    print("şekiller:")
    fig1_concept(); fig2_noise(noise); fig3_affine()


if __name__ == "__main__":
    main()
