"""MetricCard — compact diagnostic metric card.

Shows a metric name, status label (not raw number), and optional detail.
Left border color indicates state: green=ok, yellow=warn, red=critical.
"""
from PySide6.QtWidgets import QFrame, QVBoxLayout, QLabel
from PySide6.QtCore import Qt


class MetricCard(QFrame):
    """Status-oriented metric card for the diagnostic overview."""

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.setObjectName("metricCard")
        self.setProperty("metricCardOk", True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(6)

        self._title = QLabel(title)
        self._title.setObjectName("cardTitle")
        layout.addWidget(self._title)

        self._status = QLabel("—")
        self._status.setObjectName("cardStatus")
        layout.addWidget(self._status)

        self._detail = QLabel("")
        self._detail.setObjectName("cardHint")
        layout.addWidget(self._detail)

    def update(self, status: str, detail: str, state_class: str) -> None:
        self._status.setText(status)
        self._detail.setText(detail)
        for s in ("metricCardOk", "metricCardWarn", "metricCardCrit"):
            self.setProperty(s, False)
        self.setProperty(state_class, True)
        self.style().unpolish(self)
        self.style().polish(self)

    @staticmethod
    def classify(value: float, warn: float, crit: float,
                 lower: bool = False) -> tuple:
        """Classify a value: returns (status_text, state_class)."""
        if lower:
            if value <= crit:
                return "Kritik", "metricCardCrit"
            if value <= warn:
                return "Düşük", "metricCardWarn"
        else:
            if value >= crit:
                return "Yüksek", "metricCardCrit"
            if value >= warn:
                return "Yüksek", "metricCardWarn"
        return "Normal", "metricCardOk"
