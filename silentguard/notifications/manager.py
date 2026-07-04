"""Cross-platform notification manager for SilentGuard."""
from typing import Optional
from silentguard.config import load_settings

try:
    from plyer import notification  # type: ignore
except ImportError:
    notification = None  # type: ignore[assignment]


class NotificationManager:
    """Handles desktop notifications with level filtering."""

    LEVELS = {"off": -1, "info": 0, "warning": 1, "critical": 2}

    def __init__(self):
        self._settings = load_settings()
        self._level = self.LEVELS.get(
            self._settings.get("notification_level", "warning"), 1
        )

    def notify(self, title: str, message: str, level: str = "warning") -> None:
        """Send a desktop notification if level permits."""
        if self._level == -1 or self.LEVELS.get(level, 1) < self._level:
            return

        if not notification:
            return

        try:
            notification.notify(
                title=title,
                message=message,
                app_name="SilentGuard",
                timeout=10,
            )
        except Exception:
            pass

    def info(self, title: str, message: str) -> None:
        self.notify(title, message, "info")

    def warning(self, title: str, message: str) -> None:
        self.notify(title, message, "warning")

    def critical(self, title: str, message: str) ->None:
        self.notify(title, message, "critical")
