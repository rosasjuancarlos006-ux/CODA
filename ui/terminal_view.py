import datetime
import logging
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from rich.console import Console
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.table import Table
from rich.text import Text

from config import SETTINGS_FILE, SUPPORTED_LANGUAGES
from core.events import DownloadPhase, ProgressEvent
from ui.view_interface import ViewInterface
from utils.file_manager import AudioFileInfo
from utils.format_validator import resolve_audio_format
from utils.i18n import DEFAULT_LANGUAGE, resolve_i18n_message
from utils.platform_validator import (
    DEFAULT_PLATFORM,
    PLATFORM_DISPLAY_NAMES,
    PlatformType,
    normalize_platform_input,
)
from utils.settings_manager import load_settings_or_default

logger = logging.getLogger(__name__)

# En Windows aseguramos que stdout maneje caracteres Unicode / utf-8 sin crashear en cp1252
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

BANNER_ASCII = r"""
   ______ ____  ____   ___ 
  / ____// __ \/ __ \ /   |
 / /    / / / / / / // /| |
/ /___ / /_/ / /_/ // ___ |
\____/ \____/_____//_/  |_|
"""


class TerminalView:
    """
    Concrete implementation of ViewInterface using Rich for interactive terminal rendering.
    """

    def __init__(
        self,
        console: Optional[Console] = None,
        settings_file: Optional[Path] = None,
        hoy: Optional[datetime.datetime] = None,
    ):
        self.console = console or Console(highlight=False)
        self._progress: Optional[Progress] = None
        self._task_id: Optional[int] = None

        # Cargar idioma desde settings.json
        self.settings_file = settings_file or SETTINGS_FILE
        reference = hoy if hoy is not None else datetime.datetime.now()
        settings, _ = load_settings_or_default(self.settings_file, reference)
        lang = settings.get("language", DEFAULT_LANGUAGE)
        self.current_lang = lang if lang in SUPPORTED_LANGUAGES else DEFAULT_LANGUAGE

    def set_language(self, lang: str) -> None:
        """Cambia el idioma activo de la vista terminal."""
        if lang in SUPPORTED_LANGUAGES:
            self.current_lang = lang

    def _t(self, key: str, **params: Any) -> str:
        """Atajo para resolver mensaje internacionalizado con el idioma actual."""
        return resolve_i18n_message(self.current_lang, key, params if params else None)

    def show_banner(self) -> None:
        """Render the welcome banner."""
        banner_text = Text(BANNER_ASCII, style="bold cyan")
        # Use appropriate tagline based on language
        tagline = Text(self._t("terminal.banner_tagline"), style="dim white")
        self.console.print(banner_text)
        self.console.print(tagline)

    def show_main_menu(self) -> str:
        """Display the primary interactive options and return the user's choice."""
        menu_content = Text()
        menu_content.append("  [1] ", style="bold cyan")
        menu_content.append(self._t("terminal.menu_option_download") + "\n", style="white")
        menu_content.append("  [2] ", style="bold cyan")
        menu_content.append(self._t("terminal.menu_option_library") + "\n", style="white")
        menu_content.append("  [3] ", style="bold red")
        menu_content.append(self._t("terminal.menu_option_exit"), style="white")

        self.console.print(
            Panel(
                menu_content,
                title=f"[bold yellow]{self._t('terminal.panel_control')}[/bold yellow]",
                subtitle=f"[dim]{self._t('terminal.menu_select_prompt')}[/dim]",
                border_style="bright_blue",
                padding=(1, 2)
            )
        )
        return self.console.input(f"[bold yellow]{self._t('terminal.menu_select_prompt')}[/bold yellow] ").strip()

    def prompt_platform(self) -> str:
        """Prompt user for target platform ('youtube' or 'youtube_music')."""
        self.console.print(f"\n[bold cyan]{self._t('terminal.platform_title')}[/bold cyan]")
        self.console.print(f"  [1] [white]{self._t('terminal.platform_youtube')}[/white]")
        self.console.print(f"  [2] [white]{self._t('terminal.platform_youtube_music')}[/white]\n")

        retries = 0
        max_retries = 3

        while retries < max_retries:
            try:
                raw_input = self.console.input(f"[cyan]{self._t('terminal.platform_prompt')}[/cyan]")
            except KeyboardInterrupt:
                logger.info("Platform selection interrupted by user.")
                raise

            is_valid, chosen_platform = normalize_platform_input(raw_input)
            if is_valid and chosen_platform is not None:
                logger.info(f"Selected platform: {chosen_platform}")
                return chosen_platform

            retries += 1
            logger.debug(f"Invalid platform option entered: '{raw_input}'")

            if retries < max_retries:
                self.show_warning(self._t("terminal.warning_invalid_platform"))

        self.show_warning(self._t("terminal.warning_fallback_platform"))
        logger.info("Max retries exceeded. Falling back to default platform: youtube")
        return DEFAULT_PLATFORM

    def prompt_query(self, platform_name: str) -> str:
        """Prompt user for search terms or resource URL."""
        self.console.print(f"\n[bold cyan]{self._t('terminal.download_from', platform=platform_name)}[/bold cyan]")
        return self.console.input(f"[white]{self._t('terminal.query_prompt')}[/white]").strip()

    def prompt_playlist_limit(self) -> Optional[int]:
        """Prompt user for download track limit for playlists (None = all)."""
        self.console.print(f"\n[bold yellow]{self._t('terminal.playlist_config')}[/bold yellow]")
        limit_input = self.console.input(f"[cyan]{self._t('terminal.playlist_limit_prompt')}[/cyan]").strip()
        if not limit_input:
            return None

        try:
            parsed_limit = int(limit_input)
            if parsed_limit > 0:
                return parsed_limit
            else:
                self.show_warning(self._t("terminal.warning_invalid_limit"))
                return None
        except ValueError:
            self.show_warning(self._t("terminal.warning_invalid_input"))
            return None

    def prompt_audio_format(self, is_playlist: bool) -> str:
        """Prompt user for desired audio format ('mp3', 'm4a', 'opus')."""
        if is_playlist:
            self.show_warning(self._t("terminal.warning_playlist_format"))

        retries = 0
        max_retries = 3

        while retries < max_retries:
            try:
                raw_input = self.console.input(f"[cyan]{self._t('terminal.format_prompt')}[/cyan]")
            except KeyboardInterrupt:
                logger.info("Format selection interrupted by user.")
                raise

            is_valid, chosen_format = resolve_audio_format(raw_input)
            if is_valid:
                logger.info(f"Selected audio format: {chosen_format}")
                return chosen_format

            retries += 1
            logger.debug(f"Invalid format option entered: '{raw_input}'")

            if retries < max_retries:
                self.show_warning(self._t("terminal.warning_invalid_format_list"))

        self.show_warning(self._t("terminal.warning_fallback_format"))
        logger.info("Max retries exceeded. Falling back to default format: mp3")
        return "mp3"

    def show_platform_mismatch(self, selected: str, adapted: str) -> None:
        """Display pedagogical notification of platform auto-adaptation."""
        sel_name = PLATFORM_DISPLAY_NAMES.get(selected, selected)
        det_name = PLATFORM_DISPLAY_NAMES.get(adapted, adapted)
        self.show_warning(self._t("terminal.warning_adaptation_msg", selected=sel_name, detected=det_name))
        self.show_info(self._t("terminal.warning_adaptation_auto", detected=det_name))

    def show_info(self, message: str) -> None:
        """Display informational notification."""
        self.console.print(f"[bold blue]{self._t('terminal.info_icon')}[/bold blue] {message}")

    def show_warning(self, message: str) -> None:
        """Display warning notification."""
        self.console.print(f"[bold yellow]{self._t('terminal.warning_icon')}[/bold yellow] [yellow]{message}[/yellow]")

    def show_error(self, message: str, error_type: Optional[str] = None) -> None:
        """Display error notification with optional error categorization."""
        raw_lower = message.lower()

        if error_type == "ffmpeg_missing" or "ffmpeg" in raw_lower:
            friendly_title = self._t("terminal.error_ffmpeg_missing_title")
            friendly_desc = self._t("terminal.error_ffmpeg_missing_desc")
        elif "private video" in raw_lower or "este video es privado" in raw_lower:
            friendly_title = self._t("terminal.error_private_video_title")
            friendly_desc = self._t("terminal.error_private_video_desc")
        elif "sign in to confirm your age" in raw_lower or "age-restricted" in raw_lower:
            friendly_title = self._t("terminal.error_age_restricted_title")
            friendly_desc = self._t("terminal.error_age_restricted_desc")
        elif any(term in raw_lower for term in ("getaddrinfo failed", "network is unreachable", "connection", "offline", "timeout")):
            friendly_title = self._t("terminal.error_connection_title")
            friendly_desc = self._t("terminal.error_connection_desc")
        elif "is not a valid url" in raw_lower:
            friendly_title = self._t("terminal.error_invalid_url_title")
            friendly_desc = self._t("terminal.error_invalid_url_desc")
        else:
            friendly_title = self._t("terminal.error_operation_title")
            friendly_desc = message if len(message) < 200 else f"{message[:200]}..."

        self.console.print(
            Panel(
                Text(friendly_desc, style="white"),
                title=f"[bold red]{self._t('terminal.x_icon')} {friendly_title}[/bold red]",
                border_style="red",
                padding=(1, 2)
            )
        )

    def show_single_success(self, result: Dict[str, Any]) -> None:
        """Display aesthetic completion summary for an individual track download."""
        title = result.get("title", self._t("terminal.unknown"))
        uploader = result.get("uploader", self._t("terminal.unknown"))
        duration = result.get("duration", 0)
        mins, secs = divmod(duration, 60)
        time_str = f"{mins}:{secs:02d} min" if duration else "N/A"
        path = result.get("mp3_path", "N/A")
        fmt = result.get("audio_format", "mp3").upper()

        meta_flag = result.get("metadata_applied")
        if meta_flag is True:
            meta_status = self._t("terminal.label_meta_embedded")
        elif meta_flag == "partial":
            meta_status = self._t("terminal.label_meta_partial")
        else:
            if fmt != "MP3":
                meta_status = self._t("terminal.label_meta_unsupported", fmt=fmt)
            else:
                meta_status = self._t("terminal.label_meta_failed")

        grid = Table.grid(padding=(0, 2))
        grid.add_column(style="bold cyan", justify="right")
        grid.add_column(style="white")

        grid.add_row(self._t("terminal.label_title"), title)
        grid.add_row(self._t("terminal.label_artist"), uploader)
        grid.add_row(self._t("terminal.label_format"), fmt)
        grid.add_row(self._t("terminal.label_duration"), time_str)
        grid.add_row(self._t("terminal.label_metadata"), meta_status)
        grid.add_row(self._t("terminal.label_path"), str(path))

        self.console.print(
            Panel(
                grid,
                title=f"[bold green]{self._t('terminal.check_icon')} {self._t('terminal.success_completed')}[/bold green]",
                border_style="green",
                padding=(1, 2)
            )
        )

    def show_playlist_summary(self, summary: Dict[str, Any], output_dir: Path) -> None:
        """Display table/panel summary for an entire playlist download."""
        playlist_title = summary.get("playlist_title", self._t("terminal.playlist_title"))
        successful = summary.get("successful", [])
        failed = summary.get("failed", [])
        total_found = summary.get("total_in_playlist", 0)

        summary_table = Table(
            title=f"{self._t('terminal.playlist_summary')}: {playlist_title}",
            title_style="bold magenta",
            header_style="bold cyan",
            border_style="bright_blue"
        )
        summary_table.add_column(self._t("terminal.table_col_number"), justify="center", style="dim", width=4)
        summary_table.add_column(self._t("terminal.table_col_title"), style="white")
        summary_table.add_column(self._t("terminal.table_col_status"), justify="center", width=12)

        for item in successful:
            summary_table.add_row(
                str(item.get("index", "-")),
                item.get("title", self._t("terminal.untitled")),
                f"[bold green]{self._t('terminal.status_completed')}[/bold green]"
            )

        for item in failed:
            summary_table.add_row(
                str(item.get("index", "-")),
                item.get("title", self._t("terminal.untitled")),
                f"[bold red]{self._t('terminal.status_failed')}[/bold red]"
            )

        self.console.print(summary_table)

        stats_text = (
            f"[bold]{self._t('terminal.playlist_total')}:[/bold] {total_found}  |  "
            f"[bold green]{self._t('terminal.playlist_successful')}:[/bold green] {len(successful)}  |  "
            f"[bold red]{self._t('terminal.playlist_failed')}:[/bold red] {len(failed)}\n"
            f"[dim]{self._t('terminal.destination')}: {output_dir.resolve()}[/dim]"
        )
        self.console.print(Panel(stats_text, border_style="magenta", padding=(0, 1)))

    def show_downloads_table(self, downloads: List[AudioFileInfo]) -> None:
        """Render structured table displaying locally downloaded audio tracks."""
        table = Table(
            title=self._t("terminal.table_library"),
            header_style="bold cyan",
            border_style="blue"
        )
        table.add_column(self._t("terminal.table_col_name"), style="bold white")
        table.add_column(self._t("terminal.table_col_format"), justify="center", style="bold green", width=10)
        table.add_column(self._t("terminal.table_col_size"), justify="right", style="yellow", width=14)
        table.add_column(self._t("terminal.table_col_date"), justify="center", style="dim white", width=18)

        for item in downloads:
            size_mb = item.size_bytes / (1024 * 1024)
            size_str = f"{size_mb:.2f} MB" if size_mb >= 0.1 else f"{item.size_bytes / 1024:.1f} KB"
            date_str = datetime.datetime.fromtimestamp(item.modified_timestamp).strftime("%Y-%m-%d %H:%M")
            table.add_row(item.name, item.format.upper(), size_str, date_str)

        self.console.print(table)

    def show_empty_downloads(self) -> None:
        """Display friendly notification when no downloaded tracks exist."""
        self.console.print(
            Panel(
                Text(self._t("terminal.no_audio_files"), style="dim italic"),
                title=self._t("terminal.panel_library"),
                border_style="blue",
                padding=(1, 2)
            )
        )

    def start_progress_task(self, title: str, total: Optional[int] = None) -> None:
        """Initiate or activate a long-running progress visualization task."""
        self.stop_progress_task()
        self._progress = Progress(
            SpinnerColumn(spinner_name="dots", style="cyan"),
            TextColumn("[bold cyan]{task.description}"),
            BarColumn(bar_width=30, style="dim white", complete_style="bold green"),
            TimeElapsedColumn(),
            console=self.console,
            transient=True
        )
        self._progress.start()
        self._task_id = self._progress.add_task(title, total=total if total is not None else 100)

    def stop_progress_task(self) -> None:
        """Conclude and dismiss any active progress visualization."""
        if self._progress is not None:
            try:
                self._progress.stop()
            except Exception:
                pass
            self._progress = None
            self._task_id = None

    def on_progress(self, event: ProgressEvent) -> None:
        """Handle incoming progress event and update presentation accordingly with graceful visual degradation."""
        desc = event.message
        if not desc:
            if event.phase == DownloadPhase.PREPARING:
                desc = self._t("terminal.download_preparing")
            elif event.phase == DownloadPhase.DOWNLOADING:
                desc = self._t("terminal.download_progress_desc", item=event.item_title or "stream")
            elif event.phase == DownloadPhase.CONVERTING:
                desc = self._t("terminal.convert_progress")
            elif event.phase == DownloadPhase.METADATA:
                desc = self._t("terminal.metadata_progress")
            elif event.phase == DownloadPhase.COMPLETED:
                desc = self._t("terminal.download_complete")
            else:
                desc = self._t("terminal.clearing_progress")

        if event.current_item and event.total_items:
            prefix = f"[{event.current_item}/{event.total_items}] "
            desc = prefix + desc

        if self._progress is None or self._task_id is None:
            self.start_progress_task(desc, total=100)

        if self._progress is not None and self._task_id is not None:
            # Degradación visual: si percentage es None, mantiene barra indeterminada / spinner
            if event.percentage is not None:
                self._progress.update(self._task_id, description=desc, completed=event.percentage, total=100)
            else:
                self._progress.update(self._task_id, description=desc)

    # Implementaciones para compatibilidad con métodos ampliados de ViewInterface (Tarea 8)
    def show_search_results(self, results: List[Dict[str, Any]]) -> None:
        """Display search results in terminal format."""
        if not results:
            self.show_info(self._t("terminal.search_no_results"))
            return

        table = Table(
            title=self._t("terminal.table_search_results"),
            header_style="bold cyan",
            border_style="blue"
        )
        table.add_column(self._t("terminal.table_col_number"), justify="center", width=4)
        table.add_column(self._t("terminal.table_col_title"), style="white")
        table.add_column(self._t("terminal.table_col_duration"), justify="center", width=10)

        for idx, item in enumerate(results, start=1):
            table.add_row(str(idx), item.get("title", self._t("terminal.unknown")), item.get("duration_str", "N/A"))
        self.console.print(table)

    def show_queue_state(self, queue: List[Any]) -> None:
        """Display queue state in terminal format."""
        if not queue:
            self.show_info(self._t("terminal.queue_empty"))
            return
        self.show_info(self._t("terminal.queue_pending", count=len(queue)))

    def show_toast(self, message: str) -> None:
        """Display brief toast message as terminal info."""
        self.show_info(message)

    def show_modal_error(self, title: str, message: str, buttons: List[str]) -> str:
        """Display error panel and return the first default action button."""
        self.show_error(f"{title}: {message}")
        return buttons[0] if buttons else self._t("terminal.accept")

    def navigate_to_section(self, section: str) -> None:
        """Handle section navigation in terminal (informational)."""
        logger.debug(f"Terminal navigation to section: {section}")