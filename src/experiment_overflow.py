"""Overflow experiment: how many pixels can a mark spill or shift outside its bubble before the reading breaks?

Çalıştırma (proje klasöründen):  python -m src.experiment_overflow          (yaklaşık 2-3 dk)
Çıktılar: outputs/overflow_results.csv, outputs/overflow_fig.png (altyazılı), outputs/overflow_results.md

Yöntem: src/make_template.py ile boş şablonu üretiyoruz (850x1100, kamera yok, gürültü yok). Üstüne, doğru şıkkı bildiğimiz sorular için
giderek bozulan işaretler çiziyoruz, sonra gerçek okuma akışını (grade.read_sheet: ikilileştir, doluluğa bak, karar ver) çalıştırıyoruz.
Beş taşma türü var:
  grow   : dolu leke baloncuktan her yöne e piksel taşıyor (yarıçap = BUBBLE_R + e)
  shift  : normal işaret yatayda dx piksel kayıyor (komşu şıkka doğru)
  vshift : normal işaret düşeyde dy piksel kayıyor (alttaki satıra doğru)
  line5  : normal işaretten sağdaki komşuya uzanan 5 px kalınlığında bir kalem çizgisi, baloncuğun kenarından L piksel taşıyor
  linew  : çizgi komşunun merkezini geçecek kadar uzun ve kalınlığı w (1-20 px) artıyor (kaç px kalınlıkta komşu "dolu" sayılıyor?)
Ölçüm: iç şıklar (B, C, D) için, 20 sorunun hepsinde. Yan yana ve alt alta satırlar birbirini etkilemesin diye her okumada sadece
3 satırda bir işaret çiziyoruz (aralık 186 px). Sonuç sınıfları (hedef soru): correct | wrong_option | multiple | blank.
Ek ölçüt "spurious": işaret çizmediğimiz sorulardan kaçı yanlışlıkla boş olmayan okundu, yani taşma başka bir soruyu bozdu mu?
Not: koşullar ideal (gürültü yok, hizalama kusursuz), o yüzden bulduğumuz eşikler "mantığın sınırı"; gerçek fotoğrafta pay daha az.
"""
import csv
import os
import time

import numpy as np
from PIL import ImageDraw
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from . import config as C
from . import grade as G
from . import bubbles as Bu
from .make_template import draw_sheet

OUT = "outputs"
MM_PER_PX = (210 - 2 * 15) / C.WARP_W        # A4 baskı: 15 mm kenar boşluğu, kâğıt 850 px genişlik, yani yaklaşık 0.212 mm/px (make_template.a4_pdf)
OPTS = (1, 2, 3)                             # B, C, D: iki yanında komşu şık olan "iç" şıklar (en kötü durum)
PHASES = (0, 1, 2)                           # satır % 3 == faz olan sorular aynı anda işaretleniyor
INK = 15                                     # şablondaki dolu işaretin gri değeri
CLASSES = ("correct", "wrong_option", "multiple", "blank")
KINDS = {                                    # tür -> (başlık, adım listesi); adım, taşma miktarı e (piksel)
    "grow": ("Growing blob (all directions)", list(range(0, 61))),
    "shift": ("Sideways shift (towards the neighbouring option)", list(range(0, 61))),
    "vshift": ("Downward shift (towards the next row)", list(range(0, 66))),
    "line5": ("5 px pen line, length grows", list(range(0, 61))),
    "linew": ("Line reaching the neighbour, thickness grows", list(range(1, 21))),
}


def _paint(draw, kind, cx, cy, e):
    """(cx, cy) merkezli baloncuğa, e piksel taşan bir işaret çizer."""
    r0 = C.BUBBLE_R - 2                                          # şablondaki normal dolu işaretin yarıçapı
    if kind == "grow":
        r = C.BUBBLE_R + e
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=INK)
    elif kind == "shift":
        draw.ellipse([cx + e - r0, cy - r0, cx + e + r0, cy + r0], fill=INK)
    elif kind == "vshift":
        draw.ellipse([cx - r0, cy + e - r0, cx + r0, cy + e + r0], fill=INK)
    elif kind == "line5":
        draw.ellipse([cx - r0, cy - r0, cx + r0, cy + r0], fill=INK)
        draw.line([(cx, cy), (cx + C.BUBBLE_R + e, cy)], fill=INK, width=5)
    elif kind == "linew":                                        # e çizgi kalınlığı; çizgi komşunun merkezinden 8 px öteye uzanıyor
        draw.ellipse([cx - r0, cy - r0, cx + r0, cy + r0], fill=INK)
        draw.line([(cx, cy), (cx + C.OPT_STEP + 8, cy)], fill=INK, width=e)
    else:
        raise ValueError(kind)


def run_step(kind, e, method="adaptive", base=None):
    """Bir taşma miktarı için tüm vakaları okur. Döndürür: (sınıf sayıları dict, spurious sayısı, spurious toplamı, vaka sayısı)."""
    base = draw_sheet(None) if base is None else base
    counts = dict.fromkeys(CLASSES, 0)
    spur = spur_n = 0
    for o in OPTS:
        for ph in PHASES:
            img = base.copy()
            d = ImageDraw.Draw(img)
            marked = [q for q in range(C.NUM_QUESTIONS) if q % C.ROWS_PER_COL % 3 == ph]
            for q in marked:
                _paint(d, kind, *C.bubble_center(q, o), e)
            answers, statuses, _, _ = G.read_sheet(np.asarray(img, dtype=np.float64), method=method)
            for q in range(C.NUM_QUESTIONS):
                if q in marked:
                    a, s = answers[q], statuses[q]
                    cls = ("blank" if s == Bu.BLANK else "multiple" if s == Bu.MULTIPLE
                           else "correct" if a == C.OPTIONS[o] else "wrong_option")
                    counts[cls] += 1
                else:
                    spur_n += 1
                    spur += statuses[q] != Bu.BLANK
    return counts, spur, spur_n, sum(counts.values())


def first_where(rows, pred):
    for r in rows:
        if pred(r):
            return r["e"]
    return None


def run_all(methods=("adaptive", "otsu"), kinds=None, verbose=True):
    base = draw_sheet(None)
    rows = []
    for method in methods:
        for kind in (kinds or KINDS):
            t0 = time.time()
            for e in KINDS[kind][1]:
                counts, spur, spur_n, n = run_step(kind, e, method, base)
                row = dict(method=method, kind=kind, e=e, mm=round(e * MM_PER_PX, 2), n=n, spurious=round(spur / spur_n, 3))
                row.update({k: round(v / n, 3) for k, v in counts.items()})
                rows.append(row)
            if verbose:
                print(f"  {method:8s} {kind:7s} {time.time() - t0:5.1f} s", flush=True)
    return rows


def thresholds(rows):
    """Her (yöntem, tür) için ilk bozulmayı, yüzde 50'nin altına düşüşü, baskın bozulma sınıfını ve ilk "spurious"u bulur."""
    out = []
    for method in sorted({r["method"] for r in rows}):
        for kind in KINDS:
            rs = [r for r in rows if r["method"] == method and r["kind"] == kind]
            if not rs:
                continue
            first = first_where(rs, lambda r: r["correct"] < 1.0)
            half = first_where(rs, lambda r: r["correct"] <= 0.5)
            mult = first_where(rs, lambda r: r["multiple"] > 0)
            wrong = first_where(rs, lambda r: r["wrong_option"] > 0)
            spu = first_where(rs, lambda r: r["spurious"] > 0)
            dom = None
            if first is not None:
                r = next(x for x in rs if x["e"] == first)
                dom = max(("wrong_option", "multiple", "blank"), key=lambda k: r[k])
            out.append(dict(method=method, kind=kind, first_fail=first, first_fail_class=dom, half=half, first_multiple=mult, first_wrong=wrong, first_spurious=spu))
    return out


def figure(rows, path):
    fig, axs = plt.subplots(2, 3, figsize=(15, 8.6), sharey=True)
    cols = {"correct": "#2e9e5b", "wrong_option": "#d63031", "multiple": "#f47230", "blank": "#8a8a8a"}
    names = {"correct": "read correctly", "wrong_option": "another option read", "multiple": "multiple marks (invalid)", "blank": "read as blank"}
    for ax, kind in zip(axs.ravel(), KINDS):
        rs = [r for r in rows if r["method"] == "adaptive" and r["kind"] == kind]
        x = [r["e"] for r in rs]
        ax.stackplot(x, *[[r[k] for r in rs] for k in CLASSES], colors=[cols[k] for k in CLASSES], labels=[names[k] for k in CLASSES], alpha=0.9)
        ax.plot(x, [r["spurious"] for r in rs], color="black", lw=1.6, ls="--", label="spurious marks on unmarked questions")
        ax.set_title(KINDS[kind][0], fontsize=11)
        ax.set_xlabel("line thickness (pixels)" if kind == "linew" else "overflow (pixels)   [1 px ≈ 0.21 mm]")
        ax.set_xlim(x[0], x[-1]); ax.set_ylim(0, 1)
        if kind != "linew":                                      # komşu ölçüm diskinin yakın kenarı (şıklar arası 52 px, satırlar arası 62 px)
            ax.axvline((C.ROW_STEP if kind == "vshift" else C.OPT_STEP) - C.FILL_DISC_FRAC * C.BUBBLE_R, color="#555", lw=0.8, ls=":")
    axs[0, 0].set_ylabel("share of cases"); axs[1, 0].set_ylabel("share of cases")
    ax = axs[1, 2]
    ax.axis("off")
    h, l = axs[0, 0].get_legend_handles_labels()
    ax.legend(h, l, loc="center", fontsize=11, frameon=False)
    ax.text(0.5, 0.12, "dotted line: near edge of the neighbouring measuring disc\n(horizontal 52 − 7.2 ≈ 45 px, vertical 62 − 7.2 ≈ 55 px)",
            ha="center", fontsize=9, color="#444", transform=ax.transAxes)
    fig.suptitle("Figure: overflow experiment (adaptive threshold, inner options B-C-D, ideal noise-free template). Each step: 3 options x 20 questions = 60 cases.",
                 fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(path, dpi=130)
    plt.close(fig)


def write_md(rows, th, path):
    def px(v):                                   # for "linew" the overflow is the line thickness; mm = px x 0.212
        return "—" if v is None else f"{v} px ({v * MM_PER_PX:.1f} mm)"
    L = ["# Overflow experiment results", "",
         "Method: blank template + synthetic mark -> the real reading pipeline (`grade.read_sheet`). Inner options B/C/D, 20 questions, ideal conditions (no camera noise).",
         f"1 pixel ≈ {MM_PER_PX:.3f} mm (A4 print, 15 mm margins). BUBBLE_R = {C.BUBBLE_R} px (≈ {C.BUBBLE_R * MM_PER_PX:.1f} mm), "
         f"option spacing {C.OPT_STEP} px (≈ {C.OPT_STEP * MM_PER_PX:.1f} mm), row spacing {C.ROW_STEP} px (≈ {C.ROW_STEP * MM_PER_PX:.1f} mm).",
         f"Decision parameters: FILL_THRESHOLD={C.FILL_THRESHOLD}, FILL_REL={C.FILL_REL}, measuring-disc radius {C.FILL_DISC_FRAC * C.BUBBLE_R:.1f} px.", "",
         "| Method | Type | First failure | Dominant failure | Correct ≤ 50% | First multiple mark | First wrong option | First spurious mark |", "|---|---|---|---|---|---|---|---|"]
    for t in th:
        L.append(f"| {t['method']} | {KINDS[t['kind']][0]} | {px(t['first_fail'])} | {t['first_fail_class'] or '—'} | {px(t['half'])} | {px(t['first_multiple'])} | {px(t['first_wrong'])} | {px(t['first_spurious'])} |")
    L += ["", "Definitions: *first failure* = smallest overflow at which at least one case is not read correctly; *dominant failure* = the most frequent wrong outcome at that step;",
          "*spurious mark* = a question that was not marked is read as non-blank. Detailed rates: `overflow_results.csv`.",
          "Known limit: with the adaptive threshold (window 61 px) the inside of a very large blob counts as paper, so the question reads blank (≈ 6.6 mm overflow); Otsu does not have this problem."]
    open(path, "w", encoding="utf-8").write("\n".join(L) + "\n")


def main():
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    rows = run_all()
    with open(f"{OUT}/overflow_results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    th = thresholds(rows)
    figure(rows, f"{OUT}/overflow_fig.png")
    write_md(rows, th, f"{OUT}/overflow_results.md")
    for t in th:
        print(t)
    print(f"done: {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
