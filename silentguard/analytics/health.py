"""Health score calculator for SilentGuard.

Produces a single 0-100 score so users can understand system health
at a glance without reading graphs.
"""
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional

from silentguard.database import Database
from silentguard.config import load_settings
from silentguard.analytics.baseline import Baseline
from silentguard.alerts import NORMAL, WARNING, CRITICAL

logger = logging.getLogger(__name__)

MAX_SCORE = 100


class HealthScore:
    """Calculates a composite system health score (0-100)."""

    def __init__(self, db: Optional[Database] = None,
                 baseline: Optional[Baseline] = None):
        self._db = db or Database()
        self._settings = load_settings()
        self._baseline = baseline or Baseline(self._db)

    def calculate(self, record: Dict[str, Any],
                  states: Dict[str, str]) -> Dict[str, Any]:
        """Return {'score': int, 'label': str, 'reasons': [str]}."""
        score = MAX_SCORE
        reasons: list[str] = []

        # 1. Penalize active alert states
        alert_penalty = self._settings.get("health_score_alert_penalty", 8)
        for metric, state in states.items():
            if state == CRITICAL:
                score -= alert_penalty * 2
                reasons.append(f"{metric} kullanımı dikkat gerektiriyor")
            elif state == WARNING:
                score -= alert_penalty
                reasons.append(f"{metric} kullanımı yoğun")

        # 2. Penalize baseline deviations
        if not self._baseline.is_learning():
            baseline_penalty = self._settings.get("health_score_baseline_penalty", 5)
            for metric in ("cpu", "ram"):
                val = record.get(f"{metric}_percent")
                if val is None:
                    continue
                dev = self._baseline.deviation_percent(metric, val)
                crit = self._settings.get("baseline_deviation_critical_percent", 80.0)
                warn = self._settings.get("baseline_deviation_warn_percent", 40.0)
                if abs(dev) >= crit:
                    score -= baseline_penalty * 2
                    reasons.append(f"{metric} kullanımı alışılmış aralığın dışında")
                elif abs(dev) >= warn:
                    score -= baseline_penalty
                    reasons.append(f"{metric} kullanımı alışılmış aralıktan farklı")

        # 3. Penalize recent alerts (last 3 days)
        since = datetime.now() - timedelta(days=3)
        recent_alerts = self._db.count_alerts_since(since)
        if recent_alerts > 0:
            penalty = min(recent_alerts * 2, 15)
            score -= penalty
            if recent_alerts >= 5:
                reasons.append(f"Son 3 günde {recent_alerts} dikkat bildirimi")

        # 4. Battery penalty
        bat = record.get("battery_percent")
        if bat is not None and bat < 20:
            score -= 5
            reasons.append("Pil seviyesi dikkat gerektiriyor")

        score = max(0, min(MAX_SCORE, int(score)))

        # Label
        if score >= 85:
            label = "Her şey yolunda."
        elif score >= 60:
            label = "Bilgisayarınız dengeli çalışıyor; birkaç öneri bulunuyor."
        elif score >= 40:
            label = "Bazı kaynaklar şu anda yoğun çalışıyor."
        else:
            label = "Dikkat gerektiren kaynaklar bulunuyor."

        if not reasons:
            reasons.append("Tüm kaynaklar dengeli aralıkta.")

        return {"score": score, "label": label, "reasons": reasons}
