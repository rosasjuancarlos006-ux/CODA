import logging
import os
import platform
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
import flet as ft

import config
from core.events import DownloadPhase, ProgressEvent
from core.queue_manager import QueueItem, QueueItemStatus
from ui.gui.theme import (
    get_theme_palette,
    RADIUS_CONTAINER,
    RADIUS_BUTTON,
    RADIUS_BADGE,
    TITLE_SIZE,
    SUBTITLE_SIZE,
    META_SIZE,
)
from utils.i18n import resolve_i18n_message

logger = logging.getLogger(__name__)

PHASE_LABELS_ES = {
    DownloadPhase.PREPARING: "Preparación",
    DownloadPhase.DOWNLOADING: "Transferencia",
    DownloadPhase.CONVERTING: "Conversión",
    DownloadPhase.METADATA: "Metadatos",
    DownloadPhase.COMPLETED: "Completado",
    DownloadPhase.ERROR: "Error",
}

PHASE_LABELS_EN = {
    DownloadPhase.PREPARING: "Preparing",
    DownloadPhase.DOWNLOADING: "Down" + "loading",
    DownloadPhase.CONVERTING: "Converting",
    DownloadPhase.METADATA: "Metadata",
    DownloadPhase.COMPLETED: "Completed",
    DownloadPhase.ERROR: "Error",
}

PHASE_LABELS = PHASE_LABELS_ES


def get_localized_phase_description(phase: DownloadPhase, lang: str = "es") -> str:
    """Retorna la descripción localizada de la fase de descarga en español o inglés."""
    if lang == "en":
        return PHASE_LABELS_EN.get(phase, "Processing")
    return PHASE_LABELS_ES.get(phase, "Procesando")


def _format_speed(bytes_per_sec: Optional[float]) -> str:
    """Formatea la velocidad de descarga a una representación legible."""
    if bytes_per_sec is None or bytes_per_sec <= 0:
        return "-- KB/s"
    if bytes_per_sec >= 1024 * 1024:
        return f"{bytes_per_sec / (1024 * 1024):.1f} MB/s"
    return f"{bytes_per_sec / 1024:.1f} KB/s"


def _format_eta(seconds: Optional[int]) -> str:
    """Formatea el tiempo restante estimado."""
    if seconds is None or seconds < 0:
        return "-- seg"
    if seconds >= 60:
        mins = seconds // 60
        secs = seconds % 60
        return f"{mins:02d}:{secs:02d}"
    return f"{seconds}s"


def _open_downloads_folder(folder_path: Optional[Path] = None) -> None:
    """Abre la carpeta de descargas en el explorador del sistema operativo de manera segura."""
    target = folder_path or config.DOWNLOADS_DIR
    target.mkdir(parents=True, exist_ok=True)
    try:
        if platform.system() == "Windows":
            os.startfile(str(target))
        elif platform.system() == "Darwin":
            os.system(f'open "{target}"')
        else:
            os.system(f'xdg-open "{target}"')
    except Exception as e:
        logger.error(f"Error abriendo explorador de archivos en {target}: {e}")


def _build_step_indicator(has_active: bool, is_completed: bool = False, lang: str = "es", palette: Optional[Dict[str, Any]] = None) -> ft.Container:
    """Construye el indicador visual de pasos: Conexión lista → Descargando → Guardar archivo."""
    pal = palette or get_theme_palette("dark")
    step1_color = pal["accent"]
    step2_color = pal["accent"] if (has_active or is_completed) else pal["text_muted"]
    step3_color = pal["accent"] if is_completed else pal["text_muted"]

    txt_step1 = "Ready connection" if lang == "en" else "Conexión lista"
    txt_step2 = "Downloading" if lang == "en" else "Descargando"
    txt_step3 = "Save file" if lang == "en" else "Guardar archivo"

    return ft.Container(
        content=ft.Row(
            controls=[
                ft.Row(
                    controls=[
                        ft.Icon(ft.Icons.CHECK_CIRCLE_ROUNDED, size=15, color=step1_color),
                        ft.Text(txt_step1, size=11, color=pal["text_primary"], weight=ft.FontWeight.W_500),
                    ],
                    spacing=4,
                ),
                ft.Icon(ft.Icons.ARROW_FORWARD_IOS_ROUNDED, size=11, color=pal["text_muted"]),
                ft.Row(
                    controls=[
                        ft.Icon(
                            ft.Icons.CHECK_CIRCLE_ROUNDED if is_completed else (
                                ft.Icons.DOWNLOAD_ROUNDED if has_active else ft.Icons.RADIO_BUTTON_UNCHECKED_ROUNDED
                            ),
                            size=15,
                            color=step2_color,
                        ),
                        ft.Text(
                            txt_step2,
                            size=11,
                            color=pal["text_primary"] if (has_active or is_completed) else pal["text_muted"],
                            weight=ft.FontWeight.W_500,
                        ),
                    ],
                    spacing=4,
                ),
                ft.Icon(ft.Icons.ARROW_FORWARD_IOS_ROUNDED, size=11, color=pal["text_muted"]),
                ft.Row(
                    controls=[
                        ft.Icon(
                            ft.Icons.CHECK_CIRCLE_ROUNDED if is_completed else ft.Icons.SAVE_ALT_ROUNDED,
                            size=15,
                            color=step3_color,
                        ),
                        ft.Text(
                            txt_step3,
                            size=11,
                            color=pal["text_primary"] if is_completed else pal["text_muted"],
                            weight=ft.FontWeight.W_500,
                        ),
                    ],
                    spacing=4,
                ),
            ],
            alignment=ft.MainAxisAlignment.START,
            spacing=10,
        ),
        bgcolor=pal["surface"],
        border=ft.Border.all(1, pal["border"]),
        border_radius=ft.BorderRadius.all(RADIUS_CONTAINER),
        padding=ft.Padding.symmetric(horizontal=14, vertical=10),
    )


def _build_active_card(
    item: QueueItem,
    event: Optional[ProgressEvent],
    on_cancel: Optional[Callable[[str], None]] = None,
    lang: str = "es",
    palette: Optional[Dict[str, Any]] = None,
) -> ft.Container:
    """Construye la tarjeta de monitoreo de la tarea activa con soporte de degradación."""
    pal = palette or get_theme_palette("dark")
    title = item.title or (event.item_title if event else ("Active download" if lang == "en" else "Descarga activa"))
    format_name = (item.audio_format or "mp3").upper()
    platform_name = "YouTube Music" if item.platform == "youtube_music" else "YouTube"

    phase = event.phase if event else DownloadPhase.PREPARING
    phase_label = get_localized_phase_description(phase, lang)

    pct = event.percentage if event else None
    speed_str = _format_speed(event.speed_bytes_sec if event else None)
    eta_str = _format_eta(event.eta_seconds if event else None)

    txt_cancel = "Cancel" if lang == "en" else "Cancelar"
    txt_progress = "Transfer progress" if lang == "en" else "Progreso de transferencia"
    txt_speed = "Speed:" if lang == "en" else "Velocidad:"
    txt_remaining = "Remaining:" if lang == "en" else "Restante:"
    txt_saving = f"Saving to {config.DOWNLOADS_DIR.name}/" if lang == "en" else f"Guardando en {config.DOWNLOADS_DIR.name}/"

    # 1. Cabecera de la tarjeta: Título, insignias y botón Cancelar
    header_row = ft.Row(
        controls=[
            ft.Container(
                content=ft.Icon(ft.Icons.DOWNLOAD_ROUNDED, color=pal["accent"], size=24),
                bgcolor=ft.Colors.with_opacity(0.12, pal["accent"]),
                border_radius=ft.BorderRadius.all(RADIUS_BUTTON),
                width=46,
                height=46,
                alignment=ft.Alignment.CENTER,
            ),
            ft.Column(
                controls=[
                    ft.Text(title, size=15, weight=ft.FontWeight.BOLD, color=pal["text_primary"], max_lines=1),
                    ft.Row(
                        controls=[
                            ft.Container(
                                content=ft.Text(phase_label, size=10, weight=ft.FontWeight.BOLD, color=pal["text_primary"]),
                                bgcolor=pal["accent"],
                                border_radius=ft.BorderRadius.all(RADIUS_BADGE),
                                padding=ft.Padding.symmetric(horizontal=6, vertical=2),
                            ),
                            ft.Text(f"{format_name} · {platform_name}", size=11, color=pal["text_muted"]),
                        ],
                        spacing=8,
                    ),
                ],
                spacing=4,
                expand=True,
            ),
            ft.Container(
                key=f"cancel_active_btn_{item.item_id}",
                data="cancel_active_btn",
                content=ft.Row(
                    controls=[
                        ft.Icon(ft.Icons.STOP_ROUNDED, size=14, color=pal["text_muted"]),
                        ft.Text(txt_cancel, size=11, weight=ft.FontWeight.W_500, color=pal["text_muted"]),
                    ],
                    spacing=4,
                ),
                bgcolor=ft.Colors.TRANSPARENT,
                border=ft.Border.all(1, pal["border"]),
                border_radius=ft.BorderRadius.all(RADIUS_BUTTON),
                padding=ft.Padding.symmetric(horizontal=10, vertical=6),
                ink=True,
                on_click=lambda _: on_cancel(item.item_id) if on_cancel else None,
            ),
        ],
        spacing=12,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    # 2. Barra de progreso
    pb_val = (pct / 100.0) if pct is not None else None
    progress_bar = ft.ProgressBar(
        value=pb_val,
        color=pal["accent"],
        bgcolor=ft.Colors.with_opacity(0.1, pal["text_primary"]),
        border_radius=ft.BorderRadius.all(RADIUS_BADGE),
        height=8,
    )

    pct_display = f"{pct:.1f}%" if pct is not None else phase_label
    pct_text = ft.Text(pct_display, size=13, weight=ft.FontWeight.BOLD, color=pal["text_primary"])

    # 3. Métricas en grilla horizontal
    metrics_row = ft.Row(
        controls=[
            ft.Row(
                controls=[
                    ft.Icon(ft.Icons.SPEED_ROUNDED, size=14, color=pal["text_muted"]),
                    ft.Text(f"{txt_speed} {speed_str}", size=11, color=pal["text_muted"]),
                ],
                spacing=4,
            ),
            ft.Row(
                controls=[
                    ft.Icon(ft.Icons.TIMER_OUTLINED, size=14, color=pal["text_muted"]),
                    ft.Text(f"{txt_remaining} {eta_str}", size=11, color=pal["text_muted"]),
                ],
                spacing=4,
            ),
            ft.Row(
                controls=[
                    ft.Icon(ft.Icons.FOLDER_OUTLINED, size=14, color=pal["text_muted"]),
                    ft.Text(txt_saving, size=11, color=pal["text_muted"]),
                ],
                spacing=4,
            ),
        ],
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
    )

    progress_sub_controls = [
        ft.Row(
            controls=[
                ft.Text(txt_progress, size=12, color=pal["text_muted"]),
                pct_text,
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        ),
        progress_bar,
    ]

    if pct is None:
        txt_proc = f"Processing ({phase_label})..." if lang == "en" else f"Procesando ({phase_label})..."
        progress_sub_controls.append(
            ft.Row(
                controls=[
                    ft.ProgressRing(color=pal["accent"], width=14, height=14, stroke_width=2),
                    ft.Text(txt_proc, size=11, color=pal["text_muted"]),
                ],
                spacing=8,
            )
        )

    return ft.Container(
        content=ft.Column(
            controls=[
                header_row,
                ft.Container(height=6),
                *progress_sub_controls,
                ft.Container(height=4),
                metrics_row,
            ],
            spacing=8,
        ),
        bgcolor=pal["surface"],
        border=ft.Border.all(1, pal["border"]),
        border_radius=ft.BorderRadius.all(RADIUS_CONTAINER),
        padding=18,
    )


def _build_queue_section(
    queue: List[QueueItem],
    on_remove: Optional[Callable[[str], None]] = None,
    lang: str = "es",
    palette: Optional[Dict[str, Any]] = None,
) -> ft.Container:
    """Construye la sección visual de la cola FIFO de espera con opción de descarte."""
    pal = palette or get_theme_palette("dark")
    pending_items = [item for item in queue if item.status == QueueItemStatus.PENDING]
    count = len(pending_items)

    queue_cards = []
    tooltip_remove = "Remove from queue" if lang == "en" else "Remover de la cola"
    for idx, item in enumerate(pending_items, start=1):
        queue_cards.append(
            ft.Container(
                content=ft.Row(
                    controls=[
                        ft.Container(
                            content=ft.Text(str(idx), size=11, weight=ft.FontWeight.BOLD, color=pal["text_muted"]),
                            width=22,
                            alignment=ft.Alignment.CENTER,
                        ),
                        ft.Icon(ft.Icons.MUSIC_NOTE_ROUNDED, size=16, color=pal["accent"]),
                        ft.Text(item.title, size=13, color=pal["text_primary"], expand=True, max_lines=1),
                        ft.Container(
                            content=ft.Text((item.audio_format or "mp3").upper(), size=10, weight=ft.FontWeight.BOLD, color=pal["text_muted"]),
                            bgcolor=ft.Colors.with_opacity(0.08, pal["text_primary"]),
                            border_radius=ft.BorderRadius.all(RADIUS_BADGE),
                            padding=ft.Padding.symmetric(horizontal=6, vertical=2),
                        ),
                        ft.Text(item.duration_str or "--:--", size=11, color=pal["text_muted"]),
                        ft.IconButton(
                            data=f"remove_queue_{item.item_id}",
                            icon=ft.Icons.CLOSE_ROUNDED,
                            icon_size=16,
                            icon_color=pal["text_muted"],
                            tooltip=tooltip_remove,
                            on_click=lambda _, iid=item.item_id: on_remove(iid) if on_remove else None,
                        ),
                    ],
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                bgcolor=pal["bg_app"],
                border=ft.Border.all(1, pal["border"]),
                border_radius=ft.BorderRadius.all(RADIUS_BUTTON),
                padding=ft.Padding.symmetric(horizontal=10, vertical=6),
            )
        )

    queue_list = ft.ListView(
        controls=queue_cards,
        spacing=6,
        expand=False,
    )

    if lang == "en":
        queue_title_txt = f"Download queue ({count} song{'s' if count != 1 else ''})"
    else:
        queue_title_txt = f"En cola de espera ({count} canción{'es' if count != 1 else ''})"

    return ft.Container(
        content=ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.Icon(ft.Icons.QUEUE_MUSIC_ROUNDED, size=18, color=pal["text_primary"]),
                        ft.Text(
                            queue_title_txt,
                            size=14,
                            weight=ft.FontWeight.BOLD,
                            color=pal["text_primary"],
                        ),
                    ],
                    spacing=8,
                ),
                queue_list,
            ],
            spacing=10,
        ),
        bgcolor=pal["surface"],
        border=ft.Border.all(1, pal["border"]),
        border_radius=ft.BorderRadius.all(RADIUS_CONTAINER),
        padding=16,
    )


def _build_success_card(
    item: Dict[str, Any],
    on_open_folder: Optional[Callable[[], None]] = None,
    on_new_download: Optional[Callable[[], None]] = None,
    lang: str = "es",
    palette: Optional[Dict[str, Any]] = None,
) -> ft.Container:
    """Construye la tarjeta de estado de 'Descarga exitosa' con resumen y acciones post-descarga."""
    pal = palette or get_theme_palette("dark")
    title = item.get("title", "Downloaded song" if lang == "en" else "Canción descargada")
    artist = item.get("artist") or item.get("channel") or item.get("uploader") or ("Unknown artist" if lang == "en" else "Artista desconocido")
    audio_format = (item.get("audio_format") or "MP3").upper()
    duration_str = item.get("duration_str", "--:--")
    size_str = item.get("size_str", "-- MB")

    open_folder_action = on_open_folder or _open_downloads_folder

    txt_open_folder = "Abrir carpeta" if lang == "es" else resolve_i18n_message(lang, "files.open_folder")
    txt_new_download = "New download" if lang == "en" else "Nueva descarga"
    txt_success = "Download completed!" if lang == "en" else "Descarga exitosa"
    txt_saved_badge = "Saved" if lang == "en" else "Guardado"
    txt_format = "Format:" if lang == "en" else "Formato:"
    txt_duration = "Duration:" if lang == "en" else "Duración:"
    txt_size = "Size:" if lang == "en" else "Tamaño:"

    btn_open_folder = ft.Container(
        key="downloads_open_folder_btn",
        data="open_folder_btn",
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.FOLDER_OPEN_ROUNDED, size=16, color=pal["text_primary"]),
                ft.Text(txt_open_folder, size=13, weight=ft.FontWeight.W_500, color=pal["text_primary"]),
            ],
            spacing=6,
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        bgcolor=pal["surface"],
        border=ft.Border.all(1, pal["border"]),
        border_radius=ft.BorderRadius.all(RADIUS_BUTTON),
        padding=ft.Padding.symmetric(horizontal=16, vertical=10),
        ink=True,
        on_click=lambda _: open_folder_action(),
    )

    btn_new_download = ft.Container(
        key="downloads_new_download_btn",
        data="new_download_btn",
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.ADD_ROUNDED, size=16, color=pal["text_primary"]),
                ft.Text(txt_new_download, size=13, weight=ft.FontWeight.BOLD, color=pal["text_primary"]),
            ],
            spacing=6,
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        bgcolor=pal["accent"],
        border_radius=ft.BorderRadius.all(RADIUS_BUTTON),
        padding=ft.Padding.symmetric(horizontal=18, vertical=10),
        ink=True,
        on_click=lambda _: on_new_download() if on_new_download else None,
    )

    return ft.Container(
        content=ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.Container(
                            content=ft.Icon(ft.Icons.CHECK_CIRCLE_ROUNDED, color=ft.Colors.GREEN_400, size=28),
                            bgcolor=ft.Colors.with_opacity(0.12, ft.Colors.GREEN_400),
                            border_radius=ft.BorderRadius.all(RADIUS_BUTTON),
                            width=48,
                            height=48,
                            alignment=ft.Alignment.CENTER,
                        ),
                        ft.Column(
                            controls=[
                                ft.Row(
                                    controls=[
                                        ft.Text(txt_success, size=16, weight=ft.FontWeight.BOLD, color=pal["text_primary"]),
                                        ft.Container(
                                            content=ft.Text(txt_saved_badge, size=10, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_400),
                                            bgcolor=ft.Colors.with_opacity(0.15, ft.Colors.GREEN_400),
                                            border_radius=ft.BorderRadius.all(RADIUS_BADGE),
                                            padding=ft.Padding.symmetric(horizontal=6, vertical=2),
                                        ),
                                    ],
                                    spacing=8,
                                ),
                                ft.Text(f"{title} • {artist}", size=13, color=pal["text_muted"], max_lines=1),
                            ],
                            spacing=4,
                            expand=True,
                        ),
                    ],
                    spacing=14,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Divider(color=pal["border"], height=20),
                ft.Row(
                    controls=[
                        ft.Row(
                            controls=[
                                ft.Icon(ft.Icons.AUDIO_FILE_ROUNDED, size=14, color=pal["text_muted"]),
                                ft.Text(f"{txt_format} {audio_format}", size=12, color=pal["text_muted"]),
                            ],
                            spacing=4,
                        ),
                        ft.Row(
                            controls=[
                                ft.Icon(ft.Icons.TIMER_OUTLINED, size=14, color=pal["text_muted"]),
                                ft.Text(f"{txt_duration} {duration_str}", size=12, color=pal["text_muted"]),
                            ],
                            spacing=4,
                        ),
                        ft.Row(
                            controls=[
                                ft.Icon(ft.Icons.DATA_USAGE_ROUNDED, size=14, color=pal["text_muted"]),
                                ft.Text(f"{txt_size} {size_str}", size=12, color=pal["text_muted"]),
                            ],
                            spacing=4,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.START,
                    spacing=16,
                ),
                ft.Container(height=6),
                ft.Row(
                    controls=[btn_open_folder, btn_new_download],
                    alignment=ft.MainAxisAlignment.END,
                    spacing=10,
                ),
            ],
            spacing=10,
        ),
        bgcolor=pal["surface"],
        border=ft.Border.all(1, ft.Colors.GREEN_700),
        border_radius=ft.BorderRadius.all(RADIUS_CONTAINER),
        padding=18,
    )


def build_downloads_view(
    active_item: Optional[QueueItem] = None,
    progress_event: Optional[ProgressEvent] = None,
    queue: Optional[List[QueueItem]] = None,
    completed_item: Optional[Dict[str, Any]] = None,
    on_cancel_active: Optional[Callable[[str], None]] = None,
    on_remove_from_queue: Optional[Callable[[str], None]] = None,
    on_open_folder: Optional[Callable[[], None]] = None,
    on_new_download: Optional[Callable[[], None]] = None,
    lang: str = "es",
    theme_mode: str = "dark",
) -> ft.Container:
    """
    Construye la vista de Descargas (DownloadsView) para Coda con soporte reactivo
    multilenguaje (ES/EN) y adaptación cromática de tema (Dark/Light).
    """
    pal = get_theme_palette(theme_mode)

    txt_title = resolve_i18n_message(lang, "downloads.title")
    txt_subtitle = resolve_i18n_message(lang, "downloads.subtitle")

    # 1. Cabecera
    header_col = ft.Column(
        controls=[
            ft.Text(
                txt_title,
                size=TITLE_SIZE,
                weight=ft.FontWeight.BOLD,
                color=pal["text_primary"],
            ),
            ft.Text(
                txt_subtitle,
                size=SUBTITLE_SIZE,
                color=pal["text_muted"],
            ),
        ],
        spacing=6,
    )

    pending_items = [item for item in (queue or []) if item.status == QueueItemStatus.PENDING]
    has_active = (active_item is not None)
    is_completed = (completed_item is not None and not has_active and not pending_items)

    # 2. Indicador de pasos
    step_indicator = _build_step_indicator(has_active=has_active, is_completed=is_completed, lang=lang, palette=pal)

    # 3. Contenido dinámico principal (activa, exitosa o vacía)
    if has_active:
        main_card = _build_active_card(active_item, progress_event, on_cancel=on_cancel_active, lang=lang, palette=pal)
    elif is_completed and completed_item:
        main_card = _build_success_card(
            completed_item,
            on_open_folder=on_open_folder,
            on_new_download=on_new_download,
            lang=lang,
            palette=pal,
        )
    elif pending_items:
        txt_prep = "Preparing next download from queue..." if lang == "en" else "Preparando la siguiente descarga de la cola..."
        # No hay activa en el instante pero hay cola pendiente (esperando despacho)
        main_card = ft.Container(
            content=ft.Row(
                controls=[
                    ft.ProgressRing(color=pal["accent"], width=18, height=18),
                    ft.Text(txt_prep, size=13, color=pal["text_muted"]),
                ],
                spacing=10,
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            bgcolor=pal["surface"],
            border=ft.Border.all(1, pal["border"]),
            border_radius=ft.BorderRadius.all(RADIUS_CONTAINER),
            padding=18,
        )
    else:
        txt_no_active = resolve_i18n_message(lang, "downloads.no_active")
        txt_no_active_desc = "Paste a link or search songs from Home to get started." if lang == "en" else "Pega un enlace o busca canciones desde Inicio para comenzar."
        main_card = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE_ROUNDED, size=40, color=pal["text_muted"]),
                    ft.Text(txt_no_active, size=15, weight=ft.FontWeight.BOLD, color=pal["text_primary"]),
                    ft.Text(
                        txt_no_active_desc,
                        size=12,
                        color=pal["text_muted"],
                    ),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=8,
            ),
            bgcolor=pal["surface"],
            border=ft.Border.all(1, pal["border"]),
            border_radius=ft.BorderRadius.all(RADIUS_CONTAINER),
            padding=32,
            alignment=ft.Alignment.CENTER,
        )

    # 4. Sección de cola FIFO si existen elementos pendientes
    queue_section = _build_queue_section(pending_items, on_remove=on_remove_from_queue, lang=lang, palette=pal) if pending_items else None

    # 5. Barra inferior informativa
    txt_dest = f"{'Destination:' if lang == 'en' else 'Destino:'} {config.DOWNLOADS_DIR.name}/"
    txt_fifo_info = (
        "Sequential FIFO downloads: one song processed at a time."
        if lang == "en"
        else "Descargas secuenciales FIFO: una canción se procesa a la vez."
    )
    footer_bar = ft.Container(
        content=ft.Row(
            controls=[
                ft.Row(
                    controls=[
                        ft.Icon(ft.Icons.FOLDER_OPEN_ROUNDED, size=15, color=pal["text_muted"]),
                        ft.Text(txt_dest, size=META_SIZE, color=pal["text_muted"]),
                    ],
                    spacing=6,
                ),
                ft.Text(
                    txt_fifo_info,
                    size=META_SIZE,
                    color=pal["text_muted"],
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        ),
        bgcolor=pal["surface"],
        border=ft.Border.all(1, pal["border"]),
        border_radius=ft.BorderRadius.all(RADIUS_CONTAINER),
        padding=ft.Padding.symmetric(horizontal=16, vertical=10),
    )

    body_controls = [
        header_col,
        step_indicator,
        main_card,
    ]
    if queue_section:
        body_controls.append(queue_section)

    body_controls.append(ft.Container(expand=True))
    body_controls.append(footer_bar)

    return ft.Container(
        content=ft.Column(
            controls=body_controls,
            spacing=16,
            expand=True,
            scroll=ft.ScrollMode.AUTO,
        ),
        bgcolor=pal["bg_app"],
        padding=ft.Padding.all(24),
        expand=True,
    )
