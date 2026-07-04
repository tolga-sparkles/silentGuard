"""Process information collector using psutil.

Two modes:
  - collect_top_process_name(): lightweight, returns single name (for alerts)
  - collect_top_processes(): full scan, returns top N (for advanced view only)
"""
from typing import List, Dict, Any, Optional, Tuple

import psutil


def collect_top_process_name() -> Tuple[Optional[str], float, float]:
    """Lightweight: return (name, cpu_percent, ram_percent) of top CPU process.

    Cheaper than full scan — still iterates but skips dict creation
    and full sort. Used in the light measurement cycle.
    """
    best_name: Optional[str] = None
    best_cpu = -1.0
    best_ram = 0.0
    for proc in psutil.process_iter(attrs=["name", "cpu_percent", "memory_percent"]):
        try:
            info = proc.info
            cpu = info.get("cpu_percent") or 0.0
            if cpu > best_cpu:
                best_cpu = cpu
                best_name = info.get("name")
                best_ram = info.get("memory_percent") or 0.0
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return best_name, max(0.0, best_cpu), best_ram


def collect_top_processes(limit: int = 5) -> List[Dict[str, Any]]:
    """Full scan: return top N processes by CPU usage.

    Only call this when the advanced/detail view is active.
    """
    processes = []
    for proc in psutil.process_iter(attrs=["pid", "name", "cpu_percent", "memory_percent"]):
        try:
            info = proc.info
            processes.append({
                "pid": info.get("pid", 0),
                "name": info.get("name", "?"),
                "cpu_percent": info.get("cpu_percent") or 0.0,
                "ram_percent": info.get("memory_percent") or 0.0,
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    processes.sort(key=lambda x: x["cpu_percent"], reverse=True)
    return processes[:limit]
