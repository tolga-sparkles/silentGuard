"""Reference-aligned searchable process table."""

from typing import Any, Dict, List

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from silentguard.ui.theme import get_icon, get_palette
from silentguard.ui.components.controls import polish_combo_box


class _NumericItem(QTableWidgetItem):
    def __init__(self, value: float, display: str):
        super().__init__(display)
        self.value = float(value)

    def __lt__(self, other):
        if isinstance(other, _NumericItem):
            return self.value < other.value
        return super().__lt__(other)


class ProcessTable(QWidget):
    def __init__(self, theme: str = "light", parent=None):
        super().__init__(parent)
        self._theme = theme
        self._all_procs: List[Dict[str, Any]] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        controls = QHBoxLayout()
        self._search = QLineEdit()
        self._search.setPlaceholderText("Ara...")
        self._search.textChanged.connect(self._filter)
        controls.addWidget(self._search, 1)
        self._type = QComboBox()
        self._type.addItem("Tüm Süreçler")
        polish_combo_box(self._type, 150)
        self._type.setFixedWidth(150)
        controls.addWidget(self._type)
        layout.addLayout(controls)

        self._table = QTableWidget(0, 4)
        self._table.setHorizontalHeaderLabels(["Uygulama", "CPU %", "RAM", "Durum"])
        self._table.verticalHeader().setVisible(False)
        self._table.setShowGrid(False)
        self._table.setAlternatingRowColors(False)
        self._table.setSelectionBehavior(QTableWidget.SelectRows)
        self._table.setSortingEnabled(True)
        self._table.setIconSize(QSize(18, 18))
        header = self._table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        for col in (1, 2, 3):
            header.setSectionResizeMode(col, QHeaderView.Fixed)
        self._table.setColumnWidth(1, 95)
        self._table.setColumnWidth(2, 95)
        self._table.setColumnWidth(3, 100)
        layout.addWidget(self._table, 1)

    def update_processes(self, procs: List[Dict[str, Any]]) -> None:
        self._all_procs = list(procs)
        self._filter(self._search.text())

    def _filter(self, text: str) -> None:
        query = text.strip().lower()
        rows = [p for p in self._all_procs if query in str(p.get("name", "")).lower()]
        self._render(rows)

    def _render(self, procs: List[Dict[str, Any]]) -> None:
        palette = get_palette(self._theme)
        self._table.setSortingEnabled(False)
        self._table.setRowCount(len(procs))
        for row, proc in enumerate(procs):
            cpu = float(proc.get("cpu_percent", 0) or 0)
            ram = float(proc.get("ram_percent", 0) or 0)
            name = QTableWidgetItem(str(proc.get("name", "Bilinmeyen")))
            name.setIcon(get_icon("cpu", 18, color=palette.ACCENT, theme=self._theme))
            self._table.setItem(row, 0, name)
            cpu_item = _NumericItem(cpu, f"%{cpu:.1f}")
            ram_item = _NumericItem(ram, f"%{ram:.1f}")
            cpu_item.setTextAlignment(Qt.AlignCenter)
            ram_item.setTextAlignment(Qt.AlignCenter)
            self._table.setItem(row, 1, cpu_item)
            self._table.setItem(row, 2, ram_item)
            status = QTableWidgetItem("Çalışıyor")
            status.setForeground(QColor(palette.GOOD))
            status.setTextAlignment(Qt.AlignCenter)
            self._table.setItem(row, 3, status)
            self._table.setRowHeight(row, 44)
        self._table.setSortingEnabled(True)
