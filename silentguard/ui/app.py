"""Application bootstrap — Service + Tray, no window until requested."""
import sys
import logging

from PySide6.QtWidgets import QApplication

from silentguard.service import MeasurementService
from silentguard.ui.tray_controller import TrayController
from silentguard.config import load_settings
from silentguard.ui.theme import get_stylesheet

logger = logging.getLogger(__name__)


def run_app(dev_mode: bool = False) -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("SilentGuard")
    app.setQuitOnLastWindowClosed(False)

    # Apply theme early (for tray menu styling)
    settings = load_settings()
    app.setStyleSheet(get_stylesheet(settings.get("theme", "light")))

    # Start background service (always running)
    service = MeasurementService()
    service.start()

    # Tray controller (always running, lightweight)
    tray = TrayController(service, dev_mode)

    # Cleanup on quit
    app.aboutToQuit.connect(lambda: service.stop())

    logger.info("SilentGuard started — service running, window on demand")
    return app.exec()
