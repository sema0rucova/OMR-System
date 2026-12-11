"""Basit arayüz (tkinter): fotoğraf seç -> kâğıt, düzeltilmiş sayfa ve puan yan yana görünür.

Çalıştırma (proje klasöründen):   python -m src.gui          (Windows'ta:  py -m src.gui)
                                  python -m src.gui foto.jpg  (doğrudan bir fotoğrafla başlar)

tkinter, Python ile birlikte gelir; ek paket gerekmez. Okuma işi ayrı bir iş parçacığında yapılır, pencere donmaz.
Asıl hesaplama `src/main.py` hattıdır; burada yalnızca gösterim vardır (mantık: `src/gui_core.py`).
"""
import os
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, ttk

from . import gui_core as GC

# ---- renkler / yazı tipleri
NAVY, TEAL, BG, WHITE = "#12355B", "#0F766E", "#F4F6FA", "#FFFFFF"
GREEN, RED, ORANGE, GREY, INK = "#15803D", "#B91C1C", "#C2410C", "#6B7280", "#1F2633"
ROW_BG = {"correct": "#E6F6EC", "wrong": "#FDE8E8", "blank": "#F1F3F5", "invalid": "#FFF1E0"}
FONT = "Segoe UI"


class App:
    def __init__(self, root, first_photo=None):
        self.root = root
        self.data = None                 # son başarılı analiz
        self.current_path = None
        self.q = queue.Queue()
        self.busy = False
        self.t_start = 0.0
        self.saved_dir = None
        self.photo_refs = {}             # PhotoImage'lar silinmesin diye
        self._resize_job = None

        root.title("OMR – Otomatik Cevap Kâğıdı Okuyucu")
        w = min(1200, int(root.winfo_screenwidth() * 0.94))
        h = min(760, int(root.winfo_screenheight() * 0.90))
        root.geometry(f"{w}x{h}+{max((root.winfo_screenwidth() - w) // 2, 0)}+{max((root.winfo_screenheight() - h) // 3, 0)}")
        root.minsize(900, 600)
        root.configure(bg=BG)
        self._style()
        self._build()
        root.bind("<Control-o>", lambda e: self.choose_file())
        root.after(100, self._poll)
        self._show_empty()
        if first_photo:
            root.after(300, lambda: self.run(first_photo))

    # ------------------------------------------------------------------ görünüm
    def _style(self):
        st = ttk.Style(self.root)
        try:
            st.theme_use("clam")
        except tk.TclError:
            pass
        st.configure("Accent.TButton", font=(FONT, 12, "bold"), foreground=WHITE, background=TEAL, padding=(18, 9), borderwidth=0)
        st.map("Accent.TButton", background=[("active", "#0B5D56"), ("disabled", "#9CA3AF")])
        st.configure("Plain.TButton", font=(FONT, 10), padding=(12, 7))
        st.configure("TCombobox", padding=4)
        st.configure("Treeview", font=(FONT, 10), rowheight=24, borderwidth=0)
        st.configure("Treeview.Heading", font=(FONT, 10, "bold"))
        st.configure("Teal.Horizontal.TProgressbar", troughcolor="#DDE3EA", background=TEAL, borderwidth=0)

    def _build(self):
        r = self.root
        # --- başlık
        head = tk.Frame(r, bg=NAVY)
        head.pack(fill="x")
        tk.Label(head, text="OMR – Otomatik Cevap Kâğıdı Okuyucu", bg=NAVY, fg=WHITE, font=(FONT, 17, "bold")).pack(anchor="w", padx=20, pady=(12, 0))
        tk.Label(head, text="Fotoğraf seçin: program kâğıdı bulur, düzeltir, işaretleri okur ve puanlar.", bg=NAVY, fg="#C9D6E8",
                 font=(FONT, 10)).pack(anchor="w", padx=20, pady=(0, 12))

        # --- kontrol çubuğu
        bar = tk.Frame(r, bg=WHITE, highlightbackground="#DDE3EA", highlightthickness=1)
        bar.pack(fill="x", padx=14, pady=(12, 6))
        self.btn_open = ttk.Button(bar, text="📷  Fotoğraf Seç…", style="Accent.TButton", command=self.choose_file)
        self.btn_open.grid(row=0, column=0, rowspan=2, padx=(14, 12), pady=12)

        tk.Label(bar, text="Örnek fotoğraf:", bg=WHITE, fg=INK, font=(FONT, 10)).grid(row=0, column=1, sticky="w", pady=(10, 0))
        self.samples = GC.sample_photos()
        self.combo = ttk.Combobox(bar, state="readonly", width=34, values=[n for n, _ in self.samples])
        self.combo.grid(row=1, column=1, sticky="w", pady=(0, 10))
        self.combo.bind("<<ComboboxSelected>>", self._sample_chosen)

        tk.Label(bar, text="Cevap anahtarı (20 harf):", bg=WHITE, fg=INK, font=(FONT, 10)).grid(row=0, column=2, sticky="w", padx=(24, 0), pady=(10, 0))
        self.key_var = tk.StringVar(value=GC.DEFAULT_KEY)
        self.key_entry = tk.Entry(bar, textvariable=self.key_var, width=26, font=("Consolas", 12), relief="solid", bd=1)
        self.key_entry.grid(row=1, column=2, sticky="w", padx=(24, 0), pady=(0, 10))
        self.key_entry.bind("<Return>", lambda e: self.rerun())
        self.btn_again = ttk.Button(bar, text="Yeniden değerlendir", style="Plain.TButton", command=self.rerun, state="disabled")
        self.btn_again.grid(row=1, column=3, padx=(10, 0), pady=(0, 10))
        self.key_msg = tk.Label(bar, text="", bg=WHITE, fg=RED, font=(FONT, 9))
        self.key_msg.grid(row=0, column=3, sticky="w", padx=(10, 0), pady=(10, 0))

        # --- ana alan: 3 sütun
        main = tk.Frame(r, bg=BG)
        main.pack(fill="both", expand=True, padx=14, pady=6)
        main.columnconfigure(0, weight=3, uniform="c")
        main.columnconfigure(1, weight=3, uniform="c")
        main.columnconfigure(2, weight=3, uniform="c")
        main.rowconfigure(0, weight=1)

        self.cv_photo = self._image_panel(main, 0, "1 · Fotoğraf ve bulunan kâğıt köşeleri")
        self.cv_sheet = self._image_panel(main, 1, "2 · Düzeltilmiş sayfa (yeşil doğru · kırmızı yanlış · turuncu çoklu)")
        self._result_panel(main, 2)

        # --- durum çubuğu
        foot = tk.Frame(r, bg=BG)
        foot.pack(fill="x", padx=14, pady=(0, 10))
        self.status = tk.Label(foot, text="Hazır.", bg=BG, fg=GREY, font=(FONT, 10), anchor="w")
        self.status.pack(side="left")
        self.progress = ttk.Progressbar(foot, mode="indeterminate", length=220, style="Teal.Horizontal.TProgressbar")

    def _image_panel(self, parent, col, title):
        box = tk.Frame(parent, bg=WHITE, highlightbackground="#DDE3EA", highlightthickness=1)
        box.grid(row=0, column=col, sticky="nsew", padx=5)
        tk.Label(box, text=title, bg=WHITE, fg=NAVY, font=(FONT, 10, "bold"), anchor="w", wraplength=330, justify="left").pack(fill="x", padx=10, pady=(8, 4))
        cv = tk.Canvas(box, bg=WHITE, highlightthickness=0)
        cv.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        cv.bind("<Configure>", lambda e: self._schedule_redraw())
        return cv

    def _result_panel(self, parent, col):
        box = tk.Frame(parent, bg=WHITE, highlightbackground="#DDE3EA", highlightthickness=1)
        box.grid(row=0, column=col, sticky="nsew", padx=5)
        tk.Label(box, text="3 · Sonuç", bg=WHITE, fg=NAVY, font=(FONT, 10, "bold"), anchor="w").pack(fill="x", padx=10, pady=(8, 0))

        self.score_lbl = tk.Label(box, text="–", bg=WHITE, fg=TEAL, font=(FONT, 40, "bold"))
        self.score_lbl.pack(pady=(0, 0))
        self.pct_lbl = tk.Label(box, text="Henüz fotoğraf seçilmedi", bg=WHITE, fg=GREY, font=(FONT, 11))
        self.pct_lbl.pack()

        chips = tk.Frame(box, bg=WHITE)
        chips.pack(pady=8)
        self.chip = {}
        for i, (k, label, col_) in enumerate((("correct", "Doğru", GREEN), ("wrong", "Yanlış", RED), ("blank", "Boş", GREY), ("invalid", "Çoklu", ORANGE))):
            f = tk.Frame(chips, bg=WHITE)
            f.grid(row=0, column=i, padx=8)
            v = tk.Label(f, text="–", bg=WHITE, fg=col_, font=(FONT, 18, "bold"))
            v.pack()
            tk.Label(f, text=label, bg=WHITE, fg=col_, font=(FONT, 9)).pack()
            self.chip[k] = v

        self.msg = tk.Label(box, text="", bg=WHITE, fg=INK, font=(FONT, 10), justify="left", anchor="w", wraplength=330)
        self.msg.pack(fill="x", padx=12)

        btns = tk.Frame(box, bg=WHITE)
        btns.pack(side="bottom", fill="x", padx=10, pady=(2, 10))          # önce paketlenir: yer dar olsa da düğmeler kesilmez
        self.btn_save = ttk.Button(btns, text="💾 Sonuçları kaydet", style="Plain.TButton", command=self.save, state="disabled")
        self.btn_save.pack(side="left")
        self.btn_folder = ttk.Button(btns, text="Klasörü aç", style="Plain.TButton", command=self.open_folder, state="disabled")
        self.btn_folder.pack(side="left", padx=6)

        tf = tk.Frame(box, bg=WHITE)
        tf.pack(fill="both", expand=True, padx=10, pady=(6, 4))
        cols = ("no", "read", "key", "res")
        self.tree = ttk.Treeview(tf, columns=cols, show="headings", height=6, selectmode="none")
        for c, t, w, a in (("no", "Soru", 48, "center"), ("read", "Okunan", 70, "center"), ("key", "Anahtar", 70, "center"), ("res", "Durum", 120, "w")):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, anchor=a, stretch=(c == "res"))
        sb = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        for tag, bg in ROW_BG.items():
            self.tree.tag_configure(tag, background=bg)

    # ------------------------------------------------------------------ durumlar
    def _show_empty(self):
        self._draw_empty()

    def _draw_empty(self):
        for cv, text in ((self.cv_photo, "Henüz fotoğraf yok.\n\n«Fotoğraf Seç…» düğmesine basın\nveya listeden bir örnek seçin."),
                         (self.cv_sheet, "Okunan sayfa burada görünecek.")):
            cv.delete("all")
            cv.create_text(max(cv.winfo_width(), 300) // 2, max(cv.winfo_height(), 240) // 2, text=text, fill=GREY, font=(FONT, 11), justify="center")

    def _clear_results(self):
        self.score_lbl.config(text="–", fg=TEAL)
        self.pct_lbl.config(text="", fg=GREY)
        for v in self.chip.values():
            v.config(text="–")
        self.tree.delete(*self.tree.get_children())
        self.msg.config(text="", fg=INK)
        self.btn_save.config(state="disabled")
        self.btn_folder.config(state="disabled")

    def _set_busy(self, busy, text=None):
        self.busy = busy
        state = "disabled" if busy else "normal"
        self.btn_open.config(state=state)
        self.combo.config(state="disabled" if busy else "readonly")
        self.btn_again.config(state="disabled" if (busy or not self.current_path) else "normal")
        if busy:
            self.t_start = time.time()
            self.progress.pack(side="right")
            self.progress.start(12)
        else:
            self.progress.stop()
            self.progress.pack_forget()
        if text:
            self.status.config(text=text)

    # ------------------------------------------------------------------ eylemler
    def choose_file(self):
        if self.busy:
            return
        start = os.path.join(GC.ROOT, "data", "photos")
        path = filedialog.askopenfilename(title="Cevap kâğıdı fotoğrafını seçin", initialdir=start if os.path.isdir(start) else None,
                                          filetypes=[("Fotoğraflar", "*.jpg *.jpeg *.png *.bmp *.tif *.tiff"), ("Tüm dosyalar", "*.*")])
        if path:
            self.combo.set("")
            self.run(path)

    def _sample_chosen(self, _e=None):
        i = self.combo.current()
        if i >= 0 and not self.busy:
            self.run(self.samples[i][1])

    def rerun(self):
        if self.current_path and not self.busy:
            self.run(self.current_path)

    def run(self, path):
        if self.busy:
            return
        key, err = GC.parse_key_text(self.key_var.get())
        if err:
            self.key_msg.config(text=err)
            self.key_entry.focus_set()
            return
        self.key_msg.config(text="")
        self.current_path = path
        self.data = None
        self._clear_results()
        self.cv_photo.delete("all")
        self.cv_sheet.delete("all")
        self.pct_lbl.config(text="Okunuyor…")
        self._set_busy(True, f"Okunuyor: {os.path.basename(path)}  (kâğıt bulunuyor, düzeltiliyor, işaretler okunuyor; birkaç saniye sürer)")

        def work():
            self.q.put(GC.analyze(path, key))
        threading.Thread(target=work, daemon=True).start()

    def _poll(self):
        try:
            while True:
                data = self.q.get_nowait()
                self._finished(data)
        except queue.Empty:
            pass
        if self.busy:
            self.status.config(text=f"Okunuyor: {os.path.basename(self.current_path or '')} … {time.time() - self.t_start:.0f} sn")
        self.root.after(150, self._poll)

    def _finished(self, data):
        self._set_busy(False)
        if not data["ok"]:
            self.data = None
            self.score_lbl.config(text="!", fg=RED)
            self.pct_lbl.config(text=data["title"], fg=RED)
            self.msg.config(text=data["message"], fg=INK)
            self._show_empty()
            self.status.config(text=f"Okunamadı: {os.path.basename(data['path'])}")
            return
        self.data = data
        self.pct_lbl.config(fg=GREY)
        self.score_lbl.config(text=f"{data['score']} / {data['max_score']}", fg=TEAL)
        self.pct_lbl.config(text=f"%{data['percent']:.0f} doğru")
        for k, v in data["counts"].items():
            self.chip[k].config(text=str(v))
        for no, read, key, text, tag in data["rows"]:
            self.tree.insert("", "end", values=(no, read, key, text), tags=(tag,))
        warn = "\n".join("⚠ " + w for w in data["warnings"])
        self.msg.config(text=warn, fg=ORANGE)
        self.btn_save.config(state="normal")
        self.btn_folder.config(state="disabled")
        self.saved_dir = None
        self._draw_images()
        self.status.config(text=f"Bitti: {os.path.basename(data['path'])} — {data['seconds']:.1f} sn")

    def save(self):
        if not self.data:
            return
        try:
            self.saved_dir = GC.save_outputs(self.data)
        except OSError as e:
            self.status.config(text=f"Kaydedilemedi: {e}")
            return
        self.btn_folder.config(state="normal")
        self.status.config(text=f"Kaydedildi: {self.saved_dir}")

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
            self.status.config(text=f"Klasör açılamadı: {e}")

    # ------------------------------------------------------------------ görüntü çizimi
    def _schedule_redraw(self):
        if self._resize_job:
            self.root.after_cancel(self._resize_job)
        self._resize_job = self.root.after(120, self._draw_images)

    def _draw_images(self):
        self._resize_job = None
        if not self.data:
            if not self.busy:
                self._draw_empty()
            return
        for name, cv, img in (("photo", self.cv_photo, self.data["photo_img"]), ("sheet", self.cv_sheet, self.data["sheet_img"])):
            w, h = cv.winfo_width(), cv.winfo_height()
            if w < 20 or h < 20:
                continue
            b64, _ = GC.fit_png_base64(img, w - 4, h - 4)
            ph = tk.PhotoImage(data=b64)
            self.photo_refs[name] = ph                    # referansı tut, yoksa görüntü kaybolur
            cv.delete("all")
            cv.create_image(w // 2, h // 2, image=ph, anchor="center")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if sys.platform.startswith("win"):
        try:                                               # Windows'ta bulanık yazıyı önler
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:                                  # noqa: BLE001
            pass
    root = tk.Tk()
    App(root, argv[0] if argv else None)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
