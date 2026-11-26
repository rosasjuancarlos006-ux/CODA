import logging
import os
import platform
from pathlib import Path
from typing import Callable, Optional
import flet as ft

import config
from ui.gui.theme import (
    get_theme_palette,
    RADIUS_CONTAINER,
    RADIUS_BUTTON,
    RADIUS_BADGE,
    TITLE_SIZE,
    SUBTITLE_SIZE,
    META_SIZE,
)
from utils.file_manager import scan_downloaded_audio_metadata
from utils.i18n import resolve_i18n_message

logger = logging.getLogger(__name__)


def _default_open_folder(folder_path: Path) -> None:
    """Abre la carpeta de descargas en el explorador nativo del sistema operativo."""
    folder_path.mkdir(parents=True, exist_ok=True)
    try:
        if platform.system() == "Windows":
            os.startfile(str(folder_path))
        elif platform.system() == "Darwin":
            os.system(f'open "{folder_path}"')
        else:
            os.system(f'xdg-open "{folder_path}"')
    except Exception as e:
        logger.error(f"Error abriendo explorador en {folder_path}: {e}")


def build_files_view(
    downloads_dir: Optional[Path] = None,
    on_open_folder: Optional[Callable[[], None]] = None,
    on_new_download: Optional[Callable[[], None]] = None,
    lang: str = "es",
    theme_mode: str = "dark",
) -> ft.Container:
    """
    Construye la pantalla de Archivos Descargados (FilesView) para Coda.

    Incluye:
    - Cabecera con resumen (contador de descargas y carpeta destino).
    - Botones de acción: «Abrir carpeta» y «Nueva descarga».
    - Tabla estructurada con columnas: Archivo, Tipo, Duración/Tamaño, Estado.
    - Invocación automática de `scan_downloaded_audio_metadata` para reflejar el estado actual del disco.
    - Estado vacío pedagógico si no existen archivos de audio.
    - Intangibilidad absoluta de los archivos (panel estrictamente de consulta, sin edición/borrado).
    """
    pal = get_theme_palette(theme_mode)
    target_dir = downloads_dir or config.DOWNLOADS_DIR
    target_dir.mkdir(parents=True, exist_ok=True)

    # Invocación automática de escaneo de metadatos
    files = scan_downloaded_audio_metadata(target_dir)
    total_count = len(files)

    txt_title = "Downloads library" if lang == "en" else "Archivos descargados"
    txt_open_folder = resolve_i18n_message(lang, "files.open_folder")
    txt_new_download = "New download" if lang == "en" else "Nueva descarga"
    txt_empty_files = resolve_i18n_message(lang, "files.empty_files")
    txt_col_name = "File" if lang == "en" else "Archivo"
    txt_col_format = resolve_i18n_message(lang, "files.col_format")
    txt_col_size = resolve_i18n_message(lang, "files.col_size")
    txt_col_status = "Status" if lang == "en" else "Estado"
    txt_saved = "Saved" if lang == "en" else "Guardado"
    txt_count_sub = (
        f"{total_count} download{'s' if total_count != 1 else ''} in {target_dir.name}/"
        if lang == "en"
        else f"{total_count} descarga{'s' if total_count != 1 else ''} en {target_dir.name}/"
    )
    txt_empty_hint = (
        "Your completed downloads will appear listed here automatically."
        if lang == "en"
        else "Tus descargas finalizadas aparecerán catalogadas aquí de forma automática."
    )
    txt_sacred = (
        "Your files are sacred: Coda only reads storage without modifying your songs."
        if lang == "en"
        else "Tus archivos son sagrados: Coda únicamente consulta el almacenamiento sin alterar tus canciones."
    )
    txt_path_prefix = "Path" if lang == "en" else "Ruta"

    # 1. Cabecera y Resumen
    header_left = ft.Column(
        controls=[
            ft.Text(
                txt_title,
                size=TITLE_SIZE,
                weight=ft.FontWeight.BOLD,
                color=pal["text_primary"],
            ),
            ft.Text(
                txt_count_sub,
                size=SUBTITLE_SIZE,
                color=pal["text_muted"],
            ),
        ],
        spacing=4,
    )

    open_folder_action = on_open_folder or (lambda: _default_open_folder(target_dir))

    open_folder_btn = ft.Container(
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
        padding=ft.Padding.symmetric(horizontal=16, vertical=9),
        ink=True,
        on_click=lambda _: open_folder_action(),
    )

    new_download_btn = ft.Container(
        data="new_download_btn",
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.ADD_ROUNDED, size=16, color="#FFFFFF"),
                ft.Text(txt_new_download, size=13, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
            ],
            spacing=6,
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        bgcolor=pal["accent"],
        border_radius=ft.BorderRadius.all(RADIUS_BUTTON),
        padding=ft.Padding.symmetric(horizontal=18, vertical=9),
        ink=True,
        on_click=lambda _: on_new_download() if on_new_download else None,
    )

    header_bar = ft.Row(
        controls=[
            header_left,
            ft.Row(controls=[open_folder_btn, new_download_btn], spacing=10),
        ],
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    # 2. Contenido de Archivos (Tabla o Estado Vacío)
    if total_count > 0:
        table_rows = []
        for f in files:
            file_name = f.get("name", "Audio")
            file_format = f.get("format", "MP3").upper()
            size_str = f.get("size_str", "-- MB")
            date_str = f.get("date_str", "")

            table_rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(
                            ft.Row(
                                controls=[
                                    ft.Icon(ft.Icons.MUSIC_NOTE_ROUNDED, size=16, color=pal["accent"]),
                                    ft.Text(file_name, size=13, color=pal["text_primary"], max_lines=1),
                                ],
                                spacing=8,
                            )
                        ),
                        ft.DataCell(
                            ft.Container(
                                content=ft.Text(file_format, size=10, weight=ft.FontWeight.BOLD, color=pal["text_primary"]),
                                bgcolor=ft.Colors.with_opacity(0.12, pal["accent"]),
                                border_radius=ft.BorderRadius.all(RADIUS_BADGE),
                                padding=ft.Padding.symmetric(horizontal=6, vertical=2),
                            )
                        ),
                        ft.DataCell(ft.Text(size_str, size=12, color=pal["text_muted"])),
                        ft.DataCell(
                            ft.Container(
                                content=ft.Text(txt_saved, size=10, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_400),
                                bgcolor=ft.Colors.with_opacity(0.15, ft.Colors.GREEN_400),
                                border_radius=ft.BorderRadius.all(RADIUS_BADGE),
                                padding=ft.Padding.symmetric(horizontal=6, vertical=2),
                            )
                        ),
                    ]
                )
            )

        data_table = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text(txt_col_name, size=12, weight=ft.FontWeight.BOLD, color=pal["text_muted"])),
                ft.DataColumn(ft.Text(txt_col_format, size=12, weight=ft.FontWeight.BOLD, color=pal["text_muted"])),
                ft.DataColumn(ft.Text(txt_col_size, size=12, weight=ft.FontWeight.BOLD, color=pal["text_muted"])),
                ft.DataColumn(ft.Text(txt_col_status, size=12, weight=ft.FontWeight.BOLD, color=pal["text_muted"])),
            ],
            rows=table_rows,
            heading_row_color=ft.Colors.TRANSPARENT,
            border=ft.Border.all(0, ft.Colors.TRANSPARENT),
            horizontal_margin=12,
            column_spacing=24,
            divider_thickness=1,
        )

        content_card = ft.Container(
            content=ft.Column(
                controls=[data_table],
                scroll=ft.ScrollMode.AUTO,
            ),
            bgcolor=pal["surface"],
            border=ft.Border.all(1, pal["border"]),
            border_radius=ft.BorderRadius.all(RADIUS_CONTAINER),
            padding=12,
            expand=True,
        )
    else:
        content_card = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Icon(ft.Icons.FOLDER_OPEN_ROUNDED, size=44, color=pal["text_muted"]),
                    ft.Text(txt_empty_files, size=16, weight=ft.FontWeight.BOLD, color=pal["text_primary"]),
                    ft.Text(
                        txt_empty_hint,
                        size=12,
                        color=pal["text_muted"],
                    ),
                    ft.Container(height=8),
                    new_download_btn,
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=8,
            ),
            bgcolor=pal["surface"],
            border=ft.Border.all(1, pal["border"]),
            border_radius=ft.BorderRadius.all(RADIUS_CONTAINER),
            padding=48,
            alignment=ft.Alignment.CENTER,
        )

    # 3. Barra inferior informativa
    footer_bar = ft.Container(
        content=ft.Row(
            controls=[
                ft.Row(
                    controls=[
                        ft.Icon(ft.Icons.SECURITY_ROUNDED, size=15, color=pal["text_muted"]),
                        ft.Text(
                            txt_sacred,
                            size=META_SIZE,
                            color=pal["text_muted"],
                        ),
                    ],
                    spacing=6,
                ),
                ft.Text(
                    f"{txt_path_prefix}: {target_dir.name}/",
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

    return ft.Container(
        content=ft.Column(
            controls=[
                header_bar,
                content_card,
                ft.Container(expand=True),
                footer_bar,
            ],
            spacing=16,
            expand=True,
            scroll=ft.ScrollMode.AUTO,
        ),
        padding=ft.Padding.all(24),
        expand=True,
    )
