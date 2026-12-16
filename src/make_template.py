"""Cevap kağıdı şablonunu (boş ve doldurulmuş örnek) üretir.

Bu dosya sadece kâğıdı çiziyor, OMR akışının parçası değil; o yüzden PIL'i burada
rahatça kullanabiliyoruz. Okuma ve işleme tarafında PIL sadece dosya okumak için.

Kullanım:  python -m src.make_template
Çıktı:     data/template_blank.png, data/template_filled.png, data/answer_sheet.pdf
"""
import random
from PIL import Image, ImageDraw, ImageFont
from . import config as C

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONTB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def draw_sheet(answers=None, name_filled=False):
    """answers: None (boş kağıt) veya 20 elemanlı liste ('A'..'E', None=boş, 'AB'=çift)."""
    img = Image.new("L", (C.WARP_W, C.WARP_H), 255)
    d = ImageDraw.Draw(img)
    # kalın dış çerçeve (kontur bulma bu çerçeveyi arıyor)
    d.rectangle([6, 6, C.WARP_W - 7, C.WARP_H - 7], outline=0, width=6)

    d.text((C.WARP_W // 2, 70), "CEVAP KAĞIDI", font=ImageFont.truetype(FONTB, 38), fill=0, anchor="mm")
    f = ImageFont.truetype(FONT, 20)
    d.text((60, 140), "Ad Soyad: ______________________________", font=f, fill=0)
    d.text((60, 185), "Numara:   ______________________", font=f, fill=0)
    d.text((C.WARP_W - 60, 185), "Tarih: ____________", font=f, fill=0, anchor="ra")
    d.text((C.WARP_W // 2, 245), "Doğru şıkkın baloncuğunu tamamen kara kalemle doldurun.",
           font=ImageFont.truetype(FONT, 17), fill=60, anchor="mm")

    fh = ImageFont.truetype(FONTB, 18)
    for q in range(C.NUM_QUESTIONS):
        cx0, cy = C.bubble_center(q, 0)
        d.text((cx0 - 40, cy), f"{q + 1}.", font=fh, fill=0, anchor="rm")
        for o, letter in enumerate(C.OPTIONS):
            cx, cy = C.bubble_center(q, o)
            r = C.BUBBLE_R
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=0, width=2)
            if q < C.ROWS_PER_COL:   # harfleri sadece sütunun başında göster
                pass
            if q % C.ROWS_PER_COL == 0:
                d.text((cx, cy - 30), letter, font=fh, fill=0, anchor="mm")
            if answers and answers[q] and letter in answers[q]:
                d.ellipse([cx - r + 2, cy - r + 2, cx + r - 2, cy + r - 2], fill=15)
    return img


def sample_answers(seed=1):
    """Örnek bir öğrenci: çoğu doğru, birkaç yanlış, bir boş ve bir çift işaretli soru var."""
    rnd = random.Random(seed)
    ans = list(C.ANSWER_KEY)
    wrong = rnd.sample(range(C.NUM_QUESTIONS), 5)
    for q in wrong[:3]:
        ans[q] = rnd.choice([o for o in C.OPTIONS if o != ans[q]])
    ans[wrong[3]] = None                       # boş
    ans[wrong[4]] = ans[wrong[4]] + rnd.choice([o for o in C.OPTIONS if o != ans[wrong[4]]])  # çift
    return ans


def a4_pdf(sheet, path, dpi=200, margin_mm=15):
    """Kâğıdı A4 sayfaya kenar boşluğuyla yerleştirir ki yazıcı çerçeveyi kesmesin."""
    pw, ph = int(8.27 * dpi), int(11.69 * dpi)
    m = int(margin_mm / 25.4 * dpi)
    w = pw - 2 * m
    h = int(w * sheet.height / sheet.width)
    page = Image.new("RGB", (pw, ph), "white")
    page.paste(sheet.convert("RGB").resize((w, h), Image.LANCZOS), (m, m))
    page.save(path, resolution=float(dpi))


if __name__ == "__main__":
    draw_sheet().save("data/template_blank.png")
    draw_sheet(sample_answers()).save("data/template_filled.png")
    a4_pdf(draw_sheet(), "data/answer_sheet.pdf")
    print("sample:", sample_answers())
    print("key:   ", C.ANSWER_KEY)
