import logging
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
from utils.validator import clean_mixed_url, is_valid_youtube_url

logger = logging.getLogger(__name__)


def _default_clipboard_getter() -> str:
    """Intenta leer el portapapeles del sistema operativo de manera síncrona y segura."""
    try:
        import tkinter as tk
        root = tk.Tk()
        root.withdraw()
        content = root.clipboard_get()
        root.destroy()
        return str(content) if content else ""
    except Exception:
        return ""


def build_home_view(
    on_mode_change: Optional[Callable[[str], None]] = None,
    on_analyze: Optional[Callable[[str], None]] = None,
    on_error: Optional[Callable[[str, str], None]] = None,
    clipboard_getter: Optional[Callable[[], str]] = None,
    downloads_dir: Optional[Path] = None,
    initial_query: str = "",
    on_query_change: Optional[Callable[[str], None]] = None,
    lang: str = "es",
    theme_mode: str = "dark",
) -> ft.Container:
    """
    Construye la vista de Inicio (HomeView) para Coda con validación,
    poda de enlaces, preservación de borrador y tabla de descargas recientes.
    """
    pal = get_theme_palette(theme_mode)
    get_clipboard = clipboard_getter or _default_clipboard_getter
    target_dir = downloads_dir or config.DOWNLOADS_DIR

    # Textos i18n
    txt_title = resolve_i18n_message(lang, "home.title")
    txt_subtitle = resolve_i18n_message(lang, "home.subtitle")
    txt_paste_tab_full = resolve_i18n_message(lang, "home.paste_tab")
    txt_search_tab = resolve_i18n_message(lang, "home.search_mode_button")
    txt_placeholder = resolve_i18n_message(lang, "home.url_placeholder")
    txt_paste_btn = resolve_i18n_message(lang, "home.paste_button")
    txt_analyze_btn = resolve_i18n_message(lang, "home.analyze_button")
    txt_recent_title = resolve_i18n_message(lang, "home.recent_downloads_title")
    txt_empty_recent = resolve_i18n_message(lang, "home.empty_recent")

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

    # 2. Conmutador de modo (Pestañas estilo pills de Figma)
    tab_pegar = ft.Container(
        data="paste_mode",
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.LINK_ROUNDED, size=16, color=pal["text_primary"]),
                ft.Text(txt_paste_tab_full, size=13, weight=ft.FontWeight.W_600, color=pal["text_primary"]),
            ],
            spacing=6,
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        bgcolor=ft.Colors.with_opacity(0.15, pal["accent"]),
        border=ft.Border.all(1, pal["accent"]),
        border_radius=ft.BorderRadius.all(RADIUS_BUTTON),
        padding=ft.Padding.symmetric(horizontal=16, vertical=8),
        on_click=lambda _: on_mode_change("paste") if on_mode_change else None,
    )

    tab_buscar = ft.Container(
        data="search_mode",
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.SEARCH_ROUNDED, size=16, color=pal["text_muted"]),
                ft.Text(txt_search_tab, size=13, weight=ft.FontWeight.W_500, color=pal["text_muted"]),
            ],
            spacing=6,
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        bgcolor=pal["surface"],
        border=ft.Border.all(1, pal["border"]),
        border_radius=ft.BorderRadius.all(RADIUS_BUTTON),
        padding=ft.Padding.symmetric(horizontal=16, vertical=8),
        on_click=lambda _: on_mode_change("search") if on_mode_change else None,
    )

    mode_switcher = ft.Row(
        controls=[tab_pegar, tab_buscar],
        spacing=10,
    )

    def handle_text_change(e):
        val = e.control.value if hasattr(e, "control") and hasattr(e.control, "value") else ""
        if on_query_change:
            on_query_change(val)

    # 3. Campo de entrada para enlace con botón de pegar y acción de análisis
    url_input = ft.TextField(
        value=initial_query,
        hint_text=txt_placeholder,
        hint_style=ft.TextStyle(color=pal["text_muted"], size=13),
        text_style=ft.TextStyle(color=pal["text_primary"], size=13),
        bgcolor=ft.Colors.TRANSPARENT,
        border=ft.NoInputBorder(),
        focused_border_color=ft.Colors.TRANSPARENT,
        expand=True,
        content_padding=ft.Padding.symmetric(horizontal=12, vertical=12),
        on_change=handle_text_change,
    )

    def handle_paste(_):
        pasted = get_clipboard()
        if pasted:
            url_input.value = pasted.strip()
            if on_query_change:
                on_query_change(url_input.value)
            try:
                url_input.update()
            except Exception:
                pass

    paste_button = ft.Container(
        data="paste_btn",
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.CONTENT_PASTE_ROUNDED, size=15, color=pal["text_primary"]),
                ft.Text(txt_paste_btn, size=12, weight=ft.FontWeight.W_600, color=pal["text_primary"]),
            ],
            spacing=6,
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        bgcolor=ft.Colors.with_opacity(0.08, pal["text_primary"]),
        border=ft.Border.all(1, pal["border"]),
        border_radius=ft.BorderRadius.all(RADIUS_BUTTON),
        padding=ft.Padding.symmetric(horizontal=12, vertical=8),
        ink=True,
        on_click=handle_paste,
    )

    def handle_analyze(_):
        raw_url = (url_input.value or "").strip()
        if not raw_url:
            if on_error:
                err_title = "Empty link" if lang == "en" else "Enlace vacío"
                err_msg = "Please enter or paste a valid link." if lang == "en" else "Por favor ingresa o pega un enlace de YouTube o YouTube Music."
                on_error(err_title, err_msg)
            return

        if not is_valid_youtube_url(raw_url):
            if on_error:
                err_title = "Invalid link" if lang == "en" else "Enlace no válido"
                err_msg = "The link does not appear to be a valid YouTube or YouTube Music URL." if lang == "en" else "El enlace no parece corresponder a YouTube o YouTube Music válido."
                on_error(err_title, err_msg)
            return

        # Poda automática de mix de radio (&list=RD...)
        clean_url, was_pruned = clean_mixed_url(raw_url)
        if was_pruned:
            url_input.value = clean_url
            if on_query_change:
                on_query_change(clean_url)
            try:
                url_input.update()
            except Exception:
                pass

        if on_analyze:
            on_analyze(clean_url)

    analyze_button = ft.Container(
        data="analyze_btn",
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.ARROW_FORWARD_ROUNDED, size=16, color=pal["text_primary"]),
                ft.Text(txt_analyze_btn, size=13, weight=ft.FontWeight.BOLD, color=pal["text_primary"]),
            ],
            spacing=6,
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        bgcolor=pal["accent"],
        border_radius=ft.BorderRadius.all(RADIUS_BUTTON),
        padding=ft.Padding.symmetric(horizontal=18, vertical=10),
        ink=True,
        on_click=handle_analyze,
    )

    input_card = ft.Container(
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.LINK_ROUNDED, size=20, color=pal["text_muted"]),
                url_input,
                paste_button,
                analyze_button,
            ],
            spacing=10,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        bgcolor=pal["surface"],
        border=ft.Border.all(1, pal["border"]),
        border_radius=ft.BorderRadius.all(RADIUS_CONTAINER),
        padding=ft.Padding.symmetric(horizontal=14, vertical=8),
    )

    # 4. Formatos soportados
    formats_label = "Supported formats:" if lang == "en" else "Formatos soportados:"
    format_badges = ft.Row(
        controls=[
            ft.Text(formats_label, size=META_SIZE, color=pal["text_muted"], weight=ft.FontWeight.W_500),
            ft.Container(
                content=ft.Text("MP3 (320 kbps)", size=META_SIZE, color=pal["text_primary"], weight=ft.FontWeight.BOLD),
                bgcolor=ft.Colors.with_opacity(0.1, pal["text_primary"]),
                border_radius=ft.BorderRadius.all(RADIUS_BADGE),
                padding=ft.Padding.symmetric(horizontal=8, vertical=4),
            ),
            ft.Container(
                content=ft.Text("M4A (AAC)", size=META_SIZE, color=pal["text_primary"], weight=ft.FontWeight.BOLD),
                bgcolor=ft.Colors.with_opacity(0.1, pal["text_primary"]),
                border_radius=ft.BorderRadius.all(RADIUS_BADGE),
                padding=ft.Padding.symmetric(horizontal=8, vertical=4),
            ),
            ft.Container(
                content=ft.Text("OPUS (Original)", size=META_SIZE, color=pal["text_primary"], weight=ft.FontWeight.BOLD),
                bgcolor=ft.Colors.with_opacity(0.1, pal["text_primary"]),
                border_radius=ft.BorderRadius.all(RADIUS_BADGE),
                padding=ft.Padding.symmetric(horizontal=8, vertical=4),
            ),
        ],
        spacing=8,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    # 5. Sección de Descargas Recientes
    recents = scan_downloaded_audio_metadata(target_dir)[:5]
    if recents:
        table_rows = []
        for r in recents:
            table_rows.append(
                ft.Container(
                    content=ft.Row(
                        controls=[
                            ft.Icon(ft.Icons.MUSIC_NOTE_ROUNDED, size=16, color=pal["accent"]),
                            ft.Text(r["name"], size=13, color=pal["text_primary"], expand=True),
                            ft.Text(r["format"], size=12, color=pal["text_muted"]),
                            ft.Text(r["size_str"], size=12, color=pal["text_muted"]),
                            ft.Text(r["date_str"], size=11, color=pal["text_muted"]),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    padding=ft.Padding.symmetric(vertical=6, horizontal=8),
                    border=ft.Border.only(bottom=ft.BorderSide(1, pal["border"])),
                )
            )
        recents_content = ft.Column(controls=table_rows, spacing=4)
    else:
        recents_content = ft.Container(
            content=ft.Text(txt_empty_recent, size=12, color=pal["text_muted"]),
            padding=ft.Padding.all(12),
        )

    recents_section = ft.Container(
        content=ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.Icon(ft.Icons.HISTORY_ROUNDED, size=18, color=pal["text_primary"]),
                        ft.Text(txt_recent_title, size=15, weight=ft.FontWeight.BOLD, color=pal["text_primary"]),
                    ],
                    spacing=8,
                ),
                recents_content,
            ],
            spacing=10,
        ),
        bgcolor=pal["surface"],
        border=ft.Border.all(1, pal["border"]),
        border_radius=ft.BorderRadius.all(RADIUS_CONTAINER),
        padding=16,
    )

    # 6. Barra inferior con aviso y destino
    footer_notice = (
        "Downloads are saved locally on your device. Personal and responsible use."
        if lang == "en"
        else "Las descargas se guardan en tu equipo. Uso personal y responsable."
    )
    footer_bar = ft.Container(
        content=ft.Row(
            controls=[
                ft.Row(
                    controls=[
                        ft.Icon(ft.Icons.FOLDER_OPEN_ROUNDED, size=15, color=pal["text_muted"]),
                        ft.Text(
                            f"{'Destination:' if lang == 'en' else 'Destino:'} {target_dir.name}/",
                            size=META_SIZE,
                            color=pal["text_muted"],
                        ),
                    ],
                    spacing=6,
                ),
                ft.Text(
                    footer_notice,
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
                header_col,
                mode_switcher,
                input_card,
                format_badges,
                recents_section,
                ft.Container(expand=True),
                footer_bar,
            ],
            spacing=16,
            expand=True,
            scroll=ft.ScrollMode.AUTO,
        ),
        bgcolor=pal["bg_app"],
        padding=ft.Padding.all(24),
        expand=True,
    )
