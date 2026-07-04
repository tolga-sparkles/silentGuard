"""Peak tracking and daily summary computation for SilentGuard.

PeakTracker:
  - Watches each metric in real-time
  - When a metric crosses its warning threshold, starts tracking
  - Tracks the maximum value and which process caused it
  - When the metric returns to normal, records the peak to DB
  - Peaks are never deleted — they're the historical record

DailySummaryComputer:
  - Computes aggregates for a given day from raw metrics
  - Stores result in daily_summaries table
  - Used by aggregate_and_cleanup() before deleting old raw data
  - Used by commentary engine for natural-language summaries
"""
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List

from silentguard.database import Database
from silentguard.config import load_settings
from silentguard.alerts import NORMAL, WARNING, CRITICAL

logger = logging.getLogger(__name__)


class PeakTracker:
    """Tracks metric peaks in real-time and records them to the database.

    A "peak" is a period where a metric exceeded its warning threshold.
    The tracker records:
      - When the peak started
      - The maximum value reached
      - Which process was responsible (if available)
      - How long the peak lasted
      - The severity (warning/critical)
      - When it resolved
    """

    def __init__(self, db: Optional[Database] = None,
                 settings: Optional[Dict[str, Any]] = None):
        self._db = db or Database()
        self._settings = settings or load_settings()
        self._active: Dict[str, Dict[str, Any]] = {}

    def evaluate(self, record: Dict[str, Any]) -> None:
        """Check a metric record for peak start/continue/resolve."""
        ts = record.get("timestamp", int(datetime.now().timestamp()))

        metrics_map = {
            "cpu": ("cpu_percent", "gt"),
            "ram": ("ram_percent", "gt"),
            "disk": ("disk_free_percent", "lt"),
            "battery": ("battery_percent", "lt"),
        }

        for metric, (field, compare) in metrics_map.items():
            value = record.get(field)
            if value is None:
                continue

            warn = self._warn_threshold(metric)
            crit = self._crit_threshold(metric)
            is_elevated = self._is_elevated(value, warn, crit, compare)
            severity = self._severity(value, warn, crit, compare)

            if is_elevated:
                self._update_active(metric, ts, value, severity, warn, record)
            else:
                self._resolve_if_active(metric, ts)

    def _warn_threshold(self, metric: str) -> float:
        defaults = {
            "cpu": 70.0, "ram": 75.0,
            "disk": 20.0, "battery": 30.0,
        }
        keys = {
            "cpu": "cpu_warning_threshold",
            "ram": "ram_warning_threshold",
            "disk": "disk_warning_free_percent",
            "battery": "battery_warning_percent",
        }
        return float(self._settings.get(keys.get(metric, ""), defaults.get(metric, 70.0)))

    def _crit_threshold(self, metric: str) -> float:
        defaults = {
            "cpu": 90.0, "ram": 90.0,
            "disk": 10.0, "battery": 20.0,
        }
        keys = {
            "cpu": "cpu_critical_threshold",
            "ram": "ram_critical_threshold",
            "disk": "disk_critical_free_percent",
            "battery": "battery_critical_percent",
        }
        return float(self._settings.get(keys.get(metric, ""), defaults.get(metric, 90.0)))

    def _is_elevated(self, value: float, warn: float, crit: float,
                     compare: str) -> bool:
        if compare == "gt":
            return value >= warn
        return value <= warn

    def _severity(self, value: float, warn: float, crit: float,
                  compare: str) -> int:
        if compare == "gt":
            if value >= crit:
                return 2
            if value >= warn:
                return 1
        else:
            if value <= crit:
                return 2
            if value <= warn:
                return 1
        return 0

    def _update_active(self, metric: str, ts: int, value: float,
                       severity: int, threshold: float,
                       record: Dict[str, Any]) -> None:
        if metric not in self._active:
            self._active[metric] = {
                "start_ts": ts,
                "peak_value": value,
                "peak_ts": ts,
                "max_severity": severity,
                "threshold": threshold,
                "process_name": record.get("top_process_name", ""),
            }
            logger.debug("Peak started: %s at %d value=%.1f", metric, ts, value)
        else:
            active = self._active[metric]
            compare = "gt" if metric in ("cpu", "ram") else "lt"
            is_new_peak = (
                compare == "gt" and value > active["peak_value"]
            ) or (
                compare == "lt" and value < active["peak_value"]
            )
            if is_new_peak:
                active["peak_value"] = value
                active["peak_ts"] = ts
            if severity > active["max_severity"]:
                active["max_severity"] = severity
            proc = record.get("top_process_name", "")
            if proc:
                active["process_name"] = proc

    def _resolve_if_active(self, metric: str, ts: int) -> None:
        if metric not in self._active:
            return

        active = self._active.pop(metric)
        duration = ts - active["start_ts"]

        self._db.add_peak(
            timestamp=active["peak_ts"],
            metric=metric,
            peak_value=active["peak_value"],
            process_name=active.get("process_name", ""),
            duration_sec=duration,
            severity=active["max_severity"],
            threshold=active["threshold"],
            resolved_at=ts,
        )
        logger.info(
            "Peak resolved: %s peak=%.1f duration=%ds severity=%d",
            metric, active["peak_value"], duration, active["max_severity"],
        )

    def flush_unresolved(self) -> None:
        """Record any still-active peaks (e.g., on app shutdown)."""
        ts = int(datetime.now().timestamp())
        for metric in list(self._active.keys()):
            self._resolve_if_active(metric, ts)


class DailySummaryComputer:
    """Computes and stores daily aggregate summaries from raw metrics.

    This allows historical reporting without scanning millions of raw rows.
    """

    def __init__(self, db: Optional[Database] = None):
        self._db = db or Database()

    def compute_and_store(self, day: Optional[datetime] = None) -> Optional[Dict[str, Any]]:
        """Compute daily summary for a given day and store it.

        Args:
            day: The day to summarize (default: today).
        Returns:
            The computed summary dict, or None if no data.
        """
        if day is None:
            day = datetime.now()

        date_str = day.strftime("%Y-%m-%d")
        start = day.replace(hour=0, minute=0, second=0, microsecond=0)
        end = start + timedelta(days=1)

        rows = self._db.get_range(start, end)
        if not rows:
            logger.debug("No data for %s, skipping summary", date_str)
            return None

        cpu_vals = [r["cpu_percent"] for r in rows if r.get("cpu_percent") is not None]
        ram_vals = [r["ram_percent"] for r in rows if r.get("ram_percent") is not None]
        disk_vals = [
            100 - r["disk_free_percent"]
            for r in rows
            if r.get("disk_free_percent") is not None
        ]
        bat_vals = [r["battery_percent"] for r in rows if r.get("battery_percent") is not None]

        avg_cpu = sum(cpu_vals) / len(cpu_vals) if cpu_vals else 0.0
        max_cpu = max(cpu_vals) if cpu_vals else 0.0
        avg_ram = sum(ram_vals) / len(ram_vals) if ram_vals else 0.0
        max_ram = max(ram_vals) if ram_vals else 0.0
        avg_disk = sum(disk_vals) / len(disk_vals) if disk_vals else 0.0
        max_disk = max(disk_vals) if disk_vals else 0.0

        proc_counts: Dict[str, int] = {}
        for r in rows:
            name = r.get("top_process_name")
            if name:
                proc_counts[name] = proc_counts.get(name, 0) + 1
        top_procs = sorted(proc_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        top_apps = json.dumps(
            [{"name": n, "count": c} for n, c in top_procs],
            ensure_ascii=False,
        )

        alerts = self._db.get_alerts(limit=500)
        day_alerts = [
            a for a in alerts
            if datetime.fromtimestamp(a["timestamp"]).strftime("%Y-%m-%d") == date_str
        ]
        critical_count = sum(1 for a in day_alerts if a.get("severity", 0) >= 2)
        warning_count = sum(1 for a in day_alerts if a.get("severity", 0) == 1)

        peaks = self._db.get_peaks(start=start, end=end, limit=500)
        total_alert_duration = sum(p.get("duration_sec", 0) for p in peaks)

        bat_start = bat_vals[0] if bat_vals else None
        bat_end = bat_vals[-1] if bat_vals else None

        summary = {
            "date": date_str,
            "max_cpu": max_cpu,
            "max_ram": max_ram,
            "max_disk_used": max_disk,
            "avg_cpu": avg_cpu,
            "avg_ram": avg_ram,
            "avg_disk_used": avg_disk,
            "top_apps": top_apps,
            "critical_count": critical_count,
            "warning_count": warning_count,
            "total_alert_duration_sec": total_alert_duration,
            "battery_start": bat_start,
            "battery_end": bat_end,
            "sample_count": len(rows),
        }

        self._db.save_daily_summary(summary)
        logger.info("Daily summary stored for %s (%d samples)", date_str, len(rows))
        return summary

    def compute_range(self, start: datetime, end: datetime) -> None:
        """Compute summaries for all days in a range that don't have one yet."""
        current = start
        while current <= end:
            date_str = current.strftime("%Y-%m-%d")
            if not self._db.has_daily_summary(date_str):
                self.compute_and_store(current)
            current += timedelta(days=1)
