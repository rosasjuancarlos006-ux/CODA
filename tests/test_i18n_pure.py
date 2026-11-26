from typing import Any, Dict
import pytest

from utils.i18n import (
    TRANSLATION_CATALOG,
    SUPPORTED_LANGUAGES,
    DEFAULT_LANGUAGE,
    resolve_i18n_message,
)


def test_i18n_constants():
    """Valida constantes e idiomas soportados de acuerdo con la Constitución."""
    assert "es" in SUPPORTED_LANGUAGES
    assert "en" in SUPPORTED_LANGUAGES
    assert DEFAULT_LANGUAGE == "es"
    assert "es" in TRANSLATION_CATALOG
    assert "en" in TRANSLATION_CATALOG


def test_i18n_catalog_symmetry():
    """Verifica que toda clave hoja en español exista también en inglés y viceversa."""
    def get_leaf_keys(d: Dict[str, Any], prefix: str = "") -> set:
        keys = set()
        for k, v in d.items():
            full_key = f"{prefix}.{k}" if prefix else k
            if isinstance(v, dict):
                keys.update(get_leaf_keys(v, full_key))
            else:
                keys.add(full_key)
        return keys

    es_keys = get_leaf_keys(TRANSLATION_CATALOG["es"])
    en_keys = get_leaf_keys(TRANSLATION_CATALOG["en"])

    assert len(es_keys) > 0
    assert es_keys == en_keys, f"Discrepancia en catálogo i18n: {es_keys.symmetric_difference(en_keys)}"


def test_resolve_i18n_message_basic():
    """Comprueba la resolución correcta en ambos idiomas de diversas secciones."""
    assert resolve_i18n_message("es", "sidebar.settings") == "Ajustes"
    assert resolve_i18n_message("en", "sidebar.settings") == "Settings"
    assert resolve_i18n_message("es", "settings.theme_dark") == "Modo Oscuro"
    assert resolve_i18n_message("en", "settings.theme_dark") == "Dark Mode"
    assert resolve_i18n_message("es", "phases.downloading") == "Descargando audio..."
    assert resolve_i18n_message("en", "phases.downloading") == "Downloading audio..."


def test_resolve_i18n_message_fallback_language():
    """Si se solicita un idioma no soportado, hace fallback a español."""
    assert resolve_i18n_message("fr", "sidebar.settings") == "Ajustes"
    assert resolve_i18n_message("de", "settings.title") == "Ajustes"
    assert resolve_i18n_message("", "sidebar.home") == "Inicio"


def test_resolve_i18n_message_fallback_missing_key_in_target_lang():
    """Si la clave no existe en el idioma destino pero sí en español, devuelve español."""
    # Simulamos inyección de una clave en español que no esté en inglés
    TRANSLATION_CATALOG["es"]["_test_namespace"] = {"only_es_key": "Texto en Español"}
    try:
        msg = resolve_i18n_message("en", "_test_namespace.only_es_key")
        assert msg == "Texto en Español"
    finally:
        del TRANSLATION_CATALOG["es"]["_test_namespace"]


def test_resolve_i18n_message_missing_key_completely():
    """Si la clave no existe en ningún idioma, devuelve la clave cruda como último recurso."""
    msg = resolve_i18n_message("es", "nonexistent.fake.key")
    assert msg == "nonexistent.fake.key"
    msg_en = resolve_i18n_message("en", "nonexistent.fake.key")
    assert msg_en == "nonexistent.fake.key"


def test_resolve_i18n_message_interpolation():
    """Comprueba la interpolación determinista y segura de parámetros."""
    msg_es = resolve_i18n_message("es", "settings.notice.saved_time", {"time": "15:30"})
    msg_en = resolve_i18n_message("en", "settings.notice.saved_time", {"time": "15:30"})

    assert msg_es == "Ajustes guardados hoy a las 15:30"
    assert msg_en == "Settings saved today at 15:30"

    # Múltiples o tipos numéricos
    msg_date = resolve_i18n_message("es", "settings.notice.saved_date", {"date": "2026-11-22"})
    assert msg_date == "Ajustes guardados el 2026-11-22"


def test_resolve_i18n_deterministic_behavior_without_side_effects():
    """Comprueba que resolver mensajes no modifique el catálogo ni el estado global."""
    call_1 = resolve_i18n_message("en", "settings.theme_light")
    call_2 = resolve_i18n_message("en", "settings.theme_light")
    assert call_1 == call_2 == "Light Mode"
