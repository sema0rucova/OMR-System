# Aşama 5 · Ters eşleme (#21) deney sonuçları (otomatik üretildi: `python -m src.experiments_stage5`)

## Tablo 1 · İleri ve ters eşleme: delik, çoklu isabet, kapsama (çıktı 850×1100)

| fotoğraf ölçeği | eğiklik | ileri: delik oranı | ileri: ≥2 isabet oranı | ters: geçersiz piksel oranı | yerel ölçek min / ort. / maks. |
|---|---|---|---|---|---|
| 960x1280 | düz (hafif dönük) | 55.7% | 0.0% | 0.0% | 0.66 / 0.67 / 0.67 |
| 960x1280 | orta eğik | 56.6% | 0.0% | 0.0% | 0.56 / 0.66 / 0.77 |
| 960x1280 | güçlü eğik | 65.5% | 0.0% | 0.0% | 0.38 / 0.57 / 0.88 |
| 3024x4032 | düz (hafif dönük) | 0.0% | 100.0% | 0.0% | 2.09 / 2.10 / 2.10 |
| 3024x4032 | orta eğik | 0.0% | 99.5% | 0.0% | 1.78 / 2.07 / 2.41 |
| 3024x4032 | güçlü eğik | 0.0% | 85.5% | 0.0% | 1.21 / 1.80 / 2.77 |

## Tablo 2 · Süre ve tutarlılık (tam boyut 850×1100)

| eğiklik | süre (sn, medyan) | ileri-geri hatası (en büyük, piksel) |
|---|---|---|
| düz (hafif dönük) | 0.015 | 9.1e-13 |
| orta eğik | 0.014 | 5.7e-13 |
| güçlü eğik | 0.017 | 8.0e-13 |

## Tablo 3 · 14 gerçek fotoğraf, kaba köşelerle uçtan uca makullük (en uzun kenar ≤ 640 px)

| fotoğraf | halka isabet oranı | kaynak içinde kalan piksel | köşeler dışbükey | süre (sn) |
|---|---|---|---|---|
| sheetA_dim_light | 92% | 100.0% | evet | 0.023 |
| sheetA_flat | 80% | 100.0% | evet | 0.026 |
| sheetA_right_tilt | 53% | 100.0% | evet | 0.026 |
| sheetB_flat | 82% | 100.0% | evet | 0.022 |
| sheetB_left_tilt | 53% | 100.0% | evet | 0.022 |
| sheetB_shadow | 68% | 100.0% | evet | 0.022 |
| sheetC_flat | 94% | 100.0% | evet | 0.021 |
| sheetC_top_tilt | 32% | 100.0% | evet | 0.023 |
| sheetD_flat | 100% | 100.0% | evet | 0.022 |
| sheetD_right_tilt | 97% | 100.0% | evet | 0.020 |
| sheetE_flat | 62% | 100.0% | evet | 0.023 |
| sheetE_left_tilt | 32% | 100.0% | evet | 0.023 |
| sheetF_flat | 70% | 100.0% | evet | 0.022 |
| sheetF_tilt_shadow | 73% | 100.0% | evet | 0.051 |

## Tablo 4 · Tanı: kaba köşeler birkaç piksel oynatılırsa isabet (rastgele yerel arama, her köşe ±3 px adımlarla)

| fotoğraf | isabet (kaba köşe) | isabet (oynatılmış köşe) | en büyük köşe kayması (px, 640 ölçeğinde) |
|---|---|---|---|
| sheetA_dim_light | 92% | 100% | 2.1 |
| sheetA_flat | 80% | 100% | 1.2 |
| sheetA_right_tilt | 53% | 100% | 1.6 |
| sheetB_flat | 82% | 100% | 2.1 |
| sheetB_left_tilt | 53% | 100% | 2.9 |
| sheetB_shadow | 68% | 100% | 2.9 |
| sheetC_flat | 94% | 100% | 2.1 |
| sheetC_top_tilt | 32% | 100% | 5.2 |
| sheetD_flat | 100% | 100% | 0.0 |
| sheetD_right_tilt | 97% | 100% | 1.2 |
| sheetE_flat | 62% | 100% | 2.1 |
| sheetE_left_tilt | 32% | 100% | 2.5 |
| sheetF_flat | 70% | 100% | 4.5 |
| sheetF_tilt_shadow | 73% | 100% | 4.3 |

Ortalama isabet: 71% (14 fotoğraf, 100 baloncuk).
