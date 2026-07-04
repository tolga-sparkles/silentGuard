"""Battery metric collector using psutil."""
import psutil
from typing import Dict, Any


def collect_battery() -> Dict[str, Any]:
    """Return battery status. Non-laptop systems may return None."""
    battery = psutil.sensors_battery()
    return {
        "percent": battery.percent if battery else None,
        "secsleft": battery.secsleft if battery else None,
        "power_plugged": battery.power_plugged if battery else None,
    }
