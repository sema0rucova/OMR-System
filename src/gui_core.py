"""Arayüzün pencere dışı (tkinter'sız) kısmı: analiz, tablo satırları, anlaşılır hata mesajları, görüntü hazırlama.

Ayrı tutulmasının nedeni: bu kısım otomatik test edilebilir (tests/test_gui_core.py). Pencere kodu `gui.py` içindedir.
Görüntü işleme hattına (src/main.py ve diğer modüller) dokunmaz; yalnızca onu çağırır.
Not: ekranda göstermek için görüntüyü küçültme (`fit_png_base64`) Pillow ile yapılır; bu yalnızca görüntüleme içindir,
okuma sonucunu etkilemez (hat kendi küçültme/warp kodunu kullanır).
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

# tablo/sonuç metinleri (kullanıcıya gösterilen)
STATUS_TEXT = {G.CORRECT: "✓ Doğru", G.WRONG: "✗ Yanlış", G.BLANK: "– Boş", G.INVALID: "? Çoklu işaret"}


def sample_photos():
    """Örnek fotoğraflar: [(görünen ad, tam yol)]. data/photos ve data/demo klasörlerinden."""
    out = []
    for sub in ("photos", "demo"):
        files = []
        for pat in IMAGE_EXTS:
            files += glob.glob(os.path.join(ROOT, "data", sub, pat))
        for f in sorted(set(files)):
            out.append((f"{sub}/{os.path.basename(f)}", f))
    return out


def parse_key_text(text):
    """Girilen cevap anahtarını doğrular. Döndürür (anahtar_listesi, None) ya da (None, hata_mesajı)."""
    s = "".join(str(text).split()).upper()
    if len(s) != C.NUM_QUESTIONS:
        return None, f"Cevap anahtarı {C.NUM_QUESTIONS} harf olmalı (şu an {len(s)})."
    bad = sorted({ch for ch in s if ch not in C.OPTIONS})
    if bad:
        return None, f"Sadece {', '.join(C.OPTIONS)} harfleri kullanılabilir (hatalı: {', '.join(bad)})."
    return list(s), None


def friendly_error(exc):
    """İstisna -> (başlık, açıklama). Kullanıcıya traceback göstermemek için."""
    if isinstance(exc, PaperNotFound):
        return ("Kâğıt bulunamadı",
                "Fotoğrafta cevap kâğıdının dört köşesi net ve tam görünmüyor. Kâğıdı düz bir yüzeye koyup, "
                "dört köşesi de kadraja girecek şekilde ve yeterli ışıkta yeniden çekin.\n\nTeknik ayrıntı: " + str(exc))
    if isinstance(exc, M.SheetMismatch):
        return ("Kâğıt şablonla eşleşmedi",
                "Kâğıt bulundu ama üzerindeki baloncuk düzeni bu projenin cevap kâğıdına benzemiyor. Fotoğraf çok bulanık, "
                "çok küçük ya da farklı bir kâğıt olabilir. Doğru kâğıdı net bir şekilde çekin.\n\nTeknik ayrıntı: " + str(exc))
    if isinstance(exc, (OSError, ValueError)):
        return ("Fotoğraf açılamadı", "Dosya okunamadı ya da bir görüntü dosyası değil.\n\nTeknik ayrıntı: " + str(exc))
    return ("Beklenmeyen bir hata", "Program bu fotoğrafı işlerken beklenmeyen bir hatayla karşılaştı. Başka bir fotoğraf deneyin.\n\nTeknik ayrıntı: "
            + f"{type(exc).__name__}: {exc}")


def table_rows(result, key):
    """20 satırlık tablo: (soru no, okunan, anahtar, durum metni, etiket). Etiket: correct/wrong/blank/invalid."""
    rows = []
    for q, (a, st) in enumerate(zip(result["answers"], result["grade"]["per_question"])):
        rows.append((q + 1, a if a else "–", key[q], STATUS_TEXT[st], st))
    return rows


def analyze(path, key=None):
    """Fotoğrafı okur. Döndürür sözlük: ok=True ise sonuç ve hazır görseller; ok=False ise title/message.
    Pencere iş parçacığından ÇAĞRILABİLİR (tkinter kullanmaz)."""
    key = list(C.ANSWER_KEY) if key is None else list(key)
    try:
        res = M.process_file(path, key=key)
        photo = M.corners_overlay(res)
        sheet = M.overlay_image(res, key)
    except Exception as e:                      # noqa: BLE001 - arayüz hiçbir durumda çökmemeli; hata kullanıcıya anlatılır
        title, msg = friendly_error(e)
        return dict(ok=False, title=title, message=msg, path=path)
    g = res["grade"]
    return dict(ok=True, path=path, key=key, result=res, photo_img=photo, sheet_img=sheet, rows=table_rows(res, key),
                score=g["score"], max_score=g["max_score"], percent=g["percent"],
                counts=dict(correct=g["correct"], wrong=g["wrong"], blank=g["blank"], invalid=g["invalid"]),
                warnings=list(res["warnings"]), seconds=sum(res["seconds"].values()))


def fit_png_base64(img, max_w, max_h, max_zoom=2.0):
    """Görüntüyü (max_w, max_h) kutusuna oranını koruyarak sığdırır; tkinter.PhotoImage(data=...) için base64 PNG metni döndürür."""
    max_w, max_h = max(int(max_w), 1), max(int(max_h), 1)
    iw, ih = img.size
    scale = min(max_w / iw, max_h / ih, max_zoom)
    size = (max(int(iw * scale), 1), max(int(ih * scale), 1))
    small = img.convert("RGB").resize(size, Image.LANCZOS)
    buf = io.BytesIO()
    small.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii"), size


def save_outputs(data, outdir=None):
    """Sonuç görsellerini ve JSON'u kaydeder. Döndürür: klasör yolu."""
    outdir = outdir or os.path.join(ROOT, "outputs", "gui")
    name = os.path.splitext(os.path.basename(data["path"]))[0]
    M.save_debug(data["result"], outdir, name, data["key"])
    return outdir
