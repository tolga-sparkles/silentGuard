"""In-memory ring buffer cache for chart data.

Avoids hitting SQLite on every chart repaint. The background service
pushes new data points here, and charts read from this cache.
"""
import time
from collections import deque
from typing import Deque, Dict, Any, List, Optional


class ChartCache:
    """Thread-safe-ish ring buffer for recent metric data points."""

    def __init__(self, max_points: int = 720):
        # 720 points * 5s = 1 hour of data
        self._max = max_points
        self._timestamps: Deque[float] = deque(maxlen=max_points)
        self._cpu: Deque[float] = deque(maxlen=max_points)
        self._ram: Deque[float] = deque(maxlen=max_points)
        self._battery: Deque[float] = deque(maxlen=max_points)
        self._net_speed: Deque[float] = deque(maxlen=max_points)
        self._disk_speed: Deque[float] = deque(maxlen=max_points)

    def push(self, record: Dict[str, Any]) -> None:
        ts = record.get("timestamp", time.time())
        self._timestamps.append(ts)
        self._cpu.append(record.get("cpu_percent", 0.0))
        self._ram.append(record.get("ram_percent", 0.0))
        bat = record.get("battery_percent")
        self._battery.append(bat if bat is not None else 0.0)
        self._net_speed.append(
            record.get("net_sent_speed", 0) + record.get("net_recv_speed", 0)
        )
        self._disk_speed.append(
            record.get("disk_read_speed", 0) + record.get("disk_write_speed", 0)
        )

    def get_series(self, metric: str, max_points: int = 0) -> List[float]:
        """Return cached values for a metric."""
        if metric == "cpu":
            data = list(self._cpu)
        elif metric == "ram":
            data = list(self._ram)
        elif metric == "battery":
            data = list(self._battery)
        elif metric == "net":
            data = list(self._net_speed)
        elif metric == "disk":
            data = list(self._disk_speed)
        else:
            data = []
        if max_points and len(data) > max_points:
            data = data[-max_points:]
        return data

    def get_time_span(self) -> Optional[tuple[float, float]]:
        if not self._timestamps:
            return None
        return float(self._timestamps[0]), float(self._timestamps[-1])

    def is_empty(self) -> bool:
        return len(self._timestamps) == 0

    def size(self) -> int:
        return len(self._timestamps)
