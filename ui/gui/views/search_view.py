import logging
from typing import Any, Callable, Dict, List, Optional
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
from utils.i18n import resolve_i18n_message

logger = logging.getLogger(__name__)


def _build_result_card(
    item: Dict[str, Any],
    pal: Dict[str, str],
    lang: str = "es",
    on_select: Optional[Callable[[Dict[str, Any]], None]] = None,
) -> ft.Container:
    """Construye una tarjeta individual para un resultado de búsqueda."""
    unknown_song = "Unknown song" if lang == "en" else "Canción desconocida"
    unknown_artist = "Unknown artist" if lang == "en" else "Artista desconocido"
    official_audio = "Official audio" if lang == "en" else "Audio oficial"
    choose_label = resolve_i18n_message(lang, "search.choose_audio")

    title = item.get("title", unknown_song)
    artist = item.get("artist") or item.get("channel") or item.get("uploader") or unknown_artist
    version = item.get("version", official_audio)
    duration = item.get("duration_str", "--:--")
    item_id = item.get("id", "0")

    # Icono o carátula fallback
    icon_container = ft.Container(
        content=ft.Icon(ft.Icons.MUSIC_NOTE_ROUNDED, color=pal["accent"], size=24),
        bgcolor=ft.Colors.with_opacity(0.12, pal["accent"]),
        border_radius=ft.BorderRadius.all(RADIUS_BUTTON),
        width=48,
        height=48,
        alignment=ft.Alignment.CENTER,
    )

    info_col = ft.Column(
        controls=[
            ft.Text(title, size=14, weight=ft.FontWeight.BOLD, color=pal["text_primary"], max_lines=1),
            ft.Row(
                controls=[
                    ft.Text(artist, size=12, color=pal["text_muted"], max_lines=1),
                    ft.Text("•", size=12, color=pal["text_muted"]),
                    ft.Text(version, size=11, color=pal["text_muted"]),
                    ft.Text("•", size=12, color=pal["text_muted"]),
                    ft.Text(duration, size=11, color=pal["text_muted"]),
                ],
                spacing=6,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        ],
        spacing=4,
        expand=True,
    )

    choose_btn = ft.Container(
        data=f"select_track_{item_id}",
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.CHECK_ROUNDED, size=16, color="#FFFFFF"),
                ft.Text(choose_label, size=12, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
            ],
            spacing=6,
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        bgcolor=pal["accent"],
        border_radius=ft.BorderRadius.all(RADIUS_BUTTON),
        padding=ft.Padding.symmetric(horizontal=14, vertical=8),
        ink=True,
        on_click=lambda _: on_select(item) if on_select else None,
    )

    return ft.Container(
        content=ft.Row(
            controls=[
                icon_container,
                info_col,
                choose_btn,
            ],
            spacing=12,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        bgcolor=pal["surface"],
        border=ft.Border.all(1, pal["border"]),
        border_radius=ft.BorderRadius.all(RADIUS_CONTAINER),
        padding=12,
    )


def build_search_view(
    initial_query: str = "",
    results: Optional[List[Dict[str, Any]]] = None,
    is_loading: bool = False,
    on_mode_change: Optional[Callable[[str], None]] = None,
    on_search: Optional[Callable[[str], None]] = None,
    on_select_track: Optional[Callable[[Dict[str, Any]], None]] = None,
    on_error: Optional[Callable[[str, str], None]] = None,
    on_query_change: Optional[Callable[[str], None]] = None,
    lang: str = "es",
    theme_mode: str = "dark",
) -> ft.Container:
    """
    Construye la vista de búsqueda por nombre (SearchView) para Coda.

    Incluye:
    - Cabecera contextual
    - Conmutador de modo (pestaña «Buscar por nombre» activa)
    - Campo de texto para términos de búsqueda con botón «Buscar»
    - Indicador de progreso / consulta en curso (`is_loading`)
    - Lista vertical de los 5 mejores resultados con tarjeta detallada y botón «Elegir audio»
    """
    pal = get_theme_palette(theme_mode)

    txt_title = resolve_i18n_message(lang, "search.title")
    txt_subtitle = resolve_i18n_message(lang, "search.subtitle")
    txt_paste_tab = resolve_i18n_message(lang, "home.paste_tab")
    txt_search_tab = resolve_i18n_message(lang, "home.search_mode_button")
    txt_placeholder = resolve_i18n_message(lang, "search.query_placeholder")
    txt_search_btn = resolve_i18n_message(lang, "search.search_button")
    txt_searching = resolve_i18n_message(lang, "search.searching")
    txt_results_title = resolve_i18n_message(lang, "search.results_title")
    txt_empty_err_title = "Empty search term" if lang == "en" else "Término de búsqueda vacío"
    txt_empty_err_msg = (
        "Please enter a song title or artist to search."
        if lang == "en"
        else "Por favor ingresa el título o artista a buscar."
    )
    txt_dest = (
        f"Destination: {config.DOWNLOADS_DIR.name}/"
        if lang == "en"
        else f"Destino: {config.DOWNLOADS_DIR.name}/"
    )
    txt_footer_note = (
        "Downloads are saved on your device. Personal and responsible use."
        if lang == "en"
        else "Las descargas se guardan en tu equipo. Uso personal y responsable."
    )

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

    # 2. Conmutador de modo
    tab_pegar = ft.Container(
        data="paste_mode",
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.LINK_ROUNDED, size=16, color=pal["text_muted"]),
                ft.Text(txt_paste_tab, size=13, weight=ft.FontWeight.W_500, color=pal["text_muted"]),
            ],
            spacing=6,
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        bgcolor=pal["surface"],
        border=ft.Border.all(1, pal["border"]),
        border_radius=ft.BorderRadius.all(RADIUS_BUTTON),
        padding=ft.Padding.symmetric(horizontal=16, vertical=8),
        on_click=lambda _: on_mode_change("paste") if on_mode_change else None,
    )

    tab_buscar = ft.Container(
        data="search_mode",
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.SEARCH_ROUNDED, size=16, color=pal["text_primary"]),
                ft.Text(txt_search_tab, size=13, weight=ft.FontWeight.W_600, color=pal["text_primary"]),
            ],
            spacing=6,
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        bgcolor=ft.Colors.with_opacity(0.15, pal["accent"]),
        border=ft.Border.all(1, pal["accent"]),
        border_radius=ft.BorderRadius.all(RADIUS_BUTTON),
        padding=ft.Padding.symmetric(horizontal=16, vertical=8),
        on_click=lambda _: on_mode_change("search") if on_mode_change else None,
    )

    mode_switcher = ft.Row(
        controls=[tab_pegar, tab_buscar],
        spacing=10,
    )

    # 3. Campo de texto para búsqueda y botón «Buscar»
    search_input = ft.TextField(
        value=initial_query,
        hint_text=txt_placeholder,
        hint_style=ft.TextStyle(color=pal["text_muted"], size=13),
        text_style=ft.TextStyle(color=pal["text_primary"], size=13),
        bgcolor=ft.Colors.TRANSPARENT,
        border=ft.NoInputBorder(),
        focused_border_color=ft.Colors.TRANSPARENT,
        expand=True,
        content_padding=ft.Padding.symmetric(horizontal=12, vertical=12),
        on_change=lambda e: on_query_change(e.control.value or "") if on_query_change else None,
        on_submit=lambda _: handle_search(None),
    )

    def handle_search(_):
        query = (search_input.value or "").strip()
        if not query:
            if on_error:
                on_error(txt_empty_err_title, txt_empty_err_msg)
            return

        if on_search:
            on_search(query)

    search_button = ft.Container(
        data="search_btn",
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.SEARCH_ROUNDED, size=16, color="#FFFFFF"),
                ft.Text(txt_search_btn, size=13, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
            ],
            spacing=6,
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        bgcolor=pal["accent"],
        border_radius=ft.BorderRadius.all(RADIUS_BUTTON),
        padding=ft.Padding.symmetric(horizontal=18, vertical=10),
        ink=True,
        on_click=handle_search,
    )

    input_card = ft.Container(
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.SEARCH_ROUNDED, size=20, color=pal["text_muted"]),
                search_input,
                search_button,
            ],
            spacing=10,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        bgcolor=pal["surface"],
        border=ft.Border.all(1, pal["border"]),
        border_radius=ft.BorderRadius.all(RADIUS_CONTAINER),
        padding=ft.Padding.symmetric(horizontal=14, vertical=8),
    )

    # 4. Sección de resultados o estado de carga
    content_area_controls = []

    if is_loading:
        content_area_controls.append(
            ft.Container(
                content=ft.Column(
                    controls=[
                        ft.ProgressRing(color=pal["accent"], width=36, height=36),
                        ft.Text(txt_searching, size=13, color=pal["text_muted"]),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=12,
                ),
                padding=ft.Padding.symmetric(vertical=40),
                alignment=ft.Alignment.CENTER,
            )
        )
    elif results:
        result_cards = [_build_result_card(item, pal=pal, lang=lang, on_select=on_select_track) for item in results[:5]]
        content_area_controls.append(
            ft.Column(
                controls=[
                    ft.Text(
                        f"{txt_results_title} ({len(result_cards)}):",
                        size=14,
                        weight=ft.FontWeight.BOLD,
                        color=pal["text_primary"],
                    ),
                    ft.Column(controls=result_cards, spacing=8),
                ],
                spacing=12,
            )
        )

    # 5. Barra inferior informativa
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
                    txt_footer_note,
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
                *content_area_controls,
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
