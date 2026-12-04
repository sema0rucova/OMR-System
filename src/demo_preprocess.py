"""Ön işleme demosu: gerçek fotoğrafta gri + farklı sigma ile blur karşılaştırması.
Çalıştırma:  python -m src.demo_preprocess      Çıktı: outputs/preprocess_demo.png
"""
import numpy as np
from PIL import Image, ImageDraw
from . import preprocess as P

gray = P.load_gray("data/photos/sheetA_flat.jpg")
crop = gray[1350:1750, 700:1300]                       # birkaç soru + baloncuk (tam çözünürlük)
panels = [("gri (blur yok)", crop)] + [(f"Gaussian blur sigma={s}", P.gaussian_blur(crop, s)) for s in (1, 2, 4)]
h, w = crop.shape
sheet = Image.new("L", (2 * w, 2 * (h + 30)), 255)
d = ImageDraw.Draw(sheet)
for i, (title, im) in enumerate(panels):
    x, y = (i % 2) * w, (i // 2) * (h + 30)
    sheet.paste(Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)), (x, y + 30))
    d.text((x + 8, y + 8), title, fill=0)
sheet.save("outputs/preprocess_demo.png")
print("outputs/preprocess_demo.png kaydedildi", sheet.size)
