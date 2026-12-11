# Taşma deneyi sonuçları

Ölçüm: boş şablon + yapay işaret -> gerçek okuma hattı (`grade.read_sheet`). İç şıklar B/C/D, 20 soru, ideal koşul (kamera gürültüsü yok).
1 piksel ≈ 0.212 mm (A4 baskı, 15 mm kenar boşluğu). BUBBLE_R = 12 px (≈ 2.5 mm), şık aralığı 52 px (≈ 11.0 mm), satır aralığı 62 px (≈ 13.1 mm).
Karar parametreleri: FILL_THRESHOLD=0.4, FILL_REL=0.7, ölçüm diski yarıçapı 7.2 px.

| Yöntem | Tür | İlk bozulma | Baskın bozulma | Doğru ≤ %50 | İlk çoklu işaret | İlk yanlış şık | İlk sahte işaret |
|---|---|---|---|---|---|---|---|
| adaptive | Büyüyen leke (her yöne) | 31 px (6.6 mm) | blank | 31 px (6.6 mm) | 39 px (8.3 mm) | — | 49 px (10.4 mm) |
| adaptive | Yana kayma (komşu şığa doğru) | 11 px (2.3 mm) | blank | 11 px (2.3 mm) | — | 42 px (8.9 mm) | — |
| adaptive | Aşağı kayma (alt satıra doğru) | 11 px (2.3 mm) | blank | 11 px (2.3 mm) | — | — | 52 px (11.0 mm) |
| adaptive | 5 px kalın çizgi, uzunluk artar | — | — | — | — | — | — |
| adaptive | Komşuya uzanan çizgi, kalınlık artar | 9 px (1.9 mm) | multiple | 9 px (1.9 mm) | 9 px (1.9 mm) | — | — |
| otsu | Büyüyen leke (her yöne) | 42 px (8.9 mm) | multiple | 42 px (8.9 mm) | 42 px (8.9 mm) | — | 49 px (10.4 mm) |
| otsu | Yana kayma (komşu şığa doğru) | 11 px (2.3 mm) | blank | 11 px (2.3 mm) | — | 42 px (8.9 mm) | — |
| otsu | Aşağı kayma (alt satıra doğru) | 11 px (2.3 mm) | blank | 11 px (2.3 mm) | — | — | 52 px (11.0 mm) |
| otsu | 5 px kalın çizgi, uzunluk artar | — | — | — | — | — | — |
| otsu | Komşuya uzanan çizgi, kalınlık artar | 9 px (1.9 mm) | multiple | 9 px (1.9 mm) | 9 px (1.9 mm) | — | — |

Tanım: *ilk bozulma* = vakaların en az birinin doğru okunmadığı en küçük taşma; *baskın bozulma* = o adımda en sık görülen yanlış sonuç;
*sahte işaret* = işaret çizilmeyen bir sorunun boş olmayan okunması. Ayrıntılı oranlar: `overflow_results.csv`.
