# Aşama 6 · Bilinear interpolasyon (#22) deney sonuçları (otomatik üretildi: `python -m src.experiments_stage6`)

## Tablo 1 · Sentetik, gerçek referanslı (düzleştirilmiş çıktı ile kusursuz şablon karşılaştırması; köşeler kusursuz)

| fotoğraf ölçeği | eğiklik | yöntem | MAE (keskin şablon) | PSNR (dB) | MAE (3×3 yumuşak şablon, tanı) | keskinlik (Sobel; şablon=58.6) | baloncuk ort. hatası | süre (sn) |
|---|---|---|---|---|---|---|---|---|
| 960x1280 | düz (hafif dönük) | nearest | 3.92 | 22.1 | 3.11 | 51.5 | 0.00 | 0.124 |
| 960x1280 | düz (hafif dönük) | bilinear | 4.65 | 22.9 | 1.08 | 48.1 | 0.00 | 0.156 |
| 960x1280 | orta eğik | nearest | 4.07 | 21.9 | 3.16 | 51.5 | 0.00 | 0.061 |
| 960x1280 | orta eğik | bilinear | 4.82 | 22.7 | 1.17 | 47.7 | 0.00 | 0.102 |
| 960x1280 | güçlü eğik | nearest | 4.88 | 20.9 | 3.49 | 51.3 | 0.00 | 0.063 |
| 960x1280 | güçlü eğik | bilinear | 5.81 | 21.5 | 1.80 | 45.4 | 0.00 | 0.103 |
| 1920x2560 | düz (hafif dönük) | nearest | 1.99 | 27.5 | 3.23 | 54.9 | 0.00 | 0.061 |
| 1920x2560 | düz (hafif dönük) | bilinear | 2.39 | 27.9 | 2.64 | 53.3 | 0.00 | 0.162 |
| 1920x2560 | orta eğik | nearest | 2.07 | 27.1 | 3.21 | 54.9 | 0.00 | 0.055 |
| 1920x2560 | orta eğik | bilinear | 2.48 | 27.7 | 2.55 | 53.1 | 0.00 | 0.093 |
| 1920x2560 | güçlü eğik | nearest | 2.54 | 25.3 | 3.15 | 54.6 | 0.00 | 0.063 |
| 1920x2560 | güçlü eğik | bilinear | 3.02 | 26.0 | 2.08 | 51.9 | 0.00 | 0.108 |

## Tablo 2 · Gerçek fotoğraflar: yöntem farkı (referans: 4×4 alt örnekli bilinear = piksel alanı ortalaması), grup ortalaması

| grup | yöntem | MAE vs referans | baloncuk hatası vs referans | süre (sn) |
|---|---|---|---|---|
| 3 orijinal (3024×4032) | nearest | 3.72 | 0.85 | 0.053 |
| 3 orijinal (3024×4032) | bilinear | 1.83 | 0.31 | 0.093 |
| 3 orijinal (3024×4032) | bilinear + ön küçültme | 1.60 | 0.28 | 0.226 |
| 3 orijinal (3024×4032) | referans (4×4 alt örnek) | 0 | 0 | 1.664 |
| 11 sıkıştırılmış (960×1280) | nearest | 2.46 | 0.93 | 0.055 |
| 11 sıkıştırılmış (960×1280) | bilinear | 0.24 | 0.16 | 0.105 |
| 11 sıkıştırılmış (960×1280) | bilinear + ön küçültme | 0.24 | 0.16 | 0.154 |
| 11 sıkıştırılmış (960×1280) | referans (4×4 alt örnek) | 0 | 0 | 1.381 |

## Tablo 3 · Fotoğraf bazında (MAE vs referans)

| fotoğraf | boyut | nearest | bilinear | bilinear + ön küçültme |
|---|---|---|---|---|
| sheetA_dim_light | 960x1280 | 2.50 | 0.24 | 0.24 |
| sheetA_flat | 3024x4032 | 4.26 | 2.21 | 1.75 |
| sheetA_right_tilt | 3024x4032 | 3.96 | 1.96 | 1.74 |
| sheetB_flat | 3024x4032 | 2.94 | 1.31 | 1.31 |
| sheetB_left_tilt | 960x1280 | 2.41 | 0.25 | 0.25 |
| sheetB_shadow | 960x1280 | 2.29 | 0.24 | 0.24 |
| sheetC_flat | 960x1280 | 2.75 | 0.24 | 0.24 |
| sheetC_top_tilt | 990x1280 | 2.35 | 0.25 | 0.25 |
| sheetD_flat | 960x1280 | 2.58 | 0.23 | 0.23 |
| sheetD_right_tilt | 960x1280 | 2.37 | 0.25 | 0.25 |
| sheetE_flat | 960x1280 | 2.65 | 0.28 | 0.28 |
| sheetE_left_tilt | 960x1280 | 2.45 | 0.23 | 0.23 |
| sheetF_flat | 960x1280 | 2.50 | 0.24 | 0.24 |
| sheetF_tilt_shadow | 960x1280 | 2.18 | 0.23 | 0.23 |
