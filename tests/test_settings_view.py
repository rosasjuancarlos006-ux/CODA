from typing import Any, List, Optional
import pytest
import flet as ft

from ui.gui.views.settings_view import build_settings_view
from ui.gui.theme import get_theme_palette


class MockPage:
    """Mock simplificado de ft.Page para pruebas de vista sin dependencias externas."""
    def __init__(self):
        self.controls: List[Any] = []
        self.dialogs: List[Any] = []

    def add(self, *controls):
        self.controls.extend(controls)

    def update(self):
        pass


def _find_controls_by_type(root: ft.Control, target_type: type) -> List[Any]:
    """Recorre recursivamente el árbol de controles de Flet buscando instancias del tipo target_type."""
    found = []
    if isinstance(root, target_type):
        found.append(root)

    children = []
    if hasattr(root, "controls") and isinstance(root.controls, list):
        children.extend(root.controls)
    if hasattr(root, "content") and root.content is not None:
        children.append(root.content)

    for child in children:
        if isinstance(child, ft.Control):
            found.extend(_find_controls_by_type(child, target_type))

    return found


def test_build_settings_view_instantiation_and_render_controls():
    """(1) Renderizado exitoso de controles de Apariencia e Idioma."""
    page = MockPage()
    view = build_settings_view(
        current_theme="dark",
        current_lang="es",
        last_updated_str="Ajustes guardados hoy a las 15:30",
        on_theme_change=lambda t: None,
        on_language_change=lambda l: None,
        on_reset_click=lambda: None,
    )
    page.add(view)

    assert len(page.controls) == 1
    # Debe contener botones, textos de secciones e iconos
    texts = _find_controls_by_type(view, ft.Text)
    text_values = [t.value for t in texts if t.value]

    assert any("APARIENCIA" in tv.upper() for tv in text_values)
    assert any("IDIOMA" in tv.upper() for tv in text_values)
    assert any("VALORES PREDETERMINADOS" in tv.upper() for tv in text_values)
    assert any("Modo Oscuro" in tv for tv in text_values)
    assert any("Modo Claro" in tv for tv in text_values)
    assert any("Español" in tv for tv in text_values)
    assert any("English" in tv for tv in text_values)


def test_settings_view_active_card_highlighting():
    """(2) Resaltado correcto de la tarjeta activa en Modo Oscuro y Español."""
    view_dark_es = build_settings_view(
        current_theme="dark",
        current_lang="es",
        on_theme_change=lambda t: None,
        on_language_change=lambda l: None,
        on_reset_click=lambda: None,
    )

    palette = get_theme_palette("dark")
    accent = palette["accent"]
    accent_soft = palette["accent_soft"]

    containers = _find_controls_by_type(view_dark_es, ft.Container)
    # Filtrar solo contenedores de selección (tienen ink=True)
    choice_cards = [c for c in containers if getattr(c, "ink", False) is True]

    # Debe haber 4 tarjetas: Dark, Light, ES, EN
    assert len(choice_cards) == 4

    # Las activas (Dark y ES) deben tener el fondo acentuado suave y borde acento
    active_cards = [c for c in choice_cards if c.bgcolor == accent_soft]
    inactive_cards = [c for c in choice_cards if c.bgcolor != accent_soft]

    assert len(active_cards) == 2
    assert len(inactive_cards) == 2


def test_settings_view_callbacks_on_inactive_card_click():
    """(3) Emisión de callbacks al pulsar tarjetas no activas."""
    theme_emitted = []
    lang_emitted = []

    view = build_settings_view(
        current_theme="dark",
        current_lang="es",
        on_theme_change=lambda t: theme_emitted.append(t),
        on_language_change=lambda l: lang_emitted.append(l),
        on_reset_click=lambda: None,
    )

    containers = _find_controls_by_type(view, ft.Container)
    choice_cards = [c for c in containers if getattr(c, "ink", False) is True]

    # Simular clic en todas las tarjetas
    for card in choice_cards:
        if card.on_click:
            card.on_click(None)

    # Solo las tarjetas no activas (Light y EN) deben haber emitido eventos
    assert "light" in theme_emitted
    assert "en" in lang_emitted


def test_settings_view_ignores_click_on_already_active_card():
    """(4) Ignorado de eventos al pulsar la tarjeta que ya está activa."""
    theme_emitted = []
    lang_emitted = []

    view = build_settings_view(
        current_theme="dark",
        current_lang="es",
        on_theme_change=lambda t: theme_emitted.append(t),
        on_language_change=lambda l: lang_emitted.append(l),
        on_reset_click=lambda: None,
    )

    # Obtenemos la tarjeta activa de tema oscuro (la primera)
    containers = _find_controls_by_type(view, ft.Container)
    choice_cards = [c for c in containers if getattr(c, "ink", False) is True]

    # Card 0 es Dark (ya activa), Card 2 es ES (ya activa)
    dark_card = choice_cards[0]
    es_card = choice_cards[2]

    dark_card.on_click(None)
    es_card.on_click(None)

    assert "dark" not in theme_emitted
    assert "es" not in lang_emitted


def test_settings_view_reset_button_callback():
    """(5) Callback emitido al pulsar el botón de restablecer valores de fábrica."""
    reset_called = []

    view = build_settings_view(
        current_theme="dark",
        current_lang="es",
        on_theme_change=lambda t: None,
        on_language_change=lambda l: None,
        on_reset_click=lambda: reset_called.append(True),
    )

    buttons = _find_controls_by_type(view, ft.OutlinedButton)
    assert len(buttons) >= 1
    reset_btn = buttons[0]

    assert reset_btn.on_click is not None
    reset_btn.on_click(None)

    assert len(reset_called) == 1
    assert reset_called[0] is True
