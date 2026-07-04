"""Background measurement daemon for SilentGuard.

Light cycle (every 5s): CPU, RAM, battery, disk_free, network, disk_io, alert check
Heavy cycle (every 30s): full process scan (only when advanced view active)

Optimizations:
  - Process scan only when advanced mode or every 30s for single top name
  - Settings cached (no disk read per cycle)
  - Alert engine reuses internal state
  - Timeline recording is lightweight (counter-based)
"""
import time
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional

from PySide6.QtCore import QThread, Signal

from silentguard.collector import (
    collect_cpu,
    collect_memory,
    collect_battery,
    collect_disk_io,
    collect_network,
    collect_top_processes,
    collect_top_process_name,
    get_main_disk_free_percent,
)
from silentguard.database import Database
from silentguard.config import load_settings
from silentguard.alerts import AlertEngine, AlertEvent, NORMAL
from silentguard.timeline import TimelineRecorder
from silentguard.analytics.baseline import Baseline
from silentguard.analytics.peaks import PeakTracker
from silentguard.notifications import NotificationManager

logger = logging.getLogger(__name__)

# Heavy cycle every N light cycles (30s / 5s = 6)
HEAVY_INTERVAL = 6


class MeasurementService(QThread):
    """Background thread that collects metrics every N seconds."""

    metric_ready = Signal(dict)
    alert_ready = Signal(str, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._settings = load_settings()
        self._db = Database()
        self._alert_engine = AlertEngine(self._settings)
        self._timeline = TimelineRecorder(self._db)
        self._baseline = Baseline(self._db)
        self._peak_tracker = PeakTracker(self._db, self._settings)
        self._notif = NotificationManager()
        self._running = False
        self._buffer: List[Dict[str, Any]] = []
        self._batch_size = 12
        self._tick = 0
        self._advanced_mode = False
        # Cache last top process name to avoid full scan every cycle
        self._cached_top_name: Optional[str] = None
        self._cached_top_cpu = 0.0
        self._cached_top_ram = 0.0
        self._cached_full_procs: List[Dict[str, Any]] = []

    def set_advanced_mode(self, enabled: bool) -> None:
        """Toggle whether full process scans run every cycle."""
        self._advanced_mode = enabled

    def run(self):
        self._running = True
        interval = self._settings.get("measurement_interval_sec", 5)

        while self._running:
            try:
                self._tick += 1
                record = self._collect()
                self._buffer.append(record)
                self.metric_ready.emit(record)
                self._process_alerts(record)
                self._peak_tracker.evaluate(record)
                self._timeline.record_process_change(record.get("top_process_name"))
                self._timeline.record_periodic_summary(record)

                if len(self._buffer) >= self._batch_size:
                    self._flush_buffer()
            except Exception:
                logger.exception("Error during measurement cycle")

            for _ in range(interval * 10):
                if not self._running:
                    break
                time.sleep(0.1)

    def stop(self):
        self._running = False
        self._peak_tracker.flush_unresolved()
        self._flush_buffer()
        self.wait(2000)

    def _collect(self) -> Dict[str, Any]:
        """Collect metrics. Heavy operations (process scan) only on advanced or tick."""
        ts = int(datetime.now().timestamp())
        cpu = collect_cpu()
        mem = collect_memory()
        battery = collect_battery()
        disk_io = collect_disk_io()
        net = collect_network()
        disk_free = get_main_disk_free_percent()

        # Process collection strategy:
        #   - Advanced mode: full scan every cycle (user is looking at the table)
        #   - Simple mode: lightweight name-only every HEAVY_INTERVAL, cached otherwise
        if self._advanced_mode:
            top_procs = collect_top_processes(limit=5)
            self._cached_full_procs = top_procs
            top_name = top_procs[0]["name"] if top_procs else None
            top_cpu = top_procs[0]["cpu_percent"] if top_procs else 0.0
            top_ram = top_procs[0]["ram_percent"] if top_procs else 0.0
            self._cached_top_name = top_name
            self._cached_top_cpu = top_cpu
            self._cached_top_ram = top_ram
        elif self._tick % HEAVY_INTERVAL == 0:
            # Light periodic refresh of top process name
            name, tcpu, tram = collect_top_process_name()
            self._cached_top_name = name
            self._cached_top_cpu = tcpu
            self._cached_top_ram = tram
            top_name = name
            top_cpu = tcpu
            top_ram = tram
            top_procs = []
        else:
            # Use cached values, no process scan at all
            top_name = self._cached_top_name
            top_cpu = self._cached_top_cpu
            top_ram = self._cached_top_ram
            top_procs = self._cached_full_procs if self._advanced_mode else []

        record = {
            "timestamp": ts,
            "cpu_percent": cpu["percent"],
            "ram_percent": mem["percent"],
            "battery_percent": battery["percent"],
            "battery_power_plugged": battery["power_plugged"],
            "disk_read_speed": disk_io["read_speed"],
            "disk_write_speed": disk_io["write_speed"],
            "net_sent_speed": net["sent_speed"],
            "net_recv_speed": net["recv_speed"],
            "disk_free_percent": disk_free,
            "top_process_name": top_name,
            "top_process_cpu": top_cpu,
            "top_process_ram": top_ram,
        }
        # Only attach full process list when advanced (avoids large dict in signal)
        if self._advanced_mode and top_procs:
            record["top_processes"] = top_procs
        return record

    def _flush_buffer(self) -> None:
        if not self._buffer:
            return
        try:
            self._db.insert_metrics_batch(self._buffer)
        except Exception:
            logger.exception("Failed to flush buffer to database")
        finally:
            self._buffer.clear()

    def _process_alerts(self, record: Dict[str, Any]) -> None:
        """Evaluate alert engine and handle state transitions."""
        events = self._alert_engine.evaluate(record)
        for event in events:
            self._db.add_alert(
                alert_type="state_change",
                message=event.message,
                severity=event.severity,
                metric=event.metric,
                old_state=event.old_state,
                new_state=event.new_state,
            )
            self._timeline.record_alert(event)
            self.alert_ready.emit(event.message, event.severity)
            if event.new_state == NORMAL:
                self._notif.warning("SilentGuard", event.message)
            elif event.severity >= 2:
                self._notif.critical("SilentGuard", event.message)
            else:
                self._notif.warning("SilentGuard", event.message)

    def get_alert_engine(self) -> AlertEngine:
        return self._alert_engine

    def get_baseline(self) -> Baseline:
        return self._baseline

    def get_database(self) -> Database:
        return self._db

    def recompute_baseline(self) -> None:
        self._baseline.compute_from_history()

    def force_alert(self, metric: str, state: str, value: float = 0.0) -> None:
        ctx = {
            "top_process_name": "FakeHeavyApp",
            "top_process_cpu": 90.0,
            "battery_power_plugged": False,
        }
        event = self._alert_engine.force_state(metric, state, value, ctx)
        if event is None:
            return
        self._db.add_alert(
            alert_type="forced",
            message=event.message,
            severity=event.severity,
            metric=event.metric,
            old_state=event.old_state,
            new_state=event.new_state,
        )
        self._timeline.record_alert(event)
        self.alert_ready.emit(event.message, event.severity)
        if event.new_state == NORMAL:
            self._notif.warning("SilentGuard", event.message)
        elif event.severity >= 2:
            self._notif.critical("SilentGuard", event.message)
        else:
            self._notif.warning("SilentGuard", event.message)
