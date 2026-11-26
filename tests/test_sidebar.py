import flet as ft
import pytest

from ui.gui.views.sidebar import build_sidebar


def test_build_sidebar_structure_and_controls():
    sidebar = build_sidebar(current_section="inicio", queue_count=0)
    assert isinstance(sidebar, ft.Container)
    assert sidebar.width == 196

    texts = []
    
    def extract_texts(ctrl):
        if hasattr(ctrl, "value") and ctrl.value:
            texts.append(ctrl.value)
        if hasattr(ctrl, "content") and ctrl.content:
            extract_texts(ctrl.content)
        if hasattr(ctrl, "controls") and ctrl.controls:
            for child in ctrl.controls:
                extract_texts(child)

    extract_texts(sidebar)
    
    assert any("CODA" in t for t in texts)
    assert any("TU ESPACIO" in t for t in texts)
    assert any("Inicio" in t for t in texts)
    assert any("Descargas" in t for t in texts)
    assert any("Archivos" in t for t in texts)
    assert any("Ajustes" in t for t in texts)
    assert any("Solo descargas" in t for t in texts)
    assert any("CODA · v1.0" in t for t in texts)


def test_build_sidebar_queue_count_badge():
    sidebar_with_badge = build_sidebar(current_section="descargas", queue_count=3)
    texts = []
    
    def extract_texts(ctrl):
        if hasattr(ctrl, "value") and ctrl.value:
            texts.append(ctrl.value)
        if hasattr(ctrl, "content") and ctrl.content:
            extract_texts(ctrl.content)
        if hasattr(ctrl, "controls") and ctrl.controls:
            for child in ctrl.controls:
                extract_texts(child)

    extract_texts(sidebar_with_badge)
    assert "3" in texts


def test_build_sidebar_callbacks():
    clicked_sections = []

    def on_nav(section: str):
        clicked_sections.append(section)

    sidebar = build_sidebar(
        current_section="inicio",
        queue_count=0,
        on_navigate=on_nav,
    )
    
    buttons = []
    
    def extract_buttons(ctrl):
        if hasattr(ctrl, "data") and ctrl.data in ("inicio", "descargas", "archivos", "ajustes"):
            buttons.append(ctrl)
        if hasattr(ctrl, "content") and ctrl.content:
            extract_buttons(ctrl.content)
        if hasattr(ctrl, "controls") and ctrl.controls:
            for child in ctrl.controls:
                extract_buttons(child)

    extract_buttons(sidebar)
    assert len(buttons) == 4

    for btn in buttons:
        if btn.on_click:
            btn.on_click(None)

    assert "inicio" in clicked_sections
    assert "descargas" in clicked_sections
    assert "archivos" in clicked_sections
    assert "ajustes" in clicked_sections


def test_build_sidebar_dynamic_translations_en():
    """Verifica que el sidebar traduzca sus textos a inglés cuando lang='en'."""
    sidebar_en = build_sidebar(current_section="ajustes", queue_count=0, lang="en")
    texts = []

    def extract_texts(ctrl):
        if hasattr(ctrl, "value") and ctrl.value:
            texts.append(ctrl.value)
        if hasattr(ctrl, "content") and ctrl.content:
            extract_texts(ctrl.content)
        if hasattr(ctrl, "controls") and ctrl.controls:
            for child in ctrl.controls:
                extract_texts(child)

    extract_texts(sidebar_en)

    assert any("Home" in t for t in texts)
    assert any("Downloads" in t for t in texts)
    assert any("Files" in t for t in texts)
    assert any("Settings" in t for t in texts)
    assert any("Downloads only" in t for t in texts)


def test_build_sidebar_theme_adaptation():
    """Verifica que el sidebar adapte su color de fondo a la paleta clara u oscura."""
    sidebar_dark = build_sidebar(theme_mode="dark")
    sidebar_light = build_sidebar(theme_mode="light")

    assert sidebar_dark.bgcolor != sidebar_light.bgcolor
    assert sidebar_light.bgcolor == "#F5F6F8"
