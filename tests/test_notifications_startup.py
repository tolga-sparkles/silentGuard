import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from silentguard.notifications.manager import NotificationManager
from silentguard.notifications.manager import set_qt_tray_icon
from silentguard.platform import startup


class NotificationManagerTests(unittest.TestCase):
    def _manager(self, level="warning"):
        with patch(
            "silentguard.notifications.manager.load_settings",
            return_value={"notification_level": level},
        ):
            return NotificationManager()

    def test_info_is_filtered_when_threshold_is_warning(self):
        manager = self._manager("warning")
        backend = Mock()
        with patch("silentguard.notifications.manager.notification", backend):
            result = manager.info("Title", "Message")
        self.assertEqual(result.status, "filtered")
        backend.notify.assert_not_called()

    def test_warning_passes_filter_and_is_sent(self):
        manager = self._manager("warning")
        backend = Mock()
        with patch("silentguard.notifications.manager.notification", backend):
            result = manager.warning("Title", "Message")
        self.assertEqual(result.status, "sent")
        backend.notify.assert_called_once()

    def test_missing_backend_is_reported(self):
        manager = self._manager("info")
        with (
            patch("silentguard.notifications.manager.notification", None),
            patch("silentguard.notifications.manager.sys.platform", "linux"),
        ):
            result = manager.info("Title", "Message")
        self.assertEqual(result.status, "backend_missing")

    def test_macos_native_fallback_is_used_when_plyer_is_missing(self):
        manager = self._manager("info")
        with (
            patch("silentguard.notifications.manager.notification", None),
            patch("silentguard.notifications.manager.sys.platform", "darwin"),
            patch("silentguard.notifications.manager.subprocess.run") as run,
        ):
            result = manager.info("Title", 'Message "quoted"')
        self.assertEqual(result.status, "sent")
        run.assert_called_once()

    def test_backend_error_is_reported(self):
        manager = self._manager("info")
        backend = Mock()
        backend.notify.side_effect = RuntimeError("no permission")
        with patch("silentguard.notifications.manager.notification", backend):
            result = manager.info("Title", "Message")
        self.assertEqual(result.status, "backend_error")

    def test_registered_qt_tray_is_preferred(self):
        manager = self._manager("info")
        tray = Mock()
        tray.isVisible.return_value = True
        set_qt_tray_icon(tray)
        try:
            result = manager.info("Title", "Message")
        finally:
            set_qt_tray_icon(None)
        self.assertEqual(result.status, "sent")
        tray.showMessage.assert_called_once_with("Title", "Message")


class StartupIntegrationTests(unittest.TestCase):
    def test_enable_and_disable_startup_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "silentguard.desktop"
            ok, _ = startup.set_startup_enabled(
                True,
                path_resolver=lambda: path,
                content_factory=lambda: "autostart",
            )
            self.assertTrue(ok)
            self.assertTrue(path.exists())
            self.assertEqual(path.read_text(encoding="utf-8"), "autostart")
            self.assertTrue(startup.is_startup_enabled(lambda: path))

            ok, _ = startup.set_startup_enabled(False, path_resolver=lambda: path)
            self.assertTrue(ok)
            self.assertFalse(path.exists())

    def test_path_generation_for_macos_linux_and_windows(self):
        home = Path("/Users/example")
        self.assertEqual(
            startup._startup_path("darwin", home),
            home / "Library" / "LaunchAgents" / "com.silentguard.app.plist",
        )
        self.assertEqual(
            startup._startup_path("linux", home),
            home / ".config" / "autostart" / "silentguard.desktop",
        )
        with patch.dict("os.environ", {"APPDATA": r"C:\Users\example\AppData\Roaming"}):
            self.assertEqual(
                startup._startup_path("win32", home),
                Path(r"C:\Users\example\AppData\Roaming")
                / "Microsoft"
                / "Windows"
                / "Start Menu"
                / "Programs"
                / "Startup"
                / "SilentGuard.cmd",
            )

    def test_startup_failure_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            blocker = Path(tmp) / "blocked"
            blocker.write_text("not a directory", encoding="utf-8")
            path = blocker / "silentguard.desktop"
            ok, message = startup.set_startup_enabled(
                True,
                path_resolver=lambda: path,
                content_factory=lambda: "autostart",
            )
            self.assertFalse(ok)
            self.assertIn("Başlangıç ayarı uygulanamadı", message)


if __name__ == "__main__":
    unittest.main()
