from datetime import datetime
import json
import logging
import os
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import config
from utils.i18n import resolve_i18n_message

logger = logging.getLogger(__name__)


def create_default_settings(hoy: datetime) -> Dict[str, Any]:
    """
    Genera la estructura base de ajustes de fábrica con valores inmutables predeterminados,
    incorporando marcas temporales calculadas a partir del parámetro determinista 'hoy'.
    """
    return {
        "theme": config.DEFAULT_THEME,
        "language": config.DEFAULT_LANGUAGE,
        "updated_at": hoy.isoformat(),
    }


def validate_and_normalize_settings(data: Any, hoy: datetime) -> Tuple[Dict[str, Any], bool]:
    """
    Valida y normaliza un diccionario de ajustes.
    Si faltan claves o tienen valores no admitidos, se corrigen a los valores base.
    Retorna (datos_limpios, hubo_correccion).
    """
    defaults = create_default_settings(hoy)
    if not isinstance(data, dict):
        logger.warning("Invalid settings structure (expected dict). Falling back to default settings.")
        return defaults, True

    corrected = False
    cleaned: Dict[str, Any] = {}

    theme = data.get("theme")
    if theme in config.SUPPORTED_THEMES:
        cleaned["theme"] = theme
    else:
        logger.warning(f"Invalid theme value {theme!r} in settings. Falling back to {config.DEFAULT_THEME!r}.")
        cleaned["theme"] = config.DEFAULT_THEME
        corrected = True

    language = data.get("language")
    if language in config.SUPPORTED_LANGUAGES:
        cleaned["language"] = language
    else:
        logger.warning(f"Invalid language value {language!r} in settings. Falling back to {config.DEFAULT_LANGUAGE!r}.")
        cleaned["language"] = config.DEFAULT_LANGUAGE
        corrected = True

    updated_at = data.get("updated_at")
    if isinstance(updated_at, str) and len(updated_at) >= 10:
        cleaned["updated_at"] = updated_at
    else:
        cleaned["updated_at"] = hoy.isoformat()
        if updated_at is not None:
            corrected = True

    return cleaned, corrected


def serialize_settings_to_json(settings: Dict[str, Any]) -> str:
    """Convierte el diccionario de configuración en una cadena JSON formateada y determinista."""
    return json.dumps(settings, indent=2, ensure_ascii=False, sort_keys=True)


def deserialize_settings_from_json(raw_text: str, hoy: datetime) -> Tuple[Dict[str, Any], bool]:
    """
    Parsea una cadena JSON.
    Si está vacía, no es JSON válido o falla la estructura, retorna valores base y marca recuperación.
    """
    if not raw_text or not raw_text.strip():
        return create_default_settings(hoy), True

    try:
        data = json.loads(raw_text)
        return validate_and_normalize_settings(data, hoy)
    except Exception as e:
        logger.warning(f"Error parsing settings JSON: {e}. Falling back to default settings.")
        return create_default_settings(hoy), True


def format_last_updated_notice(timestamp: Optional[str], hoy: datetime, lang: str) -> str:
    """
    Genera una cadena descriptiva localizada con fecha/hora pura usando 'hoy'.
    """
    if not timestamp:
        return ""

    try:
        # Formato ISO tipo YYYY-MM-DDTHH:MM:SS
        dt = datetime.fromisoformat(timestamp)
        if dt.date() == hoy.date():
            time_str = dt.strftime("%H:%M")
            return resolve_i18n_message(lang, "settings.notice.saved_time", {"time": time_str})
        else:
            date_str = dt.strftime("%Y-%m-%d")
            return resolve_i18n_message(lang, "settings.notice.saved_date", {"date": date_str})
    except Exception:
        return ""


def save_settings_atomic(file_path: Path, settings: Dict[str, Any], hoy: datetime) -> Dict[str, Any]:
    """
    Guarda la configuración usando reemplazo atómico (.tmp -> .json).
    Si ocurre un error de permisos o espacio en disco, degrada limpiamente a memoria.
    """
    cleaned, _ = validate_and_normalize_settings(settings, hoy)
    cleaned["updated_at"] = hoy.isoformat()
    json_text = serialize_settings_to_json(cleaned)

    target_path = Path(file_path)
    temp_path = target_path.with_suffix(".tmp")

    try:
        temp_path.parent.mkdir(parents=True, exist_ok=True)
        with open(temp_path, "w", encoding="utf-8") as f:
            f.write(json_text)
            f.flush()
            os.fsync(f.fileno())

        os.replace(temp_path, target_path)

        return {
            "exito": True,
            "en_disco": True,
            "datos": cleaned,
        }
    except (PermissionError, OSError) as e:
        logger.warning(f"Failed to write settings to disk ({e}). Degrading to in-memory state.")
        if temp_path.exists():
            try:
                temp_path.unlink()
            except OSError:
                pass

        return {
            "exito": True,
            "en_disco": False,
            "datos": cleaned,
            "aviso_usuario": "settings.notice.disk_error",
        }


def load_settings_or_default(file_path: Path, hoy: datetime) -> Tuple[Dict[str, Any], bool]:
    """
    Lee las preferencias desde disco o retorna los valores por defecto si no existe o está dañado.
    Retorna (ajustes, fue_recuperado_o_creado).
    """
    target_path = Path(file_path)
    if not target_path.exists():
        defaults = create_default_settings(hoy)
        save_settings_atomic(target_path, defaults, hoy)
        return defaults, True

    try:
        with open(target_path, "r", encoding="utf-8") as f:
            raw_text = f.read()
        cleaned, corrected = deserialize_settings_from_json(raw_text, hoy)
        if corrected:
            save_settings_atomic(target_path, cleaned, hoy)
        return cleaned, corrected
    except Exception as e:
        logger.warning(f"Error reading settings from {target_path}: {e}. Restoring defaults.")
        defaults = create_default_settings(hoy)
        save_settings_atomic(target_path, defaults, hoy)
        return defaults, True
