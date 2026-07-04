"""Compact metric tile for the diagnostic overview."""

from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout

from silentguard.ui.theme import get_palette
from silentguard.presentation import metric_status_label


class MetricCard(QFrame):
    def __init__(self, title: str, theme: str = "light", parent=None):
        super().__init__(parent)
        self.setObjectName("metricCard")
        self.setMinimumHeight(104)
        self._theme = theme

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 13, 16, 12)
        layout.setSpacing(4)
        self._title = QLabel(title)
        self._title.setObjectName("cardTitle")
        layout.addWidget(self._title)
        self._value = QLabel("—")
        self._value.setObjectName("cardValue")
        layout.addWidget(self._value)
        self._status = QLabel("● Veri bekleniyor")
        self._status.setObjectName("cardHint")
        layout.addWidget(self._status)
        layout.addStretch()
        self._line = QFrame()
        self._line.setFixedHeight(3)
        layout.addWidget(self._line)
        self._set_color("ok")

    def _set_color(self, state: str) -> None:
        palette = get_palette(self._theme)
        color = {
            "ok": palette.GOOD,
            "warn": palette.WARN,
            "crit": palette.CRIT,
        }.get(state, palette.ACCENT)
        self._status.setStyleSheet(f"color: {color};")
        self._line.setStyleSheet(f"background: {color}; border-radius: 1px;")

    def update(self, status: str, detail: str, state_class: str) -> None:
        self._value.setText(detail or "—")
        self._status.setText(f"● {status}")
        state = "crit" if "Crit" in state_class else "warn" if "Warn" in state_class else "ok"
        self._set_color(state)

    @staticmethod
    def classify(value: float, warn: float, crit: float, lower: bool = False) -> tuple:
        if lower:
            if value <= crit:
                return metric_status_label("critical", True), "metricCardCrit"
            if value <= warn:
                return metric_status_label("warning", True), "metricCardWarn"
        else:
            if value >= crit:
                return metric_status_label("critical"), "metricCardCrit"
            if value >= warn:
                return metric_status_label("warning"), "metricCardWarn"
        return metric_status_label("normal", lower), "metricCardOk"
