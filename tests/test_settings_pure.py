from datetime import datetime
import json
import logging
from pathlib import Path
from unittest.mock import patch
import pytest

from utils.settings_manager import (
    create_default_settings,
    validate_and_normalize_settings,
    serialize_settings_to_json,
    deserialize_settings_from_json,
    format_last_updated_notice,
    save_settings_atomic,
    load_settings_or_default,
)


def test_create_default_settings_with_today():
    """(1) Verifica valores por defecto generados con 'hoy'."""
    hoy = datetime(2026, 11, 22, 15, 30, 0)
    settings = create_default_settings(hoy)

    assert settings["theme"] == "dark"
    assert settings["language"] == "es"
    assert settings["updated_at"] == hoy.isoformat()


def test_validate_and_normalize_settings_valid():
    """(2a) Validación de valores válidos admitidos sin correcciones."""
    hoy = datetime(2026, 11, 22, 15, 30, 0)
    valid_data = {
        "theme": "light",
        "language": "en",
        "updated_at": "2026-11-22T14:00:00",
    }
    cleaned, corrected = validate_and_normalize_settings(valid_data, hoy)
    assert not corrected
    assert cleaned["theme"] == "light"
    assert cleaned["language"] == "en"
    assert cleaned["updated_at"] == "2026-11-22T14:00:00"


def test_validate_and_normalize_settings_invalid_values():
    """(2b) Invalidación y corrección de valores arbitrarios o tipos no admitidos."""
    hoy = datetime(2026, 11, 22, 15, 30, 0)
    invalid_data = {
        "theme": "neon",
        "language": "fr",
        "updated_at": 12345,
    }
    cleaned, corrected = validate_and_normalize_settings(invalid_data, hoy)
    assert corrected
    assert cleaned["theme"] == "dark"
    assert cleaned["language"] == "es"
    assert cleaned["updated_at"] == hoy.isoformat()

    # Si se pasa un tipo de dato que no sea dict
    cleaned_none, corrected_none = validate_and_normalize_settings("not a dict", hoy)
    assert corrected_none
    assert cleaned_none["theme"] == "dark"


def test_serialization_and_deserialization():
    """(3a) Serialización y deserialización determinista con JSON."""
    hoy = datetime(2026, 11, 22, 15, 30, 0)
    data = create_default_settings(hoy)
    json_str = serialize_settings_to_json(data)
    assert isinstance(json_str, str)
    assert "dark" in json_str

    deserialized, recovered = deserialize_settings_from_json(json_str, hoy)
    assert not recovered
    assert deserialized == data


def test_deserialize_corrupted_json(caplog):
    """(5) Simulación de archivo corrupto o truncado que dispara recuperación limpia con advertencia en log."""
    hoy = datetime(2026, 11, 22, 15, 30, 0)
    bad_json = "{ invalid_json: "

    with caplog.at_level(logging.WARNING):
        deserialized, recovered = deserialize_settings_from_json(bad_json, hoy)

    assert recovered
    assert deserialized["theme"] == "dark"
    assert deserialized["language"] == "es"
    assert any("error parsing settings json" in record.message.lower() for record in caplog.records)


def test_format_last_updated_notice_today_and_other_day():
    """(4) Formato determinista de avisos temporales con 'hoy' inyectado en español e inglés."""
    hoy = datetime(2026, 11, 22, 15, 30, 0)

    # Mismo día (hoy)
    ts_today = "2026-11-22T10:15:00"
    notice_es = format_last_updated_notice(ts_today, hoy, "es")
    notice_en = format_last_updated_notice(ts_today, hoy, "en")
    assert "10:15" in notice_es
    assert "hoy" in notice_es.lower()
    assert "today" in notice_en.lower()

    # Otro día diferente a hoy
    ts_other = "2026-11-20T10:15:00"
    notice_other_es = format_last_updated_notice(ts_other, hoy, "es")
    notice_other_en = format_last_updated_notice(ts_other, hoy, "en")
    assert "2026-11-20" in notice_other_es
    assert "2026-11-20" in notice_other_en

    # Marca vacía o corrupta
    assert format_last_updated_notice(None, hoy, "es") == ""
    assert format_last_updated_notice("invalid-timestamp", hoy, "es") == ""


def test_save_and_load_settings_atomic_with_tmp_path(tmp_path: Path):
    """(3b) Persistencia y carga atómica comprobada en sistema de archivos real con tmp_path."""
    hoy = datetime(2026, 11, 22, 15, 30, 0)
    settings_file = tmp_path / "settings.json"

    # Al inicio no existe: carga y crea archivo por defecto
    initial, recovered = load_settings_or_default(settings_file, hoy)
    assert recovered
    assert initial["theme"] == "dark"
    assert settings_file.exists()

    # Guardar nueva configuración
    to_save = {"theme": "light", "language": "en"}
    result = save_settings_atomic(settings_file, to_save, hoy)
    assert result["exito"] is True
    assert result["en_disco"] is True
    assert result["datos"]["theme"] == "light"

    # Comprobar que no queda archivo .tmp residual
    temp_file = settings_file.with_suffix(".tmp")
    assert not temp_file.exists()

    # Cargar y verificar persistencia
    loaded, rec = load_settings_or_default(settings_file, hoy)
    assert not rec
    assert loaded["theme"] == "light"
    assert loaded["language"] == "en"


def test_save_settings_permission_error_graceful_degradation(tmp_path: Path, caplog):
    """(6a) Simulación de fallo de permisos/EACCES con degradación en memoria, registro y aviso."""
    hoy = datetime(2026, 11, 22, 15, 30, 0)
    settings_file = tmp_path / "settings.json"

    with patch("builtins.open", side_effect=PermissionError("Permiso denegado")):
        with caplog.at_level(logging.WARNING):
            result = save_settings_atomic(settings_file, {"theme": "light", "language": "en"}, hoy)

    assert result["exito"] is True
    assert result["en_disco"] is False
    assert result["aviso_usuario"] == "settings.notice.disk_error"
    assert result["datos"]["theme"] == "light"
    assert any("failed to write settings to disk" in record.message.lower() for record in caplog.records)


def test_save_settings_disk_full_oserror_graceful_degradation(tmp_path: Path, caplog):
    """(6b) Simulación de fallo de disco lleno (ENOSPC / OSError) con degradación en memoria."""
    hoy = datetime(2026, 11, 22, 15, 30, 0)
    settings_file = tmp_path / "settings.json"

    with patch("builtins.open", side_effect=OSError("No space left on device")):
        with caplog.at_level(logging.WARNING):
            result = save_settings_atomic(settings_file, {"theme": "dark", "language": "es"}, hoy)

    assert result["exito"] is True
    assert result["en_disco"] is False
    assert result["aviso_usuario"] == "settings.notice.disk_error"
    assert result["datos"]["theme"] == "dark"
    assert any("failed to write settings to disk" in record.message.lower() for record in caplog.records)


def test_load_settings_corrupted_file_auto_restores(tmp_path: Path, caplog):
    """(5b) Archivo en disco con contenido corrupto se reescribe automáticamente con valores por defecto."""
    hoy = datetime(2026, 11, 22, 15, 30, 0)
    settings_file = tmp_path / "settings.json"
    settings_file.write_text("corrupted content!!!", encoding="utf-8")

    with caplog.at_level(logging.WARNING):
        loaded, recovered = load_settings_or_default(settings_file, hoy)

    assert recovered
    assert loaded["theme"] == "dark"
    assert loaded["language"] == "es"

    # Verificar que el archivo en disco fue saneado y ahora es JSON válido
    content = settings_file.read_text(encoding="utf-8")
    assert "theme" in content and "dark" in content
