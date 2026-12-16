"""Canlı demo için bozulmuş fotoğraflar üretir (data/demo/). Çalıştır: python -m src.make_demo_images
Orijinal fotoğraflara dokunmuyoruz, bozulan kopyalar; stres testindeki aynı fonksiyonları kullanıyoruz."""
import os

import numpy as np
from PIL import Image

from . import preprocess as P
from .experiments_stage9 import rng_noise, shadow

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "demo")


def save(gray, name):
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(np.clip(gray, 0, 255).astype(np.uint8)).save(os.path.join(OUT, name), quality=92)
    print("written:", name)


def main():
    g = P.load_gray("data/photos/sheetB_left_tilt.jpg")
    f = P.load_gray("data/photos/sheetF_tilt_shadow.jpg")
    save(P.gaussian_blur(g, 6.0), "blur6_sheetB.jpg")            # çok bulanık, anlaşılır bir hata vermesini bekliyoruz
    save(np.rot90(g, 1).copy(), "rot90_sheetB.jpg")              # 90° döndürülmüş, yönü bulup doğru okumalı
    save(shadow(f, 0.8), "shadow80_sheetF.jpg")                  # güçlü gölge, adaptive eşik sayesinde doğru okunmalı
    save(rng_noise(np.full_like(g, 110.0), 12), "no_paper.jpg")  # kâğıt yok, "paper not found" hatası vermeli


if __name__ == "__main__":
    main()
