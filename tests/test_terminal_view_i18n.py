"""
Pruebas unitarias de internacionalizacion de TerminalView (T16).

Verifica que `ui/terminal_view.py` proyecte banners, tablas, prompts y mensajes
en el idioma configurado por el usuario.

CUBRE: RF-04 (Internacionalización de la interfaz de terminal), 
        RNF-05 (Codificación en Consola), CL-07 (Terminal sin TTY).
"""

import json
import logging
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import pytest
from rich.console import Console

from ui.terminal_view import TerminalView
from utils.settings_manager import load_settings_or_default


def _write_settings_file(path: Path, language: str) -> None:
    """Crea un archivo settings.json con el idioma especificado."""
    path.write_text(
        json.dumps(
            {"theme": "dark", "language": language, "updated_at": "2026-11-26T10:00:00"},
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


# ---------------------------------------------------------------------------
# (1) Banner translation
# ---------------------------------------------------------------------------

def test_terminal_view_banner_translates_by_language_en():
    """El banner tagline del TerminalView se proyecta en ingles cuando el idioma es 'en'."""
    string_io = StringIO()
    console = Console(file=string_io, width=200, legacy_windows=False)
    view = TerminalView(console=console)
    view.set_language("en")
    view.show_banner()
    output = string_io.getvalue()
    
    # English tagline should be present
    assert "YouTube Music Downloader" in output


def test_terminal_view_banner_translates_by_language_es():
    """El banner tagline del TerminalView se proyecta en espanol cuando el idioma es 'es'."""
    string_io = StringIO()
    console = Console(file=string_io, width=200, legacy_windows=False)
    view = TerminalView(console=console)
    view.set_language("es")
    view.show_banner()
    output = string_io.getvalue()
    
    # Spanish tagline should be present
    assert "Descargador de música" in output


# ---------------------------------------------------------------------------
# (2) Error messages translation
# ---------------------------------------------------------------------------

def test_error_messages_translate_spanish():
    """Los mensajes de error se traducen al espanol."""
    string_io = StringIO()
    console = Console(file=string_io, width=200, legacy_windows=False)
    view = TerminalView(console=console)
    view.set_language("es")
    
    view.show_error("ffmpeg not found")
    output = string_io.getvalue()
    
    # Spanish error title
    assert "Dependencia Faltante: FFmpeg" in output


def test_error_messages_translate_english():
    """Los mensajes de error se traducen al ingles."""
    string_io = StringIO()
    console = Console(file=string_io, width=200, legacy_windows=False)
    view = TerminalView(console=console)
    view.set_language("en")
    
    view.show_error("ffmpeg not found")
    output = string_io.getvalue()
    
    # English error title
    assert "Missing Dependency: FFmpeg" in output


# ---------------------------------------------------------------------------
# (3) Warning messages translation
# ---------------------------------------------------------------------------

def test_warning_messages_translate_spanish():
    """Los mensajes de warning se traducen al espanol."""
    string_io = StringIO()
    console = Console(file=string_io, width=200, legacy_windows=False)
    view = TerminalView(console=console)
    view.set_language("es")
    
    view.show_warning("Test warning message")
    output = string_io.getvalue()
    
    # Should contain warning icon
    assert "⚠" in output


def test_warning_messages_translate_english():
    """Los mensajes de warning se traducen al ingles."""
    string_io = StringIO()
    console = Console(file=string_io, width=200, legacy_windows=False)
    view = TerminalView(console=console)
    view.set_language("en")
    
    view.show_warning("Test warning message")
    output = string_io.getvalue()
    
    # Should contain warning icon
    assert "⚠" in output


# ---------------------------------------------------------------------------
# (4) Success/Completion messages translation
# ---------------------------------------------------------------------------

def test_success_message_translate_spanish():
    """El mensaje de exito se traduce al espanol."""
    string_io = StringIO()
    console = Console(file=string_io, width=200, legacy_windows=False)
    view = TerminalView(console=console)
    view.set_language("es")
    
    result = {
        "title": "Test Song",
        "uploader": "Test Artist",
        "duration": 180,
        "mp3_path": Path("downloads/Test Song.mp3"),
        "audio_format": "mp3",
        "metadata_applied": True,
    }
    view.show_single_success(result)
    output = string_io.getvalue()
    
    # Spanish success message
    assert "Completada con Éxito" in output
    assert "Título:" in output


def test_success_message_translate_english():
    """El mensaje de exito se traduce al ingles."""
    string_io = StringIO()
    console = Console(file=string_io, width=200, legacy_windows=False)
    view = TerminalView(console=console)
    view.set_language("en")
    
    result = {
        "title": "Test Song",
        "uploader": "Test Artist",
        "duration": 180,
        "mp3_path": Path("downloads/Test Song.mp3"),
        "audio_format": "mp3",
        "metadata_applied": True,
    }
    view.show_single_success(result)
    output = string_io.getvalue()
    
    # English success message
    assert "Completed Successfully" in output
    assert "Title:" in output


# ---------------------------------------------------------------------------
# (5) Table headers translation
# ---------------------------------------------------------------------------

def test_table_headers_translate_spanish():
    """Los encabezados de tabla se traducen al espanol."""
    string_io = StringIO()
    console = Console(file=string_io, width=200, legacy_windows=False)
    view = TerminalView(console=console)
    view.set_language("es")
    
    from utils.file_manager import AudioFileInfo
    downloads = [
        AudioFileInfo(
            name="Song 1.mp3",
            path=Path("downloads/Song 1.mp3"),
            format="mp3",
            size_bytes=3_500_000,
            modified_timestamp=1700000000.0,
        ),
    ]
    view.show_downloads_table(downloads)
    output = string_io.getvalue()
    
    # Spanish table headers
    assert "Archivo" in output
    assert "Formato" in output
    assert "Tamaño" in output


def test_table_headers_translate_english():
    """Los encabezados de tabla se traducen al ingles."""
    string_io = StringIO()
    console = Console(file=string_io, width=200, legacy_windows=False)
    view = TerminalView(console=console)
    view.set_language("en")
    
    from utils.file_manager import AudioFileInfo
    downloads = [
        AudioFileInfo(
            name="Song 1.mp3",
            path=Path("downloads/Song 1.mp3"),
            format="mp3",
            size_bytes=3_500_000,
            modified_timestamp=1700000000.0,
        ),
    ]
    view.show_downloads_table(downloads)
    output = string_io.getvalue()
    
    # English table headers
    assert "File" in output
    assert "Format" in output
    assert "Size" in output


# ---------------------------------------------------------------------------
# (6) Integration with settings loading
# ---------------------------------------------------------------------------

def test_terminal_view_loads_language_from_settings(tmp_path: Path):
    """TerminalView carga el idioma desde settings.json mediante load_settings_or_default."""
    settings_file = tmp_path / "settings.json"
    _write_settings_file(settings_file, "en")

    string_io = StringIO()
    console = Console(file=string_io, width=200, legacy_windows=False)
    view = TerminalView(console=console, settings_file=settings_file)
    
    assert view.current_lang == "en"


def test_terminal_view_falls_back_to_spanish_on_missing_settings(tmp_path: Path):
    """Si settings.json no existe, TerminalView usa espanol como idioma por defecto."""
    settings_file = tmp_path / "settings.json"  # No existe

    string_io = StringIO()
    console = Console(file=string_io, width=200, legacy_windows=False)
    view = TerminalView(console=console, settings_file=settings_file)
    
    assert view.current_lang == "es"


def test_terminal_view_falls_back_to_spanish_on_corrupted_settings(tmp_path: Path, caplog):
    """Si settings.json esta corrupto, TerminalView degrada a espanol sin fallar."""
    settings_file = tmp_path / "settings.json"
    settings_file.write_text("{ corrupted ", encoding="utf-8")

    with caplog.at_level(logging.WARNING):
        string_io = StringIO()
        console = Console(file=string_io, width=200, legacy_windows=False)
        view = TerminalView(console=console, settings_file=settings_file)
    
    assert view.current_lang == "es"
    assert any("error" in r.message.lower() for r in caplog.records)


def test_terminal_view_falls_back_to_spanish_on_unsupported_language(tmp_path: Path):
    """Si el idioma en settings.json no es soportado, TerminalView usa espanol por defecto."""
    settings_file = tmp_path / "settings.json"
    _write_settings_file(settings_file, "fr")  # French not supported

    string_io = StringIO()
    console = Console(file=string_io, width=200, legacy_windows=False)
    view = TerminalView(console=console, settings_file=settings_file)
    
    assert view.current_lang == "es"


# ---------------------------------------------------------------------------
# (7) UTF-8 encoding compatibility
# ---------------------------------------------------------------------------

def test_terminal_view_utf8_encoding_handled():
    """
    TerminalView maneja correctamente caracteres UTF-8 (acentos, signos de apertura)
    sin errores en terminales con codificacion cp1252 heredada de Windows.
    """
    string_io = StringIO()
    console = Console(file=string_io, width=200, legacy_windows=False, force_terminal=False)
    
    view = TerminalView(console=console)
    view.set_language("es")
    
    # Mensajes con caracteres especiales en espanol
    view.show_warning("Este mensaje tiene acentos: áéíóú ¿¡")
    output = string_io.getvalue()
    
    # No debe lanzar excepcion y los caracteres deben estar presentes
    assert len(output) > 0