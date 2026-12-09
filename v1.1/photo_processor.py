import os
from tkinter import filedialog, messagebox

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFont, ImageOps

EXT = (".jpg", ".jpeg", ".png", ".bmp", ".webp")
FORMATS = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}
folder, files = "", []


def get_font(size):
    for name in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def process(src, dst, width, fmt, mark):
    img = ImageOps.exif_transpose(Image.open(src)).convert("RGBA")
    if width:
        img = img.resize((width, max(1, round(img.height * width / img.width))))
    if mark:
        draw = ImageDraw.Draw(img)
        size = max(12, img.width // 20)
        font = get_font(size)
        box = draw.textbbox((0, 0), mark, font=font)
        while box[2] > img.width - 20 and size > 8:
            size -= 2
            font = get_font(size)
            box = draw.textbbox((0, 0), mark, font=font)
        x = max(5, img.width - box[2] - 10)
        y = max(5, img.height - box[3] - 10)
        draw.text((x + 2, y + 2), mark, font=font, fill="black")
        draw.text((x, y), mark, font=font, fill="white")
    if fmt == "JPEG":
        img = Image.alpha_composite(Image.new("RGBA", img.size, "white"), img).convert("RGB")
    img.save(dst, fmt, quality=90)


def log(line=None):
    listbox.configure(state="normal")
    if line is None:
        listbox.delete("1.0", "end")
    else:
        listbox.insert("end", line + "\n")
        listbox.see("end")
    listbox.configure(state="disabled")


def choose():
    global folder, files
    d = filedialog.askdirectory()
    if not d:
        return
    folder = d
    files = [f for f in sorted(os.listdir(d)) if f.lower().endswith(EXT)]
    log()
    for f in files:
        log(f)
    info.configure(text=f"Найдено фото: {len(files)}")
    if not files:
        messagebox.showwarning("Ошибка", "В папке нет изображений")


def run():
    if not files:
        messagebox.showwarning("Ошибка", "Сначала выберите папку с фото")
        return
    w = width.get().strip()
    if w and not (w.isascii() and w.isdigit() and 0 < int(w) <= 10000):
        messagebox.showwarning("Ошибка", "Ширина: целое число от 1 до 10000 или пусто")
        return
    out = os.path.join(folder, "обработано")
    try:
        os.makedirs(out, exist_ok=True)
    except OSError:
        messagebox.showerror("Ошибка", "Не удалось создать папку для копий")
        return

    log()
    run_btn.configure(state="disabled")
    progress.set(0)
    ok, used = 0, set()
    ext = FORMATS[fmt.get()]
    for i, f in enumerate(files, 1):
        stem = os.path.splitext(f)[0]
        name, n = stem + ext, 1
        while name.lower() in used:
            name = f"{stem}_{n}{ext}"
            n += 1
        used.add(name.lower())
        try:
            process(os.path.join(folder, f), os.path.join(out, name),
                    int(w) if w else None, fmt.get(), mark.get().strip())
            log(f"OK  {f}  ->  {name}")
            ok += 1
        except Exception as e:
            log(f"ОШИБКА  {f}  ({type(e).__name__})")
        progress.set(i / len(files))
        app.update_idletasks()
    run_btn.configure(state="normal")
    info.configure(text=f"Обработано: {ok} из {len(files)}. Копии в папке «обработано»")


ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

app = ctk.CTk()
app.title("Пакетный обработчик фото")
app.resizable(False, False)

ctk.CTkButton(app, text="Выбрать папку", command=choose).grid(
    row=0, column=0, padx=10, pady=10, sticky="w")
info = ctk.CTkLabel(app, text="Папка не выбрана")
info.grid(row=0, column=1, columnspan=3, sticky="w")

ctk.CTkLabel(app, text="Ширина, px:").grid(row=1, column=0, padx=(10, 5), sticky="e")
width = ctk.CTkEntry(app, width=80, placeholder_text="авто")
width.grid(row=1, column=1, sticky="w")

ctk.CTkLabel(app, text="Формат:").grid(row=1, column=2, sticky="e")
fmt = ctk.CTkOptionMenu(app, values=list(FORMATS), width=100)
fmt.set("JPEG")
fmt.grid(row=1, column=3, padx=10)

ctk.CTkLabel(app, text="Водяной знак:").grid(row=2, column=0, padx=(10, 5), pady=6, sticky="e")
mark = ctk.CTkEntry(app, width=300)
mark.grid(row=2, column=1, columnspan=3, sticky="w")

run_btn = ctk.CTkButton(app, text="Обработать", command=run)
run_btn.grid(row=3, column=0, padx=10, pady=6, sticky="w")
progress = ctk.CTkProgressBar(app, width=380)
progress.set(0)
progress.grid(row=3, column=1, columnspan=3, padx=10, sticky="w")

listbox = ctk.CTkTextbox(app, width=540, height=260, state="disabled")
listbox.grid(row=4, column=0, columnspan=4, padx=10, pady=(0, 10))

app.mainloop()
