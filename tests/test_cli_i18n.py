"""
Pruebas unitarias de la internacionalizacion del parser de argumentos de terminal (T15).

Verifica que `ui/cli.py`:
(1) Cargue previamente la preferencia de idioma desde `settings.json`.
(2) Construya `description`, `epilog` y los textos de ayuda (`help`) de todos los
    argumentos en el idioma activo.
(3) Degrade limpiamente a español ante archivos ausentes, corruptos o invalidos.
(4) Mantenga intacto el comportamiento de parseo de argumentos.

Cubre: RF-04 (Internacionalizacion de la interfaz de terminal - alcance hibrido).
"""

import json
import logging
from datetime import datetime
from pathlib import Path

import pytest

import ui.cli as cli
from utils.i18n import resolve_i18n_message


def _write_settings(path: Path, language: str, theme: str = "dark") -> Path:
    """Escribe un `settings.json` valido con el idioma indicado."""
    path.write_text(
        json.dumps(
            {
                "theme": theme,
                "language": language,
                "updated_at": "2026-11-26T10:00:00",
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return path


def _render_help(parser) -> str:
    """Renderiza la ayuda del parser con un ancho de terminal amplio y estable."""
    formatter = parser._get_formatter()
    formatter._width = 300
    return parser.format_help()


def _normalize(text: str) -> str:
    """Colapsa espacios para neutralizar el ajuste de linea que aplica argparse."""
    return " ".join(text.split())


# ---------------------------------------------------------------------------
# (1) Resolucion del idioma activo desde settings.json
# ---------------------------------------------------------------------------

def test_resolve_active_language_reads_settings_file(tmp_path: Path):
    """La preferencia de idioma guardada se carga desde `settings.json`."""
    settings_file = _write_settings(tmp_path / "settings.json", "en")

    lang = cli.resolve_active_language(settings_file, hoy=datetime(2026, 11, 26, 10, 0, 0))

    assert lang == "en"


def test_resolve_active_language_defaults_to_spanish_when_file_missing(tmp_path: Path):
    """Si no existe `settings.json`, se degrada a español (idioma base de la Constitucion)."""
    settings_file = tmp_path / "settings.json"

    lang = cli.resolve_active_language(settings_file, hoy=datetime(2026, 11, 26, 10, 0, 0))

    assert lang == "es"


def test_resolve_active_language_falls_back_on_corrupted_file(tmp_path: Path, caplog):
    """Un `settings.json` corrupto o truncado dispara recuperacion limpia con warning en log."""
    settings_file = tmp_path / "settings.json"
    settings_file.write_text("{ corrupted: ", encoding="utf-8")

    with caplog.at_level(logging.WARNING):
        lang = cli.resolve_active_language(settings_file, hoy=datetime(2026, 11, 26, 10, 0, 0))

    assert lang == "es"
    assert any("error parsing settings json" in r.message.lower() for r in caplog.records)


def test_resolve_active_language_falls_back_on_unsupported_language(tmp_path: Path):
    """Un idioma no admitido en disco se normaliza al valor base español."""
    settings_file = _write_settings(tmp_path / "settings.json", "fr")

    lang = cli.resolve_active_language(settings_file, hoy=datetime(2026, 11, 26, 10, 0, 0))

    assert lang == "es"


def test_resolve_active_language_survives_unreadable_path(tmp_path: Path, caplog):
    """Ante un fallo inesperado de lectura, la CLI no debe abortar el arranque."""
    unusable = tmp_path / "no_dir" / "settings.json"
    unusable.parent.mkdir(parents=True, exist_ok=True)
    unusable.parent.chmod(0o000)

    try:
        with caplog.at_level(logging.WARNING):
            lang = cli.resolve_active_language(unusable, hoy=datetime(2026, 11, 26, 10, 0, 0))
    finally:
        unusable.parent.chmod(0o755)

    assert lang in ("es", "en")


# ---------------------------------------------------------------------------
# (2) Construccion del parser con textos internacionalizados
# ---------------------------------------------------------------------------

def test_build_parser_uses_spanish_texts():
    """Con idioma español, `description` y `epilog` provienen del catalogo `cli`."""
    parser = cli.build_parser("es")

    assert parser.description == resolve_i18n_message("es", "cli.prog_desc")
    assert parser.epilog == resolve_i18n_message("es", "cli.epilog")
    assert parser.description == "Coda - Descargador de música y playlists desde YouTube a MP3, M4A u OPUS"
    assert parser.epilog == "Ejecuta 'python main.py' sin parámetros para iniciar la aplicación."


def test_build_parser_uses_english_texts():
    """Con idioma inglés, `description` y `epilog` provienen del catalogo `cli`."""
    parser = cli.build_parser("en")

    assert parser.description == resolve_i18n_message("en", "cli.prog_desc")
    assert parser.epilog == resolve_i18n_message("en", "cli.epilog")
    assert parser.description == "Coda - Music and playlist downloader from YouTube to MP3, M4A or OPUS"
    assert parser.epilog == "Run 'python main.py' without arguments to launch the application."


def test_build_parser_localizes_every_argument_help():
    """Los seis argumentos (`query`, `--limit`, `--format`, `--output`, `--gui`, `--cli`) se traducen."""
    expected_keys = {
        "query": "cli.help_query",
        "limit": "cli.help_limit",
        "format": "cli.help_format",
        "output": "cli.help_output",
        "gui": "cli.help_gui",
        "cli": "cli.help_cli",
    }

    for lang in ("es", "en"):
        parser = cli.build_parser(lang)
        helps = {action.dest: action.help for action in parser._actions}
        for dest, key in expected_keys.items():
            assert helps.get(dest) == resolve_i18n_message(lang, key), f"{lang}/{dest}"


def test_build_parser_help_output_is_translated():
    """La ayuda renderizada (`--help`) incluye los textos del idioma activo."""
    help_es = _normalize(_render_help(cli.build_parser("es")))
    help_en = _normalize(_render_help(cli.build_parser("en")))

    assert resolve_i18n_message("es", "cli.help_query") in help_es
    assert resolve_i18n_message("es", "cli.help_limit") in help_es
    assert resolve_i18n_message("es", "cli.help_gui") in help_es

    assert resolve_i18n_message("en", "cli.help_query") in help_en
    assert resolve_i18n_message("en", "cli.help_limit") in help_en
    assert resolve_i18n_message("en", "cli.help_gui") in help_en

    # Ningún texto del otro idioma debe filtrarse en la ayuda renderizada.
    assert resolve_i18n_message("en", "cli.help_query") not in help_es
    assert resolve_i18n_message("es", "cli.help_query") not in help_en


def test_build_parser_descriptions_differ_between_languages():
    """Las ayudas en español e inglés son efectivamente distintas."""
    help_es = _normalize(_render_help(cli.build_parser("es")))
    help_en = _normalize(_render_help(cli.build_parser("en")))

    assert help_es != help_en
    assert resolve_i18n_message("es", "cli.prog_desc") in help_es
    assert resolve_i18n_message("en", "cli.prog_desc") in help_en


def test_build_parser_falls_back_to_spanish_for_unknown_language():
    """Un idioma desconocido en el constructor degrada a español sin fallar."""
    parser = cli.build_parser("de")

    assert parser.description == resolve_i18n_message("es", "cli.prog_desc")


# ---------------------------------------------------------------------------
# (3) Integracion de `parse_arguments` con la preferencia persistida
# ---------------------------------------------------------------------------

def test_parse_arguments_uses_language_from_settings(tmp_path: Path, monkeypatch):
    """`parse_arguments` construye el parser con el idioma guardado en `settings.json`."""
    settings_file = _write_settings(tmp_path / "settings.json", "en")

    captured = {}
    real_build_parser = cli.build_parser

    def spy_build_parser(lang="es"):
        captured["lang"] = lang
        return real_build_parser(lang)

    monkeypatch.setattr(cli, "build_parser", spy_build_parser)

    cli.parse_arguments([], settings_file=settings_file, hoy=datetime(2026, 11, 26, 10, 0, 0))

    assert captured["lang"] == "en"


def test_parse_arguments_uses_spanish_when_settings_missing(tmp_path: Path, monkeypatch):
    """Sin `settings.json` previo, la ayuda se construye en español."""
    settings_file = tmp_path / "settings.json"

    captured = {}
    real_build_parser = cli.build_parser

    def spy_build_parser(lang="es"):
        captured["lang"] = lang
        return real_build_parser(lang)

    monkeypatch.setattr(cli, "build_parser", spy_build_parser)

    cli.parse_arguments([], settings_file=settings_file, hoy=datetime(2026, 11, 26, 10, 0, 0))

    assert captured["lang"] == "es"


def test_parse_arguments_preserves_parsing_behavior(tmp_path: Path):
    """La internacionalizacion no altera los valores parseados ni sus valores por defecto."""
    settings_file = _write_settings(tmp_path / "settings.json", "en")

    args = cli.parse_arguments([], settings_file=settings_file, hoy=datetime(2026, 11, 26, 10, 0, 0))
    assert args.query is None
    assert args.limit is None
    assert args.format == "mp3"
    assert args.output is None
    assert args.gui is False
    assert args.cli is False

    args2 = cli.parse_arguments(
        ["https://music.youtube.com/watch?v=abc", "-l", "5", "-f", "opus", "-o", "out", "--cli"],
        settings_file=settings_file,
        hoy=datetime(2026, 11, 26, 10, 0, 0),
    )
    assert args2.query == "https://music.youtube.com/watch?v=abc"
    assert args2.limit == 5
    assert args2.format == "opus"
    assert args2.output == "out"
    assert args2.cli is True
    assert args2.gui is False


def test_parse_arguments_defaults_to_system_argv_when_no_argv(tmp_path: Path, monkeypatch):
    """Sin `argv` explícito se leen los argumentos reales del proceso (compatibilidad con main.py)."""
    settings_file = _write_settings(tmp_path / "settings.json", "en")
    monkeypatch.setattr("sys.argv", ["coda", "--gui", "besthits"])

    args = cli.parse_arguments(settings_file=settings_file, hoy=datetime(2026, 11, 26, 10, 0, 0))

    assert args.query == "besthits"
    assert args.gui is True
