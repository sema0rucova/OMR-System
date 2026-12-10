"""Ortak ayarlar: cevap kağıdı şablonu ve cevap anahtarı.

Düzleştirilmiş (warp sonrası) kağıt WARP_W x WARP_H piksel olacak.
Sama'nın grid kodu (bubble_center) ve şablon üretici aynı fonksiyonu kullanır;
böylece "çizilen" ile "okunan" koordinat hiçbir zaman ayrışmaz.
"""

# Düzleştirilmiş kağıt boyutu (A4 oranı ~ 1:1.294)
WARP_W, WARP_H = 850, 1100

NUM_QUESTIONS = 20
OPTIONS = "ABCDE"
COLUMNS = 2                                   # 2 sütun x 10 soru
ROWS_PER_COL = NUM_QUESTIONS // COLUMNS

BUBBLE_R = 12                                 # bubble yarıçapı (px)
GRID_TOP = 300                                # ilk satırın y merkezi
ROW_STEP = 62                                 # satırlar arası mesafe
COL_X0 = [130, 495]                           # her sütunun "numara" x konumu
OPT_X0 = 70                                   # numaradan A şıkkına uzaklık
OPT_STEP = 52                                 # şıklar arası mesafe

# Hardcoded cevap anahtarı (index = soru no - 1)
ANSWER_KEY = list("BADCEABDCEEBCADBACDE")

# Karar eşikleri (Sama ayarlayacak; değerler outputs/stage8_results.md deneylerinden)
FILL_THRESHOLD = 0.40                         # bundan dolu -> işaretli sayılır (plato ortası; stage8_results.md Tablo 3-4)
FILL_DISC_FRAC = 0.6                          # doluluk ölçüm diskinin yarıçapı = FILL_DISC_FRAC * BUBBLE_R (2 px halka dışarıda kalır)
BINARIZE_METHOD = "adaptive"                  # 'otsu' | 'adaptive' | 'fixed'; adaptive: gölgeye dayanıklı (Aşama 9 stres testi), Otsu'dan ~0.02 s yavaş
FILL_REL = 0.7                                # ikinci şık, en dolunun bu oranından fazla doluysa -> çoklu işaret


def bubble_center(q, o):
    """q: 0-tabanlı soru no, o: 0-tabanlı şık no -> (cx, cy) warp koordinatı."""
    col, row = divmod(q, ROWS_PER_COL)
    cx = COL_X0[col] + OPT_X0 + o * OPT_STEP
    cy = GRID_TOP + row * ROW_STEP
    return cx, cy


# --- Aşama 2 (kenar tespiti) varsayılanları — deneylerle seçildi (outputs/stage2_results.md) ---
# NOT: geçicidir; Aşama 3'te köşe hatası ölçülünce gerekirse güncellenecek.
EDGE_SIGMA = 1.5            # Gaussian blur sigma (ön işleme)
EDGE_THRESHOLD = None       # None = Otsu (otomatik); sayı verilirse maksimumun oranı
EDGE_NMS = True             # ince (1 piksel) kenar için non-maximum suppression
EDGE_CLOSING = ("square", 3)  # küçük kopuklukları kapatan closing yapı elemanı (None = kapalı)
