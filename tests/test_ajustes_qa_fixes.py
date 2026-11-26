from datetime import datetime
import logging
import time
from unittest.mock import MagicMock

import flet as ft

from ui.gui.theme import get_theme_palette
from ui.gui.views.files_view import build_files_view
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
