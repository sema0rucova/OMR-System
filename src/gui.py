"""Pencere arayüzü (tkinter): bir fotoğraf seçiyorsun, kâğıt, düzeltilmiş sayfa ve puan yan yana çıkıyor.

Çalıştırma (proje klasöründen):   python -m src.gui              (Windows'ta:  py -m src.gui)
                                  python -m src.gui foto.jpg      (doğrudan bir fotoğrafla başlar)
                                  python -m src.gui --kis         (kış temasıyla başlar)

tkinter Python ile birlikte geliyor, ek paket gerekmiyor. Okuma işini ayrı bir iş parçacığında yapıyoruz, bu yüzden pencere donmuyor.
Asıl hesabı `src/main.py` yapıyor; burada sadece gösterim var (mantık ve testler `src/gui_core.py`'de).

İki tema var (düğmeyle ya da T tuşuyla değişiyor; ikisi de açık renkli, projeksiyonda ya da ekran paylaşırken rahat okunuyor):
  - Renkli: pastel ışık lekeleri ve yükselen renkli baloncuklar.
  - Kış:    açık mavi gökyüzü ve yağan kar.
İkisinde de olanlar: okuma sırasında fotoğrafın üstünde gezen tarama çizgisi, adım göstergesi, animasyonlu puan halkası, 20 soru
kutucuğu (tıklayınca sayfada o satır işaretleniyor), örnek fotoğraf şeridi, cevap anahtarını düzenleme ve sonuçları kaydetme.
Yazı boyutu: A− / A+ düğmeleri ya da Ctrl + / Ctrl − / Ctrl 0.
"""
import math
import os
import queue
import random
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, ttk
from tkinter import font as tkfont

from . import gui_core as GC
from .gui_theme import PALETTES, THEME_ORDER, mix

TILE_SYM = {"correct": "✓", "wrong": "✗", "blank": "·", "invalid": "?"}


def use_theme(name):
    """Seçilen temanın renklerini modüldeki adlara (BG0, CARD, TEXT, ...) yazar; çizim kodu bunları her seferinde o anda okuyor."""
    g = globals()
    g.update(PALETTES[name])
    g["LEVEL_COLOR"] = {"good": g["GOOD"], "mid": g["WARN"], "bad": g["BAD"]}


use_theme("renkli")

# ------------------------------------------------------------------ yazı tipleri (canlı ölçeklenir)
# ad: (taban punto, kalın mı, tür)   tür: "ui" ya da "mono"
FONT_SPEC = {"tiny": (9, False, "ui"), "small": (10, False, "ui"), "body": (12, False, "ui"), "bold": (12, True, "ui"),
             "title": (13, True, "ui"), "tile": (12, True, "ui"), "chip": (24, True, "ui"), "gauge_big": (38, True, "ui"),
             "gauge_small": (11, False, "ui"), "head": (21, True, "ui"), "head_sub": (11, False, "ui"), "btn": (12, True, "ui"),
             "btn_small": (11, True, "ui"), "key": (14, True, "mono"), "step_num": (11, True, "ui"), "step_lab": (10, False, "ui"),
             "icon": (42, False, "ui"), "hero": (17, True, "ui")}
FN = {}                                   # ad -> tkinter.font.Font
UI_PREF = ("Segoe UI Variable Display", "Segoe UI Variable Text", "Segoe UI", "SF Pro Display", "Helvetica Neue", "Inter", "Roboto", "DejaVu Sans")
MONO_PREF = ("Cascadia Mono", "Consolas", "SF Mono", "Menlo", "DejaVu Sans Mono", "Courier New")


def make_fonts(root, delta=0):
    have = set(tkfont.families(root))
    ui = next((f for f in UI_PREF if f in have), tkfont.nametofont("TkDefaultFont", root=root).actual("family"))
    mono = next((f for f in MONO_PREF if f in have), tkfont.nametofont("TkFixedFont", root=root).actual("family"))
    for name, (size, bold, kind) in FONT_SPEC.items():
        FN[name] = tkfont.Font(root=root, family=ui if kind == "ui" else mono, size=size + delta, weight="bold" if bold else "normal")


def round_rect(cv, x1, y1, x2, y2, r, **kw):
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return cv.create_polygon(pts, smooth=True, **kw)


class RoundButton(tk.Canvas):
    """Yuvarlak köşeli, üzerine gelince parlayan düğme. style: primary | secondary | violet."""

    def __init__(self, parent, text, command, style="primary", width=190, height=42, font="btn"):
        super().__init__(parent, width=width, height=height, bg=CARD, highlightthickness=0, bd=0)
        self.text, self.command, self.style = text, command, style
        self.w, self.h, self.font, self.base_w = width, height, font, width
        self.enabled, self.over = True, False
        self.configure(cursor="hand2")
        self.bind("<Enter>", lambda e: self._set_over(True))
        self.bind("<Leave>", lambda e: self._set_over(False))
        self.bind("<ButtonRelease-1>", self._click)
        self._draw()

    def _colors(self):
        if self.style == "secondary":
            return BTN2, BTN2_HOVER, BTN2_FG
        if self.style == "violet":
            return VIOLET, VIOLET_HOVER, "#FFFFFF"
        if self.style == "danger":
            return BAD, mix(BAD, "#000000", 0.18), "#FFFFFF"
        return PRIMARY, PRIMARY_HOVER, ON_PRIMARY

    def _set_over(self, v):
        self.over = v
        self._draw()

    def _click(self, e):
        if self.enabled and 0 <= e.x <= self.w and 0 <= e.y <= self.h:
            self.command()

    def set_enabled(self, enabled):
        self.enabled = enabled
        self.configure(cursor="hand2" if enabled else "arrow")
        self._draw()

    def set_text(self, text):
        self.text = text
        self._draw()

    def _draw(self):
        self.delete("all")
        self.w = max(self.base_w, FN[self.font].measure(self.text) + 40)          # yazı büyüyünce ya da uzayınca düğme de genişliyor
        self.configure(width=self.w, bg=CARD)
        base, hover, fg = self._colors()
        if not self.enabled:
            fill, fg, glow = DIS_BG, DIS_FG, None
        else:
            fill = hover if self.over else base
            glow = mix(CARD, fill, 0.30) if self.over else None
        if glow:
            round_rect(self, 0, 0, self.w, self.h, self.h // 2, fill=glow, outline="")
        round_rect(self, 3, 3, self.w - 3, self.h - 3, (self.h - 6) // 2, fill=fill, outline="")
        self.create_text(self.w // 2, self.h // 2, text=self.text, fill=fg, font=FN[self.font])


class TileGrid(tk.Canvas):
    """20 soru kutucuğu (4 satır x 5 sütun), köşeleri yuvarlak; tıklanınca ya da üstüne gelince geri çağrı yapıyor."""
    R, PAD = 12, 5

    def __init__(self, parent, on_click, on_hover):
        super().__init__(parent, bg=CARD, highlightthickness=0, bd=0)
        self.on_click, self.on_hover = on_click, on_hover
        self.cells = [dict(text=f"{q + 1}\n–", state="empty") for q in range(20)]
        self.hl = None
        self.configure(cursor="hand2")
        self.bind("<Configure>", lambda e: self.draw())
        self.bind("<Button-1>", lambda e: self._cb(self.on_click, e))
        self.bind("<Motion>", lambda e: self._cb(self.on_hover, e, True))
        self.bind("<Leave>", lambda e: self.on_hover(None, False))

    def _cell_at(self, e):
        w, h = max(self.winfo_width(), 50), max(self.winfo_height(), 50)
        c, r = int(e.x * 5 / w), int(e.y * 4 / h)
        return r * 5 + c if 0 <= c < 5 and 0 <= r < 4 else None

    def _cb(self, fn, e, *extra):
        q = self._cell_at(e)
        if q is not None:
            fn(q, *extra) if extra else fn(q)

    def reset(self):
        self.hl = None
        self.cells = [dict(text=f"{q + 1}\n–", state="empty") for q in range(20)]
        self.draw()

    def set(self, i, text, state):
        self.cells[i] = dict(text=text, state=state)
        self.draw()

    def set_highlight(self, q):
        self.hl = q
        self.draw()

    def draw(self):
        self.delete("all")
        self.configure(bg=CARD)
        w, h = max(self.winfo_width(), 50), max(self.winfo_height(), 50)
        cw, ch = w / 5, h / 4
        for i, c in enumerate(self.cells):
            bg, fg = TILE[c["state"]]
            x, y = (i % 5) * cw, (i // 5) * ch
            on = i == self.hl
            round_rect(self, x + self.PAD, y + self.PAD, x + cw - self.PAD, y + ch - self.PAD, self.R,
                       fill=bg, outline=WARN if on else bg, width=3 if on else 1)
            self.create_text(x + cw / 2, y + ch / 2, text=c["text"], fill=fg, font=FN["tile"], justify="center")


class ChipBoard(tk.Canvas):
    """2x2'lik sayaç panosu (Doğru / Yanlış / Boş / Çoklu işaret); düz bir tuval olduğu için arkadaki hareket görünüyor."""
    ITEMS = (("correct", "Correct"), ("wrong", "Wrong"), ("blank", "Blank"), ("invalid", "Multiple marks"))

    def __init__(self, parent):
        super().__init__(parent, bg=CARD, highlightthickness=0, bd=0, width=230, height=130)
        self.vals = {k: "–" for k, _ in self.ITEMS}
        self.bind("<Configure>", lambda e: self.draw())

    def reset(self):
        self.vals = {k: "–" for k, _ in self.ITEMS}
        self.draw()

    def set(self, key, value):
        self.vals[key] = value
        self.draw()

    def draw(self):
        self.delete("all")
        self.configure(bg=CARD)
        w, h = max(self.winfo_width(), 100), max(self.winfo_height(), 60)
        col = {"correct": GOOD, "wrong": BAD, "blank": MUTED, "invalid": ORANGE}
        for i, (k, label) in enumerate(self.ITEMS):
            x, y = 8 + (i % 2) * w / 2, (i // 2) * h / 2
            self.create_text(x, y + h / 4 - 8, anchor="w", text=self.vals[k], fill=col[k], font=FN["chip"])
            self.create_text(x, y + h / 4 + 16, anchor="w", text=label, fill=col[k], font=FN["small"])


class Gauge(tk.Canvas):
    """Puan halkası: animasyonla doluyor, ortasında puan yazıyor."""
    SIZE, THICK = 150, 13

    def __init__(self, parent):
        super().__init__(parent, width=self.SIZE, height=self.SIZE, bg=CARD, highlightthickness=0, bd=0)
        self.job = None
        self.reset()

    def stop(self):
        if self.job:
            self.after_cancel(self.job)
            self.job = None

    def _ring(self, frac, color, big, small, big_color=None):
        self.delete("all")
        p = self.THICK // 2 + 8
        box = (p, p, self.SIZE - p, self.SIZE - p)
        self.create_oval(*box, outline=TRACK, width=self.THICK)
        if frac > 0.002:
            ext = -min(359.5, 360.0 * frac)
            self.create_arc(*box, start=90, extent=ext, style="arc", outline=mix(CARD, color, 0.25), width=self.THICK + 10)    # parıltı
            self.create_arc(*box, start=90, extent=ext, style="arc", outline=color, width=self.THICK)
        self.create_text(self.SIZE // 2, self.SIZE // 2 - 8, text=big, fill=big_color or TEXT, font=FN["gauge_big"])
        self.create_text(self.SIZE // 2, self.SIZE // 2 + 26, text=small, fill=MUTED, font=FN["gauge_small"])

    def reset(self, text="–", small="score"):
        self.stop()
        self._ring(0, ACCENT, text, small, DIM)

    def error(self):
        self.stop()
        self._ring(1.0, mix(CARD, BAD, 0.45), "!", "unreadable", BAD)

    def show(self, score, max_score, percent):
        self.stop()
        color = LEVEL_COLOR[GC.score_level(percent)]
        frames = 34

        def step(i):
            t = i / frames
            e = 1 - (1 - t) ** 3                                         # animasyon yavaşlayarak bitiyor
            self._ring(percent / 100.0 * e, color, str(round(score * e)), f"/ {max_score}  ·  {percent * e:.0f}%", TEXT)
            if i < frames:
                self.job = self.after(18, lambda: step(i + 1))
            else:
                self.job = None
        step(0)


class StatusText:
    """Durum çubuğu: canvas üstünde bir yazı öğesi (Label gibi .configure(text=...) kabul ediyor)."""

    def __init__(self, cv, item):
        self.cv, self.item = cv, item

    def configure(self, **kw):
        if "text" in kw:
            self.cv.itemconfigure(self.item, text=kw["text"])


class App:
    MARGIN, GAP, HEAD_H, TOOL_H, GAL_H = 22, 24, 82, 66, 158

    def __init__(self, root, first_photo=None, theme="renkli"):
        self.root = root
        self.theme = theme
        use_theme(theme)
        self.delta = 0                   # punto kaydırması
        self.data = None                 # son başarılı analiz
        self.fail_data = None            # son başarısız analiz
        self.current_path = None
        self.q = queue.Queue()
        self.busy = False
        self.failed = False
        self.run_id = 0
        self.t_start = 0.0
        self.saved_dir = None
        self.refs = {}                   # PhotoImage'lar silinmesin diye tutuyoruz
        self.stage_idx = -1              # -1 boşta, 0..4 etkin adım, 5 hepsi bitti
        self.stage_text = ""
        self.pulse = False
        self.hl_q = None                 # vurgulanan soru (0-tabanlı)
        self.sheet_geom = None           # (ox, oy, ölçek)
        self.scan_box = None             # tarama çizgisinin dolaştığı kutu
        self.thumb_items = []
        self.cancelled = False
        self.thumb_cache = []
        self.selected_thumb = None
        self._resize_job = None
        self._status_default = "Ready."
        self.samples = GC.sample_photos()
        self.thumbs_open = True
        self.t0 = time.time()
        self._sky_shape = None

        root.title("OMR – Automatic Answer Sheet Reader")
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        w, h = min(1320, int(sw * 0.95)), min(860, int(sh * 0.92))
        root.geometry(f"{w}x{h}+{max((sw - w) // 2, 0)}+{max((sh - h) // 4, 0)}")
        root.minsize(1040, 660)
        root.configure(bg=BG0)
        make_fonts(root)
        self._style()
        self._build()
        if sh < 960:                                       # küçük ekranda örnek şeridi kapalı başlıyor
            self.toggle_thumbs()
        for seq, d in (("<Control-plus>", 1), ("<Control-equal>", 1), ("<Control-minus>", -1)):
            root.bind(seq, lambda e, d=d: self.bump_font(d))
        root.bind("<Control-0>", lambda e: self.bump_font(-self.delta))
        root.bind("<Control-o>", lambda e: self.choose_file())
        root.bind("<t>", lambda e: self.toggle_theme() if e.widget is not self.key_entry else None)
        root.bind("<Escape>", lambda e: self.cancel())
        root.after(100, self._poll)
        root.after(40, self._tick)
        self._draw_empty()
        threading.Thread(target=self._load_thumbs, daemon=True).start()
        if first_photo:
            root.after(500, lambda: self.run(first_photo))

    # ------------------------------------------------------------------ kurulum
    def _style(self):
        st = ttk.Style(self.root)
        try:
            st.theme_use("clam")
        except tk.TclError:
            pass
        st.configure("Horizontal.TScrollbar", troughcolor=CARD, background=LINE, bordercolor=CARD, lightcolor=LINE,
                     darkcolor=LINE, arrowcolor=MUTED, borderwidth=0, arrowsize=12)

    def _frame(self, **kw):
        """İnce kenarlıklı bir kart çerçevesi."""
        return tk.Frame(self.bg, bg=CARD, highlightthickness=1, highlightbackground=LINE, **kw)

    def _build(self):
        # tüm pencere: hareketli arka plan + başlık + durum yazıları; kartlar bunun üstüne "pencere" olarak gömülür
        self.thumb_items, self.banner_shown = [], False
        self.bg = tk.Canvas(self.root, bg=BG0, highlightthickness=0, bd=0)
        self.bg.pack(fill="both", expand=True)
        self._init_background()
        self.status = StatusText(self.bg, self.bg.create_text(self.MARGIN, 10, anchor="w", text=self._status_default, fill=STATUS, font=FN["small"]))
        self.credit = self.bg.create_text(10, 10, anchor="e", text="CENG471 · Roujina Ghasemi & Sama Orujova", fill=CREDIT, font=FN["tiny"])

        # --- araç çubuğu
        self.tool = self._frame()
        self.btn_open = RoundButton(self.tool, "📷  Choose Photo…", self.choose_file, width=200, height=44)
        self.btn_open.pack(side="left", padx=(14, 8), pady=10)
        self.btn_again = RoundButton(self.tool, "↻  Re-read", self.rerun, style="secondary", width=200, height=44)
        self.btn_again.pack(side="left", padx=4, pady=10)
        self.btn_again.set_enabled(bool(self.current_path) and not self.busy)
        self.btn_cancel = RoundButton(self.tool, "✖  Cancel", self.cancel, style="danger", width=110, height=44)
        self.btn_cancel.pack(side="left", padx=4, pady=10)
        self.btn_cancel.set_enabled(self.busy)
        self.btn_thumbs = RoundButton(self.tool, "Samples ▾" if self.thumbs_open else "Samples ▸", self.toggle_thumbs, style="secondary", width=120, height=44)
        self.btn_thumbs.pack(side="left", padx=4, pady=10)
        self.btn_fm = RoundButton(self.tool, "A−", lambda: self.bump_font(-1), style="secondary", width=46, height=44, font="btn_small")
        self.btn_fm.pack(side="left", padx=(14, 2), pady=10)
        self.btn_fp = RoundButton(self.tool, "A+", lambda: self.bump_font(1), style="secondary", width=46, height=44, font="btn_small")
        self.btn_fp.pack(side="left", padx=2, pady=10)
        self.btn_theme = RoundButton(self.tool, f"Theme: {ICON} {NAME}", self.toggle_theme, style="violet", width=150, height=44, font="btn_small")
        self.btn_theme.pack(side="left", padx=(14, 4), pady=10)

        keyf = tk.Frame(self.tool, bg=CARD)
        keyf.pack(side="right", padx=16)
        self.key_msg = tk.Label(keyf, text="", bg=CARD, fg=BAD, font=FN["tiny"], anchor="e")
        self.key_msg.pack(side="bottom", anchor="e")
        tk.Label(keyf, text="Answer key", bg=CARD, fg=MUTED, font=FN["small"]).pack(side="left", padx=(0, 8))
        self.key_var = tk.StringVar(value=GC.DEFAULT_KEY)
        self.key_entry = tk.Entry(keyf, textvariable=self.key_var, width=22, font=FN["key"], relief="flat", bd=0, fg=INPUT_FG, bg=INPUT_BG,
                                  insertbackground=INPUT_FG, highlightthickness=1, highlightbackground=LINE, highlightcolor=PRIMARY, justify="center")
        self.key_entry.pack(side="left", ipady=6)
        self.key_entry.bind("<Return>", lambda e: self.rerun())

        # --- üç kart
        self.card_photo, self.cv_photo = self._image_card("1 · Photo and detected paper corners")
        self.card_sheet, self.cv_sheet = self._image_card("2 · Rectified sheet  (green correct · red wrong · orange multiple)")
        self.card_res = self._result_card()
        self.cv_photo.bind("<Button-1>", self._empty_click)

        # --- örnek şeridi
        self.gal_frame = self._frame()
        tk.Label(self.gal_frame, text="Sample photos — click one    (⚠ = deliberately degraded demo photo)", bg=CARD, fg=MUTED, font=FN["small"],
                 anchor="w").pack(fill="x", padx=12, pady=(8, 2))
        self.gal = tk.Canvas(self.gal_frame, height=124, bg=CARD, highlightthickness=0, bd=0)
        self.gal.pack(fill="x", padx=6)
        gsb = ttk.Scrollbar(self.gal_frame, orient="horizontal", command=self.gal.xview)
        gsb.pack(fill="x", padx=8, pady=(2, 6))
        self.gal.configure(xscrollcommand=gsb.set)
        self.gal.bind("<MouseWheel>", lambda e: self.gal.xview_scroll(-1 if e.delta > 0 else 1, "units"))
        self.gal.bind("<Button-4>", lambda e: self.gal.xview_scroll(-1, "units"))
        self.gal.bind("<Button-5>", lambda e: self.gal.xview_scroll(1, "units"))
        self.gal.create_text(14, 60, anchor="w", text="Loading thumbnails…", fill=DIM, font=FN["small"], tags="loading")

        m = self.MARGIN
        self.win = {}
        for name, widget in (("tool", self.tool), ("photo", self.card_photo), ("sheet", self.card_sheet), ("res", self.card_res), ("gal", self.gal_frame)):
            self.win[name] = self.bg.create_window(m, m, anchor="nw", window=widget)
        self.bg.bind("<Configure>", lambda e: self._on_resize())

    def _image_card(self, title):
        card = self._frame()
        tk.Label(card, text=title, bg=CARD, fg=TEXT, font=FN["title"], anchor="w", justify="left", wraplength=360).pack(fill="x", padx=14, pady=(12, 4))
        cv = tk.Canvas(card, bg=CARD, highlightthickness=0, bd=0)
        cv.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        cv.bind("<Configure>", lambda e: self._schedule_redraw())
        return card, cv

    def _result_card(self):
        box = self._frame()
        tk.Label(box, text="3 · Result", bg=CARD, fg=TEXT, font=FN["title"], anchor="w").pack(fill="x", padx=14, pady=(12, 0))
        # düğmeleri önce (altta) yerleştiriyoruz, yer dar olsa da kesilmesinler
        btns = tk.Frame(box, bg=CARD)
        btns.pack(side="bottom", fill="x", padx=12, pady=(2, 12))
        self.btn_save = RoundButton(btns, "💾  Save results", self.save, style="violet", width=210, height=40, font="btn_small")
        self.btn_save.pack(side="left")
        self.btn_save.set_enabled(False)
        self.btn_folder = RoundButton(btns, "Open folder", self.open_folder, style="secondary", width=120, height=40, font="btn_small")
        self.btn_folder.pack(side="left", padx=8)
        self.btn_folder.set_enabled(False)

        self.top_frame = tk.Frame(box, bg=CARD)
        self.top_frame.pack(side="top", fill="x", padx=10, pady=(2, 4))
        self.gauge = Gauge(self.top_frame)
        self.gauge.pack(side="left", padx=(2, 8))
        self.chips = ChipBoard(self.top_frame)
        self.chips.pack(side="left", expand=True, fill="both", padx=(0, 4))

        bw = BANNER_WARN
        self.banner = tk.Frame(box, bg=bw[0])
        self.banner_title = tk.Label(self.banner, text="", bg=bw[0], fg=bw[1], font=FN["bold"], anchor="w", justify="left", wraplength=340)
        self.banner_title.pack(fill="x", padx=10, pady=(8, 0))
        self.banner_text = tk.Label(self.banner, text="", bg=bw[0], fg=bw[1], font=FN["small"], anchor="w", justify="left", wraplength=340)
        self.banner_text.pack(fill="x", padx=10, pady=(0, 8))

        self.tiles = TileGrid(box, self._tile_click, self._tile_hover)
        self.tiles.pack(side="top", fill="both", expand=True, padx=8, pady=(2, 4))
        return box

    # ------------------------------------------------------------------ tema
    def toggle_theme(self):
        nxt = THEME_ORDER[(THEME_ORDER.index(self.theme) + 1) % len(THEME_ORDER)]
        self.set_theme(nxt)

    def set_theme(self, name):
        """Pencereyi seçilen temayla baştan kurar; sonuç, anahtar ve seçili fotoğraf korunuyor."""
        key = self.key_var.get()
        self.gauge.stop()
        if self._resize_job:
            self.root.after_cancel(self._resize_job)
            self._resize_job = None
        self.bg.destroy()
        self.theme = name
        use_theme(name)
        self._sky_shape = None
        self.root.configure(bg=BG0)
        self._style()
        self._build()
        self.key_var.set(key)
        self.status.configure(text=self._status_default)
        if self.thumb_cache:
            self._fill_thumbs(self.thumb_cache)
        self.relayout()
        if self.busy:                                      # okuma sürerken tema değişirse okuma kesilmiyor
            self._show_preview(True)
            self._draw_busy()
        elif self.data:
            self._show_result(self.data, animate=False)
        elif self.failed and self.fail_data:
            self._show_error(self.fail_data)
        elif self.cancelled:
            self._show_preview(False)
            self._draw_cancelled()
        else:
            self._draw_empty()
        self._set_stage(self.stage_idx)

    # ------------------------------------------------------------------ yerleşim
    def _place(self, name, x, y, w, h):
        self.bg.coords(self.win[name], x, y)
        self.bg.itemconfigure(self.win[name], width=max(int(w), 10), height=max(int(h), 10))

    def _on_resize(self):
        self.relayout()
        self._draw_sky()
        self._draw_header()

    def relayout(self):
        W, H = max(self.bg.winfo_width(), 400), max(self.bg.winfo_height(), 300)
        m, gap = self.MARGIN, self.GAP
        self._place("tool", m, self.HEAD_H, W - 2 * m, self.TOOL_H)
        foot_y = H - 16
        bottom = H - 32
        if self.thumbs_open:
            self._place("gal", m, bottom - self.GAL_H, W - 2 * m, self.GAL_H)
            self.bg.itemconfigure(self.win["gal"], state="normal")
            main_bottom = bottom - self.GAL_H - 12
        else:
            self.bg.itemconfigure(self.win["gal"], state="hidden")
            main_bottom = bottom
        top = self.HEAD_H + self.TOOL_H + 12
        ch = max(main_bottom - top, 240)
        cw = (W - 2 * m - 2 * gap) / 3
        for i, name in enumerate(("photo", "sheet", "res")):
            self._place(name, m + i * (cw + gap), top, cw, ch)
        self.bg.coords(self.status.item, m, foot_y)
        self.bg.coords(self.credit, W - m, foot_y)

    # ------------------------------------------------------------------ hareketli arka plan
    def _init_background(self):
        cv = self.bg
        self.blobs = []
        for color, ph in BLOBS:
            tag = f"blob{len(self.blobs)}"
            for k in range(12):
                f = k / 11
                cv.create_oval(-1, -1, 1, 1, fill=mix(BG0, color, 0.05 + BLOB_STRENGTH * f * f), outline="", tags=(tag, "blobs"))
            self.blobs.append(dict(tag=tag, ph=ph, x=0.0, y=0.0))
        self._blob_shape = 0
        self.parts = []
        rnd = random.Random(7)
        snow = KIND == "snow"
        for i in range(170 if snow else 34):
            if snow:
                sz = rnd.choice((3, 3, 4, 4, 5, 6, 7, 8, 10))
                v, d = 0.0025 + sz * 0.0005, 1                          # kar aşağı yağıyor
                fill, line = rnd.choice(PARTICLES), SNOW_EDGE
            else:
                sz = rnd.choice((14, 18, 24, 30, 38, 46))
                v, d = 0.0007 + 0.0011 * rnd.random(), -1               # baloncuklar yukarı çıkıyor
                c = rnd.choice(PARTICLES)
                fill, line = mix(BG0, c, 0.5), mix(BG0, c, 0.95)
            it = cv.create_oval(0, 0, sz, sz, fill=fill, outline=line, width=1 if snow else 2, tags="parts")
            self.parts.append(dict(it=it, x=rnd.random(), y=rnd.random(), v=v, d=d, sz=sz, ph=rnd.random() * 6.28, sw=0.4 + rnd.random() * 1.2))
        self._draw_sky()
        self._draw_header()

    def _draw_sky(self):
        """Kış teması: gökyüzü gradyanı ve altta karlı tepeler (pencere boyutuna göre çiziliyor)."""
        cv = self.bg
        if not SKY:
            return
        W, H = max(cv.winfo_width(), 400), max(cv.winfo_height(), 300)
        if self._sky_shape == (W, H):
            return
        self._sky_shape = (W, H)
        cv.delete("sky")
        n = 60
        for i in range(n):
            cv.create_rectangle(0, H * i / n, W, H * (i + 1) / n + 1, fill=mix(SKY[0], SKY[1], i / (n - 1)), outline="", tags="sky")
        for base, col, amp in ((H - 46, "#EAF4FD", 22), (H - 30, "#FFFFFF", 16)):
            pts = [0, H]
            for x in range(0, W + 41, 40):
                pts += [x, base + amp * math.sin(x / 150.0 + base) + amp * 0.5 * math.sin(x / 61.0)]
            pts += [W, H]
            cv.create_polygon(pts, smooth=True, fill=col, outline="", tags="sky")
        self._lower_background()

    def _lower_background(self):
        self.bg.tag_lower("parts")
        self.bg.tag_lower("blobs")
        self.bg.tag_lower("sky")

    def _draw_header(self):
        cv = self.bg
        cv.delete("hdr")
        m = self.MARGIN
        # logo: küçük cevap kâğıdı
        round_rect(cv, m, 14, m + 42, 66, 8, fill="#FFFFFF", outline=LINE, tags="hdr")
        for i in range(3):
            for j in range(3):
                x, y = m + 11 + j * 10, 26 + i * 12
                filled = (i, j) in ((0, 1), (1, 2), (2, 0))
                cv.create_oval(x - 3.5, y - 3.5, x + 3.5, y + 3.5, fill=PRIMARY if filled else "", outline=PRIMARY, width=1, tags="hdr")
        cv.create_text(m + 56, 30, anchor="w", text="OMR", fill=HEAD_ACCENT, font=FN["head"], tags="hdr")
        dx = FN["head"].measure("OMR ")
        cv.create_text(m + 56 + dx, 30, anchor="w", text="· Automatic Answer Sheet Reader" + (" ❄" if KIND == "snow" else ""), fill=HEAD_TITLE, font=FN["head"], tags="hdr")
        cv.create_text(m + 56, 56, anchor="w", text="The paper is found, straightened, read and graded.", fill=HEAD_SUB, font=FN["head_sub"], tags="hdr")
        cv.tag_raise("hdr")
        self._draw_stepper()

    def _draw_stepper(self):
        cv = self.bg
        cv.delete("stepper")
        W = max(cv.winfo_width(), 400)
        n = len(GC.STAGES)
        span = min(560, max(W - 780, 320))
        x0 = W - span - 50
        if x0 < 560:                                       # çok dar pencerede göstergeyi çizmiyoruz
            return
        xs = [x0 + span * i / (n - 1) for i in range(n)]
        for i in range(n - 1):
            done = self.stage_idx > i
            cv.create_line(xs[i] + 15, 30, xs[i + 1] - 15, 30, fill=GOOD if done else STEP_LINE, width=3, tags="stepper")
        for i, (xc, (_, label, _)) in enumerate(zip(xs, GC.STAGES)):
            if self.stage_idx > i:
                fill, txt, outline, tc = GOOD, "✓", GOOD, "#FFFFFF"
            elif self.stage_idx == i:
                fill, txt, outline, tc = PRIMARY, str(i + 1), (ACCENT if self.pulse else PRIMARY_HOVER), "#FFFFFF"
            else:
                fill, txt, outline, tc = STEP_IDLE_FILL, str(i + 1), STEP_IDLE_LINE, STEP_IDLE_TEXT
            if self.stage_idx == i:                         # etkin adımın parıltısı
                cv.create_oval(xc - 22, 8, xc + 22, 52, fill=mix(BG0, PRIMARY, 0.30 if self.pulse else 0.16), outline="", tags="stepper")
            cv.create_oval(xc - 15, 15, xc + 15, 45, fill=fill, outline=outline, width=2, tags="stepper")
            cv.create_text(xc, 30, text=txt, fill=tc, font=FN["step_num"], tags="stepper")
            cv.create_text(xc, 62, text=label, fill=HEAD_TITLE if self.stage_idx >= i else HEAD_SUB, font=FN["step_lab"], tags="stepper")
        cv.tag_raise("stepper")

    def _set_stage(self, idx):
        self.stage_idx = idx
        self._draw_stepper()

    def _tick(self):
        """Saniyede yaklaşık 25 kare: ışık lekeleri süzülüyor, kar yağıyor ya da baloncuklar yükseliyor, tarama çizgisi iniyor."""
        try:
            cv = self.bg
            W, H = max(cv.winfo_width(), 400), max(cv.winfo_height(), 300)
            t = time.time() - self.t0
            for b in self.blobs:
                r = max(W, H) * 0.34
                nx = W * (0.5 + 0.42 * math.sin(t * 0.11 + b["ph"]))
                ny = H * (0.5 + 0.40 * math.cos(t * 0.083 + b["ph"] * 1.3))
                if self._blob_shape != (W, H):             # pencere boyutu değiştiyse halkaları yeniden boyutlandırıyoruz
                    items = cv.find_withtag(b["tag"])
                    for k, it in enumerate(items):
                        rr = r * (1 - k / len(items) * 0.9)
                        cv.coords(it, nx - rr, ny - rr, nx + rr, ny + rr)
                else:
                    cv.move(b["tag"], nx - b["x"], ny - b["y"])
                b["x"], b["y"] = nx, ny
            self._blob_shape = (W, H)
            snow = KIND == "snow"
            for p in self.parts:
                p["y"] += p["v"] * p["d"]
                if p["d"] > 0 and p["y"] > 1.02:
                    p["y"], p["x"] = -0.03, random.random()
                elif p["d"] < 0 and p["y"] < -0.06:
                    p["y"], p["x"] = 1.04, random.random()
                amp = 0.012 if snow else 0.02
                x = (p["x"] + amp * math.sin(t * p["sw"] + p["ph"])) * W
                y = p["y"] * H
                cv.coords(p["it"], x, y, x + p["sz"], y + p["sz"])
            if self.busy and self.scan_box:
                ox, oy, dw, dh = self.scan_box
                y = oy + ((t * 0.55) % 1.0) * dh
                self.cv_photo.delete("scan")
                self.cv_photo.create_rectangle(ox, y - 14, ox + dw, y + 14, fill=mix(CARD, ACCENT, 0.22), outline="", tags="scan")
                self.cv_photo.create_rectangle(ox, y - 4, ox + dw, y + 4, fill=mix(CARD, ACCENT, 0.55), outline="", tags="scan")
                self.cv_photo.create_line(ox, y, ox + dw, y, fill=ACCENT, width=2, tags="scan")
        finally:
            self.root.after(40, self._tick)

    # ------------------------------------------------------------------ boş / meşgul durumlar
    def _size(self, cv):
        return max(cv.winfo_width(), 300), max(cv.winfo_height(), 260)

    def _draw_empty(self):
        self.scan_box = None
        self.cv_photo.configure(cursor="hand2")
        self.cv_sheet.configure(cursor="arrow")
        cv = self.cv_photo
        w, h = self._size(cv)
        cv.delete("all")
        cv.create_rectangle(8, 8, w - 8, h - 8, outline=LINE, dash=(7, 5), width=2)
        cv.create_text(w // 2, h // 2 - 52, text="📷", font=FN["icon"], fill=DIM)
        cv.create_text(w // 2, h // 2 + 14, text="Click to choose a photo", font=FN["hero"], fill=TEXT)
        cv.create_text(w // 2, h // 2 + 44, text="or pick a sample below", font=FN["body"], fill=MUTED)
        w2, h2 = self._size(self.cv_sheet)
        self.cv_sheet.delete("all")
        self.cv_sheet.create_text(w2 // 2, h2 // 2, text="The rectified sheet will appear here", font=FN["body"], fill=DIM)

    def _show_preview(self, scan):
        """Seçilen ham fotoğrafı (hızlı olsun diye küçük) gösterir; scan=True ise üstünde tarama çizgisi geziyor."""
        cv = self.cv_photo
        w, h = self._size(cv)
        cv.delete("all")
        self.scan_box = None
        try:
            b64, (dw, dh) = GC.thumbnail_b64(self.current_path, w - 4, h - 4)
            ph = tk.PhotoImage(data=b64)
            self.refs["preview"] = ph
            ox, oy = (w - dw) // 2, (h - dh) // 2
            cv.create_image(ox, oy, image=ph, anchor="nw")
            cv.create_rectangle(ox, oy, ox + dw, oy + dh, outline=LINE)
            if scan:
                self.scan_box = (ox, oy, dw, dh)
        except Exception:                                  # noqa: BLE001 - dosya açılamazsa sadece yazı gösteriyoruz
            cv.create_text(w // 2, h // 2, text=os.path.basename(self.current_path or ""), font=FN["body"], fill=MUTED)

    def _draw_busy(self):
        cv = self.cv_sheet
        cv.configure(cursor="watch")
        cv.delete("all")
        w, h = self._size(cv)
        dots = "." * (int(time.time() * 3) % 4)
        cv.create_text(w // 2, h // 2 - 12, text="Reading" + dots, font=FN["hero"], fill=PRIMARY)
        cv.create_text(w // 2, h // 2 + 24, text=self.stage_text, font=FN["body"], fill=MUTED)

    def _draw_failed(self):
        self._show_preview(False)
        cv = self.cv_sheet
        w, h = self._size(cv)
        cv.delete("all")
        cv.create_text(w // 2, h // 2, text="A sheet could not be extracted from this photo", font=FN["body"], fill=BAD)
        self.cv_photo.configure(cursor="hand2")

    def _draw_cancelled(self):
        cv = self.cv_sheet
        cv.configure(cursor="arrow")
        w, h = self._size(cv)
        cv.delete("all")
        cv.create_text(w // 2, h // 2 - 12, text="Reading cancelled", font=FN["hero"], fill=WARN)
        cv.create_text(w // 2, h // 2 + 22, text="Click another photo or press\n“Re-read”", font=FN["body"], fill=MUTED, justify="center")

    def _empty_click(self, _e):
        if not self.data and not self.busy:
            self.choose_file()

    def _show_banner(self, kind, title, text):
        bg, fg = BANNER_ERR if kind == "error" else BANNER_WARN
        for wdg in (self.banner, self.banner_title, self.banner_text):
            wdg.configure(bg=bg)
        self.banner_title.configure(text=title, fg=fg)
        self.banner_text.configure(text=text, fg=fg)
        if not self.banner_shown:
            self.banner.pack(side="top", fill="x", padx=12, pady=(0, 6), after=self.top_frame)
            self.banner_shown = True

    def _hide_banner(self):
        if self.banner_shown:
            self.banner.pack_forget()
            self.banner_shown = False

    def _reset_tiles(self):
        self.hl_q = None
        self.tiles.reset()

    def _clear_results(self):
        self.gauge.reset()
        self.chips.reset()
        self._hide_banner()
        self._reset_tiles()
        self.btn_save.set_enabled(False)
        self.btn_folder.set_enabled(False)

    def _set_busy(self, busy):
        self.busy = busy
        self.btn_again.set_enabled(not busy and bool(self.current_path))
        self.btn_cancel.set_enabled(busy)
        if busy:
            self.t_start = time.time()
        else:
            self.cv_photo.delete("scan")
            self.scan_box = None
            for cv in (self.cv_photo, self.cv_sheet):
                cv.configure(cursor="arrow")

    # ------------------------------------------------------------------ eylemler
    def bump_font(self, d):
        new = max(-2, min(5, self.delta + d))
        if new == self.delta:
            return
        self.delta = new
        for name, (size, _b, _k) in FONT_SPEC.items():
            FN[name].configure(size=size + new)
        for b in (self.btn_open, self.btn_again, self.btn_cancel, self.btn_thumbs, self.btn_fm, self.btn_fp, self.btn_theme, self.btn_save, self.btn_folder):
            b._draw()
        self.relayout()
        self._draw_header()

    def choose_file(self):
        start = os.path.join(GC.ROOT, "data", "photos")
        path = filedialog.askopenfilename(title="Choose a photo of the answer sheet", initialdir=start if os.path.isdir(start) else None,
                                          filetypes=[("Photos", "*.jpg *.jpeg *.png *.bmp *.tif *.tiff"), ("All files", "*.*")])
        if path:
            self.run(path)

    def rerun(self):
        if self.current_path and not self.busy:
            self.run(self.current_path)

    def toggle_thumbs(self):
        self.thumbs_open = not self.thumbs_open
        self.btn_thumbs.set_text("Samples ▾" if self.thumbs_open else "Samples ▸")
        self.relayout()

    def cancel(self):
        """Süren okumayı bırakır, sonucunu atar. Çalışan iş parçacığı bir sonraki adımın başında kendiliğinden duruyor."""
        if not self.busy:
            return
        self.run_id += 1
        self.cancelled = True
        self._set_busy(False)
        self._set_stage(-1)
        self.gauge.reset()
        self._show_preview(False)
        self._draw_cancelled()
        self._status("Cancelled. Pick another photo or press “Re-read”.")

    def run(self, path):
        """Yeni bir okuma başlatır; biri sürüyorsa onu iptal edip yenisine geçiyor."""
        key, err = GC.parse_key_text(self.key_var.get())
        if err:
            self.key_msg.configure(text=err)
            self.key_entry.focus_set()
            return
        self.key_msg.configure(text="")
        self.run_id += 1
        rid = self.run_id
        self.current_path = path
        self.data = None
        self.fail_data = None
        self.failed = False
        self.cancelled = False
        self.sheet_geom = None
        self._clear_results()
        self._select_thumb(path)
        self._set_busy(True)
        self.stage_text = GC.STAGES[0][2]
        self._set_stage(0)
        self._show_preview(True)
        self._draw_busy()
        self.status.configure(text=f"Reading: {os.path.basename(path)}")
        q = self.q

        def progress(name):
            if self.run_id != rid:                                  # bu arada iptal edildi ya da başka fotoğraf seçildi
                raise RuntimeError("iptal")
            q.put(("stage", rid, name))

        def work():
            q.put(("done", rid, GC.analyze(path, key, progress=progress)))
        threading.Thread(target=work, daemon=True).start()

    def _poll(self):
        try:
            while True:
                kind, rid, payload = self.q.get_nowait()
                if kind != "thumbs" and rid != self.run_id:         # eski (iptal edilmiş) bir okumanın mesajı
                    continue
                if kind == "stage":
                    if payload in GC.STAGE_KEYS:
                        i = GC.STAGE_KEYS.index(payload)
                        self.stage_text = GC.STAGES[i][2]
                        self._set_stage(i)
                elif kind == "thumbs":
                    self._fill_thumbs(payload)
                elif kind == "done":
                    self._finished(payload)
        except queue.Empty:
            pass
        if self.busy:
            self.pulse = not self.pulse
            self._draw_stepper()
            self._draw_busy()
            self.status.configure(text=f"Reading: {os.path.basename(self.current_path or '')} … {time.time() - self.t_start:.0f} s")
        self.root.after(220, self._poll)

    def _finished(self, data):
        self._set_busy(False)
        if not data["ok"]:
            self.data = None
            self.failed = True
            self.fail_data = data
            self._show_error(data)
            return
        self.data = data
        self._show_result(data, animate=True)

    def _show_error(self, data):
        self._set_stage(-1)
        self.gauge.error()
        self._show_banner("error", data["title"], data["message"])
        self._draw_failed()
        self._status(f"Could not read: {os.path.basename(data['path'])}")

    def _show_result(self, data, animate):
        self._set_stage(5)
        self.gauge.show(data["score"], data["max_score"], data["percent"])
        for k, v in data["counts"].items():
            self.chips.set(k, str(v))
        if data["warnings"]:
            self._show_banner("warn", "Warning", "\n".join("• " + w for w in data["warnings"]))
        self.btn_save.set_enabled(True)
        self.btn_folder.set_enabled(bool(self.saved_dir))
        self._draw_images()
        rid = self.run_id
        for i, (no, read, key, text, tag) in enumerate(data["rows"]):          # kutucuklar sırayla beliriyor (tema değişince hemen)
            if animate:
                self.root.after(40 * i + 120, lambda i=i, no=no, read=read, tag=tag: self._tile_set(rid, i, no, read, tag))
            else:
                self._tile_set(rid, i, no, read, tag)
        if animate:
            self.saved_dir = None
            self._status(f"Done: {os.path.basename(data['path'])} — {data['seconds']:.1f} s.   Click a question tile to highlight its row on the sheet.")

    def _tile_set(self, rid, i, no, read, tag):
        if rid != self.run_id or not self.data:           # bu arada yeni bir okuma başladıysa eski sonucu yazmıyoruz
            return
        self.tiles.set(i, f"{no}\n{read} {TILE_SYM[tag]}", tag)

    def _status(self, text):
        self._status_default = text
        self.status.configure(text=text)

    def _tile_hover(self, q, over):
        if over and self.data and q is not None:
            no, read, key, text, tag = self.data["rows"][q]
            self.status.configure(text=f"Question {no}:  read = {read}   ·   key = {key}   ·   {text}")
        else:
            self.status.configure(text=self._status_default)

    def _tile_click(self, q):
        if not self.data:
            return
        self.hl_q = None if self.hl_q == q else q
        self.tiles.set_highlight(self.hl_q)
        self._draw_highlight()

    def save(self):
        if not self.data:
            return
        try:
            self.saved_dir = GC.save_outputs(self.data)
        except OSError as e:
            self._status(f"Could not save: {e}")
            return
        self.btn_folder.set_enabled(True)
        self._status(f"Saved: {self.saved_dir}")

    def open_folder(self):
        if not self.saved_dir:
            return
        try:
            if sys.platform.startswith("win"):
                os.startfile(self.saved_dir)                         # noqa: S606
            elif sys.platform == "darwin":
                subprocess.Popen(["open", self.saved_dir])
            else:
                subprocess.Popen(["xdg-open", self.saved_dir])
        except OSError as e:
            self._status(f"Could not open folder: {e}")

    # ------------------------------------------------------------------ görüntü çizimi
    def _schedule_redraw(self):
        if self._resize_job:
            self.root.after_cancel(self._resize_job)
        self._resize_job = self.root.after(120, self._redraw)

    def _redraw(self):
        self._resize_job = None
        if self.data:
            self._draw_images()
        elif self.busy:
            self._show_preview(True)
            self._draw_busy()
        elif self.failed:
            self._draw_failed()
        elif self.cancelled:
            self._show_preview(False)
            self._draw_cancelled()
        else:
            self._draw_empty()

    def _draw_images(self):
        if not self.data:
            return
        self.scan_box = None
        for name, cv, img in (("photo", self.cv_photo, self.data["photo_img"]), ("sheet", self.cv_sheet, self.data["sheet_img"])):
            w, h = cv.winfo_width(), cv.winfo_height()
            if w < 20 or h < 20:
                continue
            b64, (dw, dh) = GC.fit_png_base64(img, w - 4, h - 4)
            ph = tk.PhotoImage(data=b64)
            self.refs[name] = ph                           # referansı tutmazsak görüntü kayboluyor
            cv.configure(cursor="arrow")
            cv.delete("all")
            ox, oy = (w - dw) // 2, (h - dh) // 2
            cv.create_image(ox, oy, image=ph, anchor="nw")
            cv.create_rectangle(ox, oy, ox + dw, oy + dh, outline=LINE)
            if name == "sheet":
                self.sheet_geom = (ox, oy, dw / img.size[0])
        self._draw_highlight()

    def _draw_highlight(self):
        self.cv_sheet.delete("hl")
        if self.hl_q is None or not self.sheet_geom:
            return
        ox, oy, k = self.sheet_geom
        x1, y1, x2, y2 = GC.question_box(self.hl_q)
        self.cv_sheet.create_rectangle(ox + x1 * k, oy + y1 * k, ox + x2 * k, oy + y2 * k, outline=WARN, width=3, tags="hl")

    # ------------------------------------------------------------------ örnek fotoğraf şeridi
    def _load_thumbs(self):
        items = []
        for name, path in self.samples:
            try:
                b64, _ = GC.thumbnail_b64(path, 70, 92)
                items.append((name, path, b64))
            except Exception:                              # noqa: BLE001 - bozuk bir dosya şeridi bozmasın
                continue
        self.q.put(("thumbs", None, items))

    def _fill_thumbs(self, items):
        self.thumb_cache = items
        g = self.gal
        g.delete("all")
        self.thumb_items = []
        x = 10
        for i, (name, path, b64) in enumerate(items):
            ph = tk.PhotoImage(data=b64)
            self.refs[f"thumb{i}"] = ph
            demo = name.startswith("demo/")
            tag = f"th{i}"
            round_rect(g, x, 4, x + 78, 98, 10, fill=THUMB_BG, outline=LINE, width=1, tags=(tag, f"box{i}"))
            g.create_image(x + 39, 51, image=ph, anchor="center", tags=(tag,))
            label = ("⚠ " if demo else "") + os.path.splitext(name.split("/")[-1])[0].replace("sheet", "")
            g.create_text(x + 39, 111, text=label, font=FN["tiny"], fill=ORANGE if demo else MUTED, tags=(tag,))
            g.tag_bind(tag, "<Button-1>", lambda e, p=path: self._thumb_click(p))
            g.tag_bind(tag, "<Enter>", lambda e, i=i: self._thumb_hover(i, True))
            g.tag_bind(tag, "<Leave>", lambda e, i=i: self._thumb_hover(i, False))
            self.thumb_items.append((path, i))
            x += 90
        g.configure(scrollregion=(0, 0, x + 6, 124))
        if self.current_path:
            self._select_thumb(self.current_path)

    def _thumb_click(self, path):
        self.run(path)

    def _thumb_hover(self, i, over):
        if i != self.selected_thumb:
            self.gal.itemconfigure(f"box{i}", outline=VIOLET if over else LINE, width=2 if over else 1)
        self.gal.configure(cursor="hand2" if over else "arrow")

    def _select_thumb(self, path):
        self.selected_thumb = None
        for p, i in self.thumb_items:
            same = os.path.abspath(p) == os.path.abspath(path)
            self.gal.itemconfigure(f"box{i}", outline=PRIMARY if same else LINE, width=3 if same else 1)
            if same:
                self.selected_thumb = i


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    theme = "kis" if "--kis" in argv else "renkli"
    args = [a for a in argv if not a.startswith("--")]
    if sys.platform.startswith("win"):
        try:                                               # Windows'ta yazının bulanık çıkmasını önlüyor
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:                                  # noqa: BLE001
            pass
    root = tk.Tk()
    App(root, args[0] if args else None, theme)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
