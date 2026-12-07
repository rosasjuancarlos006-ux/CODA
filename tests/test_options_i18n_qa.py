import time
from unittest.mock import MagicMock

import flet as ft

from ui.gui.flet_view import FletView, _find_control_by_data
from ui.gui.views.options_view import build_options_view
from utils.i18n import TRANSLATION_CATALOG


def _visible_strings(control) -> list[str]:
    """Collect every user-facing string, including Radio labels and TextField hints."""
    strings: list[str] = []

    value = getattr(control, "value", None)
    if isinstance(value, str) and value:
        strings.append(value)

    label = getattr(control, "label", None)
    if isinstance(label, str) and label:
        strings.append(label)

    hint = getattr(control, "hint_text", None)
    if isinstance(hint, str) and hint:
        strings.append(hint)

    content = getattr(control, "content", None)
    if content is not None:
        strings.extend(_visible_strings(content))

    for child in getattr(control, "controls", None) or []:
        strings.extend(_visible_strings(child))

    return strings


def test_options_view_english_translates_all_visible_strings():
    view = build_options_view(
        track_info={
            "title": "Bohemian Rhapsody",
            "artist": "Queen",
            "duration_str": "05:55",
            "is_playlist": True,
        },
        lang="en",
    )
    texts = _visible_strings(view)

    for expected in (
        "Download options",
        "Configure settings before starting",
        "Source platform",
        "Audio format",
        "Quality: Automatic (best available)",
        "Song limit (0 = all)",
        "Leave empty or 0 to download all songs",
        "Cancel",
        "Start download",
        "Duration: 05:55",
        "YouTube Music (Official)",
        "Destination: downloads/",
    ):
        assert expected in texts, f"Missing English string: {expected}"

    for stale in (
        "Opciones de descarga",
        "Plataforma de origen",
        "Formato de audio de salida",
        "Iniciar descarga",
        "Duración:",
        "Pista individual",
        "Oficial",
        "Destino:",
        "Dejar vacío",
    ):
        assert not any(stale in text for text in texts), f"Spanish text leaked: {stale}"


def test_options_view_defaults_to_spanish_for_backward_compatibility():
    view = build_options_view(track_info={"title": "Prueba", "artist": "Artista"})
    texts = _visible_strings(view)

    assert "Opciones de descarga" in texts
    assert "Plataforma de origen" in texts
    assert "Iniciar descarga" in texts
    assert "Cancelar" in texts
    assert "Download options" not in texts


def test_options_catalog_is_symmetric_between_languages():
    assert set(TRANSLATION_CATALOG["es"]["options"]) == set(TRANSLATION_CATALOG["en"]["options"])


def test_flet_view_uses_saved_english_language_for_options_cold(tmp_path):
    settings_file = tmp_path / "settings.json"
    settings_file.write_text(
        '{"theme": "dark", "language": "en", "updated_at": "2026-12-07T12:00:00"}',
        encoding="utf-8",
    )

    view = FletView(settings_file=settings_file)
    assert view.current_lang == "en"

    view.selected_track_for_options = {"title": "Song", "artist": "Artist"}
    texts = _visible_strings(view._get_section_content("opciones"))

    assert "Download options" in texts
    assert "Start download" in texts
    assert "Opciones de descarga" not in texts


def test_flet_view_hot_language_change_translates_options_and_keeps_draft(tmp_path):
    page = MagicMock()
    page.overlay = []
    page.controls = []
    page.update = MagicMock()
    page.show_dialog = MagicMock()

    view = FletView(settings_file=tmp_path / "settings.json")
    view.page = page
    view.current_section = "opciones"
    view.selected_track_for_options = {
        "title": "Mi playlist",
        "artist": "Artista",
        "duration_str": "--:--",
        "is_playlist": True,
    }
    view._content_container = ft.Container(expand=True, content=view._get_section_content("opciones"))

    platform_group = _find_control_by_data(view._content_container, "platform_radios")
    format_group = _find_control_by_data(view._content_container, "format_radios")
    limit_input = _find_control_by_data(view._content_container, "playlist_limit_input")
    assert platform_group is not None
    assert format_group is not None
    assert limit_input is not None

    platform_group.value = "youtube_music"
    format_group.value = "m4a"
    limit_input.value = "7"

    started = time.perf_counter()
    view.handle_language_change("en")
    elapsed_ms = (time.perf_counter() - started) * 1000.0

    assert elapsed_ms < 150.0, f"Language switch took {elapsed_ms:.2f} ms (>= 150 ms)"

    rebuilt = view._content_container.content
    texts = _visible_strings(rebuilt)
    assert "Download options" in texts
    assert "Opciones de descarga" not in texts

    assert _find_control_by_data(rebuilt, "platform_radios").value == "youtube_music"
    assert _find_control_by_data(rebuilt, "format_radios").value == "m4a"
    assert _find_control_by_data(rebuilt, "playlist_limit_input").value == "7"


def test_flet_view_theme_change_keeps_options_draft(tmp_path):
    page = MagicMock()
    page.overlay = []
    page.controls = []
    page.update = MagicMock()
    page.show_dialog = MagicMock()

    view = FletView(settings_file=tmp_path / "settings.json")
    view.page = page
    view.current_section = "opciones"
    view.selected_track_for_options = {"title": "Mi playlist", "is_playlist": True}
    view._content_container = ft.Container(expand=True, content=view._get_section_content("opciones"))

    original = view._content_container.content
    _find_control_by_data(original, "format_radios").value = "opus"

    view.handle_theme_change("light")

    rebuilt = view._content_container.content
    assert rebuilt is not original
    assert _find_control_by_data(rebuilt, "format_radios").value == "opus"
