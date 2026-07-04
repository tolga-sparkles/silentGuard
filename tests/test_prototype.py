"""End-to-end prototype test for SilentGuard core layers.

Tests:
  1. Collector functions return expected keys.
  2. Single metric insert + retrieve.
  3. Batch insert of 12 records.
  4. Range query.
  5. Alert insert + retrieve.
  6. Event insert + retrieve (timeline).
  7. Baseline compute + retrieve.
  8. Health score calculation.
  9. Alert engine state machine.
 10. DB cleanup.
"""
import time
from datetime import datetime, timedelta

from silentguard.collector import (
    collect_cpu,
    collect_memory,
    collect_battery,
    collect_disk_io,
    collect_network,
    collect_top_processes,
    get_main_disk_free_percent,
)
from silentguard.database import Database
from silentguard.alerts import AlertEngine, NORMAL, WARNING, CRITICAL
from silentguard.analytics import Baseline, HealthScore
from silentguard.timeline import TimelineRecorder


def _make_record(ts: int) -> dict:
    cpu = collect_cpu()
    mem = collect_memory()
    battery = collect_battery()
    disk_io = collect_disk_io()
    net = collect_network()
    top = collect_top_processes(limit=5)
    disk_free = get_main_disk_free_percent()
    return {
        "timestamp": ts,
        "cpu_percent": cpu["percent"],
        "ram_percent": mem["percent"],
        "battery_percent": battery["percent"],
        "disk_read_speed": disk_io["read_speed"],
        "disk_write_speed": disk_io["write_speed"],
        "net_sent_speed": net["sent_speed"],
        "net_recv_speed": net["recv_speed"],
        "disk_free_percent": disk_free,
        "top_process_name": top[0]["name"] if top else None,
        "top_process_cpu": top[0]["cpu_percent"] if top else 0.0,
        "top_process_ram": top[0]["ram_percent"] if top else 0.0,
    }


def test_collectors() -> None:
    print("== Collector test ==")
    assert "percent" in collect_cpu()
    assert "percent" in collect_memory()
    assert "percent" in collect_battery()
    assert "read_speed" in collect_disk_io()
    assert "sent_speed" in collect_network()
    assert get_main_disk_free_percent() is not None
    procs = collect_top_processes(limit=3)
    assert isinstance(procs, list)
    print("  PASS")


def test_single_insert(db: Database) -> None:
    print("== Single insert test ==")
    rec = _make_record(int(datetime.now().timestamp()))
    db.insert_metric(rec)
    latest = db.get_latest(limit=1)
    assert len(latest) == 1
    assert latest[0]["cpu_percent"] == rec["cpu_percent"]
    print("  PASS")


def test_batch_insert(db: Database, n: int = 12) -> None:
    print(f"== Batch insert test ({n} records) ==")
    now = int(datetime.now().timestamp())
    records = [_make_record(now - i * 5) for i in range(n)]
    db.insert_metrics_batch(records)
    latest = db.get_latest(limit=n)
    assert len(latest) == n
    print(f"  inserted {len(records)}, retrieved {len(latest)}")
    print("  PASS")


def test_range_query(db: Database) -> None:
    print("== Range query test ==")
    end = datetime.now()
    start = end - timedelta(hours=1)
    rows = db.get_range(start, end)
    assert len(rows) > 0
    print(f"  rows in last hour: {len(rows)}")
    print("  PASS")


def test_alerts(db: Database) -> None:
    print("== Alert test ==")
    db.add_alert("cpu_high", "CPU 5 dakikadır %90 üzerinde", severity=2,
                 metric="cpu", old_state="normal", new_state="critical")
    alerts = db.get_alerts(limit=10)
    assert len(alerts) > 0
    print(f"  alerts stored: {len(alerts)}")
    print("  PASS")


def test_events(db: Database) -> None:
    print("== Events (timeline) test ==")
    db.add_event("alert", "Test uyarısı", "detay", severity=1)
    events = db.get_events(limit=10)
    assert len(events) > 0
    print(f"  events stored: {len(events)}")
    print("  PASS")


def test_baseline(db: Database) -> None:
    print("== Baseline test ==")
    bl = Baseline(db)
    result = bl.compute_from_history()
    if result:
        print(f"  CPU avg={result['cpu_avg']:.1f}%, RAM avg={result['ram_avg']:.1f}%")
    else:
        print("  Not enough data (expected for fresh DB)")
    print("  PASS")


def test_health_score(db: Database) -> None:
    print("== Health score test ==")
    hs = HealthScore(db)
    result = hs.calculate(
        {"cpu_percent": 50, "ram_percent": 60},
        {"cpu": "normal", "ram": "normal", "disk": "normal", "battery": "normal"},
    )
    assert 0 <= result["score"] <= 100
    print(f"  Score: {result['score']}/100 — {result['label']}")
    print("  PASS")


def test_alert_engine() -> None:
    print("== Alert engine test ==")
    engine = AlertEngine()
    now = time.time()

    # Normal → no events
    events = engine.evaluate({
        "timestamp": now, "cpu_percent": 10, "ram_percent": 50,
        "disk_free_percent": 50, "battery_percent": 80,
    })
    assert not events

    # Disk < 10% → immediate critical
    events = engine.evaluate({
        "timestamp": now, "cpu_percent": 10, "ram_percent": 50,
        "disk_free_percent": 8, "battery_percent": 80,
    })
    assert len(events) == 1 and events[0].new_state == CRITICAL

    # Dedup
    events = engine.evaluate({
        "timestamp": now, "cpu_percent": 10, "ram_percent": 50,
        "disk_free_percent": 8, "battery_percent": 80,
    })
    assert not events

    # Return to normal
    events = engine.evaluate({
        "timestamp": now, "cpu_percent": 10, "ram_percent": 50,
        "disk_free_percent": 50, "battery_percent": 80,
    })
    assert len(events) == 1 and events[0].new_state == NORMAL

    print("  PASS")


def test_cleanup(db: Database) -> None:
    print("== Cleanup test ==")
    rows_raw, _, _ = db.aggregate_and_cleanup()
    print(f"  raw rows affected: {rows_raw}")
    print("  PASS")


def main() -> None:
    db = Database()
    test_collectors()
    test_single_insert(db)
    test_batch_insert(db)
    test_range_query(db)
    test_alerts(db)
    test_events(db)
    test_baseline(db)
    test_health_score(db)
    test_alert_engine()
    test_cleanup(db)
    print("\nAll tests PASSED")


if __name__ == "__main__":
    main()
