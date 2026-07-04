"""HTML report generator for SilentGuard.

Produces a self-contained HTML report with:
  - Daily summary
  - CPU/RAM averages and max
  - Battery summary
  - Top applications
  - Alerts
  - System info
  - Simple inline bar charts
"""
import logging
from html import escape
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, Optional, List

from silentguard.database import Database
from silentguard.config import DATA_DIR
from silentguard.presentation import present_event

logger = logging.getLogger(__name__)


def _bar(label: str, value: float, max_val: float = 100.0,
         color: str = "#0071e3") -> str:
    """Generate a simple HTML bar chart row."""
    pct = min(100, (value / max_val) * 100) if max_val > 0 else 0
    return (
        f'<div class="bar-row">'
        f'<span class="bar-label">{escape(label)}</span>'
        f'<div class="bar-track"><div class="bar-fill" style="width:{pct}%;background:{color}"></div></div>'
        f'<span class="bar-value">{value:.1f}</span>'
        f'</div>'
    )


def generate_html_report(db: Optional[Database] = None,
                         day: Optional[datetime] = None) -> str:
    """Generate a self-contained HTML report and return the file path."""
    db = db or Database()
    if day is None:
        day = datetime.now()

    start = day.replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(days=1)
    rows = db.get_range(start, end)
    alerts = db.get_alerts(limit=50)

    cpu_vals = [r["cpu_percent"] for r in rows if r["cpu_percent"] is not None]
    ram_vals = [r["ram_percent"] for r in rows if r["ram_percent"] is not None]
    bat_vals = [r["battery_percent"] for r in rows if r["battery_percent"] is not None]

    avg_cpu = sum(cpu_vals) / len(cpu_vals) if cpu_vals else 0
    max_cpu = max(cpu_vals) if cpu_vals else 0
    avg_ram = sum(ram_vals) / len(ram_vals) if ram_vals else 0
    max_ram = max(ram_vals) if ram_vals else 0

    proc_counts: Dict[str, int] = {}
    for r in rows:
        name = r.get("top_process_name")
        if name:
            proc_counts[name] = proc_counts.get(name, 0) + 1
    top_procs = sorted(proc_counts.items(), key=lambda x: x[1], reverse=True)[:5]

    # Build CPU hourly bars
    hourly_cpu: List[float] = []
    for h in range(24):
        h_start = start + timedelta(hours=h)
        h_end = h_start + timedelta(hours=1)
        h_vals = [
            r["cpu_percent"] for r in rows
            if r["cpu_percent"] is not None
            and h_start.timestamp() <= r["timestamp"] < h_end.timestamp()
        ]
        hourly_cpu.append(sum(h_vals) / len(h_vals) if h_vals else 0)

    # Build alert HTML
    _SEVERITY_LABELS = ["Bilgi", "Öneri", "Dikkat", "Dikkat"]
    alert_html = ""
    for a in alerts[:20]:
        ts = datetime.fromtimestamp(a["timestamp"]).strftime("%H:%M:%S")
        sev_idx = min(a["severity"], len(_SEVERITY_LABELS) - 1)
        sev = _SEVERITY_LABELS[sev_idx]
        event = present_event({
            "event_type": "alert",
            "title": f"[{a.get('metric', 'system')}] {a['message']}",
            "detail": f"{a.get('old_state', '')} → {a.get('new_state', '')}",
            "severity": a["severity"],
        })
        alert_html += (
            f"<tr><td>{ts}</td><td>{escape(sev)}</td>"
            f"<td>{escape(event['title'])}</td></tr>"
        )
    if not alert_html:
        alert_html = "<tr><td colspan=3>Bugün için bildirim bulunmuyor</td></tr>"

    # Build top process HTML
    proc_html = ""
    for name, count in top_procs:
        proc_html += f"<tr><td>{escape(name)}</td><td>{count}</td></tr>"
    if not proc_html:
        proc_html = "<tr><td colspan=2>Ölçümler toplandıkça burada görünecek</td></tr>"

    # Hourly CPU bars
    cpu_bars = "".join(
        _bar(f"{h:02d}:00", val, 100, "#0071e3")
        for h, val in enumerate(hourly_cpu)
    )

    bat_start = f"{bat_vals[0]:.0f}%" if bat_vals else "-"
    bat_end = f"{bat_vals[-1]:.0f}%" if bat_vals else "-"

    html = f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<title>SilentGuard Rapor - {day.strftime('%d %B %Y')}</title>
<style>
  body {{ font-family: -apple-system, 'Segoe UI', sans-serif; background: #f5f5f7; color: #1d1d1f; margin: 0; padding: 40px; }}
  h1 {{ color: #1d1d1f; font-size: 28px; font-weight: 600; margin: 0 0 8px; }}
  h2 {{ color: #1d1d1f; font-size: 20px; font-weight: 600; border-bottom: 1px solid #e5e5ea; padding-bottom: 8px; margin-top: 32px; }}
  p {{ color: #6e6e73; margin: 0 0 20px; }}
  table {{ border-collapse: collapse; width: 100%; margin: 12px 0; }}
  th, td {{ padding: 10px 14px; text-align: left; border-bottom: 1px solid #e5e5ea; font-size: 14px; }}
  th {{ color: #86868b; font-weight: 600; font-size: 13px; }}
  .summary {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin: 20px 0; }}
  .card {{ background: #ffffff; border-radius: 16px; padding: 20px; text-align: center; }}
  .card .value {{ font-size: 28px; font-weight: 700; color: #1d1d1f; }}
  .card .label {{ color: #86868b; font-size: 13px; margin-top: 4px; }}
  .bar-row {{ display: flex; align-items: center; gap: 8px; margin: 4px 0; }}
  .bar-label {{ width: 60px; font-size: 12px; color: #86868b; }}
  .bar-track {{ flex: 1; background: #e5e5ea; border-radius: 4px; height: 12px; }}
  .bar-fill {{ border-radius: 4px; height: 12px; }}
  .bar-value {{ width: 50px; font-size: 12px; text-align: right; color: #6e6e73; }}
  .sev-critical {{ color: #dc2626; font-weight: 600; }}
  .sev-warning {{ color: #d97706; font-weight: 600; }}
  .sev-info {{ color: #059669; }}
  .footer {{ margin-top: 40px; color: #86868b; font-size: 12px; }}
</style>
</head>
<body>
<h1>SilentGuard Günlük Rapor</h1>
<p>{day.strftime('%d %B %Y')}</p>

<h2>Özet</h2>
<div class="summary">
  <div class="card"><div class="value">{avg_cpu:.1f}%</div><div class="label">Ortalama CPU</div></div>
  <div class="card"><div class="value">{max_cpu:.1f}%</div><div class="label">Maksimum CPU</div></div>
  <div class="card"><div class="value">{avg_ram:.1f}%</div><div class="label">Ortalama RAM</div></div>
  <div class="card"><div class="value">{bat_start} → {bat_end}</div><div class="label">Pil</div></div>
</div>

<h2>Saatlik CPU Kullanımı</h2>
{cpu_bars}

<h2>En Yoğun Uygulamalar</h2>
<table><tr><th>Uygulama</th><th>Ölçüm Sayısı</th></tr>
{proc_html}</table>

<h2>Bildirimler</h2>
<table><tr><th>Saat</th><th>Seviye</th><th>Mesaj</th></tr>
{alert_html}</table>

<div class="footer">
  SilentGuard v0.1.0 — Bu rapor yerel olarak oluşturulmuştur. Hiçbir veri dışarı gönderilmemiştir.
</div>
</body>
</html>"""

    report_dir = DATA_DIR / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    filename = f"report_{day.strftime('%Y%m%d_%H%M%S')}.html"
    filepath = report_dir / filename
    filepath.write_text(html, encoding="utf-8")
    logger.info("Report generated: %s", filepath)
    return str(filepath)
