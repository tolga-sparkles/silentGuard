"""Rule-based commentary engine for SilentGuard.

Turns raw metrics into short, human-readable Turkish insights.
Uses personal baseline when available for personalized comments.
No AI involved; purely deterministic rules.
"""
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

from silentguard.database import Database
from silentguard.config import load_settings
from silentguard.analytics.baseline import Baseline

logger = logging.getLogger(__name__)


def comment_cpu(record: Dict[str, Any], settings: Dict[str, Any],
                baseline: Optional[Baseline] = None) -> Optional[str]:
    cpu = record.get("cpu_percent")
    if cpu is None:
        return None
    top_name = record.get("top_process_name") or "bilinmeyen uygulama"
    top_cpu = record.get("top_process_cpu", 0.0)

    if cpu > settings.get("cpu_critical_threshold", 90.0):
        return (
            f"İşlemci %{cpu:.0f} ile çok yüksek. "
            f"En büyük yük {top_name} (%{top_cpu:.0f})."
        )
    if cpu > settings.get("cpu_warning_threshold", 70.0):
        return f"İşlemci %{cpu:.0f} ile yüksek. Muhtemel neden: {top_name}."

    # Baseline comparison
    if baseline and not baseline.is_learning():
        dev = baseline.deviation_percent("cpu", cpu)
        warn = settings.get("baseline_deviation_warn_percent", 40.0)
        if dev > warn:
            return (
                f"İşlemci kullanımı son haftalık ortalamanın %{dev:.0f} üzerinde. "
                f"Muhtemel neden: {top_name}."
            )
        if dev < -warn:
            return "İşlemci kullanımı normalden daha düşük; bilgisayar rahat."

    if cpu < 10.0:
        return f"İşlemci %{cpu:.0f} ile oldukça düşük; bilgisayar rahat."
    return None


def comment_ram(record: Dict[str, Any], settings: Dict[str, Any],
                baseline: Optional[Baseline] = None) -> Optional[str]:
    ram = record.get("ram_percent")
    if ram is None:
        return None
    if ram > settings.get("ram_critical_threshold", 90.0):
        return f"Bellek %{ram:.0f} ile kritik. Uygulamaları kapatmanız önerilir."
    if ram > settings.get("ram_warning_threshold", 75.0):
        return f"Bellek kullanımı %{ram:.0f} ile yüksek."

    if baseline and not baseline.is_learning():
        dev = baseline.deviation_percent("ram", ram)
        warn = settings.get("baseline_deviation_warn_percent", 40.0)
        if dev > warn:
            return f"Bellek kullanımı son haftalık ortalamanın %{dev:.0f} üzerinde."
        return f"Bellek kullanımı normal seviyede."
    return None


def comment_battery(record: Dict[str, Any], settings: Dict[str, Any],
                    baseline: Optional[Baseline] = None) -> Optional[str]:
    bat = record.get("battery_percent")
    if bat is None:
        return None
    plugged = record.get("battery_power_plugged")
    if bat < settings.get("battery_critical_percent", 20.0) and not plugged:
        return f"Pil %{bat:.0f} — kritik seviye. Şarja bağlayın."
    if bat < settings.get("battery_warning_percent", 30.0) and not plugged:
        return f"Pil %{bat:.0f} seviyesinde, şarja bağlamanız önerilir."
    return None


def comment_disk(record: Dict[str, Any], settings: Dict[str, Any],
                 baseline: Optional[Baseline] = None) -> Optional[str]:
    disk_free = record.get("disk_free_percent")
    if disk_free is None:
        return None
    if disk_free < settings.get("disk_critical_free_percent", 10.0):
        return f"Disk alanı kritik: yalnızca %{disk_free:.0f} boş."
    if disk_free < settings.get("disk_warning_free_percent", 20.0):
        return f"Disk boş alanı %{disk_free:.0f} — yakında dolabilir."
    return None


def generate_insights(record: Dict[str, Any],
                      baseline: Optional[Baseline] = None,
                      settings: Optional[Dict[str, Any]] = None) -> List[str]:
    """Return human-readable Turkish comments for a metric record.

    Pass settings and baseline to avoid repeated disk reads / DB queries.
    """
    if settings is None:
        settings = load_settings()
    if baseline is None:
        baseline = Baseline()
    insights: List[str] = []
    for fn in (comment_cpu, comment_ram, comment_disk, comment_battery):
        msg = fn(record, settings, baseline)
        if msg:
            insights.append(msg)
    return insights


def daily_summary(db: Database, day: Optional[datetime] = None) -> str:
    """Produce a short, natural-language Turkish summary for a given day.

    Uses the pre-computed daily_summaries table when available;
    falls back to real-time computation from raw metrics.
    """
    from silentguard.analytics.peaks import DailySummaryComputer

    if day is None:
        day = datetime.now()

    date_str = day.strftime("%Y-%m-%d")
    cached = db.get_daily_summary(date_str)

    if cached is None:
        computer = DailySummaryComputer(db)
        cached = computer.compute_and_store(day)

    if cached is None:
        return f"{day.strftime('%d %B')} için henüz veri yok."

    import json

    avg_cpu = cached.get("avg_cpu", 0)
    avg_ram = cached.get("avg_ram", 0)
    max_cpu = cached.get("max_cpu", 0)
    bat_start = cached.get("battery_start")
    bat_end = cached.get("battery_end")
    top_apps_raw = cached.get("top_apps", "[]")

    try:
        top_apps = json.loads(top_apps_raw) if top_apps_raw else []
    except (json.JSONDecodeError, TypeError):
        top_apps = []
    top_names = [a.get("name", "") for a in top_apps[:3]]

    sentences: List[str] = []

    if avg_cpu < 15:
        sentences.append("Bugün bilgisayarınız rahat çalıştı, yüksek bir yük gözlenmedi.")
    elif avg_cpu < 40:
        sentences.append("Bugün bilgisayarınız orta yoğunlukta çalıştı.")
    elif avg_cpu < 70:
        sentences.append("Bugün bilgisayarınız yoğun çalıştı.")
    else:
        sentences.append(
            f"Bugün bilgisayarınız çok yoğun çalıştı "
            f"(ortalama %{avg_cpu:.0f}, maksimum %{max_cpu:.0f})."
        )

    if avg_ram > 80:
        sentences.append("Bellek kullanımı yüksek seyretti; daha fazla uygulama açmak sorun yaratabilir.")
    elif avg_ram > 60:
        sentences.append("Bellek kullanımı normalin biraz üzerindeydi.")
    else:
        sentences.append("Bellek kullanımı gün boyu normal seviyede kaldı.")

    if top_names:
        if len(top_names) == 1:
            sentences.append(f"Gün boyunca en fazla kaynağı {top_names[0]} kullandı.")
        elif len(top_names) == 2:
            sentences.append(f"Gün boyunca en fazla kaynağı {top_names[0]} ve {top_names[1]} kullandı.")
        else:
            sentences.append(
                f"Gün boyunca en fazla kaynağı {top_names[0]}, "
                f"{top_names[1]} ve {top_names[2]} kullandı."
            )

    if bat_start is not None and bat_end is not None:
        bat_drop = bat_start - bat_end
        if bat_drop > 30:
            sentences.append(f"Pil gün boyunca %{bat_start:.0f}'ten %{bat_end:.0f}'ye düştü.")
        elif bat_drop > 10:
            sentences.append(f"Pil %{bat_start:.0f} seviyesinden %{bat_end:.0f}'ye indi.")
        else:
            sentences.append("Pil seviyesi gün boyu neredeyse sabit kaldı.")

    crit = cached.get("critical_count", 0)
    warn = cached.get("warning_count", 0)
    if crit > 0:
        sentences.append(f"Bugün toplam {crit} kritik uyarı kaydedildi.")
    elif warn > 0:
        sentences.append(f"Bugün toplam {warn} uyarı oluştu.")

    return " ".join(sentences)
