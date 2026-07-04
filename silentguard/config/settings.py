"""
SilentGuard Configuration
--------------------------
User-configurable thresholds and behavior.
All values can be overridden via settings.json at runtime.
Settings are cached in memory; call reload_settings() after save.
"""

import json
import os
import sys
from pathlib import Path

# Base paths
BASE_DIR = Path(__file__).resolve().parent.parent


def _default_data_dir() -> Path:
    if sys.platform.startswith("win"):
        base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
        if base:
            return Path(base) / "SilentGuard"
        return Path.home() / "AppData" / "Local" / "SilentGuard"
    return BASE_DIR / "data"


DATA_DIR = _default_data_dir()
DATA_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DATA_DIR / "silentguard.db"
CONFIG_PATH = DATA_DIR / "settings.json"

# Defaults
DEFAULTS = {
    # Measurement
    "measurement_interval_sec": 5,
    "db_batch_interval_sec": 60,
    # Retention
    "retention_raw_days": 30,
    "retention_1min_days": 90,
    "retention_hourly_months": 12,
    # CPU alerts (duration-based)
    "cpu_warning_threshold": 70.0,
    "cpu_warning_duration_sec": 180,
    "cpu_critical_threshold": 90.0,
    "cpu_critical_duration_sec": 300,
    # RAM alerts (duration-based)
    "ram_warning_threshold": 75.0,
    "ram_warning_duration_sec": 300,
    "ram_critical_threshold": 90.0,
    "ram_critical_duration_sec": 600,
    # Disk alert (immediate)
    "disk_critical_free_percent": 10.0,
    "disk_warning_free_percent": 20.0,
    # Battery alert
    "battery_warning_percent": 30.0,
    "battery_critical_percent": 20.0,
    # Notifications
    "notification_level": "warning",  # info, warning, critical, off
    "reminder_interval_sec": 1800,  # 30 min reminder while in alert
    # Baseline
    "baseline_learning_days": 7,
    "baseline_deviation_warn_percent": 40.0,
    "baseline_deviation_critical_percent": 80.0,
    # Health score
    "health_score_alert_penalty": 8,
    "health_score_baseline_penalty": 5,
    # Appearance
    "theme": "light",
    "run_at_startup": False,
    "language": "tr",
}

# In-memory cache — avoids reading JSON from disk on every call
_settings_cache: dict = {}
_settings_mtime: float = 0.0


def _read_disk() -> dict:
    """Read settings from disk with mtime-based cache invalidation."""
    global _settings_cache, _settings_mtime
    if not CONFIG_PATH.exists():
        return dict(DEFAULTS)
    try:
        mtime = CONFIG_PATH.stat().st_mtime
        if mtime != _settings_mtime or not _settings_cache:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            merged = dict(DEFAULTS)
            merged.update(loaded)
            _settings_cache = merged
            _settings_mtime = mtime
        return dict(_settings_cache)
    except Exception:
        return dict(DEFAULTS)


def load_settings() -> dict:
    """Return cached settings (disk read only if file changed)."""
    if not _settings_cache:
        return _read_disk()
    return dict(_settings_cache)


def reload_settings() -> dict:
    """Force a fresh read from disk (call after save_settings)."""
    global _settings_cache, _settings_mtime
    _settings_cache = {}
    _settings_mtime = 0.0
    return _read_disk()


def save_settings(settings: dict) -> None:
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(settings, f, ensure_ascii=False, indent=2)
    reload_settings()
