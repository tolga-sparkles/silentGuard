"""Small status card used in the three-column main window summary."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QFontMetrics
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout

from silentguard.ui.theme import battery_icon, get_icon, get_palette


class InfoCard(QFrame):
    def __init__(self, icon_name: str, label: str, theme: str = "light", parent=None):
        super().__init__(parent)
        self.setObjectName("homeInfoCard")
        self.setFixedHeight(126)
        self._theme = theme
        self._icon_name = icon_name
        self._raw_value = "—"

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 10, 18, 10)
        layout.setSpacing(3)

        head = QHBoxLayout()
        head.setSpacing(8)
        self._icon_label = QLabel()
        self._icon_label.setFixedSize(22, 22)
        head.addWidget(self._icon_label)
        self._label = QLabel(label)
        self._label.setObjectName("cardStatus")
        head.addWidget(self._label)
        head.addStretch()
        layout.addLayout(head)

        self._value = QLabel("—")
        self._value.setObjectName("cardValue")
        self._value.setWordWrap(True)
        self._value.setTextInteractionFlags(Qt.NoTextInteraction)
        layout.addWidget(self._value)

        self._hint = QLabel("")
        self._hint.setObjectName("cardHint")
        self._hint.setWordWrap(True)
        self._hint.setTextInteractionFlags(Qt.NoTextInteraction)
        layout.addWidget(self._hint)
        layout.addStretch()
        self._refresh_icon()

    def _fit_value_text(self, text: str) -> str:
        metrics = QFontMetrics(self._value.font())
        available = max(80, self._value.width() or self.width() - 36)
        if metrics.horizontalAdvance(text) <= available:
            return text
        return "\n".join(metrics.elidedText(part, Qt.ElideRight, available) for part in text.splitlines())

    def _refresh_icon(self, level: float = 1.0) -> None:
        palette = get_palette(self._theme)
        if self._icon_name == "battery":
            icon = battery_icon(level, 22, self._theme)
        else:
            color = palette.ACCENT
            if self._icon_name in ("sparkles", "info"):
                color = palette.WARN
            icon = get_icon(self._icon_name, 22, color=color, theme=self._theme)
        self._icon_label.setPixmap(icon.pixmap(22, 22))

    def set_icon(self, icon_name: str) -> None:
        if icon_name == self._icon_name:
            return
        self._icon_name = icon_name
        self._refresh_icon()

    def update_value(self, value: str, hint: str = "", battery_level: float = 1.0) -> None:
        self._raw_value = value
        self._value.setText(self._fit_value_text(self._raw_value))
        self._hint.setText(hint)
        if self._icon_name == "battery":
            self._refresh_icon(battery_level)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._value.setText(self._fit_value_text(self._raw_value))
