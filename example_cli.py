"""Minimal CLI test of the collector and database layers.

Usage:
    python example_cli.py

This script collects a single round of metrics and stores them in the SQLite DB.
"""
import logging
from silentguard.collector import (
    collect_cpu,
    collect_memory,
    collect_battery,
    collect_disk_io,
    collect_network,
    collect_top_processes,
)
from silentguard.database import Database


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    db = Database()

    cpu = collect_cpu()
    mem = collect_memory()
    battery = collect_battery()
    disk_io = collect_disk_io()
    net = collect_network()
    top_procs = collect_top_processes(limit=1)

    top_name = top_procs[0]["name"] if top_procs else None
    top_cpu = top_procs[0]["cpu_percent"] if top_procs else 0.0
    top_ram = top_procs[0]["ram_percent"] if top_procs else 0.0

    record = {
        "timestamp": int(__import__("datetime").datetime.now().timestamp()),
        "cpu_percent": cpu["percent"],
        "ram_percent": mem["percent"],
        "battery_percent": battery["percent"],
        "disk_read_bytes": disk_io["read_bytes"],
        "disk_write_bytes": disk_io["write_bytes"],
        "net_sent": net["sent"],
        "net_recv": net["recv"],
        "top_process_name": top_name,
        "top_process_cpu": top_cpu,
        "top_process_ram": top_ram,
    }

    db.insert_metric(record)
    latest = db.get_latest(limit=1)
    print("Inserted metric:")
    for key, value in latest[0].items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    main()
