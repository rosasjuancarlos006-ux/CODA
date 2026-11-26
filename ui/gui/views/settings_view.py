import logging
from typing import Any, Callable, Optional
import flet as ft

from ui.gui.theme import (
    get_theme_palette,
    RADIUS_CONTAINER,
    RADIUS_BUTTON,
    TITLE_SIZE,
    SUBTITLE_SIZE,
    META_SIZE,
)
from utils.i18n import resolve_i18n_message

logger = logging.getLogger(__name__)


def _build_choice_card(
    title: str,
    subtitle: str,
    icon: Any,
    is_active: bool,
    on_click: Callable[[], None],
    palette: dict,
    badge_text: Optional[str] = None,
) -> ft.Container:
    """Construye una tarjeta segmentada interactiva para selección de tema o idioma."""
    accent = palette["accent"]
    accent_soft = palette["accent_soft"]
    border_color = accent if is_active else palette["border"]
    bg_color = accent_soft if is_active else palette["surface"]
    text_primary = palette["text_primary"]
    text_muted = palette["text_muted"]

    icon_control: ft.Control
    if isinstance(icon, str):
        icon_control = ft.Container(
            content=ft.Text(icon, size=13, weight=ft.FontWeight.BOLD, color=accent if is_active else text_muted),
            alignment=ft.Alignment.CENTER,
            width=28,
            height=28,
            border_radius=ft.BorderRadius.all(4),
            bgcolor=accent_soft if is_active else palette["surface_hover"],
        )
    else:
        icon_control = ft.Icon(icon, size=24, color=accent if is_active else text_muted)

    card_content = ft.Row(
        controls=[
            icon_control,
            ft.Column(
                controls=[
                    ft.Text(title, size=SUBTITLE_SIZE, weight=ft.FontWeight.BOLD if is_active else ft.FontWeight.W_500, color=text_primary),
                    ft.Text(subtitle, size=META_SIZE, color=text_muted),
                ],
                spacing=2,
                expand=True,
            ),
            ft.Icon(
                ft.Icons.CHECK_CIRCLE_ROUNDED if is_active else ft.Icons.RADIO_BUTTON_UNCHECKED_ROUNDED,
                size=20,
                color=accent if is_active else palette["border"],
            ),
        ],
        alignment=ft.MainAxisAlignment.START,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=12,
    )

    return ft.Container(
        content=card_content,
        padding=ft.Padding.symmetric(horizontal=16, vertical=14),
        border_radius=ft.BorderRadius.all(RADIUS_BUTTON),
        bgcolor=bg_color,
        border=ft.Border.all(1.5 if is_active else 1, border_color),
        ink=True,
        on_click=lambda _: on_click(),
        expand=True,
    )


def build_settings_view(
    current_theme: str = "dark",
    current_lang: str = "es",
    last_updated_str: str = "",
    on_theme_change: Optional[Callable[[str], None]] = None,
    on_language_change: Optional[Callable[[str], None]] = None,
    on_reset_click: Optional[Callable[[], None]] = None,
) -> ft.Container:
    """
    Construye la pantalla de Ajustes (SettingsView) de Coda según la especificación RF-01, RF-02, RF-03 y RF-06.
    """
    palette = get_theme_palette(current_theme)

    # 1. Cabecera
    header_col = ft.Column(
        controls=[
            ft.Text(
                resolve_i18n_message(current_lang, "settings.title"),
                size=TITLE_SIZE,
                weight=ft.FontWeight.BOLD,
                color=palette["text_primary"],
            ),
            ft.Text(
                resolve_i18n_message(current_lang, "settings.subtitle"),
                size=SUBTITLE_SIZE,
                color=palette["text_muted"],
            ),
        ],
        spacing=4,
    )

    # 2. Bloque Apariencia (Modo Claro vs Modo Oscuro)
    theme_title = ft.Text(
        resolve_i18n_message(current_lang, "settings.appearance_section").upper(),
        size=META_SIZE,
        weight=ft.FontWeight.BOLD,
        color=palette["accent"],
    )

    dark_card = _build_choice_card(
        title=resolve_i18n_message(current_lang, "settings.theme_dark"),
        subtitle=resolve_i18n_message(current_lang, "settings.theme_dark_desc"),
        icon=ft.Icons.DARK_MODE_ROUNDED,
        is_active=(current_theme == "dark"),
        on_click=lambda: on_theme_change("dark") if on_theme_change and current_theme != "dark" else None,
        palette=palette,
    )

    light_card = _build_choice_card(
        title=resolve_i18n_message(current_lang, "settings.theme_light"),
        subtitle=resolve_i18n_message(current_lang, "settings.theme_light_desc"),
        icon=ft.Icons.LIGHT_MODE_ROUNDED,
        is_active=(current_theme == "light"),
        on_click=lambda: on_theme_change("light") if on_theme_change and current_theme != "light" else None,
        palette=palette,
    )

    theme_row = ft.Row(
        controls=[dark_card, light_card],
        spacing=12,
    )

    # 3. Bloque Idioma (Español vs Inglés)
    lang_title = ft.Text(
        resolve_i18n_message(current_lang, "settings.language_section").upper(),
        size=META_SIZE,
        weight=ft.FontWeight.BOLD,
        color=palette["accent"],
    )

    es_card = _build_choice_card(
        title=resolve_i18n_message(current_lang, "settings.lang_es"),
        subtitle=resolve_i18n_message(current_lang, "settings.lang_es_desc"),
        icon="ES",
        is_active=(current_lang == "es"),
        on_click=lambda: on_language_change("es") if on_language_change and current_lang != "es" else None,
        palette=palette,
    )

    en_card = _build_choice_card(
        title=resolve_i18n_message(current_lang, "settings.lang_en"),
        subtitle=resolve_i18n_message(current_lang, "settings.lang_en_desc"),
        icon="EN",
        is_active=(current_lang == "en"),
        on_click=lambda: on_language_change("en") if on_language_change and current_lang != "en" else None,
        palette=palette,
    )

    lang_row = ft.Row(
        controls=[es_card, en_card],
        spacing=12,
    )

    # 4. Bloque Valores Predeterminados
    defaults_title = ft.Text(
        resolve_i18n_message(current_lang, "settings.defaults_section").upper(),
        size=META_SIZE,
        weight=ft.FontWeight.BOLD,
        color=palette["accent"],
    )

    reset_btn = ft.OutlinedButton(
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.RESTART_ALT_ROUNDED, size=18, color=palette["text_primary"]),
                ft.Text(
                    resolve_i18n_message(current_lang, "settings.reset_button"),
                    color=palette["text_primary"],
                    weight=ft.FontWeight.W_500,
                ),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=8,
            tight=True,
        ),
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=RADIUS_BUTTON),
            side=ft.BorderSide(1, palette["border"]),
            padding=ft.Padding.symmetric(horizontal=18, vertical=12),
        ),
        on_click=lambda _: on_reset_click() if on_reset_click else None,
    )

    # 5. Aviso de última modificación o pie informativo
    notice_controls = []
    if last_updated_str:
        notice_controls.append(
            ft.Row(
                controls=[
                    ft.Icon(ft.Icons.INFO_OUTLINE_ROUNDED, size=14, color=palette["text_muted"]),
                    ft.Text(last_updated_str, size=META_SIZE, color=palette["text_muted"]),
                ],
                spacing=6,
            )
        )

    content_column = ft.Column(
        controls=[
            header_col,
            ft.Divider(height=24, color=ft.Colors.TRANSPARENT),
            theme_title,
            theme_row,
            ft.Divider(height=16, color=ft.Colors.TRANSPARENT),
            lang_title,
            lang_row,
            ft.Divider(height=16, color=ft.Colors.TRANSPARENT),
            defaults_title,
            ft.Container(content=reset_btn, alignment=ft.Alignment.CENTER_LEFT),
            ft.Divider(height=12, color=ft.Colors.TRANSPARENT),
            *notice_controls,
        ],
        spacing=8,
        scroll=ft.ScrollMode.ADAPTIVE,
    )

    return ft.Container(
        content=content_column,
        padding=ft.Padding.all(28),
        bgcolor=palette["bg_app"],
        expand=True,
    )
