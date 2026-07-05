"""Reference-aligned diagnostic window and its five functional pages."""

import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional

import psutil
from PySide6.QtCore import Qt, QTimer, Signal, Slot
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QScrollArea,
    QStackedWidget,
        QTableWidget,
        QTableWidgetItem,
        QVBoxLayout,
        QSizePolicy,
        QWidget,
)

from silentguard.analytics import generate_insights
from silentguard.config import DATA_DIR, load_settings
from silentguard.service import MeasurementService
from silentguard.ui.cache import ChartCache
from silentguard.ui.components.controls import polish_combo_box
from silentguard.ui.components import (
    GraphWidget,
    MetricCard,
    ProcessTable,
    ReportCard,
    Sidebar,
    TimelineWidget,
)
from silentguard.ui.native_window import apply_native_title_bar_theme
from silentguard.ui.theme import CARD_GAP, PAGE_PADDING, get_palette, get_stylesheet


class OverviewPage(QWidget):
    def __init__(self, theme: str = "light", parent=None):
        super().__init__(parent)
        self._theme = theme
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        header = QHBoxLayout()
        title = QLabel("Sistem Özeti")
        title.setObjectName("pageTitle")
        header.addWidget(title)
        header.addStretch()
        period = QLabel("Son 1 saat")
        period.setObjectName("cardHint")
        header.addWidget(period)
        layout.addLayout(header)

        metrics = QGridLayout()
        metrics.setHorizontalSpacing(12)
        metrics.setVerticalSpacing(12)
        self._m_cpu = MetricCard("CPU", theme)
        self._m_ram = MetricCard("RAM", theme)
        self._m_disk = MetricCard("Disk", theme)
        self._m_net = MetricCard("Ağ", theme)
        self._m_bat = MetricCard("Pil", theme)
        self._m_uptime = MetricCard("Süre", theme)
        cards = [
            self._m_cpu, self._m_ram, self._m_disk,
            self._m_net, self._m_bat, self._m_uptime,
        ]
        for index, card in enumerate(cards):
            metrics.addWidget(card, index // 3, index % 3)
        layout.addLayout(metrics)

        section = QLabel("En Çok Kaynak Kullanan Uygulamalar")
        section.setObjectName("sectionHeader")
        layout.addWidget(section)

        self._processes = QTableWidget(0, 3)
        self._processes.setHorizontalHeaderLabels(["Uygulama", "CPU %", "RAM %"])
        self._processes.verticalHeader().setVisible(False)
        self._processes.setShowGrid(False)
        self._processes.setSelectionMode(QTableWidget.NoSelection)
        header_view = self._processes.horizontalHeader()
        header_view.setSectionResizeMode(0, QHeaderView.Stretch)
        header_view.setSectionResizeMode(1, QHeaderView.Fixed)
        header_view.setSectionResizeMode(2, QHeaderView.Fixed)
        self._processes.setColumnWidth(1, 110)
        self._processes.setColumnWidth(2, 110)
        self._processes.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        layout.addWidget(self._processes, 1)

    def update_metrics(self, record: dict) -> None:
        cpu = float(record.get("cpu_percent", 0) or 0)
        ram = float(record.get("ram_percent", 0) or 0)
        disk = float(record.get("disk_free_percent", 100) or 0)
        battery = record.get("battery_percent")
        network = (
            float(record.get("net_sent_speed", 0) or 0)
            + float(record.get("net_recv_speed", 0) or 0)
        ) / 1024

        status, state = MetricCard.classify(cpu, 70, 90)
        self._m_cpu.update(status, f"%{cpu:.0f}", state)
        status, state = MetricCard.classify(ram, 75, 90)
        self._m_ram.update(status, f"%{ram:.0f}", state)
        status, state = MetricCard.classify(disk, 20, 10, lower=True)
        self._m_disk.update(status, f"%{disk:.0f}", state)
        self._m_net.update("Sakin" if network < 100 else "Aktif", f"{network:.1f} KB/s", "metricCardOk")
        if battery is None:
            self._m_bat.update("Hazırlanıyor", "—", "metricCardOk")
        else:
            status, state = MetricCard.classify(float(battery), 30, 15, lower=True)
            self._m_bat.update(status, f"%{float(battery):.0f}", state)
        try:
            uptime = max(0, int(time.time() - psutil.boot_time()))
            days, remainder = divmod(uptime, 86400)
            hours = remainder // 3600
            value = f"{days} gün {hours} saat"
        except (OSError, PermissionError):
            value = "Bilinmiyor"
        self._m_uptime.update("Çalışma süresi", value, "metricCardOk")

    def update_processes(self, procs: list) -> None:
        procs = procs[:5]
        self._processes.setRowCount(len(procs))
        for row, proc in enumerate(procs):
            self._processes.setItem(row, 0, QTableWidgetItem(str(proc.get("name", "Bilinmeyen"))))
            cpu = QTableWidgetItem(f"%{float(proc.get('cpu_percent', 0) or 0):.1f}")
            ram = QTableWidgetItem(f"%{float(proc.get('ram_percent', 0) or 0):.1f}")
            cpu.setTextAlignment(Qt.AlignCenter)
            ram.setTextAlignment(Qt.AlignCenter)
            self._processes.setItem(row, 1, cpu)
            self._processes.setItem(row, 2, ram)
            self._processes.setRowHeight(row, 35)

    def update_insights(self, insights: List[str]) -> None:
        pass


class _StatCard(QFrame):
    def __init__(self, label: str):
        super().__init__()
        self.setObjectName("statCard")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(4)
        title = QLabel(label)
        title.setObjectName("cardHint")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        self.value = QLabel("—")
        self.value.setObjectName("cardValue")
        self.value.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.value)


class PerformancePage(QWidget):
    PERIODS = [
        ("Son 1 Saat", 3600),
        ("Son 24 Saat", 86400),
        ("Son 7 Gün", 604800),
    ]
    METRICS = [
        ("CPU", "cpu", "%", 100),
        ("RAM", "ram", "%", 100),
        ("Disk", "disk", "KB/s", 0),
        ("Ağ", "net", "KB/s", 0),
        ("Pil", "battery", "%", 100),
    ]

    def __init__(self, cache: ChartCache, theme: str = "light", parent=None, db=None):
        super().__init__(parent)
        self._cache = cache
        self._db = db
        self._active = 0
        self._period_index = 0
        palette = get_palette(theme)
        colors = [
            palette.GRAPH_CPU, palette.GRAPH_RAM, palette.GRAPH_DISK,
            palette.GRAPH_NET, palette.GRAPH_BAT,
        ]

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)
        header = QHBoxLayout()
        header.addWidget(QLabel("Zaman Aralığı"))
        header.addStretch()
        self._period = QComboBox()
        self._period.addItems([label for label, _ in self.PERIODS])
        polish_combo_box(self._period, 150)
        self._period.currentIndexChanged.connect(self._select_period)
        header.addWidget(self._period)
        layout.addLayout(header)
        self._coverage = QLabel("")
        self._coverage.setObjectName("cardHint")
        layout.addWidget(self._coverage)

        tabs = QFrame()
        tabs.setObjectName("segmentBar")
        tabs_layout = QHBoxLayout(tabs)
        tabs_layout.setContentsMargins(4, 4, 4, 4)
        tabs_layout.setSpacing(2)
        group = QButtonGroup(tabs)
        group.setExclusive(True)
        for index, (label, _, _, _) in enumerate(self.METRICS):
            button = QPushButton(label)
            button.setObjectName("segmentBtn")
            button.setCheckable(True)
            button.setChecked(index == 0)
            button.clicked.connect(lambda checked=False, i=index: self._select(i))
            group.addButton(button, index)
            tabs_layout.addWidget(button, 1)
        layout.addWidget(tabs)

        chart_panel = QFrame()
        chart_panel.setObjectName("chartPanel")
        chart_layout = QVBoxLayout(chart_panel)
        chart_layout.setContentsMargins(16, 14, 16, 14)
        self._charts = QStackedWidget()
        for index, (label, _, unit, y_max) in enumerate(self.METRICS):
            chart = GraphWidget(f"{label} Kullanımı ({unit})", colors[index], unit, y_max)
            self._charts.addWidget(chart)
        chart_layout.addWidget(self._charts)
        layout.addWidget(chart_panel, 1)

        stats = QHBoxLayout()
        stats.setSpacing(12)
        self._average = _StatCard("Ortalama")
        self._maximum = _StatCard("Maksimum")
        self._current = _StatCard("Şu An")
        for card in (self._average, self._maximum, self._current):
            stats.addWidget(card, 1)
        layout.addLayout(stats)

    def _select(self, index: int) -> None:
        self._active = index
        self._charts.setCurrentIndex(index)
        self.refresh()

    def _select_period(self, index: int) -> None:
        self._period_index = max(0, min(index, len(self.PERIODS) - 1))
        self.refresh()

    def _series(self, key: str) -> list:
        if self._period_index == 0 or self._db is None:
            values = self._cache.get_series(key)
            span = self._cache.get_time_span()
        else:
            values, span = self._history_series(key, self.PERIODS[self._period_index][1])
        self._update_coverage(values, span)
        if key in ("net", "disk"):
            return [value / 1024 for value in values]
        return values

    def _history_series(self, key: str, seconds: int) -> tuple[list, Optional[tuple[float, float]]]:
        end = datetime.now()
        start = end - timedelta(seconds=seconds)
        try:
            rows = self._db.get_range(start, end)
        except Exception:
            return [], None
        values = [self._record_value(row, key) for row in rows]
        values = [value for value in values if value is not None]
        timestamps = [
            float(row["timestamp"]) for row in rows
            if row.get("timestamp") is not None and self._record_value(row, key) is not None
        ]
        span = (timestamps[0], timestamps[-1]) if timestamps else None
        return self._downsample(values, 720), span

    def _update_coverage(self, values: list, span: Optional[tuple[float, float]]) -> None:
        label, seconds = self.PERIODS[self._period_index]
        if not values or span is None:
            self._coverage.setText(f"{label} için henüz kayıt yok.")
            return

        available = max(0, span[1] - span[0])
        if available < seconds * 0.8:
            self._coverage.setText(
                f"{self._period_noun(seconds)} görünüm için veri toplanıyor. "
                f"Şu an {self._format_duration(available)} kayıt gösteriliyor."
            )
        else:
            self._coverage.setText(f"{label} verisi gösteriliyor.")

    @staticmethod
    def _period_noun(seconds: int) -> str:
        if seconds >= 604800:
            return "7 günlük"
        if seconds >= 86400:
            return "24 saatlik"
        return "1 saatlik"

    @staticmethod
    def _format_duration(seconds: float) -> str:
        seconds = int(max(0, seconds))
        if seconds < 60:
            return "1 dakikadan az"
        if seconds < 3600:
            minutes = max(1, round(seconds / 60))
            return f"{minutes} dakikalık"
        if seconds < 86400:
            hours = seconds // 3600
            minutes = (seconds % 3600) // 60
            if minutes:
                return f"{hours} saat {minutes} dakikalık"
            return f"{hours} saatlik"
        days = seconds // 86400
        hours = (seconds % 86400) // 3600
        if hours:
            return f"{days} gün {hours} saatlik"
        return f"{days} günlük"

    @staticmethod
    def _record_value(record: dict, key: str) -> Optional[float]:
        if key == "cpu":
            value = record.get("cpu_percent")
        elif key == "ram":
            value = record.get("ram_percent")
        elif key == "battery":
            value = record.get("battery_percent")
        elif key == "net":
            value = (record.get("net_sent_speed") or 0) + (record.get("net_recv_speed") or 0)
        elif key == "disk":
            value = (record.get("disk_read_speed") or 0) + (record.get("disk_write_speed") or 0)
        else:
            value = None
        return float(value) if value is not None else None

    @staticmethod
    def _downsample(values: list, max_points: int) -> list:
        if len(values) <= max_points:
            return values
        bucket_size = len(values) / max_points
        sampled = []
        for index in range(max_points):
            start = int(index * bucket_size)
            end = int((index + 1) * bucket_size)
            bucket = values[start:max(end, start + 1)]
            sampled.append(sum(bucket) / len(bucket))
        return sampled

    def refresh(self) -> None:
        _, key, unit, _ = self.METRICS[self._active]
        values = self._series(key)
        chart = self._charts.currentWidget()
        if not values:
            chart.clear()
            for card in (self._average, self._maximum, self._current):
                card.value.setText("—")
            return
        chart.update_data(values)
        suffix = unit if unit != "%" else "%"
        formatter = lambda value: f"%{value:.0f}" if suffix == "%" else f"{value:.1f} {suffix}"
        self._average.value.setText(formatter(sum(values) / len(values)))
        self._maximum.value.setText(formatter(max(values)))
        self._current.value.setText(formatter(values[-1]))


class ProcessesPage(QWidget):
    def __init__(self, theme: str = "light", parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self._table = ProcessTable(theme)
        layout.addWidget(self._table)

    def update_procs(self, procs: list) -> None:
        self._table.update_processes(procs)


class HistoryPage(QWidget):
    def __init__(self, theme: str = "light", parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self._timeline = TimelineWidget(theme)
        layout.addWidget(self._timeline)

    def update_events(self, events: list) -> None:
        self._timeline.update_events(events)


class ReportsPage(QWidget):
    PERIODS = [
        ("Günlük", 1),
        ("Haftalık", 7),
        ("Aylık", 30),
    ]

    def __init__(self, db, theme: str = "light", parent=None):
        super().__init__(parent)
        self._db = db
        self._theme = theme
        self._period_days = 7
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        header = QHBoxLayout()
        title = QLabel("Raporlar")
        title.setObjectName("pageTitle")
        header.addWidget(title)
        header.addStretch()
        create = QPushButton("Yeni Rapor Oluştur")
        create.setObjectName("primaryBtn")
        create.clicked.connect(self._generate)
        header.addWidget(create)
        layout.addLayout(header)

        tabs = QFrame()
        tabs.setObjectName("segmentBar")
        tab_layout = QHBoxLayout(tabs)
        tab_layout.setContentsMargins(4, 4, 4, 4)
        tab_layout.setSpacing(2)
        self._period_group = QButtonGroup(tabs)
        self._period_group.setExclusive(True)
        for index, (text, _) in enumerate(self.PERIODS):
            button = QPushButton(text)
            button.setObjectName("segmentBtn")
            button.setCheckable(True)
            button.setChecked(index == 1)
            button.clicked.connect(lambda checked=False, i=index: self._select_period(i))
            self._period_group.addButton(button, index)
            tab_layout.addWidget(button, 1)
        layout.addWidget(tabs)

        self._status = QLabel("")
        self._status.setObjectName("good")
        layout.addWidget(self._status)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        self._items = QVBoxLayout(container)
        self._items.setContentsMargins(0, 0, 0, 0)
        self._items.setSpacing(9)
        self._items.addStretch()
        scroll.setWidget(container)
        layout.addWidget(scroll, 1)

        self._empty = QLabel("Bu dönem için henüz rapor yok.")
        self._empty.setObjectName("cardHint")
        self._empty.setAlignment(Qt.AlignCenter)
        self._items.insertWidget(0, self._empty)
        self._refresh_list()

    def _select_period(self, index: int) -> None:
        if 0 <= index < len(self.PERIODS):
            self._period_days = self.PERIODS[index][1]
            self._refresh_list()

    def _set_status(self, text: str, state: str = "good") -> None:
        self._status.setObjectName(state)
        self._status.setText(text)
        self._status.style().unpolish(self._status)
        self._status.style().polish(self._status)

    def _generate(self) -> None:
        from silentguard.reports import generate_html_report
        try:
            path = generate_html_report(self._db)
            self._set_status(f"Rapor oluşturuldu: {Path(path).name}", "good")
            self._refresh_list()
        except Exception as exc:
            self._set_status(f"Hata: {exc}", "critical")

    def _refresh_list(self) -> None:
        for index in reversed(range(self._items.count())):
            item = self._items.itemAt(index)
            widget = item.widget() if item else None
            if widget is not None and widget is not self._empty:
                self._items.takeAt(index)
                widget.deleteLater()
        report_dir = DATA_DIR / "reports"
        reports = self._reports_for_period(report_dir)
        self._empty.setVisible(not reports)
        for index, report in enumerate(reports[:20]):
            card = ReportCard(str(report), self._theme)
            card.download_clicked.connect(self._open_report)
            self._items.insertWidget(index, card)

    def _reports_for_period(self, report_dir: Path) -> List[Path]:
        if not report_dir.exists():
            return []
        cutoff = time.time() - (self._period_days * 86400)
        reports = []
        for report in report_dir.glob("*.html"):
            try:
                mtime = report.stat().st_mtime
            except OSError:
                continue
            if mtime >= cutoff:
                reports.append((mtime, report))
        return [report for _, report in sorted(reports, key=lambda item: item[0], reverse=True)]

    def _open_report(self, path: str) -> None:
        report_path = str(Path(path).resolve())
        try:
            if sys.platform == "darwin":
                subprocess.Popen(["open", report_path])
            elif sys.platform == "win32":
                subprocess.Popen(["cmd", "/c", "start", "", report_path])
            else:
                subprocess.Popen(["xdg-open", report_path])
            self._set_status(f"Rapor açılıyor: {Path(report_path).name}", "good")
        except OSError as exc:
            self._set_status(f"Rapor açılamadı: {exc}", "critical")


class DiagnosticWindow(QWidget):
    closed = Signal()
    PAGES = [
        ("home", "Genel"),
        ("chart", "Performans"),
        ("cpu", "Süreçler"),
        ("timeline", "Olay Geçmişi"),
        ("report", "Raporlar"),
        ("gear", "Ayarlar"),
    ]

    def __init__(
        self,
        service: MeasurementService,
        theme: str = "light",
        initial_page: int = 0,
    ):
        super().__init__()
        self.setObjectName("root")
        self.setWindowTitle("SilentGuard Tanılama")
        self.setMinimumSize(900, 590)
        self.resize(1040, 680)
        self._service = service
        self._theme = theme
        self._settings = load_settings()
        self._cache = ChartCache(max_points=720)
        self._baseline = service.get_baseline()
        self._latest_record: Optional[dict] = None

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self._sidebar = Sidebar(self.PAGES, theme)
        self._sidebar.page_changed.connect(self._on_page_changed)
        layout.addWidget(self._sidebar)

        content = QWidget()
        content.setObjectName("page")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(PAGE_PADDING, PAGE_PADDING, PAGE_PADDING, PAGE_PADDING)
        self._stack = QStackedWidget()
        content_layout.addWidget(self._stack)
        layout.addWidget(content, 1)

        self._overview_page = OverviewPage(theme)
        self._perf_page = PerformancePage(self._cache, theme, db=service.get_database())
        self._proc_page = ProcessesPage(theme)
        self._history_page = HistoryPage(theme)
        self._reports_page = ReportsPage(service.get_database(), theme)
        for page in (
            self._overview_page,
            self._perf_page,
            self._proc_page,
            self._history_page,
            self._reports_page,
        ):
            self._stack.addWidget(page)

        service.set_advanced_mode(True)
        service.metric_ready.connect(self._on_metric)
        self._chart_timer = QTimer(self)
        self._chart_timer.timeout.connect(self._refresh_charts)
        self._chart_timer.start(10000)
        self._timeline_timer = QTimer(self)
        self._timeline_timer.timeout.connect(self._refresh_timeline)
        self._timeline_timer.start(60000)

        latest = service.get_database().get_latest(limit=1)
        if latest:
            self._latest_record = latest[0]
            self._cache.push(latest[0])
            self._update_all(latest[0])
        self._refresh_timeline()
        self.show_page(initial_page)

    def show_page(self, index: int) -> None:
        index = max(0, min(index, 4))
        self._stack.setCurrentIndex(index)
        if 0 <= index < len(self._sidebar._buttons):
            self._sidebar._buttons[index].setChecked(True)
        if index == 1:
            self._refresh_charts()
        elif index == 3:
            self._refresh_timeline()

    @Slot(int)
    def _on_page_changed(self, index: int) -> None:
        if index == 5:
            from silentguard.ui.pages.settings import SettingsWindow
            if getattr(self, "_settings_window", None) is None:
                self._settings_window = SettingsWindow()
                self._settings_window.theme_changed.connect(self._on_theme_changed)
            self._settings_window.show()
            self._settings_window.raise_()
            self._settings_window.activateWindow()
            return
        self.show_page(index)

    def _on_theme_changed(self, theme: str) -> None:
        self._theme = theme
        app = QApplication.instance()
        if app:
            app.setStyleSheet(get_stylesheet(theme))
        apply_native_title_bar_theme(self, theme)

    @Slot(dict)
    def _on_metric(self, record: dict) -> None:
        self._latest_record = record
        self._cache.push(record)
        self._update_all(record)

    def _update_all(self, record: dict) -> None:
        self._overview_page.update_metrics(record)
        procs = record.get("top_processes", [])
        if not procs and record.get("top_process_name"):
            procs = [{
                "name": record.get("top_process_name"),
                "cpu_percent": record.get("top_process_cpu", 0),
                "ram_percent": record.get("top_process_ram", 0),
            }]
        self._overview_page.update_processes(procs)
        self._proc_page.update_procs(procs)
        insights = generate_insights(record, self._baseline, self._settings)
        self._overview_page.update_insights(insights)

    @Slot()
    def _refresh_charts(self) -> None:
        if self._stack.currentIndex() == 1:
            self._perf_page.refresh()

    @Slot()
    def _refresh_timeline(self) -> None:
        self._history_page.update_events(self._service.get_database().get_events(limit=100))

    def showEvent(self, event) -> None:
        super().showEvent(event)
        apply_native_title_bar_theme(self, self._theme)

    def closeEvent(self, event) -> None:
        try:
            self._service.metric_ready.disconnect(self._on_metric)
        except RuntimeError:
            pass
        self._service.set_advanced_mode(False)
        self._chart_timer.stop()
        self._timeline_timer.stop()
        self.closed.emit()
        event.accept()
