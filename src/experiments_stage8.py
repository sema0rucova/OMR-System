"""İkilileştirme yöntemleri, doluluk ve karar parametreleri, hizalama hatasına dayanıklılık ve test seti doğruluğu deneyleri.

Çalıştırma (proje klasöründen):  python -m src.experiments_stage8      (~1 dk; önce outputs/flat/ dolu olmalı: python -m src.experiments_stage7)
Çıktılar: outputs/stage8_*.csv, outputs/stage8_fig*.png (altyazılı), outputs/stage8_results.md

Girdi: outputs/flat/<foto>_flat.png, yani kaba demo köşeleriyle düzleştirilmiş 14 fotoğraf (gerçek köşe bulucuyla yeniden üretilebilir).
Doğruluk: data/ground_truth.csv (elle girdiğimiz doğru cevaplar; boş = '', çift işaret = 'CD').
Not: parametreleri 14 fotoğraflık test setinde seçtik (3 parametre, geniş bir plato arıyoruz); bağımsız test setimiz yok.
"""
import csv
import time
import warnings

import numpy as np
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from . import alignment as A
from . import binarize as Bz
from . import bubbles as Bu
from . import config as C
from . import grade as G

warnings.filterwarnings("ignore", category=RuntimeWarning)
OUT = "outputs"
BLUE, ORANGE, AQUA, RED, GRAY = "#257de0", "#f47230", "#00b894", "#d63031", "#8a8a8a"
INK, MUTED = "#191919", "#666666"
GT = G.load_ground_truth()
NAMES = list(GT)
FLATS = {n: A.load_gray_png(f"{OUT}/flat/{n}_flat.png") for n in NAMES}
MASK = Bu.answer_area_mask()
TEMPLATE = np.asarray(Image.open("data/template_filled.png").convert("L"), dtype=np.float64)


def gt_status(s):
    return Bu.BLANK if s == "" else (Bu.MULTIPLE if len(s) > 1 else Bu.SINGLE)


def expected_result(name):
    t = GT[name]
    return G.grade(t, [gt_status(x) for x in t])


def binarize_variant(flat, spec):
    kind = spec[0]
    if kind == "fixed":
        return Bz.threshold_fixed(flat, spec[1])
    if kind == "otsu_full":
        return Bz.threshold_fixed(flat, Bz.otsu_threshold(flat))
    if kind == "otsu_mask":
        return Bz.threshold_fixed(flat, Bz.otsu_threshold(flat, MASK))
    if kind == "adaptive":
        return Bz.adaptive_threshold(flat, size=spec[1], c=spec[2])
    raise ValueError(kind)


def errors_for(answers, truth):
    """Hata türleri: yanlış-boş (işaret kaçırıldı), yanlış-çoklu (tek işaret çoklu okundu), kaçan-çift (çift işaret tek ya da boş okundu), yanlış-harf."""
    e = dict(false_blank=0, false_multiple=0, missed_multiple=0, wrong_letter=0)
    for a, t in zip(answers, truth):
        a = "".join(sorted(a))
        if a == t:
            continue
        if a == "" and t != "":
            e["false_blank"] += 1
        elif len(a) > 1 and len(t) <= 1:
            e["false_multiple"] += 1
        elif len(t) > 1:
            e["missed_multiple"] += 1
        else:
            e["wrong_letter"] += 1
    return e


def evaluate(spec, frac=None, t_fill=None, rel=None, flats=None, truths=None):
    flats = FLATS if flats is None else flats
    correct = total = 0
    err = dict(false_blank=0, false_multiple=0, missed_multiple=0, wrong_letter=0)
    sheets_perfect = 0
    t0 = time.time()
    for n, f in flats.items():
        b = binarize_variant(f, spec)
        M = Bu.fill_matrix(b, frac)
        ans, _ = Bu.decide_all(M, t_fill, rel)
        truth = (GT if truths is None else truths)[n]
        ok = ["".join(sorted(a)) == t for a, t in zip(ans, truth)]
        correct += sum(ok); total += len(ok); sheets_perfect += all(ok)
        for k, v in errors_for(ans, truth).items():
            err[k] += v
    return dict(correct=correct, total=total, acc=correct / total, sheets_perfect=sheets_perfect, seconds=(time.time() - t0) / len(flats), **err)


# --------------------------------------------------------------------------
def exp_binarization(kw):
    specs = [("fixed 100", ("fixed", 100.0)), ("fixed 128", ("fixed", 128.0)), ("fixed 160", ("fixed", 160.0)),
             ("Otsu (tüm sayfa)", ("otsu_full",)), ("Otsu (cevap alanı)", ("otsu_mask",)),
             ("yerel ort. 41, c=0.15", ("adaptive", 41, 0.15)), ("yerel ort. 61, c=0.15", ("adaptive", 61, 0.15)),
             ("yerel ort. 61, c=0.25", ("adaptive", 61, 0.25)), ("yerel ort. 101, c=0.15", ("adaptive", 101, 0.15))]
    rows = []
    for label, spec in specs:
        r = evaluate(spec, kw["frac"], kw["t_fill"], kw["rel"]); r["method"] = label; rows.append(r)
    return rows


def exp_sweeps():
    """(t_fill x frac) ve (t_fill x rel) ızgaralarını, bir de Otsu'yu (cevap alanından) dener."""
    spec = ("otsu_mask",)
    bins = {n: binarize_variant(f, spec) for n, f in FLATS.items()}
    ts = [round(x, 2) for x in np.arange(0.20, 0.751, 0.05)]
    fracs = [0.4, 0.5, 0.6, 0.7, 0.8]
    rels = [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
    mats = {(n, fr): Bu.fill_matrix(b, fr) for n, b in bins.items() for fr in fracs}

    def acc(frac, t, rel):
        c = tot = 0
        for n in NAMES:
            ans, _ = Bu.decide_all(mats[(n, frac)], t, rel)
            ok = ["".join(sorted(a)) == x for a, x in zip(ans, GT[n])]
            c += sum(ok); tot += len(ok)
        return c / tot
    g1 = np.array([[acc(fr, t, 0.7) for t in ts] for fr in fracs])
    g2 = np.array([[acc(0.6, t, rel) for t in ts] for rel in rels])
    return ts, fracs, rels, g1, g2, mats


def exp_graded(default_kw):
    rows = []
    for n in NAMES:
        res, ans, st, M, b = G.grade_sheet(FLATS[n], **default_kw)
        exp = expected_result(n)
        ok, acc = G.compare_with_ground_truth(ans, GT[n])
        rows.append(dict(photo=n, read_correct=res["correct"], read_wrong=res["wrong"], read_blank=res["blank"], read_invalid=res["invalid"], read_score=res["score"],
                         true_correct=exp["correct"], true_wrong=exp["wrong"], true_blank=exp["blank"], true_invalid=exp["invalid"], true_score=exp["score"],
                         question_acc=acc, misread="; ".join(f"q{q + 1}:{ans[q] or '-'}≠{GT[n][q] or '-'}" for q in range(20) if not ok[q])))
    return rows


def exp_shift_robustness(default_kw, shifts=range(0, 13)):
    """Kusursuz sentetik bir sayfayı (şablon, bilinen cevaplar) bilinen bir kaymayla okur: hizalama hatasına ne kadar dayanıklıyız?"""
    from .make_template import sample_answers
    from . import warp as W
    ans_true = ["".join(sorted(a or "")) for a in sample_answers()]
    h, w = TEMPLATE.shape
    gx, gy = np.meshgrid(np.arange(w, dtype=np.float64), np.arange(h, dtype=np.float64))
    rows = []
    for s in shifts:
        for ang, (dx, dy) in {"yatay": (s, 0), "dikey": (0, s), "çapraz": (s * 0.7071, s * 0.7071)}.items():
            img = W.bilinear_sample(TEMPLATE, gx - dx, gy - dy, fill=255.0)
            ans, st, M, b = G.read_sheet(img, **default_kw)
            ok = ["".join(sorted(a)) == t for a, t in zip(ans, ans_true)]
            rows.append(dict(shift=s, direction=ang, acc=float(np.mean(ok)), blank_max_ratio=float(max(M[q, o] for q in range(20) for o in range(5) if C.OPTIONS[o] not in ans_true[q])),
                             marked_min_ratio=float(min(M[q, C.OPTIONS.index(l)] for q in range(20) for l in ans_true[q]))))
    return rows


# ==========================================================================
def save(fig, name, cap):
    fig.text(0.5, 0.0, cap, ha="center", va="top", fontsize=8, color=INK, wrap=True)
    fig.savefig(f"{OUT}/{name}", dpi=130, bbox_inches="tight")
    plt.close(fig)
    print("  ", name)


def fig1_binarization():
    pick = [("sheetA_flat", "flat, good light"), ("sheetB_shadow", "shadow"), ("sheetF_tilt_shadow", "pencil + tilted + shadow")]
    cols = [("gray", None), ("fixed 128", ("fixed", 128.0)), ("Otsu (answer area)", ("otsu_mask",)), ("local mean 61, c=0.15", ("adaptive", 61, 0.15))]
    x0, x1, y0, y1 = 150, 470, 270, 470
    fig, axs = plt.subplots(3, 4, figsize=(15, 8.2))
    for i, (n, lab) in enumerate(pick):
        for j, (t, spec) in enumerate(cols):
            im = FLATS[n] if spec is None else binarize_variant(FLATS[n], spec)
            axs[i, j].imshow(im[y0:y1, x0:x1], cmap="gray", vmin=0, vmax=255 if spec is None else 1, interpolation="nearest")
            if spec is not None:
                axs[i, j].imshow(1 - im[y0:y1, x0:x1], cmap="gray", vmin=0, vmax=1, interpolation="nearest")   # ikili görüntüde 1 koyu demek, onu siyah gösteriyoruz
            axs[i, j].axis("off")
            axs[i, j].set_title(f"{lab}\n{t}" if j == 0 else t, fontsize=8, color=INK)
    save(fig, "stage8_fig1_binarization.png",
         "Figure 1. Binarisation methods under three conditions (rows: flat page, shadow, tilted pencil sheet with shadow; upper-left bubble region of the page). "
         "Black = dark (1). The fixed 128 threshold captures fills in shadow and light pencil fills with holes or not at all (only the darkest pixels pass); Otsu and the local threshold capture the whole fill. The fill ratio only looks at the disc inside the ring.")


def fig2_ratios(default_kw):
    mk, um, hard = [], [], []
    for n in NAMES:
        ans, st, M, b = G.read_sheet(FLATS[n], **default_kw)
        for q in range(20):
            for o, l in enumerate(C.OPTIONS):
                (mk if l in GT[n][q] else um).append(M[q, o])
                if n.startswith("sheetE") and q in (6, 13) and l in GT[n][q]:
                    hard.append(M[q, o])
    fig, ax = plt.subplots(1, 2, figsize=(14, 4.4))
    bins = np.linspace(0, 1, 41)
    ax[0].hist(um, bins=bins, color=BLUE, alpha=0.85, label=f"işaretsiz şık (n={len(um)})")
    ax[0].hist(mk, bins=bins, color=ORANGE, alpha=0.85, label=f"işaretli şık (n={len(mk)})")
    t = default_kw.get("t_fill", C.FILL_THRESHOLD)
    ax[0].axvline(t, color=INK, linestyle="--", linewidth=1); ax[0].text(t + 0.01, ax[0].get_ylim()[1] * 0.85, f"eşik {t}", fontsize=8)
    ax[0].set_yscale("log"); ax[0].set_xlabel("doluluk oranı", color=MUTED); ax[0].set_ylabel("şık sayısı (log)", color=MUTED); ax[0].legend(frameon=False, fontsize=8)
    ax[0].set_title("A) doluluk oranı dağılımı (14 fotoğraf)", fontsize=9, color=INK)
    um_s, mk_s = np.sort(um), np.sort(mk)
    ax[1].plot(np.arange(len(um_s)) / len(um_s), um_s, color=BLUE, label="işaretsiz (sıralı)")
    ax[1].plot(np.arange(len(mk_s)) / len(mk_s), mk_s, color=ORANGE, label="işaretli (sıralı)")
    ax[1].axhline(t, color=INK, linestyle="--", linewidth=1)
    ax[1].set_xlabel("sıra (0..1)", color=MUTED); ax[1].set_ylabel("doluluk oranı", color=MUTED); ax[1].legend(frameon=False, fontsize=8)
    ax[1].set_title("B) sıralı oranlar: iki grup arasındaki boşluk", fontsize=9, color=INK)
    for a in ax:
        for sp in ("top", "right"): a.spines[sp].set_visible(False)
    save(fig, "stage8_fig2_fill_ratios.png",
         f"Şekil 2. Baloncuk doluluk oranları (Otsu + disk yarıçapı {default_kw.get('frac', C.FILL_DISC_FRAC)}·R). Dolu işaretlerin çoğu ≥0.7, boşlar ≈0; "
         "iki grup arasındaki boşluk eşiğin güvenli yerini gösterir. Yarım doldurulmuş şıklar (E sayfası q7, q14: 0.33–0.53) ile kaba hizalamadan ölçüm diskine halka sızan boş şıklar (en çok 0.35) bu aralıkta kalır: karar zordur. Sızıntı doğrulandı: o şıklarda koyu pikseller diskin sağ-alt kenarında toplanıyor (hizalama ölçümünde bulunan ≈(−4, −2) px kayma yönü).")


def fig3_sweeps(ts, fracs, rels, g1, g2):
    fig, ax = plt.subplots(1, 2, figsize=(14, 4.2))
    for a, g, ylabels, ttl, ylab in ((ax[0], g1, [f"{f}·R" for f in fracs], "A) eşik × ölçüm diski yarıçapı (rel=0.7)", "disk yarıçapı"),
                                     (ax[1], g2, [f"{r}" for r in rels], "B) eşik × rel (disk 0.6·R)", "rel")):
        a.imshow(100 * g, cmap="Blues", vmin=90, vmax=100, aspect="auto")
        a.set_xticks(range(len(ts))); a.set_xticklabels([f"{t:.2f}" for t in ts], fontsize=7, rotation=60)
        a.set_yticks(range(len(ylabels))); a.set_yticklabels(ylabels, fontsize=8)
        a.set_xlabel("minimum doluluk eşiği (t_fill)", color=MUTED); a.set_ylabel(ylab, color=MUTED); a.set_title(ttl, fontsize=9, color=INK)
        for i in range(g.shape[0]):
            for j in range(g.shape[1]):
                a.text(j, i, f"{100 * g[i, j]:.1f}", ha="center", va="center", fontsize=6, color=INK if g[i, j] < 0.985 else "white")
    save(fig, "stage8_fig3_parameter_sweeps.png",
         "Şekil 3. Soru bazında okuma doğruluğu (%, 280 soru; renk skalası 90–100). Geniş koyu bölge = parametrelere duyarsız (dayanıklı) çalışma aralığı. "
         "Parametreler bu 14 fotoğrafta seçildi; bağımsız test seti olmadığından yeni sayfalarda sonuç biraz daha kötü olabilir.")


def fig4_shift(rows):
    fig, ax = plt.subplots(1, 2, figsize=(14, 4.2))
    for d, col in zip(("yatay", "dikey", "çapraz"), (BLUE, ORANGE, AQUA)):
        rr = [r for r in rows if r["direction"] == d]
        ax[0].plot([r["shift"] for r in rr], [100 * r["acc"] for r in rr], "o-", color=col, label=d, markersize=4)
        ax[1].plot([r["shift"] for r in rr], [r["blank_max_ratio"] for r in rr], "o-", color=col, label=f"{d}: boş şıkkın en yüksek oranı", markersize=4)
        ax[1].plot([r["shift"] for r in rr], [r["marked_min_ratio"] for r in rr], "s--", color=col, label=f"{d}: dolu şıkkın en düşük oranı", markersize=4)
    t = G.C.FILL_THRESHOLD
    ax[1].axhline(t, color=INK, linestyle=":", linewidth=1)
    ax[0].set_xlabel("sayfanın bilinen kayması (px)", color=MUTED); ax[0].set_ylabel("okuma doğruluğu (%)", color=MUTED); ax[0].legend(frameon=False, fontsize=8)
    ax[0].set_title("A) mükemmel sentetik sayfa, bilinen kayma", fontsize=9, color=INK)
    ax[1].set_xlabel("sayfanın bilinen kayması (px)", color=MUTED); ax[1].set_ylabel("doluluk oranı", color=MUTED); ax[1].legend(frameon=False, fontsize=6, ncol=1)
    ax[1].set_title("B) boş ve dolu şık oranları (kesikli çizgi: eşik)", fontsize=9, color=INK)
    for a in ax:
        for sp in ("top", "right"): a.spines[sp].set_visible(False)
    save(fig, "stage8_fig4_shift_robustness.png",
         "Şekil 4. Hizalama hatasına dayanıklılık: kusursuz şablon sayfası bilinen kaymayla okunur. Sol: doğruluk; sağ: kayma arttıkça boş baloncuğa halka sızar (oran artar) "
         "ve dolu baloncuğun içi diskten kayar (oran düşer); ikisi eşikte buluşunca okuma bozulur. Bu deney temiz, tam dolu sentetik sayfadır (gürültü, gölge, yarım dolgu yok); gerçek fotoğraflarda marj daha dar olur (boş şıklarda 0.35'e kadar oran görüldü).")


def fig5_overlay(default_kw, name="sheetD_flat"):
    res, ans, st, M, b = G.grade_sheet(FLATS[name], **default_kw)
    fig, ax = plt.subplots(1, 2, figsize=(14, 9.2), gridspec_kw=dict(width_ratios=[1, 1]))
    ax[0].imshow(FLATS[name], cmap="gray", vmin=0, vmax=255); ax[0].axis("off"); ax[0].set_title(f"{name}: flat page", fontsize=9, color=INK)
    ax[1].imshow(1 - b, cmap="gray", vmin=0, vmax=1); ax[1].axis("off")
    th = np.linspace(0, 2 * np.pi, 60)
    colmap = {G.CORRECT: AQUA, G.WRONG: RED, G.BLANK: GRAY, G.INVALID: ORANGE}
    for q in range(20):
        for o, l in enumerate(C.OPTIONS):
            cx, cy, r = Bu.bubble_roi(q, o)
            ax[1].plot(cx + r * np.cos(th), cy + r * np.sin(th), color=colmap[res["per_question"][q]] if l in ans[q] else "#cccccc", linewidth=1.0 if l in ans[q] else 0.4)
    ax[1].set_title(f"binary + measuring discs · correct {res['correct']}, wrong {res['wrong']}, blank {res['blank']}, invalid {res['invalid']} · score {res['score']}/{res['max_score']}", fontsize=9, color=INK)
    save(fig, "stage8_fig5_graded_overlay.png",
         "Figure 5. End-to-end example (sheetD_flat: 3 questions with double marks). Right: the binary image and the measuring disc of every bubble; the discs of the chosen options are drawn "
         "in the result colour (green correct, red wrong, orange invalid/multiple mark, grey blank).")


# ==========================================================================
def write_csv(name, rows):
    with open(f"{OUT}/{name}", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def write_results(bin_rows, ts, fracs, rels, g1, g2, graded, shift_rows, default_kw):
    L = ["# Aşama 8 · İkilileştirme, doluluk ve notlandırma deney sonuçları (otomatik üretildi: `python -m src.experiments_stage8`)", "",
         "Girdi: kaba demo köşeleriyle düzleştirilmiş 14 fotoğraf (`outputs/flat/`). Doğru cevaplar `data/ground_truth.csv`. Toplam 280 soru.", "",
         f"## Tablo 1 · İkilileştirme yöntemleri (disk {default_kw['frac']}·R, t_fill={default_kw['t_fill']}, rel={default_kw['rel']})", "",
         "| yöntem | doğru okunan soru | doğruluk | mükemmel okunan sayfa | yanlış-boş | yanlış-çoklu | kaçan çift işaret | yanlış harf | süre (sn/sayfa) |", "|---|---|---|---|---|---|---|---|---|"]
    for r in bin_rows:
        L.append(f"| {r['method']} | {r['correct']}/{r['total']} | %{100 * r['acc']:.1f} | {r['sheets_perfect']}/14 | {r['false_blank']} | {r['false_multiple']} | {r['missed_multiple']} | {r['wrong_letter']} | {r['seconds']:.3f} |")
    L += ["", f"## Tablo 2 · Seçilen ayar: Otsu (cevap alanı), disk {default_kw.get('frac', C.FILL_DISC_FRAC)}·R, t_fill={default_kw.get('t_fill', C.FILL_THRESHOLD)}, rel={default_kw.get('rel', C.FILL_REL)}", "",
          "| fotoğraf | okunan: doğru/yanlış/boş/geçersiz | gerçek: doğru/yanlış/boş/geçersiz | okunan puan | gerçek puan | soru doğruluğu | yanlış okunan sorular |", "|---|---|---|---|---|---|---|"]
    for r in graded:
        L.append(f"| {r['photo']} | {r['read_correct']}/{r['read_wrong']}/{r['read_blank']}/{r['read_invalid']} | {r['true_correct']}/{r['true_wrong']}/{r['true_blank']}/{r['true_invalid']} | "
                 f"{r['read_score']} | {r['true_score']} | %{100 * r['question_acc']:.0f} | {r['misread'] or '—'} |")
    tot_ok = sum(round(r['question_acc'] * 20) for r in graded)
    same = sum(1 for r in graded if r['read_score'] == r['true_score'])
    L += ["", f"Özet: {tot_ok}/280 soru doğru okundu (%{100 * tot_ok / 280:.1f}); {same}/14 sayfada okunan puan gerçek puanla aynı.", ""]
    L += ["## Tablo 3 · t_fill × ölçüm diski yarıçapı (rel=0.7), doğruluk %", "", "| disk \\ t_fill | " + " | ".join(f"{t:.2f}" for t in ts) + " |", "|---|" + "---|" * len(ts)]
    for fr, row in zip(fracs, g1):
        L.append(f"| {fr}·R | " + " | ".join(f"{100 * v:.1f}" for v in row) + " |")
    L += ["", "## Tablo 4 · t_fill × rel (disk 0.6·R), doğruluk %", "", "| rel \\ t_fill | " + " | ".join(f"{t:.2f}" for t in ts) + " |", "|---|" + "---|" * len(ts)]
    for rl, row in zip(rels, g2):
        L.append(f"| {rl} | " + " | ".join(f"{100 * v:.1f}" for v in row) + " |")
    L += ["", "## Tablo 5 · Hizalama hatasına dayanıklılık (kusursuz şablon sayfası, bilinen kayma; doğruluk %, boş şıkkın en yüksek / dolu şıkkın en düşük oranı)", "",
          "| kayma (px) | yatay | dikey | çapraz | en kötü boş oranı | en düşük dolu oranı |", "|---|---|---|---|---|---|"]
    for s in sorted(set(r["shift"] for r in shift_rows)):
        rr = {r["direction"]: r for r in shift_rows if r["shift"] == s}
        L.append(f"| {s} | %{100 * rr['yatay']['acc']:.0f} | %{100 * rr['dikey']['acc']:.0f} | %{100 * rr['çapraz']['acc']:.0f} | "
                 f"{max(r['blank_max_ratio'] for r in rr.values()):.2f} | {min(r['marked_min_ratio'] for r in rr.values()):.2f} |")
    L.append("")
    open(f"{OUT}/stage8_results.md", "w", encoding="utf-8").write("\n".join(L))
    print("   stage8_results.md")


def main(default_kw=None):
    default_kw = dict(method="otsu", frac=C.FILL_DISC_FRAC, t_fill=C.FILL_THRESHOLD, rel=C.FILL_REL) if default_kw is None else default_kw
    print("1) ikilileştirme yöntemleri ..."); bin_rows = exp_binarization(default_kw); write_csv("stage8_binarization.csv", bin_rows)
    print("2) parametre ızgaraları ..."); ts, fracs, rels, g1, g2, _ = exp_sweeps()
    print("3) notlandırma (seçilen ayar) ..."); graded = exp_graded(default_kw); write_csv("stage8_graded.csv", graded)
    print("4) kaymaya dayanıklılık ..."); shift_rows = exp_shift_robustness(default_kw); write_csv("stage8_shift.csv", shift_rows)
    write_results(bin_rows, ts, fracs, rels, g1, g2, graded, shift_rows, default_kw)
    print("şekiller:")
    fig1_binarization(); fig2_ratios(default_kw); fig3_sweeps(ts, fracs, rels, g1, g2); fig4_shift(shift_rows); fig5_overlay(default_kw)


if __name__ == "__main__":
    main()
