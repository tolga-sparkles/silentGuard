"""Timeline event recorder for SilentGuard.

Records significant system events in chronological order so users
and IT teams can review what happened and when.

Examples:
  14:28  CPU %18
  14:30  Chrome başlatıldı
  14:31  Bellek kullanımı %91
  14:33  Bellek kullanımı dikkat gerektiriyor
  14:35  Bellek kullanımı dengelendi
"""
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional

from silentguard.database import Database
from silentguard.alerts import AlertEvent, NORMAL, WARNING, CRITICAL

logger = logging.getLogger(__name__)

EVENT_METRIC = "metric_summary"
EVENT_ALERT = "alert"
EVENT_PROCESS = "process_change"
EVENT_SYSTEM = "system"


class TimelineRecorder:
    """Records events to the database events table."""

    def __init__(self, db: Optional[Database] = None):
        self._db = db or Database()
        self._last_top_process: Optional[str] = None
        self._summary_counter = 0

    def record_alert(self, event: AlertEvent) -> None:
        """Record an alert state transition as a timeline event."""
        severity = SEVERITY_MAP.get(event.new_state, 0)
        title = f"[{event.metric.upper()}] {event.message}"
        detail = f"{event.old_state} → {event.new_state}"
        self._db.add_event(
            event_type=EVENT_ALERT,
            title=title,
            detail=detail,
            severity=severity,
        )

    def record_process_change(self, new_process: Optional[str]) -> None:
        """Record when the top process changes."""
        if new_process is None:
            return
        if new_process != self._last_top_process:
            if self._last_top_process is not None:
                self._db.add_event(
                    event_type=EVENT_PROCESS,
                    title=f"{new_process} en fazla kaynak kullanan uygulama oldu",
                    detail=f"Önceki uygulama: {self._last_top_process}",
                    severity=0,
                )
            self._last_top_process = new_process

    def record_periodic_summary(self, record: Dict[str, Any]) -> None:
        """Every ~5 minutes, record a metric snapshot."""
        self._summary_counter += 1
        if self._summary_counter < 60:  # ~5 min at 5s intervals
            return
        self._summary_counter = 0
        cpu = record.get("cpu_percent", 0)
        ram = record.get("ram_percent", 0)
        self._db.add_event(
            event_type=EVENT_METRIC,
            title=f"CPU %{cpu:.0f}, RAM %{ram:.0f}",
            detail="Periyodik özet",
            severity=0,
        )

    def get_events(self, limit: int = 100) -> List[Dict[str, Any]]:
        return self._db.get_events(limit)


SEVERITY_MAP = {NORMAL: 0, WARNING: 1, CRITICAL: 2}
