# MEMORY.md — Diario de Estudio
Memoria del proyecto entre sesiones. Máximo ~50 líneas: resume o elimina lo que ya no aporte.

## Estado actual
- **Versión**: QA Testing & Frontend Design Studio — Flet GUI Desktop/Web optimizado.
- **Funcionalidades**:
  - Arquitectura MVC estricta con contrato formal `ViewInterface`.
  - Capa de presentación gráfica desacoplada con Flet en `ui/gui/` y modo terminal con `rich`.
  - Ajustes admite Modo Oscuro y Modo Claro, español por defecto e inglés por elección explícita. Los cambios se aplican en caliente en la GUI, se guardan en `settings.json` y el idioma guardado se usa en la terminal y en `--help`. El restablecimiento requiere confirmación.
  - Diseño visual profesional: paleta Studio Dark (`#0E0F12`), tipografía de sistema moderna, inputs fluidos sin bordes redundantes (`ft.NoInputBorder()`) y búsqueda con tecla Enter.
  - Cola FIFO desacoplada (`core/queue_manager.py`) en hilo daemon con protección de tareas activas.
  - Saneamiento de mixes (`clean_mixed_url`), búsqueda asíncrona de top 5 y transcodificación multiformato (MP3/M4A/OPUS).
  - Cancelación activa con purga atómica de temporales e intercepción de cierre de ventana (`prevent_close`).
  - Regresión final de Ajustes (QA): 338 pruebas aprobadas con `pytest tests/ -q` en 8.70 s, verificando tema claro e idioma en Archivos y Búsqueda, preservación de borrador, advertencias en `settings_manager.py` y umbral `< 150 ms`.

## Decisiones (y por qué)
- **Enmienda Constitucional Regla 5 y 6 (settings.json & i18n)**: Autorización formal de `settings.json` para persistencia atómica local y de internacionalización (i18n) en español e inglés a elección del usuario, manteniendo logs en inglés.
- **Ayuda CLI internacionalizada (T15)**: `ui/cli.py` separa `resolve_active_language()` (lee `settings.json` y degrada a español ante archivo ausente/corrupto/idioma no admitido), `build_parser(lang)` (construye `description`, `epilog` y los seis `help` desde el namespace `cli` del catálogo) y `parse_arguments(argv, settings_file, hoy)`. Los parámetros `argv`/`settings_file`/`hoy` son inyectables para poder probar sin efectos colaterales ni `datetime.now()` interno.
- **TerminalView internacionalizada (T16)**: `ui/terminal_view.py` carga el idioma desde `settings.json` en `__init__` (vía `load_settings_or_default`, con fallback a español ante archivo ausente/corrupto/idioma no admitido) y expone `set_language(lang)` + helper `_t(key, **params)`. Todos los mensajes de usuario (banner, menú, prompts, tablas, errores amigables, progreso y confirmaciones) se resuelven desde el namespace `terminal` de `utils/i18n.py`, con claves simétricas en español e inglés. Los logs técnicos permanecen en inglés y se conserva `sys.stdout.reconfigure(encoding="utf-8", errors="replace")`. Cubre RF-04, RNF-05 y CL-07.
- **Flet 1.1.2 Modern API & Web**: Eliminación de `InputBorder.NONE` obsoleto en favor de `NoInputBorder()`, compatibilidad total de temas sin keyword no soportada `background` en `ColorScheme`.
- **Diseño Editorial Studio Dark**: Mayor separación tonal entre fondo (`#0E0F12`) y contenedores (`#16181D`), mejorando legibilidad y ergonomía en escritorio y navegador web.
- **Protocol ViewInterface desacoplado**: GUI y CLI implementan el mismo protocolo agnóstico a librerías concretas.
- **Concurrencia FIFO blindada**: Worker asíncrono con `_lock` garantizando ejecución estrictamente secuencial y cancelación limpia.

## Aprendizajes y errores a evitar
- **Auditoría de Ajustes (Resuelta)**: Se corrigieron `files_view.py`, `search_view.py` y `flet_view.py` para aplicar tema claro/oscuro e idioma en caliente y preservar el borrador y resultados de Búsqueda; `settings_manager.py` registra `warning` al sanear valores inválidos; `tests/test_ajustes_qa_fixes.py` verifica el umbral `< 150 ms` (RNF-01).
- **Casos límite de ajustes (T19)**: Ocho pruebas cubren cambios durante descargas, recuperación de preferencias, salida sin TTY y una playlist simulada en segundo plano. El cambio de idioma agrupa el refresco de la vista y el resumen de playlist usa el idioma activo.
- **Gobernanza (T18)**: Las pruebas comprueban la Regla 5 como lista cerrada de rutas y la Regla 6 como español por defecto e inglés por elección explícita. La suite completa pasó con 325 pruebas.
- **Pruebas CLI bilingües (T17)**: `tests/test_cli_settings.py` añade siete casos de ayuda, menú y tabla según el idioma guardado, UTF-8 desde cp1252 y salida sin TTY. Cubre RF-04, RNF-05 y CL-07.
- **ColorScheme en Flet**: No pasar argumento `background` a `ft.ColorScheme`; el fondo de página se asigna vía `page.bgcolor`.
- **Flet deprecations**: Usar `ft.NoInputBorder()` para campos limpios integrados en contenedores con bordes estilizados.
- **Controles no montados**: Nunca invocar `.update()` directamente en componentes no montados; usar `_safe_update()`.

## Próximos pasos
- Empaquetado binario ejecutable (.exe / instalador de escritorio o despliegue web).
- Soporte para edición o personalización de tags ID3 manual previa a la descarga.
