"""Regression coverage for hot theme and language changes in every visible view."""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import flet as ft
import pytest

import main
from core.events import DownloadPhase, ProgressEvent
from core.queue_manager import QueueItem, QueueItemStatus
from tests.test_flet_view import MockPage, _find_controls, _visible_texts
from ui.cli import build_parser
from ui.gui.flet_view import FletView
from ui.gui.theme import get_theme_palette


def _new_view(tmp_path: Path) -> tuple[FletView, MockPage]:
    view = FletView(settings_file=tmp_path / "settings.json")
    page = MockPage()
    view.init_page(page)
    return view, page


def _active_item() -> QueueItem:
    return QueueItem(
        "active", "Song", "https://youtube.com/watch?v=abc", "youtube", "mp3",
        "192", 0, "03:00", status=QueueItemStatus.ACTIVE,
    )


def test_light_theme_rebuilds_files_and_search_with_light_palette(tmp_path: Path):
    view, _ = _new_view(tmp_path)
    palette = get_theme_palette("light")

    for section in ("archivos", "busqueda"):
        view.navigate_to_section(section)
        view.handle_theme_change("light")
        containers = _find_controls(view._content_container, ft.Container)

        assert view._content_container.bgcolor == palette["bg_app"]
        assert any(control.bgcolor == palette["surface"] for control in containers)
        assert not any(control.bgcolor == "#16181D" for control in containers)


def test_english_rebuilds_files_search_and_active_download_texts(tmp_path: Path):
    view, page = _new_view(tmp_path)
    view.show_queue_state([_active_item()])
    view.active_progress = ProgressEvent(DownloadPhase.CONVERTING, 50)

    for section, expected, forbidden in (
        ("archivos", "Downloads library", "Archivos descargados"),
        ("busqueda", "Search by name", "Descarga tu música"),
        ("descargas", "Converting", "Conversión"),
    ):
        view.navigate_to_section(section)
        view.handle_language_change("en")
        texts = _visible_texts(page.controls)
        assert expected in texts
        assert forbidden not in texts


def test_search_draft_survives_settings_and_preference_changes(tmp_path: Path):
    view, _ = _new_view(tmp_path)
    view.navigate_to_section("busqueda")
    field = _find_controls(view._content_container, ft.TextField)[0]
    field.value = "Daft Punk Get Lucky"
    field.on_change(SimpleNamespace(control=field))

    view.navigate_to_section("ajustes")
    view.handle_theme_change("light")
    view.handle_language_change("en")
    view.navigate_to_section("busqueda")

    restored = _find_controls(view._content_container, ft.TextField)[0]
    assert restored.value == "Daft Punk Get Lucky"


def test_spanish_parser_help_has_no_default_english_headings():
    help_text = build_parser("es").format_help()

    assert "argumentos posicionales:" in help_text
    assert "opciones:" in help_text
    assert "positional arguments:" not in help_text
    assert "options:" not in help_text


def test_english_parser_help_and_cancellation_are_fully_localized(capsys):
    help_text = build_parser("en").format_help()
    assert "positional arguments:" in help_text
    assert "options:" in help_text

    with patch("main.resolve_active_language", return_value="en"), patch(
        "main.parse_arguments", side_effect=KeyboardInterrupt
    ):
        with pytest.raises(SystemExit) as exit_info:
            main.main()

    assert exit_info.value.code == 0
    assert "Operation cancelled." in capsys.readouterr().out
