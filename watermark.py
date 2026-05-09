"""
watermark.py — Aplica una marca de agua (logo PNG) a un lote de imágenes.

Modo GUI (default):
    python watermark.py

Modo CLI:
    python watermark.py --cli --input fotos/ --output salida/ --logo logo.png
    python watermark.py --cli --input fotos/ --output salida/ --logo logo.png --opacity 60 --size 20
"""

import argparse
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from time import perf_counter

from PIL import Image, ImageOps, ImageTk
from tqdm import tqdm

SUPPORTED_FORMATS = {".png", ".jpg", ".jpeg", ".webp"}
MAX_WORKERS = 4

POSITIONS = {
    "Inferior derecha":   "bottom_right",
    "Inferior izquierda": "bottom_left",
    "Superior derecha":   "top_right",
    "Superior izquierda": "top_left",
    "Centro":             "center",
    "Personalizado":      "custom",
}

# ---------------------------------------------------------------------------
# Lógica de procesamiento
# ---------------------------------------------------------------------------

def load_logo(logo_path: Path, opacity: float) -> Image.Image:
    logo = Image.open(logo_path).convert("RGBA")
    r, g, b, a = logo.split()
    a = a.point(lambda x: int(x * opacity / 100))
    return Image.merge("RGBA", (r, g, b, a))


def resize_logo(logo: Image.Image, base_width: int, size_pct: float) -> Image.Image:
    target_width = max(1, int(base_width * size_pct / 100))
    ratio = target_width / logo.width
    target_height = max(1, int(logo.height * ratio))
    return logo.resize((target_width, target_height), Image.LANCZOS)


def compute_logo_xy(
    position: str,
    bw: int, bh: int,
    lw: int, lh: int,
    margin: int,
    custom_x: float = 0,
    custom_y: float = 0,
    custom_unit: str = "pct",   # "pct" | "px"
) -> tuple[int, int]:
    if position == "bottom_right":
        return bw - lw - margin, bh - lh - margin
    elif position == "bottom_left":
        return margin, bh - lh - margin
    elif position == "top_right":
        return bw - lw - margin, margin
    elif position == "top_left":
        return margin, margin
    elif position == "center":
        return (bw - lw) // 2, (bh - lh) // 2
    else:  # custom
        if custom_unit == "pct":
            x = int(bw * custom_x / 100)
            y = int(bh * custom_y / 100)
        else:
            x = int(custom_x)
            y = int(custom_y)
        return x, y


def apply_watermark(
    image: Image.Image,
    logo: Image.Image,
    margin: int,
    position: str,
    custom_x: float = 0,
    custom_y: float = 0,
    custom_unit: str = "pct",
) -> Image.Image:
    base = image.convert("RGBA")
    bw, bh = base.size
    lw, lh = logo.size
    x, y = compute_logo_xy(position, bw, bh, lw, lh, margin, custom_x, custom_y, custom_unit)
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    overlay.paste(logo, (x, y), mask=logo)
    return Image.alpha_composite(base, overlay)


def save_image(composite: Image.Image, dest_path: Path, source_ext: str, exif_bytes: bytes | None) -> None:
    ext = source_ext.lower()
    if ext == ".png":
        composite.save(dest_path, format="PNG", optimize=False)
    elif ext in {".jpg", ".jpeg"}:
        rgb = composite.convert("RGB")
        kw: dict = {"format": "JPEG", "quality": 95, "subsampling": 0}
        if exif_bytes:
            kw["exif"] = exif_bytes
        rgb.save(dest_path, **kw)
    elif ext == ".webp":
        composite.save(dest_path, format="WEBP", quality=95, method=6)
    else:
        composite.save(dest_path)


def collect_images(input_dir: Path) -> list[Path]:
    return sorted(
        p for p in input_dir.iterdir()
        if p.is_file() and p.suffix.lower() in SUPPORTED_FORMATS
    )


def images_have_mixed_sizes(images: list[Path]) -> bool:
    sizes = set()
    for p in images:
        try:
            with Image.open(p) as img:
                sizes.add(img.size)
            if len(sizes) > 1:
                return True
        except Exception:
            pass
    return False


def process_single(
    img_path: Path,
    dest_path: Path,
    logo_master: Image.Image,
    size_pct: float,
    margin: int,
    position: str,
    custom_x: float,
    custom_y: float,
    custom_unit: str,
) -> str | None:
    try:
        with Image.open(img_path) as img:
            exif_bytes: bytes | None = img.info.get("exif")
            img = ImageOps.exif_transpose(img)
            logo_scaled = resize_logo(logo_master.copy(), img.width, size_pct)
            composite = apply_watermark(img, logo_scaled, margin, position,
                                        custom_x, custom_y, custom_unit)
            save_image(composite, dest_path, img_path.suffix, exif_bytes)
        return None
    except Exception as exc:
        return str(exc)


def process_batch(
    input_dir: Path,
    output_dir: Path,
    logo_path: Path,
    opacity: float,
    size_pct: float,
    margin: int,
    position: str = "bottom_right",
    workers: int = MAX_WORKERS,
    custom_x: float = 0,
    custom_y: float = 0,
    custom_unit: str = "pct",
    progress_cb=None,
    log_cb=None,
    cancel_flag=None,
) -> tuple[int, int]:

    def log(msg: str):
        if log_cb:
            log_cb(msg)
        else:
            print(msg)

    output_dir.mkdir(parents=True, exist_ok=True)
    images = collect_images(input_dir)

    if not images:
        log(f"No se encontraron imágenes en '{input_dir}'.")
        return 0, 0

    total = len(images)
    log(f"Imágenes encontradas: {total}")

    logo_master = load_logo(logo_path, opacity)
    errors: list[tuple[str, str]] = []
    done = 0
    t0 = perf_counter()

    submit_kw = dict(size_pct=size_pct, margin=margin, position=position,
                     custom_x=custom_x, custom_y=custom_y, custom_unit=custom_unit)

    if log_cb:
        futures = {}
        with ThreadPoolExecutor(max_workers=workers) as pool:
            for img_path in images:
                if cancel_flag and cancel_flag.is_set():
                    break
                dest = output_dir / img_path.name
                fut = pool.submit(process_single, img_path, dest, logo_master, **submit_kw)
                futures[fut] = img_path.name

            for fut in as_completed(futures):
                if cancel_flag and cancel_flag.is_set():
                    break
                name = futures[fut]
                err = fut.result()
                if err:
                    errors.append((name, err))
                    log(f"  ERROR {name}: {err}")
                done += 1
                elapsed = perf_counter() - t0
                ips = done / elapsed if elapsed > 0 else 0
                if progress_cb:
                    progress_cb(done, total, ips)
    else:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {
                pool.submit(process_single, img_path, output_dir / img_path.name,
                            logo_master, **submit_kw): img_path.name
                for img_path in images
            }
            with tqdm(total=total, unit="img", desc="Procesando", ncols=90) as pbar:
                for fut in as_completed(futures):
                    name = futures[fut]
                    err = fut.result()
                    if err:
                        errors.append((name, err))
                    done += 1
                    elapsed = perf_counter() - t0
                    ips = done / elapsed if elapsed > 0 else 0
                    pbar.set_postfix({"img/s": f"{ips:.1f}"})
                    pbar.update(1)

    ok = total - len(errors)
    elapsed_total = perf_counter() - t0
    log(f"Completado: {ok}/{total} imágenes en {elapsed_total:.1f}s "
        f"({ok/elapsed_total:.1f} img/s)")
    if errors:
        log(f"{len(errors)} error(es):")
        for name, msg in errors:
            log(f"  ✗ {name}: {msg}")

    return ok, total


# ---------------------------------------------------------------------------
# Interfaz gráfica
# ---------------------------------------------------------------------------

def run_gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    BG         = "#1e1e2e"
    PANEL      = "#2a2a3e"
    PANEL2     = "#313244"
    ACCENT     = "#7c6af7"
    ACCENT_H   = "#9d8fff"
    TEXT       = "#cdd6f4"
    SUBTEXT    = "#a6adc8"
    SUCCESS    = "#a6e3a1"
    ERROR_C    = "#f38ba8"
    CANVAS_BG  = "#181825"
    FONT       = ("Segoe UI", 10)
    FONT_BOLD  = ("Segoe UI", 10, "bold")
    FONT_SM    = ("Segoe UI", 9)

    LEFT_W = 430

    root = tk.Tk()
    root.title("Batch Watermark")
    root.configure(bg=BG)
    root.resizable(True, True)
    root.state("zoomed")

    # ── Variables ─────────────────────────────────────────────────────────
    var_input       = tk.StringVar()
    var_output      = tk.StringVar()
    var_logo        = tk.StringVar()
    var_opacity     = tk.IntVar(value=50)
    var_size        = tk.IntVar(value=15)
    var_margin      = tk.IntVar(value=20)
    var_position    = tk.StringVar(value="Inferior derecha")
    var_custom_unit = tk.StringVar(value="pct")
    var_custom_x    = tk.DoubleVar(value=50.0)
    var_custom_y    = tk.DoubleVar(value=50.0)

    preview_state = {
        "logo_raw":  None,
        "photo_ref": None,
        "bg_raw":    None,
        "after_id":  None,
    }
    cancel_flag = threading.Event()

    # ── Helpers de estilo ─────────────────────────────────────────────────
    def lbl(parent, text, bold=False, color=TEXT, size=None, **kw):
        f = (FONT_BOLD[0], size or FONT_BOLD[1], "bold") if bold else \
            (FONT[0], size or FONT[1])
        return tk.Label(parent, text=text, bg=parent["bg"], fg=color, font=f, **kw)

    def entry_w(parent, textvariable, width=28):
        return tk.Entry(parent, textvariable=textvariable, width=width,
                        bg=PANEL2, fg=TEXT, insertbackground=TEXT,
                        relief="flat", font=FONT, bd=4)

    def make_btn(parent, text, command, accent=False, width=10, small=False):
        bg = ACCENT if accent else "#45475a"
        ab = ACCENT_H if accent else "#585b70"
        b  = tk.Button(parent, text=text, command=command,
                       bg=bg, fg="white", activebackground=ab, activeforeground="white",
                       relief="flat", font=FONT_SM if small else FONT_BOLD,
                       width=width, cursor="hand2", bd=0,
                       padx=6, pady=4 if small else 5)
        b.bind("<Enter>", lambda e: b.config(bg=ab))
        b.bind("<Leave>", lambda e: b.config(bg=bg))
        return b

    def divider(parent):
        tk.Frame(parent, bg="#45475a", height=1).pack(fill="x", padx=14, pady=6)

    # ── Estilos ttk ───────────────────────────────────────────────────────
    style = ttk.Style()
    style.theme_use("default")
    style.configure("TScale", background=BG, troughcolor="#45475a", sliderlength=14)
    style.configure("Accent.Horizontal.TProgressbar",
                    troughcolor=PANEL2, background=ACCENT, thickness=12)

    # ═══════════════════════════════════════════════════════════════════════
    # LAYOUT: columna izquierda | columna derecha
    # ═══════════════════════════════════════════════════════════════════════
    root.columnconfigure(0, minsize=LEFT_W, weight=0)
    root.columnconfigure(1, weight=1)
    root.rowconfigure(0, weight=1)

    left  = tk.Frame(root, bg=BG, width=LEFT_W)
    right = tk.Frame(root, bg=CANVAS_BG)
    left.grid( row=0, column=0, sticky="nsew")
    right.grid(row=0, column=1, sticky="nsew")
    left.grid_propagate(False)
    right.columnconfigure(0, weight=1)
    right.rowconfigure(0, weight=1)

    # ═══════════════════════════════════════════════════════════════════════
    # PANEL IZQUIERDO
    # ═══════════════════════════════════════════════════════════════════════

    lbl(left, "Batch Watermark", bold=True, color=ACCENT, size=15).pack(pady=(16, 2))
    lbl(left, "Marca de agua para lotes de imágenes", color=SUBTEXT, size=9).pack(pady=(0, 8))
    divider(left)

    # ── Archivos ──────────────────────────────────────────────────────────
    lbl(left, "ARCHIVOS", bold=True, color=SUBTEXT, size=8).pack(anchor="w", padx=16)

    def file_row(parent, label_text, var, pick_fn):
        row = tk.Frame(parent, bg=BG)
        row.pack(fill="x", padx=12, pady=3)
        lbl(row, label_text, bold=True, size=9).pack(anchor="w")
        inner = tk.Frame(row, bg=BG)
        inner.pack(fill="x")
        entry_w(inner, var, width=27).pack(side="left", fill="x", expand=True)
        make_btn(inner, "…", pick_fn, width=3, small=True).pack(side="left", padx=(4, 0))

    def pick_input():
        d = filedialog.askdirectory(title="Carpeta de imágenes originales")
        if not d:
            return
        var_input.set(d)
        if not var_output.get():
            var_output.set(str(Path(d).parent / (Path(d).name + "_watermarked")))
        count = len(collect_images(Path(d)))
        found_lbl.config(
            text=f"  {count} imágenes encontradas" if count else "  Sin imágenes soportadas",
            fg=SUCCESS if count else ERROR_C,
        )

    def pick_output():
        d = filedialog.askdirectory(title="Carpeta de salida")
        if d:
            var_output.set(d)

    def pick_logo():
        f = filedialog.askopenfilename(
            title="Seleccionar logo PNG",
            filetypes=[("PNG transparente", "*.png"), ("Todos", "*.*")],
        )
        if not f:
            return
        var_logo.set(f)
        try:
            preview_state["logo_raw"] = Image.open(f).convert("RGBA")
        except Exception:
            preview_state["logo_raw"] = None
        refresh_preview()

    file_row(left, "Carpeta entrada", var_input,  pick_input)
    file_row(left, "Carpeta salida",  var_output, pick_output)
    file_row(left, "Logo PNG",        var_logo,   pick_logo)

    found_lbl = lbl(left, "", color=SUBTEXT, size=9)
    found_lbl.pack(anchor="w", padx=16, pady=(0, 2))

    divider(left)

    # ── Ajustes ───────────────────────────────────────────────────────────
    lbl(left, "AJUSTES", bold=True, color=SUBTEXT, size=8).pack(anchor="w", padx=16)

    sliders_frame = tk.Frame(left, bg=BG)
    sliders_frame.pack(fill="x", padx=10, pady=2)
    sliders_frame.columnconfigure(1, weight=1)

    def make_slider_row(parent, row, text, var, from_, to, unit):
        lbl(parent, text, bold=True, size=9).grid(
            row=row, column=0, sticky="w", padx=(4, 6), pady=3)

        # Campo numérico sincronizado
        num_var = tk.StringVar(value=str(var.get()))
        num_entry = tk.Entry(parent, textvariable=num_var, width=5,
                             bg=PANEL2, fg=ACCENT, insertbackground=ACCENT,
                             relief="flat", font=FONT_SM, bd=3, justify="center")
        num_entry.grid(row=row, column=2, padx=(6, 2), pady=3)
        lbl(parent, unit, color=SUBTEXT, size=9).grid(row=row, column=3, sticky="w", padx=(0, 4))

        updating = [False]

        def slider_moved(v):
            if not updating[0]:
                updating[0] = True
                val = int(float(v))
                num_var.set(str(val))
                updating[0] = False

        def slider_released(_):
            refresh_preview()

        def entry_changed(*_):
            if updating[0]:
                return
            try:
                val = int(float(num_var.get()))
                val = max(from_, min(to, val))
                updating[0] = True
                var.set(val)
                num_var.set(str(val))
                updating[0] = False
                refresh_preview()
            except ValueError:
                pass

        s = ttk.Scale(parent, from_=from_, to=to, orient="horizontal",
                      variable=var, length=180, command=slider_moved)
        s.grid(row=row, column=1, sticky="ew", pady=3)
        s.bind("<ButtonRelease-1>", slider_released)
        num_var.trace_add("write", entry_changed)

    make_slider_row(sliders_frame, 0, "Opacidad", var_opacity, 1,  100, "%")
    make_slider_row(sliders_frame, 1, "Tamaño",   var_size,    1,  50,  "%")
    make_slider_row(sliders_frame, 2, "Margen",   var_margin,  0,  100, "px")

    # ── Posición ──────────────────────────────────────────────────────────
    pos_frame = tk.Frame(left, bg=BG)
    pos_frame.pack(fill="x", padx=12, pady=(4, 2))

    lbl(pos_frame, "Posición", bold=True, size=9).grid(row=0, column=0, sticky="w", pady=3)
    pos_menu = ttk.Combobox(pos_frame, textvariable=var_position,
                            values=list(POSITIONS.keys()),
                            state="readonly", width=20, font=FONT_SM)
    pos_menu.grid(row=0, column=1, padx=(8, 0), pady=3, sticky="w")

    # Proxy: permite llamar refresh_preview antes de que esté definida
    _refresh_fn: list = []
    def _refresh(*_):
        if _refresh_fn:
            _refresh_fn[0]()

    # Panel personalizado (oculto por defecto)
    custom_frame = tk.Frame(left, bg=PANEL, padx=10, pady=8)

    # Unidad
    unit_row = tk.Frame(custom_frame, bg=PANEL)
    unit_row.pack(fill="x", pady=(0, 8))
    lbl(unit_row, "Unidad:", bold=True, size=9).pack(side="left", padx=(0, 8))
    tk.Radiobutton(unit_row, text="Porcentaje (%)", variable=var_custom_unit,
                   value="pct", bg=PANEL, fg=TEXT, selectcolor=PANEL2,
                   activebackground=PANEL, font=FONT_SM,
                   command=lambda: on_unit_changed()).pack(side="left", padx=(0, 10))
    tk.Radiobutton(unit_row, text="Píxeles (px)", variable=var_custom_unit,
                   value="px", bg=PANEL, fg=TEXT, selectcolor=PANEL2,
                   activebackground=PANEL, font=FONT_SM,
                   command=lambda: on_unit_changed()).pack(side="left")

    # Campos X / Y con spinbox + label de unidad
    xy_frame = tk.Frame(custom_frame, bg=PANEL)
    xy_frame.pack(fill="x", pady=(0, 6))

    lbl(xy_frame, "X:", bold=True, size=9).grid(row=0, column=0, sticky="w", padx=(0, 4), pady=4)
    x_spin = tk.Spinbox(xy_frame, from_=0, to=100, increment=1,
                        textvariable=var_custom_x, width=7,
                        bg=PANEL2, fg=ACCENT, buttonbackground="#45475a",
                        insertbackground=ACCENT, relief="flat", font=FONT_SM,
                        command=_refresh)
    x_spin.grid(row=0, column=1, padx=(0, 4), pady=4)
    x_unit_lbl = lbl(xy_frame, "%", color=SUBTEXT, size=9)
    x_unit_lbl.grid(row=0, column=2, padx=(0, 20), sticky="w")

    lbl(xy_frame, "Y:", bold=True, size=9).grid(row=0, column=3, sticky="w", padx=(0, 4), pady=4)
    y_spin = tk.Spinbox(xy_frame, from_=0, to=100, increment=1,
                        textvariable=var_custom_y, width=7,
                        bg=PANEL2, fg=ACCENT, buttonbackground="#45475a",
                        insertbackground=ACCENT, relief="flat", font=FONT_SM,
                        command=_refresh)
    y_spin.grid(row=0, column=4, padx=(0, 4), pady=4)
    y_unit_lbl = lbl(xy_frame, "%", color=SUBTEXT, size=9)
    y_unit_lbl.grid(row=0, column=5, sticky="w")

    # Hint contextual
    hint_pct = lbl(custom_frame, "0% = borde izquierdo/superior  ·  100% = derecho/inferior",
                   color=SUBTEXT, size=8)
    hint_px  = lbl(custom_frame, "Distancia en píxeles desde la esquina superior izquierda",
                   color=SUBTEXT, size=8)

    def on_unit_changed():
        u = var_custom_unit.get()
        if u == "pct":
            x_spin.config(to=100, increment=1)
            y_spin.config(to=100, increment=1)
            x_unit_lbl.config(text="%")
            y_unit_lbl.config(text="%")
            hint_px.pack_forget()
            hint_pct.pack(anchor="w", pady=(0, 2))
        else:
            x_spin.config(to=9999, increment=10)
            y_spin.config(to=9999, increment=10)
            x_unit_lbl.config(text="px")
            y_unit_lbl.config(text="px")
            hint_pct.pack_forget()
            hint_px.pack(anchor="w", pady=(0, 2))
        _refresh()

    on_unit_changed()  # estado inicial

    # Sincroniza preview al escribir en los spinboxes
    var_custom_x.trace_add("write", _refresh)
    var_custom_y.trace_add("write", _refresh)

    def on_position_changed(_=None):
        if var_position.get() == "Personalizado":
            custom_frame.pack(fill="x", padx=12, pady=(2, 4))
        else:
            custom_frame.pack_forget()
        refresh_preview()

    pos_menu.bind("<<ComboboxSelected>>", on_position_changed)

    divider(left)

    # ── Progreso ──────────────────────────────────────────────────────────
    lbl(left, "PROGRESO", bold=True, color=SUBTEXT, size=8).pack(anchor="w", padx=16)

    prog_frame = tk.Frame(left, bg=BG)
    prog_frame.pack(fill="x", padx=12, pady=4)
    prog_frame.columnconfigure(0, weight=1)

    progress_var = tk.DoubleVar(value=0)
    ttk.Progressbar(prog_frame, variable=progress_var, maximum=100,
                    style="Accent.Horizontal.TProgressbar",
                    ).grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 4))

    count_lbl  = lbl(prog_frame, "0 / 0", color=SUBTEXT, size=9)
    speed_lbl  = lbl(prog_frame, "",      color=SUBTEXT, size=9)
    status_lbl = lbl(prog_frame, "",      color=SUBTEXT, size=9)
    count_lbl.grid( row=1, column=0, sticky="w")
    speed_lbl.grid( row=1, column=1)
    status_lbl.grid(row=1, column=2, sticky="e")

    log_outer = tk.Frame(left, bg=BG)
    log_outer.pack(fill="x", padx=12, pady=(4, 6))
    log_outer.columnconfigure(0, weight=1)

    log_text = tk.Text(log_outer, height=4, bg=CANVAS_BG, fg=TEXT,
                       font=("Consolas", 8), relief="flat", state="disabled", bd=0)
    log_sb   = tk.Scrollbar(log_outer, command=log_text.yview, bg=PANEL)
    log_text["yscrollcommand"] = log_sb.set
    log_text.grid(row=0, column=0, sticky="ew")
    log_sb.grid( row=0, column=1, sticky="ns")

    def log_append(msg: str):
        log_text.config(state="normal")
        log_text.insert("end", msg.strip() + "\n")
        log_text.see("end")
        log_text.config(state="disabled")

    # ── Botones acción ────────────────────────────────────────────────────
    btn_frame = tk.Frame(left, bg=BG)
    btn_frame.pack(pady=(0, 14))

    run_btn    = make_btn(btn_frame, "Iniciar",  None, accent=True,  width=14)
    cancel_btn = make_btn(btn_frame, "Cancelar", None, accent=False, width=10)
    run_btn.pack(side="left", padx=6)
    cancel_btn.pack(side="left", padx=6)
    cancel_btn.config(state="disabled")

    # ═══════════════════════════════════════════════════════════════════════
    # PANEL DERECHO — preview en vivo
    # ═══════════════════════════════════════════════════════════════════════

    canvas = tk.Canvas(right, bg=CANVAS_BG, highlightthickness=0)
    canvas.grid(row=0, column=0, sticky="nsew")

    # Elementos del canvas (orden importa: bg → foto → logo → textos → botón)
    image_id = canvas.create_image(0, 0, anchor="nw")
    logo_id  = canvas.create_image(0, 0, anchor="nw")

    # Hint principal: instrucción visible siempre que no hay foto
    hint_bg_id   = canvas.create_rectangle(0, 0, 0, 0, fill=PANEL, outline="", state="hidden")
    hint_icon_id = canvas.create_text(0, 0, text="📂", font=("Segoe UI", 28),
                                      fill=SUBTEXT, anchor="center", state="hidden")
    hint_text_id = canvas.create_text(0, 0,
                                      text="Clic aquí para seleccionar\nuna foto de prueba",
                                      font=("Segoe UI", 13), fill=TEXT,
                                      justify="center", anchor="center", state="hidden")
    hint_sub_id  = canvas.create_text(0, 0,
                                      text="(opcional — solo para previsualizar el resultado)",
                                      font=("Segoe UI", 9), fill=SUBTEXT,
                                      justify="center", anchor="center", state="hidden")

    # Botón quitar foto
    remove_btn    = make_btn(canvas, "× Quitar foto", lambda: clear_preview_photo(),
                             accent=False, width=12, small=True)
    remove_win_id = canvas.create_window(0, 0, anchor="ne", window=remove_btn, state="hidden")

    def show_hint(cw, ch):
        cx, cy = cw // 2, ch // 2
        bw, bh = max(420, cw // 2), 130
        canvas.coords(hint_bg_id,   cx - bw//2, cy - bh//2, cx + bw//2, cy + bh//2)
        canvas.coords(hint_icon_id, cx, cy - 38)
        canvas.coords(hint_text_id, cx, cy + 4)
        canvas.coords(hint_sub_id,  cx, cy + 52)
        for iid in (hint_bg_id, hint_icon_id, hint_text_id, hint_sub_id):
            canvas.itemconfig(iid, state="normal")

    def hide_hint():
        for iid in (hint_bg_id, hint_icon_id, hint_text_id, hint_sub_id):
            canvas.itemconfig(iid, state="hidden")

    def pick_preview_photo(_=None):
        f = filedialog.askopenfilename(
            title="Foto de prueba para preview",
            filetypes=[("Imágenes", "*.jpg *.jpeg *.png *.webp"), ("Todos", "*.*")],
        )
        if not f:
            return
        try:
            img = Image.open(f).convert("RGBA")
            img = ImageOps.exif_transpose(img)
            preview_state["bg_raw"] = img
            canvas.itemconfig(remove_win_id, state="normal")
            canvas.config(cursor="arrow")
            canvas.unbind("<Button-1>")
        except Exception as exc:
            messagebox.showerror("Error", f"No se pudo abrir la imagen:\n{exc}")
            return
        refresh_preview()

    def clear_preview_photo():
        preview_state["bg_raw"] = None
        canvas.itemconfig(remove_win_id, state="hidden")
        canvas.config(cursor="hand2")
        canvas.bind("<Button-1>", pick_preview_photo)
        refresh_preview()

    canvas.config(cursor="hand2")
    canvas.bind("<Button-1>", pick_preview_photo)

    def render_preview():
        cw = canvas.winfo_width()
        ch = canvas.winfo_height()
        if cw < 10 or ch < 10:
            return

        logo_raw: Image.Image | None = preview_state["logo_raw"]
        bg_raw:   Image.Image | None = preview_state["bg_raw"]

        # ── Fondo ──────────────────────────────────────────────────────────
        canvas_img = Image.new("RGBA", (cw, ch), (24, 24, 40, 255))
        canvas.itemconfig(image_id, image="")

        if bg_raw:
            hide_hint()
            ratio  = min(cw / bg_raw.width, ch / bg_raw.height)
            nw, nh = int(bg_raw.width * ratio), int(bg_raw.height * ratio)
            bg_img = bg_raw.resize((nw, nh), Image.LANCZOS)
            ox = (cw - nw) // 2
            oy = (ch - nh) // 2
            canvas_img.paste(bg_img, (ox, oy))
            eff_x, eff_y, eff_w, eff_h = ox, oy, nw, nh
        else:
            show_hint(cw, ch)
            eff_x, eff_y, eff_w, eff_h = 0, 0, cw, ch

        canvas.coords(image_id, 0, 0)

        # ── Logo ───────────────────────────────────────────────────────────
        if logo_raw:
            opacity  = var_opacity.get()
            size_pct = var_size.get()
            margin   = var_margin.get()
            position = POSITIONS[var_position.get()]

            r, g, b, a = logo_raw.split()
            a_mod = a.point(lambda x: int(x * opacity / 100))
            logo_op = Image.merge("RGBA", (r, g, b, a_mod))
            logo_scaled = resize_logo(logo_op, eff_w, size_pct)
            lw, lh = logo_scaled.size

            try:
                cx_val = float(var_custom_x.get())
                cy_val = float(var_custom_y.get())
            except (tk.TclError, ValueError):
                cx_val, cy_val = 50.0, 50.0

            lx, ly = compute_logo_xy(
                position, eff_w, eff_h, lw, lh, margin,
                cx_val, cy_val, var_custom_unit.get(),
            )
            # Offset al canvas y clamp
            lx = max(0, min(lx + eff_x, cw - lw))
            ly = max(0, min(ly + eff_y, ch - lh))

            overlay = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            overlay.paste(logo_scaled, (lx, ly), mask=logo_scaled)
            canvas_img = Image.alpha_composite(canvas_img, overlay)
            canvas.coords(logo_id, 0, 0)
        else:
            canvas.coords(logo_id, -9999, -9999)

        photo = ImageTk.PhotoImage(canvas_img)
        preview_state["photo_ref"] = photo
        canvas.itemconfig(image_id, image=photo)
        canvas.coords(remove_win_id, cw - 8, 8)

    def refresh_preview():
        if preview_state["after_id"]:
            root.after_cancel(preview_state["after_id"])
        preview_state["after_id"] = root.after(0, render_preview)

    _refresh_fn.append(refresh_preview)   # registra el puntero para _refresh

    canvas.bind("<Configure>", lambda _: refresh_preview())

    # ═══════════════════════════════════════════════════════════════════════
    # LÓGICA DE PROCESAMIENTO
    # ═══════════════════════════════════════════════════════════════════════

    def validate() -> str | None:
        if not var_input.get() or not Path(var_input.get()).is_dir():
            return "Selecciona una carpeta de entrada válida."
        if not var_logo.get() or not Path(var_logo.get()).is_file():
            return "Selecciona un archivo de logo PNG válido."
        if not var_output.get():
            return "Selecciona la carpeta de salida."
        return None

    def check_mixed_sizes_warning() -> bool:
        """Devuelve True si se puede continuar. Muestra advertencia si se usan píxeles fijos."""
        if POSITIONS[var_position.get()] != "custom":
            return True
        if var_custom_unit.get() != "px":
            return True

        # Advertencia siempre que se usen píxeles — no hace falta escanear el lote
        win = tk.Toplevel(root)
        win.title("Advertencia de posición")
        win.configure(bg=BG)
        win.resizable(False, False)
        win.grab_set()

        result = [False]

        tk.Label(win, text="⚠  Posición en píxeles fijos",
                 bg=BG, fg="#f9e2af", font=FONT_BOLD, pady=10).pack(padx=24)
        tk.Label(win,
                 text=(
                     "Estás usando coordenadas en píxeles.\n"
                     "Si tu lote tiene fotos de distintos tamaños, el logo\n"
                     "aparecerá en lugares diferentes en cada foto.\n\n"
                     "Se recomienda usar Porcentaje para resultados consistentes."
                 ),
                 bg=BG, fg=TEXT, font=FONT_SM, justify="center").pack(padx=24)

        btn_row = tk.Frame(win, bg=BG, pady=12)
        btn_row.pack()

        def do_pct():
            var_custom_unit.set("pct")
            on_unit_changed()
            result[0] = False
            win.destroy()

        def do_continue():
            result[0] = True
            win.destroy()

        make_btn(btn_row, "Cambiar a %",   do_pct,      accent=True,  width=14).pack(side="left", padx=6)
        make_btn(btn_row, "Continuar así", do_continue, accent=False, width=13).pack(side="left", padx=6)

        win.update_idletasks()
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        ww, wh = win.winfo_width(), win.winfo_height()
        win.geometry(f"+{(sw-ww)//2}+{(sh-wh)//2}")

        root.wait_window(win)
        return result[0]

    def on_progress(current: int, total: int, ips: float):
        pct = current / total * 100
        root.after(0, lambda: progress_var.set(pct))
        root.after(0, lambda: count_lbl.config(text=f"{current} / {total}"))
        root.after(0, lambda: speed_lbl.config(text=f"{ips:.1f} img/s"))

    def on_done(ok: int, total: int):
        color = SUCCESS if ok == total else ERROR_C
        msg   = f"✓ {ok}/{total} listas" if total else "Sin imágenes."
        root.after(0, lambda: status_lbl.config(text=msg, fg=color))
        root.after(0, lambda: progress_var.set(100 if ok == total else progress_var.get()))
        root.after(0, lambda: run_btn.config(state="normal", text="Iniciar"))
        root.after(0, lambda: cancel_btn.config(state="disabled"))

    def start_processing():
        err = validate()
        if err:
            messagebox.showerror("Error de validación", err)
            return

        if not check_mixed_sizes_warning():
            return

        try:
            cx_val = float(var_custom_x.get())
            cy_val = float(var_custom_y.get())
        except (tk.TclError, ValueError):
            cx_val, cy_val = 50.0, 50.0

        cancel_flag.clear()
        run_btn.config(state="disabled", text="Procesando…")
        cancel_btn.config(state="normal")
        progress_var.set(0)
        count_lbl.config(text="0 / 0")
        speed_lbl.config(text="")
        status_lbl.config(text="", fg=SUBTEXT)
        log_text.config(state="normal")
        log_text.delete("1.0", "end")
        log_text.config(state="disabled")

        def worker():
            ok, total = process_batch(
                input_dir   = Path(var_input.get()),
                output_dir  = Path(var_output.get()),
                logo_path   = Path(var_logo.get()),
                opacity     = var_opacity.get(),
                size_pct    = var_size.get(),
                margin      = var_margin.get(),
                position    = POSITIONS[var_position.get()],
                workers     = MAX_WORKERS,
                custom_x    = cx_val,
                custom_y    = cy_val,
                custom_unit = var_custom_unit.get(),
                progress_cb = on_progress,
                log_cb      = lambda m: root.after(0, lambda msg=m: log_append(msg)),
                cancel_flag = cancel_flag,
            )
            on_done(ok, total)

        threading.Thread(target=worker, daemon=True).start()

    def do_cancel():
        cancel_flag.set()
        cancel_btn.config(state="disabled")
        log_append("Cancelando… espera a que terminen los hilos activos.")

    run_btn.config(command=start_processing)
    cancel_btn.config(command=do_cancel)

    # ── Centrar y lanzar ──────────────────────────────────────────────────
    root.mainloop()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def run_cli():
    parser = argparse.ArgumentParser(
        description="Aplica una marca de agua (logo PNG) a un lote de imágenes.",
    )
    parser.add_argument("--input",       required=True)
    parser.add_argument("--output",      required=True)
    parser.add_argument("--logo",        required=True)
    parser.add_argument("--opacity",     type=float, default=50)
    parser.add_argument("--size",        type=float, default=15)
    parser.add_argument("--margin",      type=int,   default=20)
    parser.add_argument("--position",    default="bottom_right", choices=list(POSITIONS.values()))
    parser.add_argument("--custom-x",    type=float, default=50.0)
    parser.add_argument("--custom-y",    type=float, default=50.0)
    parser.add_argument("--custom-unit", default="pct", choices=["pct", "px"])
    parser.add_argument("--cli",         action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()

    input_dir  = Path(args.input)
    output_dir = Path(args.output)
    logo_path  = Path(args.logo)

    if not input_dir.is_dir():
        sys.exit(f"Error: '{input_dir}' no existe.")
    if not logo_path.is_file():
        sys.exit(f"Error: logo '{logo_path}' no existe.")

    process_batch(input_dir, output_dir, logo_path,
                  args.opacity, args.size, args.margin,
                  args.position, MAX_WORKERS,
                  args.custom_x, args.custom_y, args.custom_unit)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    if "--cli" in sys.argv:
        run_cli()
    else:
        run_gui()
