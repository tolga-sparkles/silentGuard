"""CPU metric collector using psutil."""
import psutil
from typing import Dict, Any


def collect_cpu() -> Dict[str, Any]:
    """Return current CPU metrics as a dict."""
    return {
        "percent": psutil.cpu_percent(interval=None),
        "count_physical": psutil.cpu_count(logical=False),
        "count_logical": psutil.cpu_count(logical=True),
        "freq_current": psutil.cpu_freq().current if psutil.cpu_freq() else 0.0,
    }
