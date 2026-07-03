"""Entry point for the Zillow Scraper desktop application."""

import logging
import os
import sys

from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import QApplication

# Make the src package importable whether launched from here or the project root.
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PARENT_DIR = os.path.dirname(CURRENT_DIR)
for path in (PARENT_DIR, CURRENT_DIR):
    if path not in sys.path:
        sys.path.insert(0, path)

try:
    from src.agent_scraper import url_into_csv
    from src.gui_interface import ModernScraperInterface
    from src.town_scraper import ZillowScraper
except ImportError:
    from agent_scraper import url_into_csv
    from gui_interface import ModernScraperInterface
    from town_scraper import ZillowScraper

logger = logging.getLogger(__name__)

ICON_CANDIDATES = ("zillow_icon.ico", "zillow_icon.png")


class QtLogHandler(logging.Handler):
    """Logging handler that forwards formatted records to a Qt signal."""

    def __init__(self, emit_signal):
        super().__init__()
        self._emit_signal = emit_signal

    def emit(self, record):
        try:
            message = self.format(record)
            if message.strip():
                self._emit_signal.emit(message.strip())
        except Exception:
            self.handleError(record)


class ScraperThread(QThread):
    """Runs a scrape off the UI thread and streams log output to the interface."""

    finished = pyqtSignal(str)
    error = pyqtSignal(str)
    progress_update = pyqtSignal(str)

    def __init__(self, scraper_type, url):
        super().__init__()
        self.scraper_type = scraper_type
        self.url = url

    def run(self):
        handler = QtLogHandler(self.progress_update)
        handler.setFormatter(logging.Formatter("%(message)s"))
        root_logger = logging.getLogger()
        previous_level = root_logger.level
        root_logger.addHandler(handler)
        root_logger.setLevel(logging.INFO)

        try:
            if self.scraper_type == "town":
                csv_filename = self._run_town_scraper()
            else:
                csv_filename = url_into_csv(self.url, keep_open=False)

            if csv_filename and os.path.exists(csv_filename):
                self.finished.emit(csv_filename)
            else:
                self.error.emit("No CSV file was created")
        except Exception as exc:
            self.error.emit(str(exc))
        finally:
            root_logger.removeHandler(handler)
            root_logger.setLevel(previous_level)

    def _run_town_scraper(self):
        scraper = ZillowScraper(self.url)
        scraper.run_scraper(keep_open=False)

        csv_filename = f"{scraper.town_name}_data.csv"
        if not os.path.exists(csv_filename):
            csv_filename = f"{scraper.town_name}_partial_data.csv"
        return csv_filename


def find_app_icon():
    """Return the first existing icon path, or None if none is found."""
    search_dirs = [
        os.path.join(CURRENT_DIR, "..", "images"),
        os.path.join("images"),
        ".",
    ]
    for directory in search_dirs:
        for name in ICON_CANDIDATES:
            path = os.path.join(directory, name)
            if os.path.exists(path):
                return path
    return None


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Zillow Scraper Pro")
    app.setApplicationVersion("2.0")

    icon_path = find_app_icon()
    if icon_path:
        app.setWindowIcon(QIcon(icon_path))

    if hasattr(Qt, "AA_EnableHighDpiScaling"):
        app.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    if hasattr(Qt, "AA_UseHighDpiPixmaps"):
        app.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    window = ModernScraperInterface()
    window.show()
    window.raise_()
    window.activateWindow()

    sys.exit(app.exec_())


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    main()
