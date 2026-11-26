# Tareas de Implementación — Ajustes (Tema e Idioma) (005-Ajustes)

Lista secuencial de tareas de desarrollo organizadas por fases y dependencias lógicas. Cada tarea está acotada para completarse en un intervalo de 20 a 30 minutos, detallando los archivos afectados, los Requisitos Funcionales (RF), Requisitos No Funcionales (RNF) y Casos Límite (CL) cubiertos, junto con un criterio de aceptación automatizable («Hecho cuando:») utilizando casillas de verificación (*checkboxes*).

---

## Fase A — Gobernanza, Dominio Puro y Persistencia Atómica

### Tarea 1: Enmiendas constitucionales de gobernanza y configuración base
- **Archivos:** `docs/constitution.md`, `MEMORY.md`, `config.py`
- **Requisitos cubiertos:** RF-05, RNF-04, Criterio de Finalización 1
- **Descripción:** Redactar y registrar en `docs/constitution.md` las enmiendas formales a la Regla 5 (autorizando la lectura y escritura atómica del archivo de usuario `settings.json`) y a la Regla 6 (autorizando la internacionalización i18n para la interfaz de usuario en inglés a elección del usuario, manteniendo español como valor base y logs técnicos en inglés). Registrar en `MEMORY.md` la justificación técnica de gobernanza. Definir en `config.py` la ruta `SETTINGS_FILE = BASE_DIR / "settings.json"`, los valores base predeterminados (`DEFAULT_THEME = "dark"`, `DEFAULT_LANGUAGE = "es"`) y el esquema de configuración admitido.
- [x] **Hecho cuando:** `python -c "import config; assert config.SETTINGS_FILE.name == 'settings.json'; text = open('docs/constitution.md', encoding='utf-8').read().lower(); assert 'settings.json' in text and 'internacionalización' in text; print('Gobernanza verificada')"` se ejecute sin errores.

---

### Tarea 2: Catálogo inmutable de traducción y resolvedor jerárquico puro (i18n)
- **Archivo:** `utils/i18n.py`
- **Requisitos cubiertos:** RF-03, RF-04, CL-02
- **Descripción:** Crear el módulo puro `utils/i18n.py` con los diccionarios inmutables de cadenas para `"es"` y `"en"` organizados por namespaces (`sidebar`, `home`, `downloads`, `settings`, `dialogs`, `notices`, `cli`, `phases`). Implementar la función pura `resolve_i18n_message(lang: str, key: str, params: Optional[Dict[str, Any]] = None) -> str` siguiendo el **Algoritmo A del plan**: navegación por claves separadas por puntos, fallback automático a `"es"` si la clave falta en `"en"`, retorno de la clave cruda como último recurso e interpolación segura de parámetros `{param}`.
- [x] **Hecho cuando:** `python -c "from utils.i18n import resolve_i18n_message; assert resolve_i18n_message('es', 'sidebar.settings') != ''; assert resolve_i18n_message('en', 'sidebar.settings') != ''; print('i18n puro cargado')"` devuelva salida exitosa.

---

### Tarea 3: Pruebas unitarias del catálogo y motor de internacionalización
- **Archivo:** `tests/test_i18n_pure.py`
- **Requisitos cubiertos:** RF-03, RF-04, CL-02
- **Descripción:** Crear `tests/test_i18n_pure.py` verificando: (1) simetría total del catálogo (toda clave existente en español existe en inglés), (2) resolución correcta en ambos idiomas, (3) fallback automático a español cuando se solicita un idioma no soportado o una clave ausente, (4) interpolación correcta de variables en cadenas, y (5) comportamiento determinista sin dependencias externas.
- [x] **Hecho cuando:** `pytest tests/test_i18n_pure.py -v` ejecute al menos 6 pruebas y todas pasen al 100%.

---

### Tarea 4: Gestor de configuración y funciones puras con parámetro `hoy`
- **Archivo:** `utils/settings_manager.py`
- **Requisitos cubiertos:** RF-05, RF-07, CL-03, CL-04, CL-05
- **Descripción:** Crear `utils/settings_manager.py` con las funciones puras requeridas en el plan: `create_default_settings(hoy: datetime)`, `validate_and_normalize_settings(data: Any, hoy: datetime)`, `serialize_settings_to_json(settings: dict)`, `deserialize_settings_from_json(raw_text: str, hoy: datetime)` y `format_last_updated_notice(timestamp: Optional[str], hoy: datetime, lang: str)`. Implementar la función de E/S resiliente `save_settings_atomic(file_path: Path, settings: dict, hoy: datetime) -> dict` (**Algoritmo C**) utilizando archivo temporal `.tmp` con `os.replace` y captura de `PermissionError` y `OSError` (disco lleno o solo lectura) degradando limpiamente en memoria. Implementar `load_settings_or_default(file_path: Path, hoy: datetime) -> Tuple[dict, bool]`.
- [x] **Hecho cuando:** `python -c "from datetime import datetime; from utils.settings_manager import create_default_settings, validate_and_normalize_settings; s = create_default_settings(datetime(2026, 11, 22)); assert s['theme'] == 'dark' and s['language'] == 'es'; print('Settings manager cargado')"` se ejecute con salida 0.

---

### Tarea 5: Pruebas unitarias de persistencia atómica, fallbacks y marcas temporales
- **Archivo:** `tests/test_settings_pure.py`
- **Requisitos cubiertos:** RF-05, RF-07, RNF-04, CL-03, CL-04, CL-05
- **Descripción:** Crear `tests/test_settings_pure.py` verificando: (1) valores por defecto generados con `hoy`, (2) validación de valores válidos e invalidación de valores arbitrarios (`"theme": "neon"` corregido a `"dark"`), (3) serialización y deserialización atómica con `tmp_path`, (4) formato determinista de avisos temporales con `hoy` inyectado en español e inglés, (5) simulación de archivo corrupto/truncado que dispara recuperación limpia con advertencia en log, y (6) simulación de fallo de permisos/disco lleno mediante `mock.patch` verificando degradación en memoria con aviso.
- [x] **Hecho cuando:** `pytest tests/test_settings_pure.py -v` ejecute al menos 8 pruebas y todas pasen al 100%.

---

## Fase B — Tokens de Diseño, Paleta Modo Claro y Vista de Ajustes (Flet)

### Tarea 6: Extensión de tokens cromáticos y soporte de Modo Claro
- **Archivo:** `ui/gui/theme.py`
- **Requisitos cubiertos:** RF-02, RNF-03
- **Descripción:** Extender `ui/gui/theme.py` implementando el **Algoritmo B del plan**. Definir las constantes de Modo Claro: fondo suave `BG_LIGHT = "#F5F6F8"`, superficies `SURFACE_LIGHT = "#FFFFFF"`, hover `SURFACE_LIGHT_HOVER = "#EAECEF"`, texto principal `TEXT_PRIMARY_LIGHT = "#1A1D24"` (ratio > 11:1), texto secundario `TEXT_MUTED_LIGHT = "#5F6676"` (ratio > 4.8:1), borde `BORDER_LIGHT = "#D5D9E2"` y acento `ACCENT_LIGHT_CALIBRATED = "#D33838"`. Implementar la función `get_theme_palette(theme_mode: str) -> dict` y actualizar `build_coda_theme(theme_mode: str = "dark") -> ft.Theme` para admitir `"light"` y `"dark"`.
- [x] **Hecho cuando:** `python -c "from ui.gui.theme import get_theme_palette, build_coda_theme; p_dark = get_theme_palette('dark'); p_light = get_theme_palette('light'); assert p_dark['bg_app'] != p_light['bg_app']; print('Tokens temáticos verificados')"` se ejecute sin errores.

---

### Tarea 7: Pruebas unitarias de tokens y ratios de contraste de accesibilidad
- **Archivo:** `tests/test_theme.py`
- **Requisitos cubiertos:** RF-02, RNF-03
- **Descripción:** Actualizar `tests/test_theme.py` para validar: (1) retorno coherente de la paleta oscura y clara, (2) comprobación matemática algorítmica de luminosidad relativa y ratio de contraste (mínimo 4.5:1 para texto normal en ambos modos sobre sus respectivos fondos), (3) ausencia de blancos puros deslumbrantes (`#FFFFFF`) en `bg_app` del Modo Claro, y (4) construcción correcta de instancias `ft.Theme` para Flet.
- [x] **Hecho cuando:** `pytest tests/test_theme.py -v` pase al 100%.

---

### Tarea 8: Componente visual de la pantalla de Ajustes con tarjetas y modal
- **Archivo:** `ui/gui/views/settings_view.py`
- **Requisitos cubiertos:** RF-01, RF-02, RF-03, RF-06
- **Descripción:** Crear `ui/gui/views/settings_view.py` conteniendo la función constructora `build_settings_view(current_theme: str, current_lang: str, last_updated_str: str, on_theme_change: Callable[[str], None], on_language_change: Callable[[str], None], on_reset_click: Callable[[], None]) -> ft.Control`. Implementar las tarjetas segmentadas con icono (`ft.Icons.LIGHT_MODE`, `ft.Icons.DARK_MODE`, distintivos de idioma) y estado activo resaltado en `accent`, junto al botón contorneado de restablecimiento de valores de fábrica. Todos los textos deben resolverse mediante `resolve_i18n_message`.
- [x] **Hecho cuando:** `python -c "from ui.gui.views.settings_view import build_settings_view; v = build_settings_view('dark', 'es', '', lambda t: None, lambda l: None, lambda: None); print('Vista de Ajustes instanciada')"` se ejecute con salida 0.

---

### Tarea 9: Pruebas unitarias de renderizado y contratos de la vista de Ajustes
- **Archivo:** `tests/test_settings_view.py`
- **Requisitos cubiertos:** RF-01, RF-02, RF-03, RF-06
- **Descripción:** Crear `tests/test_settings_view.py` utilizando el patrón `MockPage` para validar: (1) renderizado exitoso de controles de Apariencia e Idioma, (2) resaltado correcto de la tarjeta activa en Modo Oscuro y Español, (3) emisión de callbacks al pulsar tarjetas no activas, (4) ignorado de eventos al pulsar la tarjeta ya activa, y (5) callback emitido al pulsar el botón de restablecer.
- [x] **Hecho cuando:** `pytest tests/test_settings_view.py -v` ejecute al menos 5 pruebas y todas pasen al 100%.

---

## Fase C — Integración Gráfica, Reactividad en Caliente y Preservación de Estado

### Tarea 10: Integración del botón «Ajustes» y traducción dinámica en Sidebar
- **Archivo:** `ui/gui/views/sidebar.py`
- **Requisitos cubiertos:** RF-01, RF-03
- **Descripción:** Actualizar `ui/gui/views/sidebar.py` para: (1) recibir el idioma actual o la función de traducción, (2) añadir el cuarto ítem de navegación «Ajustes» / «Settings» con el icono `ft.Icons.SETTINGS_OUTLINED` y `section_id="ajustes"`, (3) traducir dinámicamente las etiquetas de navegación («Inicio»/«Home», «Descargas»/«Downloads», «Archivos»/«Files», «Ajustes»/«Settings»), y (4) adaptar sus colores según la paleta activa.
- [x] **Hecho cuando:** `python -c "from ui.gui.views.sidebar import build_sidebar; sb = build_sidebar('ajustes', 0, lambda s: None, lang='es'); print('Sidebar con Ajustes cargado')"` se ejecute con salida 0.

---

### Tarea 11: Preservación del estado de entrada en la pantalla de Inicio
- **Archivo:** `ui/gui/views/home_view.py`
- **Requisitos cubiertos:** RF-03, RF-08, CL-06
- **Descripción:** Modificar `ui/gui/views/home_view.py` para: (1) recibir el valor inicial del campo de texto `initial_query: str = ""` y preservarlo al construir el `TextField`, (2) notificar cambios de texto a un callback opcional para respaldar el borrador en memoria, (3) traducir todas las etiquetas, títulos y botones de la pantalla según el idioma activo (`lang`), y (4) adaptar la paleta cromática según el tema activo.
- [x] **Hecho cuando:** `python -c "from ui.gui.views.home_view import build_home_view; hv = build_home_view(lambda q: None, lambda: None, initial_query='https://youtube.com/watch?v=test', lang='en'); print('Home view con draft cargado')"` devuelva salida exitosa.

---

### Tarea 12: Refresco atómico de etiquetas de descarga activa
- **Archivo:** `ui/gui/views/downloads_view.py`
- **Requisitos cubiertos:** RF-03, CL-02, CL-08
- **Descripción:** Modificar `ui/gui/views/downloads_view.py` para: (1) resolver todos los títulos de columnas y encabezados de cola en el idioma activo, (2) proveer la función auxiliar `get_localized_phase_description(phase: DownloadPhase, lang: str) -> str`, y (3) permitir la actualización atómica del texto del estado en la tarjeta activa cuando ocurre un cambio de idioma en caliente, asegurando que el 100% de la vista coincida en idioma inmediatamente.
- [x] **Hecho cuando:** `python -c "from ui.gui.views.downloads_view import get_localized_phase_description; from core.events import DownloadPhase; desc = get_localized_phase_description(DownloadPhase.CONVERTING, 'en'); assert 'Convert' in desc; print('Fases traducidas cargadas')"` se ejecute sin errores.

---

### Tarea 13: Orquestación reactiva de tema e idioma en caliente en `FletView`
- **Archivo:** `ui/gui/flet_view.py`
- **Requisitos cubiertos:** RF-01, RF-02, RF-03, RF-05, RF-06, RF-07, RF-08, RNF-01, RNF-02, CL-01, CL-03
- **Descripción:** Ampliar `FletView` para: (1) cargar la configuración inicial al arrancar mediante `load_settings_or_default`, (2) gestionar la variable interna `self._home_draft_input: str` respaldando el texto del `TextField` de Inicio, (3) implementar `handle_theme_change(new_theme)` mutando `page.theme_mode`, actualizando la paleta y persistiendo en `settings.json` sin interrumpir descargas activas, (4) implementar `handle_language_change(new_lang)` traduciendo de inmediato textos estáticos y recalculando atómicamente el estado de la descarga activa, (5) implementar `handle_reset_settings()` desplegando el `AlertDialog` modal centrado con confirmación de «Restablecer» / «Cancelar» y emisión de `SnackBar`, y (6) capturar fallos de almacenamiento emitiendo un `SnackBar` informativo sin interrumpir la sesión.
- [x] **Hecho cuando:** `python -c "from ui.gui.flet_view import FletView; fv = FletView(); assert hasattr(fv, 'handle_theme_change'); assert hasattr(fv, 'handle_language_change'); print('FletView reactivo cargado')"` se ejecute con salida 0.

---

### Tarea 14: Pruebas unitarias de integración del adaptador gráfico `FletView`
- **Archivo:** `tests/test_flet_view.py`
- **Requisitos cubiertos:** RF-01, RF-02, RF-03, RF-06, RF-08, RNF-01
- **Descripción:** Actualizar y extender `tests/test_flet_view.py` con pruebas en memoria (`MockPage`): (1) conmutación a la sección `"ajustes"`, (2) cambio de tema de oscuro a claro actualizando `page.theme_mode`, (3) cambio de idioma actualizando el título de la ventana y componentes hijos, (4) apertura y confirmación del diálogo modal de restablecimiento, (5) preservación del texto borrador al alternar entre Inicio y Ajustes, y (6) verificación de no bloqueo del hilo de descargas.
- [x] **Hecho cuando:** `pytest tests/test_flet_view.py -v` pase al 100%.

---

## Fase D — Internacionalización de Terminal (CLI) y Controladores

### Tarea 15: Carga de idioma en parseo de argumentos y ayuda internacionalizada
- **Archivo:** `ui/cli.py`
- **Requisitos cubiertos:** RF-04
- **Descripción:** Modificar `ui/cli.py` para leer previamente las preferencias de `settings.json` mediante `load_settings_or_default`. Utilizar `resolve_i18n_message` con el idioma activo para construir los textos del parser `argparse`: `description`, `epilog` y cada uno de los textos de ayuda (`help`) de los argumentos (`query`, `--limit`, `--format`, `--output`, `--gui`, `--cli`).
- [x] **Hecho cuando:** `python -c "from ui.cli import parse_arguments; print('Parser i18n cargado')"` se ejecute sin errores.

---

### Tarea 16: Internacionalización de mensajes y tablas en TerminalView
- **Archivo:** `ui/terminal_view.py`
- **Requisitos cubiertos:** RF-04, RNF-05, CL-07
- **Descripción:** Actualizar `ui/terminal_view.py` para leer el idioma configurado e internacionalizar todos los mensajes dirigidos al usuario: banners de bienvenida, menú interactivo, encabezados y filas de tablas con Rich, avisos de progreso, mensajes de error amigables y confirmaciones de finalización. Mantener `sys.stdout.reconfigure(encoding="utf-8", errors="replace")` para evitar problemas con acentos en terminales Windows. Asegurar que los registros de log hacia `app.log` permanezcan invariables en inglés.
- [x] **Hecho cuando:** `python -c "from ui.terminal_view import TerminalView; tv = TerminalView(); print('TerminalView i18n cargada')"` devuelva salida exitosa.

---

### Tarea 17: Pruebas unitarias de la vista de terminal y argumentos CLI bilingües
- **Archivo:** `tests/test_cli_settings.py`
- **Requisitos cubiertos:** RF-04, RNF-05, CL-07
- **Descripción:** Crear `tests/test_cli_settings.py` comprobando: (1) generación de texto de `--help` en español cuando la configuración indica `"es"`, (2) generación de texto de `--help` en inglés cuando la configuración indica `"en"`, (3) salida formateada de tablas y menús de `TerminalView` en inglés/español, (4) compatibilidad de codificación de caracteres especiales en terminales Windows, y (5) comportamiento limpio en entornos sin TTY (`sys.stdout.isatty() == False`).
- [x] **Hecho cuando:** `pytest tests/test_cli_settings.py -v` ejecute al menos 5 pruebas y todas pasen al 100%.

---

## Fase E — Verificación Integral de Calidad, Casos Límite y Regresión

### Tarea 18: Verificación de gobernanza y actualización de tests constitucionales
- **Archivo:** `tests/test_constitution.py`
- **Requisitos cubiertos:** Gobernanza, Criterio de Finalización 1
- **Descripción:** Actualizar `tests/test_constitution.py` para incluir la verificación automatizada de las dos nuevas enmiendas: (1) validación de que `settings.json` es el único archivo adicional autorizado fuera de `downloads/` y `app.log` (Regla 5), y (2) validación de que el idioma inglés está formalmente autorizado bajo demanda del usuario en la interfaz manteniendo español por defecto (Regla 6).
- [x] **Hecho cuando:** `pytest tests/test_constitution.py -v` pase al 100%.

---

### Tarea 19: Suite de pruebas de casos límite y concurrencia de ajustes
- **Archivo:** `tests/test_settings_edge_cases.py`
- **Requisitos cubiertos:** CL-01, CL-02, CL-03, CL-04, CL-05, CL-07, CL-08, RNF-02
- **Descripción:** Crear `tests/test_settings_edge_cases.py` reuniendo las validaciones críticas: (1) conmutación de tema durante descarga activa sin pérdida de porcentaje, (2) conmutación de idioma durante transcodificación con traducción atómica de estado, (3) simulación de disco lleno/solo lectura degradando a memoria con aviso informativo, (4) interrupción simulada de escritura asegurando reemplazo atómico limpio, (5) adulteración manual de claves en `settings.json` con regeneración limpia, y (6) procesamiento de playlist completa al conmutar idioma a mitad de la cola.
- [x] **Hecho cuando:** `pytest tests/test_settings_edge_cases.py -v` ejecute al menos 6 pruebas y todas pasen al 100%.

---

### Tarea 20: Verificación final de regresión y cobertura del 100% de la suite Coda
- **Archivos:** Todo el proyecto (`tests/`, `AGENTS.md`, `MEMORY.md`)
- **Requisitos cubiertos:** RF-01 a RF-08, RNF-01 a RNF-05, Criterios de Finalización 1 a 10
- **Descripción:** Ejecutar la suite completa de pruebas unitarias y de integración de Coda para garantizar cero regresiones en módulos preexistentes (descarga, metadata, cola FIFO, validadores de URL y plataforma). Actualizar `AGENTS.md` y `MEMORY.md` reflejando la nueva sección de Ajustes, las opciones de tema e idioma y las enmiendas constitucionales aprobadas.
- [x] **Hecho cuando:** `pytest tests/ -v` ejecute todas las pruebas de la suite pasando al 100%, y `python -c "import main, config, ui.terminal_view, ui.gui.flet_view, utils.settings_manager, utils.i18n; print('Coda 100% verificado')"` finalice con salida 0.
