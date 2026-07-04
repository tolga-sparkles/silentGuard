"""Smart alert engine with state machines and time-window evaluation.

Eliminates notification spam by only firing on state transitions.
Each metric (cpu, ram, disk, battery) has its own state machine:
  NORMAL -> WARNING -> CRITICAL

Escalation requires the condition to persist for a configured duration.
De-escalation is immediate and triggers a "returned to normal" notice.
"""
import time
import logging
from collections import deque
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Callable, Any

from silentguard.config import load_settings

logger = logging.getLogger(__name__)

NORMAL = "normal"
WARNING = "warning"
CRITICAL = "critical"
SEVERITY = {NORMAL: 0, WARNING: 1, CRITICAL: 2}
STATE_LABEL = {NORMAL: "Normal", WARNING: "Uyarı", CRITICAL: "Kritik"}


@dataclass
class AlertEvent:
    """An event produced by a state transition."""
    metric: str
    old_state: str
    new_state: str
    message: str
    severity: int
    timestamp: float = field(default_factory=time.time)


@dataclass
class MetricRule:
    """Threshold + duration rule for one severity level."""
    threshold: float
    duration_sec: float
    compare: str  # "gt" or "lt"


class MetricMonitor:
    """State machine for a single metric."""

    def __init__(
        self,
        name: str,
        warning_rule: MetricRule,
        critical_rule: MetricRule,
        message_fn: Callable[[str, float, Dict[str, Any]], str],
    ):
        self.name = name
        self._warning = warning_rule
        self._critical = critical_rule
        self._message_fn = message_fn
        self.state = NORMAL
        self._condition_start: Optional[float] = None
        self._last_notify: float = 0.0
        self._reminder_interval: float = 1800.0

    def _target_state(self, value: Optional[float]) -> str:
        """Determine what state the current value *would* imply (ignoring duration)."""
        if value is None:
            return NORMAL
        if self._critical.compare == "gt" and value >= self._critical.threshold:
            return CRITICAL
        if self._critical.compare == "lt" and value <= self._critical.threshold:
            return CRITICAL
        if self._warning.compare == "gt" and value >= self._warning.threshold:
            return WARNING
        if self._warning.compare == "lt" and value <= self._warning.threshold:
            return WARNING
        return NORMAL

    def _rule_for(self, state: str) -> Optional[MetricRule]:
        if state == WARNING:
            return self._warning
        if state == CRITICAL:
            return self._critical
        return None

    def _check_condition(self, value: Optional[float], state: str) -> bool:
        """Check if value meets the threshold for the given state."""
        if value is None:
            return False
        rule = self._rule_for(state)
        if rule is None:
            return False
        if rule.compare == "gt":
            return value >= rule.threshold
        return value <= rule.threshold

    def evaluate(self, value: Optional[float], now: float, context: Dict[str, Any]) -> List[AlertEvent]:
        """Evaluate this metric and return any state-transition events."""
        events: List[AlertEvent] = []
        target = self._target_state(value)

        # Escalation: target state is more severe than current
        if SEVERITY[target] > SEVERITY[self.state]:
            # Don't skip WARNING unless WARNING is also immediate
            desired = target
            if SEVERITY[target] > SEVERITY[self.state] + 1 and SEVERITY[self.state] < SEVERITY[WARNING]:
                warning_rule = self._rule_for(WARNING)
                if warning_rule and warning_rule.duration_sec > 0:
                    desired = WARNING

            if self._check_condition(value, desired):
                if self._condition_start is None:
                    self._condition_start = now
                    logger.debug(
                        "%s: condition for %s started at %.0f", self.name, desired, now
                    )

                rule = self._rule_for(desired)
                elapsed = now - self._condition_start
                if rule is not None and rule.duration_sec <= 0:
                    # Immediate escalation
                    events.append(self._transition(desired, value, now, context))
                    self._condition_start = None
                elif rule is not None and elapsed >= rule.duration_sec:
                    events.append(self._transition(desired, value, now, context))
                    self._condition_start = None
            else:
                self._condition_start = None

        # De-escalation: target state is less severe than current
        elif SEVERITY[target] < SEVERITY[self.state]:
            # Only de-escalate if value no longer meets current state's condition
            if not self._check_condition(value, self.state):
                events.append(self._transition(target, value, now, context))
                self._condition_start = None
            else:
                # Value still meets current state but not higher — stay
                pass

        # Same state, not normal: maybe send reminder
        elif self.state != NORMAL and self._reminder_interval > 0:
            if now - self._last_notify >= self._reminder_interval:
                events.append(self._reminder(value, now, context))

        # Reset condition start if we're normal and value is normal
        if self.state == NORMAL and target == NORMAL:
            self._condition_start = None

        return events

    def _transition(self, new_state: str, value: Optional[float], now: float, context: Dict[str, Any]) -> AlertEvent:
        old_state = self.state
        self.state = new_state
        self._last_notify = now
        msg = self._message_fn(new_state, value if value is not None else 0.0, context)
        return AlertEvent(
            metric=self.name,
            old_state=old_state,
            new_state=new_state,
            message=msg,
            severity=SEVERITY[new_state],
            timestamp=now,
        )

    def _reminder(self, value: Optional[float], now: float, context: Dict[str, Any]) -> AlertEvent:
        self._last_notify = now
        msg = self._message_fn(self.state, value if value is not None else 0.0, context)
        return AlertEvent(
            metric=self.name,
            old_state=self.state,
            new_state=self.state,
            message=f"(Hatırlatma) {msg}",
            severity=SEVERITY[self.state],
            timestamp=now,
        )


# ---- Message generators (Turkish, human-readable) ----

def _cpu_message(state: str, value: float, ctx: Dict[str, Any]) -> str:
    top = ctx.get("top_process_name", "bilinmeyen")
    top_cpu = ctx.get("top_process_cpu", 0.0)
    if state == CRITICAL:
        return (
            f"İşlemci %{value:.0f} ile kritik seviyede. "
            f"En büyük yük: {top} (%{top_cpu:.0f})."
        )
    if state == WARNING:
        return f"İşlemci kullanımı %{value:.0f} ile yüksek. Muhtemel neden: {top}."
    return "İşlemci kullanımı normale döndü."


def _ram_message(state: str, value: float, ctx: Dict[str, Any]) -> str:
    if state == CRITICAL:
        return f"Bellek %{value:.0f} ile kritik. Uygulamaları kapatmanız önerilir."
    if state == WARNING:
        return f"Bellek kullanımı %{value:.0f} ile yüksek."
    return "Bellek kullanımı normale döndü."


def _disk_message(state: str, value: float, ctx: Dict[str, Any]) -> str:
    if state == CRITICAL:
        return f"Disk alanı kritik: yalnızca %{value:.0f} boş. Dosya temizliği gerekli."
    if state == WARNING:
        return f"Disk boş alanı %{value:.0f} seviyesinde, yakında dolabilir."
    return "Disk alanı normale döndü."


def _battery_message(state: str, value: float, ctx: Dict[str, Any]) -> str:
    plugged = ctx.get("battery_power_plugged", False)
    if state == CRITICAL:
        return f"Pil %{value:.0f} — kritik seviye. Şarja bağlayın."
    if state == WARNING:
        return f"Pil %{value:.0f} seviyesinde."
    return "Pil seviyesi güvenli aralıkta."


class AlertEngine:
    """Coordinates all metric monitors and evaluates records."""

    def __init__(self, settings: Optional[Dict[str, Any]] = None):
        self._settings = settings or load_settings()
        reminder = self._settings.get("reminder_interval_sec", 1800)
        self._monitors: Dict[str, MetricMonitor] = {
            "cpu": MetricMonitor(
                "cpu",
                MetricRule(
                    self._settings.get("cpu_warning_threshold", 70.0),
                    self._settings.get("cpu_warning_duration_sec", 180),
                    "gt",
                ),
                MetricRule(
                    self._settings.get("cpu_critical_threshold", 90.0),
                    self._settings.get("cpu_critical_duration_sec", 300),
                    "gt",
                ),
                _cpu_message,
            ),
            "ram": MetricMonitor(
                "ram",
                MetricRule(
                    self._settings.get("ram_warning_threshold", 75.0),
                    self._settings.get("ram_warning_duration_sec", 300),
                    "gt",
                ),
                MetricRule(
                    self._settings.get("ram_critical_threshold", 90.0),
                    self._settings.get("ram_critical_duration_sec", 600),
                    "gt",
                ),
                _ram_message,
            ),
            "disk": MetricMonitor(
                "disk",
                MetricRule(
                    self._settings.get("disk_warning_free_percent", 20.0),
                    0,
                    "lt",
                ),
                MetricRule(
                    self._settings.get("disk_critical_free_percent", 10.0),
                    0,
                    "lt",
                ),
                _disk_message,
            ),
            "battery": MetricMonitor(
                "battery",
                MetricRule(
                    self._settings.get("battery_warning_percent", 30.0),
                    0,
                    "lt",
                ),
                MetricRule(
                    self._settings.get("battery_critical_percent", 20.0),
                    0,
                    "lt",
                ),
                _battery_message,
            ),
        }
        for m in self._monitors.values():
            m._reminder_interval = reminder

    def evaluate(self, record: Dict[str, Any]) -> List[AlertEvent]:
        """Evaluate a metric record and return state-transition events."""
        now = record.get("timestamp", time.time())
        ctx = {
            "top_process_name": record.get("top_process_name", "bilinmeyen"),
            "top_process_cpu": record.get("top_process_cpu", 0.0),
            "battery_power_plugged": record.get("battery_power_plugged", False),
        }
        values = {
            "cpu": record.get("cpu_percent"),
            "ram": record.get("ram_percent"),
            "disk": record.get("disk_free_percent"),
            "battery": record.get("battery_percent"),
        }
        events: List[AlertEvent] = []
        for name, monitor in self._monitors.items():
            try:
                events.extend(monitor.evaluate(values.get(name), now, ctx))
            except Exception:
                logger.exception("Error evaluating %s", name)
        return events

    def get_states(self) -> Dict[str, str]:
        """Return current state of each monitor."""
        return {name: m.state for name, m in self._monitors.items()}

    def force_state(self, metric: str, new_state: str,
                    value: float = 0.0, context: Optional[Dict[str, Any]] = None
                    ) -> Optional[AlertEvent]:
        """Force a metric into a state, bypassing duration checks.

        Used by the test panel to simulate sustained conditions.
        """
        monitor = self._monitors.get(metric)
        if monitor is None:
            return None
        old_state = monitor.state
        if old_state == new_state:
            return None
        now = time.time()
        ctx = context or {}
        event = AlertEvent(
            metric=metric,
            old_state=old_state,
            new_state=new_state,
            message=monitor._message_fn(new_state, value, ctx),
            severity=SEVERITY[new_state],
            timestamp=now,
        )
        monitor.state = new_state
        monitor._last_notify = now
        monitor._condition_start = None
        return event
