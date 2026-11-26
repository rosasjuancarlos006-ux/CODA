# Plan de Implementación — Ajustes (Tema e Idioma)

## 1. Resumen Ejecutivo y Alineación Constitucional

El presente plan define la arquitectura técnica y el diseño de implementación para incorporar la funcionalidad de **Ajustes (Tema e Idioma)** en Coda, dando cumplimiento estricto a la especificación funcional [specs/005-Ajustes/spec.md](file:///c:/Users/juanc/.gemini/antigravity/scratch/youtube-music-downloader/specs/005-Ajustes/spec.md) y a la Constitución del proyecto [docs/constitution.md](file:///c:/Users/juanc/.gemini/antigravity/scratch/youtube-music-downloader/docs/constitution.md).

### Gobernanza y Enmiendas Constitucionales aplicables:
- **Enmienda formal a la Regla 5 («Los archivos del usuario son sagrados»)**: Se autoriza la creación, lectura y actualización atómica del archivo de configuración `settings.json` en la raíz de Coda. Se mantiene intacta la prohibición de tocar cualquier otro archivo fuera de `downloads/`, `app.log` y `settings.json`.
- **Enmienda formal a la Regla 6 («Español al usuario, inglés al código»)**: Se autoriza la internacionalización (i18n) para soportar el idioma Inglés en la capa de presentación cuando el usuario lo configure, manteniendo el Español como idioma predeterminado de arranque. Los comentarios, documentación técnica y logs en `app.log` se mantienen estrictamente en inglés.

---

## 2. Arquitectura y Responsabilidad de Archivos

Para respetar el principio de separación de responsabilidades y la arquitectura MVC de Coda (Regla 3 de la Constitución), los componentes se distribuyen en módulos especializados:

```
youtube-music-downloader/
├── settings.json                   <- Archivo local de configuración (Persistencia de preferencias)
├── config.py                       <- Constantes globales de configuración y ruta de settings
├── docs/constitution.md            <- Enmiendas a las Reglas 5 y 6
├── utils/
│   ├── settings_manager.py         <- Lógica pura de validación, carga y guardado atómico
│   └── i18n.py                     <- Catálogo estático puro de traducciones y resolución de claves
├── ui/
│   ├── cli.py                      <- Parseo de argumentos con textos de ayuda internacionalizados
│   ├── terminal_view.py            <- Emisión de mensajes y tablas en consola según idioma activo
│   └── gui/
│       ├── theme.py                <- Tokens cromáticos para Modo Oscuro y Modo Claro
│       ├── flet_view.py            <- Orquestación visual reactiva y preservación de estado
│       └── views/
│           ├── sidebar.py          <- Navegación con cuarto ítem «Ajustes» y textos dinámicos
│           ├── home_view.py        <- Preservación de formulario de entrada y textos dinámicos
│           ├── downloads_view.py   <- Refresco atómico de etiquetas de descarga activa
│           └── settings_view.py    <- [NUEVO] Vista gráfica de Ajustes con tarjetas y modal
└── tests/
    ├── test_settings_pure.py       <- [NUEVO] Pruebas unitarias de funciones puras de configuración
    ├── test_i18n_pure.py           <- [NUEVO] Pruebas del motor y catálogo de traducción
    ├── test_settings_view.py       <- [NUEVO] Pruebas de renderizado y contratos Flet
    └── test_constitution.py        <- Actualización con verificación de enmiendas
```

### Detalle de Responsabilidades y Requisitos Cubiertos:

| Archivo | Estado | Responsabilidad Principal | Requisitos Cubiertos |
| :--- | :--- | :--- | :--- |
| `utils/settings_manager.py` | **Nuevo** | Validación pura de esquemas, normalización de datos, cálculo determinista con marcas temporales, y persistencia atómica tolerante a fallos (`settings.json`). | **RF-05**, **RF-07** |
| `utils/i18n.py` | **Nuevo** | Catálogo estático inmutable de cadenas en Español e Inglés, resolución jerárquica de claves con fallback seguro e interpolación de variables. | **RF-03**, **RF-04** |
| `ui/gui/theme.py` | **Modificado** | Extensión de paleta para incorporar la definición cromática y contrastes del **Modo Claro** (marfil neutro, texto grafito) junto al **Modo Oscuro** existente. | **RF-02**, **RNF-03** |
| `ui/gui/views/settings_view.py` | **Nuevo** | Componente visual de la sección de Ajustes: botones segmentados con iconos para tema e idioma, y botón de restablecimiento con modal de confirmación. | **RF-01**, **RF-02**, **RF-03**, **RF-06** |
| `ui/gui/views/sidebar.py` | **Modificado** | Incorporación de la opción de navegación «Ajustes» con icono dedicado y soporte para etiquetas dinámicas traducibles. | **RF-01**, **RF-03** |
| `ui/gui/views/home_view.py` | **Modificado** | Adaptación de etiquetas traducibles y mecanismo para retener el valor del campo de URL/búsqueda al navegar entre vistas. | **RF-03**, **RF-08** |
| `ui/gui/views/downloads_view.py`| **Modificado** | Soporte para actualización atómica del texto del estado de la descarga en curso en el instante exacto de conmutar idioma. | **RF-03**, **CL-02** |
| `ui/gui/flet_view.py` | **Modificado** | Enlace de eventos de conmutación en caliente, actualización del `ThemeMode` de la página, refresco de vistas y gestión del diálogo modal y toasts. | **RF-01**, **RF-02**, **RF-03**, **RF-06**, **RF-07** |
| `ui/terminal_view.py` | **Modificado** | Integración del resolvedor de idioma para proyectar banners, tablas, prompts y mensajes de consola en el idioma guardado. | **RF-04** |
| `ui/cli.py` | **Modificado** | Carga previa de la preferencia de idioma para generar la ayuda `--help` y descripciones en el idioma activo. | **RF-04** |
| `config.py` | **Modificado** | Definición de ruta para `SETTINGS_FILE = BASE_DIR / "settings.json"` y valores base de configuración. | **RF-05** |
| `docs/constitution.md` | **Modificado** | Redacción formal de las enmiendas a las Reglas 5 y 6. | **Gobernanza** |

---

## 3. Funciones Puras de Lógica (con parámetro determinista `hoy`)

Siguiendo el principio de arquitectura desacoplada y pruebas sin efectos colaterales (Reglas 3 y 4 de la Constitución), toda la lógica de validación, sanitización, serialización y marcas temporales se aísla en funciones puras dentro de `utils/settings_manager.py` y `utils/i18n.py`.

Para garantizar que las funciones que calculan marcas temporales o metadatos de sincronización sean 100% deterministas y comprobables en pruebas unitarias, reciben la fecha/hora actual como parámetro explícito denominado `hoy` (`current_date: datetime`).

### Especificación de Funciones Puras:

1. `create_default_settings(hoy: datetime) -> Dict[str, Any]`
   - **Responsabilidad**: Genera la estructura base de ajustes de fábrica con valores inmutables predeterminados (`theme="dark"`, `language="es"`), incorporando marcas temporales calculadas con base en el parámetro `hoy`.
   - **Parámetros**: `hoy` (instancia de `datetime` inyectada determinísticamente).
   - **Retorno**: Diccionario estandarizado con la configuración base.
   - **Requisito**: **RF-05**, **RF-06**, **RF-07**.

2. `validate_and_normalize_settings(data: Any, hoy: datetime) -> Tuple[Dict[str, Any], bool]`
   - **Responsabilidad**: Evalúa si una estructura de datos leída es válida. Comprueba que `theme` sea estrictamente `"dark"` o `"light"`, y que `language` sea `"es"` o `"en"`. Si faltan campos o contienen valores inválidos, los reemplaza con los valores base generados con `hoy`.
   - **Parámetros**: `data` (datos sin procesar leídos de disco), `hoy` (instancia de `datetime` para recalcular marcas si se produce saneamiento).
   - **Retorno**: Tupla `(config_sanitizada, hubo_correccion)`.
   - **Requisito**: **RF-07**, **CL-04**, **CL-05**.

3. `format_last_updated_notice(timestamp: Optional[str], hoy: datetime, lang: str) -> str`
   - **Responsabilidad**: Genera una cadena descriptiva localizada para la interfaz (ej. *«Ajustes guardados hoy a las 15:30»* frente a *«Settings saved today at 15:30»* o formato de fecha completa si no corresponde a `hoy`), garantizando pureza temporal sin invocar `datetime.now()` internamente.
   - **Parámetros**: `timestamp` (marca ISO en cadena o None), `hoy` (fecha de referencia actual), `lang` (código de idioma `"es"` o `"en"`).
   - **Retorno**: Cadena formateada para la UI.
   - **Requisito**: **RF-01**, **RF-05**.

4. `serialize_settings_to_json(settings: Dict[str, Any]) -> str`
   - **Responsabilidad**: Convierte el diccionario de configuración en una cadena JSON formateada y determinista (claves ordenadas, indentación limpia de 2 espacios).
   - **Retorno**: Cadena JSON válida.
   - **Requisito**: **RF-05**.

5. `deserialize_settings_from_json(raw_text: str, hoy: datetime) -> Tuple[Dict[str, Any], bool]`
   - **Responsabilidad**: Parsea una cadena de texto. Si la cadena está vacía o contiene JSON corrupto, retorna la configuración por defecto y marca el flag de recuperación.
   - **Retorno**: Tupla `(config_valida, fue_recuperado)`.
   - **Requisito**: **RF-07**, **CL-05**.

---

## 4. Algoritmos en Pseudocódigo

### Algoritmo A: Resolución del Mapa de Internacionalización e Interpolación (i18n)
*Cubre: **RF-03**, **RF-04**, **CL-02***

```text
ALGORITMO ResolverMensajeI18n(catalogo, idioma_solicitado, clave_semantica, parametros):
    // 1. Determinar el idioma base con fallback
    SI idioma_solicitado NO ESTÁ EN ["es", "en"] ENTONCES:
        idioma_activo <- "es"
    SINO:
        idioma_activo <- idioma_solicitado
    FIN SI

    // 2. Navegar jerárquicamente en el mapa de traducción
    fragmentos <- Dividir(clave_semantica, ".")
    nodo_actual <- catalogo[idioma_activo]
    encontrado <- VERDADERO

    PARA CADA fragmento EN fragmentos HACER:
        SI nodo_actual ES DICCIONARIO Y fragmento EXISTE EN nodo_actual ENTONCES:
            nodo_actual <- nodo_actual[fragmento]
        SINO:
            encontrado <- FALSO
            ROMPER
        FIN SI
    FIN PARA

    // 3. Fallback al idioma por defecto (Español) si falta en el idioma solicitado
    SI NO encontrado ENTONCES:
        nodo_fallback <- catalogo["es"]
        encontrado_en_es <- VERDADERO
        PARA CADA fragmento EN fragmentos HACER:
            SI nodo_fallback ES DICCIONARIO Y fragmento EXISTE EN nodo_fallback ENTONCES:
                nodo_fallback <- nodo_fallback[fragmento]
            SINO:
                encontrado_en_es <- FALSO
                ROMPER
            FIN SI
        FIN PARA

        SI encontrado_en_es ENTONCES:
            plantilla <- nodo_fallback
        SINO:
            // Último recurso: devolver la clave como texto visible
            RETORNAR clave_semantica
        FIN SI
    SINO:
        plantilla <- nodo_actual
    FIN SI

    // 4. Interpolación segura de parámetros {variable}
    SI parametros ES NO VACÍO Y plantilla ES CADENA ENTONCES:
        PARA CADA (clave_param, valor_param) EN parametros HACER:
            marcador <- "{" + clave_param + "}"
            plantilla <- Reemplazar(plantilla, marcador, Texto(valor_param))
        FIN PARA
    FIN SI

    RETORNAR plantilla
FIN ALGORITMO
```

---

### Algoritmo B: Mapeo de Tokens Cromáticos (Modo Claro / Modo Oscuro)
*Cubre: **RF-02**, **RNF-03***

```text
ALGORITMO MapearTokensTema(modo_tema):
    // Garantiza ratio de contraste mínimo 4.5:1 conforme a RNF-03
    SI modo_tema == "light" ENTONCES:
        RETORNAR {
            "theme_mode": FletThemeMode.LIGHT,
            "bg_app": "#F5F6F8",          // Gris neutro marfil (sin blanco puro deslumbrante)
            "surface": "#FFFFFF",         // Superficie de tarjetas elevadas
            "surface_hover": "#EAECEF",   // Hover sutil
            "text_primary": "#1A1D24",    // Grafito de alto contraste (ratio > 11:1)
            "text_muted": "#5F6676",      // Gris secundario legible (ratio > 4.8:1)
            "border": "#D5D9E2",          // Línea divisoria tenue
            "accent": "#D33838",          // Carmín profundo calibrado para fondo claro
            "accent_soft": "#FEECEC"      // Relleno de selección de acento
        }
    SINO: // "dark" (predeterminado)
        RETORNAR {
            "theme_mode": FletThemeMode.DARK,
            "bg_app": "#0E0F12",          // Carbón acústico profundo
            "surface": "#16181D",         // Elevación oscura
            "surface_hover": "#1E2129",   // Hover oscuro
            "text_primary": "#FFFFFF",    // Blanco óptico
            "text_muted": "#8E929E",      // Gris medio
            "border": "#242731",          // Borde tenue
            "accent": "#E24A4A",          // Carmín de Coda
            "accent_soft": "#2A1818"      // Resalte oscuro
        }
    FIN SI
FIN ALGORITMO
```

---

### Algoritmo C: Ciclo Atómico de Persistencia y Tolerancia a Fallos
*Cubre: **RF-05**, **RF-07**, **CL-03**, **CL-04***

```text
ALGORITMO GuardarConfiguracionAtomica(ruta_archivo, configuracion_actual, fecha_hoy):
    // 1. Validar y sellar marcas temporales puras
    (datos_limpios, _) <- ValidarYNormalizarAjustes(configuracion_actual, fecha_hoy)
    datos_limpios["updated_at"] <- FormatoISO(fecha_hoy)
    contenido_json <- SerializarAjustesAJson(datos_limpios)

    // 2. Ruta temporal en el mismo volumen para garantizar reemplazo atómico
    ruta_temporal <- ruta_archivo + ".tmp"

    INTENTAR:
        // Escribir en archivo temporal
        EscribirArchivoTexto(ruta_temporal, contenido_json, codificacion="utf-8")

        // Reemplazo atómico del sistema operativo (POSIX rename o Windows MoveFileEx)
        ReemplazarArchivoAtomico(origen=ruta_temporal, destino=ruta_archivo)

        RETORNAR {
            "exito": VERDADERO,
            "en_disco": VERDADERO,
            "datos": datos_limpios
        }

    CAPTURAR ErrorPermisos (EACCES, EPERM) O ErrorEspacioDisco (ENOSPC):
        // Limpieza de temporal si quedó huérfano
        SI ExisteArchivo(ruta_temporal) ENTONCES:
            EliminarArchivo(ruta_temporal)
        FIN SI

        RegistrarEnLog("WARNING", "Error de I/O al escribir settings.json. Degradando a memoria.")

        // Degradar a memoria sin interrumpir sesión activa (RF-07, CL-03)
        RETORNAR {
            "exito": VERDADERO,
            "en_disco": FALSO,
            "datos": datos_limpios,
            "aviso_usuario": "settings.notice.disk_error"
        }
    FIN INTENTAR
FIN ALGORITMO
```

---

## 5. Diseño y Renderizado en la Interfaz Gráfica (UI)

### 5.1 Estructura Visual de `settings_view.py`
*Cubre: **RF-01**, **RF-02**, **RF-03**, **RF-06***

La vista de Ajustes se ensambla como un panel central con scroll fluido y estructura por bloques:

```
+-------------------------------------------------------------------------------+
|  Ajustes / Settings                                                           |
|  Personaliza la apariencia y el idioma de Coda                                |
+-------------------------------------------------------------------------------+
|                                                                               |
|  APARIENCIA / APPEARANCE                                                      |
|  +-----------------------------------+  +-----------------------------------+ |
|  | [Icono Sol] Modo Claro            |  | [Icono Luna] Modo Oscuro (Activo) | |
|  | Interfaz luminosa y descansada    |  | Fondo oscuro clásico de Coda      | |
|  +-----------------------------------+  +-----------------------------------+ |
|                                                                               |
|  IDIOMA / LANGUAGE                                                            |
|  +-----------------------------------+  +-----------------------------------+ |
|  | [ES] Español (Activo)             |  | [EN] English                      | |
|  | Español de España / Latam         |  | English language                  | |
|  +-----------------------------------+  +-----------------------------------+ |
|                                                                               |
|  VALORES PREDETERMINADOS / DEFAULTS                                           |
|  [ Botón Contorno: Restablecer valores predeterminados ]                      |
|                                                                               |
|  (i) Última modificación: hoy a las 15:30                                     |
+-------------------------------------------------------------------------------+
```

### 5.2 Componente de Selección Exclusiva: Tarjetas Segmentadas
- Cada opción (Modo Oscuro / Modo Claro; Español / Inglés) se representa mediante un `ft.Container` con `border_radius=8`, padding interno, borde resaltado en `accent` cuando está activo y fondo reactivo al hover (`ink=True`).
- Dentro de cada tarjeta se ubica un `ft.Row` que contiene un icono o distintivo (`ft.Icon(ft.Icons.LIGHT_MODE)` / `ft.Icons.DARK_MODE`), un título (`SUBTITLE_SIZE`) y una descripción secundaria en `TEXT_MUTED`.
- Al pulsar una tarjeta:
  1. Si la tarjeta ya estaba activa, se ignora la acción.
  2. Si es distinta, se actualiza el estado en memoria, se ejecuta `GuardarConfiguracionAtomica` y se dispara la conmutación en caliente en `FletView`.

### 5.3 Diálogo Modal de Restablecimiento (`RF-06`)
- Implementado como un `ft.AlertDialog` centrado.
- **Título**: Localizado según el idioma actual (*«Restablecer ajustes»* / *«Reset settings»*).
- **Contenido**: Texto explicativo (*«¿Deseas restaurar la configuración a Modo Oscuro y Español? Tus descargas no se verán afectadas.»*).
- **Acciones**:
  - Botón secundario: `ft.TextButton(text="Cancelar" / "Cancel")` -> Cierra el modal sin cambios.
  - Botón primario de advertencia: `ft.ElevatedButton(text="Restablecer" / "Reset", bgcolor=ACCENT_COLOR, color=TEXT_PRIMARY)` -> Aplica Modo Oscuro y Español, guarda en disco, refresca la UI y emite un `ft.SnackBar` de confirmación.

### 5.4 Refresco Atómico y Preservación de Estado de Formularios (`RF-03`, `RF-08`)
- **Preservación de Formularios (`RF-08`, `CL-06`)**:
  - `FletView` mantiene la variable interna `self._home_draft_input: str`.
  - Cuando el usuario abandona la pantalla de Inicio hacia Ajustes, el texto actual del `TextField` se respalda en `self._home_draft_input`.
  - Al regresar a Inicio, `build_home_view` se inicializa inyectando `value=self._home_draft_input`, asegurando cero pérdida de datos.
- **Refresco Atómico en Descargas Activas (`RF-03`, `CL-02`)**:
  - Al conmutar el idioma, `FletView` identifica si `self.active_progress` existe. Si hay una descarga en curso, recalcula inmediatamente la etiqueta de fase (`DownloadPhase`) invocando `resolve_i18n_message` con la clave correspondiente (ej. `phase.downloading` / `phase.converting`) y actualiza el control en pantalla de forma sincrónica con `page.update()`.

---

## 6. Decisiones Técnicas Justificadas y Alternativas Descartadas

### 1. Formato de Persistencia: Archivo Plano `settings.json` con Escritura Atómica
- **Decisión adoptada**: Guardar la configuración en un archivo JSON en la raíz de Coda (`settings.json`), aplicando reemplazo atómico mediante archivo temporal `.tmp`.
- **Justificación**: Mantiene el stack mínimo estricto (Regla 1 de la Constitución), no requiere drivers ni binarios externos, es humanamente legible y compatible con las pruebas unitarias. La técnica de renombrado atómico previene archivos corruptos ante cierres repentinos (CL-04).
- **Alternativas descartadas**:
  - *Base de datos SQLite o Shelve*: Descartada por sobrecomplejidad arquitectónica y peso innecesario para gestionar únicamente dos parámetros de usuario.
  - *Registro del sistema (Windows Registry) o directorios ocultos del SO*: Descartada por violar la portabilidad y la transparencia para el usuario.

### 2. Motor de Internacionalización: Catálogo de Diccionarios Python Puros
- **Decisión adoptada**: Implementar `utils/i18n.py` con diccionarios inmutables tipados y resolución jerárquica por claves de puntos (`"settings.theme.title"`).
- **Justificación**: Tiempo de respuesta < 150 ms (RNF-01), cero dependencias de terceros, soporte nativo de interpolación y ejecución inmediata en memoria tanto para la interfaz gráfica como para la terminal CLI.
- **Alternativas descartadas**:
  - *GNU gettext / Babel*: Descartada por requerir compilación de binarios `.mo`, archivos `.po` y herramientas externas que rompen la simplicidad del proyecto y aumentan la fricción de pruebas.

### 3. Conmutación en Caliente: Mutación Reactiva sin Reinicio de Ventana
- **Decisión adoptada**: Al cambiar tema o idioma, `FletView` actualiza las propiedades del `ft.Page` (`page.theme_mode`, paleta activa y textos de controles en el árbol) y llama a `page.update()`.
- **Justificación**: Garantiza que el hilo daemon de descargas (`CodaQueueDispatcher`) continúe transfiriendo bloques de audio sin interrupción (RNF-02, CL-01), conservando la cola FIFO intacta.
- **Alternativas descartadas**:
  - *Destrucción completa y reinicialización (`page.clean()`)*: Descartada porque aborta o resetea componentes enlazados, provocando parpadeo visual y pérdida del estado de renderizado de la descarga activa.

### 4. Tolerancia a Fallos de Almacenamiento: Fallback en Memoria con Aviso
- **Decisión adoptada**: Si el disco se encuentra lleno o protegido contra escritura, se capturan las excepciones de I/O, se conservan los cambios en memoria para la sesión activa, se anota en `app.log` y se notifica con un aviso flotante.
- **Justificación**: Permite al usuario continuar usando la aplicación con su tema e idioma preferidos sin que la aplicación se congele o muestre un diálogo de bloqueo insalvable.
- **Alternativas descartadas**:
  - *Reversión forzosa con modal de error*: Descartada por degradar severamente la experiencia de usuario en entornos portables (ej. ejecución desde un medio USB de solo lectura).

---

## 7. Estrategia de Pruebas Automatizadas con `flet[test]` y Mocks Headless

En conformidad estricta con la **Regla 4 de la Constitución** (*«Tests sin instalar nada extra: mocks/fakes con la biblioteca estándar y pytest al 100%»*), las pruebas se diseñan para ejecutarse en entornos de integración continua sin servidor gráfico físico.

### 7.1 Módulos Puros (`tests/test_settings_pure.py` y `tests/test_i18n_pure.py`)
- **Determinismo con parámetro `hoy`**: Se inyecta una fecha fija (`datetime(2026, 11, 22, 15, 30, 0)`) para comprobar:
  - Creación de configuración base.
  - Validación de valores correctos (`"dark"`, `"light"`, `"es"`, `"en"`).
  - Saneamiento ante datos corruptos o tipos de datos erróneos.
  - Formato determinista de marcas de actualización en ambos idiomas.
- **Pruebas de I/O simuladas**: Uso de `tmp_path` de `pytest` y simulación de errores de permisos (`mock.patch("builtins.open", side_effect=PermissionError)`) para verificar la degradación en memoria.
- **Pruebas de internacionalización**:
  - Integridad del catálogo (comprobar que todas las claves existentes en `"es"` existan en `"en"`).
  - Comportamiento de fallback (si falta una clave en inglés, devuelve la de español sin fallar).
  - Interpolación de variables numéricas y cadenas.

### 7.2 Vista Flet y Contratos Gráficos (`tests/test_settings_view.py`)
- Empleo del patrón `MockPage` existente en `tests/test_flet_view.py` y validación headless de controles:
  - **Construcción del layout**: Verificar presencia de tarjetas de Modo Oscuro, Modo Claro, Español, Inglés y botón de restablecer.
  - **Interacciones de selección**: Simular eventos `on_click` en las tarjetas de tema e idioma y verificar que se invoque el método correspondiente en el controlador sin lanzar excepciones.
  - **Ciclo de vida del modal**: Verificar que pulsar «Restablecer» abra el `AlertDialog`, comprobar que pulsar «Cancelar» cierre el diálogo sin modificar el estado, y comprobar que pulsar «Restablecer» invoque el reseteo.
  - **Preservación de formularios**: Verificar que al alternar entre `build_home_view` y `build_settings_view` el valor del `TextField` de búsqueda/URL se mantenga intacto.

### 7.3 Pruebas de Terminal y Argumentos (`tests/test_cli_settings.py`)
- Comprobar que al invocar el parser de argumentos con configuración en inglés, la descripción de `--help` y las opciones se generen en inglés.
- Comprobar que en entornos sin TTY (`sys.stdout.isatty() == False`), los textos se emitan planos y traducidos sin caracteres de escape corruptos.

---

## 8. Matriz Integral de Trazabilidad de Requisitos

| Requisito / Caso Límite | Componente / Función Responsable | Estrategia de Verificación |
| :--- | :--- | :--- |
| **RF-01** (Navegación Ajustes) | `sidebar.py`, `settings_view.py` | Prueba de renderizado de pestaña y cambio de sección en `test_settings_view.py`. |
| **RF-02** (Conmutación de Tema) | `settings_view.py`, `theme.py`, `flet_view.py` | Prueba de cambio en caliente de `page.theme_mode` y tokens cromáticos. |
| **RF-03** (Idioma en GUI en caliente) | `settings_view.py`, `i18n.py`, `flet_view.py` | Prueba de actualización inmediata de textos y traducción atómica de descarga activa. |
| **RF-04** (Idioma en Terminal y `--help`)| `terminal_view.py`, `cli.py`, `i18n.py` | Prueba de salida de consola en inglés y verificación de strings de `parse_arguments()`. |
| **RF-05** (Persistencia Atómica) | `settings_manager.py` (`GuardarConfiguracionAtomica`) | Prueba con archivo temporal y verificación de integridad de `settings.json`. |
| **RF-06** (Restablecer con Modal) | `settings_view.py` (`AlertDialog`), `flet_view.py` | Prueba de apertura, cancelación y confirmación del modal con emisión de SnackBar. |
| **RF-07** (Resiliencia y Fallback) | `settings_manager.py`, `flet_view.py` | Prueba de degradación en memoria con mock de fallo de disco y regeneración limpia. |
| **RF-08** (Preservación de Formularios)| `flet_view.py`, `home_view.py` | Prueba de navegación cruzada conservando el valor de entrada del usuario. |
| **RNF-01** (Latencia < 150 ms) | Arquitectura reactiva en memoria | Medición de tiempo de conmutación en prueba unitaria de vista. |
| **RNF-02** (Aislamiento de Descargas) | `GUIController` / hilo daemon desacoplado | Prueba de concurrencia verificando que la descarga no se detiene al conmutar ajustes. |
| **RNF-03** (Contraste >= 4.5:1) | `theme.py` (Tokens de Modo Claro y Oscuro) | Verificación algorítmica de luminosidad y contraste de colores en `test_theme.py`. |
| **RNF-04** (Integridad atómica) | `settings_manager.py` (`os.replace`) | Prueba de interrupción simulada asegurando que no queden archivos a tamaño cero. |
| **RNF-05** (Codificación en Consola) | `terminal_view.py` (`utf-8` reconfigure) | Prueba de renderizado con caracteres especiales en español e inglés sin error. |
| **CL-01** (Tema durante descarga) | `downloads_view.py`, `flet_view.py` | Prueba de conmutación durante estado activo conservando porcentaje. |
| **CL-02** (Idioma durante descarga) | `downloads_view.py` (Refresco atómico) | Verificación de traducción instantánea de la fase activa sin esperar nuevo evento. |
| **CL-03** (Permisos/Disco lleno) | `settings_manager.py` (Captura EACCES/ENOSPC) | Prueba unitaria con mock de fallo de escritura validando aviso flotante. |
| **CL-04** (Cierre abrupto) | Reemplazo atómico `.tmp` -> `.json` | Verificación de no corrupción del archivo destino original. |
| **CL-05** (Valores adulterados) | `validate_and_normalize_settings` | Prueba inyectando claves inválidas y comprobando corrección a valores base. |
| **CL-06** (Retención de URL/Texto) | `flet_view.py` (`_home_draft_input`) | Prueba de preservación de estado de formulario en `test_settings_view.py`. |
| **CL-07** (Terminal sin TTY) | `terminal_view.py` | Prueba con redirección a buffer en memoria sin secuencias de escape rotas. |
| **CL-08** (Playlists al cambiar idioma)| `downloads_view.py`, `GUIController` | Prueba de actualización de canciones subsiguientes de la cola en el nuevo idioma. |
