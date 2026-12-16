"""Arayüzün pencereyle ilgisi olmayan (tkinter'sız) kısmı: analiz, tablo satırları, anlaşılır hata mesajları, görüntü hazırlama.

Bunu ayrı tuttuk çünkü bu kısım otomatik test edilebiliyor (tests/test_gui_core.py). Pencere kodu `gui.py` içinde.
Görüntü işleme akışına (src/main.py ve diğer modüller) dokunmuyor, sadece onu çağırıyor.
Not: görüntüyü ekranda göstermek için küçültürken (`fit_png_base64`) Pillow kullanıyoruz; bu sadece gösterim için,
okuma sonucunu etkilemiyor (asıl akış kendi küçültme ve warp koduyla çalışıyor).
"""
import base64
import glob
import io
import os

from PIL import Image

from . import bubbles as Bu
from . import config as C
from . import grade as G
from . import main as M
from .paper import PaperNotFound

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_KEY = "".join(C.ANSWER_KEY)
IMAGE_EXTS = ("*.jpg", "*.jpeg", "*.png", "*.bmp", "*.tif", "*.tiff")

# tabloda ve sonuçta kullanıcıya gösterilen metinler
STATUS_TEXT = {G.CORRECT: "✓ Correct", G.WRONG: "✗ Wrong", G.BLANK: "– Blank", G.INVALID: "? Multiple marks"}


def sample_photos():
    """Örnek fotoğrafların listesi: [(görünen ad, tam yol)]. data/photos ve data/demo klasörlerine bakıyor."""
    out = []
    for sub in ("photos", "demo"):
        files = []
        for pat in IMAGE_EXTS:
            files += glob.glob(os.path.join(ROOT, "data", sub, pat))
        for f in sorted(set(files)):
            out.append((f"{sub}/{os.path.basename(f)}", f))
    return out


def parse_key_text(text):
    """Girilen cevap anahtarını kontrol eder. Döndürür (anahtar_listesi, None) ya da (None, hata_mesajı)."""
    s = "".join(str(text).split()).upper()
    if len(s) != C.NUM_QUESTIONS:
        return None, f"The answer key must have {C.NUM_QUESTIONS} letters (currently {len(s)})."
    bad = sorted({ch for ch in s if ch not in C.OPTIONS})
    if bad:
        return None, f"Only the letters {', '.join(C.OPTIONS)} are allowed (invalid: {', '.join(bad)})."
    return list(s), None


def friendly_error(exc):
    """Hatayı (başlık, açıklama) çiftine çevirir; kullanıcıya traceback göstermeyelim diye."""
    if isinstance(exc, PaperNotFound):
        return ("Paper not found",
                "The four corners of the answer sheet are not clearly and fully visible in the photo. Place the sheet on a flat surface, "
                "keep all four corners in the frame, use enough light and take the photo again.\n\nTechnical detail: " + str(exc))
    if isinstance(exc, M.SheetMismatch):
        return ("Sheet does not match the template",
                "A paper was found but its bubble layout does not look like this project's answer sheet. The photo may be too blurry, "
                "too small, or a different sheet. Photograph the correct sheet clearly.\n\nTechnical detail: " + str(exc))
    if isinstance(exc, (OSError, ValueError)):
        return ("Photo could not be opened", "The file could not be read or is not an image file.\n\nTechnical detail: " + str(exc))
    return ("Unexpected error", "The program hit an unexpected error while processing this photo. Try another photo.\n\nTechnical detail: "
            + f"{type(exc).__name__}: {exc}")


def table_rows(result, key):
    """20 satırlık tabloyu hazırlar: (soru no, okunan, anahtar, durum metni, etiket). Etiket: correct/wrong/blank/invalid."""
    rows = []
    for q, (a, st) in enumerate(zip(result["answers"], result["grade"]["per_question"])):
        rows.append((q + 1, a if a else "–", key[q], STATUS_TEXT[st], st))
    return rows


# akışın adımları (main.process_gray'ın progress() çağrılarıyla aynı sırada) ve ekranda görünen adları
STAGES = [("corners", "Find paper", "Looking for the paper…"), ("orientation", "Orientation", "Finding the sheet orientation…"),
          ("warp", "Straighten", "Straightening the page (perspective)…"), ("alignment", "Align", "Checking the alignment…"),
          ("read", "Read", "Reading the marks and grading…")]
STAGE_KEYS = [k for k, _, _ in STAGES]


def score_level(percent):
    """Puana göre renk düzeyi: 'good' (>=80), 'mid' (>=50), 'bad'."""
    return "good" if percent >= 80 else "mid" if percent >= 50 else "bad"


def thumbnail_b64(path, w=70, h=92):
    """Örnek fotoğraf için küçük resim (base64 PNG). Büyük JPEG'leri Pillow'un draft kipiyle hızlı açıyoruz."""
    img = Image.open(path)
    try:
        img.draft("RGB", (w * 2, h * 2))
    except Exception:                                  # noqa: BLE001 - JPEG olmayan dosyalarda draft kipi yok
        pass
    return fit_png_base64(img, w, h, max_zoom=1.0)


def question_box(q, pad=8):
    """Düzeltilmiş sayfada q. sorunun (0'dan başlayarak) satır kutusu (x1, y1, x2, y2), sayfa koordinatında."""
    pts = [C.bubble_center(q, o) for o in range(len(C.OPTIONS))]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    r = C.BUBBLE_R + pad
    return min(xs) - r, min(ys) - r, max(xs) + r, max(ys) + r


def analyze(path, key=None, progress=None):
    """Fotoğrafı okur. Döndürdüğü sözlükte ok=True ise sonuç ve hazır görseller, ok=False ise title/message var.
    progress(adım_adı) isteğe bağlı: akış her adıma başlarken çağırıyor. Pencerenin arka plan iş parçacığından rahatça çağrılabilir (tkinter kullanmıyor)."""
    key = list(C.ANSWER_KEY) if key is None else list(key)
    try:
        res = M.process_file(path, key=key, progress=progress)
        photo = M.corners_overlay(res)
        sheet = M.overlay_image(res, key)
    except Exception as e:                      # noqa: BLE001 - arayüz hiçbir durumda çökmemeli, hatayı kullanıcıya anlatıyoruz
        title, msg = friendly_error(e)
        return dict(ok=False, title=title, message=msg, path=path)
    g = res["grade"]
    return dict(ok=True, path=path, key=key, result=res, photo_img=photo, sheet_img=sheet, rows=table_rows(res, key),
                score=g["score"], max_score=g["max_score"], percent=g["percent"],
                counts=dict(correct=g["correct"], wrong=g["wrong"], blank=g["blank"], invalid=g["invalid"]),
                warnings=list(res["warnings"]), seconds=sum(res["seconds"].values()))


def fit_png_base64(img, max_w, max_h, max_zoom=2.0):
    """Görüntüyü oranını bozmadan (max_w, max_h) kutusuna sığdırır ve tkinter.PhotoImage(data=...) için base64 PNG metni verir."""
    max_w, max_h = max(int(max_w), 1), max(int(max_h), 1)
    iw, ih = img.size
    scale = min(max_w / iw, max_h / ih, max_zoom)
    size = (max(int(iw * scale), 1), max(int(ih * scale), 1))
    small = img.convert("RGB").resize(size, Image.LANCZOS)
    buf = io.BytesIO()
    small.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii"), size


def save_outputs(data, outdir=None):
    """Sonuç görsellerini ve JSON'u kaydeder, klasörün yolunu döndürür."""
    outdir = outdir or os.path.join(ROOT, "outputs", "gui")
    name = os.path.splitext(os.path.basename(data["path"]))[0]
    M.save_debug(data["result"], outdir, name, data["key"])
    return outdir
