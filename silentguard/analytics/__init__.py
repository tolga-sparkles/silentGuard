"""Analytics package for SilentGuard."""
from .commentary import generate_insights, daily_summary
from .baseline import Baseline
from .health import HealthScore
from .peaks import PeakTracker, DailySummaryComputer

__all__ = [
    "generate_insights", "daily_summary",
    "Baseline", "HealthScore",
    "PeakTracker", "DailySummaryComputer",
]
