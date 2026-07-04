"""Filtered event list matching the diagnostic history reference."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from silentguard.ui.theme import get_icon, get_palette
from silentguard.presentation import present_event
from silentguard.ui.components.controls import polish_combo_box


class EventCard(QFrame):
    def __init__(self, timestamp: float, title: str, detail: str, severity: int, theme: str):
        super().__init__()
        self.setObjectName("eventCard")
        palette = get_palette(theme)
        color = palette.CRIT if severity >= 2 else palette.WARN if severity == 1 else palette.ACCENT
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(12)
        icon = QLabel()
        icon.setFixedSize(20, 20)
        icon.setPixmap(get_icon("info", 20, color=color, theme=theme).pixmap(20, 20))
        layout.addWidget(icon, alignment=Qt.AlignTop)
        text = QVBoxLayout()
        text.setSpacing(3)
        title_label = QLabel(title)
        title_label.setObjectName("cardStatus")
        text.addWidget(title_label)
        detail_label = QLabel(detail)
        detail_label.setObjectName("cardHint")
        detail_label.setWordWrap(True)
        text.addWidget(detail_label)
        layout.addLayout(text, 1)
        time = QLabel(datetime.fromtimestamp(timestamp).strftime("%H:%M"))
        time.setObjectName("cardHint")
        layout.addWidget(time, alignment=Qt.AlignTop)


class TimelineWidget(QWidget):
    def __init__(self, theme: str = "light", parent=None):
        super().__init__(parent)
        self._theme = theme
        self._events: List[Dict[str, Any]] = []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        filters = QHBoxLayout()
        self._severity = QComboBox()
        self._severity.addItems(["Tümü", "Öneriler", "Dikkat Gerektirenler"])
        polish_combo_box(self._severity, 210)
        self._severity.currentIndexChanged.connect(self._apply)
        filters.addWidget(self._severity)
        filters.addStretch()
        self._range = QComboBox()
        self._range.addItems(["Son 24 Saat", "Son 7 Gün", "Son 30 Gün"])
        polish_combo_box(self._range, 150)
        filters.addWidget(self._range)
        layout.addLayout(filters)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self._container = QWidget()
        self._items = QVBoxLayout(self._container)
        self._items.setContentsMargins(0, 0, 0, 0)
        self._items.setSpacing(9)
        self._items.addStretch()
        scroll.setWidget(self._container)
        layout.addWidget(scroll, 1)

    def update_events(self, events: List[Dict[str, Any]]) -> None:
        self._events = [present_event(event) for event in events]
        self._apply()

    def _apply(self) -> None:
        severity: Optional[int] = {0: None, 1: 1, 2: 2}.get(self._severity.currentIndex())
        events = self._events
        if severity is not None:
            events = [event for event in events if int(event.get("severity", 0)) == severity]
        while self._items.count() > 1:
            item = self._items.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        if not events:
            empty = QLabel("Olaylar oluştukça burada görünecek.")
            empty.setObjectName("cardHint")
            empty.setAlignment(Qt.AlignCenter)
            self._items.insertWidget(0, empty)
            return
        for index, event in enumerate(events):
            self._items.insertWidget(index, EventCard(
                event["timestamp"],
                event.get("title", "Sistem olayı"),
                event.get("detail", ""),
                int(event.get("severity", 0)),
                self._theme,
            ))
