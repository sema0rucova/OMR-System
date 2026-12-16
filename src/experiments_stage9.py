"""Baştan sona doğruluk, parametre duyarlılığı ve zor durumlar (stres testleri) deneyleri.

Çalıştırma (proje klasöründen). Bölümler ayrı çalışıp CSV'ye yazıyor, `report` hepsini birleştiriyor:
    python -m src.experiments_stage9 e2e        # 14 fotoğraf, varsayılan ayarlarla uçtan uca            (~1 dk)
    python -m src.experiments_stage9 params     # σ / closing / NMS / eşik duyarlılığı                    (~6 dk)
    python -m src.experiments_stage9 stress     # sentetik bozulmalar (gürültü, bulanıklık, ışık, ...)    (~5 dk)
    python -m src.experiments_stage9 report     # outputs/stage9_results.md + şekiller
Not: parametre ayarını ve stres testlerini aynı 14 fotoğrafla yaptık; bağımsız test setimiz yok (raporda da yazıyor).
"""
import csv
import glob
import os
import sys
import time
import warnings

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from . import bubbles as Bu
from . import config as C
from . import grade as G
from . import main as M
from . import morphology as Mo
from . import paper as PP
from . import preprocess as P

warnings.filterwarnings("ignore", category=RuntimeWarning)
OUT = "outputs"
BLUE, ORANGE, AQUA, RED = "#257de0", "#f47230", "#00b894", "#d63031"
INK, MUTED = "#191919", "#666666"
PHOTOS = sorted(glob.glob("data/photos/*.jpg"))
GT = G.load_ground_truth()
REF = M.load_reference()


def name_of(p):
    return os.path.basename(p)[:-4]


def truth_grade(name):
    t = GT[name]
    return G.grade(t, [("blank" if x == "" else "multiple" if len(x) > 1 else "ok") for x in t])["score"]


def read_acc(res, name):
    ok, acc = G.compare_with_ground_truth(res["answers"], GT[name])
    return acc, int(res["grade"]["score"] == truth_grade(name))


def write_csv(rows, path):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def read_csv(path):
    with open(path) as f:
        return list(csv.DictReader(f))


# --- 1) Uçtan uca (varsayılan ayarlar) ---
def exp_e2e(method=None):
    method = method or C.BINARIZE_METHOD
    rows = []
    for p in PHOTOS:
        n = name_of(p)
        t = time.time()
        res = M.process_file(p, reference=REF, method=method)
        dt = time.time() - t
        acc, exact = read_acc(res, n)
        rows.append(dict(photo=n, size=f"{res['photo_shape'][1]}x{res['photo_shape'][0]}", read_acc=acc, score=res["grade"]["score"],
                         true_score=truth_grade(n), score_exact=exact, aligned=int(res["alignment"]["aligned"]),
                         mean_px=res["alignment"]["mean_px"], warnings=len(res["warnings"]), seconds=dt,
                         top_marked_min=float(res["matrix"].max(axis=1)[[s != Bu.BLANK for s in res["statuses"]]].min()),
                         unmarked_max=float(max(np.delete(res["matrix"][q], [C.OPTIONS.index(a) for a in res["answers"][q]]).max()
                                                for q in range(C.NUM_QUESTIONS))),
                         ))
        print("  e2e", n, f"acc={acc:.3f} score={res['grade']['score']} ({dt:.1f}s)")
    write_csv(rows, f"{OUT}/stage9_e2e{'' if method == C.BINARIZE_METHOD else '_' + method}.csv")
    return rows


# --- 2) Parametre duyarlılığı ---
EDGE_CONFIGS = [
    ("σ=1.0", dict(EDGE_SIGMA=1.0)), ("σ=1.5 (varsayılan)", dict()), ("σ=2.0", dict(EDGE_SIGMA=2.0)),
    ("σ=3.0", dict(EDGE_SIGMA=3.0)), ("σ=4.0", dict(EDGE_SIGMA=4.0)),
    ("closing yok", dict(EDGE_CLOSING=None)), ("closing kare 5", dict(EDGE_CLOSING=("square", 5))),
    ("closing disk 5", dict(EDGE_CLOSING=("disk", 5))), ("NMS kapalı", dict(EDGE_NMS=False)),
    ("eşik: max'ın %10'u", dict(EDGE_THRESHOLD=0.10)),
]


class patched:
    """config değerlerini geçici olarak değiştirir (paper.edge_image her çağrıda config'i okuyor)."""
    def __init__(self, **kw): self.kw, self.old = kw, {}
    def __enter__(self):
        for k, v in self.kw.items():
            self.old[k] = getattr(C, k); setattr(C, k, v)
    def __exit__(self, *a):
        for k, v in self.old.items(): setattr(C, k, v)


def exp_params(full=True):
    base = {}
    for p in PHOTOS:                                              # varsayılan köşeler (farkı ölçmek için referans)
        base[name_of(p)] = PP.find_paper_corners(P.load_gray(p))
    rows = []
    for label, kw in EDGE_CONFIGS:
        diffs, found, accs, exacts, secs = [], 0, [], 0, []
        for p in PHOTOS:
            n = name_of(p)
            gray = P.load_gray(p)
            with patched(**kw):
                try:
                    t = time.time(); c = PP.find_paper_corners(gray); secs.append(time.time() - t)
                except PP.PaperNotFound:
                    accs.append(0.0)
                    continue
            found += 1
            diffs.append(float(np.hypot(*(c - base[n]).T).max()))
            if full and kw:
                res = M.process_gray(gray, corners=c, reference=REF)
                a, e = read_acc(res, n)
                accs.append(a); exacts += e
        rows.append(dict(config=label, found=found, n=len(PHOTOS), max_corner_diff_px=max(diffs) if diffs else float("nan"),
                         mean_corner_diff_px=float(np.mean(diffs)) if diffs else float("nan"),
                         read_acc=float(np.mean(accs)) if accs else float("nan"), exact=exacts, find_seconds=float(np.mean(secs)) if secs else float("nan")))
        print("  params", rows[-1])
    write_csv(rows, f"{OUT}/stage9_params_edges.csv")
    return rows


def exp_threshold_sweep():
    """Düzleştirilmiş ve ince hizalanmış sayfalarda doluluk matrisleri sabit kalıyor; eşik, rel ve ikilileştirme yöntemi değişiyor."""
    mats, truths = {}, {}
    flats = {}
    for p in PHOTOS:
        n = name_of(p)
        res = M.process_file(p, reference=REF)
        mats[n] = res["matrix"]; truths[n] = GT[n]; flats[n] = res["flat"]
    rows = []
    for t in (0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
        for rel in (0.5, 0.7, 0.9):
            err = 0
            for n in mats:
                ans, _ = Bu.decide_all(mats[n], t, rel)
                err += sum("".join(sorted(a)) != x for a, x in zip(ans, truths[n]))
            rows.append(dict(t_fill=t, rel=rel, errors=err, acc=1 - err / (20 * len(mats))))
    write_csv(rows, f"{OUT}/stage9_threshold_sweep.csv")
    # işaretli ve işaretsiz şıkların oran dağılımı
    marked, unmarked = [], []
    for n, m in mats.items():
        for q in range(20):
            truth = set(GT[n][q])
            for o, L in enumerate(C.OPTIONS):
                (marked if L in truth else unmarked).append(m[q, o])
    dist = dict(marked_min=float(min(marked)), marked_p5=float(np.percentile(marked, 5)), unmarked_max=float(max(unmarked)),
                unmarked_p95=float(np.percentile(unmarked, 95)), n_marked=len(marked), n_unmarked=len(unmarked))
    # ikilileştirme yöntemleri (ince hizalanmış sayfalarda)
    meth = []
    for label, kw in (("otsu (cevap alanı)", dict(method="otsu")), ("yerel ortalama (61, c=0.15)", dict(method="adaptive")),
                      ("sabit 128", dict(method="fixed", t=128)), ("sabit 100", dict(method="fixed", t=100)),
                      ("sabit 160", dict(method="fixed", t=160))):
        err = 0
        for n, f in flats.items():
            ans, st, _, _ = G.read_sheet(f, **kw)
            err += sum("".join(sorted(a)) != x for a, x in zip(ans, truths[n]))
        meth.append(dict(method=label, errors=err, acc=1 - err / (20 * len(flats))))
    write_csv(meth, f"{OUT}/stage9_binarization.csv")
    return rows, dist, meth


# --- 3) Stres testleri (sentetik bozulma) ---
BASES = ["sheetD_flat", "sheetB_left_tilt", "sheetF_tilt_shadow"]


def rng_noise(img, sigma, seed=0):
    return np.clip(img + np.random.RandomState(seed).randn(*img.shape) * sigma, 0, 255)


def salt_pepper(img, frac, seed=0):
    r = np.random.RandomState(seed).rand(*img.shape)
    out = img.copy(); out[r < frac / 2] = 0; out[r > 1 - frac / 2] = 255
    return out


def shadow(img, strength):
    """Soldan sağa doğrusal gölge: çarpan 1'den (1-strength)'e iniyor."""
    h, w = img.shape
    return img * (1 - strength * np.linspace(0, 1, w))[None, :]


def occlude_corner(img, corner="br", frac=0.12):
    """Kâğıdın bir köşesini koyu bir dikdörtgenle (parmak ya da bir nesne gibi) kapatır. Dikdörtgen kâğıt köşesine denk gelen bölgeye konuyor."""
    h, w = img.shape
    out = img.copy()
    hh, ww = int(h * frac), int(w * frac)
    ys = slice(h - hh - int(h * 0.12), h - int(h * 0.12)) if "b" in corner else slice(int(h * 0.12), int(h * 0.12) + hh)
    xs = slice(w - ww - int(w * 0.12), w - int(w * 0.12)) if "r" in corner else slice(int(w * 0.12), int(w * 0.12) + ww)
    out[ys, xs] = 30
    return out


def crop_paper(img, frac=0.25):
    """Fotoğrafı üstten kırpar: kâğıdın üst kenarı ve iki üst köşesi kadraj dışında kalıyor (cevap alanı yerinde duruyor)."""
    h = img.shape[0]
    return img[int(h * frac):]


def downscale_to(img, side):
    return P.shrink(img, side) if max(img.shape) > side else img


def degradations():
    return [
        ("orijinal", lambda g: g),
        ("gürültü σ=10", lambda g: rng_noise(g, 10)), ("gürültü σ=25", lambda g: rng_noise(g, 25)), ("gürültü σ=50", lambda g: rng_noise(g, 50)),
        ("tuz-biber %5", lambda g: salt_pepper(g, 0.05)),
        ("bulanık σ=2", lambda g: P.gaussian_blur(g, 2.0)), ("bulanık σ=4", lambda g: P.gaussian_blur(g, 4.0)), ("bulanık σ=6", lambda g: P.gaussian_blur(g, 6.0)),
        ("karanlık ×0.5", lambda g: g * 0.5), ("karanlık ×0.25", lambda g: g * 0.25), ("karanlık ×0.12", lambda g: g * 0.12),
        ("parlak/soluk (kontrast ×0.4)", lambda g: 128 + (g - 128) * 0.4),
        ("gölge %50", lambda g: shadow(g, 0.5)), ("gölge %80", lambda g: shadow(g, 0.8)),
        ("düşük çözünürlük 480", lambda g: downscale_to(g, 480)), ("düşük çözünürlük 320", lambda g: downscale_to(g, 320)),
        ("düşük çözünürlük 200", lambda g: downscale_to(g, 200)),
        ("90° döndürülmüş", lambda g: np.rot90(g, 1).copy()), ("180° döndürülmüş", lambda g: np.rot90(g, 2).copy()),
        ("köşe kapalı (nesne)", lambda g: occlude_corner(g)),
        ("üst kenar kadraj dışı (%25 kırpma)", lambda g: crop_paper(g)),
        ("kâğıt yok (düz doku)", lambda g: rng_noise(np.full_like(g, 110.0), 12)),
    ]


def exp_stress(method=None):
    method = method or C.BINARIZE_METHOD
    rows = []
    for base in BASES:
        gray0 = P.load_gray(f"data/photos/{base}.jpg")
        for label, f in degradations():
            g = np.clip(f(gray0), 0, 255)
            t = time.time()
            status, acc, exact, note = "ok", float("nan"), 0, ""
            try:
                res = M.process_gray(g, reference=REF, method=method)
                acc, exact = read_acc(res, base)
                note = "; ".join(w[:60] for w in res["warnings"])
                if acc < 1.0:
                    status = "yanlış okuma"
            except PP.PaperNotFound as e:
                status, note = "kâğıt bulunamadı", str(e)[:80]
            except M.SheetMismatch as e:
                status, note = "şablon eşleşmedi", str(e)[:80]
            except Exception as e:                                  # beklenmeyen bir durum, raporda görünmeli
                status, note = "BEKLENMEYEN HATA", f"{type(e).__name__}: {e}"[:80]
            rows.append(dict(base=base, degradation=label, status=status, read_acc=acc, exact=exact, seconds=time.time() - t, note=note))
            print("  stress", base, label, status, f"{acc:.3f}" if acc == acc else "-")
    write_csv(rows, f"{OUT}/stage9_stress{'' if method == C.BINARIZE_METHOD else '_' + method}.csv")
    return rows


# --- 3b) Geometri taraması (sentetik: köşeler belli; gerçek fotoğraf yerine şablonun perspektifle "çekilmiş" hali) ---
def pose(width_top=1.0, rot_deg=0.0, fill=0.8, shape=(1280, 960)):
    """Kâğıt köşeleri: A4 oranında bir dörtgen, üst kenarı `width_top` oranında daraltılmış (güçlü perspektif) ve `rot_deg` kadar döndürülmüş.
    `fill`: döndürülmüş dörtgenin sınır kutusunun kadraja oranı (en büyük yönde); kâğıt hep kadrajın içinde kalıyor."""
    h, w = shape
    pw, ph = 1.0 / 1.414, 1.0
    c = np.array([[-pw / 2 * width_top, -ph / 2], [pw / 2 * width_top, -ph / 2], [pw / 2, ph / 2], [-pw / 2, ph / 2]])
    t = np.deg2rad(rot_deg)
    R = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])
    c = c @ R.T
    bw, bh = np.ptp(c[:, 0]), np.ptp(c[:, 1])
    c = c * fill * min(w / bw, h / bh)
    return c + np.array([w / 2, h / 2])


def exp_geometry(method=None):
    method = method or C.BINARIZE_METHOD
    from tests.synth import make_photo
    configs = ([("keystone", f"üst/alt genişlik = {r:.2f}", dict(width_top=r)) for r in (1.0, 0.85, 0.7, 0.55, 0.4)]
               + [("dönme", f"{a}°", dict(rot_deg=a)) for a in (0, 10, 20, 30, 45, 60, 90, 135, 180)]
               + [("kadraj", f"kâğıt kadrajın %{int(f * 100)}'i", dict(fill=f)) for f in (0.95, 0.6, 0.4, 0.3)])
    truth = M.G.grade  # noqa: F841 (sadece okunabilirlik için)
    rows = []
    from . import make_template as MT
    true_ans = ["" if a is None else "".join(sorted(a)) for a in MT.sample_answers()]
    for kind, label, kw in configs:
        corners = pose(**kw)
        g = make_photo(corners, shape=(1280, 960), noise=2.0)
        t = time.time()
        status, acc, err = "ok", float("nan"), float("nan")
        try:
            res = M.process_gray(g, reference=REF, method=method)
            acc = float(np.mean(["".join(sorted(a)) == b for a, b in zip(res["answers"], true_ans)]))
            if acc < 1.0:
                status = "yanlış okuma"
            # köşe hatası: bulunan köşelerle gerçek köşeler arasında (dönüş kaydırması hesaba katılıp en iyi eşleşme alınıyor)
            e = min(np.hypot(*(np.roll(res["corners"], r, axis=0) - corners).T).max() for r in range(4))
            err = float(e)
        except PP.PaperNotFound as e_:
            status = "kâğıt bulunamadı"
        except M.SheetMismatch as e_:
            status = "şablon eşleşmedi"
        rows.append(dict(kind=kind, setting=label, status=status, read_acc=acc, corner_err_px=err, seconds=time.time() - t))
        print("  geometry", kind, label, status, f"{acc:.2f}", f"{err:.2f}")
    write_csv(rows, f"{OUT}/stage9_geometry.csv")
    return rows


# --- 4) Rapor ---
def save(fig, name, cap):
    fig.text(0.5, 0.0, cap, ha="center", va="top", fontsize=8, color=INK, wrap=True)
    fig.savefig(f"{OUT}/{name}", dpi=130, bbox_inches="tight")
    plt.close(fig)
    print("  ", name)


def fig_stress(rows):
    labels = [d[0] for d in degradations()]
    cat = {"ok": 0, "yanlış okuma": 1, "kâğıt bulunamadı": 2, "şablon eşleşmedi": 2, "BEKLENMEYEN HATA": 3}
    en = {"orijinal": "original", "gürültü σ=10": "noise σ=10", "gürültü σ=25": "noise σ=25", "gürültü σ=50": "noise σ=50", "tuz-biber %5": "salt-and-pepper 5%",
          "bulanık σ=2": "blur σ=2", "bulanık σ=4": "blur σ=4", "bulanık σ=6": "blur σ=6", "karanlık ×0.5": "darkness ×0.5", "karanlık ×0.25": "darkness ×0.25",
          "karanlık ×0.12": "darkness ×0.12", "parlak/soluk (kontrast ×0.4)": "washed out (contrast ×0.4)", "gölge %50": "shadow 50%", "gölge %80": "shadow 80%",
          "düşük çözünürlük 480": "low resolution 480", "düşük çözünürlük 320": "low resolution 320", "düşük çözünürlük 200": "low resolution 200",
          "90° döndürülmüş": "rotated 90°", "180° döndürülmüş": "rotated 180°", "köşe kapalı (nesne)": "corner covered (object)",
          "üst kenar kadraj dışı (%25 kırpma)": "top edge out of frame (25% crop)", "kâğıt yok (düz doku)": "no paper (flat texture)"}
    fig, ax = plt.subplots(figsize=(7.2, 7.6))
    grid = np.zeros((len(labels), len(BASES)))
    txt = [["" for _ in BASES] for _ in labels]
    for r in rows:
        i, j = labels.index(r["degradation"]), BASES.index(r["base"])
        grid[i, j] = cat[r["status"]]
        a = float(r["read_acc"])
        txt[i][j] = f"{100 * a:.0f}%" if a == a else "error message"
    from matplotlib.colors import ListedColormap
    ax.imshow(grid, cmap=ListedColormap(["#d6f0e6", "#fde3c8", "#e1e1e1", "#f4b6b6"]), vmin=0, vmax=3, aspect="auto")
    for i in range(len(labels)):
        for j in range(len(BASES)):
            ax.text(j, i, txt[i][j], ha="center", va="center", fontsize=7, color=INK)
    ax.set_xticks(range(len(BASES))); ax.set_xticklabels([b.replace("sheet", "") for b in BASES], fontsize=8)
    ax.set_yticks(range(len(labels))); ax.set_yticklabels([en[l] for l in labels], fontsize=7.5)
    ax.xaxis.tick_top()
    for s in ax.spines.values(): s.set_visible(False)
    ax.set_title("Stress tests: reading accuracy (green = all questions correct; orange = wrong reading; grey = explicit error message)", fontsize=8, color=INK, pad=22)
    fig.tight_layout()
    save(fig, "stage9_fig1_stress.png",
         "Figure 1 - End-to-end result under synthetic degradations (3 photographs × 22 cases). Grey cell: the program gave a clear error instead of a wrong score (desired behaviour). "
         "An orange cell would be a silent misread, the most dangerous case.")


def fig_threshold(sweep):
    fig, ax = plt.subplots(figsize=(6.2, 3.8))
    for rel, c in ((0.5, ORANGE), (0.7, BLUE), (0.9, AQUA)):
        r = [x for x in sweep if abs(float(x["rel"]) - rel) < 1e-9]
        ax.plot([float(x["t_fill"]) for x in r], [100 * float(x["acc"]) for x in r], "-o", ms=3.5, color=c, label=f"rel = {rel}")
    ax.axvline(C.FILL_THRESHOLD, color=MUTED, ls=":", lw=1)
    ax.set_xlabel("fill threshold t_fill"); ax.set_ylabel("reading accuracy (%)"); ax.set_ylim(90, 100.5)
    ax.legend(fontsize=7, frameon=False); ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    save(fig, "stage9_fig2_threshold.png",
         "Figure 2 - Sensitivity to the fill threshold on finely registered pages (280 questions). Dotted line = chosen 0.40. The wide flat region shows the result is insensitive to the threshold.")


def write_report():
    e2e = read_csv(f"{OUT}/stage9_e2e.csv")
    params = read_csv(f"{OUT}/stage9_params_edges.csv")
    sweep = read_csv(f"{OUT}/stage9_threshold_sweep.csv")
    meth = read_csv(f"{OUT}/stage9_binarization.csv")
    stress = read_csv(f"{OUT}/stage9_stress.csv")
    L = ["# Aşama 9 sonuçları (#29–#31): uçtan uca doğruluk, parametre duyarlılığı, zor durumlar", "",
         "Parametre ayarı ve stres testleri aynı 14 fotoğrafla yapıldı; bağımsız test seti yok. Zaman: bu makinede (tek çekirdek, saf Python/NumPy).", "",
         "## Tablo 1 — Uçtan uca (`python -m src.main`), 14 fotoğraf", "",
         "| foto | boyut | okuma | puan (doğru) | hizalı | kayma px | süre s |", "|---|---|---|---|---|---|---|"]
    for r in e2e:
        L.append(f"| {r['photo']} | {r['size']} | %{100 * float(r['read_acc']):.0f} | {r['score']} ({r['true_score']}) | "
                 f"{'evet' if r['aligned'] == '1' else 'hayır'} | {float(r['mean_px']):.2f} | {float(r['seconds']):.1f} |")
    acc = np.mean([float(r["read_acc"]) for r in e2e])
    L += ["", f"Toplam: okuma doğruluğu %{100 * acc:.1f} ({sum(round(float(r['read_acc']) * 20) for r in e2e)}/280), tam puan {sum(int(r['score_exact']) for r in e2e)}/14, "
          f"ortalama süre {np.mean([float(r['seconds']) for r in e2e]):.1f} s (en yavaş {max(float(r['seconds']) for r in e2e):.1f} s; 12 MP fotoğraflar daha yavaş).",
          f"İşaretli şıkların en düşük doluluğu (fotoğraf bazında min): {min(float(r['top_marked_min']) for r in e2e):.2f}; işaretsiz şıkların en yükseği: {max(float(r['unmarked_max']) for r in e2e):.2f}.", "",
          "## Tablo 2 — Kenar/köşe parametrelerine duyarlılık", "",
          "Varsayılana göre köşe farkı = aynı fotoğrafta bulunan köşelerin varsayılan ayarın köşelerinden en büyük uzaklığı (px, orijinal çözünürlük). Okuma doğruluğu yalnızca varsayılandan farklı ayarlarda tam hat çalıştırılarak ölçüldü.", "",
          "| ayar | kâğıt bulundu | ort. köşe farkı | en büyük köşe farkı | okuma | tam puan |", "|---|---|---|---|---|---|"]
    for r in params:
        full = r["config"] != "σ=1.5 (varsayılan)"
        L.append(f"| {r['config']} | {r['found']}/{r['n']} | {float(r['mean_corner_diff_px']):.1f} | {float(r['max_corner_diff_px']):.1f} | "
                 f"{'%.1f' % (100 * float(r['read_acc'])) + '%' if full else '(Tablo 1)'} | {r['exact'] + '/14' if full else '14/14'} |")
    L += ["", "## Tablo 3 — Doluluk eşiği ve bağıl kural (ince hizalanmış sayfalar, 280 soru; hata sayısı)", "",
          "| t_fill | rel=0.5 | rel=0.7 | rel=0.9 |", "|---|---|---|---|"]
    for t in sorted({float(x["t_fill"]) for x in sweep}):
        cells = [next(x for x in sweep if float(x["t_fill"]) == t and abs(float(x["rel"]) - rel) < 1e-9)["errors"] for rel in (0.5, 0.7, 0.9)]
        L.append(f"| {t:.2f} | " + " | ".join(cells) + " |")
    L += ["", "## Tablo 4 — İkilileştirme yöntemi (ince hizalanmış sayfalar)", "", "| yöntem | hata (280 soruda) | doğruluk |", "|---|---|---|"]
    for r in meth:
        L.append(f"| {r['method']} | {r['errors']} | %{100 * float(r['acc']):.1f} |")
    L += ["", "## Tablo 5 — Stres testleri (3 fotoğraf × 22 durum)", "",
          "Durum: **ok** = 20 sorunun hepsi doğru okundu; **yanlış okuma** = program puan verdi ama en az bir soruyu yanlış okudu (sessiz hata); "
          "**kâğıt bulunamadı / şablon eşleşmedi** = program anlaşılır hata verdi.", "",
          "| bozulma | " + " | ".join(b.replace("sheet", "") for b in BASES) + " |", "|---|" + "---|" * len(BASES)]
    for label, _ in degradations():
        cells = []
        for b in BASES:
            r = next(x for x in stress if x["base"] == b and x["degradation"] == label)
            a = float(r["read_acc"])
            cells.append(f"{r['status']} (%{100 * a:.0f})" if a == a else r["status"])
        L.append(f"| {label} | " + " | ".join(cells) + " |")
    counts = {}
    for r in stress:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    L += ["", "Özet: " + ", ".join(f"{k}: {v}" for k, v in sorted(counts.items())) + f" (toplam {len(stress)})."]
    import os
    if os.path.exists(f"{OUT}/stage9_geometry.csv"):
        geo = read_csv(f"{OUT}/stage9_geometry.csv")
        L += ["", "## Tablo 6 — Sentetik geometri taraması (şablondan üretilen fotoğraf, bilinen köşeler)", "",
              "| tür | ayar | durum | okuma | köşe hatası px |", "|---|---|---|---|---|"]
        for r in geo:
            a = float(r["read_acc"]); c = float(r["corner_err_px"])
            L.append(f"| {r['kind']} | {r['setting']} | {r['status']} | {'%' + str(round(100 * a)) if a == a else '-'} | {'%.2f' % c if c == c else '-'} |")
    with open(f"{OUT}/stage9_results.md", "w") as f:
        f.write("\n".join(L) + "\n")
    fig_stress(stress)
    fig_threshold(sweep)
    print("  stage9_results.md")


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    meth = sys.argv[2] if len(sys.argv) > 2 else None
    if which in ("e2e", "all"):
        exp_e2e(meth)
    if which in ("params", "all"):
        exp_params()
        exp_threshold_sweep()
    if which in ("stress", "all"):
        exp_stress(meth)
    if which in ("geometry", "all"):
        exp_geometry(meth)
    if which in ("report", "all"):
        write_report()
