# Aşama 2 · Deney sonuçları (otomatik üretildi: `python -m src.figures_stage2`)

## Tablo 1 · Sentetik görüntüler: kenar F1 (temiz + gürültülü + düşük kontrast, 9 görüntü ortalaması, tolerans 2 px)

| σ | eşik | F1 (NMS yok) | F1 (NMS var) | precision (NMS yok) | recall (NMS yok) |
|---|---|---|---|---|---|
| 0 | Otsu | 0.42 | 0.39 | 0.38 | 1.00 |
| 0 | rel 0.1 | 0.25 | 0.18 | 0.17 | 1.00 |
| 0 | rel 0.2 | 0.47 | 0.42 | 0.41 | 1.00 |
| 0 | rel 0.3 | 0.76 | 0.68 | 0.67 | 1.00 |
| 1 | Otsu | 1.00 | 1.00 | 1.00 | 1.00 |
| 1 | rel 0.1 | 0.45 | 0.38 | 0.39 | 1.00 |
| 1 | rel 0.2 | 0.87 | 0.73 | 0.80 | 1.00 |
| 1 | rel 0.3 | 1.00 | 0.99 | 0.99 | 1.00 |
| 1.5 | Otsu | 1.00 | 1.00 | 1.00 | 1.00 |
| 1.5 | rel 0.1 | 0.52 | 0.43 | 0.41 | 1.00 |
| 1.5 | rel 0.2 | 0.92 | 0.93 | 0.85 | 1.00 |
| 1.5 | rel 0.3 | 0.99 | 1.00 | 0.98 | 1.00 |
| 2 | Otsu | 0.93 | 1.00 | 0.87 | 1.00 |
| 2 | rel 0.1 | 0.58 | 0.55 | 0.42 | 1.00 |
| 2 | rel 0.2 | 0.84 | 0.99 | 0.73 | 1.00 |
| 2 | rel 0.3 | 0.92 | 1.00 | 0.85 | 1.00 |
| 3 | Otsu | 0.79 | 1.00 | 0.65 | 1.00 |
| 3 | rel 0.1 | 0.55 | 0.84 | 0.38 | 1.00 |
| 3 | rel 0.2 | 0.67 | 1.00 | 0.51 | 1.00 |
| 3 | rel 0.3 | 0.75 | 1.00 | 0.59 | 1.00 |

## Tablo 2 · Morfoloji (sentetik, gürültüye açık (σ=1, rel 0.15, gürültü 30); 12 görüntü ortalaması)

| başlangıç haritası | işlem | precision | recall | F1 | sınırda kopukluk | tek kalan piksel oranı | yoğunluk |
|---|---|---|---|---|---|---|---|
| kalın | yok | 0.24 | 1.00 | 0.39 | 0.00 | 0.064 | 0.116 |
| kalın | closing kare3 | 0.19 | 1.00 | 0.32 | 0.00 | 0.022 | 0.159 |
| kalın | closing disk5 | 0.18 | 1.00 | 0.30 | 0.00 | 0.018 | 0.175 |
| kalın | closing kare5 | 0.13 | 1.00 | 0.23 | 0.00 | 0.006 | 0.240 |
| kalın | closing kare9 | 0.06 | 1.00 | 0.11 | 0.00 | 0.000 | 0.596 |
| kalın | opening kare3 | 0.97 | 0.99 | 0.98 | 2.00 | 0.000 | 0.028 |
| kalın | dilation kare3 | 0.09 | 1.00 | 0.16 | 0.00 | 0.000 | 0.397 |
| kalın | closing kare3 + opening cross3 | 0.33 | 1.00 | 0.49 | 0.25 | 0.000 | 0.092 |
| ince/NMS | yok | 0.09 | 1.00 | 0.16 | 0.17 | 0.096 | 0.082 |
| ince/NMS | closing kare3 | 0.07 | 1.00 | 0.13 | 0.17 | 0.031 | 0.124 |
| ince/NMS | closing disk5 | 0.09 | 1.00 | 0.17 | 0.08 | 0.024 | 0.141 |
| ince/NMS | closing kare5 | 0.08 | 1.00 | 0.14 | 0.00 | 0.008 | 0.208 |
| ince/NMS | closing kare9 | 0.05 | 1.00 | 0.09 | 0.00 | 0.000 | 0.572 |
| ince/NMS | opening kare3 | 0.00 | 0.00 | 0.00 | 1.00 | 0.000 | 0.000 |
| ince/NMS | dilation kare3 | 0.07 | 1.00 | 0.12 | 0.00 | 0.000 | 0.369 |
| ince/NMS | closing kare3 + opening cross3 | 0.03 | 0.15 | 0.05 | 21.58 | 0.000 | 0.047 |

## Tablo 2 · Morfoloji (sentetik, iyi ayarlı (σ=2, rel 0.3, gürültü 14); 12 görüntü ortalaması)

| başlangıç haritası | işlem | precision | recall | F1 | sınırda kopukluk | tek kalan piksel oranı | yoğunluk |
|---|---|---|---|---|---|---|---|
| kalın | yok | 0.86 | 0.99 | 0.92 | 0.75 | 0.000 | 0.039 |
| kalın | closing kare3 | 0.86 | 0.99 | 0.92 | 0.75 | 0.000 | 0.039 |
| kalın | closing disk5 | 0.86 | 0.99 | 0.92 | 0.75 | 0.000 | 0.039 |
| kalın | closing kare5 | 0.86 | 0.99 | 0.92 | 0.75 | 0.000 | 0.039 |
| kalın | closing kare9 | 0.86 | 0.99 | 0.92 | 0.50 | 0.000 | 0.039 |
| kalın | opening kare3 | 0.86 | 0.97 | 0.91 | 1.42 | 0.000 | 0.038 |
| kalın | dilation kare3 | 0.66 | 0.99 | 0.79 | 0.75 | 0.000 | 0.053 |
| kalın | closing kare3 + opening cross3 | 0.86 | 0.98 | 0.92 | 1.17 | 0.000 | 0.038 |
| ince/NMS | yok | 1.00 | 0.99 | 1.00 | 0.75 | 0.000 | 0.007 |
| ince/NMS | closing kare3 | 1.00 | 0.99 | 1.00 | 0.75 | 0.000 | 0.007 |
| ince/NMS | closing disk5 | 1.00 | 0.99 | 1.00 | 0.75 | 0.000 | 0.007 |
| ince/NMS | closing kare5 | 1.00 | 0.99 | 1.00 | 0.75 | 0.000 | 0.007 |
| ince/NMS | closing kare9 | 1.00 | 0.99 | 1.00 | 0.50 | 0.000 | 0.007 |
| ince/NMS | opening kare3 | 0.00 | 0.00 | 0.00 | 1.00 | 0.000 | 0.000 |
| ince/NMS | dilation kare3 | 1.00 | 0.99 | 1.00 | 0.75 | 0.000 | 0.021 |
| ince/NMS | closing kare3 + opening cross3 | 0.00 | 0.00 | 0.00 | 1.00 | 0.000 | 0.000 |

## Tablo 3 · 14 gerçek fotoğraf (en uzun kenar ≤ 640 px), ortalama

| σ | eşik | NMS | kenar yoğunluğu | tek kalan oranı | kalınlık göstergesi | süre (sn) |
|---|---|---|---|---|---|---|
| 0 | Otsu | yok | 0.054 | 0.0023 | 0.13 | 0.018 |
| 1 | Otsu | yok | 0.061 | 0.0044 | 0.28 | 0.033 |
| 1.5 | Otsu | yok | 0.066 | 0.0002 | 0.39 | 0.038 |
| 2 | Otsu | yok | 0.077 | 0.0001 | 0.50 | 0.046 |
| 3 | Otsu | yok | 0.085 | 0.0000 | 0.62 | 0.052 |
| 2 | rel 0.1 | yok | 0.161 | 0.0001 | 0.56 | 0.043 |
| 2 | rel 0.2 | yok | 0.094 | 0.0001 | 0.55 | 0.046 |
| 2 | rel 0.3 | yok | 0.069 | 0.0001 | 0.47 | 0.040 |
| 2 | Otsu | var | 0.019 | 0.0006 | 0.00 | 0.054 |

## Tablo 4 · Gerçek fotoğraflarda kenar haritasının bağlantılılığı (σ=1.5, Otsu; 8-komşuluk bileşenleri)

| varyant | kenar piksel sayısı | en büyük bileşen (px) | ≥20 px bileşen sayısı |
|---|---|---|---|
| kalın (NMS yok) | 19390 | 8032 | 44.4 |
| ince (NMS), closing yok | 5798 | 1643 | 34.0 |
| ince (NMS) + closing kare 3 | 7599 | 3938 | 45.8 |
| ince (NMS) + closing kare 5 | 10459 | 5848 | 48.6 |

## Tablo 5 · Gerçek fotoğraflarda morfoloji (σ=1.5, Otsu, NMS yok başlangıç haritası)

| işlem | yoğunluk | tek kalan oranı | kalınlık göstergesi | süre (sn) |
|---|---|---|---|---|
| yok | 0.066 | 0.0002 | 0.39 | 0.0000 |
| closing kare3 | 0.072 | 0.0001 | 0.60 | 0.0007 |
| closing disk5 | 0.073 | 0.0001 | 0.61 | 0.0008 |
| closing kare5 | 0.074 | 0.0001 | 0.63 | 0.0011 |
| closing kare9 | 0.075 | 0.0000 | 0.64 | 0.0032 |
| opening kare3 | 0.058 | 0.0000 | 0.44 | 0.0007 |
| dilation kare3 | 0.102 | 0.0000 | 0.70 | 0.0004 |
| closing kare3 + opening cross3 | 0.071 | 0.0000 | 0.61 | 0.0010 |
| closing disk5 + opening cross3 | 0.072 | 0.0000 | 0.61 | 0.0013 |
