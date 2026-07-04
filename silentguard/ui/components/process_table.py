"""ProcessTable — table widget with progress bars, sorting, and status badges.

Each cell has a QTableWidgetItem (for sorting) + a cell widget (for visuals).
The item's sort role carries the numeric value so clicking column headers sorts correctly.
"""
from typing import List, Dict, Any

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QTableWidget, QTableWidgetItem, QHeaderView, QLineEdit,
    QProgressBar, QSizePolicy,
)
from PySide6.QtCore import Qt

from silentguard.ui.theme import get_palette


class _NumericItem(QTableWidgetItem):
    """QTableWidgetItem that sorts by numeric value, not string."""

    def __init__(self, value: float, display_text: str = ""):
        super().__init__(display_text or f"{value:.1f}")
        self._value = value
        self.setTextAlignment(Qt.AlignCenter)

    def __lt__(self, other) -> bool:
        if isinstance(other, _NumericItem):
            return self._value < other._value
        return super().__lt__(other)


class ProcessTable(QWidget):
    """Process table with progress bars, sorting, and search filter."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        search_row = QHBoxLayout()
        search_row.setSpacing(8)
        self._search = QLineEdit()
        self._search.setPlaceholderText("Uygulama ara...")
        self._search.textChanged.connect(self._filter)
        search_row.addWidget(self._search, 1)
        layout.addLayout(search_row)

        self._table = QTableWidget(0, 4)
        self._table.setHorizontalHeaderLabels([
            "Uygulama", "CPU", "RAM", "Durum"
        ])
        header = self._table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.Fixed)
        header.setSectionResizeMode(2, QHeaderView.Fixed)
        header.setSectionResizeMode(3, QHeaderView.Fixed)
        self._table.setColumnWidth(1, 70)
        self._table.setColumnWidth(2, 70)
        self._table.setColumnWidth(3, 80)
        self._table.verticalHeader().setVisible(False)
        self._table.setSelectionBehavior(QTableWidget.SelectRows)
        self._table.setSortingEnabled(True)
        layout.addWidget(self._table)

        self._all_procs: List[Dict[str, Any]] = []

    def update_processes(self, procs: List[Dict[str, Any]]) -> None:
        self._all_procs = procs
        self._apply_filter("")

    def _filter(self, text: str) -> None:
        self._apply_filter(text.lower())

    def _apply_filter(self, query: str) -> None:
        procs = self._all_procs
        if query:
            procs = [p for p in procs if query in (p.get("name") or "").lower()]

        self._table.setSortingEnabled(False)
        self._table.setRowCount(len(procs))

        pal = get_palette("light")

        for i, p in enumerate(procs):
            name = str(p.get("name", "?"))
            cpu = p.get("cpu_percent", 0)
            ram = p.get("ram_percent", 0)

            name_item = QTableWidgetItem(name)
            self._table.setItem(i, 0, name_item)

            cpu_item = _NumericItem(cpu)
            self._table.setItem(i, 1, cpu_item)
            self._table.setCellWidget(i, 1, self._make_bar(cpu, pal.GRAPH_CPU, pal))

            ram_item = _NumericItem(ram)
            self._table.setItem(i, 2, ram_item)
            self._table.setCellWidget(i, 2, self._make_bar(ram, pal.GRAPH_RAM, pal))

            status_item = _NumericItem(max(cpu, ram))
            status_item.setText("")
            self._table.setItem(i, 3, status_item)
            self._table.setCellWidget(i, 3, self._make_badge(cpu, ram, pal))

        self._table.setSortingEnabled(True)

    def _make_bar(self, value: float, color: str, pal) -> QProgressBar:
        bar = QProgressBar()
        bar.setRange(0, 100)
        bar.setValue(int(value))
        bar.setTextVisible(True)
        bar.setFormat(f"%{value:.0f}")
        bar.setFixedHeight(20)
        bar.setStyleSheet(
            "QProgressBar {"
            f"  background: {pal.BG_ELEVATED};"
            "  border: none;"
            "  border-radius: 4px;"
            "  text-align: center;"
            "  font-size: 11px;"
            "  font-weight: 500;"
            f"  color: {pal.TEXT_PRIMARY};"
            "}"
            "QProgressBar::chunk {"
            f"  background: {color};"
            "  border-radius: 4px;"
            "}"
        )
        return bar

    def _make_badge(self, cpu: float, ram: float, pal) -> QLabel:
        max_val = max(cpu, ram)
        if max_val >= 70:
            text, bg, fg = "Yüksek", pal.BADGE_CRIT_BG, pal.CRIT
        elif max_val >= 40:
            text, bg, fg = "Orta", pal.BADGE_WARN_BG, pal.WARN
        else:
            text, bg, fg = "Normal", pal.BADGE_GOOD_BG, pal.GOOD

        badge = QLabel(text)
        badge.setAlignment(Qt.AlignCenter)
        badge.setStyleSheet(
            f"background: {bg}; color: {fg};"
            "border-radius: 6px;"
            "padding: 2px 8px;"
            "font-size: 11px;"
            "font-weight: 600;"
        )
        badge.setFixedWidth(70)
        return badge
