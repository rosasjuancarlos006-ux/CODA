# Especificación de Requisitos — Ajustes (Tema e Idioma)

## Contexto y Objetivo

Coda cuenta con una arquitectura desacoplada basada en el patrón Modelo-Vista-Controlador (MVC), proporcionando capacidades para buscar, configurar y descargar canciones o listas de reproducción desde YouTube y YouTube Music con metadatos y carátulas integradas. Actualmente, la interfaz gráfica opera bajo una única paleta visual oscura y presenta todos sus textos, menús y mensajes exclusivamente en español, sin ofrecer un mecanismo interactivo para que los usuarios adapten la experiencia visual o lingüística a sus preferencias personales.

El objetivo de esta funcionalidad es incorporar una nueva sección interactiva de **«Ajustes»** en la interfaz gráfica que permita personalizar de forma sencilla, persistente y en tiempo real tanto la apariencia visual (**Modo Oscuro / Modo Claro**) como el idioma de la aplicación (**Español / Inglés**). El cambio de idioma tiene un alcance híbrido, viéndose reflejado en las comunicaciones dirigidas al usuario en la interfaz gráfica y en la interfaz de terminal interactiva y por línea de comandos (incluyendo banners, tablas, prompts y mensajes de ayuda). La conmutación de ajustes opera en caliente y de manera no invasiva, garantizando la continuidad de descargas activas, la sincronización atómica de textos en curso y una política de tolerancia a fallos ante contingencias de almacenamiento.

---

## Gobernanza y Enmiendas Constitucionales

Para garantizar la viabilidad y legalidad de esta funcionalidad frente a las reglas fundamentales del proyecto, se tramitan formalmente dos enmiendas de gobernanza sobre la Constitución de Coda (`docs/constitution.md`):

1. **Enmienda a la Regla 5 («Los archivos del usuario son sagrados»)**: Se autoriza explícitamente a Coda a leer y escribir un archivo de configuración local de usuario (`settings.json`) en la raíz del entorno de ejecución, manteniendo la prohibición absoluta de modificar, leer o eliminar cualquier otro archivo fuera de `downloads/`, `app.log` y el mencionado archivo de configuración.
2. **Enmienda a la Regla 6 («Español al usuario, inglés al código»)**: Se amplía la regla para autorizar la internacionalización (i18n) de la interfaz de usuario. El idioma predeterminado del sistema se mantiene en **Español**, pero se autoriza la presentación de menús, pantallas, tablas, diálogos y mensajes de consola en **Inglés** cuando el usuario así lo configure en sus ajustes. La documentación interna del código, nombres de variables y registros técnicos de diagnóstico en `app.log` continúan redactándose estrictamente en inglés.

---

## Usuarios

- **Usuario con fatiga visual o entornos de luz variable**: Necesita alternar entre un modo oscuro confortable para ambientes tenues y un modo claro de alta legibilidad para jornadas diurnas o espacios muy iluminados, evitando reflejos molestos.
- **Usuario angloparlante o bilingüe**: Prefiere operar herramientas de software en inglés y requiere que las etiquetas, botones, diálogos, estados de descarga, opciones de ayuda y notificaciones se presenten de manera natural en su lengua de preferencia.
- **Usuario de consola y entorno híbrido**: Configura sus preferencias visualmente a través de la ventana de escritorio pero realiza descargas frecuentes mediante la terminal interactiva o comandos directos, esperando consistencia en el idioma de respuesta.
- **Usuario con almacenamiento restringido**: Ejecuta la aplicación en dispositivos o directorios con permisos estrictos o espacio limitado, requiriendo que la aplicación no se bloquee ni pierda operatividad si la configuración no puede escribirse en disco.

---

## Historias de Usuario

### HU-01: Acceso centralizado a la sección de Ajustes
- **Como** usuario de la aplicación,
- **Quiero** acceder a una vista de «Ajustes» claramente identificable desde el menú de navegación principal,
- **Para** consultar y modificar mis preferencias de apariencia e idioma en cualquier momento.

### HU-02: Conmutación inmediata entre Modo Oscuro y Modo Claro
- **Como** usuario que interactúa con la interfaz gráfica en distintas condiciones de iluminación ambiental,
- **Quiero** alternar entre Modo Oscuro y Modo Claro mediante controles visuales claros e intuitivos,
- **Para** adaptar la paleta de colores a mi entorno de trabajo de forma instantánea sin reiniciar la aplicación ni interrumpir descargas activas.

### HU-03: Cambio dinámico y atómico de idioma en la interfaz gráfica
- **Como** usuario angloparlante o bilingüe,
- **Quiero** cambiar el idioma de la interfaz gráfica a inglés (o retornar a español) con efecto inmediato,
- **Para** visualizar menús, botones, estados de descarga dinámicos y diálogos modales en mi idioma preferido sin incongruencias de textos bilingües en pantalla.

### HU-04: Coherencia lingüística en la consola de comandos y ayuda
- **Como** usuario que utiliza la línea de comandos de Coda,
- **Quiero** que los mensajes, tablas informativas, prompts interactivos y la descripción de comandos de ayuda (`--help`) reflejen el idioma guardado,
- **Para** mantener una experiencia coherente y comprensible sin importar la interfaz utilizada.

### HU-05: Persistencia atómica de preferencias
- **Como** usuario habitual de Coda,
- **Quiero** que mis elecciones de tema e idioma se guarden localmente y se restauren al reiniciar la aplicación,
- **Para** no tener que reconfigurar mi entorno en cada sesión de uso.

### HU-06: Restablecimiento seguro a valores de fábrica
- **Como** usuario que ha personalizado la aplicación pero desea volver al estado base original,
- **Quiero** contar con un botón para restablecer los valores de fábrica con un diálogo modal de confirmación,
- **Para** regresar a los valores estándar (Modo Oscuro y Español) de forma segura y evitar clics accidentales.

### HU-07: Resiliencia ante fallos de almacenamiento local
- **Como** usuario que ejecuta la aplicación en un sistema con permisos de solo lectura o disco saturado,
- **Quiero** que la aplicación continúe funcionando en memoria y me informe amigablemente de la situación,
- **Para** disfrutar de mis ajustes durante la sesión actual sin que la aplicación se cierre abruptamente.

### HU-08: Preservación del estado de navegación
- **Como** usuario que está configurando una descarga en la pantalla de Inicio,
- **Quiero** poder ir a la sección de Ajustes a cambiar el tema o idioma y regresar a Inicio sin perder el enlace o término que había ingresado,
- **Para** mantener la fluidez de mi flujo de trabajo sin reescribir datos.

---

## Requisitos Funcionales (RF)

### RF-01: Navegación y estructura de la sección de Ajustes
- **Descripción**: La interfaz gráfica debe incorporar un nuevo punto de acceso en su menú principal para visualizar la sección de Ajustes sin afectar el estado de otras pantallas.
- **Criterios de Aceptación (EARS)**:
  - *El sistema debe* proveer una opción de acceso denominada «Ajustes» en la barra de navegación principal con su respectivo icono representativo.
  - *Cuando* el usuario seleccione «Ajustes», *el sistema debe* desplegar la vista de configuración sin interrumpir las descargas en curso ni resetear el estado de la cola.
  - *El sistema debe* estructurar la sección de Ajustes en dos bloques conceptuales visibles: **Apariencia** e **Idioma**, acompañados de un botón para **Restablecer valores predeterminados**.

### RF-02: Conmutación de tema visual mediante botones segmentados / tarjetas interactivas
- **Descripción**: La interfaz gráfica debe permitir conmutar en caliente entre un tema oscuro y un tema claro utilizando componentes visuales expresivos con iconos.
- **Criterios de Aceptación (EARS)**:
  - *El sistema debe* presentar controles de selección exclusiva diseñados como botones segmentados o tarjetas interactivas con icono ilustrativo (ej. sol para Modo Claro y luna para Modo Oscuro).
  - *El sistema debe* resaltar visualmente mediante un contorno o relleno de acento la opción de tema actualmente activa.
  - *Cuando* el usuario seleccione una opción de tema diferente a la activa, *el sistema debe* aplicar la nueva paleta de colores de forma inmediata en todas las pantallas y controles sin requerir confirmación ni reinicio.
  - *Mientras* existan descargas en progreso o canciones en la cola, *el sistema debe* mantener activas las transferencias y adaptar el estilo visual de los componentes de progreso sin reiniciar contadores.

### RF-03: Selección de idioma en la interfaz gráfica con refresco atómico
- **Descripción**: La interfaz gráfica debe permitir cambiar el idioma en caliente entre Español e Inglés, actualizando simultáneamente textos estáticos y dinámicos.
- **Criterios de Aceptación (EARS)**:
  - *El sistema debe* presentar controles de selección exclusiva con iconos/distintivos para «Español» e «Inglés».
  - *El sistema debe* indicar visualmente el idioma actualmente activo.
  - *Cuando* el usuario elija un nuevo idioma, *el sistema debe* actualizar instantáneamente todos los textos estáticos de la interfaz (menú de navegación, encabezados, botones, etiquetas, tarjetas informativas y mensajes modales).
  - *Cuando* el usuario elija un nuevo idioma existiendo una descarga activa en curso, *el sistema debe* traducir de forma atómica e inmediata el texto del estado de la descarga en pantalla (ej. «Descargando audio...» a «Downloading audio...»), garantizando que el 100% de la interfaz se muestre en un único idioma sin esperar al siguiente evento del motor.

### RF-04: Internacionalización de la interfaz de terminal (Alcance Híbrido)
- **Descripción**: La preferencia de idioma definida debe aplicarse a todas las interacciones con el usuario por línea de comandos y consolas interactivas.
- **Criterios de Aceptación (EARS)**:
  - *Cuando* el usuario inicie una sesión interactiva por terminal o invoque Coda directamente mediante argumentos de consola, *el sistema debe* cargar la preferencia de idioma guardada.
  - *Si* el idioma guardado es Inglés, *el sistema debe* emitir los banners informativos, encabezados de tablas, prompts de selección interactiva, avisos de progreso y la descripción de argumentos del comando de ayuda (`--help`) en inglés.
  - *Si* el idioma guardado es Español, *el sistema debe* emitir las comunicaciones de la terminal y la ayuda en español.
  - *El sistema debe* mantener invariables en idioma inglés los registros técnicos de diagnóstico que se escriben en el archivo `app.log`.

### RF-05: Persistencia atómica de preferencias de usuario
- **Descripción**: Los ajustes de apariencia e idioma deben guardarse de forma duradera en un archivo local de configuración.
- **Criterios de Aceptación (EARS)**:
  - *Cuando* el usuario modifique el tema o el idioma, *el sistema debe* persistir los nuevos valores de forma inmediata en el archivo local de configuración `settings.json`.
  - *El sistema debe* ejecutar la escritura en disco mediante una operación atómica (escritura en archivo temporal y reemplazo atómico) para evitar archivos truncados o corruptos ante cierres abruptos o caídas de tensión.
  - *Cuando* la aplicación inicie (sea en modo gráfico o por terminal), *el sistema debe* leer la configuración persistida y aplicarla antes de proyectar cualquier vista o mensaje al usuario.

### RF-06: Restablecimiento seguro a valores de fábrica
- **Descripción**: Debe proporcionarse una acción para volver a la configuración original mediante un diálogo modal explicativo.
- **Criterios de Aceptación (EARS)**:
  - *El sistema debe* ofrecer un botón de acción visible «Restablecer valores predeterminados».
  - *Cuando* el usuario active dicho botón, *el sistema debe* presentar un diálogo modal centrado con los botones de acción explícitos **«Restablecer»** y **«Cancelar»**.
  - *Cuando* el usuario confirme pulsando «Restablecer», *el sistema debe* fijar el tema en Modo Oscuro y el idioma en Español, persistir dichos valores en disco, refrescar en caliente la interfaz y emitir un aviso flotante (toast/banner) indicando *«Ajustes restaurados a valores predeterminados»*.
  - *Si* el usuario pulsa «Cancelar» o cierra el modal, *el sistema debe* descartar la acción y conservar intactas las preferencias actuales.

### RF-07: Resiliencia ante contingencias de almacenamiento
- **Descripción**: La aplicación debe recuperarse transparentemente ante ausencia de configuración, datos dañados, permisos restringidos o falta de espacio en disco.
- **Criterios de Aceptación (EARS)**:
  - *Si* el archivo de configuración no existe (primer inicio del sistema), *entonces el sistema debe* adoptar Modo Oscuro y Español como valores base y crear automáticamente el archivo de configuración.
  - *Si* el archivo de configuración existe pero contiene sintaxis corrupta, truncada o valores desconocidos, *entonces el sistema debe* aplicar los valores base (Modo Oscuro y Español), regenerar un archivo limpio de manera silenciosa y registrar una advertencia de diagnóstico en `app.log`.
  - *Si* el sistema no puede escribir en el medio de almacenamiento debido a permisos de solo lectura (EACCES/EPERM) o falta de espacio en disco (ENOSPC), *entonces el sistema debe* mantener activos los cambios seleccionados en memoria durante la sesión en curso, emitir un aviso flotante informativo advirtiendo que los cambios no se guardaron en disco y registrar la excepción en `app.log`.

### RF-08: Preservación de estado de formularios al navegar
- **Descripción**: El cambio de vista entre pantallas y Ajustes no debe destruir los datos temporales del usuario.
- **Criterios de Aceptación (EARS)**:
  - *Si* el usuario tiene un enlace ingresado en el campo de texto de Inicio o un término en Búsqueda y navega a la sección de Ajustes, *entonces el sistema debe* preservar íntegramente el contenido escrito al regresar a la pantalla anterior, independientemente de que se haya modificado el tema o el idioma.

---

## Requisitos No Funcionales (RNF)

- **RNF-01: Tiempo de respuesta en caliente**: La conmutación de tema y la actualización sincrónica de todos los textos de la interfaz deben completarse en un tiempo imperceptible inferior a 150 milisegundos, garantizando una transición visual suave.
- **RNF-02: Aislamiento del hilo de descargas**: La re-renderización de componentes visuales, el refresco de traducciones y las operaciones de guardado en disco no deben interrumpir, bloquear ni degradar las tareas de descarga o transcodificación en segundo plano.
- **RNF-03: Ergonomía visual y contraste**:
  - El **Modo Oscuro** debe mantener absoluta fidelidad con la paleta sobria existente de Coda.
  - El **Modo Claro** debe implementar una superficie base de tonalidad neutra/marfil suave (evitando blancos puros deslumbrantes #FFFFFF en fondos extensos) con texto de alto contraste que cumpla estrictamente con un ratio mínimo de 4.5:1 respecto al fondo, conforme a las pautas de accesibilidad.
- **RNF-04: Robustez e integridad de datos**: El guardado atómico de preferencias debe garantizar que bajo ningún escenario de corte o fallo de proceso el archivo de configuración quede en estado irrecuperable o de tamaño cero.
- **RNF-05: Codificación de caracteres en consola**: En la interfaz de terminal, la emisión de textos en español (acentos, signos de apertura `¿`, `¡`) e inglés debe manejar adecuadamente la codificación UTF-8, garantizando que en terminales con páginas de código heredadas de Windows no se produzcan excepciones ni caracteres corrompidos.

---

## Casos Límite

- **CL-01: Conmutación de tema en plena descarga de audio**: Al cambiar de tema mientras se descargan o procesan pistas, los componentes de progreso adaptan su colorimetría sin reiniciar las barras ni perder los datos acumulados de porcentaje, velocidad o tiempo restante.
- **CL-02: Conmutación de idioma durante eventos de progreso activos**: Al cambiar de idioma mientras se procesa una pista, el estado actual en pantalla se traduce de inmediato atómicamente, y los eventos subsiguientes del motor continúan emitiéndose en el nuevo idioma de manera transparente.
- **CL-03: Almacenamiento de solo lectura o disco lleno**: Ante la imposibilidad física de escribir en disco, el sistema no bloquea la interfaz; aplica el tema e idioma en caliente en memoria para la sesión activa, informa al usuario con un aviso sutil y documenta el incidente en `app.log`.
- **CL-04: Interrupción abrupta durante la escritura**: Si la máquina se apaga o el proceso se termina forzadamente durante la persistencia, la técnica de reemplazo atómico asegura que el archivo anterior quede íntegro o el nuevo se consolide por completo.
- **CL-05: Valores arbitrarios o adulteración manual de la configuración**: Si un usuario edita manualmente el archivo de configuración e introduce valores no contemplados (ej. `"theme": "neon"` o `"lang": "fr"`), el sistema descarta los campos inválidos, asigna los valores por defecto seguros y regenera el archivo.
- **CL-06: Preservación de entradas de usuario en Inicio/Búsqueda**: Navegar hacia Ajustes para cambiar la configuración visual o lingüística y retornar a la pantalla original no borra el texto que el usuario tenía escrito en los campos de entrada.
- **CL-07: Invocación de consola sin TTY (Pipes / Redirección)**: Si Coda se ejecuta redireccionando su salida estándar (`python main.py "url" > out.txt`), el sistema lee el idioma guardado y emite los mensajes en dicho idioma en formato de texto plano sin códigos de escape ANSI desordenados.
- **CL-08: Descargas de listas de reproducción (Playlists) al cambiar de idioma**: Si el usuario cambia el idioma a mitad de una descarga secuencial de una lista, la canción activa actualiza su etiqueta inmediatamente, y las canciones subsiguientes de la cola proyectan sus estados y resúmenes finales en el nuevo idioma.

---

## Fuera de Alcance

- Modificación de la carpeta o directorio de descargas desde la sección de Ajustes (continúa gestionándose en la ubicación estándar `downloads/`).
- Selección de formatos de audio preferidos o calidades de tasa de bits globales fijas desde Ajustes (estos parámetros continúan seleccionándose por elemento en la pantalla de opciones de cada descarga).
- Gestión de proxies de red, límites de velocidad de descarga o puertos de red.
- Temas cromáticos adicionales o personalización libre de colores (esta versión contempla estrictamente Modo Oscuro y Modo Claro).
- Idiomas adicionales más allá de Español e Inglés.
- Conmutador interactivo de tema visual por consola de comandos (la terminal adopta la paleta de colores de la propia consola del sistema).
- Detección automática del tema o idioma del sistema operativo.

---

## Criterios de Finalización (Definition of Done)

1. Se han redactado y aprobado formalmente las enmiendas a las Reglas 5 y 6 en `docs/constitution.md` y documentado su justificación en `MEMORY.md`.
2. La sección de **«Ajustes»** es accesible e interactiva desde la barra de navegación principal de la interfaz gráfica.
3. El selector de **Tema** mediante tarjetas/botones conmutables aplica Modo Oscuro y Modo Claro en caliente, refrescando toda la interfaz sin recargar ni interrumpir tareas activas.
4. El selector de **Idioma** actualiza instantáneamente todos los textos estáticos y traduce de forma atómica el estado de las descargas en curso entre Español e Inglés sin requerir el reinicio de la aplicación.
5. Las interacciones por **terminal** (sesión interactiva, argumentos directos y `--help`) leen y proyectan sus mensajes al usuario en el idioma guardado.
6. El botón **«Restablecer valores predeterminados»** presenta un diálogo modal con opciones «Restablecer» y «Cancelar», devolviendo la configuración a Modo Oscuro y Español previa confirmación y emitiendo un aviso flotante.
7. Las preferencias se guardan de forma persistente y atómica en `settings.json`, restaurándose fielmente al iniciar una nueva sesión de la aplicación.
8. Ante contingencias de disco (solo lectura, disco lleno, archivo corrupto o inexistente), el sistema responde de forma resiliente sin colapsar ni arrojar excepciones no controladas.
9. Se preserva el contenido de los campos de texto al navegar entre pantallas y la vista de Ajustes.
10. La suite de pruebas automatizadas en memoria valida el contrato de vista, la persistencia, las traducciones y los casos límite de error al 100%.

---

## Dudas Abiertas [NECESITA ACLARACIÓN]

*No existen dudas abiertas pendientes. Todas las ambigüedades, contradicciones, casos límite y conflictos constitucionales han sido formalmente analizados, aclarados y resueltos en esta especificación.*
