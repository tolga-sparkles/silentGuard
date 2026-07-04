"""User-level autostart integration for SilentGuard."""

from __future__ import annotations

import os
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Callable
from xml.sax.saxutils import escape

APP_ID = "com.silentguard.app"
APP_NAME = "SilentGuard"


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _launch_command() -> list[str]:
    return [sys.executable, "-m", "silentguard"]


def _home() -> Path:
    return Path.home()


def _macos_path(home: Path | None = None) -> Path:
    return (home or _home()) / "Library" / "LaunchAgents" / f"{APP_ID}.plist"


def _linux_path(home: Path | None = None) -> Path:
    return (home or _home()) / ".config" / "autostart" / "silentguard.desktop"


def _windows_path(home: Path | None = None) -> Path:
    base = Path(os.environ.get("APPDATA", str((home or _home()) / "AppData" / "Roaming")))
    return base / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / "SilentGuard.cmd"


def _startup_path(platform: str | None = None, home: Path | None = None) -> Path:
    platform = platform or sys.platform
    if platform == "darwin":
        return _macos_path(home)
    if platform.startswith("win"):
        return _windows_path(home)
    return _linux_path(home)


def _macos_plist() -> str:
    command = _launch_command()
    args = "\n".join(f"        <string>{escape(part)}</string>" for part in command)
    cwd = escape(str(_repo_root()))
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
 "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>{APP_ID}</string>
    <key>ProgramArguments</key>
    <array>
{args}
    </array>
    <key>WorkingDirectory</key>
    <string>{cwd}</string>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <false/>
</dict>
</plist>
"""


def _linux_desktop() -> str:
    command = " ".join(shlex.quote(part) for part in _launch_command())
    cwd = _repo_root()
    return f"""[Desktop Entry]
Type=Application
Name={APP_NAME}
Comment=Bilgisayar sağlığı asistanı
Exec={command}
Path={cwd}
Terminal=false
X-GNOME-Autostart-enabled=true
"""


def _windows_cmd() -> str:
    command = subprocess.list2cmdline(_launch_command())
    cwd = _repo_root()
    return f"""@echo off
cd /d "{cwd}"
start "" {command}
"""


def _startup_content(platform: str | None = None) -> str:
    platform = platform or sys.platform
    if platform == "darwin":
        return _macos_plist()
    if platform.startswith("win"):
        return _windows_cmd()
    return _linux_desktop()


def is_startup_enabled(path_resolver: Callable[[], Path] | None = None) -> bool:
    path = path_resolver() if path_resolver else _startup_path()
    return path.exists()


def set_startup_enabled(
    enabled: bool,
    path_resolver: Callable[[], Path] | None = None,
    content_factory: Callable[[], str] | None = None,
) -> tuple[bool, str]:
    path = path_resolver() if path_resolver else _startup_path()
    try:
        if enabled:
            path.parent.mkdir(parents=True, exist_ok=True)
            content = content_factory() if content_factory else _startup_content()
            path.write_text(content, encoding="utf-8")
            return True, f"Başlangıç kaydı oluşturuldu: {path}"
        if path.exists():
            path.unlink()
            return True, f"Başlangıç kaydı kaldırıldı: {path}"
        return True, "Başlangıç kaydı zaten kapalı."
    except Exception as exc:
        return False, f"Başlangıç ayarı uygulanamadı: {exc}"
