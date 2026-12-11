"""Taşma (overflow) deneyi: işaret baloncuğun dışına taşarsa okuma kaç pikselde bozulur?

Çalıştırma (proje klasöründen):  python -m src.experiment_overflow          (~2-3 dk)
Çıktılar: outputs/overflow_results.csv, outputs/overflow_fig.png (altyazılı), outputs/overflow_results.md

Yöntem: src/make_template.py boş şablonu üretir (850x1100, kamera yok, gürültü yok). Üzerine, bilinen bir doğru şık için, giderek
bozulan işaretler çizilir; sonra GERÇEK okuma hattı (grade.read_sheet: ikilileştir -> doluluk -> karar) çalıştırılır. Dört taşma türü:
  grow   : dolu leke baloncuktan her yöne e piksel taşar (yarıçap = BUBBLE_R + e)
  shift  : normal işaret yatayda dx piksel kayar (komşu şığa doğru)
  vshift : normal işaret düşeyde dy piksel kayar (alttaki satıra doğru)
  line5  : normal işaretten sağdaki komşuya uzanan 5 px kalınlığında kalem çizgisi, baloncuğun kenarından L piksel taşar
  linew  : çizgi komşunun merkezini geçecek kadar uzun; çizgi kalınlığı w (1-20 px) artar (kaç px kalınlıkta komşu "dolu" sayılır?)
Ölçüm: iç şıklar (B, C, D) için, 20 sorunun tamamında. Yan yana/alt alta satırlar birbirini etkilemesin diye her okumada yalnızca
3 satırda bir işaret çizilir (aralık 186 px). Sonuç sınıfları (hedef soru): correct | wrong_option | multiple | blank.
Ek ölçüt "spurious": işaret çizilmeyen sorulardan kaçı yanlışlıkla boş olmayan okundu (taşma başka soruyu bozdu mu?).
Not: ideal koşul (gürültüsüz, kusursuz hizalı) -> bulunan eşikler "mantık sınırı"dır; gerçek fotoğrafta pay daha azdır.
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
MM_PER_PX = (210 - 2 * 15) / C.WARP_W        # A4 baskı: 15 mm kenar boşluğu, kâğıt 850 px genişlik -> ~0.212 mm/px (make_template.a4_pdf)
OPTS = (1, 2, 3)                             # B, C, D: iki yanında komşu şık olan "iç" şıklar (en kötü durum)
PHASES = (0, 1, 2)                           # satır % 3 == faz olan sorular aynı anda işaretlenir
INK = 15                                     # şablondaki dolu işaretin gri değeri
CLASSES = ("correct", "wrong_option", "multiple", "blank")
KINDS = {                                    # tür -> (başlık, adım listesi); adım = taşma miktarı e (piksel)
    "grow": ("Büyüyen leke (her yöne)", list(range(0, 61))),
    "shift": ("Yana kayma (komşu şığa doğru)", list(range(0, 61))),
    "vshift": ("Aşağı kayma (alt satıra doğru)", list(range(0, 66))),
    "line5": ("5 px kalın çizgi, uzunluk artar", list(range(0, 61))),
    "linew": ("Komşuya uzanan çizgi, kalınlık artar", list(range(1, 21))),
}


def _paint(draw, kind, cx, cy, e):
    """(cx, cy) merkezli baloncuğa, taşma miktarı e (piksel) olan işareti çizer."""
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
    elif kind == "linew":                                        # e = çizgi kalınlığı; çizgi komşunun merkezinden 8 px öteye uzanır
        draw.ellipse([cx - r0, cy - r0, cx + r0, cy + r0], fill=INK)
        draw.line([(cx, cy), (cx + C.OPT_STEP + 8, cy)], fill=INK, width=e)
    else:
        raise ValueError(kind)


def run_step(kind, e, method="adaptive", base=None):
    """Bir taşma miktarı için tüm vakaları okur. Döndürür (sınıf sayıları dict, spurious sayısı, spurious toplamı, vaka sayısı)."""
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
                print(f"  {method:8s} {kind:7s} {time.time() - t0:5.1f} sn", flush=True)
    return rows


def thresholds(rows):
    """Her (yöntem, tür) için: ilk bozulma, %50 altına düşme, baskın bozulma sınıfı, ilk 'spurious'."""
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
    names = {"correct": "doğru okundu", "wrong_option": "başka şık okundu", "multiple": "çoklu işaret (geçersiz)", "blank": "boş okundu"}
    for ax, kind in zip(axs.ravel(), KINDS):
        rs = [r for r in rows if r["method"] == "adaptive" and r["kind"] == kind]
        x = [r["e"] for r in rs]
        ax.stackplot(x, *[[r[k] for r in rs] for k in CLASSES], colors=[cols[k] for k in CLASSES], labels=[names[k] for k in CLASSES], alpha=0.9)
        ax.plot(x, [r["spurious"] for r in rs], color="black", lw=1.6, ls="--", label="işaretsiz sorularda sahte işaret oranı")
        ax.set_title(KINDS[kind][0], fontsize=11)
        ax.set_xlabel("çizgi kalınlığı (piksel)" if kind == "linew" else "taşma miktarı (piksel)   [1 px ≈ 0,21 mm]")
        ax.set_xlim(x[0], x[-1]); ax.set_ylim(0, 1)
        if kind != "linew":                                      # komşu ölçüm diskinin yakın kenarı (şıklar arası 52 px, satırlar arası 62 px)
            ax.axvline((C.ROW_STEP if kind == "vshift" else C.OPT_STEP) - C.FILL_DISC_FRAC * C.BUBBLE_R, color="#555", lw=0.8, ls=":")
    axs[0, 0].set_ylabel("vakaların oranı"); axs[1, 0].set_ylabel("vakaların oranı")
    ax = axs[1, 2]
    ax.axis("off")
    h, l = axs[0, 0].get_legend_handles_labels()
    ax.legend(h, l, loc="center", fontsize=11, frameon=False)
    ax.text(0.5, 0.12, "noktalı çizgi: komşu ölçüm diskinin yakın kenarı\n(yatayda 52 − 7,2 ≈ 45 px, düşeyde 62 − 7,2 ≈ 55 px)",
            ha="center", fontsize=9, color="#444", transform=ax.transAxes)
    fig.suptitle("Şekil: Taşma deneyi (uyarlamalı eşik, iç şıklar B-C-D, ideal gürültüsüz şablon). Her adımda 3 şık x 20 soru = 60 vaka.",
                 fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(path, dpi=130)
    plt.close(fig)


def write_md(rows, th, path):
    def px(v):                                   # bazı türlerde "taşma" çizgi kalınlığıdır; mm karşılığı yine px x 0,212
        return "—" if v is None else f"{v} px ({v * MM_PER_PX:.1f} mm)"
    L = ["# Taşma deneyi sonuçları", "",
         "Ölçüm: boş şablon + yapay işaret -> gerçek okuma hattı (`grade.read_sheet`). İç şıklar B/C/D, 20 soru, ideal koşul (kamera gürültüsü yok).",
         f"1 piksel ≈ {MM_PER_PX:.3f} mm (A4 baskı, 15 mm kenar boşluğu). BUBBLE_R = {C.BUBBLE_R} px (≈ {C.BUBBLE_R * MM_PER_PX:.1f} mm), "
         f"şık aralığı {C.OPT_STEP} px (≈ {C.OPT_STEP * MM_PER_PX:.1f} mm), satır aralığı {C.ROW_STEP} px (≈ {C.ROW_STEP * MM_PER_PX:.1f} mm).",
         f"Karar parametreleri: FILL_THRESHOLD={C.FILL_THRESHOLD}, FILL_REL={C.FILL_REL}, ölçüm diski yarıçapı {C.FILL_DISC_FRAC * C.BUBBLE_R:.1f} px.", "",
         "| Yöntem | Tür | İlk bozulma | Baskın bozulma | Doğru ≤ %50 | İlk çoklu işaret | İlk yanlış şık | İlk sahte işaret |", "|---|---|---|---|---|---|---|---|"]
    for t in th:
        L.append(f"| {t['method']} | {KINDS[t['kind']][0]} | {px(t['first_fail'])} | {t['first_fail_class'] or '—'} | {px(t['half'])} | {px(t['first_multiple'])} | {px(t['first_wrong'])} | {px(t['first_spurious'])} |")
    L += ["", "Tanım: *ilk bozulma* = vakaların en az birinin doğru okunmadığı en küçük taşma; *baskın bozulma* = o adımda en sık görülen yanlış sonuç;",
          "*sahte işaret* = işaret çizilmeyen bir sorunun boş olmayan okunması. Ayrıntılı oranlar: `overflow_results.csv`."]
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
    print(f"bitti: {time.time() - t0:.0f} sn")


if __name__ == "__main__":
    main()
