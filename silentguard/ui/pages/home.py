"""Ana Sayfa — modern system dashboard.

Layout:
  - StatusCard (full width hero)
  - Daily summary card
  - Top resource consumers (QGridLayout — aligned columns)
  - Recommendation cards
  - Battery + last event
  - Tanılama button

All cards use QSizePolicy.Expanding for horizontal, Preferred for vertical.
Spacing is consistent via PAGE_GAP between sections, SM within cards.
"""
from typing import Optional, List, Dict, Any

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QPushButton, QScrollArea, QFrame, QLabel, QSizePolicy,
)
from PySide6.QtCore import Signal, Qt
from PySide6.QtGui import QFontMetrics

from silentguard.ui.theme import PAGE_PADDING, PAGE_GAP, CARD_GAP, SM, MD, LG
from silentguard.ui.components import (
    StatusCard, InfoCard,
    RecommendationCard, SectionHeader,
)


class _ElidedLabel(QLabel):
    """QLabel that elides long text with '...' when it doesn't fit."""

    def __init__(self, text: str = "", parent=None):
        super().__init__(text, parent)
        self._full_text = text
        self.setWordWrap(False)
        self.setMinimumWidth(40)

    def setText(self, text: str) -> None:
        self._full_text = text
        super().setText(text)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        fm = QFontMetrics(self.font())
        elided = fm.elidedText(self._full_text, Qt.ElideRight, self.width())
        super().setText(elided)


class _SummaryCard(QFrame):
    """Daily summary card — natural language paragraph."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(LG, LG, LG, LG)
        layout.setSpacing(SM)

        self._content = QLabel("Veri toplaniyor...")
        self._content.setObjectName("detail")
        self._content.setWordWrap(True)
        self._content.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        layout.addWidget(self._content)

    def update_summary(self, text: str) -> None:
        self._content.setText(text)


class _TopConsumersTable(QFrame):
    """Top resource consumers table using QGridLayout for aligned columns.

    Column 0: app name (stretch=1, elided)
    Column 1: CPU% (fixed width, right-aligned)
    Column 2: RAM% (fixed width, right-aligned)
    """

    _COL_CPU_W = 60
    _COL_RAM_W = 60

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(LG, LG, LG, LG)
        layout.setSpacing(SM)

        self._grid = QGridLayout()
        self._grid.setSpacing(SM)
        self._grid.setColumnStretch(0, 1)
        self._grid.setColumnStretch(1, 0)
        self._grid.setColumnStretch(2, 0)
        self._grid.setColumnMinimumWidth(1, self._COL_CPU_W)
        self._grid.setColumnMinimumWidth(2, self._COL_RAM_W)
        layout.addLayout(self._grid)

        self._empty = QLabel("Henüz veri yok.")
        self._empty.setObjectName("cardHint")
        self._grid.addWidget(self._empty, 0, 0, 1, 3)

    def update_processes(self, procs: List[Dict[str, Any]]) -> None:
        self._clear_grid()

        if not procs:
            self._empty = QLabel("Henüz veri yok.")
            self._empty.setObjectName("cardHint")
            self._grid.addWidget(self._empty, 0, 0, 1, 3)
            return

        for col, (text, align) in enumerate(
            [("Uygulama", Qt.AlignLeft),
             ("CPU", Qt.AlignRight),
             ("RAM", Qt.AlignRight)]
        ):
            lbl = QLabel(text)
            lbl.setObjectName("cardTitle")
            lbl.setAlignment(align)
            self._grid.addWidget(lbl, 0, col)

        for row, p in enumerate(procs, start=1):
            name = str(p.get("name", "?"))
            name_lbl = _ElidedLabel(name)
            name_lbl.setObjectName("cardStatus")
            self._grid.addWidget(name_lbl, row, 0)

            cpu_lbl = QLabel(f"%{p.get('cpu_percent', 0):.1f}")
            cpu_lbl.setObjectName("cardHint")
            cpu_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self._grid.addWidget(cpu_lbl, row, 1)

            ram_lbl = QLabel(f"%{p.get('ram_percent', 0):.1f}")
            ram_lbl.setObjectName("cardHint")
            ram_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self._grid.addWidget(ram_lbl, row, 2)

    def _clear_grid(self) -> None:
        while self._grid.count():
            item = self._grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()


class HomePage(QWidget):
    """The main dashboard — results, not data."""

    diagnostic_requested = Signal()

    def __init__(self, theme: str = "light", parent=None):
        super().__init__(parent)
        self.setObjectName("root")
        self._theme = theme

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setMinimumWidth(400)

        container = QWidget()
        container.setMinimumWidth(400)
        layout = QVBoxLayout(container)
        layout.setContentsMargins(PAGE_PADDING, PAGE_PADDING, PAGE_PADDING, PAGE_PADDING)
        layout.setSpacing(PAGE_GAP)

        # ---- Hero (full width) ----
        self._status_card = StatusCard(theme=theme)
        self._status_card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        layout.addWidget(self._status_card)

        # ---- Daily Summary (full width) ----
        layout.addWidget(SectionHeader("Günlük Özet"))
        self._summary_card = _SummaryCard()
        layout.addWidget(self._summary_card)

        # ---- Top Consumers (full width) ----
        layout.addWidget(SectionHeader("En Çok Kaynak Tüketenler"))
        self._top_consumers = _TopConsumersTable()
        layout.addWidget(self._top_consumers)

        # ---- Recommendations (full width, dynamic) ----
        layout.addWidget(SectionHeader("Öneriler"))
        self._rec_container = QVBoxLayout()
        self._rec_container.setSpacing(CARD_GAP)
        layout.addLayout(self._rec_container)

        # ---- Battery + Last Event ----
        self._battery_card = InfoCard("battery", "Pil", theme=theme)
        self._battery_card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self._battery_card.setVisible(False)
        layout.addWidget(self._battery_card)

        self._event_card = InfoCard("clock", "Son Olay", theme=theme)
        self._event_card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        layout.addWidget(self._event_card)

        layout.addStretch()

        # ---- Diagnostic Button ----
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        diag_btn = QPushButton("Tanılama")
        diag_btn.setObjectName("primaryBtn")
        diag_btn.clicked.connect(self.diagnostic_requested.emit)
        btn_row.addWidget(diag_btn)
        layout.addLayout(btn_row)

        scroll.setWidget(container)
        outer.addWidget(scroll)

    def update_status(self, score: int, label: str,
                      problems: List[str], suggestions: List[str]) -> None:
        self._status_card.update_status(score, label, problems, suggestions)

    def update_daily_summary(self, text: str) -> None:
        self._summary_card.update_summary(text)

    def update_top_consumers(self, procs: List[Dict[str, Any]]) -> None:
        self._top_consumers.update_processes(procs[:5])

    def update_recommendations(self, items: List[Dict[str, str]]) -> None:
        while self._rec_container.count():
            item = self._rec_container.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for rec in items:
            card = RecommendationCard(
                icon_name=rec.get("icon", "info"),
                title=rec.get("title", ""),
                description=rec.get("description", ""),
                action_text=rec.get("action", ""),
                theme=self._theme,
            )
            card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
            card.action_clicked.connect(self.diagnostic_requested.emit)
            self._rec_container.addWidget(card)

    def update_battery(self, percent: Optional[float], plugged: bool) -> None:
        if percent is None:
            self._battery_card.setVisible(False)
            return
        self._battery_card.setVisible(True)
        level = percent / 100.0
        if plugged:
            hint = "Şarj oluyor"
        elif percent < 20:
            hint = "Şarja bağlayın"
        elif percent < 40:
            hint = "Dikkatli kullanın"
        else:
            hint = ""
        self._battery_card.update_value(f"%{percent:.0f}", hint, level)

    def update_last_event(self, timestamp: Optional[float], title: str) -> None:
        from datetime import datetime
        if timestamp:
            ts = datetime.fromtimestamp(timestamp).strftime("%H:%M")
        else:
            ts = ""
        self._event_card.update_value(title, ts)
