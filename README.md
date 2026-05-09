# Batch Watermark — v2.0

**Seleccionar idioma / Select language:**
- [🇪🇸 Español](#batch-watermark--v20-1)
- [🇺🇸 English](#batch-watermark--v20-2)

---

---

<a name="batch-watermark--v20-1"></a>
# 🇪🇸 Batch Watermark — v2.0

Herramienta de escritorio para aplicar una marca de agua (logo PNG) a cientos de imágenes de forma automática, rápida y sin perder calidad.

---

## ¿Por qué existe esta herramienta?

Editar manualmente 400 o 700 fotos una por una para agregarles un logo es inviable. Batch Watermark resuelve ese problema: seleccionás tu carpeta, tu logo y tus ajustes, presionás un botón, y el programa procesa todo el lote solo mientras vos hacés otra cosa.

---

## Versiones

| Versión | Descripción |
|---------|-------------|
| **v1.0** | Script básico de línea de comandos. Funcional pero sin interfaz visual. Requería escribir comandos en la terminal. |
| **v2.0** | Interfaz gráfica completa con preview en vivo, posición personalizable, procesamiento paralelo, barra de progreso y ejecutable standalone. |

---

## Características principales

### Procesamiento en lote
- Procesa **400 a 700+ imágenes** en una sola ejecución.
- Busca automáticamente todos los archivos `.png`, `.jpg`, `.jpeg` y `.webp` dentro de la carpeta de entrada.
- Guarda los resultados en una **carpeta de salida separada** — los originales nunca se tocan.
- Usa **4 hilos paralelos** (procesamiento simultáneo) para terminar el trabajo hasta 4 veces más rápido que procesando de a una.

### Calidad de imagen preservada
- **JPG / JPEG** → guardado con `quality=95` y `subsampling=0`. Prácticamente sin pérdida visible. Conserva todos los metadatos EXIF originales (fecha, cámara, GPS, etc.).
- **PNG** → lossless, calidad máxima, transparencia intacta.
- **WebP** → `quality=95`, método de compresión alto.
- La foto original **nunca se recomprime más de una vez**.

### Logo y marca de agua
- El logo debe ser un archivo **PNG con fondo transparente**.
- **Opacidad ajustable** del 1% al 100% — desde casi invisible hasta completamente sólido.
- **Tamaño relativo** al ancho de cada foto (en porcentaje) — el logo se ve proporcional tanto en fotos pequeñas como en fotos 4K.
- **Posición** elegible desde un menú:
  - Inferior derecha
  - Inferior izquierda
  - Superior derecha
  - Superior izquierda
  - Centro
  - **Personalizado** — coordenadas X e Y a mano, en porcentaje o en píxeles

### Posición personalizada
Cuando se selecciona **Personalizado** en el menú de posición, aparecen dos modos:

- **Porcentaje (%)** — recomendado para lotes. `X: 80%, Y: 90%` coloca el logo en el 80% del ancho y 90% del alto de cada foto, sin importar su resolución. Funciona igual en todas las imágenes del lote.
- **Píxeles (px)** — coordenada fija desde la esquina superior izquierda. Útil cuando se edita una sola foto y se conoce exactamente la posición. Al usarlo en un lote de fotos con distintos tamaños, el programa muestra una advertencia.

### Margen
Distancia en píxeles entre el logo y el borde de la foto. Funciona en las posiciones predefinidas (no en personalizado).

### Preview en vivo
- El panel derecho muestra **exactamente cómo quedará el logo** antes de procesar nada.
- Se puede seleccionar una **foto real** del lote para previsualizar sobre ella.
- Sin foto real, muestra el logo sobre un fondo oscuro neutro.
- La preview se actualiza automáticamente al soltar cualquier slider o cambiar posición.

### Robustez
- Si una imagen está **corrupta o dañada**, el programa la omite, registra el error en el log y continúa con el resto del lote.
- Al final muestra un resumen con cuántas se procesaron correctamente y cuáles fallaron.

### Botón Cancelar
Permite **abortar el procesamiento** en cualquier momento. Los hilos activos terminan su imagen actual y luego se detienen limpiamente.

### Barra de progreso y velocidad
- Muestra `imágenes procesadas / total`.
- Muestra la velocidad en tiempo real (`img/s`).

---

## Interfaz

```
┌─────────────────────────────────┬──────────────────────────────────┐
│  ARCHIVOS                       │                                  │
│  Carpeta entrada   [ … ]        │                                  │
│  Carpeta salida    [ … ]        │        PREVIEW EN VIVO           │
│  Logo PNG          [ … ]        │                                  │
│  10 imágenes encontradas        │   (muestra el logo sobre la      │
│                                 │    foto con los ajustes          │
│  AJUSTES                        │    actuales en tiempo real)      │
│  Opacidad  ──────●──  50  %     │                                  │
│  Tamaño    ──●──────  15  %     │                                  │
│  Margen    ──●──────  20  px    │                                  │
│  Posición  [ Inferior derecha ] │                                  │
│                                 │                                  │
│  PROGRESO                       │                                  │
│  [████████████░░░░] 340/500     │                                  │
│  3.2 img/s          ✓ Listas    │                                  │
│  [ log de errores ]             │                                  │
│                                 │                                  │
│  [ Iniciar ]  [ Cancelar ]      │                                  │
└─────────────────────────────────┴──────────────────────────────────┘
```

---

## Tecnologías utilizadas

| Tecnología | Versión | Uso |
|------------|---------|-----|
| **Python** | 3.10+ | Lenguaje base |
| **Pillow** | 12.x | Procesamiento de imágenes (abrir, compositar, guardar) |
| **tkinter** | stdlib | Interfaz gráfica (incluido en Python, sin instalación extra) |
| **tqdm** | 4.67+ | Barra de progreso en modo CLI |
| **concurrent.futures** | stdlib | Procesamiento paralelo con hilos |
| **threading** | stdlib | Hilo de trabajo separado para no bloquear la UI |
| **PyInstaller** | 6.x | Empaquetado en ejecutable `.exe` standalone |

---

## Formatos soportados

| Formato | Entrada | Salida | Notas |
|---------|---------|--------|-------|
| `.jpg` / `.jpeg` | ✓ | ✓ | quality=95, conserva EXIF |
| `.png` | ✓ | ✓ | Lossless, transparencia intacta |
| `.webp` | ✓ | ✓ | quality=95 |

---

## Instalación y uso

### Opción A — Ejecutable (recomendado, sin instalar nada)

1. Descargá el archivo `BatchWatermark.exe` de la carpeta `dist/`.
2. Copialo a tu USB o donde quieras.
3. Doble clic para abrir. No requiere Python ni ninguna instalación.

> **Primera vez en Windows:** puede aparecer una advertencia de SmartScreen.
> Hacé clic en **"Más información"** → **"Ejecutar de todos modos"**.
> Es normal para ejecutables sin firma digital comercial.

---

### Opción B — Desde el código fuente (requiere Python 3.10+)

**1. Instalar dependencias**
```bash
pip install -r requirements.txt
```

**2. Ejecutar la interfaz gráfica**
```bash
python watermark.py
```

**3. (Opcional) Ejecutar en modo línea de comandos**
```bash
python watermark.py --cli \
  --input   "C:/fotos" \
  --output  "C:/fotos_watermarked" \
  --logo    "C:/logo.png" \
  --opacity 50 \
  --size    15 \
  --margin  20 \
  --position bottom_right
```

| Argumento | Descripción | Default |
|-----------|-------------|---------|
| `--input` | Carpeta con las imágenes originales | — |
| `--output` | Carpeta de salida | — |
| `--logo` | Ruta al logo PNG transparente | — |
| `--opacity` | Opacidad del logo en % (1–100) | 50 |
| `--size` | Tamaño del logo como % del ancho de la foto | 15 |
| `--margin` | Margen en píxeles desde el borde | 20 |
| `--position` | `bottom_right`, `bottom_left`, `top_right`, `top_left`, `center` | `bottom_right` |

---

### Opción C — Recompilar el ejecutable

Si modificás el código y querés generar un nuevo `.exe`:

```bash
pip install pyinstaller
python -m PyInstaller watermark.spec --clean
```

El nuevo ejecutable quedará en `dist/BatchWatermark.exe`.

---

## Flujo de trabajo recomendado

1. Abrí `BatchWatermark.exe`.
2. Seleccioná la **carpeta con tus fotos** → el programa muestra cuántas encontró.
3. Seleccioná la **carpeta de salida** (se crea automáticamente si no existe).
4. Seleccioná tu **logo PNG** con fondo transparente.
5. En el panel derecho, hacé clic en **"Clic aquí para seleccionar una foto de prueba"** y elegí una foto representativa del lote.
6. Ajustá **opacidad**, **tamaño** y **margen** con los sliders observando el resultado en vivo.
7. Elegí la **posición** del logo.
8. Cuando estés conforme con la preview, presioná **Iniciar**.
9. Seguí el progreso en la barra. Podés cancelar en cualquier momento.
10. Al terminar, revisá el log por si alguna imagen tuvo errores.

---

## Preguntas frecuentes

**¿Las fotos originales se modifican?**
No. El programa siempre escribe en la carpeta de salida. Las originales quedan intactas.

**¿Se pierde calidad al procesar?**
No de forma visible. JPG se guarda a quality=95 (el máximo práctico), PNG es lossless, WebP a quality=95.

**¿Funciona con fotos de distintos tamaños en el mismo lote?**
Sí. El tamaño del logo se calcula como porcentaje del ancho de cada foto individualmente, por lo que se ve proporcional en todas.

**¿Por qué Windows me advierte al abrir el .exe?**
Porque el ejecutable no tiene firma digital comercial (que cuesta dinero). Es completamente seguro — podés revisar el código fuente en `watermark.py`.

**¿Cuánto tarda en procesar 500 fotos?**
Depende del tamaño de las fotos y del disco. En un equipo moderno con SSD, entre 2 y 5 minutos para 500 fotos JPG estándar.

---

## Estructura del proyecto

```
MarcaAgua/
├── watermark.py             # Código fuente completo
├── watermark.spec           # Configuración de PyInstaller
├── requirements.txt         # Dependencias Python
├── README.md                # Este archivo
├── dist/
│   └── BatchWatermark.exe   # Ejecutable listo para usar
└── build/                   # Archivos temporales de compilación (ignorar)
```

---

## Créditos

Desarrollado con Python + Pillow + tkinter.
Empaquetado con PyInstaller para uso portátil sin dependencias.

[⬆ Volver al inicio](#batch-watermark--v20)

---

---

<a name="batch-watermark--v20-2"></a>
# 🇺🇸 Batch Watermark — v2.0

A desktop tool to automatically apply a watermark (PNG logo) to hundreds of images — fast, without losing quality, and without touching the originals.

---

## Why does this tool exist?

Manually editing 400 or 700 photos one by one to add a logo is simply not practical. Batch Watermark solves that: select your folder, your logo, adjust the settings, press a button, and the program handles the entire batch on its own while you do something else.

---

## Versions

| Version | Description |
|---------|-------------|
| **v1.0** | Basic command-line script. Functional but no visual interface. Required typing commands in the terminal. |
| **v2.0** | Full graphical interface with live preview, customizable position, parallel processing, progress bar, and standalone executable. |

---

## Main Features

### Batch processing
- Processes **400 to 700+ images** in a single run.
- Automatically finds all `.png`, `.jpg`, `.jpeg`, and `.webp` files inside the input folder.
- Saves results to a **separate output folder** — originals are never touched.
- Uses **4 parallel threads** (simultaneous processing) to finish up to 4× faster than sequential processing.

### Preserved image quality
- **JPG / JPEG** → saved with `quality=95` and `subsampling=0`. Virtually no visible loss. Original EXIF metadata (date, camera, GPS, etc.) is preserved.
- **PNG** → lossless, maximum quality, transparency intact.
- **WebP** → `quality=95`, high compression method.
- The original photo is **never recompressed more than once**.

### Logo and watermark
- The logo must be a **PNG file with a transparent background**.
- **Adjustable opacity** from 1% to 100% — from nearly invisible to fully solid.
- **Relative size** as a percentage of each photo's width — the logo looks proportional on both small and 4K photos.
- **Position** selectable from a menu:
  - Bottom right
  - Bottom left
  - Top right
  - Top left
  - Center
  - **Custom** — manual X and Y coordinates, in percentage or pixels

### Custom position
When **Custom** is selected in the position menu, two modes appear:

- **Percentage (%)** — recommended for batches. `X: 80%, Y: 90%` places the logo at 80% of the width and 90% of the height of each photo, regardless of resolution. Works consistently across all images in the batch.
- **Pixels (px)** — fixed coordinate from the top-left corner. Useful when editing a single photo and the exact position is known. When used on a batch with different image sizes, the program shows a warning.

### Margin
Pixel distance between the logo and the edge of the photo. Applies to preset positions (not to custom).

### Live preview
- The right panel shows **exactly how the logo will look** before processing anything.
- You can select a **real photo** from your batch to preview on.
- Without a real photo, it shows the logo over a neutral dark background.
- The preview updates automatically when any slider is released or the position changes.

### Robustness
- If an image is **corrupted or damaged**, the program skips it, logs the error, and continues with the rest of the batch.
- At the end it shows a summary of how many were processed successfully and which ones failed.

### Cancel button
Allows **aborting the process** at any time. Active threads finish their current image and then stop cleanly.

### Progress bar and speed
- Shows `processed images / total`.
- Shows real-time speed (`img/s`).

---

## Interface

```
┌─────────────────────────────────┬──────────────────────────────────┐
│  FILES                          │                                  │
│  Input folder      [ … ]        │                                  │
│  Output folder     [ … ]        │        LIVE PREVIEW              │
│  PNG Logo          [ … ]        │                                  │
│  10 images found                │   (shows the logo over the       │
│                                 │    photo with current settings   │
│  SETTINGS                       │    in real time)                 │
│  Opacity   ──────●──  50  %     │                                  │
│  Size      ──●──────  15  %     │                                  │
│  Margin    ──●──────  20  px    │                                  │
│  Position  [ Bottom right     ] │                                  │
│                                 │                                  │
│  PROGRESS                       │                                  │
│  [████████████░░░░] 340/500     │                                  │
│  3.2 img/s           ✓ Done     │                                  │
│  [ error log ]                  │                                  │
│                                 │                                  │
│  [ Start ]    [ Cancel ]        │                                  │
└─────────────────────────────────┴──────────────────────────────────┘
```

---

## Technologies used

| Technology | Version | Purpose |
|------------|---------|---------|
| **Python** | 3.10+ | Core language |
| **Pillow** | 12.x | Image processing (open, composite, save) |
| **tkinter** | stdlib | Graphical interface (included in Python, no extra install) |
| **tqdm** | 4.67+ | Progress bar in CLI mode |
| **concurrent.futures** | stdlib | Parallel processing with threads |
| **threading** | stdlib | Separate worker thread to keep the UI responsive |
| **PyInstaller** | 6.x | Packaging into a standalone `.exe` |

---

## Supported formats

| Format | Input | Output | Notes |
|--------|-------|--------|-------|
| `.jpg` / `.jpeg` | ✓ | ✓ | quality=95, preserves EXIF |
| `.png` | ✓ | ✓ | Lossless, transparency intact |
| `.webp` | ✓ | ✓ | quality=95 |

---

## Installation and usage

### Option A — Executable (recommended, no installation needed)

1. Download `BatchWatermark.exe` from the `dist/` folder.
2. Copy it to your USB drive or anywhere you want.
3. Double-click to open. No Python or any installation required.

> **First time on Windows:** a SmartScreen warning may appear.
> Click **"More info"** → **"Run anyway"**.
> This is normal for executables without a commercial digital signature.

---

### Option B — From source code (requires Python 3.10+)

**1. Install dependencies**
```bash
pip install -r requirements.txt
```

**2. Launch the graphical interface**
```bash
python watermark.py
```

**3. (Optional) Run in command-line mode**
```bash
python watermark.py --cli \
  --input   "C:/photos" \
  --output  "C:/photos_watermarked" \
  --logo    "C:/logo.png" \
  --opacity 50 \
  --size    15 \
  --margin  20 \
  --position bottom_right
```

| Argument | Description | Default |
|----------|-------------|---------|
| `--input` | Folder with the original images | — |
| `--output` | Output folder | — |
| `--logo` | Path to the transparent PNG logo | — |
| `--opacity` | Logo opacity in % (1–100) | 50 |
| `--size` | Logo size as % of photo width | 15 |
| `--margin` | Margin in pixels from the edge | 20 |
| `--position` | `bottom_right`, `bottom_left`, `top_right`, `top_left`, `center` | `bottom_right` |

---

### Option C — Recompile the executable

If you modify the code and want to generate a new `.exe`:

```bash
pip install pyinstaller
python -m PyInstaller watermark.spec --clean
```

The new executable will be in `dist/BatchWatermark.exe`.

---

## Recommended workflow

1. Open `BatchWatermark.exe`.
2. Select your **photos folder** → the program shows how many it found.
3. Select the **output folder** (created automatically if it doesn't exist).
4. Select your **PNG logo** with a transparent background.
5. In the right panel, click **"Click here to select a test photo"** and pick a representative photo from your batch.
6. Adjust **opacity**, **size**, and **margin** with the sliders while watching the live result.
7. Choose the **logo position**.
8. When you're happy with the preview, press **Start**.
9. Follow the progress bar. You can cancel at any time.
10. When done, check the log for any images that had errors.

---

## FAQ

**Are the original photos modified?**
No. The program always writes to the output folder. The originals are untouched.

**Is quality lost during processing?**
Not visibly. JPG is saved at quality=95 (the practical maximum), PNG is lossless, WebP at quality=95.

**Does it work with photos of different sizes in the same batch?**
Yes. The logo size is calculated as a percentage of each photo's individual width, so it looks proportional in all of them.

**Why does Windows warn me when opening the .exe?**
Because the executable doesn't have a commercial digital signature (which costs money). It is completely safe — you can review the source code in `watermark.py`.

**How long does it take to process 500 photos?**
Depends on photo size and disk speed. On a modern computer with an SSD, between 2 and 5 minutes for 500 standard JPG photos.

---

## Project structure

```
MarcaAgua/
├── watermark.py             # Full source code
├── watermark.spec           # PyInstaller configuration
├── requirements.txt         # Python dependencies
├── README.md                # This file
├── dist/
│   └── BatchWatermark.exe   # Ready-to-use executable
└── build/                   # Temporary build files (ignore)
```

---

## Credits

Built with Python + Pillow + tkinter.
Packaged with PyInstaller for portable use without dependencies.

[⬆ Back to top](#batch-watermark--v20)
