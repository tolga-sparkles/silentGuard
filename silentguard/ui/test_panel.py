"""Developer panel for manually exercising SilentGuard subsystems."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict

from PySide6.QtCore import QTimer, Signal, Slot
from PySide6.QtWidgets import (
    QCheckBox,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from silentguard.analytics import HealthScore, daily_summary, generate_insights
from silentguard.config import load_settings
from silentguard.notifications import NotificationManager
from silentguard.platform.startup import is_startup_enabled, set_startup_enabled
from silentguard.reports import generate_html_report
from silentguard.ui.native_window import apply_native_title_bar_theme
from silentguard.utils import format_bytes


class _StatusTile(QFrame):
    def __init__(self, label: str, value: str = "—"):
        super().__init__()
        self.setObjectName("metricCard")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(4)
        title = QLabel(label)
        title.setObjectName("cardHint")
        layout.addWidget(title)
        self.value = QLabel(value)
        self.value.setObjectName("cardValue")
        layout.addWidget(self.value)

    def set_value(self, value: str) -> None:
        self.value.setText(value)


class TestPanel(QWidget):
    """Panel with developer-only controls for UI, alerts, data, and reports."""

    log_message = Signal(str)

    def __init__(self, service, theme: str = "light", parent=None):
        super().__init__(parent)
        self.setObjectName("root")
        self._service = service
        self._db = service.get_database()
        self._notif = NotificationManager()
        self._settings = load_settings()
        self._theme = theme

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel("Geliştirici Test Paneli")
        title.setObjectName("pageTitle")
        header.addWidget(title)
        header.addStretch()
        self._service_state = QLabel("")
        self._service_state.setObjectName("cardHint")
        header.addWidget(self._service_state)
        layout.addLayout(header)

        self._build_status_tiles(layout)

        tabs = QTabWidget()
        tabs.addTab(self._build_quick_tab(), "Hızlı Testler")
        tabs.addTab(self._build_scenario_tab(), "Senaryolar")
        tabs.addTab(self._build_data_tab(), "Veri ve Rapor")
        tabs.addTab(self._build_log_tab(), "Log")
        layout.addWidget(tabs, 1)

        self._refresh_timer = QTimer(self)
        self._refresh_timer.timeout.connect(self._refresh_status)
        self._refresh_timer.start(2000)
        self._service.metric_ready.connect(self._on_metric)
        self._refresh_status()

    def _build_status_tiles(self, layout: QVBoxLayout) -> None:
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(10)
        self._cpu_tile = _StatusTile("CPU")
        self._ram_tile = _StatusTile("RAM")
        self._disk_tile = _StatusTile("Disk boş")
        self._battery_tile = _StatusTile("Pil")
        self._top_tile = _StatusTile("En yoğun uygulama")
        self._state_tile = _StatusTile("Alarm durumları")
        for index, tile in enumerate(
            (
                self._cpu_tile,
                self._ram_tile,
                self._disk_tile,
                self._battery_tile,
                self._top_tile,
                self._state_tile,
            )
        ):
            grid.addWidget(tile, index // 3, index % 3)
        layout.addLayout(grid)

    def _build_quick_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)

        measure = QGroupBox("Ölçüm ve analiz")
        measure_layout = QGridLayout(measure)
        self._add_button(measure_layout, 0, 0, "Anlık ölçüm al", self._test_measure)
        self._add_button(measure_layout, 0, 1, "Yorum üret", self._test_insights)
        self._add_button(measure_layout, 0, 2, "Günlük özet", self._test_summary)
        self._add_button(measure_layout, 0, 3, "Sağlık puanı", self._test_health)
        layout.addWidget(measure)

        alerts = QGroupBox("Bildirim ve alarm")
        alerts_layout = QGridLayout(alerts)
        self._add_button(alerts_layout, 0, 0, "Bilgi bildirimi", self._test_info_notification)
        self._add_button(alerts_layout, 0, 1, "Önemli bildirim", self._test_notification)
        self._add_button(alerts_layout, 0, 2, "Filtreyi bypass ederek test et", self._test_bypass_notification)
        self._add_button(alerts_layout, 0, 3, "CPU kritik", self._test_fake_cpu)
        self._add_button(alerts_layout, 1, 0, "Disk kritik", self._test_fake_disk)
        self._add_button(alerts_layout, 1, 1, "Pil düşük", self._test_fake_battery)
        self._add_button(alerts_layout, 1, 2, "RAM yoğun", self._test_fake_ram_warning)
        self._add_button(alerts_layout, 1, 3, "Normale döndür", self._test_fake_normal)
        layout.addWidget(alerts)

        service = QGroupBox("Servis")
        service_layout = QGridLayout(service)
        self._add_button(service_layout, 0, 0, "Servis başlat", self._start_service)
        self._add_button(service_layout, 0, 1, "Servis durdur", self._stop_service)
        self._add_button(service_layout, 0, 2, "Detaylı süreç taramasını aç", self._enable_advanced_mode)
        self._add_button(service_layout, 0, 3, "Detaylı süreç taramasını kapat", self._disable_advanced_mode)
        self._add_button(service_layout, 1, 0, "Başlangıçta çalıştırmayı aç", self._enable_startup)
        self._add_button(service_layout, 1, 1, "Başlangıçta çalıştırmayı kapat", self._disable_startup)
        self._add_button(service_layout, 1, 2, "Başlangıç durumunu kontrol et", self._check_startup)
        layout.addWidget(service)
        layout.addStretch()
        return page

    def _build_scenario_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)

        scenarios = QGroupBox("Hazır senaryolar")
        scenario_layout = QGridLayout(scenarios)
        self._add_button(scenario_layout, 0, 0, "Normal durum", lambda: self._inject_scenario("normal"))
        self._add_button(scenario_layout, 0, 1, "Yoğun çalışma", lambda: self._inject_scenario("warning"))
        self._add_button(scenario_layout, 0, 2, "Dikkat durumu", lambda: self._inject_scenario("critical"))
        self._add_button(scenario_layout, 0, 3, "Pil uyarısı", lambda: self._inject_scenario("battery"))
        layout.addWidget(scenarios)

        custom = QGroupBox("Özel metrik gönder")
        custom_layout = QFormLayout(custom)
        self._cpu_spin = self._percent_spin(76.0)
        self._ram_spin = self._percent_spin(82.0)
        self._disk_spin = self._percent_spin(18.0)
        self._battery_spin = self._percent_spin(64.0)
        self._plugged_check = QCheckBox("Şarja bağlı")
        custom_layout.addRow("CPU %", self._cpu_spin)
        custom_layout.addRow("RAM %", self._ram_spin)
        custom_layout.addRow("Boş disk %", self._disk_spin)
        custom_layout.addRow("Pil %", self._battery_spin)
        custom_layout.addRow("", self._plugged_check)
        send = QPushButton("Bu değerlerle kayıt gönder")
        send.setObjectName("primaryBtn")
        send.clicked.connect(self._inject_custom_record)
        custom_layout.addRow("", send)
        layout.addWidget(custom)
        layout.addStretch()
        return page

    def _build_data_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)

        reports = QGroupBox("Rapor ve baseline")
        reports_layout = QGridLayout(reports)
        self._add_button(reports_layout, 0, 0, "HTML rapor oluştur", self._test_report)
        self._add_button(reports_layout, 0, 1, "Baseline yenile", self._test_baseline)
        self._add_button(reports_layout, 0, 2, "DB istatistiklerini yaz", self._log_db_stats)
        layout.addWidget(reports)

        maintenance = QGroupBox("Bakım")
        maintenance_layout = QGridLayout(maintenance)
        self._add_button(maintenance_layout, 0, 0, "Veri temizliği çalıştır", self._test_cleanup)
        self._add_button(maintenance_layout, 0, 1, "DB temizle", self._test_clear_db)
        layout.addWidget(maintenance)
        layout.addStretch()
        return page

    def _build_log_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(8)
        row = QHBoxLayout()
        label = QLabel("Log çıktısı")
        label.setObjectName("sectionHeader")
        row.addWidget(label)
        row.addStretch()
        clear = QPushButton("Log temizle")
        clear.setObjectName("ghostBtn")
        clear.clicked.connect(self._clear_log)
        row.addWidget(clear)
        layout.addLayout(row)
        self._log = QTextEdit()
        self._log.setReadOnly(True)
        layout.addWidget(self._log, 1)
        return page

    @staticmethod
    def _percent_spin(value: float) -> QDoubleSpinBox:
        spin = QDoubleSpinBox()
        spin.setRange(0.0, 100.0)
        spin.setDecimals(1)
        spin.setSingleStep(1.0)
        spin.setSuffix(" %")
        spin.setValue(value)
        return spin

    @staticmethod
    def _add_button(layout: QGridLayout, row: int, col: int, label: str, handler) -> None:
        button = QPushButton(label)
        button.clicked.connect(handler)
        layout.addWidget(button, row, col)

    def _log_msg(self, msg: str) -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        self._log.append(f"[{ts}] {msg}")
        self.log_message.emit(msg)

    def _log_notification_result(self, label: str, result) -> None:
        if result.status == "sent":
            self._log_msg(f"{label}: bildirim gönderildi.")
        elif result.status == "filtered":
            self._log_msg(f"{label}: bildirim gönderilmedi; {result.detail}")
        elif result.status == "backend_missing":
            self._log_msg(f"{label}: bildirim gönderilemedi; {result.detail}")
        else:
            self._log_msg(f"{label}: bildirim gönderilemedi; {result.detail}")

    def _collect_record(self) -> Dict[str, Any]:
        return self._service._collect()

    def _insert_and_emit(self, record: Dict[str, Any], evaluate_alerts: bool = True) -> None:
        self._db.insert_metric(record)
        self._service.metric_ready.emit(record)
        if evaluate_alerts:
            self._service._process_alerts(record)
        self._refresh_status(record)

    def _make_record(
        self,
        cpu: float,
        ram: float,
        disk_free: float,
        battery: float,
        plugged: bool = False,
        process: str = "DevScenarioApp",
    ) -> Dict[str, Any]:
        record = self._collect_record()
        record.update(
            {
                "cpu_percent": cpu,
                "ram_percent": ram,
                "disk_free_percent": disk_free,
                "battery_percent": battery,
                "battery_power_plugged": plugged,
                "top_process_name": process,
                "top_process_cpu": max(0.0, cpu - 4.0),
                "top_process_ram": max(0.0, ram - 8.0),
            }
        )
        return record

    @Slot(dict)
    def _on_metric(self, record: Dict[str, Any]) -> None:
        self._refresh_status(record)

    def _refresh_status(self, record: Dict[str, Any] | None = None) -> None:
        if record is None:
            latest = self._db.get_latest(limit=1)
            record = latest[0] if latest else {}
        running = "çalışıyor" if self._service.isRunning() else "durdu"
        self._service_state.setText(f"Servis: {running}")
        self._cpu_tile.set_value(self._fmt_percent(record.get("cpu_percent")))
        self._ram_tile.set_value(self._fmt_percent(record.get("ram_percent")))
        self._disk_tile.set_value(self._fmt_percent(record.get("disk_free_percent")))
        self._battery_tile.set_value(self._fmt_percent(record.get("battery_percent")))
        self._top_tile.set_value(str(record.get("top_process_name") or "—"))
        states = self._service.get_alert_engine().get_states()
        self._state_tile.set_value(", ".join(f"{k}:{v}" for k, v in states.items()))

    @staticmethod
    def _fmt_percent(value: Any) -> str:
        if value is None:
            return "—"
        try:
            return f"%{float(value):.1f}"
        except (TypeError, ValueError):
            return "—"

    @Slot()
    def _test_measure(self) -> None:
        record = self._collect_record()
        self._insert_and_emit(record)
        self._log_msg(
            f"Ölçüm: CPU={record['cpu_percent']:.1f}% "
            f"RAM={record['ram_percent']:.1f}% "
            f"Disk={record.get('disk_free_percent', 0):.0f}% boş "
            f"Ağ={format_bytes(record.get('net_sent_speed', 0))}/s"
        )

    @Slot()
    def _test_insights(self) -> None:
        latest = self._db.get_latest(limit=1)
        if not latest:
            self._log_msg("Veri yok.")
            return
        insights = generate_insights(latest[0], self._service.get_baseline(), self._settings)
        if not insights:
            self._log_msg("Yorum yok: her şey normal.")
        for insight in insights:
            self._log_msg(f"Yorum: {insight}")

    @Slot()
    def _test_summary(self) -> None:
        summary = daily_summary(self._db)
        for line in summary.splitlines():
            self._log_msg(f"Özet: {line}")

    @Slot()
    def _test_health(self) -> None:
        latest = self._db.get_latest(limit=1)
        if not latest:
            self._log_msg("Veri yok.")
            return
        states = self._service.get_alert_engine().get_states()
        hs = HealthScore(self._db, self._service.get_baseline())
        result = hs.calculate(latest[0], states)
        self._log_msg(f"Sağlık Puanı: {result['score']}/100 — {result['label']}")
        for reason in result["reasons"][:4]:
            self._log_msg(f"  -> {reason}")

    @Slot()
    def _test_info_notification(self) -> None:
        result = self._notif.info("SilentGuard Test", "Bilgi bildirimi başarıyla gönderildi.")
        self._log_notification_result("Bilgi bildirimi", result)

    @Slot()
    def _test_notification(self) -> None:
        result = self._notif.warning(
            "SilentGuard Test",
            "Bu bir test bildirimidir. Sistem normal çalışıyor.",
        )
        self._log_notification_result("Önemli bildirim", result)

    @Slot()
    def _test_bypass_notification(self) -> None:
        result = self._notif.notify(
            "SilentGuard Test",
            "Bu test bildirimi ayar filtresini bypass eder.",
            "info",
            bypass_filter=True,
        )
        self._log_notification_result("Bypass bildirimi", result)

    @Slot()
    def _test_fake_cpu(self) -> None:
        record = self._make_record(95.0, 88.0, 42.0, 80.0, process="FakeHeavyApp")
        self._insert_and_emit(record, evaluate_alerts=False)
        self._service.force_alert("cpu", "critical", 95.0)
        self._service.force_alert("ram", "critical", 88.0)
        self._log_msg("CPU+RAM kritik senaryosu gönderildi.")

    @Slot()
    def _test_fake_ram_warning(self) -> None:
        record = self._make_record(42.0, 82.0, 44.0, 72.0, process="MemoryDemoApp")
        self._insert_and_emit(record)
        self._service.force_alert("ram", "warning", 82.0)
        self._log_msg("RAM yoğun senaryosu gönderildi.")

    @Slot()
    def _test_fake_disk(self) -> None:
        record = self._make_record(35.0, 58.0, 8.0, 76.0, process="StorageDemo")
        self._insert_and_emit(record, evaluate_alerts=False)
        self._service.force_alert("disk", "critical", 8.0)
        self._log_msg("Disk kritik senaryosu gönderildi.")

    @Slot()
    def _test_fake_battery(self) -> None:
        record = self._make_record(28.0, 48.0, 52.0, 12.0, plugged=False, process="BatteryDemo")
        self._insert_and_emit(record, evaluate_alerts=False)
        self._service.force_alert("battery", "critical", 12.0)
        self._log_msg("Pil kritik senaryosu gönderildi.")

    @Slot()
    def _test_fake_normal(self) -> None:
        record = self._make_record(26.0, 48.0, 60.0, 80.0, plugged=True, process="Finder")
        self._insert_and_emit(record, evaluate_alerts=False)
        for metric in ("cpu", "ram", "disk", "battery"):
            self._service.force_alert(metric, "normal", 50.0)
        self._log_msg("Tüm metrikler normale döndürüldü.")

    def _inject_scenario(self, scenario: str) -> None:
        scenarios = {
            "normal": (24.0, 46.0, 58.0, 88.0, True, "Finder"),
            "warning": (76.0, 82.0, 28.0, 62.0, False, "Chrome"),
            "critical": (94.0, 92.0, 7.0, 18.0, False, "RenderWorker"),
            "battery": (30.0, 54.0, 48.0, 9.0, False, "Mail"),
        }
        cpu, ram, disk, battery, plugged, process = scenarios[scenario]
        record = self._make_record(cpu, ram, disk, battery, plugged, process)
        self._insert_and_emit(record)
        self._log_msg(
            f"Senaryo gönderildi: {scenario} "
            f"(CPU %{cpu:.0f}, RAM %{ram:.0f}, Disk %{disk:.0f}, Pil %{battery:.0f})"
        )

    @Slot()
    def _inject_custom_record(self) -> None:
        record = self._make_record(
            self._cpu_spin.value(),
            self._ram_spin.value(),
            self._disk_spin.value(),
            self._battery_spin.value(),
            self._plugged_check.isChecked(),
            "CustomDevScenario",
        )
        self._insert_and_emit(record)
        self._log_msg("Özel metrik kaydı gönderildi.")

    @Slot()
    def _test_clear_db(self) -> None:
        with self._db._connect() as conn:
            conn.execute("DELETE FROM metrics")
            conn.execute("DELETE FROM alerts")
            conn.execute("DELETE FROM events")
            conn.execute("DELETE FROM baseline")
            conn.commit()
        self._refresh_status({})
        self._log_msg("Veritabanı temizlendi.")

    @Slot()
    def _test_report(self) -> None:
        path = generate_html_report(self._db)
        self._log_msg(f"Rapor oluşturuldu: {path}")

    @Slot()
    def _test_baseline(self) -> None:
        result = self._service.get_baseline().compute_from_history()
        if result:
            self._log_msg(
                f"Baseline güncellendi: CPU avg={result['cpu_avg']:.1f}%, "
                f"RAM avg={result['ram_avg']:.1f}%, örnek={result['sample_count']}"
            )
        else:
            self._log_msg("Baseline için yeterli veri yok.")

    @Slot()
    def _test_cleanup(self) -> None:
        raw, alerts, events = self._db.aggregate_and_cleanup()
        self._log_msg(f"Temizlik tamamlandı: metrics={raw}, alerts={alerts}, events={events}")

    @Slot()
    def _log_db_stats(self) -> None:
        with self._db._connect() as conn:
            counts = {
                "metrics": conn.execute("SELECT COUNT(*) FROM metrics").fetchone()[0],
                "alerts": conn.execute("SELECT COUNT(*) FROM alerts").fetchone()[0],
                "events": conn.execute("SELECT COUNT(*) FROM events").fetchone()[0],
                "baseline": conn.execute("SELECT COUNT(*) FROM baseline").fetchone()[0],
                "peaks": conn.execute("SELECT COUNT(*) FROM peaks").fetchone()[0],
                "daily_summaries": conn.execute("SELECT COUNT(*) FROM daily_summaries").fetchone()[0],
            }
        self._log_msg("DB: " + ", ".join(f"{key}={value}" for key, value in counts.items()))

    @Slot()
    def _start_service(self) -> None:
        if not self._service.isRunning():
            self._service.start()
            self._log_msg("Servis bu oturumda başlatıldı.")
        else:
            self._log_msg("Servis zaten çalışıyor.")
        self._refresh_status()

    @Slot()
    def _stop_service(self) -> None:
        if self._service.isRunning():
            self._service.stop()
            self._log_msg("Arka plan servisi durduruldu.")
        else:
            self._log_msg("Servis zaten durmuş.")
        self._refresh_status()

    @Slot()
    def _enable_advanced_mode(self) -> None:
        self._service.set_advanced_mode(True)
        self._log_msg("Detaylı süreç taraması açıldı. Her ölçümde en çok kaynak kullanan süreçler detaylı taranır.")

    @Slot()
    def _disable_advanced_mode(self) -> None:
        self._service.set_advanced_mode(False)
        self._log_msg("Detaylı süreç taraması kapatıldı.")

    @Slot()
    def _enable_startup(self) -> None:
        ok, message = set_startup_enabled(True)
        self._log_msg(message)

    @Slot()
    def _disable_startup(self) -> None:
        ok, message = set_startup_enabled(False)
        self._log_msg(message)

    @Slot()
    def _check_startup(self) -> None:
        state = "açık" if is_startup_enabled() else "kapalı"
        self._log_msg(f"Başlangıçta çalıştırma durumu: {state}.")

    @Slot()
    def _clear_log(self) -> None:
        self._log.clear()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        apply_native_title_bar_theme(self, self._theme)

    def closeEvent(self, event) -> None:
        try:
            self._service.metric_ready.disconnect(self._on_metric)
        except RuntimeError:
            pass
        self._refresh_timer.stop()
        event.accept()
