# Aşama 7 · Düz görüntüyü kaydet ve şablonla hizayı kontrol et (#23) deney sonuçları (otomatik üretildi: `python -m src.experiments_stage7`)

## Tablo 1 · Doğrulama: köşe hatası σ → ölçülen / gerçek kayma (sentetik; 3 eğiklik × denemeler ortalaması)

| köşe hatası σ (px) | gerçek ort. kayma (px) | ölçülen ort. kayma (px) | ölçüm hatası (px) | geçerli baloncuk | 'hizalı' oranı | ölçülemeyen deneme (kayma > ±14 px) |
|---|---|---|---|---|---|---|
| 0 | 0.00 | 0.02 | 0.02 | %100 | %100 | 0/3 |
| 1 | 1.55 | 1.55 | 0.04 | %100 | %92 | 0/12 |
| 2 | 2.42 | 2.42 | 0.04 | %100 | %67 | 0/12 |
| 3 | 4.23 | 4.23 | 0.04 | %100 | %42 | 0/12 |
| 5 | 7.84 | 7.59 | 0.04 | %95 | %17 | 0/12 |
| 8 | 9.21 | 8.68 | 0.03 | %75 | %0 | 2/12 |

## Tablo 2 · Gerçek fotoğraflar (kaba demo köşeleri; düz görüntü kaydedildi: `outputs/flat/<foto>_flat.png`)

| fotoğraf | ort. kayma (px) | ≤3 px oranı | ≤6 px oranı | geçerli baloncuk | global (dx, dy) | afin düzeltme sonrası kalan (px) | hizalı mı |
|---|---|---|---|---|---|---|---|
| sheetA_dim_light | 4.1 | %21 | %100 | %100 | (-3.4, -2.1) | 0.9 | hayır |
| sheetA_flat | 4.9 | %14 | %67 | %100 | (-2.0, -4.5) | 0.8 | hayır |
| sheetA_right_tilt | 6.1 | %7 | %41 | %100 | (-3.4, -5.3) | 0.9 | hayır |
| sheetB_flat | 4.4 | %27 | %77 | %100 | (-3.5, -2.0) | 0.9 | hayır |
| sheetB_left_tilt | 6.8 | %0 | %31 | %100 | (-5.4, -4.0) | 0.6 | hayır |
| sheetB_shadow | 5.7 | %0 | %49 | %100 | (-3.8, -4.6) | 1.0 | hayır |
| sheetC_flat | 3.6 | %45 | %86 | %100 | (-2.8, -1.3) | 0.8 | hayır |
| sheetC_top_tilt | 7.0 | %0 | %13 | %100 | (-5.5, -4.2) | 1.0 | hayır |
| sheetD_flat | 2.9 | %56 | %100 | %100 | (-2.0, -1.5) | 0.8 | evet |
| sheetD_right_tilt | 3.8 | %31 | %97 | %100 | (-2.6, -3.1) | 1.3 | hayır |
| sheetE_flat | 5.8 | %0 | %54 | %100 | (-4.6, -3.1) | 0.8 | hayır |
| sheetE_left_tilt | 7.1 | %0 | %14 | %100 | (-6.7, +1.8) | 1.0 | hayır |
| sheetF_flat | 5.4 | %0 | %64 | %100 | (-4.8, -2.0) | 0.7 | hayır |
| sheetF_tilt_shadow | 5.2 | %13 | %68 | %100 | (-4.9, +0.4) | 0.9 | hayır |

Özet: 1/14 fotoğraf 'hizalı'; ortalama kayma 5.2 px; afin düzeltme sonrası ortalama kalan 0.9 px. Ölçüm süresi ≈ 0.8 sn/foto.
