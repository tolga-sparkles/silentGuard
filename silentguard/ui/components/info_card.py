"""InfoCard — section card with icon, label, value, and hint.

Used for battery, last event, and other simple info rows on the main page.
"""
from typing import Optional, Callable

from PySide6.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout, QLabel
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon

from silentguard.ui.theme import (
    get_icon, battery_icon, clock_icon,
    CARD_RADIUS, CARD_PADDING, SECTION_ICON_SIZE,
)


class InfoCard(QFrame):
    """A clean info row: icon + label/value on left, hint on right."""

    def __init__(self, icon_name: str, label: str, theme: str = "light",
                 parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self._theme = theme
        self._icon_name = icon_name

        layout = QHBoxLayout(self)
        layout.setContentsMargins(CARD_PADDING, 20, CARD_PADDING, 20)
        layout.setSpacing(16)

        # Icon
        self._icon_label = QLabel()
        self._icon_label.setFixedSize(SECTION_ICON_SIZE, SECTION_ICON_SIZE)
        self._refresh_icon()
        layout.addWidget(self._icon_label)

        # Text column
        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        self._label = QLabel(label)
        self._label.setObjectName("cardTitle")
        text_col.addWidget(self._label)
        self._value = QLabel("—")
        self._value.setObjectName("cardStatus")
        self._value.setWordWrap(True)
        text_col.addWidget(self._value)
        layout.addLayout(text_col, 1)

        # Hint (right-aligned)
        self._hint = QLabel("")
        self._hint.setObjectName("cardHint")
        self._hint.setAlignment(Qt.AlignRight | Qt.AlignBottom)
        layout.addWidget(self._hint, alignment=Qt.AlignRight | Qt.AlignBottom)

    def _refresh_icon(self, level: float = 1.0) -> None:
        if self._icon_name == "battery":
            icon = battery_icon(level, SECTION_ICON_SIZE, self._theme)
        else:
            icon = get_icon(self._icon_name, SECTION_ICON_SIZE, theme=self._theme)
        self._icon_label.setPixmap(icon.pixmap(SECTION_ICON_SIZE, SECTION_ICON_SIZE))

    def update_value(self, value: str, hint: str = "",
                     battery_level: float = 1.0) -> None:
        self._value.setText(value)
        self._hint.setText(hint)
        if self._icon_name == "battery":
            self._refresh_icon(battery_level)
