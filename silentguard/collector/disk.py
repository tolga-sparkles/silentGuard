"""Disk metric collector using psutil."""
import time
import psutil
from typing import Dict, Any, List, Optional, Tuple


_prev_io: Optional[Tuple[float, int, int]] = None  # (timestamp, read_bytes, write_bytes)


def collect_disk_usage() -> List[Dict[str, Any]]:
    """Return disk usage for all mounted partitions."""
    usages = []
    for part in psutil.disk_partitions():
        try:
            usage = psutil.disk_usage(part.mountpoint)
            usages.append({
                "device": part.device,
                "mountpoint": part.mountpoint,
                "fstype": part.fstype,
                "total": usage.total,
                "used": usage.used,
                "free": usage.free,
                "percent": usage.percent,
            })
        except PermissionError:
            continue
    return usages


def get_main_disk_free_percent() -> Optional[float]:
    """Return free percent of the root/home partition."""
    usages = collect_disk_usage()
    if not usages:
        return None
    # Prefer the first partition that has a reasonable total size
    for u in usages:
        if u["total"] > 1_000_000_000:  # > 1GB
            return 100.0 - u["percent"]
    return 100.0 - usages[0]["percent"]


def collect_disk_io() -> Dict[str, Any]:
    """Return disk I/O counters with delta speed (bytes/sec)."""
    global _prev_io
    io = psutil.disk_io_counters(perdisk=False)
    read_bytes = io.read_bytes if io else 0
    write_bytes = io.write_bytes if io else 0
    now = time.time()

    result = {
        "read_bytes": read_bytes,
        "write_bytes": write_bytes,
        "read_count": io.read_count if io else 0,
        "write_count": io.write_count if io else 0,
        "read_speed": 0.0,
        "write_speed": 0.0,
    }

    if _prev_io is not None:
        prev_ts, prev_read, prev_write = _prev_io
        dt = now - prev_ts
        if dt > 0:
            result["read_speed"] = max(0, (read_bytes - prev_read) / dt)
            result["write_speed"] = max(0, (write_bytes - prev_write) / dt)

    _prev_io = (now, read_bytes, write_bytes)
    return result
