"""Tray controller — the always-on component.

Manages the system tray icon and on-demand window lifecycle.
When the user closes the window, all widgets are destroyed and GC'd.
Only the service + tray remain in memory.
"""
import logging
from typing import Optional

from PySide6.QtWidgets import QSystemTrayIcon, QMenu, QApplication
from PySide6.QtCore import QObject, Slot
from PySide6.QtGui import QAction

from silentguard.service import MeasurementService
from silentguard.ui.theme import tray_icon, get_stylesheet
from silentguard.config import load_settings
from silentguard.notifications import set_qt_tray_icon

logger = logging.getLogger(__name__)


class TrayController(QObject):
    """Keeps the tray icon alive; creates windows on demand."""

    def __init__(self, service: MeasurementService, dev_mode: bool = False):
        super().__init__()
        self._service = service
        self._dev_mode = dev_mode
        self._window = None
        self._settings_win = None
        self._settings = load_settings()

        self._tray = QSystemTrayIcon()
        self._tray.setIcon(tray_icon(64))
        self._tray.setToolTip("SilentGuard")
        self._tray.setVisible(True)
        set_qt_tray_icon(self._tray)

        menu = QMenu()
        show_action = QAction("Durumu Göster", menu)
        show_action.triggered.connect(self._show_window)
        settings_action = QAction("Ayarlar", menu)
        settings_action.triggered.connect(self._show_settings)
        quit_action = QAction("Çıkış", menu)
        quit_action.triggered.connect(self._quit)
        menu.addAction(show_action)
        menu.addAction(settings_action)
        menu.addSeparator()
        menu.addAction(quit_action)
        self._tray.setContextMenu(menu)
        self._tray.activated.connect(self._on_activated)

        service.alert_ready.connect(self._on_alert)

    @Slot()
    def _show_window(self) -> None:
        if self._window is None:
            from silentguard.ui.main_window import MainWindow
            self._window = MainWindow(self._service, self._dev_mode)
            self._window.window_closed.connect(self._on_window_closed)
        self._window.show()
        self._window.raise_()
        self._window.activateWindow()

    @Slot()
    def _show_settings(self) -> None:
        from silentguard.ui.pages import SettingsWindow
        if self._settings_win is None:
            self._settings_win = SettingsWindow()
            self._settings_win.theme_changed.connect(self._on_theme_changed)
        self._settings_win.show()
        self._settings_win.raise_()
        self._settings_win.activateWindow()

    @Slot(str)
    def _on_theme_changed(self, theme: str) -> None:
        self._settings["theme"] = theme
        app = QApplication.instance()
        if app:
            app.setStyleSheet(get_stylesheet(theme))
        self._tray.setIcon(tray_icon(64, theme))

    @Slot()
    def _on_window_closed(self) -> None:
        if self._window is not None:
            self._window.deleteLater()
            self._window = None
        logger.debug("Window destroyed, only service + tray remain")

    def _on_activated(self, reason) -> None:
        if reason in (QSystemTrayIcon.ActivationReason.DoubleClick,
                       QSystemTrayIcon.ActivationReason.Trigger):
            self._show_window()

    @Slot(str, int)
    def _on_alert(self, message: str, severity: int) -> None:
        pass

    @Slot()
    def _quit(self) -> None:
        if self._window is not None:
            self._window.cleanup()
        self._service.stop()
        self._tray.hide()
        QApplication.quit()
