"""
Parseo de argumentos de linea de comandos para Coda.

La ayuda del comando (`--help`), la descripcion del programa y el epilogo se
construyen a partir del catalogo de internacionalizacion (`utils/i18n.py`) usando
el idioma activo guardado en `settings.json` (Regla 6 de la Constitucion).

Codigo y registros tecnicos permanecen en ingles; solo los textos visibles al
usuario se localizan.
"""

import argparse
from datetime import datetime
import logging
from pathlib import Path
from typing import List, Optional

import config
from utils.i18n import DEFAULT_LANGUAGE, resolve_i18n_message
from utils.settings_manager import load_settings_or_default

logger = logging.getLogger(__name__)


class LocalizedHelpFormatter(argparse.HelpFormatter):
    """Formats argparse headings and built-in help in the active UI language."""

    def __init__(self, prog: str, lang: str) -> None:
        super().__init__(prog)
        self.lang = lang

    def start_section(self, heading: Optional[str]) -> None:
        headings = {
            "positional arguments": resolve_i18n_message(
                self.lang, "cli.positional_arguments"
            ),
            "options": resolve_i18n_message(self.lang, "cli.options"),
        }
        super().start_section(headings.get(heading, heading))

    def add_usage(self, usage, actions, groups, prefix=None) -> None:
        super().add_usage(
            usage,
            actions,
            groups,
            prefix=prefix or resolve_i18n_message(self.lang, "cli.usage"),
        )


def resolve_active_language(
    settings_file: Optional[Path] = None,
    hoy: Optional[datetime] = None,
) -> str:
    """
    Lee la preferencia de idioma persistida en `settings.json`.

    Retorna el idioma activo (`"es"` o `"en"`). Ante cualquier fallo de lectura,
    archivo ausente, corrupto o con un idioma no admitido, degrada limpiamente
    al idioma base en español sin interrumpir el arranque de la aplicacion.
    """
    target_path = Path(settings_file) if settings_file is not None else config.SETTINGS_FILE
    reference = hoy if hoy is not None else datetime.now()

    try:
        settings, _ = load_settings_or_default(target_path, reference)
    except Exception as e:  # pragma: no cover - salvaguarda de arranque
        logger.warning(f"Error loading language preference from {target_path}: {e}. Using default language.")
        return DEFAULT_LANGUAGE

    language = settings.get("language") if isinstance(settings, dict) else None
    if language not in config.SUPPORTED_LANGUAGES:
        logger.warning(f"Unsupported language preference '{language}'. Using default language.")
        return DEFAULT_LANGUAGE

    return language


def build_parser(lang: str = DEFAULT_LANGUAGE) -> argparse.ArgumentParser:
    """
    Construye el parser de argumentos con todos los textos visibles en `lang`.

    La descripcion, el epilogo y cada texto de ayuda (`help`) se resuelven con
    `resolve_i18n_message` contra el namespace `cli` del catalogo de traduccion.
    """
    parser = argparse.ArgumentParser(
        prog="coda",
        description=resolve_i18n_message(lang, "cli.prog_desc"),
        epilog=resolve_i18n_message(lang, "cli.epilog"),
        add_help=False,
        formatter_class=lambda prog: LocalizedHelpFormatter(prog, lang),
    )

    parser.add_argument(
        "-h", "--help",
        action="help",
        help=resolve_i18n_message(lang, "cli.help_help"),
    )

    parser.add_argument(
        "query",
        nargs="?",
        default=None,
        help=resolve_i18n_message(lang, "cli.help_query"),
    )

    parser.add_argument(
        "-l", "--limit",
        type=int,
        default=None,
        help=resolve_i18n_message(lang, "cli.help_limit"),
    )

    parser.add_argument(
        "-f", "--format",
        type=str,
        default="mp3",
        help=resolve_i18n_message(lang, "cli.help_format"),
    )

    parser.add_argument(
        "-o", "--output",
        type=str,
        default=None,
        help=resolve_i18n_message(lang, "cli.help_output"),
    )

    parser.add_argument(
        "--gui",
        action="store_true",
        help=resolve_i18n_message(lang, "cli.help_gui"),
    )

    parser.add_argument(
        "--cli",
        action="store_true",
        help=resolve_i18n_message(lang, "cli.help_cli"),
    )

    return parser


def parse_arguments(
    argv: Optional[List[str]] = None,
    settings_file: Optional[Path] = None,
    hoy: Optional[datetime] = None,
) -> argparse.Namespace:
    """
    Parsea argumentos CLI opcionales para Coda.
    Si se invoca sin argumentos, la aplicacion continuara normalmente al flujo guiado/interactivo.

    El idioma activo se carga previamente desde `settings.json` para que la ayuda
    (`--help`) se emita en el idioma configurado por el usuario.
    """
    lang = resolve_active_language(settings_file, hoy=hoy)
    parser = build_parser(lang)

    return parser.parse_args(argv)
