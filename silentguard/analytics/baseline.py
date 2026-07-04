"""Personal baseline system for SilentGuard.

Learns the user's "normal" resource usage over a configurable period
(default 7 days) and provides deviation-based comparison for the
commentary engine.
"""
import math
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional

from silentguard.database import Database
from silentguard.config import load_settings

logger = logging.getLogger(__name__)


class Baseline:
    """Computes and stores personalized baseline statistics."""

    def __init__(self, db: Optional[Database] = None):
        self._db = db or Database()
        self._settings = load_settings()
        self._learning_days = self._settings.get("baseline_learning_days", 7)
        self._cache: Optional[Dict[str, Any]] = None

    def compute_from_history(self) -> Optional[Dict[str, Any]]:
        """Compute baseline stats from the last N days of metrics."""
        end = datetime.now()
        start = end - timedelta(days=self._learning_days)
        rows = self._db.get_range(start, end)
        if len(rows) < 10:
            logger.info("Baseline: only %d samples, need more", len(rows))
            return None

        def stats(values):
            if not values:
                return 0.0, 0.0
            n = len(values)
            avg = sum(values) / n
            var = sum((v - avg) ** 2 for v in values) / n
            return avg, math.sqrt(var)

        cpu_vals = [r["cpu_percent"] for r in rows if r["cpu_percent"] is not None]
        ram_vals = [r["ram_percent"] for r in rows if r["ram_percent"] is not None]
        disk_vals = [
            r["disk_free_percent"] for r in rows if r.get("disk_free_percent") is not None
        ]
        net_vals = [
            (r.get("net_sent_speed", 0) + r.get("net_recv_speed", 0))
            for r in rows
            if r.get("net_sent_speed") is not None
        ]

        cpu_avg, cpu_std = stats(cpu_vals)
        ram_avg, ram_std = stats(ram_vals)
        disk_avg, disk_std = stats(disk_vals)
        net_avg, net_std = stats(net_vals)

        result = {
            "cpu_avg": cpu_avg,
            "cpu_std": cpu_std,
            "ram_avg": ram_avg,
            "ram_std": ram_std,
            "disk_avg": disk_avg,
            "disk_std": disk_std,
            "net_avg": net_avg,
            "net_std": net_std,
            "sample_count": len(rows),
        }
        self._db.save_baseline(result)
        self._cache = result
        return result

    def get_current(self) -> Optional[Dict[str, Any]]:
        """Return the latest baseline, recomputing if stale."""
        if self._cache is not None:
            return self._cache
        baseline = self._db.get_latest_baseline()
        if baseline is None:
            return self.compute_from_history()
        self._cache = {
            "cpu_avg": baseline["cpu_avg"],
            "cpu_std": baseline["cpu_std"],
            "ram_avg": baseline["ram_avg"],
            "ram_std": baseline["ram_std"],
            "disk_avg": baseline["disk_avg"],
            "disk_std": baseline["disk_std"],
            "net_avg": baseline["net_avg"],
            "net_std": baseline["net_std"],
            "sample_count": baseline["sample_count"],
        }
        return self._cache

    def is_learning(self) -> bool:
        """True if not enough data yet to form a baseline."""
        baseline = self.get_current()
        if baseline is None:
            return True
        return baseline.get("sample_count", 0) < 100

    def deviation_percent(self, metric: str, value: float) -> float:
        """How far (in %) a value is from the baseline average.

        Returns 0 if no baseline or avg is 0.
        Positive = above baseline, negative = below.
        """
        baseline = self.get_current()
        if baseline is None:
            return 0.0
        avg = baseline.get(f"{metric}_avg", 0.0)
        if avg == 0:
            return 0.0
        return ((value - avg) / avg) * 100.0

    def classify_deviation(self, metric: str, value: float) -> str:
        """Classify how far a value deviates: 'normal' | 'elevated' | 'high'."""
        dev = self.deviation_percent(metric, value)
        warn_pct = self._settings.get("baseline_deviation_warn_percent", 40.0)
        crit_pct = self._settings.get("baseline_deviation_critical_percent", 80.0)
        if abs(dev) >= crit_pct:
            return "high"
        if abs(dev) >= warn_pct:
            return "elevated"
        return "normal"
