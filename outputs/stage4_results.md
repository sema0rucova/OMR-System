# Aşama 4 · Homografi deney sonuçları (otomatik üretildi: `python -m src.experiments_stage4`)

## Tablo 1 · Sayısal doğruluk (300 rastgele dörtgen; köşe hatası = H(köşe) − hedef, piksel)

| fotoğraf ölçeği | normalizasyon | köşe hatası (en büyük) | köşe hatası (ort.) | gidiş-dönüş hatası (en büyük) | sistem koşul sayısı (medyan) |
|---|---|---|---|---|---|
| 960x1280 | yok | 5.3e-13 | 2.5e-13 | 9.1e-13 | 4.2e+06 |
| 960x1280 | var | 6.9e-13 | 3.1e-13 | 1.1e-12 | 3.4e+00 |
| 3024x4032 | yok | 7.4e-13 | 2.4e-13 | 6.8e-13 | 1.3e+07 |
| 3024x4032 | var | 7.2e-13 | 3.1e-13 | 6.8e-13 | 3.4e+00 |

## Tablo 2 · Köşe hatası → baloncuk merkezi kayması (düz sayfa pikseli; 300 deneme × 100 baloncuk)

| eğiklik | köşe σ (px) | ort. kayma | %95 kayma | en büyük | kayma > yarıçap/2 (6 px) | kayma > yarıçap (12 px) |
|---|---|---|---|---|---|---|
| düz (hafif dönük) | 0 | 0.00 | 0.00 | 0.00 | 0.0% | 0.0% |
| düz (hafif dönük) | 0.5 | 0.57 | 1.17 | 2.26 | 0.0% | 0.0% |
| düz (hafif dönük) | 1 | 1.14 | 2.33 | 4.53 | 0.0% | 0.0% |
| düz (hafif dönük) | 2 | 2.27 | 4.66 | 9.08 | 1.0% | 0.0% |
| düz (hafif dönük) | 3 | 3.41 | 7.00 | 13.66 | 9.5% | 0.1% |
| düz (hafif dönük) | 5 | 5.69 | 11.65 | 22.92 | 40.9% | 4.2% |
| orta eğik | 0 | 0.00 | 0.00 | 0.00 | 0.0% | 0.0% |
| orta eğik | 0.5 | 0.57 | 1.16 | 2.03 | 0.0% | 0.0% |
| orta eğik | 1 | 1.14 | 2.32 | 4.07 | 0.0% | 0.0% |
| orta eğik | 2 | 2.27 | 4.65 | 8.16 | 1.0% | 0.0% |
| orta eğik | 3 | 3.41 | 6.97 | 12.26 | 9.8% | 0.0% |
| orta eğik | 5 | 5.69 | 11.62 | 20.54 | 40.9% | 4.2% |
| güçlü eğik | 0 | 0.00 | 0.00 | 0.00 | 0.0% | 0.0% |
| güçlü eğik | 0.5 | 0.68 | 1.41 | 2.67 | 0.0% | 0.0% |
| güçlü eğik | 1 | 1.37 | 2.83 | 5.34 | 0.0% | 0.0% |
| güçlü eğik | 2 | 2.73 | 5.65 | 10.69 | 3.7% | 0.0% |
| güçlü eğik | 3 | 4.10 | 8.48 | 16.06 | 19.3% | 0.5% |
| güçlü eğik | 5 | 6.83 | 14.17 | 26.85 | 52.5% | 10.6% |

## Tablo 3 · Homografi (4 köşe) ve afin alternatifleri, kusursuz köşelerle konum hatası (düz sayfa pikseli, 100 baloncuk)

| eğiklik | homografi ort. | homografi en büyük | afin-3 köşe ort. | afin-3 en büyük | afin-4 köşe (en küçük kare) ort. | afin-4 en büyük | afin-4: kayma > 12 px baloncuk |
|---|---|---|---|---|---|---|---|
| düz (hafif dönük) | 2.0e-13 | 4.8e-13 | 2.0 | 3.2 | 1.5 | 1.7 | 0% |
| orta eğik | 1.6e-13 | 3.8e-13 | 82.9 | 147.0 | 63.8 | 71.0 | 100% |
| güçlü eğik | 2.3e-13 | 4.8e-13 | 213.8 | 429.2 | 170.8 | 197.4 | 100% |

Süre: `compute_homography` ≈ 273 µs / çağrı.
