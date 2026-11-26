from typing import Any, Callable, Optional
import flet as ft

from ui.gui.theme import (
    get_theme_palette,
    RADIUS_CONTAINER,
    RADIUS_BUTTON,
    RADIUS_BADGE,
    SUBTITLE_SIZE,
    META_SIZE,
)
from utils.i18n import resolve_i18n_message


def _build_nav_item(
    title: str,
    icon: Any,
    section_id: str,
    is_active: bool,
    badge_count: int = 0,
    on_click: Optional[Callable[[str], None]] = None,
    palette: Optional[dict] = None,
) -> ft.Container:
    """Construye un botón de navegación del sidebar con estilo visual según estado activo y paleta."""
    pal = palette or get_theme_palette("dark")
    accent = pal["accent"]
    accent_soft = pal["accent_soft"]
    text_primary = pal["text_primary"]
    text_muted = pal["text_muted"]

    bg_color = accent_soft if is_active else ft.Colors.TRANSPARENT
    text_color = text_primary if is_active else text_muted
    icon_color = accent if is_active else text_muted

    content_controls = [
        ft.Icon(icon, color=icon_color, size=18),
        ft.Text(title, color=text_color, size=SUBTITLE_SIZE, weight=ft.FontWeight.W_600 if is_active else ft.FontWeight.W_500),
    ]

    if badge_count > 0:
        content_controls.append(
            ft.Container(
                content=ft.Text(str(badge_count), size=META_SIZE, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
                bgcolor=accent,
                padding=ft.Padding.symmetric(horizontal=6, vertical=2),
                border_radius=ft.BorderRadius.all(RADIUS_BADGE),
                alignment=ft.Alignment.CENTER,
            )
        )

    return ft.Container(
        data=section_id,
        content=ft.Row(
            controls=content_controls,
            alignment=ft.MainAxisAlignment.START,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=12,
        ),
        padding=ft.Padding.symmetric(horizontal=12, vertical=10),
        border_radius=ft.BorderRadius.all(RADIUS_BUTTON),
        bgcolor=bg_color,
        border=ft.Border.all(1, ft.Colors.with_opacity(0.35, accent) if is_active else ft.Colors.TRANSPARENT),
        ink=True,
        on_click=lambda _: on_click(section_id) if on_click else None,
    )


def build_sidebar(
    current_section: str = "inicio",
    queue_count: int = 0,
    on_navigate: Optional[Callable[[str], None]] = None,
    lang: str = "es",
    theme_mode: str = "dark",
) -> ft.Container:
    """
    Construye la barra de navegación lateral fija para la interfaz de Coda.

    Incluye:
    - Logo CODA con acento dinámico
    - Sección «TU ESPACIO» / «YOUR SPACE»
    - Navegación: Inicio, Descargas (con badge opcional), Archivos, Ajustes
    - Tarjeta informativa: «Solo descargas. Sin reproductor integrado.»
    - Versión de la aplicación: «CODA · v1.0»
    """
    palette = get_theme_palette(theme_mode)
    accent = palette["accent"]
    text_primary = palette["text_primary"]
    text_muted = palette["text_muted"]
    border_color = palette["border"]

    # 1. Cabecera con Logo
    header = ft.Container(
        content=ft.Row(
            controls=[
                ft.Container(
                    width=10,
                    height=20,
                    bgcolor=accent,
                    border_radius=ft.BorderRadius.all(2),
                ),
                ft.Text("CODA", size=20, weight=ft.FontWeight.BOLD, color=text_primary),
            ],
            spacing=8,
            alignment=ft.MainAxisAlignment.START,
        ),
        padding=ft.Padding.only(left=8, top=16, bottom=16),
    )

    # 2. Etiqueta de sección
    section_label_text = "YOUR SPACE" if lang == "en" else "TU ESPACIO"
    section_label = ft.Container(
        content=ft.Text(
            section_label_text,
            size=META_SIZE,
            color=text_muted,
            weight=ft.FontWeight.BOLD,
        ),
        padding=ft.Padding.only(left=8, bottom=8, top=8),
    )

    # 3. Botones de navegación (Inicio, Descargas, Archivos, Ajustes)
    nav_inicio = _build_nav_item(
        title=resolve_i18n_message(lang, "sidebar.home"),
        icon=ft.Icons.HOME_ROUNDED,
        section_id="inicio",
        is_active=(current_section.lower() == "inicio"),
        on_click=on_navigate,
        palette=palette,
    )

    nav_descargas = _build_nav_item(
        title=resolve_i18n_message(lang, "sidebar.downloads"),
        icon=ft.Icons.DOWNLOAD_ROUNDED,
        section_id="descargas",
        is_active=(current_section.lower() == "descargas"),
        badge_count=queue_count,
        on_click=on_navigate,
        palette=palette,
    )

    nav_archivos = _build_nav_item(
        title=resolve_i18n_message(lang, "sidebar.files"),
        icon=ft.Icons.FOLDER_ROUNDED,
        section_id="archivos",
        is_active=(current_section.lower() == "archivos"),
        on_click=on_navigate,
        palette=palette,
    )

    nav_ajustes = _build_nav_item(
        title=resolve_i18n_message(lang, "sidebar.settings"),
        icon=ft.Icons.SETTINGS_OUTLINED,
        section_id="ajustes",
        is_active=(current_section.lower() == "ajustes"),
        on_click=on_navigate,
        palette=palette,
    )

    # 4. Tarjeta informativa inferior
    info_card = ft.Container(
        content=ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.Icon(ft.Icons.INFO_OUTLINE_ROUNDED, color=text_muted, size=16),
                        ft.Text(
                            "Notice" if lang == "en" else "Aviso",
                            size=11,
                            color=text_muted,
                            weight=ft.FontWeight.BOLD,
                        ),
                    ],
                    spacing=6,
                ),
                ft.Text(
                    resolve_i18n_message(lang, "sidebar.offline_notice"),
                    size=10,
                    color=text_muted,
                ),
            ],
            spacing=4,
        ),
        bgcolor=palette["surface"],
        border=ft.Border.all(1, border_color),
        border_radius=ft.BorderRadius.all(RADIUS_CONTAINER),
        padding=10,
    )

    # 5. Versión
    footer_version = ft.Container(
        content=ft.Text(
            resolve_i18n_message(lang, "sidebar.version"),
            size=META_SIZE,
            color=text_muted,
            weight=ft.FontWeight.W_400,
        ),
        alignment=ft.Alignment.CENTER_LEFT,
        padding=ft.Padding.only(left=8, top=8, bottom=16),
    )

    # Contenedor principal del Sidebar
    return ft.Container(
        width=196,
        bgcolor=palette["bg_app"],
        border=ft.Border.only(right=ft.BorderSide(1, border_color)),
        padding=ft.Padding.symmetric(horizontal=12),
        content=ft.Column(
            controls=[
                header,
                section_label,
                nav_inicio,
                nav_descargas,
                nav_archivos,
                nav_ajustes,
                ft.Container(expand=True),  # Espaciador flexible
                info_card,
                footer_version,
            ],
            spacing=6,
            expand=True,
        ),
    )
