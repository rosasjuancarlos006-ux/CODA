# README.md — Descripción del Proyecto

**Coda** es una aplicación profesional en Python basada en la arquitectura **Modelo-Vista-Controlador (MVC)** para buscar y descargar música o playlists completas desde **YouTube** y **YouTube Music** en formato **MP3**, **M4A** u **OPUS**, con metadatos ID3 automáticos, carátulas en alta resolución y una doble capa de presentación desacoplada: interfaz gráfica moderna con **Flet** (escritorio y web) e interfaz enriquecida de terminal con **Rich**.

**Propósito y objetivos:**
- Ofrecer una experiencia de descarga musical rápida, segura y personalizable, sin reproductor integrado ni dependencias innecesarias.
- Mantener la lógica de descarga (`core/`, `metadata/`) completamente independiente de la interfaz, de modo que GUI y CLI puedan sustituirse sin tocar el motor.
- Brindar una interfaz accesible en **español** (por defecto) e **inglés** (por elección explícita), con temas **oscuro** y **claro** aplicables en caliente.
- Garantizar la integridad de los archivos del usuario mediante persistencia atómica de preferencias y degradación elegante ante fallos.

---

# Instrucciones de Instalación y Configuración

## Tecnologías utilizadas

| Capa | Tecnología | Versión / Uso |
| :--- | :--- | :--- |
| Lenguaje | Python | 3.10+ |
| Presentación gráfica | `flet` | `>=0.21.0` (Flet 1.1.2+ compatible; escritorio y `--web`) |
| Presentación terminal | `rich` | `>=13.0.0` (paneles, tablas, progress bars, banners) |
| Motor de descarga | `yt-dlp` | `>=2024.0.0` (extracción de audio) |
| Metadatos | `mutagen` | `>=1.48.0` (ID3v2, carátula APIC) |
| Red | `requests` | `>=2.31.0` (descarga de thumbnails) |
| Pruebas | `pytest` | Suite unitaria sin dependencias externas de test |
| Externo | FFmpeg / FFprobe | PATH del sistema o binarios locales en `bin/` |

## Requisitos previos

1. **Python 3.10 o superior.**
2. **FFmpeg**: indispensable para extraer y transcodificar a `.mp3`, `.m4a` u `.opus`. Coda lo busca en el PATH y, como alternativa, en `bin/ffmpeg.exe` y `bin/ffprobe.exe`.

```powershell
# Opción A: instalar FFmpeg en Windows
winget install Gyan.FFmpeg
# o con Scoop:
scoop install ffmpeg
```

Para la opción B (binarios locales), descarga los *Release builds essentials* desde [gyan.dev/ffmpeg/builds](https://www.gyan.dev/ffmpeg/builds/), extrae `ffmpeg.exe` y `ffprobe.exe` y colócalos en `bin/` dentro de la raíz del proyecto. **Nunca** versiones esos ejecutables.

---

# Instalacion y uso

## 1. Clonar e instalar

```powershell
git clone <url-del-repositorio> coda
cd coda

# Entorno virtual (recomendado)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

## 2. Ejecutar la interfaz gráfica (por defecto)

```powershell
python main.py
python main.py --gui
```

Para usar Coda desde el navegador:

```powershell
flet run --web main.py
```

## 3. Ejecutar la terminal interactiva

```powershell
python main.py --cli
```

## 4. Modo directo por argumentos

```powershell
python main.py "Nombre de cancion"
python main.py "https://music.youtube.com/watch?v=..."
python main.py "https://www.youtube.com/playlist?list=..." -l 5
```

## 5. Ejecutar pruebas

```powershell
pytest tests/ -v
```

La suite completa (353 pruebas) debe pasar al 100 % antes de cualquier merge o despliegue.

---

# Caracteristicas y Funcionalidades

## 🖥️ Doble interfaz desacoplada
- **GUI (Flet)**: navegación lateral fija (Inicio, Descargas con badge de cola, Archivos y Ajustes), pegado de portapapeles, búsqueda interactiva del top 5, pantalla de opciones previa a la descarga, monitoreo en tiempo real y biblioteca local.
- **CLI (Rich)**: paneles dinámicos, banners ASCII, tablas detalladas, barras de progreso y degradación visual cuando no hay TTY.
- Ambas implementan el mismo contrato `ViewInterface`, por lo que el controlador no depende de Flet ni de Rich.

## 🌐 Plataformas y formatos
- Descarga desde **YouTube** general y **YouTube Music**, con selector interactivo e inferencia automática al pasar una URL por CLI.
- Tolerancia de enlaces: si la plataforma elegida no coincide con el dominio del enlace, Coda avisa y descarga igualmente.
- Saneamiento de mixes: las URLs `watch?v=ID&list=RD...` se tratan como vídeo individual para evitar descargas infinitas.
- Formatos `mp3`, `m4a` y `opus` con calidad por defecto de 192 kbps; opción rápida `Enter = mp3`.

## 🎧 Descarga y metadatos
- Playlists completas con límite configurable de pistas y barra de progreso por elemento.
- Cola **FIFO** desacoplada en un hilo daemon con bloqueo que garantiza ejecución estrictamente secuencial.
- Cancelación activa con purga atómica de archivos temporales e intercepción del cierre de ventana (`prevent_close`).
- Inyección automática de ID3v2 (título, artista, álbum) y carátula APIC para MP3; en M4A/OPUS el audio se conserva intacto si el formato no soporta la etiqueta.

## ⚙️ Ajustes (tema e idioma)
- **Ajustes** permite alternar entre **Modo Oscuro** y **Modo Claro** y entre **Español** e **Inglés**.
- Los cambios se aplican **en caliente**: se refrescan Inicio, Búsqueda, Opciones, Descargas, Archivos y la barra lateral, preservando el borrador de texto, los resultados de búsqueda, la selección de plataforma/formato/límite y el progreso de descargas activas.
- La vista **Opciones de descarga** está totalmente internacionalizada: todas sus cadenas visibles se resuelven desde el catálogo `utils/i18n.py`, con paridad `es`/`en` y umbral de refresco inferior a 150 ms.
- **Restablecer valores predeterminados** pide confirmación y vuelve a Modo Oscuro + Español.
- Preferencias persistidas de forma atómica en `settings.json`. Ante archivo ausente, corrupto o valor inválido, se degrada a los valores por defecto y se registra un `warning` técnico en inglés.

## 📝 Trazabilidad
- Bitácora completa de operaciones y errores en `app.log`.
- Mensajes al usuario en español o inglés según preferencia; logs técnicos siempre en inglés.

## 🧪 Calidad
- Suite de pruebas unitarias con vistas simuladas en memoria (*fakes*), sin instalar dependencias extra de test.
- Cobertura de contratos de vista, cola FIFO, i18n, persistencia, throttle de progreso, FFmpeg, transcodificación y casos límite de Windows.

## Vista previa (terminal)

```text
   ______ ____  ____   ___
  / ____// __ \/ __ \ /   |
 / /    / / / / / / // /| |
/ /___ / /_/ / /_/ // ___ |
\____/ \____/_____//_/  |_|

YouTube Music Downloader • High Quality Audio & ID3 Tags

┌───────────────────────────── Panel de Control ──────────────────────────────┐
│    [1] Descargar música (Canción, Búsqueda o Playlist)                       │
│    [2] Ver biblioteca de descargas local                                     │
│    [3] Salir de Coda                                                         │
└───────────────────── Selecciona una opción del 1 al 3 ──────────────────────┘
```

## Diagrama de flujo de una descarga

```text
Entrada (URL o búsqueda)
        │
        ▼
utils/validator.py ── clasifica: video | playlist | search
        │
        ▼
core/resolver.py ───── resuelve query/parámetros para yt-dlp
        │
        ▼
core/downloader.py ─── descarga + transcodificación (FFmpeg)
        │                 └── emite ProgressEvent
        ├──────────────► controllers/gui_controller.py ── cola FIFO (daemon)
        │                                                   │
        │                                                   ▼
        │                                       ui/gui/flet_view.py
        │                                       (progreso en tiempo real)
        ▼
metadata/writer.py ─── ID3v2 + carátula APIC (degradación elegante)
        │
        ▼
downloads/ ───────────── archivo final + entrada en app.log
```

## Estructura del proyecto

```text
coda/
├── main.py                 # Bootstrap dual (CLI / GUI) e inyección de dependencias
├── config.py               # Constantes globales, rutas y logger
├── settings.json           # Preferencias locales (tema e idioma) — no versionar
├── app.log                 # Bitácora técnica — no versionar
├── controllers/
│   ├── download_controller.py   # Orquestación CLI
│   └── gui_controller.py        # Worker FIFO asíncrono y cancelación
├── core/
│   ├── events.py                # DTOs inmutables de progreso
│   ├── queue_manager.py         # Cola FIFO pura
│   ├── downloader.py            # Motor desacoplado con yt-dlp
│   └── resolver.py              # Resolución de búsquedas y parámetros
├── metadata/
│   └── writer.py                # Tags ID3v2 y portadas
├── ui/
│   ├── view_interface.py        # Contrato de vista (Protocol)
│   ├── terminal_view.py         # Vista Rich
│   ├── cli.py / display.py      # Parseo y utilidades visuales
│   └── gui/
│       ├── theme.py             # Paletas oscura/clara y tema Flet
│       ├── flet_view.py         # Vista Flet, paneles, modales y ventana
│       └── views/               # sidebar, home, search, options, downloads, files, settings
├── utils/
│   ├── i18n.py                  # Catálogo es/en y resolución de claves
│   ├── settings_manager.py      # Persistencia atómica y normalización
│   ├── validator.py / platform_validator.py / format_validator.py
│   └── file_manager.py          # Sanitización, colisiones y limpieza
├── tests/                       # Suite pytest (sin deps externas de test)
├── specs/                       # Especificaciones y planes por fase
├── docs/constitution.md         # Reglas de gobernanza del proyecto
├── bin/                         # FFmpeg/FFprobe locales — no versionar
└── downloads/                   # Audios descargados — no versionar
```

---

# Configuracion

Las preferencias del usuario se guardan en `settings.json` en la raíz del proyecto mediante **reemplazo atómico**. Los valores inválidos se normalizan a los predeterminados.

| Variable / Clave | Valor por defecto | Descripción |
| :--- | :--- | :--- |
| `settings.json` → `theme` | `dark` | Apariencia de la GUI: `dark` u `light`. Cambio en caliente. |
| `settings.json` → `language` | `es` | Idioma de interfaz y mensajes: `es` o `en`. Español por defecto; inglés por elección explícita. |
| `config.DOWNLOADS_DIR` | `downloads/` | Carpeta donde se guardan los audios. |
| `config.DEFAULT_AUDIO_FORMAT` | `mp3` | Formato de audio predeterminado (`mp3`, `m4a`, `opus`). |
| `config.DEFAULT_AUDIO_QUALITY` | `192` (kbps) | Tasa de bits por defecto para la transcodificación. |
| `config.DEFAULT_PLAYLIST_LIMIT` | `0` | Número máximo de pistas por playlist; `0` = todas. |
| `config.LOG_FILE` | `app.log` | Archivo de bitácora técnica (logs en inglés). |
| `config.SETTINGS_FILE` | `settings.json` | Archivo local de preferencias. |
| `bin/ffmpeg.exe` / `bin/ffprobe.exe` | PATH del sistema | Binarios de FFmpeg; alternativa al PATH. No incluir en Git. |

Ejemplo de `settings.json`:

```json
{
  "theme": "light",
  "language": "en"
}
```

---

# Contribución

1. Lee `docs/constitution.md` y la spec activa en `specs/NNN-*/` antes de tocar código.
2. Planifica y confirma con el equipo los cambios de comportamiento antes de implementarlos; actualiza `AGENTS.md` primero si el comportamiento cambia.
3. Mantén `core/` y `metadata/` libres de importaciones de `ui/` (Regla 3).
4. Usa PEP 8, `snake_case`, type hints y `pathlib.Path`. Los logs técnicos van en inglés; los mensajes de usuario, en español o inglés según preferencia.
5. Añade pruebas unitarias para cada cambio y verifica que `pytest tests/ -v` pase al 100 %.
6. Actualiza `MEMORY.md` al terminar cada tarea y usa las skills `/agents`, `/memory` y `/construct` para mantener la documentación sincronizada.
7. Nunca incluyas `bin/`, `downloads/`, `app.log` ni `settings.json` en commits de Git.

---

# Licencia

Este proyecto está bajo la Licencia MIT. Consulta el archivo [LICENSE](LICENSE) para más detalles.
