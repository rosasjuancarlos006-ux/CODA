import json
import threading
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, Iterator, List, Optional
import pytest
import flet as ft

import config
from ui.gui.flet_view import FletView
from ui.gui.theme import get_theme_palette
from ui.view_interface import ViewInterface
from core.events import DownloadPhase, ProgressEvent


@pytest.fixture(autouse=True)
def _isolated_default_settings(monkeypatch, tmp_path):
    """Isolate the default settings file so preference mutations cannot leak between tests/runs."""
    monkeypatch.setattr(config, "SETTINGS_FILE", tmp_path / "settings.json")


def _walk_controls(control: Any) -> Iterator[ft.Control]:
    """Recorre recursivamente el árbol de controles de Flet para inspección headless."""
    if control is None:
        return
    if isinstance(control, (list, tuple)):
        for item in control:
            yield from _walk_controls(item)
        return
    if not isinstance(control, ft.Control):
        return

    yield control
    for attr in ("controls", "content", "title", "actions", "leading", "trailing", "subtitle"):
        child = getattr(control, attr, None)
        if child is not None:
            yield from _walk_controls(child)


def _visible_texts(control: Any) -> List[str]:
    """Extrae todos los textos visibles del árbol de controles."""
    return [c.value for c in _walk_controls(control) if isinstance(c, ft.Text)]


def _find_controls(control: Any, control_type: type) -> List[Any]:
    """Devuelve todas las instancias de un tipo de control dentro del árbol."""
    return [c for c in _walk_controls(control) if isinstance(c, control_type)]


class MockPage:
    """Mock simplificado de ft.Page para pruebas unitarias sin dependencias externas."""
    def __init__(self):
        self.title: str = ""
        self.theme_mode: Optional[ft.ThemeMode] = None
        self.theme: Optional[ft.Theme] = None
        self.bgcolor: Optional[str] = None
        self.padding: Any = None
        self.window: Optional[ft.Window] = None
        self.controls: List[Any] = []
        self.dialogs: List[Any] = []
        self.overlay: List[Any] = []
        self.snack_bar: Optional[ft.SnackBar] = None

    def add(self, *controls):
        self.controls.extend(controls)

    def show_dialog(self, dialog):
        dialog.open = True
        self.dialogs.append(dialog)
        if isinstance(dialog, ft.SnackBar):
            self.snack_bar = dialog

    def pop_dialog(self):
        if self.dialogs:
            return self.dialogs.pop()
        return None

    def update(self):
        pass


def test_flet_view_implements_view_interface():
    view = FletView()
    assert isinstance(view, ViewInterface)


def test_flet_view_window_configuration():
    view = FletView()
    page = MockPage()
    view.init_page(page)

    assert page.title == "CODA · Tu música, en tus archivos."
    assert page.theme_mode == ft.ThemeMode.DARK
    assert page.window is not None
    assert page.window.min_width == 800
    assert page.window.min_height == 600
    assert page.window.prevent_close is True
    assert len(page.controls) > 0


def test_flet_view_navigation_switches_sections():
    view = FletView()
    page = MockPage()
    view.init_page(page)

    assert view.current_section == "inicio"

    view.navigate_to_section("descargas")
    assert view.current_section == "descargas"

    view.navigate_to_section("archivos")
    assert view.current_section == "archivos"

    view.navigate_to_section("inicio")
    assert view.current_section == "inicio"


def test_flet_view_show_toast():
    view = FletView()
    page = MockPage()
    view.init_page(page)

    view.show_toast("Descarga iniciada con éxito")
    assert page.snack_bar is not None
    assert page.snack_bar.content.value == "Descarga iniciada con éxito"


def test_flet_view_show_modal_error_renders_dialog_and_buttons():
    view = FletView()
    page = MockPage()
    view.init_page(page)

    clicked_action = []

    def on_btn_click(btn_label):
        clicked_action.append(btn_label)

    # Invocar modal de error con botones Reintentar y Aceptar / Volver
    chosen = view.show_modal_error(
        title="Error de conexión",
        message="No fue posible conectar con el servidor.",
        buttons=["Reintentar", "Aceptar / Volver al inicio"],
        on_action=on_btn_click,
    )

    assert chosen == "Reintentar"
    assert len(page.dialogs) == 1
    dialog = page.dialogs[0]
    assert isinstance(dialog, ft.AlertDialog)

    # Check alert icon, title and message
    assert dialog.title.value == "Error de conexión"
    assert dialog.content.value == "No fue posible conectar con el servidor."
    assert dialog.icon is not None
    assert len(dialog.actions) == 2

    # Click first button (Reintentar)
    dialog.actions[0].on_click(None)
    assert "Reintentar" in clicked_action


def test_flet_view_window_close_confirmation_when_downloads_active():
    view = FletView()
    page = MockPage()
    view.init_page(page)

    # Mark active downloads
    view.has_active_download = True

    close_confirmed = []

    def on_confirm_close():
        close_confirmed.append(True)

    view.confirm_window_close(on_confirm=on_confirm_close)

    # Modal dialog should be shown
    assert len(page.dialogs) >= 1
    dialog = page.dialogs[-1]
    assert isinstance(dialog, ft.AlertDialog)
    assert "Descargas en curso" in dialog.title.value or "Cerrar" in dialog.title.value
    assert ("cancelarán" in dialog.content.value) or ("activas" in dialog.content.value)

    # Find the confirm exit button
    confirm_btn = None
    for act in dialog.actions:
        if "Cerrar" in getattr(act.content, "value", "") or "Salir" in getattr(act.content, "value", ""):
            confirm_btn = act

    assert confirm_btn is not None
    confirm_btn.on_click(None)
    assert len(close_confirmed) == 1


def test_flet_view_stubbed_contract_methods():
    view = FletView()
    page = MockPage()
    view.init_page(page)

    view.show_banner()
    assert view.show_main_menu() == "1"
    assert view.prompt_platform() in ("youtube", "youtube_music")
    assert view.prompt_query("youtube") == ""
    assert view.prompt_playlist_limit() is None
    assert view.prompt_audio_format(is_playlist=False) == "mp3"
    view.show_platform_mismatch("youtube", "youtube_music")
    view.show_info("Info")
    view.show_warning("Warning")
    view.show_error("Error")
    view.show_single_success({"title": "Test"})
    view.show_playlist_summary({"total": 1}, Path("downloads"))
    view.show_downloads_table([])
    view.show_empty_downloads()
    view.on_progress(ProgressEvent(phase=DownloadPhase.DOWNLOADING, percentage=50.0))
    view.start_progress_task("Task", 100)
    view.stop_progress_task()
    view.show_search_results([])
    view.show_queue_state([])
    assert view.show_modal_error("Error", "Mensaje", ["Aceptar"]) == "Aceptar"


def test_flet_view_has_settings_methods_and_loads_defaults(tmp_path: Path):
    from utils.settings_manager import load_settings_or_default
    view = FletView()
    assert hasattr(view, "handle_theme_change")
    assert hasattr(view, "handle_language_change")
    assert hasattr(view, "handle_reset_settings")
    assert hasattr(view, "_home_draft_input")


def test_flet_view_navigates_to_ajustes_section():
    view = FletView()
    page = MockPage()
    view.init_page(page)

    view.navigate_to_section("ajustes")
    assert view.current_section == "ajustes"
    assert view._content_container is not None
    assert view._content_container.content is not None


def test_flet_view_handle_theme_change_updates_page_theme():
    view = FletView()
    page = MockPage()
    view.init_page(page)

    assert page.theme_mode == ft.ThemeMode.DARK
    view.handle_theme_change("light")
    assert page.theme_mode == ft.ThemeMode.LIGHT
    assert view.current_theme == "light"

    view.handle_theme_change("dark")
    assert page.theme_mode == ft.ThemeMode.DARK
    assert view.current_theme == "dark"


def test_flet_view_handle_language_change_updates_lang_and_window_title():
    view = FletView()
    page = MockPage()
    view.init_page(page)

    assert view.current_lang == "es"
    view.handle_language_change("en")
    assert view.current_lang == "en"
    assert "CODA" in page.title

    view.handle_language_change("es")
    assert view.current_lang == "es"


def test_flet_view_draft_preservation_between_inicio_and_ajustes():
    view = FletView()
    page = MockPage()
    view.init_page(page)

    # Simulate input in Inicio
    test_url = "https://www.youtube.com/watch?v=draft123"
    view._home_draft_input = test_url

    # Navigate to ajustes
    view.navigate_to_section("ajustes")
    assert view.current_section == "ajustes"
    assert view._home_draft_input == test_url

    # Navigate back to inicio
    view.navigate_to_section("inicio")
    assert view.current_section == "inicio"
    assert view._home_draft_input == test_url


def test_flet_view_handle_reset_settings_modal_confirmation():
    view = FletView()
    page = MockPage()
    view.init_page(page)

    # Change theme and language first
    view.handle_theme_change("light")
    view.handle_language_change("en")

    # Trigger reset dialog
    view.handle_reset_settings()
    assert len(page.dialogs) >= 1
    dialog = page.dialogs[-1]
    assert isinstance(dialog, ft.AlertDialog)

    # Confirm reset via the dialog's confirm button
    confirm_btn = None
    for action in dialog.actions:
        if getattr(action, "key", None) == "confirm_reset_btn" or "Reset" in str(getattr(action, "text", "")) or "Restablecer" in str(getattr(action, "text", "")):
            confirm_btn = action
            break

    assert confirm_btn is not None
    confirm_btn.on_click(None)

    # Restored to dark and es
    assert view.current_theme == "dark"
    assert view.current_lang == "es"
    assert page.theme_mode == ft.ThemeMode.DARK


# --- T14: Pruebas de integración del adaptador gráfico FletView ---


def test_flet_view_ajustes_section_renders_settings_components(tmp_path: Path):
    """La sección «ajustes» monta la SettingsView localizada dentro del panel central."""
    view = FletView(settings_file=tmp_path / "settings.json")
    page = MockPage()
    view.init_page(page)

    view.navigate_to_section("ajustes")

    assert view.current_section == "ajustes"
    texts = _visible_texts(view._content_container)
    assert "Ajustes" in texts
    assert "APARIENCIA" in texts
    assert "IDIOMA" in texts
    # La navegación lateral también expone el cuarto ítem y lo marca activo.
    sidebar_texts = _visible_texts(page.controls[0].controls[0])
    assert "Ajustes" in sidebar_texts


def test_flet_view_theme_change_updates_page_and_persists(tmp_path: Path):
    """Conmutar de oscuro a claro actualiza page.theme_mode, la paleta y settings.json."""
    settings_file = tmp_path / "settings.json"
    view = FletView(settings_file=settings_file)
    page = MockPage()
    view.init_page(page)

    assert page.theme_mode == ft.ThemeMode.DARK

    view.handle_theme_change("light")

    light_palette = get_theme_palette("light")
    assert view.current_theme == "light"
    assert page.theme_mode == ft.ThemeMode.LIGHT
    assert page.bgcolor == light_palette["bg_app"]
    assert view._content_container.bgcolor == light_palette["bg_app"]

    on_disk = json.loads(settings_file.read_text(encoding="utf-8"))
    assert on_disk["theme"] == "light"
    assert on_disk["language"] == "es"
    assert isinstance(view.settings, dict) and view.settings.get("theme") == "light"

    view.handle_theme_change("dark")
    assert page.theme_mode == ft.ThemeMode.DARK
    assert json.loads(settings_file.read_text(encoding="utf-8"))["theme"] == "dark"


def test_flet_view_language_change_updates_window_title_and_children(tmp_path: Path):
    """El cambio de idioma traduce el título de la ventana, sidebar y vista activa."""
    settings_file = tmp_path / "settings.json"
    view = FletView(settings_file=settings_file)
    page = MockPage()
    view.init_page(page)
    view.navigate_to_section("ajustes")

    view.handle_language_change("en")

    assert view.current_lang == "en"
    assert page.title == "CODA · Your music, in your files."
    texts = _visible_texts(page.controls)
    for expected in ("Settings", "Home", "Downloads", "Files", "APPEARANCE", "LANGUAGE"):
        assert expected in texts
    assert "Ajustes" not in texts
    assert json.loads(settings_file.read_text(encoding="utf-8"))["language"] == "en"

    view.handle_language_change("es")
    assert page.title == "CODA · Tu música, en tus archivos."
    assert "Ajustes" in _visible_texts(page.controls)


def test_flet_view_reset_modal_cancel_keeps_current_preferences(tmp_path: Path):
    """Cancelar el modal de restablecimiento cierra el diálogo sin tocar los ajustes."""
    settings_file = tmp_path / "settings.json"
    view = FletView(settings_file=settings_file)
    page = MockPage()
    view.init_page(page)
    view.handle_theme_change("light")
    view.handle_language_change("en")

    view.handle_reset_settings()
    dialog = page.dialogs[-1]
    assert isinstance(dialog, ft.AlertDialog)
    assert dialog.title.value == "Reset settings"

    cancel_btn = next(action for action in dialog.actions if getattr(action, "key", None) == "cancel_reset_btn")
    cancel_btn.on_click(None)

    assert dialog.open is False
    assert view.current_theme == "light"
    assert view.current_lang == "en"
    assert page.theme_mode == ft.ThemeMode.LIGHT
    on_disk = json.loads(settings_file.read_text(encoding="utf-8"))
    assert on_disk["theme"] == "light"
    assert on_disk["language"] == "en"


def test_flet_view_reset_modal_confirm_restores_and_persists_defaults(tmp_path: Path):
    """Confirmar el modal restablece Modo Oscuro + Español, persiste y notifica."""
    settings_file = tmp_path / "settings.json"
    view = FletView(settings_file=settings_file)
    page = MockPage()
    view.init_page(page)
    view.handle_theme_change("light")
    view.handle_language_change("en")

    view.handle_reset_settings()
    dialog = page.dialogs[-1]
    assert dialog.title.value == "Reset settings"

    confirm_btn = next(action for action in dialog.actions if getattr(action, "key", None) == "confirm_reset_btn")
    confirm_btn.on_click(None)

    assert dialog.open is False
    assert view.current_theme == "dark"
    assert view.current_lang == "es"
    assert page.theme_mode == ft.ThemeMode.DARK
    assert page.title == "CODA · Tu música, en tus archivos."
    on_disk = json.loads(settings_file.read_text(encoding="utf-8"))
    assert on_disk["theme"] == "dark"
    assert on_disk["language"] == "es"
    assert page.snack_bar is not None
    assert "restaurados" in page.snack_bar.content.value


def test_flet_view_draft_preserved_through_real_text_field(tmp_path: Path):
    """El texto escrito en Inicio sobrevive a la navegación Inicio -> Ajustes -> Inicio."""
    view = FletView(settings_file=tmp_path / "settings.json")
    page = MockPage()
    view.init_page(page)

    url_field = _find_controls(view._content_container, ft.TextField)[0]
    draft_url = "https://www.youtube.com/watch?v=preserved123"
    url_field.value = draft_url
    url_field.on_change(SimpleNamespace(control=url_field))

    assert view._home_draft_input == draft_url

    view.navigate_to_section("ajustes")
    assert view._home_draft_input == draft_url

    view.navigate_to_section("inicio")
    restored_field = _find_controls(view._content_container, ft.TextField)[0]
    assert restored_field.value == draft_url
    assert view._home_draft_input == draft_url


def test_flet_view_settings_changes_do_not_block_download_thread(tmp_path: Path):
    """Los cambios de tema/idioma no bloquean ni alteran el hilo de descargas en curso."""
    view = FletView(settings_file=tmp_path / "settings.json")
    page = MockPage()
    view.init_page(page)

    view.active_progress = ProgressEvent(phase=DownloadPhase.DOWNLOADING, percentage=42.0)
    view.has_active_download = True

    stop_event = threading.Event()
    ticks: List[int] = []

    def download_worker() -> None:
        while not stop_event.is_set():
            ticks.append(1)
            time.sleep(0.005)

    worker = threading.Thread(target=download_worker, daemon=True)
    worker.start()
    try:
        time.sleep(0.02)
        ticks_before = len(ticks)

        started = time.perf_counter()
        view.handle_theme_change("light")
        view.handle_language_change("en")
        elapsed = time.perf_counter() - started

        time.sleep(0.02)
        ticks_after = len(ticks)

        assert worker.is_alive(), "El hilo de descargas fue bloqueado por el cambio de ajustes."
        assert ticks_after > ticks_before, "El hilo de descargas dejó de avanzar durante el cambio."
        assert elapsed < 1.5, f"La conmutación de ajustes tardó demasiado: {elapsed:.3f}s"
        assert view.active_progress is not None
        assert view.active_progress.percentage == 42.0
        assert view.has_active_download is True
    finally:
        stop_event.set()
        worker.join(timeout=1.0)


def test_flet_view_ignores_unsupported_theme_and_language(tmp_path: Path):
    """Valores no admitidos se ignoran sin lanzar excepciones ni ensuciar la configuración."""
    settings_file = tmp_path / "settings.json"
    view = FletView(settings_file=settings_file)
    page = MockPage()
    view.init_page(page)

    view.handle_theme_change("neon")
    view.handle_language_change("fr")

    assert view.current_theme == "dark"
    assert view.current_lang == "es"
    assert page.theme_mode == ft.ThemeMode.DARK
    on_disk = json.loads(settings_file.read_text(encoding="utf-8"))
    assert on_disk["theme"] == "dark"
    assert on_disk["language"] == "es"

