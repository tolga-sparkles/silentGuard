"""Main window — modern dashboard window.

Created on demand by TrayController. Destroyed on close.
Contains HomePage with full dashboard layout.
"""
from datetime import datetime
from typing import Optional, List, Dict, Any

from PySide6.QtWidgets import QWidget, QApplication, QVBoxLayout
from PySide6.QtCore import Slot, Signal, QTimer

from silentguard.service import MeasurementService
from silentguard.analytics import generate_insights, daily_summary, HealthScore
from silentguard.config import load_settings
from silentguard.ui.theme import get_stylesheet
from silentguard.ui.pages import HomePage


class MainWindow(QWidget):
    """Dashboard window — created on demand, destroyed on close."""

    window_closed = Signal()

    def __init__(self, service: MeasurementService, dev_mode: bool = False):
        super().__init__()
        self.setWindowTitle("SilentGuard")
        self.setMinimumSize(480, 640)
        self.resize(520, 800)
        self._service = service
        self._dev_mode = dev_mode
        self._settings = load_settings()
        self._theme = self._settings.get("theme", "light")
        self._latest_record: Optional[dict] = None
        self._latest_insights: List[str] = []
        self._current_health: dict = {}
        self._cached_last_event_ts: Optional[float] = None
        self._cached_last_event_title: str = "Henüz kayıtlı olay yok, her şey yolunda."

        self.setObjectName("root")
        self._baseline = service.get_baseline()
        self._health_calc = HealthScore(service.get_database(), self._baseline)

        self._home = HomePage(theme=self._theme)
        self._home.diagnostic_requested.connect(self._open_diagnostic)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._home)

        if dev_mode:
            self._add_dev_button()

        service.metric_ready.connect(self._on_metric)
        service.alert_ready.connect(self._on_alert)

        latest = service.get_database().get_latest(limit=1)
        if latest:
            self._latest_record = latest[0]
            self._latest_insights = generate_insights(
                self._latest_record, self._baseline, self._settings
            )

        self._health_timer = QTimer(self)
        self._health_timer.timeout.connect(self._refresh_health)
        self._health_timer.start(30000)

        self._event_timer = QTimer(self)
        self._event_timer.timeout.connect(self._refresh_last_event)
        self._event_timer.start(60000)

        self._summary_timer = QTimer(self)
        self._summary_timer.timeout.connect(self._refresh_daily_summary)
        self._summary_timer.start(300000)  # every 5 min

        self._refresh_health()
        self._refresh_last_event()
        self._refresh_daily_summary()

        QApplication.instance().setStyleSheet(get_stylesheet(self._theme))

    def _add_dev_button(self) -> None:
        from PySide6.QtWidgets import QPushButton, QHBoxLayout
        btn = QPushButton("Test Paneli")
        btn.setObjectName("ghostBtn")
        btn.clicked.connect(self._open_test_panel)
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_row.addWidget(btn)
        self.layout().addLayout(btn_row)

    @Slot(dict)
    def _on_metric(self, record: dict) -> None:
        self._latest_record = record
        self._latest_insights = generate_insights(
            record, self._baseline, self._settings
        )
        self._update_home()

    def _update_home(self) -> None:
        if self._latest_record is None:
            return
        score = self._current_health.get("score", 0)
        label = self._current_health.get("label", "")
        reasons = self._current_health.get("reasons", [])

        problems = []
        suggestions = []
        for r in reasons:
            if r == "Tum sistemler normal aralikta.":
                suggestions.append(r)
            elif "kritik" in r.lower() or "sorun" in r.lower():
                problems.append(r)
            else:
                suggestions.append(r)
        for ins in self._latest_insights:
            if "kritik" in ins.lower() or "yuksek" in ins.lower():
                problems.append(ins)
            elif "oner" in ins.lower() or "kapat" in ins.lower():
                suggestions.append(ins)

        self._home.update_status(score, label, problems, suggestions)

        bat = self._latest_record.get("battery_percent")
        plugged = self._latest_record.get("battery_power_plugged", False)
        self._home.update_battery(bat, plugged if bat is not None else False)
        self._home.update_last_event(
            self._cached_last_event_ts, self._cached_last_event_title
        )

        recs = self._build_recommendations()
        self._home.update_recommendations(recs)

        procs = self._latest_record.get("top_processes", [])
        if not procs:
            procs = [{
                "name": self._latest_record.get("top_process_name", ""),
                "cpu_percent": self._latest_record.get("top_process_cpu", 0),
                "ram_percent": self._latest_record.get("top_process_ram", 0),
            }] if self._latest_record.get("top_process_name") else []
        self._home.update_top_consumers(procs)

    def _build_recommendations(self) -> List[Dict[str, str]]:
        recs: List[Dict[str, str]] = []
        if not self._latest_record:
            return recs

        s = self._settings
        cpu = self._latest_record.get("cpu_percent", 0)
        ram = self._latest_record.get("ram_percent", 0)
        disk = self._latest_record.get("disk_free_percent", 100)
        bat = self._latest_record.get("battery_percent")
        plugged = self._latest_record.get("battery_power_plugged", False)

        cpu_warn = s.get("cpu_warning_threshold", 70.0)
        ram_warn = s.get("ram_warning_threshold", 75.0)
        disk_warn = s.get("disk_warning_free_percent", 20.0)
        bat_warn = s.get("battery_warning_percent", 30.0)

        if cpu > cpu_warn:
            top = self._latest_record.get("top_process_name", "bir uygulama")
            recs.append({
                "icon": "cpu",
                "title": f"İşlemci %{cpu:.0f} ile yüksek",
                "description": f"En çok yük {top} tarafından oluşturuluyor.",
                "action": "Ayrıntılar",
            })
        if ram > ram_warn:
            recs.append({
                "icon": "ram",
                "title": f"Bellek %{ram:.0f} ile yüksek",
                "description": "Kullanılmayan uygulamaları kapatmanız önerilir.",
                "action": "",
            })
        if disk < disk_warn:
            recs.append({
                "icon": "disk",
                "title": "Disk alanı azalıyor",
                "description": f"Yalnızca %{disk:.0f} boş alan kaldı.",
                "action": "",
            })
        if bat is not None and bat < bat_warn and not plugged:
            recs.append({
                "icon": "battery",
                "title": f"Pil %{bat:.0f} seviyesinde",
                "description": "Şarja bağlamanız önerilir.",
                "action": "",
            })
        return recs

    @Slot(str, int)
    def _on_alert(self, message: str, severity: int) -> None:
        self._refresh_health()
        self._refresh_last_event()

    @Slot()
    def _refresh_health(self) -> None:
        if self._latest_record is None:
            return
        states = self._service.get_alert_engine().get_states()
        self._current_health = self._health_calc.calculate(
            self._latest_record, states
        )
        self._update_home()

    @Slot()
    def _refresh_last_event(self) -> None:
        events = self._service.get_database().get_events(limit=1)
        if events:
            self._cached_last_event_ts = events[0]["timestamp"]
            self._cached_last_event_title = events[0]["title"]
        self._update_home()

    @Slot()
    def _refresh_daily_summary(self) -> None:
        db = self._service.get_database()
        text = daily_summary(db)
        self._home.update_daily_summary(text)

    def _open_diagnostic(self) -> None:
        from silentguard.ui.pages import DiagnosticWindow
        self._diag = DiagnosticWindow(self._service, self._theme)
        self._diag.show()

    def _open_test_panel(self) -> None:
        from silentguard.ui.test_panel import TestPanel
        self._test = TestPanel(self._service)
        self._test.setWindowTitle("SilentGuard — Test")
        self._test.resize(520, 420)
        self._test.show()

    def closeEvent(self, event) -> None:
        self._service.metric_ready.disconnect(self._on_metric)
        self._service.alert_ready.disconnect(self._on_alert)
        self._health_timer.stop()
        self._event_timer.stop()
        self._summary_timer.stop()
        self.window_closed.emit()
        event.accept()

    def cleanup(self) -> None:
        self._health_timer.stop()
        self._event_timer.stop()
        self._summary_timer.stop()
