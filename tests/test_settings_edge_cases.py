"""Exercise preference changes and recovery through the UI and storage."""

from datetime import datetime
import errno
from io import StringIO
import json
from pathlib import Path
import sys
from threading import Event, Thread
from unittest.mock import MagicMock, patch

import flet as ft
import pytest

from controllers.gui_controller import GUIController
from core.events import DownloadPhase, ProgressEvent
from core.queue_manager import QueueItem, QueueItemStatus
from tests.test_flet_view import MockPage, _find_controls, _visible_texts
from ui.gui.flet_view import FletView
from ui.gui.theme import get_theme_palette
from ui.terminal_view import TerminalView
from utils.settings_manager import load_settings_or_default, save_settings_atomic


NOW = datetime(2026, 11, 26, 10)
PLAYLIST_URL = "https://www.youtube.com/playlist?list=PLedgecases123"


@pytest.fixture
def settings_file(tmp_path):
    path = tmp_path / "settings.json"
    load_settings_or_default(path, NOW)
    return path


@pytest.fixture
def gui(settings_file):
    view = FletView(settings_file=settings_file)
    page = MockPage()
    view.init_page(page)
    return view, page


def _playlist_item(status=QueueItemStatus.PENDING):
    return QueueItem(
        "playlist", "Test playlist", PLAYLIST_URL, "youtube", "mp3", "192", 0,
        "", status=status,
    )


def _active_view(view, event):
    view.show_queue_state([_playlist_item(QueueItemStatus.ACTIVE)])
    view.navigate_to_section("descargas")
    view.on_progress(event)


def test_theme_change_preserves_active_progress(gui):
    view, page = gui
    event = ProgressEvent(DownloadPhase.DOWNLOADING, 42.5, 2048, 65)
    _active_view(view, event)
    before = _visible_texts(page.controls)

    view.handle_theme_change("light")

    assert page.theme_mode is ft.ThemeMode.LIGHT
    bars = _find_controls(page.controls, ft.ProgressBar)
    assert any(bar.value == 0.425 for bar in bars)
    assert view._content_container.bgcolor == get_theme_palette("light")["bg_app"]
    assert view.active_progress is event
    assert _visible_texts(page.controls) == before


def test_language_change_repaints_current_conversion_without_new_event(gui, monkeypatch):
    view, page = gui
    event = ProgressEvent(DownloadPhase.CONVERTING, 67)
    _active_view(view, event)
    assert "Conversión" in _visible_texts(page.controls)
    frames = []
    monkeypatch.setattr(page, "update", lambda: frames.append(_visible_texts(page.controls)))

    view.handle_language_change("en")

    assert view.active_progress is event
    assert len(frames) == 1
    assert "Converting" in frames[0]
    assert "Conversión" not in frames[0]
    assert "67.0%" in frames[0]


@pytest.mark.parametrize("error_number", [errno.EROFS, errno.ENOSPC], ids=["read-only", "disk-full"])
def test_failed_write_applies_settings_in_memory_and_warns(gui, settings_file, error_number, caplog):
    view, page = gui
    previous = settings_file.read_bytes()

    with patch("utils.settings_manager.open", side_effect=OSError(error_number, "Write failed")):
        view.handle_language_change("en")
        view.handle_theme_change("light")

    assert view.settings["language"] == "en"
    assert view.settings["theme"] == "light"
    assert page.theme_mode is ft.ThemeMode.LIGHT
    assert page.snack_bar.content.value == "Could not save to disk. Settings apply to this session only."
    assert settings_file.read_bytes() == previous
    assert "Failed to write settings to disk" in caplog.text


def test_interruption_before_replace_preserves_previous_json(settings_file):
    previous = settings_file.read_bytes()
    temporary = settings_file.with_suffix(".tmp")

    def interrupt_replace(source, target):
        assert source == temporary and target == settings_file
        assert json.loads(source.read_bytes())["theme"] == "light"
        assert target.read_bytes() == previous
        raise InterruptedError(errno.EINTR, "Interrupted before atomic replace")

    with patch("utils.settings_manager.os.replace", side_effect=interrupt_replace) as replace:
        result = save_settings_atomic(settings_file, {"theme": "light", "language": "en"}, NOW)

    replace.assert_called_once()
    assert result["en_disco"] is False
    assert settings_file.read_bytes() == previous
    assert not temporary.exists()


def test_invalid_manual_preferences_are_repaired_on_disk(settings_file):
    settings_file.write_text(
        '{"theme": "neon", "lang": "fr", "updated_at": "invalid"}', encoding="utf-8",
    )

    repaired, recovered = load_settings_or_default(settings_file, NOW)

    assert recovered
    assert repaired == {"theme": "dark", "language": "es", "updated_at": NOW.isoformat()}
    assert json.loads(settings_file.read_bytes()) == repaired
    assert load_settings_or_default(settings_file, NOW) == (repaired, False)


def test_redirected_terminal_reads_persisted_language(settings_file, monkeypatch):
    save_settings_atomic(settings_file, {"theme": "dark", "language": "en"}, NOW)
    stdout = StringIO()
    monkeypatch.setattr(sys, "stdout", stdout)
    monkeypatch.delenv("FORCE_COLOR", raising=False)
    monkeypatch.delenv("TTY_COMPATIBLE", raising=False)
    view = TerminalView(settings_file=settings_file, hoy=NOW)

    view.show_playlist_summary({"playlist_title": "Café"}, Path("downloads"))

    assert not stdout.isatty()
    assert "Playlist summary: Café" in stdout.getvalue()
    assert "\x1b" not in stdout.getvalue()


def test_playlist_continues_across_language_change(gui, tmp_path, monkeypatch):
    view, page = gui
    controller = GUIController(view, tmp_path, autostart_worker=False)
    view.set_controller(controller)
    controller.encolar_tarea(_playlist_item())
    first_track_active = Event()
    resume_playlist = Event()
    second_track_text = []
    processed = []
    extractor = MagicMock()
    extractor.__enter__.return_value.extract_info.return_value = {
        "title": "Test playlist",
        "entries": [{"id": "first", "title": "First"}, {"id": "second", "title": "Second"}],
    }

    def download_track(url, output_dir, *, audio_format, on_progress):
        name = url.rsplit("=", 1)[-1]
        processed.append(name)
        on_progress(ProgressEvent(DownloadPhase.CONVERTING, 50))
        if name == "first":
            first_track_active.set()
            if not resume_playlist.wait(timeout=5):
                raise TimeoutError("Playlist was not resumed")
        else:
            second_track_text.extend(_visible_texts(page.controls))
        return {"success": True, "title": name}

    monkeypatch.setattr("core.downloader.yt_dlp.YoutubeDL", lambda options: extractor)
    monkeypatch.setattr("core.downloader.find_ffmpeg", lambda: "ffmpeg")
    monkeypatch.setattr("core.downloader.download_audio_from_youtube", download_track)
    worker = Thread(target=controller._process_next_queue_item, daemon=True)
    worker.start()
    try:
        assert first_track_active.wait(timeout=5)
        assert controller.hay_tarea_activa()
        assert "Conversión" in _visible_texts(page.controls)
        view.handle_language_change("en")
        assert "Converting" in _visible_texts(page.controls)
        assert view.active_progress.current_item == 1
    finally:
        resume_playlist.set()
        worker.join(timeout=5)

    assert not worker.is_alive()
    assert processed == ["first", "second"]
    assert "Converting" in second_track_text
    assert "Conversión" not in second_track_text
    assert view.active_progress.current_item == view.active_progress.total_items == 2
    assert controller.cola_descargas[0].status is QueueItemStatus.COMPLETED
    assert page.snack_bar.content.value == "Playlist completed: 2 track(s)"
