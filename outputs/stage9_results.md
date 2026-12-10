# Aşama 9 sonuçları (#29–#31): uçtan uca doğruluk, parametre duyarlılığı, zor durumlar

Parametre ayarı ve stres testleri aynı 14 fotoğrafla yapıldı; bağımsız test seti yok. Zaman: bu makinede (tek çekirdek, saf Python/NumPy).

## Tablo 1 — Uçtan uca (`python -m src.main`), 14 fotoğraf

| foto | boyut | okuma | puan (doğru) | hizalı | kayma px | süre s |
|---|---|---|---|---|---|---|
| sheetA_dim_light | 960x1280 | %100 | 20 (20) | evet | 0.53 | 4.2 |
| sheetA_flat | 3024x4032 | %100 | 20 (20) | evet | 0.67 | 5.9 |
| sheetA_right_tilt | 3024x4032 | %100 | 20 (20) | evet | 0.64 | 6.0 |
| sheetB_flat | 3024x4032 | %100 | 16 (16) | evet | 0.53 | 4.8 |
| sheetB_left_tilt | 960x1280 | %100 | 16 (16) | evet | 0.64 | 3.8 |
| sheetB_shadow | 960x1280 | %100 | 16 (16) | evet | 0.45 | 4.6 |
| sheetC_flat | 960x1280 | %100 | 15 (15) | evet | 0.62 | 4.4 |
| sheetC_top_tilt | 990x1280 | %100 | 15 (15) | evet | 0.68 | 4.4 |
| sheetD_flat | 960x1280 | %100 | 17 (17) | evet | 0.47 | 4.2 |
| sheetD_right_tilt | 960x1280 | %100 | 17 (17) | evet | 0.56 | 4.5 |
| sheetE_flat | 960x1280 | %100 | 20 (20) | evet | 0.55 | 4.4 |
| sheetE_left_tilt | 960x1280 | %100 | 20 (20) | evet | 0.59 | 4.4 |
| sheetF_flat | 960x1280 | %100 | 7 (7) | evet | 0.42 | 3.8 |
| sheetF_tilt_shadow | 960x1280 | %100 | 7 (7) | evet | 0.60 | 4.3 |

Toplam: okuma doğruluğu %100.0 (280/280), tam puan 14/14, ortalama süre 4.5 s (en yavaş 6.0 s; 12 MP fotoğraflar daha yavaş).
İşaretli şıkların en düşük doluluğu (fotoğraf bazında min): 0.64; işaretsiz şıkların en yükseği: 0.00.

## Tablo 2 — Kenar/köşe parametrelerine duyarlılık

Varsayılana göre köşe farkı = aynı fotoğrafta bulunan köşelerin varsayılan ayarın köşelerinden en büyük uzaklığı (px, orijinal çözünürlük). Okuma doğruluğu yalnızca varsayılandan farklı ayarlarda tam hat çalıştırılarak ölçüldü.

| ayar | kâğıt bulundu | ort. köşe farkı | en büyük köşe farkı | okuma | tam puan |
|---|---|---|---|---|---|
| σ=1.0 | 14/14 | 0.1 | 0.6 | 100.0% | 14/14 |
| σ=1.5 (varsayılan) | 14/14 | 0.0 | 0.0 | (Tablo 1) | 14/14 |
| σ=2.0 | 14/14 | 0.1 | 0.3 | 100.0% | 14/14 |
| σ=3.0 | 14/14 | 0.3 | 0.7 | 100.0% | 14/14 |
| σ=4.0 | 14/14 | 0.4 | 1.0 | 100.0% | 14/14 |
| closing yok | 14/14 | 0.0 | 0.0 | 100.0% | 14/14 |
| closing kare 5 | 14/14 | 0.0 | 0.0 | 100.0% | 14/14 |
| closing disk 5 | 14/14 | 0.0 | 0.0 | 100.0% | 14/14 |
| NMS kapalı | 14/14 | 1.0 | 3.6 | 100.0% | 14/14 |
| eşik: max'ın %10'u | 14/14 | 0.0 | 0.0 | 100.0% | 14/14 |

## Tablo 3 — Doluluk eşiği ve bağıl kural (ince hizalanmış sayfalar, 280 soru; hata sayısı)

| t_fill | rel=0.5 | rel=0.7 | rel=0.9 |
|---|---|---|---|
| 0.05 | 0 | 0 | 0 |
| 0.10 | 0 | 0 | 0 |
| 0.20 | 0 | 0 | 0 |
| 0.30 | 0 | 0 | 0 |
| 0.40 | 0 | 0 | 0 |
| 0.50 | 0 | 0 | 0 |
| 0.60 | 0 | 0 | 0 |
| 0.70 | 4 | 4 | 4 |
| 0.80 | 4 | 4 | 4 |
| 0.90 | 5 | 5 | 5 |

## Tablo 4 — İkilileştirme yöntemi (ince hizalanmış sayfalar)

| yöntem | hata (280 soruda) | doğruluk |
|---|---|---|
| otsu (cevap alanı) | 0 | %100.0 |
| yerel ortalama (61, c=0.15) | 0 | %100.0 |
| sabit 128 | 15 | %94.6 |
| sabit 100 | 121 | %56.8 |
| sabit 160 | 0 | %100.0 |

## Tablo 5 — Stres testleri (3 fotoğraf × 22 durum)

Durum: **ok** = 20 sorunun hepsi doğru okundu; **yanlış okuma** = program puan verdi ama en az bir soruyu yanlış okudu (sessiz hata); **kâğıt bulunamadı / şablon eşleşmedi** = program anlaşılır hata verdi.

| bozulma | D_flat | B_left_tilt | F_tilt_shadow |
|---|---|---|---|
| orijinal | ok (%100) | ok (%100) | ok (%100) |
| gürültü σ=10 | ok (%100) | ok (%100) | ok (%100) |
| gürültü σ=25 | ok (%100) | ok (%100) | ok (%100) |
| gürültü σ=50 | ok (%100) | ok (%100) | ok (%100) |
| tuz-biber %5 | ok (%100) | ok (%100) | ok (%100) |
| bulanık σ=2 | ok (%100) | ok (%100) | ok (%100) |
| bulanık σ=4 | şablon eşleşmedi | şablon eşleşmedi | şablon eşleşmedi |
| bulanık σ=6 | şablon eşleşmedi | şablon eşleşmedi | şablon eşleşmedi |
| karanlık ×0.5 | ok (%100) | ok (%100) | ok (%100) |
| karanlık ×0.25 | ok (%100) | ok (%100) | ok (%100) |
| karanlık ×0.12 | ok (%100) | ok (%100) | ok (%100) |
| parlak/soluk (kontrast ×0.4) | ok (%100) | ok (%100) | ok (%100) |
| gölge %50 | ok (%100) | ok (%100) | ok (%100) |
| gölge %80 | ok (%100) | ok (%100) | ok (%100) |
| düşük çözünürlük 480 | ok (%100) | ok (%100) | ok (%100) |
| düşük çözünürlük 320 | şablon eşleşmedi | şablon eşleşmedi | şablon eşleşmedi |
| düşük çözünürlük 200 | şablon eşleşmedi | şablon eşleşmedi | şablon eşleşmedi |
| 90° döndürülmüş | ok (%100) | ok (%100) | ok (%100) |
| 180° döndürülmüş | ok (%100) | ok (%100) | ok (%100) |
| köşe kapalı (nesne) | şablon eşleşmedi | ok (%100) | şablon eşleşmedi |
| üst kenar kadraj dışı (%25 kırpma) | şablon eşleşmedi | şablon eşleşmedi | şablon eşleşmedi |
| kâğıt yok (düz doku) | şablon eşleşmedi | şablon eşleşmedi | şablon eşleşmedi |

Özet: ok: 46, şablon eşleşmedi: 20 (toplam 66).

## Tablo 6 — Sentetik geometri taraması (şablondan üretilen fotoğraf, bilinen köşeler)

| tür | ayar | durum | okuma | köşe hatası px |
|---|---|---|---|---|
| keystone | üst/alt genişlik = 1.00 | ok | %100 | 0.86 |
| keystone | üst/alt genişlik = 0.85 | ok | %100 | 0.98 |
| keystone | üst/alt genişlik = 0.70 | ok | %100 | 0.54 |
| keystone | üst/alt genişlik = 0.55 | ok | %100 | 1.03 |
| keystone | üst/alt genişlik = 0.40 | ok | %100 | 0.65 |
| dönme | 0° | ok | %100 | 0.86 |
| dönme | 10° | ok | %100 | 0.09 |
| dönme | 20° | ok | %100 | 0.05 |
| dönme | 30° | ok | %100 | 0.05 |
| dönme | 45° | ok | %100 | 0.62 |
| dönme | 60° | ok | %100 | 0.04 |
| dönme | 90° | ok | %100 | 0.92 |
| dönme | 135° | ok | %100 | 0.61 |
| dönme | 180° | ok | %100 | 0.81 |
| kadraj | kâğıt kadrajın %95'i | ok | %100 | 0.89 |
| kadraj | kâğıt kadrajın %60'i | ok | %100 | 0.61 |
| kadraj | kâğıt kadrajın %40'i | ok | %100 | 1.02 |
| kadraj | kâğıt kadrajın %30'i | kâğıt bulunamadı | - | - |
