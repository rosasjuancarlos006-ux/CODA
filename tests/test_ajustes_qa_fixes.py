from datetime import datetime
import logging
import time
from unittest.mock import MagicMock

import flet as ft

from ui.gui.theme import get_theme_palette
from ui.gui.views.files_view import build_files_view
from ui.gui.views.options_view import build_options_view
from ui.gui.views.search_view import build_search_view
from ui.gui.flet_view import FletView
from utils.settings_manager import validate_and_normalize_settings


def _collect_texts(control) -> list[str]:
    texts = []
    if isinstance(control, ft.Text) and control.value is not None:
        texts.append(str(control.value))
    if hasattr(control, "content") and control.content is not None:
        texts.extend(_collect_texts(control.content))
    if hasattr(control, "controls") and control.controls:
        for child in control.controls:
            texts.extend(_collect_texts(child))
    if hasattr(control, "columns") and control.columns:
        for col in control.columns:
            if hasattr(col, "label") and col.label is not None:
                texts.extend(_collect_texts(col.label))
    return texts


def test_files_view_light_mode_and_english(tmp_path):
    view = build_files_view(
        downloads_dir=tmp_path,
        lang="en",
        theme_mode="light",
    )
    texts = _collect_texts(view)
    assert "Downloads library" in texts
    assert "Open downloads folder" in texts
    assert "New download" in texts
    assert "Archivos descargados" not in texts
    assert "Abrir carpeta" not in texts

    light_pal = get_theme_palette("light")
    # Header open_folder_btn should use light surface color
    header_row = view.content.controls[0]
    buttons_row = header_row.controls[1]
    open_folder_btn = buttons_row.controls[0]
    assert open_folder_btn.bgcolor == light_pal["surface"]


def test_search_view_light_mode_english_and_draft():
    sample_results = [
        {"id": "abc", "title": "Get Lucky", "artist": "Daft Punk", "duration_str": "4:08"}
    ]
    captured = []
    view = build_search_view(
        initial_query="Daft Punk",
        results=sample_results,
        on_query_change=captured.append,
        lang="en",
        theme_mode="light",
    )
    texts = _collect_texts(view)
    assert "Search by name" in texts
    assert "Search" in texts
    assert "Choose audio" in texts
    assert "Buscar por nombre" not in texts
    assert "Elegir audio" not in texts

    light_pal = get_theme_palette("light")
    input_card = view.content.controls[2]
    assert input_card.bgcolor == light_pal["surface"]
    search_input = input_card.content.controls[1]
    assert search_input.value == "Daft Punk"


def test_flet_view_preserves_search_draft_and_meets_150ms_threshold(tmp_path):
    page = MagicMock()
    page.overlay = []
    page.controls = []
    page.update = MagicMock()
    view = FletView()
    view.output_dir = tmp_path
    view.page = page
    view.settings_file = tmp_path / "settings.json"

    view._handle_search_draft_query_change("Bohemian Rhapsody")
    assert view.draft_search_query == "Bohemian Rhapsody"

    t0 = time.perf_counter()
    view.handle_theme_change("light")
    theme_elapsed_ms = (time.perf_counter() - t0) * 1000.0

    t1 = time.perf_counter()
    view.handle_language_change("en")
    lang_elapsed_ms = (time.perf_counter() - t1) * 1000.0

    assert theme_elapsed_ms < 150.0, f"Theme switch took {theme_elapsed_ms:.2f} ms (>= 150 ms)"
    assert lang_elapsed_ms < 150.0, f"Language switch took {lang_elapsed_ms:.2f} ms (>= 150 ms)"
    assert view.draft_search_query == "Bohemian Rhapsody"


def _options_actions_row(view):
    """Return the only Row directly under the options form (the action buttons)."""
    return next(control for control in view.content.controls if isinstance(control, ft.Row))


def test_options_view_light_mode_uses_light_palette():
    pal = get_theme_palette("light")
    view = build_options_view(
        track_info={
            "title": "Prueba",
            "artist": "Artista",
            "is_playlist": True,
            "playlist_limit": 5,
        },
        theme_mode="light",
    )
    controls = view.content.controls

    header = controls[0]
    assert header.controls[0].color == pal["text_primary"]
    assert header.controls[1].color == pal["text_muted"]

    summary = controls[1]
    assert summary.bgcolor == pal["surface"]
    assert summary.content.controls[0].bgcolor == pal["accent_soft"]

    platform_section = controls[2]
    assert platform_section.bgcolor == pal["surface"]
    platform_radios = platform_section.content.controls[1].content.controls
    assert all(radio.label_style.color == pal["text_primary"] for radio in platform_radios)

    format_section = controls[3]
    assert format_section.bgcolor == pal["surface"]
    format_radios = format_section.content.controls[1].content.controls
    assert all(radio.label_style.color == pal["text_primary"] for radio in format_radios)

    limit_input = controls[4].content.controls[1]
    assert limit_input.bgcolor == pal["surface"]
    assert limit_input.border_color == pal["border"]
    assert limit_input.text_style.color == pal["text_primary"]

    start_btn = _options_actions_row(view).controls[1]
    assert start_btn.bgcolor == pal["accent"]

    footer = controls[-1]
    assert footer.bgcolor == pal["surface"]


def test_options_view_dark_mode_uses_dark_palette_by_default():
    pal = get_theme_palette("dark")
    view = build_options_view(track_info={"title": "Prueba", "artist": "Artista"})

    assert view.content.controls[1].bgcolor == pal["surface"]
    assert _options_actions_row(view).controls[1].bgcolor == pal["accent"]

    radio = view.content.controls[2].content.controls[1].content.controls[0]
    assert radio.label_style.color == pal["text_primary"]


def test_flet_view_propagates_theme_to_options_section(tmp_path):
    page = MagicMock()
    page.overlay = []
    page.controls = []
    page.update = MagicMock()
    view = FletView(settings_file=tmp_path / "settings.json")
    view.page = page
    view.output_dir = tmp_path
    view.current_theme = "light"
    view.selected_track_for_options = {"title": "Prueba", "artist": "Artista"}

    options = view._get_section_content("opciones")

    assert options.content.controls[1].bgcolor == get_theme_palette("light")["surface"]
    view.current_theme = "dark"
    options = view._get_section_content("opciones")
    assert options.content.controls[1].bgcolor == get_theme_palette("dark")["surface"]


def test_flet_view_toasts_modals_and_close_dialog_follow_light_theme(tmp_path):
    page = MagicMock()
    page.overlay = []
    page.controls = []
    page.update = MagicMock()
    page.show_dialog = MagicMock()
    view = FletView(settings_file=tmp_path / "settings.json")
    view.page = page
    view.current_theme = "light"
    pal = get_theme_palette("light")

    view.show_toast("Listo")
    snack = page.show_dialog.call_args.args[0]
    assert snack.bgcolor == pal["surface"]
    assert snack.content.color == pal["text_primary"]
    assert snack.close_icon_color == pal["accent"]

    view.show_modal_error("Error", "Detalle", ["Aceptar"])
    error_dialog = page.show_dialog.call_args.args[0]
    assert error_dialog.bgcolor == pal["surface"]
    assert error_dialog.title.color == pal["text_primary"]
    assert error_dialog.actions[0].bgcolor == pal["accent"]

    view.confirm_window_close()
    close_dialog = page.show_dialog.call_args.args[0]
    assert close_dialog.bgcolor == pal["surface"]
    assert close_dialog.title.color == pal["accent"]


def test_settings_manager_logs_warning_on_invalid_values(caplog):
    hoy = datetime(2026, 11, 26, 12, 0, 0)
    with caplog.at_level(logging.WARNING, logger="utils.settings_manager"):
        cleaned, corrected = validate_and_normalize_settings(
            {"theme": "sepia", "language": "fr"}, hoy
        )
    assert corrected is True
    assert cleaned["theme"] == "dark"
    assert cleaned["language"] == "es"
    assert any("Invalid theme value" in r.message for r in caplog.records)
    assert any("Invalid language value" in r.message for r in caplog.records)
