"""Bilingual CLI and terminal acceptance tests for T17."""

from datetime import datetime
from io import BytesIO, StringIO, TextIOWrapper
import json
from pathlib import Path
import runpy
import sys

import pytest
from rich.console import Console

from ui.cli import parse_arguments
from ui import terminal_view
from ui.terminal_view import TerminalView
from utils.file_manager import AudioFileInfo


REFERENCE_DATE = datetime(2026, 11, 26, 10)


@pytest.fixture
def settings_file(tmp_path, monkeypatch, language):
    path = tmp_path / "settings.json"
    path.write_text(
        json.dumps({
            "theme": "dark",
            "language": language,
            "updated_at": REFERENCE_DATE.isoformat(),
        }),
        encoding="utf-8",
    )
    monkeypatch.setattr("config.SETTINGS_FILE", path)
    monkeypatch.setattr("ui.terminal_view.SETTINGS_FILE", path)
    return path


@pytest.mark.parametrize(
    "language, description, option_help, other_description",
    [
        ("es", "Descargador de música", "Directorio de destino personalizado", "Music and playlist downloader"),
        ("en", "Music and playlist downloader", "Custom destination directory", "Descargador de música"),
    ],
    ids=["es", "en"],
)
def test_help_uses_saved_language(
    language, description, option_help, other_description, settings_file, capsys,
):
    with pytest.raises(SystemExit) as exit_info:
        parse_arguments(["--help"], hoy=REFERENCE_DATE)

    output = capsys.readouterr()
    help_text = " ".join(output.out.split())
    assert exit_info.value.code == 0
    assert description in help_text
    assert option_help in help_text
    assert other_description not in help_text
    assert output.err == ""


@pytest.mark.parametrize(
    "language, menu_title, menu_option, prompt, table_title, headers",
    [
        ("es", "Panel de Control", "Descargar música", "Selecciona una opción (1-3):",
         "Biblioteca de Descargas", ("Archivo", "Formato", "Tamaño", "Fecha")),
        ("en", "Control Panel", "Download music", "Select an option (1-3):",
         "Downloads Library", ("File", "Format", "Size", "Date")),
    ],
    ids=["es", "en"],
)
def test_menu_and_table_use_saved_language(
    language, menu_title, menu_option, prompt, table_title, headers,
    settings_file, monkeypatch,
):
    stdout = StringIO()
    monkeypatch.setattr(sys, "stdout", stdout)
    monkeypatch.setattr(sys, "stdin", StringIO("2\n"))
    console = Console(width=100, force_terminal=False)
    view = TerminalView(console=console, hoy=REFERENCE_DATE)

    assert view.show_main_menu() == "2"
    menu = stdout.getvalue()
    assert menu_title in menu
    assert menu_option in menu
    assert menu.rstrip().endswith(prompt)

    track = AudioFileInfo("Canción.mp3", Path("downloads/Canción.mp3"), "mp3", 1024, 0)
    view.show_downloads_table([track])
    table = stdout.getvalue()[len(menu):]
    assert table_title in table
    for header in headers:
        assert header in table
    assert "Canción.mp3" in table
    assert "MP3" in table
    assert "1.0 KB" in table


@pytest.mark.parametrize("language", ["es"])
def test_legacy_windows_stdout_is_reconfigured_to_utf8(settings_file, monkeypatch):
    raw = BytesIO()
    with TextIOWrapper(raw, encoding="cp1252", errors="strict") as stdout:
        with monkeypatch.context() as patch:
            patch.setattr(sys, "stdout", stdout)
            # Run the module's startup configuration against a real legacy stream.
            module = runpy.run_path(terminal_view.__file__)
            view = module["TerminalView"](hoy=REFERENCE_DATE)
            view.show_banner()
            view.show_warning("Canción: ¿búho? ♫")

        stdout.flush()
        assert stdout.encoding == "utf-8"
        assert stdout.errors == "replace"
        assert "Canción: ¿búho? ♫" in raw.getvalue().decode("utf-8")


@pytest.mark.parametrize(
    "language, message",
    [("es", "Canción: ¿búho?"), ("en", "Track: café")],
    ids=["es", "en"],
)
def test_redirected_stdout_has_no_terminal_escape_codes(
    language, message, settings_file, monkeypatch,
):
    stdout = StringIO()
    monkeypatch.setattr(sys, "stdout", stdout)
    monkeypatch.delenv("FORCE_COLOR", raising=False)
    monkeypatch.delenv("TTY_COMPATIBLE", raising=False)
    view = TerminalView(hoy=REFERENCE_DATE)

    assert not sys.stdout.isatty()
    view.show_warning(message)

    output = stdout.getvalue()
    assert message in output
    assert "\x1b" not in output
    assert "\r" not in output
    assert "[yellow]" not in output
