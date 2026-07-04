"""Memory (RAM) metric collector using psutil."""
import psutil
from typing import Dict, Any


def collect_memory() -> Dict[str, Any]:
    """Return current RAM metrics."""
    v = psutil.virtual_memory()
    return {
        "total": v.total,
        "available": v.available,
        "percent": v.percent,
        "used": v.used,
        "free": v.free,
    }
