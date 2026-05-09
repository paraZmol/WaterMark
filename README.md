# Batch Watermark — v2.0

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

**1. Clonar o descargar el proyecto**
```
Descargar los archivos watermark.py y requirements.txt
```

**2. Instalar dependencias**
```bash
pip install -r requirements.txt
```

**3. Ejecutar la interfaz gráfica**
```bash
python watermark.py
```

**4. (Opcional) Ejecutar en modo línea de comandos**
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
├── watermark.py          # Código fuente completo
├── watermark.spec        # Configuración de PyInstaller
├── requirements.txt      # Dependencias Python
├── README.md             # Este archivo
├── dist/
│   └── BatchWatermark.exe   # Ejecutable listo para usar
└── build/                   # Archivos temporales de compilación (ignorar)
```

---

## Créditos

Desarrollado con Python + Pillow + tkinter.  
Empaquetado con PyInstaller para uso portátil sin dependencias.
