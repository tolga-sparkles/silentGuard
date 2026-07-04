"""Tanılama — diagnostic window with sidebar navigation.

Pages:
  - Genel: metric status cards + insights
  - Performans: large graphs (CPU, RAM, Disk, Ağ, Pil)
  - Süreçler: process table with search
  - Geçmiş: timeline card list
  - Raporlar: report generation + list

Graphs only render when the Performans tab is visible.
"""
from typing import Optional, List
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QStackedWidget, QFrame,
)
from PySide6.QtCore import Qt, Slot, QTimer, Signal

from silentguard.service import MeasurementService
from silentguard.analytics import generate_insights, HealthScore
from silentguard.config import load_settings
from silentguard.ui.theme import (
    get_stylesheet, get_palette, PAGE_PADDING, PAGE_GAP, CARD_GAP,
)
from silentguard.ui.components import (
    MetricCard, Sidebar, GraphWidget, ProcessTable, TimelineWidget, ReportCard,
)
from silentguard.ui.cache import ChartCache


class OverviewPage(QWidget):
    """Genel page — status metric cards + insights."""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(CARD_GAP)

        row = QHBoxLayout()
        row.setSpacing(CARD_GAP)
        self._m_cpu = MetricCard("İşlemci")
        self._m_ram = MetricCard("Bellek")
        self._m_disk = MetricCard("Disk")
        self._m_bat = MetricCard("Pil")
        for m in (self._m_cpu, self._m_ram, self._m_disk, self._m_bat):
            row.addWidget(m)
        layout.addLayout(row)

        label = QLabel("Yorumlar")
        label.setObjectName("sectionLabel")
        layout.addWidget(label)

        self._insights = QLabel("Henüz veri yok.")
        self._insights.setObjectName("detail")
        self._insights.setWordWrap(True)
        layout.addWidget(self._insights)
        layout.addStretch()

    def update_metrics(self, record: dict) -> None:
        cpu = record.get("cpu_percent", 0)
        ram = record.get("ram_percent", 0)
        bat = record.get("battery_percent")
        disk_free = record.get("disk_free_percent", 100)

        s, c = MetricCard.classify(cpu, 70, 90)
        self._m_cpu.update(s, f"%{cpu:.0f}", c)
        s, c = MetricCard.classify(ram, 75, 90)
        self._m_ram.update(s, f"%{ram:.0f}", c)
        s, c = MetricCard.classify(disk_free, 20, 10, lower=True)
        self._m_disk.update(s, f"%{disk_free:.0f} boş", c)
        if bat is not None:
            s, c = MetricCard.classify(bat, 30, 20, lower=True)
            self._m_bat.update(s, f"%{bat:.0f}", c)
        else:
            self._m_bat.update("Yok", "", "metricCardOk")

    def update_insights(self, insights: List[str]) -> None:
        if insights:
            self._insights.setText("\n".join(f"• {i}" for i in insights))
        else:
            self._insights.setText("• Her şey normal görünüyor.")


class PerformancePage(QWidget):
    """Performans page — large charts."""

    def __init__(self, cache: ChartCache, theme: str = "light", parent=None):
        super().__init__(parent)
        self._cache = cache
        pal = get_palette(theme)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(CARD_GAP)

        row1 = QHBoxLayout()
        row1.setSpacing(CARD_GAP)
        self._cpu_graph = GraphWidget("İşlemci (Son 1 Saat)", pal.GRAPH_CPU, "%", 100)
        self._ram_graph = GraphWidget("Bellek (Son 1 Saat)", pal.GRAPH_RAM, "%", 100)
        row1.addWidget(self._cpu_graph)
        row1.addWidget(self._ram_graph)
        layout.addLayout(row1)

        row2 = QHBoxLayout()
        row2.setSpacing(CARD_GAP)
        self._net_graph = GraphWidget("Ağ Hızı", pal.GRAPH_NET, "KB/s", 0)
        self._disk_graph = GraphWidget("Disk Hızı", pal.GRAPH_DISK, "KB/s", 0)
        row2.addWidget(self._net_graph)
        row2.addWidget(self._disk_graph)
        layout.addLayout(row2)

        self._bat_graph = GraphWidget("Pil (Son 24 Saat)", pal.GRAPH_BAT, "%", 100)
        layout.addWidget(self._bat_graph)

    def refresh(self) -> None:
        self._cpu_graph.update_data(self._cache.get_series("cpu"))
        self._ram_graph.update_data(self._cache.get_series("ram"))
        self._net_graph.update_data(
            [v / 1024 for v in self._cache.get_series("net")]
        )
        self._disk_graph.update_data(
            [v / 1024 for v in self._cache.get_series("disk")]
        )
        self._bat_graph.update_data(self._cache.get_series("battery"))


class ProcessesPage(QWidget):
    """Süreçler page — process table with search."""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self._table = ProcessTable()
        layout.addWidget(self._table)

    def update_procs(self, procs: list) -> None:
        self._table.update_processes(procs)


class HistoryPage(QWidget):
    """Geçmiş page — timeline card list."""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self._timeline = TimelineWidget()
        layout.addWidget(self._timeline)

    def update_events(self, events: list) -> None:
        self._timeline.update_events(events)


class ReportsPage(QWidget):
    """Raporlar page — generate and list reports."""

    def __init__(self, db, parent=None):
        super().__init__(parent)
        self._db = db
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(CARD_GAP)

        title = QLabel("Rapor Oluştur")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        desc = QLabel("Günlük sistem raporunu HTML formatında oluşturun.")
        desc.setObjectName("cardHint")
        desc.setWordWrap(True)
        layout.addWidget(desc)

        btn = QPushButton("HTML Rapor Oluştur")
        btn.setObjectName("primaryBtn")
        btn.clicked.connect(self._generate)
        layout.addWidget(btn)

        self._status = QLabel("")
        self._status.setObjectName("good")
        layout.addWidget(self._status)

        self._list_label = QLabel("Oluşturulan Raporlar")
        self._list_label.setObjectName("sectionLabel")
        layout.addWidget(self._list_label)

        from PySide6.QtWidgets import QScrollArea
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        scroll_content = QWidget()
        self._reports_container = QVBoxLayout(scroll_content)
        self._reports_container.setContentsMargins(0, 0, 0, 0)
        self._reports_container.setSpacing(CARD_GAP)
        self._reports_container.addStretch()
        self._scroll.setWidget(scroll_content)
        layout.addWidget(self._scroll, 1)

        self._report_cards: list = []
        self._refresh_list()

    def _generate(self) -> None:
        from silentguard.reports import generate_html_report
        try:
            path = generate_html_report(self._db)
            self._status.setText(f"Rapor oluşturuldu: {Path(path).name}")
            self._refresh_list()
        except Exception as e:
            self._status.setText(f"Hata: {e}")

    def _refresh_list(self) -> None:
        from PySide6.QtWidgets import QApplication
        from silentguard.config import DATA_DIR

        while self._reports_container.count() > 1:
            item = self._reports_container.takeAt(0)
            w = item.widget()
            if w:
                self._reports_container.removeWidget(w)
                w.deleteLater()
        self._report_cards.clear()

        report_dir = DATA_DIR / "reports"
        if not report_dir.exists():
            QApplication.processEvents()
            return

        reports = sorted(report_dir.glob("*.html"), reverse=True)
        for rp in reports[:20]:
            card = ReportCard(str(rp))
            card.download_clicked.connect(self._open_report)
            card.delete_clicked.connect(self._delete_report)
            self._reports_container.insertWidget(
                self._reports_container.count() - 1, card
            )
            self._report_cards.append(card)

        self._scroll.update()
        QApplication.processEvents()

    def _open_report(self, path: str) -> None:
        import subprocess, sys
        if sys.platform == "darwin":
            subprocess.Popen(["open", path])
        elif sys.platform == "win32":
            subprocess.Popen(["cmd", "/c", "start", path])
        else:
            subprocess.Popen(["xdg-open", path])

    def _delete_report(self, path: str) -> None:
        from pathlib import Path as _P
        try:
            _P(path).unlink()
            self._status.setText(f"Silindi: {_P(path).name}")
            self._refresh_list()
        except Exception as e:
            self._status.setText(f"Silme hatası: {e}")


class DiagnosticWindow(QWidget):
    """Professional diagnostic interface with sidebar navigation."""

    closed = Signal()

    PAGES = [
        ("home", "Genel"),
        ("chart", "Performans"),
        ("cpu", "Süreçler"),
        ("timeline", "Geçmiş"),
        ("report", "Raporlar"),
    ]

    def __init__(self, service: MeasurementService, theme: str = "light"):
        super().__init__()
        self.setWindowTitle("SilentGuard Tanılama")
        self.setMinimumSize(960, 640)
        self._service = service
        self._theme = theme
        self._settings = load_settings()
        self._cache = ChartCache(max_points=720)
        self._baseline = service.get_baseline()
        self._health_calc = HealthScore(service.get_database(), self._baseline)
        self._latest_record: Optional[dict] = None
        self._latest_insights: list = []

        layout = QHBoxLayout(self)
        layout.setContentsMargins(PAGE_PADDING, PAGE_PADDING, PAGE_PADDING, PAGE_PADDING)
        layout.setSpacing(PAGE_GAP)

        # Sidebar
        self._sidebar = Sidebar(self.PAGES, theme=theme)
        self._sidebar.page_changed.connect(self._on_page_changed)
        layout.addWidget(self._sidebar)

        # Stacked pages
        self._stack = QStackedWidget()
        layout.addWidget(self._stack, 1)

        # Build all pages (lightweight except charts)
        self._overview_page = OverviewPage()
        self._perf_page = PerformancePage(self._cache, theme=theme)
        self._proc_page = ProcessesPage()
        self._history_page = HistoryPage()
        self._reports_page = ReportsPage(service.get_database())

        self._stack.addWidget(self._overview_page)   # 0
        self._stack.addWidget(self._perf_page)       # 1
        self._stack.addWidget(self._proc_page)       # 2
        self._stack.addWidget(self._history_page)    # 3
        self._stack.addWidget(self._reports_page)    # 4

        # Enable full process scans
        service.set_advanced_mode(True)
        service.metric_ready.connect(self._on_metric)

        # Timers
        self._chart_timer = QTimer(self)
        self._chart_timer.timeout.connect(self._refresh_charts)
        self._chart_timer.start(10000)

        self._timeline_timer = QTimer(self)
        self._timeline_timer.timeout.connect(self._refresh_timeline)
        self._timeline_timer.start(60000)

        # Load latest data
        latest = service.get_database().get_latest(limit=1)
        if latest:
            self._latest_record = latest[0]
            self._cache.push(latest[0])
            self._update_all(latest[0])
            self._refresh_charts()
            self._refresh_timeline()

    @Slot(int)
    def _on_page_changed(self, index: int) -> None:
        self._stack.setCurrentIndex(index)
        if index == 1:  # Performans
            self._refresh_charts()
        elif index == 3:  # Geçmiş
            self._refresh_timeline()

    @Slot(dict)
    def _on_metric(self, record: dict) -> None:
        self._latest_record = record
        self._latest_insights = generate_insights(
            record, self._baseline, self._settings
        )
        self._cache.push(record)
        self._update_all(record)

    def _update_all(self, record: dict) -> None:
        self._overview_page.update_metrics(record)
        self._overview_page.update_insights(self._latest_insights)
        procs = record.get("top_processes", [])
        self._proc_page.update_procs(procs)

    @Slot()
    def _refresh_charts(self) -> None:
        if self._stack.currentIndex() == 1:
            self._perf_page.refresh()

    @Slot()
    def _refresh_timeline(self) -> None:
        events = self._service.get_database().get_events(limit=100)
        self._history_page.update_events(events)

    def closeEvent(self, event) -> None:
        self._service.metric_ready.disconnect(self._on_metric)
        self._service.set_advanced_mode(False)
        self._chart_timer.stop()
        self._timeline_timer.stop()
        self.closed.emit()
        event.accept()
