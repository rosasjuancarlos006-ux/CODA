import pytest
import flet as ft
from ui.gui.theme import (
    BG_DARK,
    SURFACE_COLOR,
    SURFACE_HOVER,
    ACCENT_COLOR,
    TEXT_PRIMARY,
    TEXT_MUTED,
    BORDER_COLOR,
    BG_LIGHT,
    SURFACE_LIGHT,
    SURFACE_LIGHT_HOVER,
    TEXT_PRIMARY_LIGHT,
    TEXT_MUTED_LIGHT,
    BORDER_LIGHT,
    ACCENT_LIGHT_CALIBRATED,
    RADIUS_CONTAINER,
    RADIUS_BUTTON,
    RADIUS_BADGE,
    TITLE_SIZE,
    SUBTITLE_SIZE,
    META_SIZE,
    get_theme_palette,
    build_coda_theme,
)


def _hex_to_srgb(hex_code: str):
    """Convierte un código hexadecimal (#RRGGBB) en tupla normalizada (R, G, B) de 0.0 a 1.0."""
    h = hex_code.lstrip("#")
    return tuple(int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))


def _relative_luminance(rgb):
    """
    Calcula la luminancia relativa según la fórmula estándar W3C WCAG 2.1:
    L = 0.2126 * R + 0.7152 * G + 0.0722 * B
    donde cada canal se convierte a espacio lineal gamma.
    """
    def channel_linear(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (channel_linear(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast_ratio(hex1: str, hex2: str) -> float:
    """
    Calcula el ratio de contraste WCAG entre dos colores:
    (L1 + 0.05) / (L2 + 0.05), donde L1 es la luminancia mayor.
    """
    lum1 = _relative_luminance(_hex_to_srgb(hex1))
    lum2 = _relative_luminance(_hex_to_srgb(hex2))
    l_max = max(lum1, lum2)
    l_min = min(lum1, lum2)
    return (l_max + 0.05) / (l_min + 0.05)


def test_theme_constants_and_tokens():
    """
    Verifica que ui.gui.theme defina las constantes cromáticas, radios y escala
    tipográfica conforme al plan y al diseño Figma 'CODA'.
    """
    assert BG_DARK.startswith("#")
    assert SURFACE_COLOR.startswith("#")
    assert ACCENT_COLOR.startswith("#")
    assert TEXT_PRIMARY.startswith("#")
    assert TEXT_MUTED.startswith("#")
    assert BORDER_COLOR.startswith("#")

    assert RADIUS_CONTAINER > 0
    assert RADIUS_BUTTON > 0
    assert RADIUS_BADGE > 0

    assert TITLE_SIZE > SUBTITLE_SIZE > META_SIZE


def test_theme_light_constants_and_palette():
    """
    Verifica las constantes de Modo Claro y la función get_theme_palette según el Algoritmo B del plan.
    """
    assert BG_LIGHT == "#F5F6F8"
    assert SURFACE_LIGHT == "#FFFFFF"
    assert SURFACE_LIGHT_HOVER == "#EAECEF"
    assert TEXT_PRIMARY_LIGHT == "#1A1D24"
    assert TEXT_MUTED_LIGHT == "#5F6676"
    assert BORDER_LIGHT == "#D5D9E2"
    assert ACCENT_LIGHT_CALIBRATED == "#D33838"

    # Paleta oscura coherente
    p_dark = get_theme_palette("dark")
    assert p_dark["theme_mode"] == ft.ThemeMode.DARK
    assert p_dark["bg_app"] == BG_DARK
    assert p_dark["surface"] == SURFACE_COLOR
    assert p_dark["text_primary"] == TEXT_PRIMARY

    # Paleta clara coherente
    p_light = get_theme_palette("light")
    assert p_light["theme_mode"] == ft.ThemeMode.LIGHT
    assert p_light["bg_app"] == BG_LIGHT
    assert p_light["surface"] == SURFACE_LIGHT
    assert p_light["text_primary"] == TEXT_PRIMARY_LIGHT

    # Fallback ante valores no contemplados
    p_fallback = get_theme_palette("unknown")
    assert p_fallback["theme_mode"] == ft.ThemeMode.DARK


def test_theme_contrast_ratios_accessibility_wcag():
    """
    (2) Comprobación matemática algorítmica de luminosidad relativa y ratio de contraste:
    Exige un mínimo de 4.5:1 para texto normal en ambos modos sobre sus fondos y superficies (RNF-03).
    """
    # 1. Modo Oscuro: Texto principal sobre fondo y sobre superficie
    ratio_dark_primary_on_bg = _contrast_ratio(TEXT_PRIMARY, BG_DARK)
    ratio_dark_primary_on_surf = _contrast_ratio(TEXT_PRIMARY, SURFACE_COLOR)
    assert ratio_dark_primary_on_bg >= 4.5, f"Contraste insuficiente en texto oscuro principal: {ratio_dark_primary_on_bg}"
    assert ratio_dark_primary_on_surf >= 4.5

    # Modo Oscuro: Texto secundario sobre fondo y superficie
    ratio_dark_muted_on_bg = _contrast_ratio(TEXT_MUTED, BG_DARK)
    ratio_dark_muted_on_surf = _contrast_ratio(TEXT_MUTED, SURFACE_COLOR)
    assert ratio_dark_muted_on_bg >= 4.5, f"Contraste insuficiente en texto oscuro secundario: {ratio_dark_muted_on_bg}"
    assert ratio_dark_muted_on_surf >= 4.5

    # 2. Modo Claro: Texto principal sobre fondo suave y superficie
    ratio_light_primary_on_bg = _contrast_ratio(TEXT_PRIMARY_LIGHT, BG_LIGHT)
    ratio_light_primary_on_surf = _contrast_ratio(TEXT_PRIMARY_LIGHT, SURFACE_LIGHT)
    assert ratio_light_primary_on_bg >= 4.5, f"Contraste insuficiente en texto claro principal: {ratio_light_primary_on_bg}"
    assert ratio_light_primary_on_surf >= 4.5

    # Modo Claro: Texto secundario sobre fondo suave y superficie (mínimo 4.5:1 para legibilidad)
    ratio_light_muted_on_bg = _contrast_ratio(TEXT_MUTED_LIGHT, BG_LIGHT)
    ratio_light_muted_on_surf = _contrast_ratio(TEXT_MUTED_LIGHT, SURFACE_LIGHT)
    assert ratio_light_muted_on_bg >= 4.5, f"Contraste insuficiente en texto claro secundario: {ratio_light_muted_on_bg}"
    assert ratio_light_muted_on_surf >= 4.5


def test_theme_light_no_pure_white_glare():
    """
    (3) Verifica ausencia de blancos puros deslumbrantes (#FFFFFF) en bg_app del Modo Claro para evitar fatiga visual.
    """
    p_light = get_theme_palette("light")
    assert p_light["bg_app"].upper() != "#FFFFFF", "El fondo base de la aplicación en Modo Claro no debe ser blanco puro (#FFFFFF)"
    assert p_light["bg_app"].upper() == "#F5F6F8"


def test_build_coda_theme_instances_dark_and_light():
    """
    (4) Construcción correcta y diferenciada de instancias ft.Theme para Flet.
    """
    theme_dark = build_coda_theme("dark")
    theme_light = build_coda_theme("light")

    assert isinstance(theme_dark, ft.Theme)
    assert isinstance(theme_light, ft.Theme)
    assert theme_dark.color_scheme.surface == SURFACE_COLOR
    assert theme_light.color_scheme.surface == SURFACE_LIGHT
    assert theme_dark.color_scheme.primary == ACCENT_COLOR
    assert theme_light.color_scheme.primary == ACCENT_LIGHT_CALIBRATED
    assert theme_dark.color_scheme.outline == BORDER_COLOR
    assert theme_light.color_scheme.outline == BORDER_LIGHT
