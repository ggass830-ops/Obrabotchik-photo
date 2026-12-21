from __future__ import annotations
import os, subprocess, sys
from tkinter import filedialog, messagebox
import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

EXT = (".jpg", ".jpeg", ".png", ".bmp", ".webp")
FORMATS = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}
POS = {"Справа снизу": (1, 1), "Слева снизу": (0, 1), "Справа сверху": (1, 0), "Слева сверху": (0, 0), "По центру": (0.5, 0.5)}
FILTERS = ["Без фильтра", "Чёрно-белый", "Сепия", "Резкость"]
FONTS = ("arial.ttf", "DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
LANCZOS = getattr(Image, "Resampling", Image).LANCZOS

def get_font(size):
    for name in FONTS:
        try: return ImageFont.truetype(name, size)
        except OSError: pass
    try: return ImageFont.load_default(size)
    except TypeError: return ImageFont.load_default()

def edit(img, filt, angle):
    if filt in ("Чёрно-белый", "Сепия"):
        gray = ImageOps.grayscale(img)
        color = gray if filt == "Чёрно-белый" else ImageOps.colorize(gray, "#2b1a0a", "#fff0d0")
        alpha = img.getchannel("A")
        img = color.convert("RGBA"); img.putalpha(alpha)
    elif filt == "Резкость": img = img.filter(ImageFilter.SHARPEN)
    return img.rotate(-angle, expand=True) if angle else img

def add_mark(img, mark, pos):
    text = mark.replace("\n", " ").strip()
    if not text: return img
    base, layer = img.convert("RGBA"), Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw, size = ImageDraw.Draw(layer), max(12, round(base.width * 0.05))
    pad = min(max(6, base.width // 40), max(4, base.width // 8))
    font = get_font(size)
    l, t, r, b = draw.textbbox((0, 0), text, font=font)
    while r - l > max(20, base.width - 2 * pad) and size > 8:
        size = max(8, size - (4 if size > 32 else 2))
        font = get_font(size)
        l, t, r, b = draw.textbbox((0, 0), text, font=font)
    w, h, tw, th = base.width, base.height, r - l, b - t
    kx, ky = POS[pos]
    x = max(2 - l, round(pad + (w - tw - 2 * pad) * kx) - l)
    y = max(2 - t, round(pad + (h - th - 2 * pad) * ky) - t)
    fill, sh = (255, 255, 255, 217), (0, 0, 0, 144)
    d = max(1, size // 28)
    draw.text((x + d, y + d), text, font=font, fill=sh)
    draw.text((x, y), text, font=font, fill=fill)
    return Image.alpha_composite(base, layer)

def process(src, dst, width, fmt, mark, pos, filt, angle, quality):
    old_b = os.path.getsize(src)
    with Image.open(src) as raw: img = ImageOps.exif_transpose(raw).convert("RGBA")
    old = img.size
    img = edit(img, filt, angle)
    if width: img = img.resize((width, max(1, round(img.height * width / img.width))), LANCZOS)
    if mark: img = add_mark(img, mark, pos)
    if fmt == "JPEG": img = Image.alpha_composite(Image.new("RGBA", img.size, "white"), img).convert("RGB")
    img.save(dst, fmt) if fmt == "PNG" else img.save(dst, fmt, quality=quality)
    return old, img.size, old_b, os.path.getsize(dst)

def open_path(path):
    if not path or not os.path.exists(path): return messagebox.showwarning("Ошибка", "Папка не найдена")
    try: os.startfile(path) if sys.platform.startswith("win") else subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", path])
    except Exception as e: messagebox.showerror("Ошибка", str(e))

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Пакетный обработчик фото v1.2"); self.geometry("880x580"); self.minsize(740, 480)
        self.out_dir = ""; self.sel = self.prev_id = None
        self.files, self.refs = [], {}
        self.vw, self.vmark, self.vfmt = ctk.StringVar(), ctk.StringVar(), ctk.StringVar(value="JPEG")
        self.vpos, self.vfilt = ctk.StringVar(value="Справа снизу"), ctk.StringVar(value=FILTERS[0])
        self.vrot, self.vpref = ctk.StringVar(value="0°"), ctk.StringVar()
        self.vmark.trace_add("write", lambda *_: self.sched())
        top = ctk.CTkFrame(self, fg_color="transparent"); top.pack(fill="x", padx=12, pady=(8, 2))
        ctk.CTkLabel(top, text="Пакетный обработчик фото v1.2", font=ctk.CTkFont(size=17, weight="bold")).pack(side="left")
        self.sw = ctk.CTkSwitch(top, text="Тёмная тема", command=lambda: ctk.set_appearance_mode("dark" if self.sw.get() else "light")); self.sw.pack(side="right")
        self.tabs = ctk.CTkTabview(self); self.tabs.pack(fill="both", expand=True, padx=12, pady=4)
        t1, t2, t3 = self.tabs.add("Обработка"), self.tabs.add("Водяной знак"), self.tabs.add("Результаты")
        bar = ctk.CTkFrame(t1, fg_color="transparent"); bar.pack(fill="x", padx=4, pady=4)
        self.b_dir = ctk.CTkButton(bar, text="Выбрать папку", width=120, command=self.pick_dir); self.b_dir.pack(side="left")
        mid = ctk.CTkFrame(t1, fg_color="transparent"); mid.pack(fill="both", expand=True, padx=4, pady=4)
        mid.grid_rowconfigure(0, weight=1); mid.grid_columnconfigure((0, 1), weight=1)
        self.flist = ctk.CTkScrollableFrame(mid); self.flist.grid(row=0, column=0, padx=(0, 6), sticky="nsew")
        pb1 = ctk.CTkFrame(mid); pb1.grid(row=0, column=1, sticky="nsew")
        self.p1_img, self.p1_txt = ctk.CTkLabel(pb1, text=""), ctk.CTkLabel(pb1, text="Выберите фото для превью", text_color="gray"); self.p1_txt.pack(expand=True)
        self.p1_cap = ctk.CTkLabel(pb1, text="", font=ctk.CTkFont(size=11), text_color="gray"); self.p1_cap.pack(side="bottom", pady=4)
        cfg = ctk.CTkFrame(t1); cfg.pack(fill="x", padx=4, pady=2); cfg.grid_columnconfigure(3, weight=1)
        ctk.CTkLabel(cfg, text="Ширина:").grid(row=0, column=0, padx=(8, 4), pady=6)
        ctk.CTkEntry(cfg, width=72, placeholder_text="авто", textvariable=self.vw).grid(row=0, column=1)
        ctk.CTkLabel(cfg, text="Формат:").grid(row=0, column=2, padx=(10, 4))
        ctk.CTkOptionMenu(cfg, width=84, values=list(FORMATS), variable=self.vfmt, command=lambda _: self.sched()).grid(row=0, column=3, sticky="w")
        ctk.CTkLabel(cfg, text="Знак:").grid(row=1, column=0, padx=(8, 4), pady=(0, 6))
        ctk.CTkEntry(cfg, textvariable=self.vmark, placeholder_text="Текст водяного знака").grid(row=1, column=1, columnspan=3, padx=(0, 8), pady=(0, 6), sticky="ew")
        ctk.CTkLabel(cfg, text="Фильтр:").grid(row=2, column=0, padx=(8, 4), pady=(0, 6))
        ctk.CTkOptionMenu(cfg, width=120, values=FILTERS, variable=self.vfilt, command=lambda _: self.sched()).grid(row=2, column=1, pady=(0, 6))
        ctk.CTkLabel(cfg, text="Поворот:").grid(row=2, column=2, padx=(10, 4), pady=(0, 6))
        ctk.CTkOptionMenu(cfg, width=84, values=["0°", "90°", "180°", "270°"], variable=self.vrot, command=lambda _: self.sched()).grid(row=2, column=3, sticky="w", pady=(0, 6))
        ctk.CTkLabel(cfg, text="Префикс:").grid(row=3, column=0, padx=(8, 4), pady=(0, 6))
        ctk.CTkEntry(cfg, width=120, textvariable=self.vpref).grid(row=3, column=1, pady=(0, 6))
        self.l_q = ctk.CTkLabel(cfg, text="Качество: 90%"); self.l_q.grid(row=3, column=2, padx=(10, 4), pady=(0, 6))
        self.sl_q = ctk.CTkSlider(cfg, from_=10, to=100, command=lambda v: self.l_q.configure(text=f"Качество: {round(v)}%"))
        self.sl_q.set(90); self.sl_q.grid(row=3, column=3, padx=(0, 8), pady=(0, 6), sticky="ew")
        t2.grid_rowconfigure(0, weight=1); t2.grid_columnconfigure(1, weight=1)
        wc = ctk.CTkFrame(t2); wc.grid(row=0, column=0, padx=(4, 8), pady=6, sticky="ns")
        ctk.CTkLabel(wc, text="Текст:").pack(anchor="w", padx=10, pady=(10, 2)); ctk.CTkEntry(wc, width=190, textvariable=self.vmark).pack(padx=10, pady=(0, 10))
        ctk.CTkLabel(wc, text="Позиция:").pack(anchor="w", padx=10)
        ctk.CTkOptionMenu(wc, width=190, values=list(POS), variable=self.vpos, command=lambda _: self.sched()).pack(padx=10, pady=(0, 10))
        pb2 = ctk.CTkFrame(t2); pb2.grid(row=0, column=1, padx=(0, 4), pady=6, sticky="nsew")
        self.p2_img, self.p2_txt = ctk.CTkLabel(pb2, text=""), ctk.CTkLabel(pb2, text="Выберите фото во вкладке «Обработка»", text_color="gray"); self.p2_txt.pack(expand=True)
        rb = ctk.CTkFrame(t3, fg_color="transparent"); rb.pack(fill="x", padx=4, pady=4)
        ctk.CTkButton(rb, text="Открыть папку", width=120, command=lambda: open_path(self.out_dir)).pack(side="left")
        ctk.CTkButton(rb, text="Очистить", width=80, fg_color="gray40", command=lambda: self.set_log()).pack(side="left", padx=6)
        self.log = ctk.CTkTextbox(t3, state="disabled"); self.log.pack(fill="both", expand=True, padx=4, pady=4)
        bot = ctk.CTkFrame(self, fg_color="transparent"); bot.pack(fill="x", padx=12, pady=(2, 10))
        self.b_run = ctk.CTkButton(bot, text="Обработать", width=115, command=self.start); self.b_run.pack(side="left")
        self.prog = ctk.CTkProgressBar(bot); self.prog.set(0); self.prog.pack(side="left", fill="x", expand=True, padx=6)
        self.status = ctk.CTkLabel(bot, text="Папка не выбрана"); self.status.pack(side="right")

    def pick_dir(self):
        d = filedialog.askdirectory()
        if not d: return
        try: names = sorted(f for f in os.listdir(d) if f.lower().endswith(EXT))
        except OSError as e: return messagebox.showerror("Ошибка", str(e))
        self.out_dir, self.sel = os.path.join(d, "обработано"), None
        self.files.clear()
        for w in self.flist.winfo_children(): w.destroy()
        for name in names:
            p = os.path.join(d, name)
            lbl = ctk.CTkLabel(self.flist, text=name, anchor="w"); lbl.pack(fill="x", pady=1, padx=4)
            lbl.bind("<Button-1>", lambda _e, path=p: self.pick(path))
            self.files.append((p, lbl))
        self.status.configure(text=f"Найдено фото: {len(self.files)}")
        self.pick(self.files[0][0]) if self.files else (self.upd_prev(), messagebox.showwarning("Ошибка", "В папке нет изображений"))

    def pick(self, path):
        self.sel = path
        for p, row in self.files: row.configure(fg_color=("#DBEAFE", "#1E3A5F") if p == path else "transparent")
        self.upd_prev()

    def sched(self):
        if self.prev_id: self.after_cancel(self.prev_id)
        self.prev_id = self.after(120, self.upd_prev)

    def show_msg(self, msg):
        for il, tl in ((self.p1_img, self.p1_txt), (self.p2_img, self.p2_txt)):
            il.pack_forget(); tl.configure(text=msg); tl.pack(expand=True)
        self.p1_cap.configure(text="")

    def upd_prev(self):
        self.prev_id = None
        if not self.sel: return self.show_msg("Выберите фото для превью")
        try:
            with Image.open(self.sel) as raw: im = ImageOps.exif_transpose(raw).convert("RGBA")
            orig = im.size; im.thumbnail((440, 300), LANCZOS)
            im = edit(im, self.vfilt.get(), int(self.vrot.get()[:-1]))
            if self.vmark.get().strip(): im = add_mark(im, self.vmark.get(), self.vpos.get())
            if self.vfmt.get() == "JPEG": im = Image.alpha_composite(Image.new("RGBA", im.size, "white"), im).convert("RGB")
        except Exception as e: return self.show_msg(f"Ошибка ({type(e).__name__})")
        for k, il, tl, (mw, mh) in (("p1", self.p1_img, self.p1_txt, (320, 210)), ("p2", self.p2_img, self.p2_txt, (440, 300))):
            s = min(mw / max(1, im.width), mh / max(1, im.height), 1.0)
            ci = ctk.CTkImage(light_image=im, dark_image=im, size=(max(1, round(im.width * s)), max(1, round(im.height * s))))
            self.refs[k] = ci; tl.pack_forget(); il.configure(image=ci, text=""); il.pack(expand=True, padx=6, pady=6)
        self.p1_cap.configure(text=f"{os.path.basename(self.sel)} · {orig[0]}×{orig[1]}")

    def set_log(self, line=None):
        self.log.configure(state="normal")
        if line is None: self.log.delete("1.0", "end")
        else: self.log.insert("end", line + "\n"); self.log.see("end")
        self.log.configure(state="disabled")

    def start(self):
        if not self.files: return messagebox.showwarning("Ошибка", "Сначала выберите папку с фото")
        w = self.vw.get().strip()
        if w and not (w.isascii() and w.isdigit() and 0 < int(w) <= 10000): return messagebox.showwarning("Ошибка", "Ширина: целое число от 1 до 10000 или пусто")
        prefix = self.vpref.get().strip()
        if any(c in prefix for c in '\\/:*?"<>|'): return messagebox.showwarning("Ошибка", "Префикс содержит недопустимые символы")
        try: os.makedirs(self.out_dir, exist_ok=True)
        except OSError: return messagebox.showerror("Ошибка", "Не удалось создать папку для копий")
        width, fmt, mark = int(w) if w else None, self.vfmt.get(), self.vmark.get().strip()
        opts = (self.vpos.get(), self.vfilt.get(), int(self.vrot.get()[:-1]), round(self.sl_q.get()))
        used, ok, total = set(), 0, len(self.files)
        self.set_log(); self.prog.set(0); self.b_run.configure(state="disabled")
        for i, (src, _lbl) in enumerate(self.files, 1):
            stem, ext = prefix + os.path.splitext(os.path.basename(src))[0], FORMATS[fmt]
            name, n = stem + ext, 1
            while name.lower() in used: name, n = f"{stem}_{n}{ext}", n + 1
            used.add(name.lower())
            try:
                old, new, ob, nb = process(src, os.path.join(self.out_dir, name), width, fmt, mark, *opts)
                line, ok = f"OK  {os.path.basename(src)} -> {name} | {old[0]}x{old[1]} -> {new[0]}x{new[1]} | {ob//1024}->{nb//1024} КБ", ok + 1
            except Exception as e: line = f"ОШИБКА  {os.path.basename(src)} ({type(e).__name__})"
            self.set_log(line); self.prog.set(i / total); self.update_idletasks()
        self.b_run.configure(state="normal")
        self.status.configure(text=f"Обработано: {ok} из {total}"); self.tabs.set("Результаты")

if __name__ == "__main__":
    ctk.set_appearance_mode("light"); ctk.set_default_color_theme("blue"); App().mainloop()
