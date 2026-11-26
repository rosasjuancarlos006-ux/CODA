import flet as ft
from typing import Any, Dict

# Paleta cromática moderna y refinada de Coda (Studio Dark - Predeterminado)
BG_DARK = "#0E0F12"          # Carbón profundo con matiz acústico
SURFACE_COLOR = "#16181D"    # Superficie elevada con claro contraste
SURFACE_HOVER = "#1E2129"    # Superficie en estado interactivo/hover
ACCENT_COLOR = "#E24A4A"     # Carmín acústico característico de Coda
ACCENT_LIGHT = "#FF5C5C"     # Realce del acento para foco y contraste
ACCENT_SOFT_DARK = "#2A1818" # Resalte suave para selecciones oscuras
TEXT_PRIMARY = "#FFFFFF"     # Blanco óptico de máxima legibilidad
TEXT_MUTED = "#8E929E"       # Gris medio balanceado (no azulado opaco)
BORDER_COLOR = "#242731"     # Borde sutil y limpio (1px de separación)

# Paleta cromática de Modo Claro (Studio Light - Algoritmo B del plan)
BG_LIGHT = "#F5F6F8"                  # Gris neutro marfil (evita blanco puro deslumbrante)
SURFACE_LIGHT = "#FFFFFF"             # Superficie de tarjetas elevadas
SURFACE_LIGHT_HOVER = "#EAECEF"       # Hover sutil
TEXT_PRIMARY_LIGHT = "#1A1D24"        # Grafito de alto contraste (ratio > 11:1)
TEXT_MUTED_LIGHT = "#5F6676"          # Gris secundario legible (ratio > 4.8:1)
BORDER_LIGHT = "#D5D9E2"              # Línea divisoria tenue
ACCENT_LIGHT_CALIBRATED = "#D33838"   # Carmín profundo calibrado para fondo claro
ACCENT_SOFT_LIGHT = "#FEECEC"         # Relleno de selección de acento claro

# Radios de curvatura coherentes
RADIUS_CONTAINER = 12
RADIUS_BUTTON = 8
RADIUS_BADGE = 4

# Escala tipográfica armónica
TITLE_SIZE = 24
SUBTITLE_SIZE = 14
META_SIZE = 11


def get_theme_palette(theme_mode: str = "dark") -> Dict[str, Any]:
    """
    Retorna el diccionario de tokens cromáticos semánticos según el modo de tema,
    implementando el Algoritmo B del plan para cumplir con RNF-03 (ratio > 4.5:1).
    """
    if theme_mode == "light":
        return {
            "theme_mode": ft.ThemeMode.LIGHT,
            "bg_app": BG_LIGHT,
            "surface": SURFACE_LIGHT,
            "surface_hover": SURFACE_LIGHT_HOVER,
            "text_primary": TEXT_PRIMARY_LIGHT,
            "text_muted": TEXT_MUTED_LIGHT,
            "border": BORDER_LIGHT,
            "accent": ACCENT_LIGHT_CALIBRATED,
            "accent_soft": ACCENT_SOFT_LIGHT,
        }
    else:  # Modo oscuro por defecto
        return {
            "theme_mode": ft.ThemeMode.DARK,
            "bg_app": BG_DARK,
            "surface": SURFACE_COLOR,
            "surface_hover": SURFACE_HOVER,
            "text_primary": TEXT_PRIMARY,
            "text_muted": TEXT_MUTED,
            "border": BORDER_COLOR,
            "accent": ACCENT_COLOR,
            "accent_soft": ACCENT_SOFT_DARK,
        }


def build_coda_theme(theme_mode: str = "dark") -> ft.Theme:
    """Construye y retorna el tema visual configurado para Coda (oscuro o claro)."""
    palette = get_theme_palette(theme_mode)
    return ft.Theme(
        color_scheme_seed=palette["accent"],
        color_scheme=ft.ColorScheme(
            surface=palette["surface"],
            primary=palette["accent"],
            on_primary=palette["text_primary"],
            on_surface=palette["text_primary"],
            outline=palette["border"],
        ),
        font_family="Segoe UI, -apple-system, BlinkMacSystemFont, Roboto, sans-serif",
    )
