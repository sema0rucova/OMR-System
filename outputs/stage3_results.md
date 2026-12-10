# Aşama 3 sonuçları (#14–#17): kâğıt köşelerini bulma

14 fotoğraf, aynı warp + #23 hizalama ölçümü + cevap okuma. Yöntem seçimi aynı fotoğraflarda yapıldı (bağımsız test seti yok).

## Tablo 1 — Yöntem karşılaştırması (14 fotoğraf)

| Köşe yöntemi | ort. kayma (px) | medyan kayma (px) | hizalı (≤3 px, ≥%90 ≤6 px) | ≤3 px baloncuk oranı | okuma doğruluğu | tam puan |
|---|---|---|---|---|---|---|
| kaba (uç nokta) | 5.21 | 5.31 | 1/14 | %15 | %99.6 | 13/14 |
| zarf dörtgeni | 7.43 | 7.41 | 0/14 | %0 | %99.6 | 13/14 |
| zarf + çizgi uydurma | 6.90 | 7.07 | 0/14 | %0 | %99.6 | 13/14 |
| zarf + çizgi + ince hizalama | 0.57 | 0.58 | 14/14 | %100 | %100.0 | 14/14 |

Köşe tutarlılığı (aynı baskı geometrisi varsayımıyla): ölçülen kaymayı açıklayan 'gerçek kâğıt köşesi'nin fotoğraflar arası standart sapması (px; düşük = köşeler fotoğraftan fotoğrafa daha tutarlı): kaba (uç nokta): 2.71; zarf dörtgeni: 2.78; zarf + çizgi uydurma: 2.07.

Köşe bulma süresi (yük hariç): ortalama 0.09 s, en yavaş 0.12 s.

Sistematik kayma (14 fotoğrafın medyan dx, dy ortalaması): kaba (uç nokta): (-3.97, -2.53) px; zarf dörtgeni: (-4.67, -5.49) px; zarf + çizgi uydurma: (-2.76, -5.71) px; zarf + çizgi + ince hizalama: (+0.02, +0.04) px

## Tablo 2 — Fotoğraf bazında (nihai: zarf + çizgi + ince hizalama)

| foto | ort. kayma (px) | ≤3 px oranı | dx | dy | hizalı | okuma | puan (doğru) |
|---|---|---|---|---|---|---|---|
| sheetA_dim_light | 0.53 | %100 | -0.00 | +0.03 | evet | %100 | 20 (20) |
| sheetA_flat | 0.67 | %100 | -0.01 | +0.05 | evet | %100 | 20 (20) |
| sheetA_right_tilt | 0.64 | %100 | -0.01 | +0.07 | evet | %100 | 20 (20) |
| sheetB_flat | 0.53 | %100 | +0.02 | +0.06 | evet | %100 | 16 (16) |
| sheetB_left_tilt | 0.64 | %100 | +0.05 | +0.06 | evet | %100 | 16 (16) |
| sheetB_shadow | 0.45 | %100 | +0.05 | -0.00 | evet | %100 | 16 (16) |
| sheetC_flat | 0.62 | %100 | +0.05 | +0.04 | evet | %100 | 15 (15) |
| sheetC_top_tilt | 0.68 | %100 | +0.05 | +0.02 | evet | %100 | 15 (15) |
| sheetD_flat | 0.47 | %100 | +0.08 | +0.03 | evet | %100 | 17 (17) |
| sheetD_right_tilt | 0.56 | %100 | +0.01 | +0.07 | evet | %100 | 17 (17) |
| sheetE_flat | 0.55 | %100 | +0.02 | +0.03 | evet | %100 | 20 (20) |
| sheetE_left_tilt | 0.59 | %100 | +0.01 | +0.03 | evet | %100 | 20 (20) |
| sheetF_flat | 0.42 | %100 | +0.02 | +0.06 | evet | %100 | 7 (7) |
| sheetF_tilt_shadow | 0.60 | %100 | -0.00 | +0.05 | evet | %100 | 7 (7) |
