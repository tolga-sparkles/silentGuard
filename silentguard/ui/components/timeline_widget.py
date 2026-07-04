"""TimelineWidget — card-list timeline with filtering and time grouping."""
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QScrollArea, QFrame, QHBoxLayout, QLabel,
    QComboBox,
)
from PySide6.QtCore import Qt

from silentguard.ui.theme import CARD_PADDING, SM

SEVERITY_DOTS = {0: "\u25CF", 1: "\u26A0", 2: "\u2715"}
SEVERITY_CLASSES = {0: "severityNone", 1: "severityWarn", 2: "severityCrit"}


class EventCard(QFrame):
    """A single timeline event card."""

    def __init__(self, timestamp: float, title: str, detail: str,
                 severity: int = 0, parent=None):
        super().__init__(parent)
        self.setObjectName("card")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(CARD_PADDING, 16, CARD_PADDING, 16)
        layout.setSpacing(16)

        dot_class = SEVERITY_CLASSES.get(severity, "severityNone")
        dot = QLabel(SEVERITY_DOTS.get(severity, "\u25CF"))
        dot.setObjectName(dot_class)
        dot.setFixedWidth(20)
        layout.addWidget(dot, alignment=Qt.AlignTop)

        col = QVBoxLayout()
        col.setSpacing(4)
        title_lbl = QLabel(title)
        title_lbl.setObjectName("cardStatus")
        title_lbl.setWordWrap(True)
        col.addWidget(title_lbl)
        if detail:
            detail_lbl = QLabel(detail)
            detail_lbl.setObjectName("cardHint")
            detail_lbl.setWordWrap(True)
            col.addWidget(detail_lbl)
        layout.addLayout(col, 1)

        ts = datetime.fromtimestamp(timestamp).strftime("%H:%M\n%d %b")
        time_lbl = QLabel(ts)
        time_lbl.setObjectName("cardHint")
        time_lbl.setAlignment(Qt.AlignRight | Qt.AlignTop)
        layout.addWidget(time_lbl, alignment=Qt.AlignTop)


class TimelineWidget(QWidget):
    """Scrollable event list with severity filter and time grouping."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._all_events: List[Dict[str, Any]] = []
        self._filter_severity: Optional[int] = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        filter_row = QHBoxLayout()
        filter_row.setContentsMargins(0, 0, 0, 8)
        filter_row.setSpacing(8)
        filter_label = QLabel("Filtre:")
        filter_label.setObjectName("cardTitle")
        filter_row.addWidget(filter_label)
        self._severity_combo = QComboBox()
        self._severity_combo.addItems(["Tumu", "Uyari", "Kritik"])
        self._severity_combo.currentIndexChanged.connect(self._on_filter)
        filter_row.addWidget(self._severity_combo)
        filter_row.addStretch()
        layout.addLayout(filter_row)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        self._container = QWidget()
        self._container_layout = QVBoxLayout(self._container)
        self._container_layout.setContentsMargins(0, 0, 0, 0)
        self._container_layout.setSpacing(SM)
        self._container_layout.addStretch()

        self._scroll.setWidget(self._container)
        layout.addWidget(self._scroll)

    def update_events(self, events: List[Dict[str, Any]]) -> None:
        self._all_events = list(events)
        self._render(events)

    def _on_filter(self, index: int) -> None:
        severity_map = {0: None, 1: 1, 2: 2}
        self._filter_severity = severity_map.get(index)
        self._apply_filter()

    def _apply_filter(self) -> None:
        events = self._all_events
        if self._filter_severity is not None:
            events = [e for e in events if e.get("severity", 0) == self._filter_severity]
        self._render(events)

    def _render(self, events: List[Dict[str, Any]]) -> None:
        while self._container_layout.count() > 1:
            item = self._container_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        now = datetime.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        yesterday_start = today_start - timedelta(days=1)

        groups: Dict[str, list] = {"Bugun": [], "Dun": [], "Daha Eski": []}
        for ev in events:
            ts = datetime.fromtimestamp(ev["timestamp"])
            if ts >= today_start:
                groups["Bugun"].append(ev)
            elif ts >= yesterday_start:
                groups["Dun"].append(ev)
            else:
                groups["Daha Eski"].append(ev)

        insert_at = 0
        for label in ["Bugun", "Dun", "Daha Eski"]:
            if not groups[label]:
                continue
            header = QLabel(label)
            header.setObjectName("sectionLabel")
            self._container_layout.insertWidget(insert_at, header)
            insert_at += 1

            for ev in groups[label]:
                card = EventCard(
                    timestamp=ev["timestamp"],
                    title=ev["title"],
                    detail=ev.get("detail", ""),
                    severity=ev.get("severity", 0),
                )
                self._container_layout.insertWidget(insert_at, card)
                insert_at += 1

        if not any(groups.values()):
            empty = QLabel("Henuz olay kaydi yok.")
            empty.setObjectName("cardHint")
            empty.setAlignment(Qt.AlignCenter)
            self._container_layout.insertWidget(0, empty)
