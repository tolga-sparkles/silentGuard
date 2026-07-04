"""Cross-platform notification manager for SilentGuard."""

from dataclasses import dataclass
import subprocess
import sys
from typing import Literal

from silentguard.config import load_settings

try:
    from plyer import notification  # type: ignore
except ImportError:
    notification = None  # type: ignore[assignment]


NotificationStatus = Literal["sent", "filtered", "backend_missing", "backend_error"]
_qt_tray_icon = None


@dataclass(frozen=True)
class NotificationResult:
    status: NotificationStatus
    detail: str = ""


class NotificationManager:
    """Handles desktop notifications with level filtering."""

    LEVELS = {"off": -1, "info": 0, "warning": 1, "critical": 2}

    def __init__(self):
        self._settings = load_settings()
        self._level = self.LEVELS.get(
            self._settings.get("notification_level", "warning"), 1
        )

    def notify(
        self,
        title: str,
        message: str,
        level: str = "warning",
        bypass_filter: bool = False,
    ) -> NotificationResult:
        """Send a desktop notification if level permits."""
        if not bypass_filter and (
            self._level == -1 or self.LEVELS.get(level, 1) < self._level
        ):
            return NotificationResult(
                "filtered",
                "Bildirim seviyesi bu mesajı filtreliyor.",
            )

        try:
            if _qt_tray_icon is not None and _qt_tray_icon.isVisible():
                _qt_tray_icon.showMessage(title, message)
                return NotificationResult(
                    "sent",
                    "Bildirim uygulama tray altyapısıyla gönderildi.",
                )
            if notification:
                notification.notify(
                    title=title,
                    message=message,
                    app_name="SilentGuard",
                    timeout=10,
                )
                return NotificationResult("sent", "Bildirim gönderildi.")
            if sys.platform == "darwin":
                subprocess.run(
                    [
                        "osascript",
                        "-e",
                        (
                            f'display notification "{_escape_apple_script(message)}" '
                            f'with title "{_escape_apple_script(title)}"'
                        ),
                    ],
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                return NotificationResult(
                    "sent",
                    "Bildirim macOS native altyapısıyla gönderildi.",
                )
            return NotificationResult(
                "backend_missing",
                "Bildirim altyapısı bulunamadı.",
            )
        except Exception as exc:
            return NotificationResult(
                "backend_error",
                f"Bildirim altyapısı gönderim sırasında hata verdi: {exc}",
            )

    def info(self, title: str, message: str) -> NotificationResult:
        return self.notify(title, message, "info")

    def warning(self, title: str, message: str) -> NotificationResult:
        return self.notify(title, message, "warning")

    def critical(self, title: str, message: str) -> NotificationResult:
        return self.notify(title, message, "critical")


def _escape_apple_script(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def set_qt_tray_icon(tray_icon) -> None:
    global _qt_tray_icon
    _qt_tray_icon = tray_icon
