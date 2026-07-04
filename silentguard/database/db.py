"""SQLite database manager for SilentGuard."""
import sqlite3
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

from silentguard.config import DB_PATH

logger = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp INTEGER NOT NULL,
    cpu_percent REAL,
    ram_percent REAL,
    battery_percent REAL,
    disk_read_speed REAL,
    disk_write_speed REAL,
    net_sent_speed REAL,
    net_recv_speed REAL,
    disk_free_percent REAL,
    top_process_name TEXT,
    top_process_cpu REAL,
    top_process_ram REAL
);

CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp INTEGER NOT NULL,
    alert_type TEXT NOT NULL,
    metric TEXT,
    old_state TEXT,
    new_state TEXT,
    message TEXT NOT NULL,
    severity INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp INTEGER NOT NULL,
    event_type TEXT NOT NULL,
    title TEXT NOT NULL,
    detail TEXT,
    severity INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS baseline (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    updated_at INTEGER NOT NULL,
    cpu_avg REAL,
    cpu_std REAL,
    ram_avg REAL,
    ram_std REAL,
    disk_avg REAL,
    disk_std REAL,
    net_avg REAL,
    net_std REAL,
    sample_count INTEGER
);

CREATE TABLE IF NOT EXISTS peaks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp INTEGER NOT NULL,
    metric TEXT NOT NULL,
    peak_value REAL NOT NULL,
    process_name TEXT,
    duration_sec INTEGER,
    severity INTEGER NOT NULL DEFAULT 1,
    threshold REAL,
    resolved_at INTEGER
);

CREATE TABLE IF NOT EXISTS daily_summaries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL UNIQUE,
    max_cpu REAL,
    max_ram REAL,
    max_disk_used REAL,
    avg_cpu REAL,
    avg_ram REAL,
    avg_disk_used REAL,
    top_apps TEXT,
    critical_count INTEGER DEFAULT 0,
    warning_count INTEGER DEFAULT 0,
    total_alert_duration_sec INTEGER DEFAULT 0,
    battery_start REAL,
    battery_end REAL,
    sample_count INTEGER DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_metrics_timestamp ON metrics(timestamp);
CREATE INDEX IF NOT EXISTS idx_alerts_timestamp ON alerts(timestamp);
CREATE INDEX IF NOT EXISTS idx_events_timestamp ON events(timestamp);
CREATE INDEX IF NOT EXISTS idx_peaks_timestamp ON peaks(timestamp);
CREATE INDEX IF NOT EXISTS idx_peaks_metric ON peaks(metric);
CREATE INDEX IF NOT EXISTS idx_daily_summaries_date ON daily_summaries(date);
"""

# Columns that may need migration from older schemas
_MIGRATION_COLUMNS = {
    "metrics": [
        ("disk_read_speed", "REAL"),
        ("disk_write_speed", "REAL"),
        ("net_sent_speed", "REAL"),
        ("net_recv_speed", "REAL"),
        ("disk_free_percent", "REAL"),
    ],
}


class Database:
    """SQLite database wrapper with batch writes, events, and baseline."""

    def __init__(self, db_path: Optional[Path] = None):
        self._db_path = db_path or DB_PATH
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self._db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(SCHEMA)
            self._migrate(conn)
            conn.commit()

    def _migrate(self, conn: sqlite3.Connection) -> None:
        """Add columns missing from older schema versions."""
        for table, cols in _MIGRATION_COLUMNS.items():
            existing = {
                row[1]
                for row in conn.execute(f"PRAGMA table_info({table})").fetchall()
            }
            for col_name, col_type in cols:
                if col_name not in existing:
                    try:
                        conn.execute(
                            f"ALTER TABLE {table} ADD COLUMN {col_name} {col_type}"
                        )
                    except sqlite3.OperationalError:
                        pass

    # ---- Metrics ----

    def insert_metric(self, data: Dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """INSERT INTO metrics
                (timestamp, cpu_percent, ram_percent, battery_percent,
                 disk_read_speed, disk_write_speed, net_sent_speed, net_recv_speed,
                 disk_free_percent, top_process_name, top_process_cpu, top_process_ram)
                VALUES (:timestamp, :cpu_percent, :ram_percent,
                        :battery_percent, :disk_read_speed, :disk_write_speed,
                        :net_sent_speed, :net_recv_speed, :disk_free_percent,
                        :top_process_name, :top_process_cpu, :top_process_ram)""",
                data,
            )
            conn.commit()

    def insert_metrics_batch(self, records: List[Dict[str, Any]]) -> None:
        if not records:
            return
        with self._connect() as conn:
            conn.executemany(
                """INSERT INTO metrics
                (timestamp, cpu_percent, ram_percent, battery_percent,
                 disk_read_speed, disk_write_speed, net_sent_speed, net_recv_speed,
                 disk_free_percent, top_process_name, top_process_cpu, top_process_ram)
                VALUES (:timestamp, :cpu_percent, :ram_percent,
                        :battery_percent, :disk_read_speed, :disk_write_speed,
                        :net_sent_speed, :net_recv_speed, :disk_free_percent,
                        :top_process_name, :top_process_cpu, :top_process_ram)""",
                records,
            )
            conn.commit()

    def get_latest(self, limit: int = 1) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM metrics ORDER BY timestamp DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_range(self, start: datetime, end: datetime) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """SELECT * FROM metrics
                WHERE timestamp >= ? AND timestamp <= ?
                ORDER BY timestamp""",
                (int(start.timestamp()), int(end.timestamp())),
            ).fetchall()
        return [dict(row) for row in rows]

    # ---- Alerts ----

    def add_alert(
        self,
        alert_type: str,
        message: str,
        severity: int = 1,
        metric: str = "",
        old_state: str = "",
        new_state: str = "",
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """INSERT INTO alerts
                (timestamp, alert_type, metric, old_state, new_state, message, severity)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    int(datetime.now().timestamp()),
                    alert_type,
                    metric,
                    old_state,
                    new_state,
                    message,
                    severity,
                ),
            )
            conn.commit()

    def get_alerts(self, limit: int = 50) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM alerts ORDER BY timestamp DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(row) for row in rows]

    # ---- Events (Timeline) ----

    def add_event(
        self,
        event_type: str,
        title: str,
        detail: str = "",
        severity: int = 0,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """INSERT INTO events
                (timestamp, event_type, title, detail, severity)
                VALUES (?, ?, ?, ?, ?)""",
                (
                    int(datetime.now().timestamp()),
                    event_type,
                    title,
                    detail,
                    severity,
                ),
            )
            conn.commit()

    def get_events(self, limit: int = 100) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM events ORDER BY timestamp DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(row) for row in rows]

    # ---- Baseline ----

    def save_baseline(self, stats: Dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """INSERT INTO baseline
                (updated_at, cpu_avg, cpu_std, ram_avg, ram_std,
                 disk_avg, disk_std, net_avg, net_std, sample_count)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    int(datetime.now().timestamp()),
                    stats.get("cpu_avg", 0),
                    stats.get("cpu_std", 0),
                    stats.get("ram_avg", 0),
                    stats.get("ram_std", 0),
                    stats.get("disk_avg", 0),
                    stats.get("disk_std", 0),
                    stats.get("net_avg", 0),
                    stats.get("net_std", 0),
                    stats.get("sample_count", 0),
                ),
            )
            conn.commit()

    def get_latest_baseline(self) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM baseline ORDER BY updated_at DESC LIMIT 1"
            ).fetchone()
        return dict(row) if row else None

    # ---- Maintenance ----

    def aggregate_and_cleanup(self) -> Tuple[int, int, int]:
        """Delete old raw metrics, but only after computing daily summaries.

        Raw metrics older than retention_raw_days are deleted.
        Before deletion, any missing daily_summaries are computed.
        Peaks and daily_summaries are NEVER deleted.
        """
        from silentguard.config import load_settings
        from silentguard.analytics.peaks import DailySummaryComputer

        settings = load_settings()
        retention_days = settings.get("retention_raw_days", 30)

        now = datetime.now()
        raw_cutoff = now - timedelta(days=retention_days)

        summary_computer = DailySummaryComputer(self)

        cleanup_start = raw_cutoff - timedelta(days=retention_days)
        try:
            summary_computer.compute_range(cleanup_start, raw_cutoff - timedelta(days=1))
        except Exception:
            logger.exception("Failed to compute daily summaries before cleanup")

        rows_raw = 0
        with self._connect() as conn:
            try:
                conn.execute(
                    "DELETE FROM metrics WHERE timestamp < ?",
                    (int(raw_cutoff.timestamp()),),
                )
                rows_raw = conn.total_changes
                logger.info("Cleaned up %d raw metrics older than %d days",
                            rows_raw, retention_days)
            except Exception as e:
                logger.error("Error cleaning raw data: %s", e)

        return rows_raw, 0, 0

    def count_alerts_since(self, since: datetime) -> int:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT COUNT(*) as c FROM alerts WHERE timestamp >= ?",
                (int(since.timestamp()),),
            ).fetchone()
        return row["c"] if row else 0

    # ---- Peaks ----

    def add_peak(
        self,
        timestamp: int,
        metric: str,
        peak_value: float,
        process_name: str = "",
        duration_sec: int = 0,
        severity: int = 1,
        threshold: float = 0.0,
        resolved_at: int = 0,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """INSERT INTO peaks
                (timestamp, metric, peak_value, process_name,
                 duration_sec, severity, threshold, resolved_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (timestamp, metric, peak_value, process_name,
                 duration_sec, severity, threshold, resolved_at),
            )
            conn.commit()

    def get_peaks(
        self,
        metric: str = None,
        start: datetime = None,
        end: datetime = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        query = "SELECT * FROM peaks WHERE 1=1"
        params: list = []
        if metric:
            query += " AND metric = ?"
            params.append(metric)
        if start:
            query += " AND timestamp >= ?"
            params.append(int(start.timestamp()))
        if end:
            query += " AND timestamp <= ?"
            params.append(int(end.timestamp()))
        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    # ---- Daily Summaries ----

    def save_daily_summary(self, data: Dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO daily_summaries
                (date, max_cpu, max_ram, max_disk_used,
                 avg_cpu, avg_ram, avg_disk_used,
                 top_apps, critical_count, warning_count,
                 total_alert_duration_sec, battery_start, battery_end,
                 sample_count)
                VALUES (:date, :max_cpu, :max_ram, :max_disk_used,
                        :avg_cpu, :avg_ram, :avg_disk_used,
                        :top_apps, :critical_count, :warning_count,
                        :total_alert_duration_sec, :battery_start, :battery_end,
                        :sample_count)""",
                data,
            )
            conn.commit()

    def get_daily_summary(self, date: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM daily_summaries WHERE date = ?",
                (date,),
            ).fetchone()
        return dict(row) if row else None

    def has_daily_summary(self, date: str) -> bool:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM daily_summaries WHERE date = ?",
                (date,),
            ).fetchone()
        return row is not None
